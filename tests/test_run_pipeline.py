"""Tests for scripts/run_pipeline.py full MVP pipeline CLI entrypoint."""

from __future__ import annotations

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.contracts import CompanyTarget, CrawledPage, CrawlerConfig
from app.crawling.crawler import WebsiteCrawler
from app.pipeline.orchestrator import InMemoryCheckpointStore
from scripts.run_pipeline import (
    DEFAULT_MAX_COMPANIES,
    build_targets_from_urls,
    filter_verified_targets,
    run_pipeline,
)

SAMPLE_TRAINING_HTML = """<!DOCTYPE html>
<html lang="vi">
<head>
  <title>Tìm đối tác đào tạo Power BI</title>
  <meta property="article:published_time" content="2026-12-01T08:00:00Z" />
</head>
<body>
  <main>
    <h1>Thông báo tìm đối tác đào tạo Power BI</h1>
    <p>Công ty ABC đang tìm kiếm đơn vị đào tạo bên ngoài để tổ chức khóa học Power BI cho 40 nhân viên trong tháng 1/2027.</p>
  </main>
</body>
</html>
"""


class _StubCrawler(WebsiteCrawler):
    def __init__(self, responses: dict[str, list[CrawledPage] | Exception]) -> None:
        super().__init__(CrawlerConfig(crawl_delay_seconds=0.0, max_pages_per_domain=5))
        self._responses = responses

    async def crawl_company(self, target: CompanyTarget) -> list[CrawledPage]:
        res = self._responses[target.normalized_domain]
        if isinstance(res, Exception):
            raise res
        return res


