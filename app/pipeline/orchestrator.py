"""Batch pipeline orchestrator with resume checkpointing, JSON output, and versioned reprocessing."""

from __future__ import annotations

import json
import uuid
from typing import Any, Callable, Protocol

from app.contracts import (
    CompanyTarget,
    CrawledPage,
    DomainRunResult,
    PageCheckpoint,
    ProcessedPage,
    RunSummary,
    utc_now,
)
from app.crawling.crawler import WebsiteCrawler
from app.extraction.content_processor import ContentProcessor


class CheckpointStore(Protocol):
    """Abstract checkpoint & idempotency store (backed by Supabase tables in sql/001_initial_schema.sql)."""

    def get_page_checkpoint(self, company_id: str, canonical_url: str) -> PageCheckpoint | None:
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
        self._page_checkpoints: dict[tuple[str, str], PageCheckpoint] = {}
        self.saved_pages: list[ProcessedPage] = []
        self._company_statuses: dict[tuple[str, str], DomainRunResult] = {}

    def get_page_checkpoint(self, company_id: str, canonical_url: str) -> PageCheckpoint | None:
        return self._page_checkpoints.get((company_id, canonical_url))

    def save_processed_page(self, page: ProcessedPage) -> None:
        self._page_checkpoints[(page.company_id, page.canonical_url)] = PageCheckpoint(
            company_id=page.company_id,
            canonical_url=page.canonical_url,
            content_hash=page.content_hash,
            detection_version=page.detection_version,
            processing_status=page.processing_status,
        )
        self.saved_pages.append(page)

    def mark_company_status(self, scan_run_id: str, result: DomainRunResult) -> None:
        self._company_statuses[(scan_run_id, result.company_id)] = result

    def is_company_completed(self, scan_run_id: str, company_id: str) -> bool:
        res = self._company_statuses.get((scan_run_id, company_id))
        return res is not None and res.status == "completed"

    def get_company_status(self, scan_run_id: str, company_id: str) -> DomainRunResult | None:
        return self._company_statuses.get((scan_run_id, company_id))


def serialize_run_output(summary: RunSummary, pages: list[ProcessedPage]) -> str:
    """Serialize RunSummary and ProcessedPage JSON outputs for downstream stages / logs."""
    payload = {
        "summary": summary.model_dump(mode="json"),
        "pages": [p.model_dump(mode="json") for p in pages],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


class PipelineOrchestrator:
    """Coordinates Crawling -> Content Processing -> optional Detection -> CheckpointStore."""

    def __init__(
        self,
        crawler: WebsiteCrawler | None = None,
        processor: ContentProcessor | None = None,
        checkpoint_store: CheckpointStore | None = None,
        detector: Callable[[ProcessedPage], dict[str, Any]] | None = None,
        detection_version: str = "rules-v1",
        on_processed_page: Callable[[ProcessedPage], None] | None = None,
    ) -> None:
        self.crawler = crawler or WebsiteCrawler()
        self.processor = processor or ContentProcessor(
            max_chunk_chars=self.crawler.config.max_chunk_chars,
            max_chunks_per_page=self.crawler.config.max_chunks_per_page,
        )
        self.store: CheckpointStore = checkpoint_store or InMemoryCheckpointStore()
        self.detector = detector
        self.detection_version = detection_version
        self.on_processed_page = on_processed_page

    async def run_batch(
        self,
        targets: list[CompanyTarget],
        scan_run_id: str | None = None,
    ) -> tuple[RunSummary, list[ProcessedPage]]:
        """Run pipeline across a batch of verified companies with resume & versioned reprocessing."""
        run_id = scan_run_id or f"run_{uuid.uuid4().hex[:12]}"
        summary = RunSummary(
            scan_run_id=run_id,
            status="running",
            detection_version=self.detection_version,
        )
        emitted_pages: list[ProcessedPage] = []

        for target in targets:
            # Resume support: skip companies already completed in this scan_run_id
            if self.store.is_company_completed(run_id, target.company_id):
                summary.companies_skipped_resumed += 1
                summary.domain_results.append(
                    DomainRunResult(
                        company_id=target.company_id,
                        normalized_domain=target.normalized_domain,
                        status="skipped",
                    )
                )
                continue

            # Mark company as 'running' before crawling (aligned with scan_run_companies.status)
            self.store.mark_company_status(
                run_id,
                DomainRunResult(
                    company_id=target.company_id,
                    normalized_domain=target.normalized_domain,
                    status="running",
                ),
            )

            summary.companies_attempted += 1
            try:
                crawled: list[CrawledPage] = await self.crawler.crawl_company(target)
                pages_processed = 0
                pages_unchanged = 0
                pages_reprocessed = 0
                pages_js_skipped = 0
                pages_truncated = 0

                for page in crawled:
                    if page.crawl_status == "js_rendered_skipped":
                        pages_js_skipped += 1
                        continue
                    if page.crawl_status != "ok" or not page.raw_html:
                        continue

                    processed = self.processor.process(page, normalized_domain=target.normalized_domain)
                    processed.detection_version = self.detection_version

                    prev_cp = self.store.get_page_checkpoint(
                        processed.company_id, processed.canonical_url
                    )
                    content_same = (
                        prev_cp is not None
                        and bool(processed.content_hash)
                        and prev_cp.content_hash == processed.content_hash
                    )
                    version_same = (
                        prev_cp is not None
                        and prev_cp.detection_version == self.detection_version
                    )

                    if content_same and version_same:
                        pages_unchanged += 1
                        continue

                    if prev_cp is not None:
                        pages_reprocessed += 1

                    if processed.truncated:
                        pages_truncated += 1

                    # Integrate optional Detection JSON output & per-chunk processing_status
                    if self.detector is not None:
                        try:
                            processed.detection_output = self.detector(processed)
                            for chunk in processed.chunks:
                                chunk.processing_status = "classified"
                            processed.processing_status = (
                                "partial_truncated" if processed.truncated else "classified"
                            )
                        except Exception as det_exc:
                            processed.detection_output = {"error": str(det_exc)}
                            for chunk in processed.chunks:
                                chunk.processing_status = "failed"
                            processed.processing_status = "failed"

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
                    pages_reprocessed=pages_reprocessed,
                    pages_js_skipped=pages_js_skipped,
                    pages_truncated=pages_truncated,
                )
                self.store.mark_company_status(run_id, domain_result)
                summary.domain_results.append(domain_result)
                summary.companies_succeeded += 1
                summary.pages_crawled += len(crawled)
                summary.pages_processed += pages_processed
                summary.pages_unchanged += pages_unchanged
                summary.pages_reprocessed += pages_reprocessed
                summary.pages_js_skipped += pages_js_skipped
                summary.pages_truncated += pages_truncated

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
        elif summary.companies_succeeded > 0 or summary.companies_skipped_resumed > 0:
            summary.status = "partial"
        else:
            summary.status = "failed"

        return summary, emitted_pages
