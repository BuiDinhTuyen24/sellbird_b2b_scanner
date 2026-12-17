"""Evaluation denominators and PIC review provenance; test labels are synthetic."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from app.detection.dataset import EvaluationSample
from app.detection.evaluation import AnnotationReview, evaluate_samples, make_review_queue, merge_review_queue
from scripts.evaluate_detection import main

ROOT = Path(__file__).resolve().parents[1]


def fixture(text="Chúng tôi tìm đối tác bên ngoài đào tạo AI cho nhân viên."):
    raw = json.loads((ROOT / "tests/fixtures/detection/website_samples.jsonl").read_text(encoding="utf-8").splitlines()[0])
    raw.update(text=text, excerpt_hash=hashlib.sha256(text.encode()).hexdigest(), source_start=0,
               source_end=len(text), source_char_count=len(text), sample_id="test-example")
    raw["source"]["sample_id"] = "test-example"
    return EvaluationSample.model_validate(raw)


def reviewed(sample, qualification="direct_demand"):
    raw = make_review_queue([sample])[0]
    raw.update(status="approved_pic", reviewed_by="Synthetic test PIC", reviewed_at="2026-12-17T12:00:00+07:00",
               labels=dict(intent="looking_for_provider" if qualification == "direct_demand" else "not_training_demand",
                           demand_status="confirmed" if qualification == "direct_demand" else "unknown",
                           business_role="buyer" if qualification == "direct_demand" else "provider",
                           qualification=qualification, topics=["TOP04"]))
    return AnnotationReview.model_validate(raw)


class DetectionEvaluationTests(unittest.TestCase):
    def test_pending_labels_do_not_enter_quality_denominator(self):
        sample = fixture()
        queue = [AnnotationReview.model_validate(row) for row in make_review_queue([sample])]
        report = evaluate_samples([sample], queue)
        self.assertEqual(report["counts"]["approved_samples"], 0)
        self.assertIsNone(report["metrics"]["precision"])
        self.assertIsNone(report["metrics"]["recall"])
        self.assertEqual(report["metrics"]["evidence_validity"], 1.0)
        self.assertEqual(report["acceptance"], "not_evaluable")

    def test_zero_predictions_are_undefined_not_perfect_precision(self):
        sample = fixture("Thông tin chung về doanh nghiệp.")
        report = evaluate_samples([sample], [reviewed(sample)])
        self.assertEqual(report["counts"]["fn"], 1)
        self.assertEqual(report["metrics"]["recall"], 0)
        self.assertIsNone(report["metrics"]["precision"])
        self.assertIsNone(report["metrics"]["evidence_validity"])

    def test_precision_recall_and_evidence_have_separate_denominators(self):
        a = fixture()
        b_raw = a.model_dump(mode="json")
        b_raw["sample_id"] = b_raw["source"]["sample_id"] = "test-negative"
        b = EvaluationSample.model_validate(b_raw)
        report = evaluate_samples([a,b], [reviewed(a),reviewed(b,"excluded")])
        self.assertEqual(report["counts"]["tp"], 1)
        self.assertEqual(report["counts"]["fp"], 1)
        self.assertEqual(report["metrics"]["precision"], .5)
        self.assertEqual(report["metrics"]["recall"], 1)
        self.assertEqual(report["metrics"]["evidence_validity"], 1)

    def test_review_cannot_silently_apply_to_changed_excerpt(self):
        sample = fixture()
        review = reviewed(sample)
        changed = review.model_dump()
        changed["excerpt_hash"] = "wrong-source"
        with self.assertRaises(ValueError):
            evaluate_samples([sample], [AnnotationReview.model_validate(changed)])
        with self.assertRaises(ValueError):
            evaluate_samples([sample], [review,review])

    def test_gold_labels_require_complete_taxonomy_and_reviewer(self):
        row = make_review_queue([fixture()])[0]
        row["status"] = "approved_pic"
        with self.assertRaises(ValueError):
            AnnotationReview.model_validate(row)
        row.update(reviewed_by="Synthetic PIC", reviewed_at="2026-12-17T12:00:00+07:00")
        row["labels"]["qualification"] = None
        with self.assertRaises(ValueError):
            AnnotationReview.model_validate(row)

    def test_evaluation_cli_preserves_existing_review_decisions(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "artifacts" if (ROOT/"artifacts").exists() else ROOT) as tmp:
            output = Path(tmp)
            queue = output / "pic_review_queue.json"
            samples = [EvaluationSample.model_validate_json(line) for line in
                       (ROOT / "tests/fixtures/detection/website_samples.jsonl").read_text(encoding="utf-8").splitlines()]
            existing = make_review_queue(samples[:1])
            existing[0]["notes"] = "Human review notes remain"
            queue.write_text(json.dumps(existing), encoding="utf-8")
            self.assertEqual(main(["--output-dir",str(output)]), 0)
            self.assertEqual(json.loads(queue.read_text(encoding="utf-8"))[0]["notes"], "Human review notes remain")
            report = json.loads((output/"quality_report.json").read_text(encoding="utf-8"))
            self.assertEqual(report["dataset"]["samples"], len(samples))
            self.assertEqual(report["counts"]["approved_samples"], 0)

    def test_queue_append_keeps_review_and_rejects_stale_excerpt(self):
        sample = fixture()
        review = reviewed(sample).model_dump(mode="json")
        self.assertEqual(merge_review_queue([sample], [review]), [review])
        review["excerpt_hash"] = "stale-source"
        with self.assertRaises(ValueError):
            merge_review_queue([sample], [review])


if __name__ == "__main__":
    unittest.main()
