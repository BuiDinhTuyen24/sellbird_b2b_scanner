"""Ground a structured detector result in the exact processed source page.

This checks provenance and literal quotes, not whether the quote semantically
proves a purchase intent. Business review and confidence calibration remain separate.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from typing import Any

from app.contracts import ProcessedPage
from app.detection.schema import DetectionEnvelope, DetectionOutputV2, parse_detection_output


class DetectionValidationError(ValueError):
    """Source grounding failed; the caller must not mark detection successful."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def compute_chunk_layout_hash(page: ProcessedPage) -> str:
    """Bind cached work to exact text/offsets, including whitespace and chunk policy effects."""
    layout = [(c.chunk_index, c.char_start, c.char_end, c.text)
              for c in sorted(page.chunks, key=lambda c: c.chunk_index)]
    return hashlib.sha256(json.dumps(layout, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def validate_detection_output(
    payload: dict[str, Any] | str,
    page: ProcessedPage,
    *,
    expected_detection_version: str,
) -> DetectionEnvelope:
    """Parse the T02 JSON contract and validate its source and evidence.

    Raises pydantic.ValidationError for schema issues, DetectionValidationError
    for grounding issues. No source mutation, quote repair, offset search, network
    request or automatic conversion to a negative signal is performed.
    """
    output = parse_detection_output(payload)
    if isinstance(output, DetectionOutputV2) and output.chunk_layout_hash != compute_chunk_layout_hash(page):
        raise DetectionValidationError("chunk_layout_mismatch")
    if isinstance(output, DetectionOutputV2) and output.processing_key != page.processing_key:
        raise DetectionValidationError("processing_key_mismatch")
    for field, expected in (
        ("company_id", page.company_id), ("page_id", page.page_id),
        ("source_url", page.canonical_url), ("content_hash", page.content_hash),
        ("detection_version", expected_detection_version),
        ("truncated", page.truncated),
        ("unprocessed_char_count", page.unprocessed_char_count),
    ):
        if getattr(output, field) != expected:
            raise DetectionValidationError(f"source_mismatch:{field}")
    # Same normalization as ContentProcessor.compute_content_hash, without importing
    # crawler/extraction dependencies into the detection validation boundary.
    normalized = " ".join(unicodedata.normalize("NFC", page.clean_text).split())
    actual_hash = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
    if actual_hash != page.content_hash:
        raise DetectionValidationError("source_content_hash_mismatch")
    chunks = {chunk.chunk_index: chunk for chunk in page.chunks}
    if len(chunks) != len(page.chunks):
        raise DetectionValidationError("duplicate_source_chunk")
    result_indexes = {chunk.chunk_index for chunk in output.chunk_results}
    if result_indexes != set(chunks):
        raise DetectionValidationError("chunk_coverage_mismatch")
    for chunk in page.chunks:
        if not (0 <= chunk.char_start < chunk.char_end <= len(page.clean_text)):
            raise DetectionValidationError("invalid_source_chunk_range")
        if page.clean_text[chunk.char_start:chunk.char_end] != chunk.text:
            raise DetectionValidationError("source_chunk_text_mismatch")
    for signal in output.signals:
        if signal.evidence_end > len(page.clean_text):
            raise DetectionValidationError("evidence_out_of_bounds")
        if page.clean_text[signal.evidence_start:signal.evidence_end] != signal.evidence_text:
            raise DetectionValidationError("evidence_text_mismatch")
        # A continuous quote must be fully covered by referenced, successful chunks.
        ranges = sorted((chunks[i].char_start, chunks[i].char_end) for i in signal.chunk_indexes)
        cursor = signal.evidence_start
        for start, end in ranges:
            if end <= signal.evidence_start or start >= signal.evidence_end:
                raise DetectionValidationError("unrelated_evidence_chunk")
            if start > cursor:
                raise DetectionValidationError("evidence_chunk_gap")
            cursor = max(cursor, end)
        if cursor < signal.evidence_end:
            raise DetectionValidationError("evidence_not_covered_by_chunks")
        # No threshold has been approved: this validator never authorizes publication.
        if signal.review_status == "ready":
            raise DetectionValidationError("review_policy_not_approved")
    if output.processing_status in ("classified", "skipped_unchanged"):
        if not page.clean_text.strip():
            raise DetectionValidationError("empty_source_content")
        cursor = 0
        for chunk in sorted(page.chunks, key=lambda chunk: chunk.char_start):
            if page.clean_text[cursor:chunk.char_start].strip():
                raise DetectionValidationError("incomplete_source_chunk_coverage")
            cursor = max(cursor, chunk.char_end)
        if page.clean_text[cursor:].strip():
            raise DetectionValidationError("incomplete_source_chunk_coverage")
    return output