class TestRunPipelineCLI(unittest.TestCase):
    def test_filter_verified_targets_drops_unverified_and_caps(self) -> None:
        targets = [
            CompanyTarget(company_id=f"c{i}", company_name=f"C{i}", normalized_domain=f"c{i}.vn",
                          official_url=f"https://c{i}.vn",
                          verification_status="unverified" if i % 2 == 0 else "verified")
            for i in range(10)
        ]
        verified, skipped = filter_verified_targets(targets, max_companies=3)
        self.assertEqual(skipped, 5)
        self.assertEqual(len(verified), 3)
        self.assertTrue(all(t.verification_status == "verified" for t in verified))

    def test_build_targets_from_urls_deduplicates_domain(self) -> None:
        targets = build_targets_from_urls(
            ["https://fpt.com", "fpt.com/vi", "https://vng.com.vn"],
            max_companies=DEFAULT_MAX_COMPANIES,
        )
        self.assertEqual([t.normalized_domain for t in targets], ["fpt.com", "vng.com.vn"])
        self.assertTrue(all(t.verification_status == "verified" for t in targets))

    def test_end_to_end_pipeline_artifacts_isolation_and_resume(self) -> None:
        store = InMemoryCheckpointStore()
        crawler = _StubCrawler(
            {
                "abc.vn": [
                    CrawledPage(
                        company_id=build_targets_from_urls(["https://abc.vn"], max_companies=1)[0].company_id,
                        url="https://abc.vn/tin-tuc/dao-tao-power-bi",
                        canonical_url="https://abc.vn/tin-tuc/dao-tao-power-bi",
                        http_status=200,
                        raw_html=SAMPLE_TRAINING_HTML,
                    )
                ],
                "fail.vn": RuntimeError("Connection reset"),
            }
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            summary, pages, exit_code = asyncio.run(
                run_pipeline(
                    mode="urls",
                    urls=["https://abc.vn", "https://fail.vn"],
                    max_companies=30,
                    max_pages=15,
                    scan_run_id="run_e2e_1",
                    enable_detection=True,
                    enable_scoring=False,
                    output_dir=tmpdir,
                    checkpoint_store=store,
                    crawler=crawler,
                )
            )
            self.assertEqual(exit_code, 0)  # partial run (1 succeeded, 1 failed)
            self.assertEqual(summary.status, "partial")
            self.assertEqual(summary.companies_succeeded, 1)
            self.assertEqual(summary.companies_failed, 1)
            self.assertEqual(len(pages), 1)
            self.assertIsNotNone(pages[0].detection_output)

            out = Path(tmpdir)
            self.assertTrue((out / "run_summary.json").is_file())
            self.assertTrue((out / "processed_pages.json").is_file())
            self.assertTrue((out / "pipeline.log").is_file())
            summary_json = json.loads((out / "run_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary_json["scan_run_id"], "run_e2e_1")
            self.assertEqual(summary_json["limits"]["max_companies_per_run"], 30)
            self.assertEqual(summary_json["limits"]["max_pages_per_domain"], 15)

            # Resume same scan_run_id after fail.vn recovers -> abc.vn skipped!
            crawler._responses["fail.vn"] = []
            summary2, pages2, exit_code2 = asyncio.run(
                run_pipeline(
                    mode="urls",
                    urls=["https://abc.vn", "https://fail.vn"],
                    scan_run_id="run_e2e_1",
                    enable_detection=True,
                    enable_scoring=False,
                    output_dir=tmpdir,
                    checkpoint_store=store,
                    crawler=crawler,
                )
            )
            self.assertEqual(exit_code2, 0)
            self.assertEqual(summary2.status, "completed")
            self.assertEqual(summary2.companies_skipped_resumed, 1)
            self.assertEqual(summary2.companies_attempted, 1)
            self.assertEqual(len(pages2), 0)

    def test_use_supabase_requires_env_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with mock.patch.dict("os.environ", {"SUPABASE_URL": "", "SUPABASE_SERVICE_ROLE_KEY": ""}):
                with self.assertRaises(RuntimeError) as ctx:
                    asyncio.run(
                        run_pipeline(
                            mode="urls",
                            urls=["https://abc.vn"],
                            use_supabase=True,
                            output_dir=tmpdir,
                        )
                    )
                self.assertIn("SUPABASE_URL", str(ctx.exception))

    def test_discovery_mode_and_max_pages_cap(self) -> None:
        import httpx
        from app.discovery.serper import SearchResultItem

        class _FakeProvider:
            async def search(self, query: str, *, num: int = 10, gl: str = "vn", hl: str = "vi", industry: str = "general"):
                return [
                    SearchResultItem(title="ABC Corp | Trang chủ", link="https://abc.vn/about", query=query, industry=industry),
                    SearchResultItem(title="TopCV", link="https://www.topcv.vn/abc", query=query, industry=industry),
                ]

        def _verify_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                headers={"content-type": "text/html; charset=utf-8"},
                text="<html><head><title>ABC Corp - Trang chủ</title></head><body><h1>ABC Corp</h1></body></html>",
            )

        crawler = _StubCrawler({"abc.vn": []})
        with tempfile.TemporaryDirectory() as tmpdir:
            async def _exec():
                async with httpx.AsyncClient(transport=httpx.MockTransport(_verify_handler)) as verify_client:
                    return await run_pipeline(
                        mode="discovery",
                        max_companies=99,  # must cap at 30
                        max_pages=50,      # must cap at 15
                        enable_detection=False,
                        enable_scoring=False,
                        output_dir=tmpdir,
                        crawler=crawler,
                        discovery_provider=_FakeProvider(),
                        discovery_http_client=verify_client,
                    )

            summary, pages, exit_code = asyncio.run(_exec())
            self.assertEqual(exit_code, 0)
            self.assertEqual(summary.companies_attempted, 1)
            self.assertEqual(summary.companies_succeeded, 1)
            self.assertEqual(len(pages), 0)
            summary_json = json.loads((Path(tmpdir) / "run_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary_json["limits"]["max_companies_per_run"], 30)
            self.assertEqual(summary_json["limits"]["max_pages_per_domain"], 15)


if __name__ == "__main__":
    unittest.main()
