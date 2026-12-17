"""Scoring persistence/runner restart contract tests against a PostgREST test double.

These exercise client behavior and failure recovery, not an actual PostgreSQL DB.
"""

import asyncio
import copy
import unittest
from unittest.mock import patch

import httpx

from app.detection import RulesPageDetector
from app.persistence import SupabaseCheckpointStore, SupabasePersistenceError
from app.pipeline.orchestrator import PipelineOrchestrator
from app.scoring import Scorer
from test_detection_pipeline import OfflineCrawler, TARGET, TEXT, processed
from test_persistence import _FakePostgREST


class ScoringPersistenceTests(unittest.TestCase):
    def make_store(self, db=None, handler=None):
        db = db or _FakePostgREST()
        client = httpx.Client(transport=httpx.MockTransport(handler or db.handler))
        self.addCleanup(client.close)
        return db, SupabaseCheckpointStore(supabase_url="https://example.supabase.co",
                                          service_role_key="test-service-key", client=client)

    def page(self, text=TEXT, *, key="scope-and-config-v1", score=True):
        page = processed(text)
        page.processing_key = key
        detector = RulesPageDetector()
        page.detection_version = detector.detection_version
        page.detection_output = detector(page)
        page.processing_status = page.detection_output["processing_status"]
        if score:
            page.scoring_output = Scorer()(page)
        return page

    def test_sql_rows_and_checkpoint_keep_scores_separate_from_detection(self):
        db, store = self.make_store()
        page = self.page()
        detected = copy.deepcopy(page.detection_output)
        store.save_processed_page(page)
        checkpoint = store.get_page_checkpoint(page.company_id, page.canonical_url)
        self.assertEqual(checkpoint.scoring_output, page.scoring_output)
        self.assertEqual(db.tables["website_pages"][0]["detection_output"], detected)
        self.assertEqual(page.detection_output, detected)
        row = store.list_training_signals()[0]
        expected = page.scoring_output["signals"][0]
        self.assertEqual(row["score"], expected["total_score"])
        self.assertEqual(row["score_components"], expected["components"])
        self.assertEqual(row["score_explanation"]["scored_at"], page.scoring_output["scored_at"])
        self.assertEqual((row["content_hash"],row["processing_key"]), (page.content_hash,page.processing_key))
        self.assertEqual(db.tables["companies"][0]["verification_status"], "unverified")

    def test_new_runner_reuses_scores_and_original_timestamp(self):
        db, first_store = self.make_store()
        first = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(),
                                     checkpoint_store=first_store, on_processed_page=Scorer())
        summary, pages = asyncio.run(first.run_batch([TARGET], scan_run_id="first-run"))
        self.assertEqual(summary.status, "completed")
        stamp = pages[0].scoring_output["scored_at"]
        _, next_store = self.make_store(db)
        next_runner = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(),
                                          checkpoint_store=next_store, on_processed_page=Scorer())
        with patch("app.scoring.engine.utc_now", side_effect=AssertionError("Must reuse saved score")):
            summary, pages = asyncio.run(next_runner.run_batch([TARGET], scan_run_id="next-run"))
        self.assertEqual((summary.pages_unchanged, pages), (1,[]))
        self.assertEqual(db.tables["website_pages"][0]["scoring_output"]["scored_at"], stamp)
        self.assertEqual(len(db.tables["training_signals"]), 1)

    def test_signal_failure_rolls_back_page_and_all_preceding_signals(self):
        db, store = self.make_store()
        page = self.page(TEXT + "\n\nWe offer AI courses to customers.")
        self.assertEqual(len(page.detection_output["signals"]), 2)
        db.fail_rpc_after_signals = 1
        with self.assertRaises(SupabasePersistenceError):
            store.save_processed_page(page)
        self.assertEqual(db.tables["website_pages"], [])
        self.assertEqual(db.tables["training_signals"], [])
        self.assertIsNone(store.get_page_checkpoint(page.company_id, page.canonical_url))

    def test_failed_replacement_keeps_previous_checkpoint_and_scores(self):
        db, store = self.make_store()
        store.save_processed_page(self.page())
        before = copy.deepcopy((db.tables["website_pages"], db.tables["training_signals"]))
        db.fail_rpc_after_signals = 1
        with self.assertRaises(SupabasePersistenceError):
            store.save_processed_page(self.page(TEXT + "\n\nWe offer AI courses to customers.", key="new-config"))
        self.assertEqual((db.tables["website_pages"], db.tables["training_signals"]), before)

    def test_pipeline_failure_is_retryable_and_not_a_completed_company(self):
        db, store = self.make_store()
        db.fail_rpc_after_signals = 0
        pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(),
                                       checkpoint_store=store, on_processed_page=Scorer())
        first, pages = asyncio.run(pipeline.run_batch([TARGET], scan_run_id="retry-run"))
        self.assertEqual((first.status,pages), ("failed",[]))
        self.assertFalse(store.is_company_completed("retry-run",TARGET.company_id))
        db.fail_rpc_after_signals = None
        _, restarted = self.make_store(db)
        pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(),
                                       checkpoint_store=restarted, on_processed_page=Scorer())
        second, pages = asyncio.run(pipeline.run_batch([TARGET], scan_run_id="retry-run"))
        self.assertEqual(second.status,"completed")
        self.assertEqual(len(db.tables["training_signals"]), 1)

    def test_changed_scoring_scope_updates_score_without_duplicate_signal(self):
        db, store = self.make_store()
        for scope in ({}, {TARGET.company_id:"verified"}):
            pipeline = PipelineOrchestrator(crawler=OfflineCrawler(), detector=RulesPageDetector(),
                                           checkpoint_store=store, on_processed_page=Scorer(company_scopes=scope))
            summary, pages = asyncio.run(pipeline.run_batch([TARGET], scan_run_id="scope-run"))
            self.assertEqual(summary.companies_skipped_resumed, 0)
        self.assertEqual(len(db.tables["training_signals"]),1)
        row = store.list_training_signals()[0]
        self.assertEqual(row["score_components"]["company_fit_score"], 10)
        self.assertEqual(row["score"], pages[0].scoring_output["signals"][0]["total_score"])

    def test_invalid_source_score_or_nul_is_rejected_before_any_io(self):
        for kind in ("quote", "score", "nul", "legacy"):
            with self.subTest(kind=kind):
                db, store = self.make_store()
                page = self.page()
                if kind == "quote":
                    page.detection_output["signals"][0]["evidence_text"] = "Fabricated quotation"
                elif kind == "score":
                    page.scoring_output["signals"][0]["total_score"] = 1
                elif kind == "nul":
                    page.clean_text = "\x00" + page.clean_text
                else:
                    page.detection_output = {"signals":[]}
                with self.assertRaises(SupabasePersistenceError):
                    store.save_processed_page(page)
                self.assertEqual(db.requests, [])

    def test_literal_evidence_whitespace_is_not_stripped_on_save(self):
        db, store = self.make_store()
        page = self.page(" " + TEXT + " ", score=False)
        signal = page.detection_output["signals"][0]
        signal.update(evidence_text=page.clean_text, evidence_start=0, evidence_end=len(page.clean_text))
        page.scoring_output = Scorer()(page)
        store.save_processed_page(page)
        self.assertEqual(db.tables["training_signals"][0]["evidence_text"], page.clean_text)

    def test_disabling_scoring_clears_old_score_fields(self):
        db, store = self.make_store()
        store.save_processed_page(self.page())
        store.save_processed_page(self.page(key="detection-only", score=False))
        row = store.list_training_signals()[0]
        self.assertIsNone(row["score"])
        self.assertEqual(row["score_explanation"], {})
        self.assertIsNone(store.get_page_checkpoint("c1",self.page().canonical_url).scoring_output)

    def test_removed_signal_is_hidden_from_current_results_but_history_is_retained(self):
        db, store = self.make_store()
        store.save_processed_page(self.page())
        store.save_processed_page(self.page("General company information without a training activity."))
        self.assertEqual(store.list_training_signals(), [])
        self.assertEqual(len(store.list_training_signals(current_only=False)), 1)

    def test_missing_rpc_fails_without_fallback_or_secret_leak(self):
        db = _FakePostgREST()
        def handler(request):
            if "/rpc/" in request.url.path:
                return httpx.Response(404,text="private-key=must-not-appear; apply migration 003")
            return db.handler(request)
        _, store = self.make_store(db,handler)
        with self.assertRaises(SupabasePersistenceError) as caught:
            store.save_processed_page(self.page())
        self.assertNotIn("must-not-appear",str(caught.exception))
        self.assertEqual(db.tables["website_pages"], [])

    def test_same_quote_at_distinct_events_cannot_silently_collide_in_sql_identity(self):
        db, store = self.make_store()
        page = self.page(TEXT + "\n\n" + TEXT)
        self.assertEqual(len(page.detection_output["signals"]),2)
        with self.assertRaises(SupabasePersistenceError):
            store.save_processed_page(page)
        self.assertEqual(db.requests, [])


if __name__ == "__main__":
    unittest.main()
