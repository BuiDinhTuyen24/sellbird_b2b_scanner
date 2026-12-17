"""Supabase PostgREST repository & persistent CheckpointStore (Task D05).

Uses httpx (already in requirements.txt) directly against Supabase PostgREST (/rest/v1/*)
for zero extra dependencies, strict idempotent upserts, and easy offline MockTransport testing.
"""

from __future__ import annotations

import hashlib
import os
import unicodedata
from typing import Any, Sequence

import httpx

from app.contracts import (
    CompanyTarget,
    DomainRunResult,
    PageCheckpoint,
    ProcessedPage,
    RunSummary,
    utc_now,
)
from app.crawling.upstream_adapter import normalize_domain
from app.detection.validation import compute_chunk_layout_hash, validate_detection_output
from app.scoring.engine import scoring_fields, validate_page_scores
from app.discovery.verifier import DiscoveredCompany


REQUIRED_TABLES = (
    "companies",
    "website_pages",
    "scan_runs",
    "scan_run_companies",
    "training_signals",
)


class SupabasePersistenceError(RuntimeError):
    """Raised on missing Supabase credentials or PostgREST HTTP failures (never leaks keys)."""


def _sanitize_pg_text(value: str | None) -> str:
    """Strip NUL bytes rejected by PostgreSQL TEXT columns."""
    return (value or "").replace("\x00", "")


def _sanitize_pg_json(value: Any) -> Any:
    """Recursively strip NUL bytes from JSONB payloads before sending to PostgreSQL."""
    if isinstance(value, str):
        return value.replace("\x00", "")
    if isinstance(value, list):
        return [_sanitize_pg_json(v) for v in value]
    if isinstance(value, dict):
        return {k: _sanitize_pg_json(v) for k, v in value.items()}
    return value


