"""Offline unit & integration tests for Supabase persistence and CheckpointStore (Task D05)."""

from __future__ import annotations

import asyncio
import copy
import hashlib
import json
import tempfile
import unittest
from urllib.parse import parse_qs

import httpx

from app.contracts import (
    CompanyTarget,
    ContentChunk,
    CrawledPage,
    CrawlerConfig,
    DomainRunResult,
    ProcessedPage,
    RunSummary,
)
from app.crawling.crawler import WebsiteCrawler
from app.discovery.verifier import DiscoveredCompany, build_company_id
from app.detection import RulesPageDetector
from app.persistence import (
    SupabaseCheckpointStore,
    SupabasePersistenceError,
    SupabaseRepository,
)
from scripts.run_pipeline import run_pipeline


class _FakePostgREST:
    """In-memory mock of Supabase PostgREST (/rest/v1/<table>) supporting upsert + eq filters."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.fail_rpc_after_signals: int | None = None
        self.tables: dict[str, list[dict]] = {
            "companies": [],
            "website_pages": [],
            "scan_runs": [],
            "scan_run_companies": [],
            "training_signals": [],
        }

    def _find_conflict(self, table: str, cols: list[str], row: dict) -> int | None:
        for idx, existing in enumerate(self.tables[table]):
            if all(existing.get(c) == row.get(c) for c in cols):
                return idx
        return None

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.headers.get("apikey") != "test-service-key":
            return httpx.Response(401, text="Invalid API key")

        path = request.url.path
        if not path.startswith("/rest/v1/"):
            return httpx.Response(404, text="Not found")
        table = path.split("/rest/v1/", 1)[1]
        if table == "rpc/persist_detection_checkpoint" and request.method == "POST":
            return self._checkpoint_rpc(json.loads(request.content))
        if table not in self.tables and table != "current_training_signals":
            return httpx.Response(404, text=f"Unknown table {table}")

        query = parse_qs(request.url.query.decode("utf-8"))
        if request.method == "GET":
            rows = self._current_signals() if table == "current_training_signals" else list(self.tables[table])
            for key, values in query.items():
                if key in ("select", "limit", "order"):
                    continue
                val = values[0]
                if val.startswith("eq."):
                    expected = val[3:]
                    rows = [r for r in rows if str(r.get(key)) == expected]
            if "limit" in query:
                rows = rows[: int(query["limit"][0])]
            return httpx.Response(200, json=rows)

        if request.method == "POST":
            payload = json.loads(request.content.decode("utf-8"))
            items = payload if isinstance(payload, list) else [payload]
            on_conflict = query.get("on_conflict", [""])[0]
            conflict_cols = [c.strip() for c in on_conflict.split(",") if c.strip()]
            prefer = request.headers.get("Prefer", "")
            ignore_dups = "resolution=ignore-duplicates" in prefer

            saved = []
            for item in items:
                idx = self._find_conflict(table, conflict_cols, item) if conflict_cols else None
                if idx is not None:
                    if not ignore_dups:
                        self.tables[table][idx] = {**self.tables[table][idx], **item}
                    saved.append(self.tables[table][idx])
                else:
                    self.tables[table].append(dict(item))
                    saved.append(item)

            if "return=minimal" in prefer:
                return httpx.Response(201)
            return httpx.Response(201, json=saved)

        if request.method == "PATCH":
            patch_data = json.loads(request.content.decode("utf-8"))
            updated = []
            for idx, r in enumerate(self.tables[table]):
                match = True
                for key, values in query.items():
                    val = values[0]
                    if val.startswith("eq.") and str(r.get(key)) != val[3:]:
                        match = False
                    if val == "is.null" and r.get(key) is not None:
                        match = False
                if match:
                    self.tables[table][idx] = {**r, **patch_data}
                    updated.append(self.tables[table][idx])
            if "return=representation" in request.headers.get("Prefer", ""):
                return httpx.Response(200, json=updated)
            return httpx.Response(204)

        if request.method == "DELETE":
            before = len(self.tables[table])
            kept = []
            for r in self.tables[table]:
                match = True
                for key, values in query.items():
                    val = values[0]
                    if val.startswith("eq.") and str(r.get(key)) != val[3:]:
                        match = False
                if not match:
                    kept.append(r)
            self.tables[table] = kept
            return httpx.Response(204, headers={"x-deleted": str(before - len(kept))})

        return httpx.Response(405)

    def _current_signals(self):
        rows = []
        for signal in self.tables["training_signals"]:
            for page in self.tables["website_pages"]:
                if (page["page_id"] != signal["page_id"] or page["company_id"] != signal["company_id"]
                        or page["processing_status"] != "classified"
                        or any(signal.get(k) != page.get(k) for k in ("content_hash", "processing_key", "detection_version"))):
                    continue
                if any(all(item.get(k) == signal.get(k) for k in (
                        "intent", "evidence_text", "evidence_start", "evidence_end"))
                       for item in (page.get("detection_output") or {}).get("signals", [])):
                    rows.append(signal)
        return rows

    def _checkpoint_rpc(self, payload):
        """Model the RPC's all-or-nothing contract; does not execute PostgreSQL."""
        before = copy.deepcopy(self.tables)
        try:
            page, signals = payload["p_page"], payload["p_signals"]
            idx = self._find_conflict("website_pages", ["company_id", "canonical_url"], page)
            if idx is not None and self.tables["website_pages"][idx]["page_id"] != page["page_id"]:
                raise ValueError("Page identity mismatch")
            if idx is None:
                self.tables["website_pages"].append(page)
            else:
                self.tables["website_pages"][idx] = {**self.tables["website_pages"][idx], **page}
            for i, signal in enumerate(signals):
                if i == self.fail_rpc_after_signals:
                    raise ValueError("Injected RPC signal failure")
                idx = self._find_conflict("training_signals", ["company_id", "page_id", "intent", "evidence_hash"], signal)
                if idx is None:
                    self.tables["training_signals"].append(signal)
                else:
                    self.tables["training_signals"][idx] = {**self.tables["training_signals"][idx], **signal}
            return httpx.Response(200, json={"page_id":page["page_id"], "signals_written":len(signals)})
        except ValueError:
            self.tables = before
            return httpx.Response(500, text="Injected private database diagnostic")


