"""Shared Pydantic data contracts across Verification, Crawling, Processing, and Pipeline."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


CrawlStatus = Literal[
    "ok",
    "blocked_robots",
    "challenge",
    "js_rendered_skipped",
    "non_html",
    "too_large",
    "http_error",
    "unsafe_url",
    "timeout",
    "error",
]

ProcessingStatus = Literal[
    "pending",
    "processed",
    "partial_truncated",
    "classified",
    "skipped_unchanged",
    "failed",
]

CompanyRunStatus = Literal["pending", "running", "completed", "partial", "failed", "skipped"]
PageType = Literal["training", "news", "careers", "products", "about", "other"]
LanguageCode = Literal["vi", "en", "mixed", "unknown"]
RunStatus = Literal["pending", "running", "completed", "partial", "failed"]


class AttachmentMeta(BaseModel):
    """URL + metadata for discovered PDF/DOCX attachments (content not parsed in MVP)."""

    url: str
    filename: str = ""
    file_ext: str = ""
    anchor_text: str = ""


class ContentChunk(BaseModel):
    """Bounded text chunk with exact character offsets in clean_text for evidence grounding."""

    chunk_index: int
    text: str
    char_start: int
    char_end: int
    section_heading: str | None = None
    processing_status: ProcessingStatus = "pending"


class CrawlerConfig(BaseModel):
    """MVP crawler and chunking limits aligned with T02 Section 3.3, 3.4 & T06 Section 9.4."""

    max_pages_per_domain: int = Field(default=15, ge=1, le=50)
    max_depth: int = Field(default=2, ge=0, le=4)
    request_timeout_seconds: float = Field(default=15.0, ge=2.0, le=60.0)
    crawl_delay_seconds: float = Field(default=1.5, ge=0.0, le=30.0)
    max_response_bytes: int = Field(default=2 * 1024 * 1024, ge=64 * 1024)
    max_retries: int = Field(default=2, ge=0, le=3)
    user_agent: str = "SellbirdB2BTrainingRadar/0.1 (+public-web-research)"
    max_chunk_chars: int = Field(default=4000, ge=200, le=20000)
    max_chunks_per_page: int = Field(default=10, ge=1, le=50)

    @classmethod
    def from_env(cls) -> CrawlerConfig:
        """Build CrawlerConfig from environment variables (README Section 6)."""
        overrides: dict[str, Any] = {}
        int_map = {
            "MAX_PAGES_PER_DOMAIN": "max_pages_per_domain",
            "MAX_DEPTH": "max_depth",
            "MAX_RETRIES": "max_retries",
            "MAX_RESPONSE_BYTES": "max_response_bytes",
            "MAX_CHUNK_CHARS": "max_chunk_chars",
            "MAX_CHUNKS_PER_PAGE": "max_chunks_per_page",
        }
        float_map = {
            "REQUEST_TIMEOUT_SECONDS": "request_timeout_seconds",
            "CRAWL_DELAY_SECONDS": "crawl_delay_seconds",
        }
        for env_key, field_name in int_map.items():
            raw = os.getenv(env_key, "").strip()
            if raw:
                overrides[field_name] = int(raw)
        for env_key, field_name in float_map.items():
            raw = os.getenv(env_key, "").strip()
            if raw:
                overrides[field_name] = float(raw)
        ua = os.getenv("CRAWLER_USER_AGENT", "").strip()
        if ua:
            overrides["user_agent"] = ua
        return cls(**overrides)


class CompanyTarget(BaseModel):
    """Input contract: Verification -> Crawler (T02 Section 3.4)."""

    company_id: str
    company_name: str
    normalized_domain: str
    official_url: str
    verification_status: Literal["verified", "unverified"] = "verified"


class CrawledPage(BaseModel):
    """Output contract: Crawler -> Content Processing (T02 Section 3.4)."""

    company_id: str
    url: str
    canonical_url: str
    http_status: int | None = None
    raw_html: str = ""
    fetched_at: datetime = Field(default_factory=utc_now)
    crawl_status: CrawlStatus = "ok"
    crawl_error: str | None = None
    discovered_attachments: list[AttachmentMeta] = Field(default_factory=list)


class ProcessedPage(BaseModel):
    """Output contract: Content Processing -> Demand Detection (T02/T03/T04)."""

    page_id: str
    company_id: str
    publisher_name: str | None = None
    canonical_url: str
    page_title: str = ""
    clean_text: str = ""
    section_heading: str | None = None
    paragraphs: list[str] = Field(default_factory=list)
    chunks: list[ContentChunk] = Field(default_factory=list)
    truncated: bool = False
    unprocessed_char_count: int = 0
    language: LanguageCode = "unknown"
    page_type: PageType = "other"
    published_at: str | None = None
    fetched_at: datetime = Field(default_factory=utc_now)
    content_hash: str = ""
    low_context: bool = False
    processing_status: ProcessingStatus = "processed"
    detection_version: str | None = None
    detection_output: dict[str, Any] | None = None
    scoring_output: dict[str, Any] | None = None
    processing_key: str | None = None
    discovered_attachments: list[AttachmentMeta] = Field(default_factory=list)


class PageCheckpoint(BaseModel):
    """Stored checkpoint metadata for reprocessing on content_hash or detection_version change."""

    company_id: str
    canonical_url: str
    content_hash: str
    detection_version: str | None = None
    processing_status: ProcessingStatus = "processed"
    chunk_layout_hash: str | None = None
    detection_output: dict[str, Any] | None = None
    scoring_output: dict[str, Any] | None = None
    processing_key: str | None = None


class DomainRunResult(BaseModel):
    """Per-company execution result for error isolation and checkpointing."""

    company_id: str
    normalized_domain: str
    status: CompanyRunStatus = "pending"
    pages_crawled: int = 0
    pages_processed: int = 0
    pages_unchanged: int = 0
    pages_reprocessed: int = 0
    pages_js_skipped: int = 0
    pages_truncated: int = 0
    error: str | None = None
    processing_key: str | None = None


class RunSummary(BaseModel):
    """Pipeline run summary (T02 Section 5.1 & T06 Section 9.2)."""

    scan_run_id: str
    status: RunStatus = "pending"
    detection_version: str = "rules-v1"
    processing_key: str | None = None
    started_at: datetime = Field(default_factory=utc_now)
    finished_at: datetime | None = None
    companies_attempted: int = 0
    companies_succeeded: int = 0
    companies_failed: int = 0
    companies_partial: int = 0
    companies_skipped_resumed: int = 0
    pages_crawled: int = 0
    pages_processed: int = 0
    pages_unchanged: int = 0
    pages_reprocessed: int = 0
    pages_js_skipped: int = 0
    pages_truncated: int = 0
    domain_results: list[DomainRunResult] = Field(default_factory=list)
