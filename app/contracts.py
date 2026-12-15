"""Shared Pydantic data contracts across Verification, Crawling, Processing, and Pipeline."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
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

PageType = Literal["training", "news", "careers", "products", "about", "other"]
LanguageCode = Literal["vi", "en", "mixed", "unknown"]
RunStatus = Literal["pending", "running", "completed", "partial", "failed"]


class CrawlerConfig(BaseModel):
    """MVP crawler limits aligned with T02 Section 3.3 and T06 Section 9.4."""

    max_pages_per_domain: int = Field(default=15, ge=1, le=50)
    max_depth: int = Field(default=2, ge=0, le=4)
    request_timeout_seconds: float = Field(default=15.0, ge=2.0, le=60.0)
    crawl_delay_seconds: float = Field(default=1.5, ge=0.0, le=30.0)
    max_response_bytes: int = Field(default=2 * 1024 * 1024, ge=64 * 1024)
    max_retries: int = Field(default=2, ge=0, le=3)
    user_agent: str = "SellbirdB2BTrainingRadar/0.1 (+public-web-research)"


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
    discovered_attachments: list[str] = Field(default_factory=list)


class ProcessedPage(BaseModel):
    """Output contract: Content Processing -> Demand Detection (T02/T03/T04)."""

    page_id: str
    company_id: str
    canonical_url: str
    page_title: str = ""
    clean_text: str = ""
    section_heading: str | None = None
    paragraphs: list[str] = Field(default_factory=list)
    language: LanguageCode = "unknown"
    page_type: PageType = "other"
    published_at: str | None = None
    fetched_at: datetime = Field(default_factory=utc_now)
    content_hash: str = ""
    low_context: bool = False
    discovered_attachments: list[str] = Field(default_factory=list)


class DomainRunResult(BaseModel):
    """Per-company execution result for error isolation and checkpointing."""

    company_id: str
    normalized_domain: str
    status: Literal["completed", "partial", "failed", "skipped"] = "completed"
    pages_crawled: int = 0
    pages_processed: int = 0
    pages_unchanged: int = 0
    pages_js_skipped: int = 0
    error: str | None = None


class RunSummary(BaseModel):
    """Pipeline run summary (T02 Section 5.1 & T06 Section 9.2)."""

    scan_run_id: str
    status: RunStatus = "pending"
    started_at: datetime = Field(default_factory=utc_now)
    finished_at: datetime | None = None
    companies_attempted: int = 0
    companies_succeeded: int = 0
    companies_failed: int = 0
    pages_crawled: int = 0
    pages_processed: int = 0
    pages_unchanged: int = 0
    pages_js_skipped: int = 0
    domain_results: list[DomainRunResult] = Field(default_factory=list)