SAMPLE_HTML = """<!DOCTYPE html>
<html lang="vi">
<head>
  <title>Tìm đối tác đào tạo Power BI</title>
  <meta property="article:published_time" content="2026-12-01T08:00:00Z" />
</head>
<body>
  <main>
    <h1>Thông báo tìm đối tác đào tạo Power BI</h1>
    <p>Chúng tôi đang tìm đơn vị đào tạo bên ngoài để đào tạo Power BI cho nhân viên.</p>
  </main>
</body>
</html>
"""


class _StubCrawler(WebsiteCrawler):
    def __init__(self, responses: dict[str, list[CrawledPage]]) -> None:
        super().__init__(CrawlerConfig(crawl_delay_seconds=0.0, max_pages_per_domain=5))
        self._responses = responses

    async def crawl_company(self, target: CompanyTarget) -> list[CrawledPage]:
        return self._responses.get(target.normalized_domain, [])


class TestSupabasePersistence(unittest.TestCase):
    def _make_store(self) -> tuple[_FakePostgREST, SupabaseCheckpointStore]:
        fake_db = _FakePostgREST()
        client = httpx.Client(transport=httpx.MockTransport(fake_db.handler))
        store = SupabaseCheckpointStore(
            supabase_url="https://example.supabase.co",
            service_role_key="test-service-key",
            client=client,
        )
        return fake_db, store

    def test_missing_credentials_raises(self) -> None:
        with self.assertRaises(SupabasePersistenceError):
            SupabaseRepository(supabase_url="", service_role_key="")

    def test_health_check_verifies_all_five_tables(self) -> None:
        _, store = self._make_store()
        status = store.health_check()
        self.assertEqual(
            set(status.keys()),
            {"companies", "website_pages", "scan_runs", "scan_run_companies", "training_signals"},
        )
        self.assertTrue(all(status.values()))

    def test_idempotent_upsert_companies_pages_signals_and_checkpoints(self) -> None:
        fake_db, store = self._make_store()
        target = CompanyTarget(
            company_id=build_company_id("abc.vn"),
            company_name="Công ty ABC",
            normalized_domain="abc.vn",
            official_url="https://abc.vn",
            verification_status="verified",
        )
        discovered = DiscoveredCompany(
            target=target,
            verification_reason="verified_http_and_site_name",
            industry="technology",
            discovery_query="đào tạo Power BI",
            source_url="https://abc.vn/tin-tuc",
        )
        # Upsert twice -> still only 1 company row
        store.upsert_company(discovered)
        store.upsert_company(discovered)
        self.assertEqual(len(fake_db.tables["companies"]), 1)
        fetched_co = store.get_company_by_domain("abc.vn")
        self.assertIsNotNone(fetched_co)
        self.assertEqual(fetched_co["verification_reason"], "verified_http_and_site_name")

        # Upsert scan run with companies_partial + processing_key
        summary = RunSummary(
            scan_run_id="run_test_1",
            status="partial",
            detection_version="rules-v1",
            processing_key="pk_abc123",
            companies_attempted=2,
            companies_succeeded=1,
            companies_partial=1,
        )
        store.upsert_scan_run(summary, trigger_type="manual", signals_count=1)
        saved_run = store.get_scan_run("run_test_1")
        self.assertIsNotNone(saved_run)
        self.assertEqual(saved_run["companies_partial"], 1)
        self.assertEqual(saved_run["processing_key"], "pk_abc123")

        # Mark company status -> read back via get_company_status & is_company_completed
        domain_res = DomainRunResult(
            company_id=target.company_id,
            normalized_domain="abc.vn",
            status="completed",
            processing_key="pk_abc123",
            pages_crawled=3,
            pages_processed=2,
        )
        store.mark_company_status("run_test_1", domain_res)
        self.assertTrue(store.is_company_completed("run_test_1", target.company_id))
        read_res = store.get_company_status("run_test_1", target.company_id)
        self.assertIsNotNone(read_res)
        self.assertEqual(read_res.processing_key, "pk_abc123")

        # Save ProcessedPage with validated signal -> persists website_pages + training_signals (evidence_text)
        quote = "Công ty ABC đang tìm kiếm đơn vị đào tạo bên ngoài Power BI cho nhân viên."
        page = ProcessedPage(
            page_id="pg_001",
            company_id=target.company_id,
            publisher_name=target.company_name,
            canonical_url="https://abc.vn/tin-tuc/dao-tao",
            page_title="Đào tạo Power BI",
            clean_text=quote,
            chunks=[ContentChunk(chunk_index=0, text=quote, char_start=0, char_end=len(quote), processing_status="classified")],
            content_hash=hashlib.sha256(quote.encode("utf-8")).hexdigest(),
            processing_status="classified",
            detection_version="rules-v1",
            processing_key="pk_abc123",
        )
        page.detection_output = RulesPageDetector(detection_version="rules-v1")(page)
        store.set_active_scan_run("run_test_1")
        store.save_processed_page(page)
        # Re-saving same page must be idempotent (no duplicate page or signal)
        store.save_processed_page(page)

        self.assertEqual(len(fake_db.tables["website_pages"]), 1)
        self.assertEqual(len(fake_db.tables["training_signals"]), 1)
        self.assertEqual(fake_db.tables["training_signals"][0]["evidence_text"], quote)

        cp = store.get_page_checkpoint(target.company_id, page.canonical_url)
        self.assertIsNotNone(cp)
        self.assertEqual(cp.processing_key, "pk_abc123")
        self.assertIsNotNone(cp.chunk_layout_hash)
        self.assertEqual(cp.processing_status, "classified")

    def test_end_to_end_pipeline_with_supabase_store_and_cross_run_resume(self) -> None:
        fake_db, store = self._make_store()
        company_id = build_company_id("abc.vn")
        crawler = _StubCrawler(
            {
                "abc.vn": [
                    CrawledPage(
                        company_id=company_id,
                        url="https://abc.vn/tin-tuc/dao-tao-power-bi",
                        canonical_url="https://abc.vn/tin-tuc/dao-tao-power-bi",
                        http_status=200,
                        raw_html=SAMPLE_HTML,
                    )
                ]
            }
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            # First run persists all 5 tables
            summary1, pages1, exit1 = asyncio.run(
                run_pipeline(
                    mode="urls",
                    urls=["https://abc.vn"],
                    scan_run_id="run_supa_1",
                    enable_detection=True,
                    enable_scoring=False,
                    output_dir=tmpdir,
                    checkpoint_store=store,
                    crawler=crawler,
                )
            )
            self.assertEqual(exit1, 0)
            self.assertEqual(summary1.status, "completed")
            self.assertEqual(len(pages1), 1)
            self.assertEqual(len(fake_db.tables["companies"]), 1)
            self.assertEqual(len(fake_db.tables["website_pages"]), 1)
            self.assertEqual(len(fake_db.tables["scan_runs"]), 1)
            self.assertEqual(len(fake_db.tables["scan_run_companies"]), 1)
            self.assertGreaterEqual(len(fake_db.tables["training_signals"]), 1)

            # Second run with SAME scan_run_id -> resumes from Supabase checkpoint (skipped!)
            summary2, pages2, exit2 = asyncio.run(
                run_pipeline(
                    mode="urls",
                    urls=["https://abc.vn"],
                    scan_run_id="run_supa_1",
                    enable_detection=True,
                    enable_scoring=False,
                    output_dir=tmpdir,
                    checkpoint_store=store,
                    crawler=crawler,
                )
            )
            self.assertEqual(exit2, 0)
            self.assertEqual(summary2.companies_skipped_resumed, 1)
            self.assertEqual(len(pages2), 0)

            # Third run with NEW scan_run_id -> reuses website_pages checkpoint (unchanged, no dupes!)
            summary3, pages3, exit3 = asyncio.run(
                run_pipeline(
                    mode="urls",
                    urls=["https://abc.vn"],
                    scan_run_id="run_supa_2",
                    enable_detection=True,
                    enable_scoring=False,
                    output_dir=tmpdir,
                    checkpoint_store=store,
                    crawler=crawler,
                )
            )
            self.assertEqual(exit3, 0)
            self.assertEqual(summary3.pages_unchanged, 1)
            self.assertEqual(len(pages3), 0)
            self.assertEqual(len(fake_db.tables["companies"]), 1)
            self.assertEqual(len(fake_db.tables["website_pages"]), 1)
            self.assertEqual(len(fake_db.tables["scan_runs"]), 2)


if __name__ == "__main__":
    unittest.main()
