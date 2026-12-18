"""Run diagnostics must not confuse technical completion with business acceptance."""

import asyncio
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest

from app.contracts import RunSummary
from app.detection.run_quality import summarize_run_quality
from app.scoring import Scorer
from scripts.run_pipeline import load_company_targets, run_pipeline
from test_detection_pipeline import TARGET
from test_run_pipeline import _StubCrawler, SAMPLE_TRAINING_HTML
from test_scoring import page_with_detection
from app.contracts import CrawledPage


class RunQualityTests(unittest.TestCase):
    def result(self, page):
        return summarize_run_quality(RunSummary(scan_run_id="qa-run"), [page])

    def test_grounded_signal_with_score_is_still_pending_business_review(self):
        page = page_with_detection()
        page.publisher_name = "Example"
        page.scoring_output = Scorer()(page)
        result = self.result(page)
        self.assertEqual(result["counts"]["signals"], 1)
        self.assertEqual(result["counts"]["scored_signals"], 1)
        self.assertEqual(result["counts"]["business_accepted_signals"], 0)
        self.assertEqual(result["signals_by_qualification"], {"direct_demand": 1})
        self.assertEqual(result["evidence_validity"], 1.0)
        self.assertIsNone(result["precision"])
        self.assertIn("company_scope_unverified", result["score_review_reasons"])

    def test_review_only_zero_signal_page_has_undefined_evidence_rate(self):
        page = page_with_detection("Some company information without a training activity.")
        result = self.result(page)
        self.assertEqual(result["counts"]["review_only_pages"], 1)
        self.assertIsNone(result["evidence_validity"])
        self.assertEqual(result["counts"]["business_accepted_signals"], 0)

    def test_invalid_output_is_not_hidden_by_a_valid_page(self):
        good = page_with_detection()
        bad = copy.deepcopy(good)
        bad.detection_output["signals"][0]["evidence_text"] = "fabricated"
        result = summarize_run_quality(RunSummary(scan_run_id="qa-run"), [good,bad])
        self.assertEqual(result["counts"]["detection_invalid_pages"], 1)
        self.assertIsNone(result["evidence_validity"])

    def test_bad_scoring_and_missing_publisher_are_visible(self):
        page = page_with_detection()
        page.publisher_name = "example.com"
        page.scoring_output = Scorer()(page)
        page.scoring_output["signals"][0]["total_score"] = 1
        result = self.result(page)
        self.assertEqual(result["counts"]["scoring_invalid_pages"], 1)
        self.assertEqual(result["counts"]["publisher_identity_missing_pages"], 1)

    def test_cached_pages_are_not_reported_as_newly_evaluated(self):
        result = summarize_run_quality(RunSummary(scan_run_id="qa-run", pages_unchanged=3), [])
        self.assertEqual(result["pages_unchanged"], 3)
        self.assertEqual(result["counts"]["emitted_pages"], 0)
        self.assertIsNone(result["precision"])

    def test_disabled_stages_do_not_report_missing_outputs_as_errors(self):
        page = page_with_detection()
        page.detection_output = None
        result = summarize_run_quality(RunSummary(scan_run_id="qa-run"), [page],
                                       detection_expected=False, scoring_expected=False)
        self.assertEqual(result["counts"]["detection_missing_pages"], 0)
        self.assertEqual(result["counts"]["scoring_missing_pages"], 0)


class CompanyMetadataInputTests(unittest.TestCase):
    def load(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"companies.json"
            path.write_text(json.dumps(rows),encoding="utf-8")
            return load_company_targets(path)

    def test_explicit_verification_and_domain_binding_are_required(self):
        base = TARGET.model_dump(mode="json")
        for update in ({"official_url":"ftp://example.com"},
                       {"official_url":"https://user:password@example.com"},
                       {"normalized_domain":"other.example"}, {"company_name":""}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                self.load([{**base,**update}])
        base.pop("verification_status")
        with self.assertRaises(ValueError):
            self.load([base])

    def test_duplicates_and_invalid_late_rows_are_rejected(self):
        base = TARGET.model_dump(mode="json")
        for second in (base, {**base,"normalized_domain":"other.example","official_url":"https://other.example"},
                       {**base,"company_id":"other","verification_status":"invalid"}):
            with self.subTest(second=second), self.assertRaises(ValueError):
                self.load([base,second])

    def test_unverified_metadata_is_not_promoted_by_loader(self):
        target = self.load([{**TARGET.model_dump(),"verification_status":"unverified"}])[0]
        self.assertEqual(target.verification_status,"unverified")

    def test_cli_filters_unverified_before_applying_company_cap(self):
        for cap, verified_count, expected in ((2,3,2),(99,35,30)):
            with self.subTest(cap=cap), tempfile.TemporaryDirectory() as tmp, \
                 contextlib.redirect_stdout(io.StringIO()):
                rows = [{"company_id":f"company-{i}","company_name":f"Company {i}",
                         "normalized_domain":f"company{i}.example",
                         "official_url":f"https://company{i}.example",
                         "verification_status":"unverified" if i < 2 else "verified"}
                        for i in range(verified_count+2)]
                path = Path(tmp)/"companies.json"
                path.write_text(json.dumps(rows),encoding="utf-8")

                class RecordingCrawler(_StubCrawler):
                    def __init__(self):
                        super().__init__({row["normalized_domain"]:[] for row in rows if row["verification_status"] == "verified"})
                        self.visited = []

                    async def crawl_company(self,target):
                        self.visited.append(target.company_id)
                        return await super().crawl_company(target)

                crawler = RecordingCrawler()
                summary,_,code = asyncio.run(run_pipeline(companies_file=path,max_companies=cap,
                                                          crawler=crawler,output_dir=tmp))
                self.assertEqual(code,0)
                self.assertEqual(summary.companies_attempted,expected)
                self.assertEqual(crawler.visited,[f"company-{i}" for i in range(2,expected+2)])
                report = json.loads((Path(tmp)/"run_summary.json").read_text(encoding="utf-8"))
                self.assertEqual(report["unverified_skipped"],2)

    def test_cli_keeps_verified_publisher_identity_and_exports_quality(self):
        target = TARGET.model_copy(update={"company_name":"Công ty ABC"})
        raw = CrawledPage(company_id=target.company_id,url=target.official_url,
                          canonical_url=target.official_url,http_status=200,
                          raw_html=SAMPLE_TRAINING_HTML.replace("trong tháng 1/2027","quý tới"))
        crawler = _StubCrawler({target.normalized_domain:[raw]})
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            path = Path(tmp)/"companies.json"
            path.write_text(json.dumps([target.model_dump()]),encoding="utf-8")
            summary,pages,code = asyncio.run(run_pipeline(companies_file=path,crawler=crawler,output_dir=tmp))
            self.assertEqual((summary.status,code),("completed",0))
            self.assertEqual(pages[0].publisher_name,target.company_name)
            self.assertEqual(len(pages[0].detection_output["signals"]),1)
            report = json.loads((Path(tmp)/"run_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(report["quality"]["counts"]["business_accepted_signals"],0)
            self.assertEqual(report["quality"]["counts"]["publisher_identity_missing_pages"],0)


if __name__ == "__main__":
    unittest.main()
