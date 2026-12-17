"""Bounded, SSRF-safe, robots-aware same-domain website crawler (T02 Section 3.3)."""

from __future__ import annotations

import asyncio
import heapq
import re
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse

import httpx

from app.contracts import AttachmentMeta, CompanyTarget, CrawledPage, CrawlerConfig, utc_now
from app.crawling.robots import RobotsPolicy
from app.crawling.sitemap import parse_sitemap_xml
from app.crawling.upstream_adapter import (
    UnsafeURLError,
    looks_like_challenge,
    public_http_client,
)
from app.crawling.url_priority import (
    is_attachment_url,
    is_same_domain,
    normalize_url,
    score_url_priority,
    should_skip_url,
)

_NON_RETRYABLE_STATUSES: frozenset[int] = frozenset({400, 401, 403, 404, 405, 410, 451})
_RETRYABLE_STATUSES: frozenset[int] = frozenset({429, 500, 502, 503, 504})

_SPA_ROOT_RE = re.compile(
    r'<div[^>]+id=["\'](?:root|app|__next|__nuxt)["\'][^>]*>\s*</div>',
    re.I,
)


class _LinkExtractor(HTMLParser):
    """Lightweight stdlib HTML anchor extractor."""

    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            attr_map = dict(attrs)
            href = attr_map.get("href")
            if href:
                self._href = href
                self._text_parts = []

    def handle_data(self, data: str) -> None:
        if self._href is not None:
            self._text_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "a" and self._href is not None:
            anchor = " ".join("".join(self._text_parts).split())
            self.links.append((self._href, anchor))
            self._href = None
            self._text_parts = []


def extract_links(html: str, base_url: str) -> tuple[list[tuple[str, str]], list[AttachmentMeta]]:
    """Return (resolved_links, attachment_metadata_list) extracted from HTML."""
    parser = _LinkExtractor()
    try:
        parser.feed(html)
    except Exception:
        return [], []

    links: list[tuple[str, str]] = []
    attachments: list[AttachmentMeta] = []
    seen_att: set[str] = set()
    for href, anchor in parser.links:
        resolved = normalize_url(href, base_url=base_url)
        if not resolved:
            continue
        if is_attachment_url(resolved):
            if resolved not in seen_att:
                seen_att.add(resolved)
                path_part = unquote(urlparse(resolved).path)
                filename = path_part.rsplit("/", 1)[-1] if "/" in path_part else path_part
                file_ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
                attachments.append(
                    AttachmentMeta(
                        url=resolved,
                        filename=filename,
                        file_ext=file_ext,
                        anchor_text=anchor,
                    )
                )
        else:
            links.append((resolved, anchor))
    return links, attachments


def looks_like_js_only_spa(html: str) -> bool:
    """Detect empty SPA shell pages that require JS execution (T02 Section 3.3)."""
    if not html:
        return False
    stripped = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", " ", html, flags=re.I | re.S)
    text_only = re.sub(r"<[^>]+>", " ", stripped)
    text_only = " ".join(text_only.split())
    if len(text_only) >= 120:
        return False
    return bool(_SPA_ROOT_RE.search(html)) or ("__NEXT_DATA__" in html and len(text_only) < 60)


