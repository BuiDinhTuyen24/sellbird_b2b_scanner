"""Generate H02 review inputs and H06 excerpt-only report; never auto-approve labels."""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.detection.dataset import EvaluationSample
from app.detection.evaluation import AnnotationReview, evaluate_samples, merge_review_queue


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="tests/fixtures/detection/website_samples.jsonl")
    parser.add_argument("--reviews", default="tests/fixtures/detection/annotation_reviews.json",
                        help="PIC decisions JSON; missing decisions remain pending")
    parser.add_argument("--output-dir", default="artifacts/detection_quality")
    args = parser.parse_args(argv)
    dataset = Path(args.dataset)
    if not dataset.is_absolute():
        dataset = ROOT / dataset
    samples = [EvaluationSample.model_validate_json(line) for line in dataset.read_text(encoding="utf-8").splitlines() if line.strip()]
    output = (ROOT / args.output_dir).resolve()
    if not output.is_relative_to(ROOT):
        parser.error("Output must stay inside this repository")
    queue = output / "pic_review_queue.json"
    existing = json.loads(queue.read_text(encoding="utf-8")) if queue.exists() else []
    merged = merge_review_queue(samples, existing)
    review_path = Path(args.reviews)
    if not review_path.is_absolute():
        review_path = ROOT / review_path
    rows = json.loads(review_path.read_text(encoding="utf-8"))
    reviews = [AnnotationReview.model_validate(row) for row in rows]
    report = evaluate_samples(samples, reviews)
    output.mkdir(parents=True, exist_ok=True)
    queue.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report_path = output / "quality_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"samples":len(samples), "approved_gold":report["counts"]["approved_samples"],
                      "metrics":report["metrics"], "acceptance":report["acceptance"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
