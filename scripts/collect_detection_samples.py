"""Capture bounded H02 excerpts from reviewed publisher URLs, respecting robots.

No HTML/full articles or personal contacts are persisted. Draft annotations are
inputs from config, never inferred or approved by this collection script.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.contracts import CrawledPage, utc_now  # noqa: E402
from app.crawling.crawler import looks_like_js_only_spa  # noqa: E402
from app.crawling.robots import RobotsPolicy  # noqa: E402
from app.crawling.upstream_adapter import looks_like_challenge, public_http_client  # noqa: E402
from app.detection.dataset import EvaluationSample, SampleSource  # noqa: E402
from app.extraction.content_processor import ContentProcessor  # noqa: E402

USER_AGENT = "SellbirdB2BTrainingRadar/0.1 (+public-web-research)"
MAX_BYTES = 2 * 1024 * 1024


class CaptureError(ValueError):
    pass


def excerpt_at(text: str, anchor: str) -> tuple[str, int, int]:
    """Exact bounded snapshot; no concatenation/paraphrase or search-result snippets."""
    start = text.casefold().find(anchor.casefold())
    # Casefold length can differ for some Unicode. Confirm exact location in source.
    if start < 0 or text[start:start + len(anchor)].casefold() != anchor.casefold():
        raise CaptureError("anchor_not_found")
    words = list(re.finditer(r"\S+", text[start:]))[:18]
    if not words:
        raise CaptureError("empty_excerpt")
    end = start + words[-1].end()
    excerpt = text[start:end]
    if re.search(r"\b[\w.+-]+@[\w.-]+\.\w+\b|(?:\+?84|0)[\d .-]{8,}", excerpt):
        raise CaptureError("contact_in_excerpt_choose_another_anchor")
    return excerpt, start, end


def allowed_host(url: str, domain: str) -> bool:
    parts = urlsplit(url)
    host = (parts.hostname or "").lower()
    return parts.scheme == "https" and not parts.username and not parts.password and (
        host == domain or host.endswith("." + domain)
    )


async def capture(sources: list[SampleSource]) -> tuple[list[EvaluationSample], list[dict]]:
    samples: list[EvaluationSample] = []
    failures: list[dict] = []
    policies: dict[str, tuple[RobotsPolicy, int, str]] = {}
    last_request: dict[str, float] = {}

    async with public_http_client(timeout=15, headers={"User-Agent": USER_AGENT}) as client:
        client.follow_redirects = False

        async def fetch(url: str, domain: str, delay: float = 1.5, policy: RobotsPolicy | None = None):
            original_origin = (urlsplit(url).scheme, urlsplit(url).netloc)
            for _ in range(6):
                if not allowed_host(url, domain):
                    raise CaptureError("redirect_outside_publisher")
                if policy is not None:
                    if (urlsplit(url).scheme, urlsplit(url).netloc) != original_origin:
                        raise CaptureError("redirect_origin_requires_robots_review")
                    if not policy.is_allowed(url):
                        raise CaptureError("blocked_robots_redirect")
                wait = delay - (time.monotonic() - last_request.get(domain, 0))
                if wait > 0:
                    await asyncio.sleep(wait)
                last_request[domain] = time.monotonic()
                async with client.stream("GET", url) as response:
                    if response.status_code in (301, 302, 303, 307, 308):
                        location = response.headers.get("location")
                        if not location:
                            raise CaptureError("redirect_without_location")
                        url = urljoin(url, location)
                        continue
                    content = bytearray()
                    async for piece in response.aiter_bytes():
                        content.extend(piece)
                        if len(content) > MAX_BYTES:
                            raise CaptureError("response_too_large")
                    encoding = response.encoding or "utf-8"
                    return (response.status_code, content.decode(encoding, errors="replace"),
                            str(response.url), response.headers.get("content-type", ""))
            raise CaptureError("too_many_redirects")

        for source in sources:
            try:
                if not source.anchor:
                    raise CaptureError("source_anchor_missing")
                parts = urlsplit(source.url)
                origin = f"{parts.scheme}://{parts.netloc}"
                robots_url = origin + "/robots.txt"
                if origin not in policies:
                    status, text, _, _ = await fetch(robots_url, source.official_domain)
                    if status not in (200, 404, 410):
                        raise CaptureError(f"robots_unavailable_http_{status}")
                    if status == 200 and ("<html" in text.lower() or looks_like_challenge(text)):
                        raise CaptureError("robots_challenge_or_html")
                    policies[origin] = (RobotsPolicy(text if status == 200 else "", USER_AGENT),
                                        status, robots_url)
                policy, robots_status, robots_url = policies[origin]
                if not policy.is_allowed(source.url):
                    raise CaptureError("blocked_robots")
                status, html, final_url, content_type = await fetch(
                    source.url, source.official_domain, max(1.5, policy.crawl_delay() or 0), policy,
                )
                if status != 200:
                    raise CaptureError(f"page_http_{status}")
                if "text/html" not in content_type.lower():
                    raise CaptureError("non_html")
                if looks_like_challenge(html):
                    raise CaptureError("page_challenge")
                if looks_like_js_only_spa(html):
                    raise CaptureError("js_rendered_skipped")
                page = ContentProcessor().process(CrawledPage(
                    company_id="h02-" + source.group_id, url=source.url,
                    canonical_url=final_url, raw_html=html,
                ), normalized_domain=source.official_domain)
                if page.low_context:
                    raise CaptureError("low_context_source")
                excerpt, start, end = excerpt_at(page.clean_text, source.anchor)
                sample = EvaluationSample(
                    schema_version="h02-excerpt-v1", sample_id=source.sample_id, source=source,
                    final_url=final_url, page_id=page.page_id,
                    retrieved_at=utc_now().isoformat(), published_at=page.published_at,
                    source_content_hash=page.content_hash, source_char_count=len(page.clean_text),
                    snapshot_scope="excerpt_only", text=excerpt,
                    excerpt_hash=hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
                    source_start=start, source_end=end, robots_url=robots_url,
                    robots_http_status=robots_status, annotation_status="pending_pic_review",
                    split="unassigned", capture_method="public_http_content_processor",
                )
                samples.append(sample)
                print(f"{source.sample_id}: captured ({len(excerpt.split())} words)", flush=True)
            except Exception as exc:
                code = str(exc) if isinstance(exc, CaptureError) else type(exc).__name__
                failures.append({"sample_id": source.sample_id, "url": source.url, "error_code": code})
                print(f"{source.sample_id}: skipped ({code})", flush=True)
    return samples, failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", default="config/detection_sample_sources.json")
    parser.add_argument("--output", default="tests/fixtures/detection/website_samples.jsonl")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--refresh", action="store_true", help="Replace the same dataset path, not a versioned copy")
    mode.add_argument("--append", action="store_true", help="Keep existing captures and fetch only missing source IDs")
    parser.add_argument("--retry-failures", action="store_true", help="Retry previously logged failures when appending")
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if not output.is_relative_to(ROOT):
        parser.error("Output must stay inside this repository")
    if output.exists() and not (args.refresh or args.append):
        parser.error("Dataset exists; explicitly use --append or --refresh")
    sources = [SampleSource.model_validate(row) for row in json.loads((ROOT / args.sources).read_text(encoding="utf-8"))]
    if any(not source.anchor for source in sources):
        parser.error("Collection sources require an anchor; captured records omit this selector")
    if len({source.sample_id for source in sources}) != len(sources) or len({source.url for source in sources}) != len(sources):
        parser.error("Source IDs and URLs must be unique")
    existing = []
    if args.append and output.exists():
        existing = [EvaluationSample.model_validate_json(line) for line in output.read_text(encoding="utf-8").splitlines() if line.strip()]
        source_by_id = {source.sample_id: source for source in sources}
        if len({sample.sample_id for sample in existing}) != len(existing):
            parser.error("Existing captures contain duplicate IDs")
        for sample in existing:
            if sample.sample_id not in source_by_id or sample.source.model_dump() != source_by_id[sample.sample_id].model_dump():
                parser.error("Existing capture differs from source manifest; review before refresh")
    existing_ids = {sample.sample_id for sample in existing}
    old_failures = []
    previous_report = output.parent / "collection_report.json"
    if args.append and previous_report.exists() and not args.retry_failures:
        source_ids = {source.sample_id for source in sources}
        old_failures = [row for row in json.loads(previous_report.read_text(encoding="utf-8")).get("failures", [])
                        if row["sample_id"] in source_ids and row["sample_id"] not in existing_ids]
    failed_ids = {row["sample_id"] for row in old_failures}
    pending = [source for source in sources if source.sample_id not in existing_ids | failed_ids]
    added, new_failures = asyncio.run(capture(pending))
    failures = old_failures + new_failures
    samples = existing + added
    output.parent.mkdir(parents=True, exist_ok=True)
    if samples:
        tmp = output.with_suffix(".tmp")
        tmp.write_text("".join(sample.model_dump_json() + "\n" for sample in samples), encoding="utf-8")
        tmp.replace(output)
    report = {"collected_at": utc_now().isoformat(), "attempted": len(sources),
              "fetch_attempted_this_run": len(pending), "preserved_captures": len(existing),
              "captured": len(samples), "failures": failures,
              "annotation_status": "pending_pic_review", "snapshot_scope": "excerpt_only",
              "category_counts": dict(Counter(sample.source.category for sample in samples)),
              "group_counts": dict(Counter(sample.source.group_id for sample in samples)),
              "language_counts": dict(Counter(sample.source.language for sample in samples)),
              "category_definition": {
                  "positive": "Proposed training-related activity, not necessarily current external buyer demand",
                  "negative": "Proposed exclusion from publisher buyer demand",
                  "ambiguous": "Unresolved scope, role or classification; not a gold label",
              }}
    (output.parent / "collection_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Captured {len(samples)}/{len(sources)}; draft labels only.")
    return 0 if samples else 1


if __name__ == "__main__":
    raise SystemExit(main())
