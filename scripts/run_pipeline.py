"""Full MVP pipeline CLI entrypoint (Phước – P0 deliverable).

Connects:
  Discovery (Serper or explicit --urls)
    -> Verified-only gate (<= max_companies, default 30)
    -> Crawler (<= max_pages/domain, default 15)
    -> Extraction (ContentProcessor)
    -> Detection (RulesPageDetector baseline)
    -> Optional Scoring hook (app.scoring when available)
    -> Persistence / CheckpointStore (Supabase adapter when available, else in-memory)

Outputs clean JSON artifacts + log file to --output-dir (never logs secrets).
"""

from __future__ import annotations

import argparse
import asyncio
import importlib
import json
import logging
import os
import sys
import uuid
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.contracts import (  # noqa: E402
    CompanyTarget,
    CrawlerConfig,
    ProcessedPage,
    RunSummary,
)
from app.crawling.crawler import WebsiteCrawler  # noqa: E402
from app.crawling.upstream_adapter import normalize_domain  # noqa: E402
from app.detection.engine import RulesPageDetector  # noqa: E402
from app.detection.run_quality import summarize_run_quality  # noqa: E402
from app.discovery.serper import SerperSearchProvider, load_queries_config  # noqa: E402
from app.discovery.verifier import build_company_id, discover_and_normalize  # noqa: E402
from app.pipeline.orchestrator import (  # noqa: E402
    CheckpointStore,
    InMemoryCheckpointStore,
    PipelineOrchestrator,
    serialize_run_output,
)

DEFAULT_MAX_COMPANIES = 30
DEFAULT_MAX_PAGES_PER_DOMAIN = 15
DEFAULT_QUERIES_PATH = ROOT / "config" / "queries.yml"


def _close_logger(logger: logging.Logger) -> None:
    for handler in list(logger.handlers):
        handler.flush()
        handler.close()
        logger.removeHandler(handler)


def _setup_logging(log_file: Path) -> logging.Logger:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("sellbird.pipeline")
    logger.setLevel(logging.INFO)
    _close_logger(logger)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)
    return logger


def _load_optional_supabase_store(use_supabase: bool, logger: logging.Logger) -> CheckpointStore:
    """Resolve app.persistence Supabase store when requested and implemented by Dũng."""
    if not use_supabase:
        logger.info("Persistence: InMemoryCheckpointStore (use --use-supabase to enable Supabase)")
        return InMemoryCheckpointStore()

    if not os.getenv("SUPABASE_URL", "").strip() or not os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip():
        raise RuntimeError(
            "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY must be set in env/GitHub Secrets when --use-supabase is enabled."
        )

    try:
        mod = importlib.import_module("app.persistence")
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "app.persistence is not available yet. Wait for Dũng's Supabase adapter before enabling --use-supabase."
        ) from exc

    for attr in ("SupabaseCheckpointStore", "SupabaseRepository", "create_checkpoint_store"):
        factory = getattr(mod, attr, None)
        if callable(factory):
            logger.info("Persistence: %s (app.persistence)", attr)
            return factory()

    raise RuntimeError(
        "app.persistence found, but missing SupabaseCheckpointStore / SupabaseRepository / create_checkpoint_store."
    )


def _load_optional_scorer(
    enable_scoring: bool, logger: logging.Logger
) -> Callable[[ProcessedPage], dict[str, Any] | None] | None:
    """Resolve the Scoring callback that returns a separately validated sidecar."""
    if not enable_scoring:
        return None
    try:
        mod = importlib.import_module("app.scoring")
    except ModuleNotFoundError:
        logger.info("Scoring: app.scoring not installed yet; skipping scoring stage.")
        return None

    for attr in ("score_processed_page", "score_page", "Scorer"):
        fn = getattr(mod, attr, None)
        if callable(fn):
            logger.info("Scoring: wired to app.scoring.%s", attr)
            return fn() if attr == "Scorer" else fn

    logger.warning("Scoring: app.scoring exists without score_processed_page/score_page; skipping.")
    return None


def build_targets_from_urls(urls: list[str], *, max_companies: int) -> list[CompanyTarget]:
    """Convert explicit official URLs (for controlled 3-5 company pilot runs) into verified targets."""
    targets: list[CompanyTarget] = []
    seen_domains: set[str] = set()
    for raw in urls:
        if len(targets) >= max_companies:
            break
        url = raw.strip()
        if not url:
            continue
        if "://" not in url:
            url = f"https://{url}"
        domain = normalize_domain(url)
        if not domain or domain in seen_domains:
            continue
        seen_domains.add(domain)
        targets.append(
            CompanyTarget(
                company_id=build_company_id(domain),
                company_name=domain,
                normalized_domain=domain,
                official_url=url,
                verification_status="verified",
            )
        )
    return targets


