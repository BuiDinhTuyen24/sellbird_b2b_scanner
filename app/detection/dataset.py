"""H02 draft annotations and bounded real-source excerpts, separate from AI output.

Category 'positive' means a proposed training-related activity, not a verified
current external buyer. Every proposed label still requires PIC review.
"""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Annotated, Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, model_validator

from app.detection.schema import (
    BusinessRole, DemandStatus, Index, Intent, NonEmpty, Qualification, StrictContract, Topic,
)


class ProposedLabels(StrictContract):
    """Null explicitly preserves unresolved annotations; these are NOT gold labels."""

    intent: Intent | None
    demand_status: DemandStatus | None
    business_role: BusinessRole | None
    qualification: Qualification | None
    topics: list[Topic]


class SampleSource(StrictContract):
    sample_id: NonEmpty
    company_name: NonEmpty
    group_id: NonEmpty
    official_domain: NonEmpty
    url: NonEmpty
    # Collection selector is not part of the captured evidence/annotation record.
    anchor: NonEmpty | None = Field(default=None, exclude=True)
    category: Literal["positive", "negative", "ambiguous"]
    language: Literal["vi", "en"]
    proposed_labels: ProposedLabels
    annotation_reason: NonEmpty
    review_reasons: Annotated[list[NonEmpty], Field(min_length=1)]

    @model_validator(mode="after")
    def check_source_domain(self) -> Self:
        url = urlsplit(self.url)
        host = (url.hostname or "").lower()
        domain = self.official_domain.lower()
        if url.scheme != "https" or url.username or url.password or not (
            host == domain or host.endswith("." + domain)
        ):
            raise ValueError("Source URL must stay on the selected HTTPS publisher domain")
        if len(set(self.proposed_labels.topics)) != len(self.proposed_labels.topics):
            raise ValueError("Duplicate proposed topic IDs")
        return self


class EvaluationSample(StrictContract):
    schema_version: Literal["h02-excerpt-v1"]
    sample_id: NonEmpty
    source: SampleSource
    final_url: NonEmpty
    page_id: NonEmpty
    retrieved_at: NonEmpty
    published_at: str | None
    source_content_hash: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    source_char_count: Index
    snapshot_scope: Literal["excerpt_only"]
    text: NonEmpty
    excerpt_hash: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    source_start: Index
    source_end: Index
    robots_url: NonEmpty
    robots_http_status: Literal[200, 404, 410]
    annotation_status: Literal["pending_pic_review"]
    split: Literal["unassigned"]
    capture_method: Literal["public_http_content_processor"]

    @model_validator(mode="after")
    def check_excerpt(self) -> Self:
        if self.sample_id != self.source.sample_id:
            raise ValueError("Sample/source IDs disagree")
        if self.source_end <= self.source_start or self.source_end > self.source_char_count:
            raise ValueError("Invalid source excerpt range")
        if self.source_end - self.source_start != len(self.text):
            raise ValueError("Excerpt length does not match source offsets")
        if not 1 <= len(self.text.split()) <= 18:
            raise ValueError("Store only bounded source excerpts, at most 18 words")
        if hashlib.sha256(self.text.encode("utf-8")).hexdigest() != self.excerpt_hash:
            raise ValueError("Excerpt hash mismatch")
        final = urlsplit(self.final_url)
        host = (final.hostname or "").lower()
        domain = self.source.official_domain.lower()
        if final.scheme != "https" or final.username or final.password or not (
            host == domain or host.endswith("." + domain)
        ):
            raise ValueError("Final URL changed publisher")
        robots = urlsplit(self.robots_url)
        if robots.scheme != "https" or robots.netloc != urlsplit(self.source.url).netloc or robots.path != "/robots.txt":
            raise ValueError("Robots provenance must match source origin")
        if datetime.fromisoformat(self.retrieved_at).tzinfo is None:
            raise ValueError("Retrieval time must include a timezone")
        return self
