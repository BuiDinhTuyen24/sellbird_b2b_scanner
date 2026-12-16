"""Aggregate grounded chunk assessments into the versioned page contract (H07)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from app.contracts import ProcessedPage
from app.detection.candidates import ChunkAssessment, materialize_assessment
from app.detection.prompt import ChunkResponseError, PROMPT_VERSION
from app.detection.rules import RULES_VERSION, assess_rules
from app.detection.schema import DetectionEnvelope, DetectionOutputV2, TrainingSignal
from app.detection.validation import (
    DetectionValidationError, compute_chunk_layout_hash, validate_detection_output,
)

DEFAULT_DETECTION_VERSION = (
    f"taxonomy-v1.topic-v1.{RULES_VERSION}.{PROMPT_VERSION}.schema-v2.model-none.confidence-v0.chunk-v1"
)


def error_details(exc: Exception) -> tuple[str, bool]:
    """Error codes are safe to persist; provider exception bodies may contain secrets."""
    if isinstance(exc, (DetectionValidationError, ChunkResponseError)):
        return exc.code, False
    if isinstance(exc, ValidationError):
        return "invalid_detection_schema", False
    if isinstance(exc, TimeoutError):
        return "detector_timeout", True
    return "detector_error", False


def failure_output(
    page: ProcessedPage, version: str, code: str, *, retryable: bool = False,
    previous: DetectionEnvelope | None = None,
) -> dict[str, Any]:
    """Represent failure without losing already grounded work, when source is usable."""
    if previous is not None:
        payload = previous.model_dump(mode="json")
        payload.update(schema_version="detection-output-v2", processing_status="failed",
                       chunk_layout_hash=compute_chunk_layout_hash(page), processing_key=page.processing_key)
        payload.setdefault("chunk_reviews", [])
        payload["errors"].append({"chunk_index": None, "error_code": code, "retryable": retryable})
    else:
        payload = {
            "schema_version": "detection-output-v2", "detection_version": version,
            "company_id": page.company_id, "page_id": page.page_id,
            "source_url": page.canonical_url, "content_hash": page.content_hash,
            "chunk_layout_hash": compute_chunk_layout_hash(page),
            "processing_key": page.processing_key,
            "processing_status": "failed", "truncated": page.truncated,
            "unprocessed_char_count": page.unprocessed_char_count,
            "chunk_results": [{"chunk_index": c.chunk_index, "processing_status": "failed", "error_code": code}
                              for c in page.chunks],
            "chunk_reviews": [], "signals": [],
            "errors": [{"chunk_index": c.chunk_index, "error_code": code, "retryable": retryable}
                       for c in page.chunks] or [{"chunk_index": None, "error_code": code, "retryable": retryable}],
        }
    return validate_detection_output(payload, page, expected_detection_version=version).model_dump(mode="json")


def _merge_signals(signals: list[TrainingSignal]) -> tuple[list[TrainingSignal], dict[int, list[str]]]:
    """Merge exact duplicate observations; conflicting labels/topics stay reviewable."""
    groups: dict[tuple[int, int], list[TrainingSignal]] = {}
    for signal in signals:
        groups.setdefault((signal.evidence_start, signal.evidence_end), []).append(signal)
    merged, reviews = [], {}
    for span, observations in groups.items():
        labels = {(s.intent, s.demand_status, s.business_role, s.qualification, tuple(sorted(s.topics)))
                  for s in observations}
        indexes = sorted({index for s in observations for index in s.chunk_indexes})
        if len(labels) > 1:
            for index in indexes:
                reviews.setdefault(index, []).append(f"conflicting_labels_for_evidence:{span[0]}-{span[1]}")
            continue
        signal = observations[0].model_copy(deep=True)
        signal.chunk_indexes = indexes
        merged.append(signal)
    return merged, reviews


class RulesPageDetector:
    """Callable page detector with per-chunk resume, using Rules by default.

    A custom assessor must return ChunkAssessment (or its dict), and callers must
    supply a different detection_version when assessor behavior changes.
    """

    def __init__(
        self, *, assessor: Callable[[ProcessedPage, int], ChunkAssessment | dict] = assess_rules,
        detection_version: str = DEFAULT_DETECTION_VERSION, source: str = "rules",
    ) -> None:
        if not detection_version.strip() or source not in ("rules", "ai", "hybrid"):
            raise ValueError("A version and a valid classification source are required")
        if assessor is not assess_rules and detection_version == DEFAULT_DETECTION_VERSION:
            raise ValueError("Custom assessors require an explicit detection version")
        if assessor is assess_rules and source != "rules":
            raise ValueError("The Rules assessor must use classification_source=rules")
        self.assessor = assessor
        self.detection_version = detection_version
        self.source = source

    def __call__(self, page: ProcessedPage) -> dict[str, Any]:
        return self.detect(page)

    def detect(self, page: ProcessedPage, previous_output: dict | None = None) -> dict[str, Any]:
        if not page.clean_text.strip() or not page.chunks:
            raise DetectionValidationError("empty_source_content_or_chunks")
        cached: DetectionOutputV2 | None = None
        if previous_output is not None:
            try:
                previous = validate_detection_output(
                    previous_output, page, expected_detection_version=self.detection_version,
                )
                if isinstance(previous, DetectionOutputV2):
                    cached = previous
            except (ValidationError, DetectionValidationError):
                pass  # Unusable checkpoint is reprocessed, never trusted as a negative.
        successful = {c.chunk_index for c in cached.chunk_results if c.processing_status == "classified"} if cached else set()
        results, reviews, errors, signals = [], [], [], []
        for chunk in page.chunks:
            if cached is not None and chunk.chunk_index in successful:
                signals.extend(s for s in cached.signals if chunk.chunk_index in s.chunk_indexes)
                reviews.extend(r.model_dump() for r in cached.chunk_reviews if r.chunk_index == chunk.chunk_index)
                results.append({"chunk_index": chunk.chunk_index, "processing_status": "classified", "error_code": None})
                continue
            try:
                raw = self.assessor(page.model_copy(deep=True), chunk.chunk_index)
                assessment = ChunkAssessment.model_validate(raw.model_dump() if isinstance(raw, ChunkAssessment) else raw)
                signals.extend(materialize_assessment(assessment, page, chunk.chunk_index, source=self.source))
                if assessment.review_reasons:
                    reviews.append({"chunk_index": chunk.chunk_index, "review_reasons": assessment.review_reasons})
                results.append({"chunk_index": chunk.chunk_index, "processing_status": "classified", "error_code": None})
            except Exception as exc:
                code, retryable = error_details(exc)
                results.append({"chunk_index": chunk.chunk_index, "processing_status": "failed", "error_code": code})
                errors.append({"chunk_index": chunk.chunk_index, "error_code": code, "retryable": retryable})
        merged_signals, conflicts = _merge_signals(signals)
        review_by_index = {review["chunk_index"]: list(review["review_reasons"]) for review in reviews}
        for index, reasons in conflicts.items():
            review_by_index.setdefault(index, []).extend(reasons)
        payload = {
            "schema_version": "detection-output-v2", "detection_version": self.detection_version,
            "company_id": page.company_id, "page_id": page.page_id,
            "source_url": page.canonical_url, "content_hash": page.content_hash,
            "chunk_layout_hash": compute_chunk_layout_hash(page),
            "processing_key": page.processing_key,
            "processing_status": "failed" if errors else "partial_truncated" if page.truncated else "classified",
            "truncated": page.truncated, "unprocessed_char_count": page.unprocessed_char_count,
            "chunk_results": results,
            "chunk_reviews": [{"chunk_index": index, "review_reasons": list(dict.fromkeys(reasons))}
                              for index, reasons in sorted(review_by_index.items())],
            "signals": [s.model_dump() for s in merged_signals], "errors": errors,
        }
        return validate_detection_output(payload, page, expected_detection_version=self.detection_version).model_dump(mode="json")
