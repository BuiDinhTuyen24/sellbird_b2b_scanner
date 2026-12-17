"""H07 offline integration/regression tests, with no Supabase or model credentials."""

from __future__ import annotations

import asyncio
from collections import Counter
import contextlib
import copy
import hashlib
import html
import io
import json
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from app.contracts import CompanyTarget, ContentChunk, CrawledPage, CrawlerConfig, ProcessedPage
from app.crawling.crawler import WebsiteCrawler
from app.detection import RulesPageDetector, assess_rules, validate_detection_output
from app.detection.candidates import ChunkAssessment
from app.detection.schema import DetectionOutputV2
from app.detection.validation import DetectionValidationError
from app.pipeline.orchestrator import InMemoryCheckpointStore, PipelineOrchestrator, serialize_run_output

TEXT = "Chúng tôi tìm đối tác bên ngoài đào tạo AI cho nhân viên."
TARGET = CompanyTarget(company_id="c1", company_name="Example", normalized_domain="example.com",
                       official_url="https://example.com")


def processed(text: str = TEXT) -> ProcessedPage:
    return ProcessedPage(
        page_id="page-1", company_id="c1", canonical_url="https://example.com/news",
        clean_text=text, content_hash=hashlib.sha256(" ".join(text.split()).encode()).hexdigest(),
        chunks=[ContentChunk(chunk_index=0, text=text, char_start=0, char_end=len(text))],
    )


def raw_page(path: str = "/news", text: str = TEXT) -> CrawledPage:
    return CrawledPage(company_id="c1", url="https://example.com" + path,
                       canonical_url="https://example.com" + path, http_status=200,
                       raw_html="<html><body><main><p>" + html.escape(text) + "</p></main></body></html>")


class OfflineCrawler(WebsiteCrawler):
    def __init__(self, pages=None, config=None):
        super().__init__(config or CrawlerConfig(crawl_delay_seconds=0))
        self.pages = pages if pages is not None else [raw_page()]
        self.calls = 0

    async def crawl_company(self, target):
        self.calls += 1
        return [page.model_copy(deep=True) for page in self.pages]