def filter_verified_targets(
    targets: list[CompanyTarget], *, max_companies: int
) -> tuple[list[CompanyTarget], int]:
    """Strictly allow only verified companies, capped at max_companies/run."""
    verified: list[CompanyTarget] = []
    unverified_count = 0
    for target in targets:
        if target.verification_status != "verified":
            unverified_count += 1
            continue
        if len(verified) < max_companies:
            verified.append(target)
    return verified, unverified_count


def load_company_targets(path: str | Path, *, max_companies: int) -> list[CompanyTarget]:
    """Read previously verified/curated identities without inventing brand aliases.

    Input is a list of CompanyTarget records. Verification must be explicit;
    unverified records remain unverified and are filtered before crawling.
    """
    records = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(records,list):
        raise ValueError("Company input must be a JSON array")
    results, seen, seen_ids = [], set(), set()
    for row in records:
        if not isinstance(row,dict) or "verification_status" not in row:
            raise ValueError("Company input requires an explicit verification_status")
        target = CompanyTarget.model_validate(row)
        parsed = urlsplit(target.official_url)
        if (not target.company_name.strip() or not target.company_id.strip()
                or parsed.scheme not in ("http","https") or parsed.username or parsed.password
                or not parsed.hostname or normalize_domain(target.official_url) != target.normalized_domain):
            raise ValueError("Invalid company identity/official URL")
        if target.normalized_domain in seen or target.company_id in seen_ids:
            raise ValueError("Duplicate company domain/ID in input")
        seen.add(target.normalized_domain)
        seen_ids.add(target.company_id)
        results.append(target)
    # Validate every record, including any rows beyond the execution cap.
    return results[:max(1,min(max_companies,DEFAULT_MAX_COMPANIES))]


async def run_pipeline(
    *,
    mode: str = "urls",
    urls: list[str] | None = None,
    companies_file: str | Path | None = None,
    queries_path: str | Path = DEFAULT_QUERIES_PATH,
    max_companies: int = DEFAULT_MAX_COMPANIES,
    max_pages: int = DEFAULT_MAX_PAGES_PER_DOMAIN,
    delay: float | None = None,
    scan_run_id: str | None = None,
    enable_detection: bool = True,
    enable_scoring: bool = True,
    use_supabase: bool = False,
    dry_run_discovery: bool = False,
    output_dir: str | Path = "artifacts/pipeline_run",
    checkpoint_store: CheckpointStore | None = None,
    crawler: WebsiteCrawler | None = None,
    discovery_provider: Any | None = None,
    discovery_http_client: Any | None = None,
) -> tuple[RunSummary, list[ProcessedPage], int]:
    """Execute the full MVP pipeline and write summary/pages/log artifacts."""
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    logger = _setup_logging(out_path / "pipeline.log")
    try:
        return await _run_pipeline_with_logger(
            logger=logger,
            out_path=out_path,
            mode=mode,
            urls=urls,
            companies_file=companies_file,
            queries_path=queries_path,
            max_companies=max_companies,
            max_pages=max_pages,
            delay=delay,
            scan_run_id=scan_run_id,
            enable_detection=enable_detection,
            enable_scoring=enable_scoring,
            use_supabase=use_supabase,
            dry_run_discovery=dry_run_discovery,
            checkpoint_store=checkpoint_store,
            crawler=crawler,
            discovery_provider=discovery_provider,
            discovery_http_client=discovery_http_client,
        )
    finally:
        _close_logger(logger)


