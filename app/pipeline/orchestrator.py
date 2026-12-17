"""Batch pipeline orchestrator with resume checkpointing, JSON output, and versioned reprocessing."""

from __future__ import annotations

import hashlib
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
from app.crawling.url_priority import is_same_domain
from app.extraction.content_processor import ContentProcessor
from app.detection.engine import error_details, failure_output
from app.detection.validation import compute_chunk_layout_hash, validate_detection_output
from app.scoring.engine import validate_page_scores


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

    def get_company_status(self, scan_run_id: str, company_id: str) -> DomainRunResult | None:
        ...


class InMemoryCheckpointStore:
    """In-memory implementation for local runs and unit/integration testing."""

    def __init__(self) -> None:
        self._page_checkpoints: dict[tuple[str, str], PageCheckpoint] = {}
        self.saved_pages: list[ProcessedPage] = []
        self._company_statuses: dict[tuple[str, str], DomainRunResult] = {}

    def get_page_checkpoint(self, company_id: str, canonical_url: str) -> PageCheckpoint | None:
        checkpoint = self._page_checkpoints.get((company_id, canonical_url))
        return checkpoint.model_copy(deep=True) if checkpoint else None

    def save_processed_page(self, page: ProcessedPage) -> None:
        checkpoint = PageCheckpoint(
            company_id=page.company_id,
            canonical_url=page.canonical_url,
            content_hash=page.content_hash,
            detection_version=page.detection_version,
            processing_status=page.processing_status,
            chunk_layout_hash=compute_chunk_layout_hash(page),
            detection_output=page.detection_output,
            scoring_output=page.scoring_output,
            processing_key=page.processing_key,
        ).model_copy(deep=True)
        self._page_checkpoints[(page.company_id, page.canonical_url)] = checkpoint
        self.saved_pages.append(page.model_copy(deep=True))

    def mark_company_status(self, scan_run_id: str, result: DomainRunResult) -> None:
        self._company_statuses[(scan_run_id, result.company_id)] = result.model_copy(deep=True)

    def is_company_completed(self, scan_run_id: str, company_id: str) -> bool:
        res = self._company_statuses.get((scan_run_id, company_id))
        return res is not None and res.status == "completed"

    def get_company_status(self, scan_run_id: str, company_id: str) -> DomainRunResult | None:
        result = self._company_statuses.get((scan_run_id, company_id))
        return result.model_copy(deep=True) if result else None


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
        detection_version: str | None = None,
        on_processed_page: Callable[[ProcessedPage], dict[str, Any] | None] | None = None,
        downstream_version: str = "downstream-v1",
    ) -> None:
        self.crawler = crawler or WebsiteCrawler()
        self.processor = processor or ContentProcessor(
            max_chunk_chars=self.crawler.config.max_chunk_chars,
            max_chunks_per_page=self.crawler.config.max_chunks_per_page,
        )
        self.store: CheckpointStore = checkpoint_store or InMemoryCheckpointStore()
        self.detector = detector
        detector_version = getattr(detector, "detection_version", None)
        if detection_version and detector_version and detection_version != detector_version:
            raise ValueError("Pipeline and detector versions must agree")
        self.detection_version = detection_version or detector_version or "rules-v1"
        self.requires_scores = getattr(on_processed_page, "scoring_version", None) is not None
        scorer_version = getattr(on_processed_page, "processing_version", None)
        if scorer_version is not None:
            downstream_version = f"{downstream_version}.{scorer_version}"
        if on_processed_page is not None and not downstream_version.strip():
            raise ValueError("Downstream callback version must be nonempty")
        self.processing_key = hashlib.sha256(json.dumps({
            "stage": "detection" if detector is not None else "processing",
            "detection_version": self.detection_version,
            "max_chunk_chars": self.processor.max_chunk_chars,
            "max_chunks_per_page": self.processor.max_chunks_per_page,
            "processing_contract": "content-v2.publisher-identity",
            "downstream_enabled": on_processed_page is not None,
            "downstream_version": downstream_version if on_processed_page is not None else None,
        }, sort_keys=True).encode("utf-8")).hexdigest()
        self.on_processed_page = on_processed_page

    async def run_batch(
        self,
        targets: list[CompanyTarget],
        scan_run_id: str | None = None,
    ) -> tuple[RunSummary, list[ProcessedPage]]:
        """Run with validated results and checkpoints scoped to mode/version/chunk policy."""
        run_id = scan_run_id or f"run_{uuid.uuid4().hex[:12]}"
        summary = RunSummary(scan_run_id=run_id, status="running",
                             detection_version=self.detection_version,
                             processing_key=self.processing_key)
        emitted_pages: list[ProcessedPage] = []

        for target in targets:
            # Corrected publisher identity can change actor attribution even
            # when clean_text is unchanged; bind both company/page resume to it.
            target_key = hashlib.sha256(json.dumps({"pipeline": self.processing_key,
                "publisher_name": target.company_name}, sort_keys=True).encode()).hexdigest()
            stats = dict(pages_crawled=0, pages_processed=0, pages_unchanged=0,
                         pages_reprocessed=0, pages_js_skipped=0, pages_truncated=0)
            attempted = False
            try:
                # Verification can be revoked after a previous completed run.
                # Check it before either checkpoint reuse or any crawler call.
                if target.verification_status != "verified":
                    raise ValueError("company_unverified")
                getter = getattr(self.store, "get_company_status", None)
                previous_company = getter(run_id, target.company_id) if callable(getter) else None
                if (previous_company is not None and previous_company.status == "completed"
                        and previous_company.processing_key == target_key):
                    summary.companies_skipped_resumed += 1
                    summary.domain_results.append(DomainRunResult(
                        company_id=target.company_id, normalized_domain=target.normalized_domain,
                        status="skipped", processing_key=target_key,
                    ))
                    continue
                summary.companies_attempted += 1
                attempted = True
                self.store.mark_company_status(run_id, DomainRunResult(
                    company_id=target.company_id, normalized_domain=target.normalized_domain,
                    status="running", processing_key=target_key,
                ))
                crawled: list[CrawledPage] = await self.crawler.crawl_company(target)
                stats["pages_crawled"] = len(crawled)
                failed_pages, partial_pages, completed_pages = 0, 0, 0
                problems: list[str] = []

                for page in crawled:
                    if page.company_id != target.company_id or not is_same_domain(page.canonical_url, target.normalized_domain):
                        failed_pages += 1
                        problems.append("crawler_source_mismatch")
                        continue
                    if page.crawl_status == "js_rendered_skipped":
                        stats["pages_js_skipped"] += 1
                        continue
                    if page.crawl_status != "ok" or not page.raw_html:
                        if page.crawl_status in ("http_error", "timeout", "error", "unsafe_url") or page.crawl_status == "ok":
                            failed_pages += 1
                            problems.append("crawl_failed_or_empty")
                        continue
                    try:
                        processed = self.processor.process(page, normalized_domain=target.normalized_domain)
                        processed.publisher_name = target.company_name
                        processed.detection_version = self.detection_version
                        processed.processing_key = target_key
                        checkpoint = self.store.get_page_checkpoint(processed.company_id, processed.canonical_url)
                        matches = (
                            checkpoint is not None
                            and bool(processed.content_hash)
                            and checkpoint.content_hash == processed.content_hash
                            and checkpoint.detection_version == self.detection_version
                            and checkpoint.processing_key == target_key
                            and checkpoint.chunk_layout_hash == compute_chunk_layout_hash(processed)
                        )
                        previous_output = checkpoint.detection_output if matches else None
                        if self.detector is None:
                            reusable = (matches and checkpoint.processing_status == "processed"
                                        and checkpoint.detection_output is None)
                        else:
                            reusable = False
                            if matches and checkpoint.processing_status == "classified" and previous_output is not None:
                                try:
                                    cached = validate_detection_output(previous_output, processed,
                                                                       expected_detection_version=self.detection_version)
                                    reusable = cached.processing_status == "classified"
                                    if reusable and self.requires_scores:
                                        score_source = processed.model_copy(deep=True)
                                        score_source.detection_output = previous_output
                                        validate_page_scores(checkpoint.scoring_output, score_source)
                                except Exception:
                                    previous_output = None
                        if reusable:
                            stats["pages_unchanged"] += 1
                            continue
                        if checkpoint is not None:
                            stats["pages_reprocessed"] += 1
                        if processed.truncated:
                            stats["pages_truncated"] += 1

                        validated = None
                        if self.detector is not None:
                            try:
                                resumable = getattr(self.detector, "detect", None)
                                source_copy = processed.model_copy(deep=True)
                                raw = (resumable(source_copy, previous_output=previous_output)
                                       if callable(resumable) else self.detector(source_copy))
                                validated = validate_detection_output(raw, processed,
                                                                      expected_detection_version=self.detection_version)
                                if validated.processing_status not in ("classified", "partial_truncated", "failed"):
                                    raise ValueError("Nonterminal detector result")
                                processed.detection_output = validated.model_dump(mode="json")
                                processed.processing_status = validated.processing_status
                                statuses = {result.chunk_index: result.processing_status for result in validated.chunk_results}
                                for chunk in processed.chunks:
                                    chunk.processing_status = statuses[chunk.chunk_index]
                            except Exception as exc:
                                code, retryable = error_details(exc)
                                processed.processing_status = "failed"
                                try:
                                    processed.detection_output = failure_output(
                                        processed, self.detection_version, code, retryable=retryable)
                                except Exception:
                                    processed.detection_output = None
                                for chunk in processed.chunks:
                                    chunk.processing_status = "failed"

                        # Downstream writes must succeed before checkpointing completion.
                        # Give callbacks an isolated snapshot; they cannot rewrite validated source.
                        if self.on_processed_page is not None and processed.processing_status != "failed":
                            try:
                                score_result = self.on_processed_page(processed.model_copy(deep=True))
                                if score_result is not None:
                                    processed.scoring_output = validate_page_scores(score_result, processed)
                                elif self.requires_scores and processed.processing_status == "classified":
                                    raise ValueError("Scorer did not return scores")
                            except Exception:
                                processed.processing_status = "failed"
                                if validated is not None:
                                    processed.detection_output = failure_output(
                                        processed, self.detection_version, "downstream_callback_failed",
                                        retryable=True, previous=validated)
                                problems.append("downstream_callback_failed")
                        self.store.save_processed_page(processed)
                        emitted_pages.append(processed.model_copy(deep=True))
                        stats["pages_processed"] += 1
                        if processed.processing_status == "failed":
                            failed_pages += 1
                            problems.append("page_processing_failed")
                        elif processed.processing_status == "partial_truncated":
                            partial_pages += 1
                            problems.append("unprocessed_content")
                        else:
                            completed_pages += 1
                    except Exception:
                        # Keep processing other URLs. No exception body/provider secrets in logs.
                        failed_pages += 1
                        problems.append("page_processing_or_persistence_failed")

                has_progress = completed_pages + partial_pages + stats["pages_unchanged"] > 0
                status = ("partial" if has_progress else "failed") if failed_pages else (
                    "partial" if partial_pages else "completed")
                result = DomainRunResult(
                    company_id=target.company_id, normalized_domain=target.normalized_domain,
                    status=status, processing_key=target_key,
                    error=",".join(dict.fromkeys(problems)) or None, **stats,
                )
            except Exception:
                if not attempted:
                    summary.companies_attempted += 1
                result = DomainRunResult(
                    company_id=target.company_id, normalized_domain=target.normalized_domain,
                    status="failed", processing_key=target_key,
                    error=("company_unverified" if target.verification_status != "verified"
                           else "domain_processing_failed"), **stats,
                )
            try:
                self.store.mark_company_status(run_id, result)
            except Exception:
                result.status = "failed"
                result.error = "company_checkpoint_write_failed"
            summary.domain_results.append(result)
            if result.status == "completed":
                summary.companies_succeeded += 1
            elif result.status == "partial":
                summary.companies_partial += 1
            else:
                summary.companies_failed += 1
            for name, value in stats.items():
                setattr(summary, name, getattr(summary, name) + value)

        summary.finished_at = utc_now()
        statuses = [result.status for result in summary.domain_results]
        incomplete = any(status in ("failed", "partial") for status in statuses)
        progress = any(status in ("completed", "partial", "skipped") for status in statuses)
        summary.status = ("partial" if progress else "failed") if incomplete else "completed"
        return summary, emitted_pages