class PageEngineTests(unittest.TestCase):
    def test_rules_page_preserves_review_without_publishing(self) -> None:
        page = processed()
        output = RulesPageDetector()(page)
        self.assertEqual(output["schema_version"], "detection-output-v2")
        self.assertEqual(output["processing_status"], "classified")
        self.assertEqual(output["signals"][0]["review_status"], "needs_review")
        self.assertIsNone(output["signals"][0]["confidence"])
        self.assertEqual(page.chunks[0].processing_status, "pending")

    def test_review_only_chunk_is_not_a_silent_negative(self) -> None:
        output = RulesPageDetector()(processed("Some company information without training details."))
        self.assertEqual(output["processing_status"], "classified")
        self.assertEqual(output["signals"], [])
        self.assertTrue(output["chunk_reviews"][0]["review_reasons"])
        self.assertFalse(output["errors"])

    def test_v2_review_indices_and_layout_are_validated(self) -> None:
        page = processed("Company overview without a determinable intent.")
        detector = RulesPageDetector()
        original = detector(page)
        payload = copy.deepcopy(original)
        payload["chunk_reviews"][0]["chunk_index"] = 9
        with self.assertRaises(ValidationError):
            DetectionOutputV2.model_validate(payload)
        payload = copy.deepcopy(original)
        payload["chunk_layout_hash"] = "a" * 64
        with self.assertRaisesRegex(DetectionValidationError, "chunk_layout_mismatch"):
            validate_detection_output(payload, page, expected_detection_version=detector.detection_version)

    def test_v1_can_still_be_read(self) -> None:
        page = processed()
        output = RulesPageDetector()(page)
        for field in ("chunk_reviews", "chunk_layout_hash", "processing_key"):
            del output[field]
        output["schema_version"] = "detection-output-v1"
        result = validate_detection_output(output, page, expected_detection_version=output["detection_version"])
        self.assertEqual(result.schema_version, "detection-output-v1")

    def test_failed_chunk_resumes_without_repeating_successful_chunk(self) -> None:
        page = processed(TEXT + "\n\n" + TEXT)
        split = len(TEXT) + 2
        page.chunks = [ContentChunk(chunk_index=0, text=TEXT, char_start=0, char_end=len(TEXT)),
                       ContentChunk(chunk_index=1, text=TEXT, char_start=split, char_end=len(page.clean_text))]
        calls = Counter()

        def assessor(source, index):
            calls[index] += 1
            if index == 1 and calls[index] == 1:
                raise TimeoutError("provider secret must not be logged")
            return assess_rules(source, index)

        detector = RulesPageDetector(assessor=assessor, detection_version="resume-v1")
        first = detector(page)
        self.assertEqual(first["processing_status"], "failed")
        self.assertEqual(len(first["signals"]), 1)
        self.assertEqual(first["errors"][0]["error_code"], "detector_timeout")
        second = detector.detect(page, previous_output=first)
        self.assertEqual(second["processing_status"], "classified")
        self.assertEqual(calls, {0: 1, 1: 2})
        self.assertEqual(len(second["signals"]), 2)  # Distinct source spans are not guessed to be one event.
        self.assertNotIn("provider secret", json.dumps(first))

    def test_duplicate_overlap_observations_do_not_duplicate_signal(self) -> None:
        page = processed()
        page.chunks.append(ContentChunk(chunk_index=1, text=TEXT, char_start=0, char_end=len(TEXT)))
        output = RulesPageDetector()(page)
        self.assertEqual(len(output["signals"]), 1)
        self.assertEqual(output["signals"][0]["chunk_indexes"], [0, 1])

    def test_conflicting_overlap_labels_are_reviewed_instead_of_guessed(self) -> None:
        page = processed()
        page.chunks.append(ContentChunk(chunk_index=1, text=TEXT, char_start=0, char_end=len(TEXT)))

        def assessor(source, index):
            assessment = assess_rules(source, index).model_dump()
            if index == 1:
                assessment["signals"][0].update(intent="internal_training", qualification="potential_demand")
            return assessment

        output = RulesPageDetector(assessor=assessor, detection_version="conflict-v1")(page)
        self.assertEqual(output["signals"], [])
        self.assertEqual(len(output["chunk_reviews"]), 2)
        self.assertTrue(all("conflicting_labels" in review["review_reasons"][0] for review in output["chunk_reviews"]))

    def test_changed_whitespace_invalidates_cache_even_when_normalized_hash_matches(self) -> None:
        calls = []

        def assessor(page, index):
            calls.append(index)
            return ChunkAssessment(signals=[], review_reasons=["not_resolved"])

        detector = RulesPageDetector(assessor=assessor, detection_version="layout-v1")
        first_page = processed()
        old = detector(first_page)
        new_page = processed(TEXT.replace(" ", "  "))
        self.assertEqual(first_page.content_hash, new_page.content_hash)
        detector.detect(new_page, previous_output=old)
        self.assertEqual(len(calls), 2)

    def test_custom_assessor_must_have_explicit_version(self) -> None:
        with self.assertRaisesRegex(ValueError, "explicit detection version"):
            RulesPageDetector(assessor=lambda page, index: None)

    def test_bad_assessor_output_is_failure_not_a_negative(self) -> None:
        detector = RulesPageDetector(assessor=lambda page, index: {}, detection_version="invalid-v1")
        output = detector(processed())
        self.assertEqual(output["processing_status"], "failed")
        self.assertEqual(output["signals"], [])
        self.assertEqual(output["errors"][0]["error_code"], "invalid_detection_schema")


