"""H02/H06 review queue and reproducible excerpt-only quality measurements.

PIC reviews bind to immutable excerpt hashes. Pending or rejected annotations
never enter the gold denominator. Synthetic unit tests are not Gold Dataset.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
import hashlib
from typing import Literal
import unicodedata

from pydantic import model_validator

from app.contracts import ContentChunk, ProcessedPage, utc_now
from app.detection.candidates import CandidateSignal
from app.detection.dataset import EvaluationSample, ProposedLabels
from app.detection.engine import RulesPageDetector
from app.detection.schema import NonEmpty, StrictContract
from app.detection.validation import validate_detection_output


class AnnotationReview(StrictContract):
    sample_id: NonEmpty
    excerpt_hash: NonEmpty
    status: Literal["pending_pic_review", "approved_pic", "rejected_pic"]
    labels: ProposedLabels
    reviewed_by: str | None
    reviewed_at: str | None
    notes: NonEmpty

    @model_validator(mode="after")
    def require_review(self):
        if self.status != "pending_pic_review":
            if not self.reviewed_by or not self.reviewed_by.strip() or not self.reviewed_at:
                raise ValueError("A completed PIC decision requires reviewer and timestamp")
            if datetime.fromisoformat(self.reviewed_at).tzinfo is None:
                raise ValueError("Review timestamp must be timezone-aware")
        if self.status == "approved_pic":
            labels = self.labels.model_dump()
            if any(labels[field] is None for field in ("intent", "demand_status", "business_role", "qualification")):
                raise ValueError("Gold annotations require complete labels")
            # Check the same taxonomy invariants as real Detection output.
            CandidateSignal(**labels, evidence_text="review", evidence_start=0, evidence_end=6, reason="review")
        return self


def make_review_queue(samples: list[EvaluationSample]) -> list[dict]:
    return [AnnotationReview(sample_id=s.sample_id, excerpt_hash=s.excerpt_hash,
        status="pending_pic_review", labels=s.source.proposed_labels, reviewed_by=None, reviewed_at=None,
        notes="Check the original activity/actor/timeline and excerpt context before approving; "
              + s.source.annotation_reason).model_dump(mode="json") for s in samples]


def merge_review_queue(samples: list[EvaluationSample], existing: list[dict]) -> list[dict]:
    """Append new pending rows, preserving human decisions and refusing stale reviews."""
    by_id = {}
    sources = {sample.sample_id: sample for sample in samples}
    for row in existing:
        review = AnnotationReview.model_validate(row)
        if review.sample_id in by_id or review.sample_id not in sources:
            raise ValueError("Duplicate/unknown existing review")
        if sources[review.sample_id].excerpt_hash != review.excerpt_hash:
            raise ValueError("Existing review is bound to an older source excerpt")
        by_id[review.sample_id] = review.model_dump(mode="json")
    return [by_id.get(row["sample_id"], row) for row in make_review_queue(samples)]


def excerpt_page(sample: EvaluationSample) -> ProcessedPage:
    normalized = " ".join(unicodedata.normalize("NFC", sample.text).split())
    return ProcessedPage(company_id=sample.source.group_id, page_id=sample.page_id,
        publisher_name=sample.source.company_name,
        canonical_url=sample.final_url, clean_text=sample.text,
        content_hash=hashlib.sha256(normalized.encode()).hexdigest(), published_at=sample.published_at,
        chunks=[ContentChunk(chunk_index=0, text=sample.text, char_start=0, char_end=len(sample.text))])


def evaluate_samples(samples: list[EvaluationSample], reviews: list[AnnotationReview] | None = None) -> dict:
    ids = [s.sample_id for s in samples]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate sample IDs")
    by_id = {s.sample_id: s for s in samples}
    review_map = {}
    for review in reviews or []:
        if review.sample_id in review_map or review.sample_id not in by_id:
            raise ValueError("Duplicate/unknown review sample")
        if review.excerpt_hash != by_id[review.sample_id].excerpt_hash:
            raise ValueError("Review refers to a different excerpt")
        review_map[review.sample_id] = review
    detector = RulesPageDetector()
    counts = Counter(tp=0, fp=0, fn=0, gold_positive=0, predicted_positive_on_gold=0,
                     approved_samples=0, abstained_samples=0, signals=0, valid_evidence=0, exact_label_matches=0)
    predictions = []
    for sample in samples:
        page = excerpt_page(sample)
        page.detection_version = detector.detection_version
        output = detector(page)
        validated = validate_detection_output(output, page, expected_detection_version=detector.detection_version)
        counts["signals"] += len(validated.signals)
        counts["valid_evidence"] += sum(
            page.clean_text[s.evidence_start:s.evidence_end] == s.evidence_text for s in validated.signals)
        abstained = bool(output["chunk_reviews"]) and not validated.signals
        counts["abstained_samples"] += abstained
        predicted_demand = any(s.qualification in ("direct_demand", "potential_demand") for s in validated.signals)
        review = review_map.get(sample.sample_id)
        if review and review.status == "approved_pic":
            counts["approved_samples"] += 1
            gold_positive = review.labels.qualification in ("direct_demand", "potential_demand")
            counts["gold_positive"] += gold_positive
            counts["predicted_positive_on_gold"] += predicted_demand
            counts["tp"] += predicted_demand and gold_positive
            counts["fp"] += predicted_demand and not gold_positive
            counts["fn"] += not predicted_demand and gold_positive
            counts["exact_label_matches"] += any(
                all(getattr(s, key) == value for key, value in review.labels.model_dump().items() if key != "topics")
                and set(s.topics) == set(review.labels.topics) for s in validated.signals)
        predictions.append({"sample_id":sample.sample_id, "source_url":sample.final_url,
            "excerpt":sample.text, "annotation_status":review.status if review else "pending_pic_review",
            "gold_labels":review.labels.model_dump() if review and review.status == "approved_pic" else None,
            "abstained":abstained, "detection_output":output})
    precision = counts["tp"] / counts["predicted_positive_on_gold"] if counts["predicted_positive_on_gold"] else None
    recall = counts["tp"] / counts["gold_positive"] if counts["gold_positive"] else None
    evidence = counts["valid_evidence"] / counts["signals"] if counts["signals"] else None
    return {"evaluated_at":utc_now().isoformat(), "detection_version":detector.detection_version,
        "scope":"stored_excerpt_only; no full-page or live Supabase acceptance",
        "positive_definition":"qualification is direct_demand or potential_demand; contextual/excluded are not buyer-demand positives",
        "dataset":{"samples":len(samples), "groups":dict(Counter(s.source.group_id for s in samples)),
            "categories":dict(Counter(s.source.category for s in samples)),
            "languages":dict(Counter(s.source.language for s in samples)),
            "pending_or_rejected":len(samples)-counts["approved_samples"],
            "target_gold_samples":[40,60], "gold_size_target_met":40 <= counts["approved_samples"] <= 60},
        "counts":dict(counts), "metrics":{"precision":precision, "recall":recall,
            "evidence_validity":evidence,
            "exact_label_accuracy":counts["exact_label_matches"]/counts["approved_samples"] if counts["approved_samples"] else None},
        "targets":{"precision":0.85, "evidence_validity":1.0, "recall":"monitor only"},
        "acceptance":"not_evaluable" if precision is None or evidence is None else "provisional_excerpt_result_only",
        "predictions":predictions}
