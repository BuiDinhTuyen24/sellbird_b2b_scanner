"""H02 excerpt provenance/integrity tests, not assertions that draft labels are gold."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

import httpx

from pydantic import ValidationError

from app.detection.dataset import EvaluationSample, SampleSource
from scripts.collect_detection_samples import CaptureError, allowed_host, capture, excerpt_at, main

ROOT = Path(__file__).resolve().parents[1]


def sample_payload() -> dict:
    text = "Example company plans AI training for employees."
    return {
        "schema_version": "h02-excerpt-v1", "sample_id": "test-1",
        "source": {
            "sample_id": "test-1", "company_name": "Example", "group_id": "example",
            "official_domain": "example.com", "url": "https://example.com/news",
            "anchor": "Example company", "category": "positive", "language": "en",
            "proposed_labels": {"intent": "internal_training", "demand_status": "planned",
                "business_role": "buyer", "qualification": "potential_demand", "topics": ["TOP04"]},
            "annotation_reason": "Synthetic schema fixture.", "review_reasons": ["pending_review"],
        },
        "final_url": "https://example.com/news", "page_id": "page-1",
        "retrieved_at": "2026-12-16T10:00:00+00:00", "published_at": None,
        "source_content_hash": "a" * 64, "source_char_count": len(text) + 20,
        "snapshot_scope": "excerpt_only", "text": text,
        "excerpt_hash": hashlib.sha256(text.encode()).hexdigest(),
        "source_start": 10, "source_end": 10 + len(text),
        "robots_url": "https://example.com/robots.txt", "robots_http_status": 200,
        "annotation_status": "pending_pic_review", "split": "unassigned",
        "capture_method": "public_http_content_processor",
    }


class DatasetContractTests(unittest.TestCase):
    def test_roundtrip_keeps_excerpt_scope_and_pending_review(self) -> None:
        row = EvaluationSample.model_validate_json(json.dumps(sample_payload()))
        self.assertEqual(row.snapshot_scope, "excerpt_only")
        self.assertEqual(row.annotation_status, "pending_pic_review")
        expected = sample_payload()
        expected["source"].pop("anchor")
        self.assertEqual(row.model_dump(), expected)

    def test_draft_can_preserve_unresolved_labels_without_inventing_enums(self) -> None:
        row = sample_payload()
        row["source"]["proposed_labels"].update(intent=None, demand_status=None, qualification=None)
        self.assertIsNone(EvaluationSample.model_validate(row).source.proposed_labels.intent)
        row["source"]["proposed_labels"]["intent"] = "unknown"
        with self.assertRaises(ValidationError):
            EvaluationSample.model_validate(row)

    def test_cannot_self_approve_or_mark_drafts_as_holdout(self) -> None:
        for field, value in (("annotation_status", "approved"), ("split", "test"),
                             ("snapshot_scope", "full_page")):
            row = sample_payload()
            row[field] = value
            with self.subTest(field=field), self.assertRaises(ValidationError):
                EvaluationSample.model_validate(row)

    def test_hash_offsets_id_and_time_corruption_are_rejected(self) -> None:
        for field, value in (("excerpt_hash", "b" * 64), ("source_end", 999999),
                             ("sample_id", "wrong"), ("retrieved_at", "2026-12-16T10:00:00")):
            row = sample_payload()
            row[field] = value
            with self.subTest(field=field), self.assertRaises(ValidationError):
                EvaluationSample.model_validate(row)

    def test_source_and_final_urls_cannot_cross_publishers(self) -> None:
        for field, value in (("final_url", "https://example.com.evil.invalid/news"),
                             ("final_url", "http://example.com/news"),
                             ("robots_url", "https://other.invalid/robots.txt")):
            row = sample_payload()
            row[field] = value
            with self.subTest(field=field), self.assertRaises(ValidationError):
                EvaluationSample.model_validate(row)
        source = sample_payload()["source"]
        source["url"] = "https://example.com@evil.invalid/news"
        with self.assertRaises(ValidationError):
            SampleSource.model_validate(source)

    def test_duplicate_topics_and_long_excerpts_are_rejected(self) -> None:
        row = sample_payload()
        row["source"]["proposed_labels"]["topics"] *= 2
        with self.assertRaises(ValidationError):
            EvaluationSample.model_validate(row)
        row = sample_payload()
        row["text"] = "word " * 21
        row["source_char_count"] = 1000
        row["source_end"] = row["source_start"] + len(row["text"])
        row["excerpt_hash"] = hashlib.sha256(row["text"].encode()).hexdigest()
        with self.assertRaises(ValidationError):
            EvaluationSample.model_validate(row)


class CollectionHelpersTests(unittest.TestCase):
    def test_exact_bounded_excerpt_keeps_unicode_offsets(self) -> None:
        text = "Mở đầu.\n\nĐào tạo AI cho nhân viên. " + "words " * 50
        excerpt, start, end = excerpt_at(text, "đào tạo")
        self.assertEqual(text[start:end], excerpt)
        self.assertEqual(len(excerpt.split()), 18)

    def test_short_source_is_not_padded_or_rewritten(self) -> None:
        self.assertEqual(excerpt_at("AI training.", "AI"), ("AI training.", 0, 12))

    def test_missing_anchor_is_not_replaced_by_search_snippet(self) -> None:
        with self.assertRaisesRegex(CaptureError, "anchor_not_found"):
            excerpt_at("Some unrelated content.", "training")

    def test_contacts_in_excerpt_are_not_persisted(self) -> None:
        with self.assertRaisesRegex(CaptureError, "contact_in_excerpt"):
            excerpt_at("Training inquiries: staff@example.invalid", "Training")

    def test_publisher_host_boundary_and_https_are_enforced(self) -> None:
        self.assertTrue(allowed_host("https://news.example.com/page", "example.com"))
        for url in ("https://example.com.evil.invalid/page", "https://user@example.com/page", "http://example.com/page"):
            with self.subTest(url=url):
                self.assertFalse(allowed_host(url, "example.com"))


class CapturedDatasetIntegrityTests(unittest.TestCase):
    def test_real_rows_and_collection_failures_partition_source_manifest(self) -> None:
        seeds = [SampleSource.model_validate(row) for row in json.loads(
            (ROOT / "config/detection_sample_sources.json").read_text(encoding="utf-8"))]
        folder = ROOT / "tests/fixtures/detection"
        samples = [EvaluationSample.model_validate_json(line) for line in
                   (folder / "website_samples.jsonl").read_text(encoding="utf-8").splitlines()]
        report = json.loads((folder / "collection_report.json").read_text(encoding="utf-8"))
        sample_ids = {row.sample_id for row in samples}
        failed_ids = {row["sample_id"] for row in report["failures"]}
        self.assertEqual(len(sample_ids), len(samples))
        self.assertFalse(sample_ids & failed_ids)
        self.assertEqual(sample_ids | failed_ids, {seed.sample_id for seed in seeds})
        self.assertEqual(report["captured"], len(samples))
        self.assertEqual(report["attempted"], len(seeds))
        source_by_id = {source.sample_id: source for source in seeds}
        for sample in samples:
            self.assertEqual(sample.source.model_dump(), source_by_id[sample.sample_id].model_dump())

    def test_pilot_has_three_categories_and_grouping_but_no_gold_claim(self) -> None:
        rows = [EvaluationSample.model_validate_json(line) for line in
                (ROOT / "tests/fixtures/detection/website_samples.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual({row.source.category for row in rows}, {"positive", "negative", "ambiguous"})
        self.assertGreaterEqual(len({row.source.group_id for row in rows}), 2)
        for row in rows:
            self.assertEqual(row.annotation_status, "pending_pic_review")
            self.assertEqual(row.split, "unassigned")


class AppendCollectionTests(unittest.TestCase):
    def test_append_preserves_existing_capture_and_only_fetches_new_id(self):
        original = EvaluationSample.model_validate(sample_payload())
        added_raw = copy.deepcopy(sample_payload())
        added_raw["sample_id"] = added_raw["source"]["sample_id"] = "test-2"
        added_raw["source"]["url"] = added_raw["final_url"] = "https://example.com/second"
        added = EvaluationSample.model_validate(added_raw)
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            folder = Path(tmp)
            output, manifest = folder/"samples.jsonl", folder/"sources.json"
            output.write_text(original.model_dump_json()+"\n", encoding="utf-8")
            manifest.write_text(json.dumps([sample_payload()["source"],added_raw["source"]]), encoding="utf-8")
            with patch("sys.argv", ["collect", "--append", "--sources", str(manifest), "--output", str(output)]), \
                 patch("scripts.collect_detection_samples.capture", new_callable=AsyncMock, return_value=([added],[])) as fetch, \
                 contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(), 0)
            self.assertEqual([source.sample_id for source in fetch.call_args.args[0]], ["test-2"])
            rows = [EvaluationSample.model_validate_json(line) for line in output.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(rows[0].model_dump(), original.model_dump())
            self.assertEqual(len(rows), 2)
            report = json.loads((folder/"collection_report.json").read_text(encoding="utf-8"))
            self.assertEqual((report["preserved_captures"], report["fetch_attempted_this_run"]), (1,1))


class CollectionPolicyTests(unittest.IsolatedAsyncioTestCase):
    async def run_capture(self, handler):
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        with patch("scripts.collect_detection_samples.public_http_client", return_value=client), \
             patch("scripts.collect_detection_samples.asyncio.sleep", new_callable=AsyncMock), \
             contextlib.redirect_stdout(io.StringIO()):
            return await capture([SampleSource.model_validate(sample_payload()["source"])])

    async def test_disallowed_source_is_never_requested(self) -> None:
        requested = []

        def handler(request):
            requested.append(request.url.path)
            return httpx.Response(200, text="User-agent: *\nDisallow: /news")

        samples, failures = await self.run_capture(handler)
        self.assertEqual(requested, ["/robots.txt"])
        self.assertEqual(samples, [])
        self.assertEqual(failures[0]["error_code"], "blocked_robots")

    async def test_redirect_does_not_bypass_disallow(self) -> None:
        requested = []

        def handler(request):
            requested.append(request.url.path)
            if request.url.path == "/robots.txt":
                return httpx.Response(200, text="User-agent: *\nDisallow: /private")
            return httpx.Response(302, headers={"location": "/private/training"})

        samples, failures = await self.run_capture(handler)
        self.assertEqual(samples, [])
        self.assertEqual(requested, ["/robots.txt", "/news"])
        self.assertEqual(failures[0]["error_code"], "blocked_robots_redirect")

    async def test_unknown_robots_policy_does_not_fetch_page(self) -> None:
        requested = []

        def handler(request):
            requested.append(request.url.path)
            return httpx.Response(503, text="unavailable")

        _, failures = await self.run_capture(handler)
        self.assertEqual(requested, ["/robots.txt"])
        self.assertEqual(failures[0]["error_code"], "robots_unavailable_http_503")

    async def test_forbidden_page_is_logged_without_retry_or_workaround(self) -> None:
        requested = []

        def handler(request):
            requested.append(request.url.path)
            return httpx.Response(404 if request.url.path == "/robots.txt" else 403)

        samples, failures = await self.run_capture(handler)
        self.assertEqual(samples, [])
        self.assertEqual(requested, ["/robots.txt", "/news"])
        self.assertEqual(failures[0]["error_code"], "page_http_403")


if __name__ == "__main__":
    unittest.main()
