"""CLI helper to test bounded crawling and content processing on sample company URLs.

Usage:
    python scripts/crawl_sample.py https://example.com --max-pages 5
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.contracts import CompanyTarget, CrawlerConfig  # noqa: E402
from app.crawling.crawler import WebsiteCrawler  # noqa: E402
from app.crawling.upstream_adapter import normalize_domain  # noqa: E402
from app.pipeline.orchestrator import PipelineOrchestrator  # noqa: E402
from app.detection import RulesPageDetector  # noqa: E402


async def _run(urls: list[str], max_pages: int, delay: float, detect_rules: bool = False) -> int:
    targets: list[CompanyTarget] = []
    for idx, url in enumerate(urls, start=1):
        domain = normalize_domain(url)
        targets.append(
            CompanyTarget(
                company_id=f"sample_{idx}",
                company_name=domain or f"Company {idx}",
                normalized_domain=domain,
                official_url=url,
            )
        )

    config = CrawlerConfig(max_pages_per_domain=max_pages, crawl_delay_seconds=delay)
    orchestrator = PipelineOrchestrator(crawler=WebsiteCrawler(config=config),
                                        detector=RulesPageDetector() if detect_rules else None)
    summary, pages = await orchestrator.run_batch(targets)

    output = {
        "summary": summary.model_dump(mode="json"),
        "pages": [
            {
                "page_id": p.page_id,
                "canonical_url": p.canonical_url,
                "page_title": p.page_title,
                "page_type": p.page_type,
                "language": p.language,
                "published_at": p.published_at,
                "processing_status": p.processing_status,
                "chunks_count": len(p.chunks),
                "truncated": p.truncated,
                "unprocessed_char_count": p.unprocessed_char_count,
                "low_context": p.low_context,
                "content_hash": p.content_hash[:12],
                "attachments": [a.model_dump() for a in p.discovered_attachments],
                "excerpt": p.clean_text[:280],
                **({"detection_output": p.detection_output} if detect_rules else {}),
            }
            for p in pages
        ],
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 1 if summary.status == "failed" else 2 if summary.status == "partial" else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Sellbird bounded crawler on sample URLs.")
    parser.add_argument("urls", nargs="+", help="One or more official company URLs to crawl")
    parser.add_argument("--max-pages", type=int, default=5, help="Max pages per domain (default: 5)")
    parser.add_argument("--delay", type=float, default=1.0, help="Crawl delay in seconds (default: 1.0)")
    parser.add_argument("--detect-rules", action="store_true", help="Run grounded Rules Detection (no AI calls; review only)")
    args = parser.parse_args()
    return asyncio.run(_run(args.urls, max_pages=args.max_pages, delay=args.delay, detect_rules=args.detect_rules))


if __name__ == "__main__":
    raise SystemExit(main())