def compute_evidence_hash(evidence_text: str) -> str:
    """Normalized SHA-256 hash of evidence_text for signal deduplication."""
    normalized = " ".join(unicodedata.normalize("NFC", (evidence_text or "")).split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def build_signal_id(company_id: str, page_id: str, intent: str, evidence_hash: str) -> str:
    """Deterministic signal_id matching the training_signals unique constraint."""
    raw = f"{company_id}|{page_id}|{intent}|{evidence_hash}"
    return f"sig_{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16]}"


class SupabaseRepository:
    """Supabase PostgREST repository implementing CheckpointStore + full 5-table CRUD/upsert."""

    def __init__(
        self,
        supabase_url: str | None = None,
        service_role_key: str | None = None,
        *,
        timeout_seconds: float = 20.0,
        client: httpx.Client | None = None,
    ) -> None:
        raw_url = supabase_url if supabase_url is not None else os.getenv("SUPABASE_URL", "")
        raw_key = (
            service_role_key
            if service_role_key is not None
            else os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
        )
        self.supabase_url = raw_url.strip().rstrip("/")
        self._service_role_key = raw_key.strip()
        if not self.supabase_url or not self._service_role_key:
            raise SupabasePersistenceError(
                "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in env or GitHub Secrets."
            )
        self.rest_url = f"{self.supabase_url}/rest/v1"
        self.timeout_seconds = timeout_seconds
        self._owned_client = client is None
        self._client = client or httpx.Client(timeout=timeout_seconds)
        self._active_scan_run_id: str | None = None
        self._known_companies: set[str] = set()
        self._known_scan_runs: set[str] = set()

    def close(self) -> None:
        if self._owned_client:
            self._client.close()

    def __enter__(self) -> SupabaseRepository:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def _headers(self, *, prefer: str | None = None) -> dict[str, str]:
        headers = {
            "apikey": self._service_role_key,
            "Authorization": f"Bearer {self._service_role_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if prefer:
            headers["Prefer"] = prefer
        return headers

    def _request(
        self,
        method: str,
        table: str,
        *,
        params: dict[str, str] | None = None,
        json_body: Any = None,
        prefer: str | None = None,
    ) -> Any:
        url = f"{self.rest_url}/{table}"
        try:
            resp = self._client.request(
                method,
                url,
                params=params,
                json=json_body,
                headers=self._headers(prefer=prefer),
                timeout=self.timeout_seconds,
            )
        except httpx.HTTPError as exc:
            raise SupabasePersistenceError(f"Supabase {method} {table} network error") from exc

        if resp.status_code >= 400:
            raise SupabasePersistenceError(
                f"Supabase {method} {table} failed with HTTP {resp.status_code}"
            )
        if not resp.content:
            return None
        try:
            return resp.json()
        except ValueError as exc:
            raise SupabasePersistenceError(f"Supabase {method} {table} returned invalid JSON") from exc

    def set_active_scan_run(self, scan_run_id: str | None) -> None:
        """Bind active scan_run_id so save_processed_page links training_signals to the run."""
        self._active_scan_run_id = scan_run_id

    # ── Health & Connectivity ────────────────────────────────────────────────

    def health_check(self) -> dict[str, bool]:
        """Verify five tables and the scoring migration's columns/current view."""
        status: dict[str, bool] = {}
        for table in REQUIRED_TABLES:
            columns = ("scoring_output" if table == "website_pages" else
                       "content_hash,processing_key" if table == "training_signals" else "*")
            self._request("GET", table, params={"select": columns, "limit": "0"})
            status[table] = True
        self._request("GET", "current_training_signals", params={"select": "signal_id", "limit": "0"})
        return status

    # ── 1. companies ─────────────────────────────────────────────────────────

    def _ensure_company_parent(self, company_id: str, normalized_domain: str) -> None:
        if company_id in self._known_companies:
            return
        domain = normalize_domain(normalized_domain) or company_id
        payload = {
            "company_id": company_id,
            "company_name": domain,
            "normalized_domain": domain,
            "official_url": f"https://{domain}",
            "verification_status": "unverified",
            "updated_at": utc_now().isoformat(),
        }
        self._request(
            "POST",
            "companies",
            params={"on_conflict": "company_id"},
            json_body=payload,
            prefer="resolution=ignore-duplicates,return=minimal",
        )
        self._known_companies.add(company_id)

    def upsert_company(self, company: CompanyTarget | DiscoveredCompany) -> dict[str, Any]:
        """Idempotently upsert a company by normalized_domain (preserves first_discovered_at)."""
        if isinstance(company, DiscoveredCompany):
            target = company.target
            payload: dict[str, Any] = {
                "company_id": target.company_id,
                "company_name": target.company_name,
                "normalized_domain": target.normalized_domain,
                "official_url": target.official_url,
                "verification_status": target.verification_status,
                "verification_reason": company.verification_reason,
                "industry": company.industry,
                "discovery_source": company.discovery_source,
                "discovery_query": company.discovery_query,
                "source_url": company.source_url,
                "updated_at": utc_now().isoformat(),
            }
        else:
            target = company
            payload = {
                "company_id": target.company_id,
                "company_name": target.company_name,
                "normalized_domain": target.normalized_domain,
                "official_url": target.official_url,
                "verification_status": target.verification_status,
                "updated_at": utc_now().isoformat(),
            }

        rows = self._request(
            "POST",
            "companies",
            params={"on_conflict": "normalized_domain"},
            json_body=payload,
            prefer="resolution=merge-duplicates,return=representation",
        )
        self._known_companies.add(target.company_id)
        return rows[0] if isinstance(rows, list) and rows else payload

    def upsert_companies(
        self, companies: Sequence[CompanyTarget | DiscoveredCompany]
    ) -> list[dict[str, Any]]:
        return [self.upsert_company(c) for c in companies]

    def get_company_by_domain(self, normalized_domain: str) -> dict[str, Any] | None:
        dom = normalize_domain(normalized_domain)
        rows = self._request(
            "GET",
            "companies",
            params={"select": "*", "normalized_domain": f"eq.{dom}", "limit": "1"},
        )
        return rows[0] if isinstance(rows, list) and rows else None

    def list_companies(
        self, *, verification_status: str | None = None, limit: int = 100
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {"select": "*", "order": "first_discovered_at.desc", "limit": str(limit)}
        if verification_status:
            params["verification_status"] = f"eq.{verification_status}"
        rows = self._request("GET", "companies", params=params)
        return rows if isinstance(rows, list) else []

    # ── 2. website_pages & CheckpointStore (page level) ──────────────────────

    def get_page_checkpoint(self, company_id: str, canonical_url: str) -> PageCheckpoint | None:
        """Read persistent page checkpoint for content_hash/detection_version/processing_key reuse."""
        rows = self._request(
            "GET",
            "website_pages",
            params={
                "select": (
                    "company_id,canonical_url,content_hash,detection_version,"
                    "processing_status,chunk_layout_hash,detection_output,scoring_output,processing_key"
                ),
                "company_id": f"eq.{company_id}",
                "canonical_url": f"eq.{canonical_url}",
                "limit": "1",
            },
        )
        if not isinstance(rows, list) or not rows:
            return None
        row = rows[0]
        return PageCheckpoint(
            company_id=row["company_id"],
            canonical_url=row["canonical_url"],
            content_hash=row.get("content_hash") or "",
            detection_version=row.get("detection_version"),
            processing_status=row.get("processing_status") or "processed",
            chunk_layout_hash=row.get("chunk_layout_hash"),
            detection_output=row.get("detection_output"),
            scoring_output=row.get("scoring_output"),
            processing_key=row.get("processing_key"),
        )

    def get_website_page(self, company_id: str, canonical_url: str) -> dict[str, Any] | None:
        rows = self._request(
            "GET",
            "website_pages",
            params={
                "select": "*",
                "company_id": f"eq.{company_id}",
                "canonical_url": f"eq.{canonical_url}",
                "limit": "1",
            },
        )
        return rows[0] if isinstance(rows, list) and rows else None

    def save_processed_page(
        self, page: ProcessedPage, *, scan_run_id: str | None = None
    ) -> None:
        """Atomically persist page, scores and signals using migration 003 RPC."""
        self._validate_page_for_storage(page)
        run_id = scan_run_id or self._active_scan_run_id
        signal_payloads = self._training_signal_payloads(page, scan_run_id=run_id)
        self._ensure_company_parent(page.company_id, page.canonical_url)
        if run_id and signal_payloads:
            self._ensure_scan_run_parent(run_id, processing_key=page.processing_key)
        chunk_layout_hash = compute_chunk_layout_hash(page)
        payload = {
            "page_id": page.page_id,
            "company_id": page.company_id,
            "url": page.canonical_url,
            "canonical_url": page.canonical_url,
            "page_title": _sanitize_pg_text(page.page_title),
            "clean_text": page.clean_text,
            "section_heading": _sanitize_pg_text(page.section_heading) if page.section_heading else None,
            "content_hash": page.content_hash,
            "chunk_layout_hash": chunk_layout_hash,
            "page_type": page.page_type,
            "language": page.language,
            "published_at": page.published_at or None,
            "fetched_at": page.fetched_at.isoformat(),
            "crawl_status": "ok",
            "low_context": page.low_context,
            "truncated": page.truncated,
            "unprocessed_char_count": page.unprocessed_char_count,
            "processing_status": page.processing_status,
            "detection_version": page.detection_version,
            "processing_key": page.processing_key,
            "detection_output": page.detection_output,
            "scoring_output": page.scoring_output,
            "discovered_attachments": _sanitize_pg_json(
                [a.model_dump(mode="json") for a in page.discovered_attachments]
            ),
            "updated_at": utc_now().isoformat(),
        }
        acknowledged = self._request("POST", "rpc/persist_detection_checkpoint",
            json_body={"p_page": payload, "p_signals": signal_payloads})
        if (not isinstance(acknowledged, dict) or acknowledged.get("page_id") != page.page_id
                or acknowledged.get("signals_written") != len(signal_payloads)):
            raise SupabasePersistenceError("Atomic checkpoint write was not acknowledged")

    @staticmethod
    def _validate_page_for_storage(page: ProcessedPage) -> None:
        """Reject data corruption before any request, without rewriting evidence."""
        grounded = {"page_id": page.page_id, "company_id": page.company_id,
                    "canonical_url": page.canonical_url, "clean_text": page.clean_text,
                    "detection_output": page.detection_output, "scoring_output": page.scoring_output,
                    "processing_key": page.processing_key}
        if _sanitize_pg_json(grounded) != grounded:
            raise SupabasePersistenceError("Grounded source contains PostgreSQL-incompatible NUL characters")
        try:
            if page.detection_output is not None:
                output = validate_detection_output(page.detection_output, page,
                    expected_detection_version=page.detection_version)
                if output.processing_status != page.processing_status:
                    raise ValueError("Page and Detection statuses disagree")
                identities = [(signal.intent, compute_evidence_hash(signal.evidence_text)) for signal in output.signals]
                if len(identities) != len(set(identities)):
                    raise ValueError("Distinct observations collide with current SQL signal identity")
            elif page.processing_status in ("classified", "skipped_unchanged"):
                raise ValueError("Classified pages require Detection output")
            if page.scoring_output is not None:
                validate_page_scores(page.scoring_output, page)
        except ValueError as exc:
            raise SupabasePersistenceError("Page Detection/Scoring validation failed") from exc

    # ── 3. scan_runs ─────────────────────────────────────────────────────────

    def _ensure_scan_run_parent(
        self, scan_run_id: str, *, processing_key: str | None = None
    ) -> None:
        if scan_run_id in self._known_scan_runs:
            return
        payload = {
            "scan_run_id": scan_run_id,
            "trigger_type": "manual",
            "status": "running",
            "processing_key": processing_key,
        }
        self._request(
            "POST",
            "scan_runs",
            params={"on_conflict": "scan_run_id"},
            json_body=payload,
            prefer="resolution=ignore-duplicates,return=minimal",
        )
        self._known_scan_runs.add(scan_run_id)

    def upsert_scan_run(
        self,
        summary: RunSummary,
        *,
        trigger_type: str = "manual",
        signals_count: int = 0,
        error_summary: str | None = None,
        usage_metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Idempotently upsert a pipeline RunSummary into scan_runs."""
        payload = {
            "scan_run_id": summary.scan_run_id,
            "trigger_type": trigger_type,
            "status": summary.status,
            "detection_version": summary.detection_version,
            "processing_key": summary.processing_key,
            "started_at": summary.started_at.isoformat(),
            "finished_at": summary.finished_at.isoformat() if summary.finished_at else None,
            "companies_attempted": summary.companies_attempted,
            "companies_succeeded": summary.companies_succeeded,
            "companies_partial": summary.companies_partial,
            "companies_failed": summary.companies_failed,
            "companies_skipped_resumed": summary.companies_skipped_resumed,
            "pages_crawled": summary.pages_crawled,
            "pages_processed": summary.pages_processed,
            "pages_unchanged": summary.pages_unchanged,
            "pages_reprocessed": summary.pages_reprocessed,
            "pages_js_skipped": summary.pages_js_skipped,
            "pages_truncated": summary.pages_truncated,
            "signals_count": signals_count,
            "error_summary": error_summary,
            "usage_metadata": usage_metadata or {},
        }
        rows = self._request(
            "POST",
            "scan_runs",
            params={"on_conflict": "scan_run_id"},
            json_body=payload,
            prefer="resolution=merge-duplicates,return=representation",
        )
        self._known_scan_runs.add(summary.scan_run_id)
        return rows[0] if isinstance(rows, list) and rows else payload

    def get_scan_run(self, scan_run_id: str) -> dict[str, Any] | None:
        rows = self._request(
            "GET",
            "scan_runs",
            params={"select": "*", "scan_run_id": f"eq.{scan_run_id}", "limit": "1"},
        )
        return rows[0] if isinstance(rows, list) and rows else None

    # ── 4. scan_run_companies & CheckpointStore (company level) ──────────────

    def mark_company_status(self, scan_run_id: str, result: DomainRunResult) -> None:
        """Persist per-company run status & processing_key for cross-run resume checkpointing."""
        self._ensure_scan_run_parent(scan_run_id, processing_key=result.processing_key)
        self._ensure_company_parent(result.company_id, result.normalized_domain)
        payload = {
            "scan_run_id": scan_run_id,
            "company_id": result.company_id,
            "normalized_domain": result.normalized_domain,
            "status": result.status,
            "processing_key": result.processing_key,
            "pages_crawled": result.pages_crawled,
            "pages_processed": result.pages_processed,
            "pages_unchanged": result.pages_unchanged,
            "pages_reprocessed": result.pages_reprocessed,
            "pages_js_skipped": result.pages_js_skipped,
            "pages_truncated": result.pages_truncated,
            "error": result.error,
            "updated_at": utc_now().isoformat(),
        }
        self._request(
            "POST",
            "scan_run_companies",
            params={"on_conflict": "scan_run_id,company_id"},
            json_body=payload,
            prefer="resolution=merge-duplicates,return=minimal",
        )
        if result.status in ("completed", "partial"):
            now_iso = utc_now().isoformat()
            self._request(
                "PATCH",
                "companies",
                params={"company_id": f"eq.{result.company_id}"},
                json_body={"last_scanned_at": now_iso, "updated_at": now_iso},
                prefer="return=minimal",
            )

    def get_company_status(self, scan_run_id: str, company_id: str) -> DomainRunResult | None:
        rows = self._request(
            "GET",
            "scan_run_companies",
            params={
                "select": (
                    "company_id,normalized_domain,status,processing_key,"
                    "pages_crawled,pages_processed,pages_unchanged,pages_reprocessed,"
                    "pages_js_skipped,pages_truncated,error"
                ),
                "scan_run_id": f"eq.{scan_run_id}",
                "company_id": f"eq.{company_id}",
                "limit": "1",
            },
        )
        if not isinstance(rows, list) or not rows:
            return None
        row = rows[0]
        return DomainRunResult(
            company_id=row["company_id"],
            normalized_domain=row["normalized_domain"],
            status=row.get("status") or "pending",
            processing_key=row.get("processing_key"),
            pages_crawled=int(row.get("pages_crawled") or 0),
            pages_processed=int(row.get("pages_processed") or 0),
            pages_unchanged=int(row.get("pages_unchanged") or 0),
            pages_reprocessed=int(row.get("pages_reprocessed") or 0),
            pages_js_skipped=int(row.get("pages_js_skipped") or 0),
            pages_truncated=int(row.get("pages_truncated") or 0),
            error=row.get("error"),
        )

    def is_company_completed(self, scan_run_id: str, company_id: str) -> bool:
        res = self.get_company_status(scan_run_id, company_id)
        return res is not None and res.status == "completed"

    # ── 5. training_signals ──────────────────────────────────────────────────

    def upsert_training_signals(
        self,
        page: ProcessedPage,
        *,
        scan_run_id: str | None = None,
        page_id_override: str | None = None,
    ) -> list[dict[str, Any]]:
        """Compatibility entrypoint: signal writes also commit the matching checkpoint."""
        if page_id_override is not None and page_id_override != page.page_id:
            raise SupabasePersistenceError("Page identity conflict requires migration review")
        self.save_processed_page(page, scan_run_id=scan_run_id)
        return self._training_signal_payloads(page, scan_run_id=scan_run_id or self._active_scan_run_id)

    def _training_signal_payloads(
        self, page: ProcessedPage, *, scan_run_id: str | None,
    ) -> list[dict[str, Any]]:
        """Build bound SQL rows without altering Detection output or making requests."""
        self._validate_page_for_storage(page)
        output = page.detection_output
        if not isinstance(output, dict):
            return []
        raw_signals = output.get("signals")
        if not isinstance(raw_signals, list) or not raw_signals:
            return []

        saved_rows: list[dict[str, Any]] = []
        for signal_index, sig in enumerate(raw_signals):
            if not isinstance(sig, dict):
                continue
            evidence_text = sig["evidence_text"]
            intent = (sig.get("intent") or "").strip()
            if not evidence_text or not intent:
                continue
            evidence_hash = compute_evidence_hash(evidence_text)
            signal_id = build_signal_id(page.company_id, page.page_id, intent, evidence_hash)
            payload = {
                "signal_id": signal_id,
                "company_id": page.company_id,
                "page_id": page.page_id,
                "scan_run_id": scan_run_id,
                "intent": intent,
                "demand_status": sig.get("demand_status") or "unknown",
                "business_role": sig.get("business_role") or "unknown",
                "qualification": sig.get("qualification") or "excluded",
                "topics": sig.get("topics") or [],
                "evidence_text": evidence_text,
                "evidence_hash": evidence_hash,
                "evidence_start": sig.get("evidence_start"),
                "evidence_end": sig.get("evidence_end"),
                "chunk_indexes": sig.get("chunk_indexes") or [],
                "evidence_validated": bool(sig.get("evidence_validated", False)),
                "classification_source": sig.get("classification_source"),
                "confidence": sig.get("confidence"),
                "confidence_method": sig.get("confidence_method"),
                "review_status": sig.get("review_status") or "needs_review",
                "review_reasons": sig.get("review_reasons") or [],
                "reason": sig.get("reason"),
                "score": None,
                "score_band": None,
                "score_components": {},
                "detection_version": output.get("detection_version") or page.detection_version,
                "content_hash": page.content_hash,
                "processing_key": page.processing_key,
                "rule_version": sig.get("rule_version") or output.get("detection_version"),
                "score_explanation": {},
            }
            if page.scoring_output is not None:
                payload.update(scoring_fields(page, signal_index))
            saved_rows.append(payload)

        return saved_rows

    def list_training_signals(
        self,
        *,
        company_id: str | None = None,
        review_status: str | None = None,
        limit: int = 100,
        current_only: bool = True,
    ) -> list[dict[str, Any]]:
        params: dict[str, str] = {"select": "*", "order": "detected_at.desc", "limit": str(limit)}
        if company_id:
            params["company_id"] = f"eq.{company_id}"
        if review_status:
            params["review_status"] = f"eq.{review_status}"
        rows = self._request("GET", "current_training_signals" if current_only else "training_signals", params=params)
        return rows if isinstance(rows, list) else []


class SupabaseCheckpointStore(SupabaseRepository):
    """Named CheckpointStore implementation discovered automatically by scripts/run_pipeline.py."""


def create_checkpoint_store(**kwargs: Any) -> SupabaseCheckpointStore:
    """Factory function discovered by scripts/run_pipeline.py."""
    return SupabaseCheckpointStore(**kwargs)
