"""T05 arithmetic, source binding and pipeline regression tests (no paid APIs)."""

import asyncio
import copy
import contextlib
import io
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app.contracts import CrawlerConfig
from app.detection import RulesPageDetector
from app.pipeline.orchestrator import InMemoryCheckpointStore, PipelineOrchestrator
from app.scoring import Scorer, ScoreAssessment, score_signal, scoring_fields
from app.scoring.engine import LOCAL_TZ, validate_page_scores
from test_detection_pipeline import OfflineCrawler, TARGET, processed

STAMP = datetime(2026, 12, 17, 12, tzinfo=LOCAL_TZ)
RUBRIC = ScoreAssessment(topic_fit="strong", evidence_quality="strong", company_scope="verified", reason="Reviewed scoring inputs")


def page_with_detection(text=None):
    page = processed() if text is None else processed(text)
    detector = RulesPageDetector()
    page.detection_version = detector.detection_version
    page.detection_output = detector(page)
    page.processing_status = "classified"
    return page


class ScoreCalculationTests(unittest.TestCase):
    def signal(self, text=None):
        from app.detection.schema import TrainingSignal
        return TrainingSignal.model_validate(page_with_detection(text).detection_output["signals"][0])

    def calculate(self, *, text=None, published=None, rubric=RUBRIC, stamp=STAMP):
        return score_signal(self.signal(text), rubric, signal_index=0, published_at=published, scored_at=stamp)

    def test_latest_weights_and_missing_date_zero(self):
        result = self.calculate()
        self.assertEqual(result.components.model_dump(), dict(intent_score=35, topic_fit_score=20,
            evidence_quality_score=20, freshness_score=0, company_fit_score=10))
        self.assertEqual(result.total_score, 85)
        self.assertEqual(result.score_band, "high")
        self.assertEqual(result.scoring_status, "needs_review")

    def test_all_freshness_boundaries(self):
        for days, points in [(0,15),(7,15),(8,12),(14,12),(15,9),(30,9),(31,6),(45,6),(46,3),(60,3),(61,0),(181,0)]:
            with self.subTest(days=days):
                published = (STAMP.date() - timedelta(days=days)).isoformat()
                self.assertEqual(self.calculate(published=published).components.freshness_score, points)

    def test_invalid_and_future_dates_are_not_missing_dates(self):
        for published in ["2026-12-18", "2026-02-30", "not-a-date", "2026-12-17T10:00:00"]:
            with self.subTest(published=published):
                result = self.calculate(published=published)
                self.assertEqual(result.scoring_status, "invalid")
                self.assertIsNone(result.total_score)

    def test_vietnam_calendar_boundary_and_aware_timestamp(self):
        stamp = datetime(2026,12,17,18,tzinfo=timezone.utc)  # 18 Dec in Vietnam
        result = self.calculate(published="2026-12-10T18:00:00Z", stamp=stamp)
        self.assertEqual(result.components.freshness_score, 15)  # 11 -> 18 Dec = 7 days
        with self.assertRaises(ValueError):
            self.calculate(stamp=STAMP.replace(tzinfo=None))

    def test_internal_and_workshop_weights(self):
        for text, points in [("Chúng tôi dự kiến đào tạo AI cho nhân viên.",28),
                             ("Chúng tôi dự kiến tổ chức workshop AI cho nhân viên.",18)]:
            with self.subTest(text=text):
                self.assertEqual(self.calculate(text=text).components.intent_score, points)

    def test_contextual_cap_is_applied_after_sum_without_relabeling(self):
        signal = self.signal("Chúng tôi đang triển khai AI trong vận hành.")
        original = signal.model_dump()
        result = score_signal(signal, RUBRIC, signal_index=0, published_at="2026-12-17", scored_at=STAMP)
        self.assertEqual(result.subtotal, 75)
        self.assertEqual(result.total_score, 39)
        self.assertEqual(result.score_band, "very_low")
        self.assertEqual(signal.model_dump(), original)
        self.assertIn("contextual_cap=39", result.score_explanation)

    def test_exclusions_never_receive_score(self):
        for text, rubric in [("We offer AI courses to customers.", RUBRIC),
                              (None, RUBRIC.model_copy(update={"company_scope":"excluded"}))]:
            result = self.calculate(text=text, rubric=rubric)
            self.assertEqual(result.scoring_status, "excluded")
            self.assertIsNone(result.total_score)
            self.assertIsNone(result.components)

    def test_company_scope_is_not_website_verification(self):
        for scope, points in [("verified",10),("partially_verified",5),("unverified",0)]:
            with self.subTest(scope=scope):
                result = self.calculate(rubric=RUBRIC.model_copy(update={"company_scope":scope}))
                self.assertEqual(result.components.company_fit_score, points)
                if scope != "verified":
                    self.assertIn("company_scope_" + scope, result.review_reasons)

    def test_rubric_points_and_evidence_gate(self):
        for fit, points in [("strong",20),("partial",12),("weak",5),("none",0)]:
            self.assertEqual(self.calculate(rubric=RUBRIC.model_copy(update={"topic_fit":fit})).components.topic_fit_score, points)
        for quality, points in [("strong",20),("good",14),("weak",7)]:
            self.assertEqual(self.calculate(rubric=RUBRIC.model_copy(update={"evidence_quality":quality})).components.evidence_quality_score, points)
        result = self.calculate(rubric=RUBRIC.model_copy(update={"evidence_quality":"invalid"}))
        self.assertEqual(result.scoring_status, "invalid")
        self.assertIsNone(result.total_score)

    def test_score_band_boundaries(self):
        internal = "Chúng tôi dự kiến đào tạo AI cho nhân viên."
        workshop = "Chúng tôi dự kiến tổ chức workshop AI cho nhân viên."
        for text, fit, quality, scope, published, total, band in [
            (None,"strong","good","verified",None,79,"medium"),
            (None,"strong","strong","partially_verified",None,80,"high"),
            (internal,"partial","good","partially_verified",None,59,"low"),
            (internal,"strong","weak","partially_verified",None,60,"medium"),
            (internal,"weak","weak","unverified",None,40,"low"),
            (workshop,"weak","weak","unverified","2026-11-30",39,"very_low"),
        ]:
            with self.subTest(total=total):
                rubric = ScoreAssessment(topic_fit=fit, evidence_quality=quality, company_scope=scope, reason="Boundary test")
                result = self.calculate(text=text, rubric=rubric, published=published)
                self.assertEqual((result.total_score, result.score_band), (total, band))


