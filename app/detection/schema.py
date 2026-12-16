"""Strict output contract from T02, using the existing T03/T04 enums."""

from __future__ import annotations

from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from app.contracts import ProcessingStatus

NonEmpty = Annotated[str, Field(min_length=1, pattern=r"\S")]
Index = Annotated[int, Field(ge=0)]
Intent = Literal[
    "looking_for_provider", "internal_training", "hiring_trainer_expert",
    "workshop_event", "technology_adoption", "not_training_demand",
]
DemandStatus = Literal["confirmed", "planned", "ongoing", "completed", "uncertain", "unknown"]
BusinessRole = Literal["buyer", "provider", "partner", "employer", "unknown"]
Qualification = Literal["direct_demand", "potential_demand", "contextual_signal", "excluded"]
Topic = Literal["TOP01", "TOP02", "TOP03", "TOP04", "TOP05", "TOP06", "TOP07"]


class StrictContract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class ChunkResult(StrictContract):
    chunk_index: Index
    processing_status: ProcessingStatus
    error_code: NonEmpty | None

    @model_validator(mode="after")
    def check_error(self) -> Self:
        if (self.processing_status == "failed") != (self.error_code is not None):
            raise ValueError("Only failed chunks must carry an error_code")
        return self


class DetectionError(StrictContract):
    chunk_index: Index | None
    error_code: NonEmpty
    retryable: bool


class TrainingSignal(StrictContract):
    intent: Intent
    demand_status: DemandStatus
    business_role: BusinessRole
    qualification: Qualification
    topics: list[Topic]
    evidence_text: NonEmpty
    evidence_start: Index
    evidence_end: Index
    chunk_indexes: Annotated[list[Index], Field(min_length=1)]
    evidence_validated: bool
    classification_source: Literal["rules", "ai", "hybrid"]
    confidence: Annotated[float, Field(ge=0, le=1)] | None
    confidence_method: NonEmpty
    review_status: Literal["ready", "needs_review", "excluded"]
    review_reasons: list[NonEmpty]
    reason: NonEmpty

    @model_validator(mode="after")
    def check_signal(self) -> Self:
        if self.evidence_end <= self.evidence_start:
            raise ValueError("Evidence range must be nonempty and forward")
        if len(set(self.topics)) != len(self.topics):
            raise ValueError("Duplicate topics are not allowed")
        if len(set(self.chunk_indexes)) != len(self.chunk_indexes):
            raise ValueError("Duplicate chunk references are not allowed")
        expected = {
            "looking_for_provider": "direct_demand",
            "internal_training": "potential_demand",
            "technology_adoption": "contextual_signal",
            "not_training_demand": "excluded",
        }.get(self.intent)
        if expected is not None and self.qualification != expected:
            raise ValueError("Intent and qualification contradict T03")
        if (self.qualification == "excluded") != (self.review_status == "excluded"):
            raise ValueError("Excluded qualification and review status must agree")
        if self.business_role == "provider" and self.qualification == "direct_demand":
            raise ValueError("Provider promotion cannot be direct buyer demand")
        if self.review_status == "needs_review" and not self.review_reasons:
            raise ValueError("Review requires a reason")
        if self.confidence_method == "not_calibrated" and self.confidence is not None:
            raise ValueError("Uncalibrated confidence must be null")
        if not self.evidence_validated:
            raise ValueError("Unvalidated evidence belongs in errors, not valid signals")
        return self


class DetectionOutput(StrictContract):
    schema_version: Literal["detection-output-v1"]
    detection_version: NonEmpty
    company_id: NonEmpty
    page_id: NonEmpty
    source_url: NonEmpty
    content_hash: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    processing_status: ProcessingStatus
    truncated: bool
    unprocessed_char_count: Index
    chunk_results: list[ChunkResult]
    signals: list[TrainingSignal]
    errors: list[DetectionError]

    @model_validator(mode="after")
    def check_completion(self) -> Self:
        results = {chunk.chunk_index: chunk for chunk in self.chunk_results}
        if len(results) != len(self.chunk_results):
            raise ValueError("Duplicate chunk results")
        if self.truncated != (self.unprocessed_char_count > 0):
            raise ValueError("Truncation flag and remaining character count disagree")
        for error in self.errors:
            if error.chunk_index is not None:
                chunk = results.get(error.chunk_index)
                if chunk is None or chunk.processing_status != "failed":
                    raise ValueError("Chunk errors must reference failed chunks")
                if chunk.error_code != error.error_code:
                    raise ValueError("Chunk error codes disagree")
        for chunk in self.chunk_results:
            if chunk.processing_status == "failed" and not any(
                error.chunk_index == chunk.chunk_index for error in self.errors
            ):
                raise ValueError("Failed chunks require a matching error")
        failed = bool(self.errors) or any(
            chunk.processing_status == "failed" for chunk in self.chunk_results
        )
        if failed != (self.processing_status == "failed"):
            raise ValueError("Page failure and errors must agree")
        complete = all(chunk.processing_status == "classified" for chunk in self.chunk_results)
        if self.processing_status in ("classified", "skipped_unchanged"):
            if self.truncated or not complete:
                raise ValueError("Successful pages cannot contain unread or incomplete chunks")
        if self.processing_status == "partial_truncated" and not (self.truncated or not complete):
            raise ValueError("Partial pages require unread or incomplete content")
        for signal in self.signals:
            if self.processing_status in ("pending", "processed"):
                raise ValueError("Unclassified pages cannot contain valid signals")
            if any(
                index not in results or results[index].processing_status != "classified"
                for index in signal.chunk_indexes
            ):
                raise ValueError("Signals must reference successfully classified chunks")
            if signal.review_status == "ready" and self.processing_status not in (
                "classified", "skipped_unchanged"
            ):
                raise ValueError("Incomplete pages cannot issue ready signals")
        return self


class ChunkReview(StrictContract):
    """Semantic review is separate from technical errors or unprocessed content."""

    chunk_index: Index
    review_reasons: Annotated[list[NonEmpty], Field(min_length=1)]


class DetectionOutputV2(DetectionOutput):
    """V2 preserves review-only assessments and binds results to the exact chunk layout."""

    schema_version: Literal["detection-output-v2"]
    chunk_layout_hash: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    chunk_reviews: list[ChunkReview]
    processing_key: NonEmpty | None = None

    @model_validator(mode="after")
    def check_reviews(self) -> Self:
        results = {chunk.chunk_index: chunk for chunk in self.chunk_results}
        indexes = [review.chunk_index for review in self.chunk_reviews]
        if len(set(indexes)) != len(indexes):
            raise ValueError("Duplicate chunk reviews")
        for review in self.chunk_reviews:
            if review.chunk_index not in results or results[review.chunk_index].processing_status != "classified":
                raise ValueError("Reviews must reference analyzed, successful chunks")
        return self


DetectionEnvelope = DetectionOutput | DetectionOutputV2
_OUTPUT_ADAPTER = TypeAdapter(Annotated[DetectionEnvelope, Field(discriminator="schema_version")])


def parse_detection_output(payload: dict | str) -> DetectionEnvelope:
    """Read existing V1 payloads or V2; never accept an unstructured legacy dict."""
    if isinstance(payload, str):
        return _OUTPUT_ADAPTER.validate_json(payload)
    return _OUTPUT_ADAPTER.validate_python(payload)