class WebsiteCrawler:
    """Bounded async crawler for a verified official company website."""

    def __init__(self, config: CrawlerConfig | None = None) -> None:
        self.config = config or CrawlerConfig()

    def _build_client(self) -> httpx.AsyncClient:
        return public_http_client(
            timeout=self.config.request_timeout_seconds,
            headers={
                "User-Agent": self.config.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
            },
        )

    async def _fetch_with_retry(
        self,
        client: httpx.AsyncClient,
        url: str,
    ) -> tuple[httpx.Response | None, str | None, str]:
        """Fetch URL via streaming with bounded byte cap & exponential backoff.

        Aborts immediately if Content-Length or streamed bytes exceed
        `config.max_response_bytes` (prevents OOM on oversized responses).
        Never retries 403/404/SSRF/too_large.
        """
        attempt = 0
        limit = self.config.max_response_bytes
        while True:
            try:
                async with client.stream("GET", url) as resp:
                    if resp.status_code in _NON_RETRYABLE_STATUSES:
                        return resp, f"HTTP {resp.status_code}", "http_error"
                    if resp.status_code in _RETRYABLE_STATUSES and attempt < self.config.max_retries:
                        attempt += 1
                        await asyncio.sleep(1.0 * (2 ** (attempt - 1)))
                        continue

                    content_length_raw = resp.headers.get("content-length", "").strip()
                    if content_length_raw.isdigit() and int(content_length_raw) > limit:
                        return None, f"Content-Length {content_length_raw} exceeds limit {limit}", "too_large"

                    chunks: list[bytes] = []
                    total = 0
                    async for chunk in resp.aiter_bytes():
                        total += len(chunk)
                        if total > limit:
                            return None, f"Streamed response exceeds limit {limit} bytes", "too_large"
                        chunks.append(chunk)

                    # Materialize response content cleanly so callers can use resp.text / resp.content
                    resp._content = b"".join(chunks)
                    return resp, None, "ok"
            except UnsafeURLError as exc:
                return None, f"Blocked unsafe URL/redirect: {exc}", "unsafe_url"
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                if attempt < self.config.max_retries:
                    attempt += 1
                    await asyncio.sleep(1.0 * (2 ** (attempt - 1)))
                    continue
                status = "timeout" if isinstance(exc, httpx.TimeoutException) else "error"
                return None, str(exc), status
            except httpx.HTTPError as exc:
                return None, str(exc), "error"

    async def _load_robots(self, client: httpx.AsyncClient, base_origin: str) -> RobotsPolicy:
        robots_url = f"{base_origin}/robots.txt"
        resp, _, _ = await self._fetch_with_retry(client, robots_url)
        if resp is not None and resp.status_code == 200:
            return RobotsPolicy(resp.text, user_agent=self.config.user_agent)
        return RobotsPolicy("", user_agent=self.config.user_agent)

    async def _discover_sitemap_urls(
        self,
        client: httpx.AsyncClient,
        base_origin: str,
        normalized_domain: str,
        robots_sitemaps: list[str] | None = None,
    ) -> list[str]:
        candidates: list[str] = []
        seen_sm: set[str] = set()
        for sm in list(robots_sitemaps or []) + [f"{base_origin}/sitemap.xml"]:
            norm_sm = normalize_url(sm)
            if norm_sm and norm_sm not in seen_sm and is_same_domain(norm_sm, normalized_domain):
                seen_sm.add(norm_sm)
                candidates.append(norm_sm)

        urls: list[str] = []
        for sitemap_url in candidates[:3]:
            resp, _, _ = await self._fetch_with_retry(client, sitemap_url)
            if resp is None or resp.status_code != 200:
                continue

            parsed = parse_sitemap_xml(resp.text, max_urls=300)
            urls.extend(parsed.urls)

            # Fetch up to 3 child sitemaps if sitemapindex is used
            for child_url in parsed.child_sitemaps[:3]:
                if not is_same_domain(child_url, normalized_domain):
                    continue
                child_resp, _, _ = await self._fetch_with_retry(client, child_url)
                if child_resp is not None and child_resp.status_code == 200:
                    child_parsed = parse_sitemap_xml(child_resp.text, max_urls=200)
                    urls.extend(child_parsed.urls)
            if urls:
                break

        result: list[str] = []
        for u in urls:
            norm = normalize_url(u)
            if norm and is_same_domain(norm, normalized_domain) and not should_skip_url(norm):
                result.append(norm)
        return result

    async def crawl_company(self, target: CompanyTarget) -> list[CrawledPage]:
        """Crawl up to max_pages_per_domain public HTML pages for one company."""
        start_url = normalize_url(target.official_url)
        if not start_url:
            return [
                CrawledPage(
                    company_id=target.company_id,
                    url=target.official_url,
                    canonical_url=target.official_url,
                    crawl_status="error",
                    crawl_error="Invalid official_url",
                )
            ]

        parsed_start = urlparse(start_url)
        base_origin = f"{parsed_start.scheme}://{parsed_start.netloc}"

        pages: list[CrawledPage] = []
        visited: set[str] = set()
        # Max-heap via negative priority: (-priority, depth, seq, url)
        heap: list[tuple[int, int, int, str]] = []
        seq = 0

        def push_url(candidate: str, depth: int, anchor: str = "") -> None:
            nonlocal seq
            if candidate in visited:
                return
            if depth > self.config.max_depth:
                return
            if not is_same_domain(candidate, target.normalized_domain):
                return
            if should_skip_url(candidate):
                return
            prio = score_url_priority(candidate, anchor_text=anchor)
            heapq.heappush(heap, (-prio, depth, seq, candidate))
            seq += 1

        async with self._build_client() as client:
            robots = await self._load_robots(client, base_origin)
            delay = max(self.config.crawl_delay_seconds, robots.crawl_delay() or 0.0)

            push_url(start_url, depth=0)
            for sm_url in await self._discover_sitemap_urls(
                client,
                base_origin,
                target.normalized_domain,
                robots_sitemaps=robots.sitemaps(),
            ):
                push_url(sm_url, depth=1)

            while heap and len(pages) < self.config.max_pages_per_domain:
                _, depth, _, current_url = heapq.heappop(heap)
                if current_url in visited:
                    continue
                visited.add(current_url)

                if not robots.is_allowed(current_url):
                    pages.append(
                        CrawledPage(
                            company_id=target.company_id,
                            url=current_url,
                            canonical_url=current_url,
                            crawl_status="blocked_robots",
                            crawl_error="Disallowed by robots.txt",
                        )
                    )
                    continue

                if len(pages) > 0 and delay > 0:
                    await asyncio.sleep(delay)

                resp, err, err_status = await self._fetch_with_retry(client, current_url)
                fetched_at = utc_now()
                if resp is None:
                    pages.append(
                        CrawledPage(
                            company_id=target.company_id,
                            url=current_url,
                            canonical_url=current_url,
                            fetched_at=fetched_at,
                            crawl_status=err_status,  # type: ignore[arg-type]
                            crawl_error=err,
                        )
                    )
                    continue

                final_url = normalize_url(str(resp.url)) or current_url
                if not is_same_domain(final_url, target.normalized_domain):
                    pages.append(
                        CrawledPage(
                            company_id=target.company_id,
                            url=current_url,
                            canonical_url=final_url,
                            http_status=resp.status_code,
                            fetched_at=fetched_at,
                            crawl_status="http_error",
                            crawl_error="Redirected outside official domain",
                        )
                    )
                    continue

                if resp.status_code >= 400:
                    pages.append(
                        CrawledPage(
                            company_id=target.company_id,
                            url=current_url,
                            canonical_url=final_url,
                            http_status=resp.status_code,
                            fetched_at=fetched_at,
                            crawl_status="http_error",
                            crawl_error=f"HTTP {resp.status_code}",
                        )
                    )
                    continue

                content_type = resp.headers.get("content-type", "").lower()
                if content_type and "html" not in content_type and "xml" not in content_type:
                    pages.append(
                        CrawledPage(
                            company_id=target.company_id,
                            url=current_url,
                            canonical_url=final_url,
                            http_status=resp.status_code,
                            fetched_at=fetched_at,
                            crawl_status="non_html",
                            crawl_error=f"Unsupported content-type: {content_type}",
                        )
                    )
                    continue

                if len(resp.content) > self.config.max_response_bytes:
                    pages.append(
                        CrawledPage(
                            company_id=target.company_id,
                            url=current_url,
                            canonical_url=final_url,
                            http_status=resp.status_code,
                            fetched_at=fetched_at,
                            crawl_status="too_large",
                            crawl_error=f"Response size {len(resp.content)} exceeds limit",
                        )
                    )
                    continue

                html = resp.text
                if looks_like_challenge(html, resp.status_code):
                    pages.append(
                        CrawledPage(
                            company_id=target.company_id,
                            url=current_url,
                            canonical_url=final_url,
                            http_status=resp.status_code,
                            fetched_at=fetched_at,
                            crawl_status="challenge",
                            crawl_error="Bot challenge / CAPTCHA detected",
                        )
                    )
                    continue

                if looks_like_js_only_spa(html):
                    pages.append(
                        CrawledPage(
                            company_id=target.company_id,
                            url=current_url,
                            canonical_url=final_url,
                            http_status=resp.status_code,
                            fetched_at=fetched_at,
                            crawl_status="js_rendered_skipped",
                            crawl_error="Empty SPA shell requires JavaScript rendering",
                        )
                    )
                    continue

                links, attachments = extract_links(html, base_url=final_url)
                same_domain_attachments = [
                    a for a in attachments if is_same_domain(a.url, target.normalized_domain)
                ]
                for link_url, anchor in links:
                    push_url(link_url, depth=depth + 1, anchor=anchor)

                pages.append(
                    CrawledPage(
                        company_id=target.company_id,
                        url=current_url,
                        canonical_url=final_url,
                        http_status=resp.status_code,
                        raw_html=html,
                        fetched_at=fetched_at,
                        crawl_status="ok",
                        discovered_attachments=same_domain_attachments,
                    )
                )

        return pages