class PipelineIntegrationTests(unittest.TestCase):
    def test_unverified_company_cannot_crawl_or_reuse_completed_checkpoint(self) -> None:
        crawler = OfflineCrawler()
        store = InMemoryCheckpointStore()
        pipeline = PipelineOrchestrator(crawler=crawler, detector=RulesPageDetector(), checkpoint_store=store)
        for with_checkpoint in (False, True):
            with self.subTest(with_checkpoint=with_checkpoint):
                run = f"verification-{with_checkpoint}"
                if with_checkpoint:
                    asyncio.run(pipeline.run_batch([TARGET], scan_run_id=run))
                calls_before = crawler.calls
                saved_before = len(store.saved_pages)
                unverified = TARGET.model_copy(update={"verification_status": "unverified"})
                summary, pages = asyncio.run(pipeline.run_batch([unverified], scan_run_id=run))
                self.assertEqual(crawler.calls, calls_before)
                self.assertEqual(len(store.saved_pages), saved_before)
                self.assertEqual(pages, [])
                self.assertEqual(summary.status, "failed")
                self.assertEqual(summary.companies_attempted, 1)
                self.assertEqual(summary.companies_failed, 1)
                self.assertEqual(summary.companies_skipped_resumed, 0)
                self.assertEqual(summary.domain_results[0].error, "company_unverified")
                self.assertEqual(store.get_company_status(run, "c1").status, "failed")

    def test_unverified_company_does_not_stop_verified_company_in_batch(self) -> None:
        crawler = OfflineCrawler()
        pipeline = PipelineOrchestrator(crawler=crawler, detector=RulesPageDetector())
        unverified = TARGET.model_copy(update={"company_id": "unverified", "verification_status": "unverified"})
        summary, pages = asyncio.run(pipeline.run_batch([unverified, TARGET]))
        self.assertEqual(crawler.calls, 1)
        self.assertEqual(summary.status, "partial")
        self.assertEqual(summary.companies_failed, 1)
        self.assertEqual(summary.companies_succeeded, 1)
        self.assertEqual(len(pages), 1)
        self.assertTrue(all(page.company_id == TARGET.company_id for page in pages))

    def run_pipeline(self, pipeline, run="run-1"):
        return asyncio.run(pipeline.run_batch([TARGET], scan_run_id=run))

    def test_end_to_end_content_detection_validation_and_store(self) -> None:
        store = InMemoryCheckpointStore()
        detector = RulesPageDetector()
        pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=detector, checkpoint_store=store)
        summary, pages = self.run_pipeline(pipeline)
        self.assertEqual(summary.status, "completed")
        self.assertEqual(pages[0].processing_status, "classified")
        self.assertEqual(store.saved_pages[0].detection_output["signals"][0]["intent"], "looking_for_provider")
        checkpoint = store.get_page_checkpoint("c1", pages[0].canonical_url)
        self.assertEqual(checkpoint.processing_key, pages[0].processing_key)
        self.assertEqual(checkpoint.detection_output["processing_key"], pages[0].processing_key)
        self.assertIn("chunk_reviews", serialize_run_output(summary, pages))

    def test_same_run_resumes_completed_company_without_recrawl(self) -> None:
        crawler = OfflineCrawler()
        store = InMemoryCheckpointStore()
        pipeline = PipelineOrchestrator(crawler=crawler, detector=RulesPageDetector(), checkpoint_store=store)
        self.run_pipeline(pipeline)
        summary, pages = self.run_pipeline(pipeline)
        self.assertEqual(crawler.calls, 1)
        self.assertEqual(summary.companies_skipped_resumed, 1)
        self.assertEqual(pages, [])

    def test_new_run_reuses_only_successfully_validated_page(self) -> None:
        store = InMemoryCheckpointStore()
        pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(), checkpoint_store=store)
        self.run_pipeline(pipeline)
        summary, pages = self.run_pipeline(pipeline, "run-2")
        self.assertEqual(summary.pages_unchanged, 1)
        self.assertEqual(pages, [])
        self.assertEqual(len(store.saved_pages), 1)

    def test_processing_only_run_cannot_hide_detection_in_same_run(self) -> None:
        store = InMemoryCheckpointStore()
        crawler = OfflineCrawler()
        self.run_pipeline(PipelineOrchestrator(crawler=crawler, checkpoint_store=store))
        detector = RulesPageDetector(detection_version="rules-v1")
        summary, pages = self.run_pipeline(PipelineOrchestrator(crawler=crawler, detector=detector, checkpoint_store=store))
        self.assertEqual(summary.companies_skipped_resumed, 0)
        self.assertEqual(pages[0].processing_status, "classified")

    def test_version_change_reprocesses_even_in_same_scan_run(self) -> None:
        store = InMemoryCheckpointStore()
        crawler = OfflineCrawler()
        self.run_pipeline(PipelineOrchestrator(crawler=crawler, detector=RulesPageDetector(detection_version="rules-a"), checkpoint_store=store))
        pipeline = PipelineOrchestrator(crawler=crawler, detector=RulesPageDetector(detection_version="rules-b"), checkpoint_store=store)
        summary, pages = self.run_pipeline(pipeline)
        self.assertEqual(summary.companies_skipped_resumed, 0)
        self.assertEqual(summary.pages_reprocessed, 1)
        self.assertEqual(pages[0].detection_version, "rules-b")

    def test_chunk_policy_change_reprocesses_even_if_layout_happens_to_match(self) -> None:
        store = InMemoryCheckpointStore()
        self.run_pipeline(PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(), checkpoint_store=store))
        config = CrawlerConfig(max_chunk_chars=200, crawl_delay_seconds=0)
        summary, pages = self.run_pipeline(PipelineOrchestrator(crawler=OfflineCrawler(config=config),
            detector=RulesPageDetector(), checkpoint_store=store))
        self.assertEqual(summary.companies_skipped_resumed, 0)
        self.assertEqual(summary.pages_reprocessed, 1)
        self.assertEqual(len(pages), 1)

    def test_invalid_legacy_dict_never_marks_page_classified(self) -> None:
        for callback in (lambda page: {}, lambda page: {"intent": "looking_for_provider"}):
            store = InMemoryCheckpointStore()
            pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=callback, checkpoint_store=store)
            summary, pages = self.run_pipeline(pipeline)
            self.assertEqual(summary.status, "failed")
            self.assertEqual(pages[0].processing_status, "failed")
            self.assertEqual(store.get_company_status("run-1", "c1").status, "failed")

    def test_wrong_quote_from_callback_is_not_saved_as_success(self) -> None:
        detector = RulesPageDetector(detection_version="callback-v1")

        def wrong_quote(page):
            output = detector(page)
            output["signals"][0]["evidence_text"] = "Fabricated budget and contact"
            return output

        summary, pages = self.run_pipeline(PipelineOrchestrator(crawler=OfflineCrawler(), detector=wrong_quote,
                                                              detection_version="callback-v1"))
        self.assertEqual(summary.status, "failed")
        self.assertEqual(pages[0].detection_output["signals"], [])
        self.assertNotIn("Fabricated", json.dumps(pages[0].detection_output))

    def test_failed_chunk_retried_after_recreating_pipeline_with_same_store(self) -> None:
        store = InMemoryCheckpointStore()
        crawler = OfflineCrawler()
        calls = Counter()

        def assessor(page, index):
            calls[index] += 1
            if calls[index] == 1:
                raise TimeoutError("secret api key")
            return assess_rules(page, index)

        detector = RulesPageDetector(assessor=assessor, detection_version="retry-v1")
        first, _ = self.run_pipeline(PipelineOrchestrator(crawler=crawler, detector=detector, checkpoint_store=store))
        second, pages = self.run_pipeline(PipelineOrchestrator(crawler=crawler, detector=detector, checkpoint_store=store))
        self.assertEqual(first.status, "failed")
        self.assertEqual(second.status, "completed")
        self.assertEqual(second.companies_skipped_resumed, 0)
        self.assertEqual(pages[0].processing_status, "classified")
        self.assertEqual(calls[0], 2)

    def test_page_error_does_not_stop_other_pages_in_company(self) -> None:
        detector = RulesPageDetector(detection_version="pages-v1")

        def callback(page):
            if page.canonical_url.endswith("/bad"):
                raise RuntimeError("secret")
            return detector(page)

        summary, pages = self.run_pipeline(PipelineOrchestrator(crawler=OfflineCrawler([
            raw_page("/bad"), raw_page("/good")]), detector=callback, detection_version="pages-v1"))
        self.assertEqual(summary.status, "partial")
        self.assertEqual(summary.domain_results[0].status, "partial")
        self.assertEqual(summary.companies_partial, 1)
        self.assertEqual(summary.companies_failed, 0)
        self.assertEqual([p.processing_status for p in pages], ["failed", "classified"])

    def test_save_failure_cannot_mark_company_completed(self) -> None:
        class FailOnceStore(InMemoryCheckpointStore):
            fail = True

            def save_processed_page(self, page):
                if self.fail:
                    self.fail = False
                    raise RuntimeError("DB secret")
                super().save_processed_page(page)

        store = FailOnceStore()
        pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(), checkpoint_store=store)
        first, pages = self.run_pipeline(pipeline)
        self.assertEqual(first.status, "failed")
        self.assertEqual(pages, [])
        self.assertEqual(store.saved_pages, [])
        second, pages = self.run_pipeline(pipeline)
        self.assertEqual(second.status, "completed")
        self.assertEqual(len(pages), 1)

    def test_downstream_failure_retries_callback_without_rerunning_good_chunks(self) -> None:
        calls = Counter()

        def assessor(page, index):
            calls["assessor"] += 1
            return assess_rules(page, index)

        def downstream(page):
            calls["downstream"] += 1
            if calls["downstream"] == 1:
                raise RuntimeError("token=private")

        store = InMemoryCheckpointStore()
        pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), checkpoint_store=store,
            detector=RulesPageDetector(assessor=assessor, detection_version="downstream-v1"),
            on_processed_page=downstream)
        first, pages = self.run_pipeline(pipeline)
        self.assertEqual(first.status, "failed")
        self.assertEqual(pages[0].detection_output["errors"][-1]["error_code"], "downstream_callback_failed")
        second, _ = self.run_pipeline(pipeline)
        self.assertEqual(second.status, "completed")
        self.assertEqual(calls, {"assessor": 1, "downstream": 2})
        self.assertNotIn("private", serialize_run_output(first, pages))

    def test_truncated_pages_remain_partial_and_are_not_skipped_on_resume(self) -> None:
        config = CrawlerConfig(max_chunk_chars=200, max_chunks_per_page=1, crawl_delay_seconds=0)
        crawler = OfflineCrawler([raw_page(text=TEXT * 20)], config=config)
        pipeline = PipelineOrchestrator(crawler=crawler, detector=RulesPageDetector())
        first, pages = self.run_pipeline(pipeline)
        self.assertEqual(first.status, "partial")
        self.assertEqual(pages[0].processing_status, "partial_truncated")
        second, _ = self.run_pipeline(pipeline)
        self.assertEqual(second.companies_skipped_resumed, 0)
        self.assertEqual(second.status, "partial")

    def test_returned_pages_cannot_mutate_saved_checkpoint(self) -> None:
        store = InMemoryCheckpointStore()
        pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(), checkpoint_store=store)
        _, pages = self.run_pipeline(pipeline)
        pages[0].detection_output["signals"].clear()
        checkpoint = store.get_page_checkpoint("c1", pages[0].canonical_url)
        self.assertEqual(len(checkpoint.detection_output["signals"]), 1)
        checkpoint.detection_output["signals"].clear()
        self.assertEqual(len(store.get_page_checkpoint("c1", pages[0].canonical_url).detection_output["signals"]), 1)

    def test_downstream_cannot_mutate_trusted_source_or_payload(self) -> None:
        def downstream(page):
            page.clean_text = "not the real source"
            page.detection_output["signals"].clear()

        _, pages = self.run_pipeline(PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(),
                                                        on_processed_page=downstream))
        self.assertIn("đối tác", pages[0].clean_text)
        self.assertEqual(len(pages[0].detection_output["signals"]), 1)

    def test_corrupted_checkpoint_is_reprocessed_instead_of_trusted(self) -> None:
        store = InMemoryCheckpointStore()
        pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(), checkpoint_store=store)
        _, pages = self.run_pipeline(pipeline)
        store._page_checkpoints[("c1", pages[0].canonical_url)].detection_output = {}
        summary, pages = self.run_pipeline(pipeline, "run-2")
        self.assertEqual(summary.pages_unchanged, 0)
        self.assertEqual(summary.pages_reprocessed, 1)
        self.assertEqual(pages[0].processing_status, "classified")

    def test_empty_extracted_source_is_failure_not_a_negative(self) -> None:
        summary, pages = self.run_pipeline(PipelineOrchestrator(crawler=OfflineCrawler([raw_page(text="")]),
                                                               detector=RulesPageDetector()))
        self.assertEqual(summary.status, "failed")
        self.assertEqual(pages[0].processing_status, "failed")
        self.assertIsNone(pages[0].detection_output)

    def test_adding_or_versioning_downstream_callback_does_not_skip_its_work(self) -> None:
        store = InMemoryCheckpointStore()
        crawler = OfflineCrawler()
        calls = []
        self.run_pipeline(PipelineOrchestrator(crawler=crawler, detector=RulesPageDetector(), checkpoint_store=store))
        for version in ("persist-v1", "persist-v2"):
            pipeline = PipelineOrchestrator(crawler=crawler, detector=RulesPageDetector(), checkpoint_store=store,
                on_processed_page=lambda page: calls.append(page.page_id), downstream_version=version)
            summary, _ = self.run_pipeline(pipeline)
            self.assertEqual(summary.companies_skipped_resumed, 0)
        self.assertEqual(len(calls), 2)

    def test_failed_chunk_resume_through_pipeline_reuses_successful_chunks(self) -> None:
        calls = Counter()

        def assessor(page, index):
            calls[index] += 1
            if index == max(chunk.chunk_index for chunk in page.chunks) and calls[index] == 1:
                raise TimeoutError()
            return ChunkAssessment(signals=[], review_reasons=["needs_context_review"])

        crawler = OfflineCrawler([raw_page(text=TEXT * 10)], config=CrawlerConfig(max_chunk_chars=200))
        store = InMemoryCheckpointStore()
        detector = RulesPageDetector(assessor=assessor, detection_version="multi-retry-v1")
        first, pages = self.run_pipeline(PipelineOrchestrator(crawler=crawler, detector=detector, checkpoint_store=store))
        self.assertEqual(first.status, "failed")
        before = calls.copy()
        failed_index = pages[0].detection_output["errors"][0]["chunk_index"]
        second, pages = self.run_pipeline(PipelineOrchestrator(crawler=crawler, detector=detector, checkpoint_store=store))
        self.assertEqual(second.status, "completed")
        for index, count in before.items():
            self.assertEqual(calls[index], count + (index == failed_index))
        self.assertEqual(len(pages[0].detection_output["chunk_reviews"]), len(pages[0].chunks))

    def test_storage_outage_for_one_company_does_not_stop_other_companies(self) -> None:
        class Store(InMemoryCheckpointStore):
            def mark_company_status(self, run, result):
                if result.company_id == "c1":
                    raise RuntimeError("secret credentials")
                super().mark_company_status(run, result)

        class Crawler(OfflineCrawler):
            async def crawl_company(self, target):
                page = raw_page()
                page.company_id = target.company_id
                return [page]

        other = TARGET.model_copy(update={"company_id": "c2"})
        pipeline = PipelineOrchestrator(crawler=Crawler(), detector=RulesPageDetector(), checkpoint_store=Store())
        summary, pages = asyncio.run(pipeline.run_batch([TARGET, other]))
        self.assertEqual(summary.status, "partial")
        self.assertEqual([result.status for result in summary.domain_results], ["failed", "completed"])
        self.assertEqual(len(pages), 1)
        self.assertNotIn("credentials", serialize_run_output(summary, pages))

    def test_crawler_cannot_attach_another_company_or_domain(self) -> None:
        for field, value in (("company_id", "another-company"), ("canonical_url", "https://another.invalid/news")):
            page = raw_page()
            setattr(page, field, value)
            summary, pages = self.run_pipeline(PipelineOrchestrator(crawler=OfflineCrawler([page]), detector=RulesPageDetector()))
            self.assertEqual(summary.status, "failed")
            self.assertEqual(pages, [])
            self.assertIn("crawler_source_mismatch", summary.domain_results[0].error)

    def test_cli_detect_rules_uses_the_validated_pipeline_without_network(self) -> None:
        from scripts.crawl_sample import _run

        class Crawler(OfflineCrawler):
            async def crawl_company(self, target):
                page = raw_page()
                page.company_id = target.company_id
                return [page]

        stdout = io.StringIO()
        with patch("scripts.crawl_sample.WebsiteCrawler", Crawler), contextlib.redirect_stdout(stdout):
            exit_code = asyncio.run(_run(["https://example.com"], 1, 0, detect_rules=True))
        result = json.loads(stdout.getvalue())
        self.assertEqual(exit_code, 0)
        self.assertEqual(result["pages"][0]["detection_output"]["schema_version"], "detection-output-v2")
        self.assertEqual(result["pages"][0]["detection_output"]["signals"][0]["review_status"], "needs_review")

    def test_old_store_without_scoped_company_metadata_uses_page_validation(self) -> None:
        class LegacyStore:
            def __init__(self):
                self.inner = InMemoryCheckpointStore()

            def get_page_checkpoint(self, company, url):
                return self.inner.get_page_checkpoint(company, url)

            def save_processed_page(self, page):
                self.inner.save_processed_page(page)

            def mark_company_status(self, run, result):
                self.inner.mark_company_status(run, result)

            def is_company_completed(self, run, company):
                return True  # This unscoped legacy hint must not hide work.

        crawler = OfflineCrawler()
        pipeline = PipelineOrchestrator(crawler=crawler, detector=RulesPageDetector(), checkpoint_store=LegacyStore())
        self.run_pipeline(pipeline)
        summary, pages = self.run_pipeline(pipeline)
        self.assertEqual(crawler.calls, 2)
        self.assertEqual(summary.companies_skipped_resumed, 0)
        self.assertEqual(summary.pages_unchanged, 1)
        self.assertEqual(pages, [])


if __name__ == "__main__":
    unittest.main()