async def _run_pipeline_with_logger(
    *,
    logger: logging.Logger,
    out_path: Path,
    mode: str,
    urls: list[str] | None,
    queries_path: str | Path,
    max_companies: int,
    max_pages: int,
    delay: float | None,
    scan_run_id: str | None,
    enable_detection: bool,
    enable_scoring: bool,
    use_supabase: bool,
    dry_run_discovery: bool,
    checkpoint_store: CheckpointStore | None,
    crawler: WebsiteCrawler | None,
    discovery_provider: Any | None,
    discovery_http_client: Any | None = None,
    companies_file: str | Path | None = None,
) -> tuple[RunSummary, list[ProcessedPage], int]:

    capped_companies = max(1, min(max_companies, DEFAULT_MAX_COMPANIES))
    run_id = (scan_run_id or "").strip() or f"run_{uuid.uuid4().hex[:12]}"

    logger.info(
        "Starting Sellbird pipeline | run_id=%s mode=%s max_companies=%d max_pages=%d detection=%s supabase=%s",
        run_id,
        mode,
        capped_companies,
        max_pages,
        enable_detection,
        use_supabase,
    )

    # 1. Discovery
    raw_targets: list[CompanyTarget] = []
    discovered_objects: list[Any] = []
    discovered_meta: list[dict[str, Any]] = []
    if companies_file is not None and (mode != "urls" or urls):
        raise ValueError("Use companies_file with mode=urls and without additional URLs")
    if mode == "urls":
        raw_targets = (load_company_targets(companies_file,max_companies=capped_companies) if companies_file
                       else build_targets_from_urls(urls or [],max_companies=capped_companies))
        discovered_objects = list(raw_targets)
        logger.info("Loaded %d target(s) from %s",len(raw_targets),"company metadata" if companies_file else "explicit URLs")
    elif mode == "discovery":
        config = load_queries_config(queries_path)
        config.max_companies_per_run = min(config.max_companies_per_run, capped_companies)
        provider = discovery_provider or SerperSearchProvider()
        discovered = await discover_and_normalize(
            provider, config, http_client=discovery_http_client
        )
        discovered_objects = list(discovered)
        raw_targets = [d.target for d in discovered]
        discovered_meta = [d.model_dump(mode="json") for d in discovered]
        logger.info(
            "Discovery returned %d candidate company domain(s) from %d query(ies)",
            len(raw_targets),
            len(config.queries),
        )
    else:
        raise ValueError(f"Unsupported mode: {mode!r}. Expected 'urls' or 'discovery'.")

    verified_targets, unverified_skipped = filter_verified_targets(
        raw_targets, max_companies=capped_companies
    )
    if unverified_skipped:
        logger.warning("Skipped %d unverified target(s) before crawling", unverified_skipped)
    logger.info("Verified targets queued for crawl: %d", len(verified_targets))

    if dry_run_discovery:
        summary = RunSummary(scan_run_id=run_id, status="completed")
        (out_path / "run_summary.json").write_text(
            json.dumps(
                {
                    "summary": summary.model_dump(mode="json"),
                    "dry_run_discovery": True,
                    "unverified_skipped": unverified_skipped,
                    "targets": [t.model_dump(mode="json") for t in verified_targets],
                    "discovered": discovered_meta,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        logger.info("Dry-run discovery completed. Wrote %s", out_path / "run_summary.json")
        return summary, [], 0

    # 2. Wire Persistence, Crawler, Detection, and optional Scoring
    owned_store = checkpoint_store is None
    store = checkpoint_store or _load_optional_supabase_store(use_supabase, logger)
    crawler_cfg = CrawlerConfig.from_env()
    crawler_cfg.max_pages_per_domain = max(1, min(max_pages, DEFAULT_MAX_PAGES_PER_DOMAIN))
    if delay is not None:
        crawler_cfg.crawl_delay_seconds = max(0.0, delay)
    active_crawler = crawler or WebsiteCrawler(config=crawler_cfg)

    detector = RulesPageDetector() if enable_detection else None
    scorer = _load_optional_scorer(enable_scoring and enable_detection, logger)

    orchestrator = PipelineOrchestrator(
        crawler=active_crawler,
        checkpoint_store=store,
        detector=detector,
        on_processed_page=scorer,
    )

    try:
        upsert_companies = getattr(store, "upsert_companies", None)
        if callable(upsert_companies) and discovered_objects:
            upsert_companies(discovered_objects)

        set_active_run = getattr(store, "set_active_scan_run", None)
        if callable(set_active_run):
            set_active_run(run_id)

        upsert_scan_run = getattr(store, "upsert_scan_run", None)
        if callable(upsert_scan_run):
            upsert_scan_run(
                RunSummary(
                    scan_run_id=run_id,
                    status="running",
                    detection_version=orchestrator.detection_version,
                    processing_key=orchestrator.processing_key,
                ),
                trigger_type="manual",
            )

        # 3. Execute batch (per-domain fault isolation, retry, checkpoint resume & idempotency)
        summary, pages = await orchestrator.run_batch(verified_targets, scan_run_id=run_id)

        signals_total = sum(
            len((p.detection_output or {}).get("signals", []))
            for p in pages
            if isinstance(p.detection_output, dict)
        )
        if callable(upsert_scan_run):
            upsert_scan_run(
                summary,
                trigger_type="manual",
                signals_count=signals_total,
                usage_metadata={
                    "mode": mode,
                    "unverified_skipped": unverified_skipped,
                },
            )
    finally:
        if owned_store:
            close_fn = getattr(store, "close", None)
            if callable(close_fn):
                close_fn()

    # 4. Write structured JSON artifacts (never write raw secrets)
    summary_payload = {
        "scan_run_id": summary.scan_run_id,
        "status": summary.status,
        "mode": mode,
        "limits": {
            "max_companies_per_run": capped_companies,
            "max_pages_per_domain": crawler_cfg.max_pages_per_domain,
            "crawl_delay_seconds": crawler_cfg.crawl_delay_seconds,
        },
        "unverified_skipped": unverified_skipped,
        "signals_detected": signals_total,
        "summary": summary.model_dump(mode="json"),
        "quality":summarize_run_quality(summary,pages,detection_expected=detector is not None,
                                       scoring_expected=scorer is not None),
    }
    (out_path / "run_summary.json").write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_path / "processed_pages.json").write_text(
        serialize_run_output(summary, pages),
        encoding="utf-8",
    )

    logger.info(
        "Pipeline finished | run_id=%s status=%s attempted=%d succeeded=%d failed=%d resumed=%d pages_crawled=%d pages_processed=%d unchanged=%d signals=%d",
        summary.scan_run_id,
        summary.status,
        summary.companies_attempted,
        summary.companies_succeeded,
        summary.companies_failed,
        summary.companies_skipped_resumed,
        summary.pages_crawled,
        summary.pages_processed,
        summary.pages_unchanged,
        signals_total,
    )
    exit_code = 1 if summary.status == "failed" and summary.companies_attempted > 0 else 0
    return summary, pages, exit_code


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the Sellbird B2B Training Demand Radar full MVP pipeline."
    )
    parser.add_argument(
        "--mode",
        choices=("urls", "discovery"),
        default="urls",
        help="Input mode: 'urls' (explicit URLs) or 'discovery' (Serper API via config/queries.yml).",
    )
    parser.add_argument(
        "--urls",
        nargs="*",
        default=[],
        help="Explicit official company URLs (used when --mode urls).",
    )
    parser.add_argument(
        "--queries-file",
        default=str(DEFAULT_QUERIES_PATH),
        help="Path to queries.yml (used when --mode discovery).",
    )
    parser.add_argument("--companies-file",default=None,
        help="Previously verified CompanyTarget JSON records with publisher names (mode=urls, omit --urls).")
    parser.add_argument(
        "--max-companies",
        type=int,
        default=int(os.getenv("MAX_COMPANIES_PER_RUN", str(DEFAULT_MAX_COMPANIES))),
        help=f"Max companies per run, capped at {DEFAULT_MAX_COMPANIES} (default: {DEFAULT_MAX_COMPANIES}).",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=int(os.getenv("MAX_PAGES_PER_DOMAIN", str(DEFAULT_MAX_PAGES_PER_DOMAIN))),
        help=f"Max pages crawled per domain (default: {DEFAULT_MAX_PAGES_PER_DOMAIN}).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=None,
        help="Optional override for crawl delay seconds per domain.",
    )
    parser.add_argument(
        "--scan-run-id",
        default="",
        help="Optional scan_run_id to resume a previous run from checkpoint.",
    )
    parser.add_argument(
        "--skip-detection",
        action="store_true",
        help="Run crawling & extraction only without RulesPageDetector.",
    )
    parser.add_argument(
        "--skip-scoring",
        action="store_true",
        help="Skip optional app.scoring stage even if available.",
    )
    parser.add_argument(
        "--use-supabase",
        action="store_true",
        help="Use app.persistence Supabase adapter (requires SUPABASE_URL & SUPABASE_SERVICE_ROLE_KEY).",
    )
    parser.add_argument(
        "--dry-run-discovery",
        action="store_true",
        help="Run discovery & verified filtering only without crawling websites.",
    )
    parser.add_argument(
        "--output-dir",
        default="artifacts/pipeline_run",
        help="Directory for run_summary.json, processed_pages.json, and pipeline.log.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    _, _, exit_code = asyncio.run(
        run_pipeline(
            mode=args.mode,
            urls=args.urls,
            companies_file=args.companies_file,
            queries_path=args.queries_file,
            max_companies=args.max_companies,
            max_pages=args.max_pages,
            delay=args.delay,
            scan_run_id=args.scan_run_id or None,
            enable_detection=not args.skip_detection,
            enable_scoring=not args.skip_scoring,
            use_supabase=args.use_supabase,
            dry_run_discovery=args.dry_run_discovery,
            output_dir=args.output_dir,
        )
    )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