class ScoringIntegrationTests(unittest.TestCase):
    def test_sidecar_preserves_detection_and_projection_for_supabase(self):
        page = page_with_detection()
        original = copy.deepcopy(page.detection_output)
        page.scoring_output = Scorer()(page)
        self.assertEqual(page.detection_output, original)
        self.assertEqual(validate_page_scores(page.scoring_output, page), page.scoring_output)
        self.assertEqual(page.scoring_output["signals"][0]["components"]["company_fit_score"], 0)
        fields = scoring_fields(page, 0)
        self.assertEqual(fields["score"], 75)
        self.assertEqual(fields["score_band"], "medium")
        self.assertIn("scored_at", fields["score_explanation"])

    def test_tampered_or_wrong_page_score_rejected(self):
        page = page_with_detection()
        good = Scorer()(page)
        for field, value in [("page_id","another-page"),("content_hash","bad"),("detection_hash","bad")]:
            with self.subTest(field=field):
                payload = copy.deepcopy(good)
                payload[field] = value
                with self.assertRaises(ValueError):
                    validate_page_scores(payload, page)
        payload = copy.deepcopy(good)
        payload["signals"][0]["total_score"] = 0
        with self.assertRaises(ValueError):
            validate_page_scores(payload, page)

    def test_invalid_quote_is_not_scoreable(self):
        page = page_with_detection()
        page.detection_output["signals"][0]["evidence_text"] = "Fabricated evidence"
        with self.assertRaises(ValueError):
            Scorer()(page)

    def test_versioned_rubric_is_required(self):
        with self.assertRaises(ValueError):
            Scorer(assess=lambda page, signal: RUBRIC)
        self.assertNotEqual(Scorer().processing_version, Scorer(company_scopes={"c1":"verified"}).processing_version)

    def test_pipeline_saves_score_sidecar_and_resumes_without_rescoring(self):
        store = InMemoryCheckpointStore()
        pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(),
                                       checkpoint_store=store, on_processed_page=Scorer())
        summary, pages = asyncio.run(pipeline.run_batch([TARGET], scan_run_id="scored-run"))
        self.assertEqual(summary.status, "completed")
        stamp = pages[0].scoring_output["scored_at"]
        saved = store.get_page_checkpoint("c1", pages[0].canonical_url)
        self.assertEqual(saved.scoring_output["scored_at"], stamp)
        with patch("app.scoring.engine.utc_now", side_effect=AssertionError("Must reuse scores")):
            summary, _ = asyncio.run(pipeline.run_batch([TARGET], scan_run_id="next-run"))
        self.assertEqual(summary.pages_unchanged, 1)

    def test_scoring_version_or_scope_changes_reprocess_checkpoint(self):
        store = InMemoryCheckpointStore()
        for scorer in [Scorer(), Scorer(company_scopes={"c1":"verified"})]:
            pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(),
                checkpoint_store=store, on_processed_page=scorer)
            summary, pages = asyncio.run(pipeline.run_batch([TARGET], scan_run_id="scope-run"))
            self.assertEqual(summary.companies_skipped_resumed, 0)
            self.assertEqual(len(pages), 1)
        self.assertEqual(pages[0].scoring_output["signals"][0]["components"]["company_fit_score"], 10)

    def test_publisher_correction_invalidates_company_and_page_resume(self):
        store = InMemoryCheckpointStore()
        pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(),
                                       checkpoint_store=store, on_processed_page=Scorer())
        _, first = asyncio.run(pipeline.run_batch([TARGET], scan_run_id="name-correction"))
        corrected = TARGET.model_copy(update={"company_name":"Corrected publisher identity"})
        summary, second = asyncio.run(pipeline.run_batch([corrected], scan_run_id="name-correction"))
        self.assertEqual(summary.companies_skipped_resumed, 0)
        self.assertEqual(summary.pages_reprocessed, 1)
        self.assertNotEqual(first[0].processing_key, second[0].processing_key)

    def test_partial_page_does_not_receive_complete_score(self):
        config = CrawlerConfig(
            max_chunk_chars=200, max_chunks_per_page=1, crawl_delay_seconds=0)
        from test_detection_pipeline import raw_page
        crawler = OfflineCrawler([raw_page(text="Chúng tôi đào tạo AI cho nhân viên. " * 30)], config=config)
        pipeline = PipelineOrchestrator(crawler=crawler, detector=RulesPageDetector(), on_processed_page=Scorer())
        summary, pages = asyncio.run(pipeline.run_batch([TARGET]))
        self.assertEqual(summary.status, "partial")
        self.assertIsNone(pages[0].scoring_output)

    def test_full_cli_hook_exports_scores_in_artifact(self):
        from scripts.run_pipeline import run_pipeline
        from test_detection_pipeline import raw_page

        class Crawler(OfflineCrawler):
            async def crawl_company(self, target):
                page = raw_page()
                page.company_id = target.company_id
                return [page]

        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            summary, pages, code = asyncio.run(run_pipeline(urls=[TARGET.official_url], crawler=Crawler(), output_dir=tmp))
            self.assertEqual((summary.status, code), ("completed",0))
            payload = json.loads((Path(tmp)/"processed_pages.json").read_text(encoding="utf-8"))
            self.assertIsNotNone(payload["pages"][0]["scoring_output"])
            self.assertEqual(payload["pages"][0]["scoring_output"], pages[0].scoring_output)


if __name__ == "__main__":
    unittest.main()
