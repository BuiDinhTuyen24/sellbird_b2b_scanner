"""Batch pipeline orchestrator with error isolation, checkpointing, and idempotency."""

from __future__ import annotations

import uuid
from typing import Callable, Protocol

from app.contracts import (
    CompanyTarget,
    CrawledPage,
    DomainRunResult,
    ProcessedPage,
    RunSummary,
    utc_now,
)
from app.crawling.crawler import WebsiteCrawler
from app.extraction.content_processor import ContentProcessor


class CheckpointStore(Protocol):
    """Abstract checkpoint & idempotency store (Supabase adapter to be plugged in by Dũng)."""

    def get_page_content_hash(self, company_id: str, canonical_url: str) -> str | None:
        ...

    def save_processed_page(self, page: ProcessedPage) -> None:
        ...

    def mark_company_status(self, scan_run_id: str, result: DomainRunResult) -> None:
        ...

    def is_company_completed(self, scan_run_id: str, company_id: str) -> bool:
        ...


class InMemoryCheckpointStore:
    """In-memory implementation for local runs and unit/integration testing."""

    def __init__(self) -> None:
        self._page_hashes: dict[tuple[str, str], str] = {}
        self.saved_pages: list[ProcessedPage] = []
        self._company_statuses: dict[tuple[str, str], DomainRunResult] = {}

    def get_page_content_hash(self, company_id: str, canonical_url: str) -> str | None:
        return self._page_hashes.get((company_id, canonical_url))

    def save_processed_page(self, page: ProcessedPage) -> None:
        self._page_hashes[(page.company_id, page.canonical_url)] = page.content_hash
        self.saved_pages.append(page)

    def mark_company_status(self, scan_run_id: str, result: DomainRunResult) -> None:
        self._company_statuses[(scan_run_id, result.company_id)] = result

    def is_company_completed(self, scan_run_id: str, company_id: str) -> bool:
        res = self._company_statuses.get((scan_run_id, company_id))
        return res is not None and res.status == "completed"


class PipelineOrchestrator:
    """Coordinates Crawling -> Content Processing -> (optional downstream callback)."""

    def __init__(
        self,
        crawler: WebsiteCrawler | None = None,
        processor: ContentProcessor | None = None,
        checkpoint_store: CheckpointStore | None = None,
        on_processed_page: Callable[[ProcessedPage], None] | None = None,
    ) -> None:
        self.crawler = crawler or WebsiteCrawler()
        self.processor = processor or ContentProcessor()
        self.store: CheckpointStore = checkpoint_store or InMemoryCheckpointStore()
        self.on_processed_page = on_processed_page

    async def run_batch(
        self,
        targets: list[CompanyTarget],
        scan_run_id: str | None = None,
    ) -> tuple[RunSummary, list[ProcessedPage]]:
        """Run pipeline across a batch of verified companies with per-domain fault isolation."""
        run_id = scan_run_id or f"run_{uuid.uuid4().hex[:12]}"
        summary = RunSummary(scan_run_id=run_id, status="running")
        emitted_pages: list[ProcessedPage] = []

        for target in targets:
            if self.store.is_company_completed(run_id, target.company_id):
                summary.domain_results.append(
                    DomainRunResult(
                        company_id=target.company_id,
                        normalized_domain=target.normalized_domain,
                        status="skipped",
                    )
                )
                continue

            summary.companies_attempted += 1
            try:
                crawled: list[CrawledPage] = await self.crawler.crawl_company(target)
                pages_processed = 0
                pages_unchanged = 0
                pages_js_skipped = 0

                for page in crawled:
                    if page.crawl_status == "js_rendered_skipped":
                        pages_js_skipped += 1
                        continue
                    if page.crawl_status != "ok" or not page.raw_html:
                        continue

                    processed = self.processor.process(page, normalized_domain=target.normalized_domain)
                    prev_hash = self.store.get_page_content_hash(
                        processed.company_id, processed.canonical_url
                    )
                    if prev_hash and processed.content_hash and prev_hash == processed.content_hash:
                        pages_unchanged += 1
                        continue

                    self.store.save_processed_page(processed)
                    emitted_pages.append(processed)
                    pages_processed += 1
                    if self.on_processed_page is not None:
                        self.on_processed_page(processed)

                domain_result = DomainRunResult(
                    company_id=target.company_id,
                    normalized_domain=target.normalized_domain,
                    status="completed",
                    pages_crawled=len(crawled),
                    pages_processed=pages_processed,
                    pages_unchanged=pages_unchanged,
                    pages_js_skipped=pages_js_skipped,
                )
                self.store.mark_company_status(run_id, domain_result)
                summary.domain_results.append(domain_result)
                summary.companies_succeeded += 1
                summary.pages_crawled += len(crawled)
                summary.pages_processed += pages_processed
                summary.pages_unchanged += pages_unchanged
                summary.pages_js_skipped += pages_js_skipped

            except Exception as exc:
                domain_result = DomainRunResult(
                    company_id=target.company_id,
                    normalized_domain=target.normalized_domain,
                    status="failed",
                    error=str(exc),
                )
                self.store.mark_company_status(run_id, domain_result)
                summary.domain_results.append(domain_result)
                summary.companies_failed += 1

        summary.finished_at = utc_now()
        if summary.companies_failed == 0:
            summary.status = "completed"
        elif summary.companies_succeeded > 0:
            summary.status = "partial"
        else:
            summary.status = "failed"

        return summary, emitted_pages
