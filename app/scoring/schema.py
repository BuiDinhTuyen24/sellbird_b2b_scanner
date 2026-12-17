"""Strict sidecar output: scores never add fields to the Detection JSON schema."""

from typing import Annotated, Literal

from pydantic import Field, model_validator

from app.detection.schema import Index, NonEmpty, StrictContract

Scope = Literal["verified", "partially_verified", "unverified", "excluded"]


class ScoreAssessment(StrictContract):
    topic_fit: Literal["strong", "partial", "weak", "none"]
    evidence_quality: Literal["strong", "good", "weak", "invalid"]
    company_scope: Scope
    reason: NonEmpty


class ScoreComponents(StrictContract):
    intent_score: Annotated[int, Field(ge=0, le=35)]
    topic_fit_score: Annotated[int, Field(ge=0, le=20)]
    evidence_quality_score: Annotated[int, Field(ge=0, le=20)]
    freshness_score: Annotated[int, Field(ge=0, le=15)]
    company_fit_score: Annotated[int, Field(ge=0, le=10)]


class SignalScore(StrictContract):
    signal_index: Index
    signal_hash: NonEmpty
    assessment: ScoreAssessment
    components: ScoreComponents | None
    subtotal: Annotated[int, Field(ge=0, le=100)] | None
    total_score: Annotated[int, Field(ge=0, le=100)] | None
    score_band: Literal["high", "medium", "low", "very_low"] | None
    scoring_status: Literal["scored", "needs_review", "excluded", "invalid"]
    exclusion_reason: str | None
    review_reasons: list[NonEmpty]
    score_explanation: NonEmpty

    @model_validator(mode="after")
    def check_score(self):
        if self.total_score is None:
            if self.score_band is not None or self.components is not None or self.subtotal is not None:
                raise ValueError("Unscored/excluded results cannot carry a numeric score")
        else:
            if self.components is None or self.subtotal != sum(self.components.model_dump().values()):
                raise ValueError("Component total is inconsistent")
            if self.total_score > self.subtotal:
                raise ValueError("Final score cannot exceed subtotal")
            expected = ("high" if self.total_score >= 80 else "medium" if self.total_score >= 60
                        else "low" if self.total_score >= 40 else "very_low")
            if self.score_band != expected:
                raise ValueError("Score band is inconsistent")
        if self.scoring_status in ("invalid", "excluded") and self.total_score is not None:
            raise ValueError("Invalid/excluded results must not be scored")
        if self.scoring_status == "needs_review" and not self.review_reasons:
            raise ValueError("Review requires a reason")
        return self


class PageScores(StrictContract):
    schema_version: Literal["scoring-output-v1"] = "scoring-output-v1"
    scoring_version: NonEmpty
    company_id: NonEmpty
    page_id: NonEmpty
    content_hash: NonEmpty
    detection_version: NonEmpty
    detection_hash: NonEmpty
    processing_key: str | None
    scored_at: NonEmpty
    signals: list[SignalScore]
