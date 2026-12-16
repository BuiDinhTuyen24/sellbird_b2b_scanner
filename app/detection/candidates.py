"""Internal per-chunk candidates, before building the trusted page output in H07."""

from __future__ import annotations

import hashlib
import unicodedata
from typing import Self

from pydantic import model_validator

from app.contracts import ContentChunk, ProcessedPage
from app.detection.schema import (
    BusinessRole, DemandStatus, Index, Intent, NonEmpty, Qualification,
    StrictContract, Topic, TrainingSignal,
)
from app.detection.validation import DetectionValidationError


class CandidateSignal(StrictContract):
    """Untrusted labels and a literal quote, with offsets local to one chunk."""

    intent: Intent
    demand_status: DemandStatus
    business_role: BusinessRole
    qualification: Qualification
    topics: list[Topic]
    evidence_text: NonEmpty
    evidence_start: Index
    evidence_end: Index
    reason: NonEmpty

    @model_validator(mode="after")
    def check_labels(self) -> Self:
        # Reuse the established T02 consistency checks instead of another taxonomy.
        self._to_signal(chunk_index=0, chunk_start=0, source="rules")
        return self

    def _to_signal(
        self, *, chunk_index: int, chunk_start: int, source: str,
    ) -> TrainingSignal:
        """Attach trusted fields; caller must ground the candidate first."""
        excluded = self.qualification == "excluded"
        return TrainingSignal.model_validate({
            **self.model_dump(),
            "evidence_start": chunk_start + self.evidence_start,
            "evidence_end": chunk_start + self.evidence_end,
            "chunk_indexes": [chunk_index], "evidence_validated": True,
            "classification_source": source,
            "confidence": None, "confidence_method": "not_calibrated",
            "review_status": "excluded" if excluded else "needs_review",
            "review_reasons": [] if excluded else ["confidence_not_calibrated"],
        })


class ChunkAssessment(StrictContract):
    """Internal result; review_reasons prevent ambiguous empty results becoming negatives."""

    signals: list[CandidateSignal]
    review_reasons: list[NonEmpty]


def checked_chunk(page: ProcessedPage, chunk_index: int) -> ContentChunk:
    indexes = [chunk.chunk_index for chunk in page.chunks]
    if len(set(indexes)) != len(indexes):
        raise DetectionValidationError("duplicate_source_chunk")
    matches = [chunk for chunk in page.chunks if chunk.chunk_index == chunk_index]
    if len(matches) != 1:
        raise DetectionValidationError("unknown_source_chunk")
    chunk = matches[0]
    normalized = " ".join(unicodedata.normalize("NFC", page.clean_text).split())
    if hashlib.sha256(normalized.encode("utf-8")).hexdigest() != page.content_hash:
        raise DetectionValidationError("source_content_hash_mismatch")
    if not (0 <= chunk.char_start < chunk.char_end <= len(page.clean_text)):
        raise DetectionValidationError("invalid_source_chunk_range")
    if page.clean_text[chunk.char_start:chunk.char_end] != chunk.text:
        raise DetectionValidationError("source_chunk_text_mismatch")
    return chunk


def ground_assessment(
    assessment: ChunkAssessment, page: ProcessedPage, chunk_index: int,
) -> ChunkAssessment:
    """Reject incorrect local quotes without repairing offsets or mutating input."""
    chunk = checked_chunk(page, chunk_index)
    seen: set[tuple[int, int]] = set()
    for signal in assessment.signals:
        if signal.evidence_end > len(chunk.text):
            raise DetectionValidationError("evidence_out_of_bounds")
        if chunk.text[signal.evidence_start:signal.evidence_end] != signal.evidence_text:
            raise DetectionValidationError("evidence_text_mismatch")
        span = (signal.evidence_start, signal.evidence_end)
        if span in seen:
            raise DetectionValidationError("duplicate_candidate_evidence")
        seen.add(span)
    return assessment


def materialize_assessment(
    assessment: ChunkAssessment, page: ProcessedPage, chunk_index: int, *, source: str,
) -> list[TrainingSignal]:
    """Ground first, then attach trusted page offsets and mandatory review status.

    The caller must also preserve assessment.review_reasons during H07 aggregation;
    this list alone does not establish that the entire chunk was classified.
    """
    ground_assessment(assessment, page, chunk_index)
    chunk = checked_chunk(page, chunk_index)
    return [candidate._to_signal(chunk_index=chunk_index, chunk_start=chunk.char_start, source=source)
            for candidate in assessment.signals]
