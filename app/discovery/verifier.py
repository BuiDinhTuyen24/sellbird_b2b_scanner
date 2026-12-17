"""Company/domain normalization, deduplication, and official website verification (Task D03)."""

from __future__ import annotations

import hashlib
import re
from urllib.parse import urlparse

import httpx
from pydantic import BaseModel

from app.contracts import CompanyTarget
from app.crawling.upstream_adapter import (
    UnsafeURLError,
    fold_accents,
    is_third_party_or_junk_domain,
    looks_like_challenge,
    name_matches_domain,
    normalize_domain,
    public_http_client,
    site_name_from_html,
    upstream_page_title,
)
from app.discovery.serper import DiscoveryConfig, SearchProvider, SearchResultItem

_TITLE_SPLIT_RE = re.compile(r"\s+[|\-–—·•]\s+")
_OG_SITE_NAME_PATTERNS = (
    re.compile(r'<meta[^>]+property=["\']og:site_name["\'][^>]*content=["\']([^"\']+)', re.I),
    re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*property=["\']og:site_name', re.I),
)
_PARKED_PAGE_RE = re.compile(
    r"(domain\s+(is\s+)?for\s+sale|buy\s+this\s+domain|parked\s+free|"
    r"sedo\s+domain\s+parking|afternic|hugedomains|dan\.com|this\s+domain\s+has\s+expired|"
    r"tên\s+miền\s+này\s+đang\s+được\s+rao\s+bán|mua\s+tên\s+miền\s+này)",
    re.I,
)
_MULTI_PART_TLDS = (
    ".com.vn",
    ".net.vn",
    ".org.vn",
    ".edu.vn",
    ".gov.vn",
    ".biz.vn",
    ".info.vn",
    ".co.uk",
    ".com.sg",
    ".com.au",
    ".co.jp",
)

_GENERIC_BRAND_STOPWORDS: frozenset[str] = frozenset(
    {
        "cong", "ty", "co", "phan", "tnhh", "tap", "doan", "tong", "ngan", "hang",
        "viet", "nam", "vietnam", "trang", "chu", "gioi", "thieu", "tin", "tuc",
        "lien", "he", "san", "pham", "dich", "vu", "dao", "tao", "tuyen", "dung",
        "home", "page", "welcome", "official", "site", "website", "company", "corp",
        "corporation", "group", "holdings", "joint", "stock", "limited", "ltd",
        "inc", "llc", "solutions", "services", "service", "technology", "tech",
        "digital", "global", "international", "about", "contact", "news", "blog",
        "training", "data", "the", "and", "for", "with", "from", "your",
    }
)

DEFAULT_VERIFY_USER_AGENT = "SellbirdB2BTrainingRadar/0.1 (+public-web-research)"
MAX_VERIFY_HTML_BYTES = 512 * 1024


class DiscoveredCompany(BaseModel):
    """Discovery output carrying CompanyTarget + provenance metadata for Supabase companies table."""

    target: CompanyTarget
    verification_reason: str = "pending_http_verification"
    industry: str = "general"
    discovery_source: str = "serper"
    discovery_query: str = ""
    source_url: str = ""


def is_valid_http_url(url: str) -> bool:
    """Strictly allow only explicit http:// or https:// URLs with a valid hostname."""
    raw = (url or "").strip()
    if not raw or "://" not in raw:
        return False
    parsed = urlparse(raw)
    if parsed.scheme.lower() not in ("http", "https"):
        return False
    if not parsed.netloc or not parsed.hostname:
        return False
    return True


def build_company_id(normalized_domain: str) -> str:
    """Deterministic, stable company_id derived from normalized_domain for idempotent upserts."""
    digest = hashlib.sha256(normalized_domain.strip().lower().encode("utf-8")).hexdigest()[:16]
    return f"cmp_{digest}"


def extract_company_name(title: str, normalized_domain: str) -> str:
    """Extract a clean candidate company name from a SERP title, falling back to domain."""
    cleaned = (title or "").strip()
    if cleaned:
        parts = [p.strip() for p in _TITLE_SPLIT_RE.split(cleaned) if p.strip()]
        if parts:
            return parts[0][:120]
    return normalized_domain


def _domain_brand_label(normalized_domain: str) -> str:
    """Extract core brand label from domain (e.g., 'hoaphat.com.vn' -> 'hoaphat')."""
    host = normalize_domain(normalized_domain)
    if not host:
        return ""
    for suffix in _MULTI_PART_TLDS:
        if host.endswith(suffix) and len(host) > len(suffix):
            host = host[: -len(suffix)]
            break
    else:
        if "." in host:
            host = host.rsplit(".", 1)[0]
    # Take the registrable label (rightmost remaining label if subdomain exists)
    label = host.rsplit(".", 1)[-1]
    return re.sub(r"[^a-z0-9]", "", label.lower())


def _extract_og_site_name(html: str) -> str:
    for pat in _OG_SITE_NAME_PATTERNS:
        m = pat.search(html or "")
        if m:
            return re.sub(r"\s+", " ", m.group(1)).strip()
    return ""


def _text_matches_brand_domain(text: str, domain: str) -> bool:
    """Check Vietnamese/English brand match against domain, ignoring generic VN/EN stopwords."""
    if not text or not domain:
        return False
    folded = fold_accents(text).lower()
    label = _domain_brand_label(domain)
    if len(label) < 2:
        return False

    all_tokens = re.findall(r"[a-z0-9]+", folded)
    distinctive = [t for t in all_tokens if t not in _GENERIC_BRAND_STOPWORDS]
    if not distinctive:
        return False

    compact_distinctive = "".join(distinctive)
    if label in compact_distinctive:
        return True
    if any(len(t) >= 3 and t in label for t in distinctive):
        return True
    initials = "".join(t[0] for t in distinctive)
    if len(label) >= 3 and len(initials) >= 3 and label in initials:
        return True
    # Only delegate to upstream name_matches_domain on distinctive tokens (no VN stopword false matches)
    return name_matches_domain(" ".join(distinctive), domain)


def _verify_html_ownership(
    html: str,
    candidate_name: str,
    final_domain: str,
) -> tuple[bool, str, str]:
    """Verify homepage HTML is a real official company website matching the domain."""
    if not html or not html.strip():
        return False, candidate_name, "empty_html"
    if looks_like_challenge(html):
        return False, candidate_name, "bot_challenge"
    if _PARKED_PAGE_RE.search(html):
        return False, candidate_name, "parked_or_for_sale_domain"

    site_name = site_name_from_html(html, final_domain)
    og_name = _extract_og_site_name(html)
    title = upstream_page_title(html)

    # Prefer explicit homepage identity (og:site_name / <title>) matching the domain
    if site_name and _text_matches_brand_domain(site_name, final_domain):
        return True, site_name[:120], "verified_http_and_site_name"
    for label_text in (og_name, title):
        if label_text and _text_matches_brand_domain(label_text, final_domain):
            resolved = extract_company_name(label_text, final_domain)
            return True, resolved, "verified_http_and_homepage_brand"

    # Fallback: SERP candidate name matches domain AND homepage has a non-empty title
    if title and _text_matches_brand_domain(candidate_name, final_domain):
        return True, candidate_name, "verified_http_and_candidate_brand"

    return False, candidate_name, "brand_domain_mismatch"


def _to_official_root_url(link: str, normalized_domain: str) -> str:
    parsed = urlparse(link.strip())
    scheme = parsed.scheme.lower() if parsed.scheme.lower() in ("http", "https") else "https"
    return f"{scheme}://{normalized_domain}"


def normalize_and_dedup_results(
    results: list[SearchResultItem],
    *,
    max_companies: int = 30,
) -> list[DiscoveredCompany]:
    """Filter non-HTTP(S) & third-party/junk domains and deduplicate.

    Always outputs verification_status='unverified' until HTTP verification confirms ownership.
    """
    seen_domains: set[str] = set()
    discovered: list[DiscoveredCompany] = []

    for item in results:
        if len(discovered) >= max_companies:
            break

        if not is_valid_http_url(item.link):
            continue

        domain = normalize_domain(item.link)
        if not domain or domain in seen_domains:
            continue

        company_name = extract_company_name(item.title, domain)
        if is_third_party_or_junk_domain(domain, company_name):
            continue

        seen_domains.add(domain)
        target = CompanyTarget(
            company_id=build_company_id(domain),
            company_name=company_name,
            normalized_domain=domain,
            official_url=_to_official_root_url(item.link, domain),
            verification_status="unverified",
        )
        discovered.append(
            DiscoveredCompany(
                target=target,
                verification_reason="pending_http_verification",
                industry=item.industry,
                discovery_source=item.provider,
                discovery_query=item.discovery_query,
                source_url=item.link,
            )
        )

    return discovered


async def _fetch_homepage_bounded(
    client: httpx.AsyncClient,
    url: str,
    timeout_seconds: float,
    user_agent: str,
) -> tuple[int, str, str, str]:
    """Stream up to MAX_VERIFY_HTML_BYTES from a public homepage URL."""
    headers = {"User-Agent": user_agent, "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.1"}
    async with client.stream("GET", url, headers=headers, timeout=timeout_seconds) as resp:
        status_code = resp.status_code
        final_url = str(resp.url)
        content_type = (resp.headers.get("content-type") or "").lower()
        chunks: list[bytes] = []
        total = 0
        async for chunk in resp.aiter_bytes():
            if not chunk:
                continue
            remaining = MAX_VERIFY_HTML_BYTES - total
            if remaining <= 0:
                break
            chunks.append(chunk[:remaining])
            total += len(chunks[-1])
            if total >= MAX_VERIFY_HTML_BYTES:
                break
        encoding = resp.encoding or "utf-8"
        html = b"".join(chunks).decode(encoding, errors="replace")
        return status_code, final_url, content_type, html


async def verify_company_website(
    discovered: DiscoveredCompany,
    *,
    client: httpx.AsyncClient | None = None,
    timeout_seconds: float = 10.0,
    user_agent: str = DEFAULT_VERIFY_USER_AGENT,
) -> DiscoveredCompany:
    """Verify a candidate company's official website via SSRF-safe HTTP check + brand match."""
    target = discovered.target
    if not is_valid_http_url(target.official_url):
        return discovered.model_copy(
            update={
                "target": target.model_copy(update={"verification_status": "unverified"}),
                "verification_reason": "invalid_url_scheme",
            }
        )
    if is_third_party_or_junk_domain(target.normalized_domain, target.company_name):
        return discovered.model_copy(
            update={
                "target": target.model_copy(update={"verification_status": "unverified"}),
                "verification_reason": "third_party_or_junk_domain",
            }
        )

    owned_client = client is None
    active_client = client or public_http_client(
        timeout=timeout_seconds,
        follow_redirects=True,
        headers={"User-Agent": user_agent},
    )
    try:
        try:
            status_code, final_url, content_type, html = await _fetch_homepage_bounded(
                active_client, target.official_url, timeout_seconds, user_agent
            )
        except UnsafeURLError:
            return discovered.model_copy(
                update={
                    "target": target.model_copy(update={"verification_status": "unverified"}),
                    "verification_reason": "unsafe_url",
                }
            )
        except httpx.TimeoutException:
            return discovered.model_copy(
                update={
                    "target": target.model_copy(update={"verification_status": "unverified"}),
                    "verification_reason": "http_timeout",
                }
            )
        except httpx.HTTPError:
            return discovered.model_copy(
                update={
                    "target": target.model_copy(update={"verification_status": "unverified"}),
                    "verification_reason": "http_error",
                }
            )
    finally:
        if owned_client:
            await active_client.aclose()

    if not (200 <= status_code < 300):
        return discovered.model_copy(
            update={
                "target": target.model_copy(update={"verification_status": "unverified"}),
                "verification_reason": f"http_status_{status_code}",
            }
        )

    if not is_valid_http_url(final_url):
        return discovered.model_copy(
            update={
                "target": target.model_copy(update={"verification_status": "unverified"}),
                "verification_reason": "invalid_redirect_url",
            }
        )

    final_domain = normalize_domain(final_url)
    if not final_domain or is_third_party_or_junk_domain(final_domain, target.company_name):
        return discovered.model_copy(
            update={
                "target": target.model_copy(update={"verification_status": "unverified"}),
                "verification_reason": "redirected_to_third_party_or_junk",
            }
        )

    if content_type and ("html" not in content_type and "xhtml" not in content_type):
        return discovered.model_copy(
            update={
                "target": target.model_copy(update={"verification_status": "unverified"}),
                "verification_reason": "non_html_homepage",
            }
        )

    matched, resolved_name, reason = _verify_html_ownership(html, target.company_name, final_domain)
    if not matched:
        return discovered.model_copy(
            update={
                "target": target.model_copy(update={"verification_status": "unverified"}),
                "verification_reason": reason,
            }
        )

    final_root = _to_official_root_url(final_url, final_domain)
    verified_target = CompanyTarget(
        company_id=build_company_id(final_domain),
        company_name=resolved_name,
        normalized_domain=final_domain,
        official_url=final_root,
        verification_status="verified",
    )
    return discovered.model_copy(
        update={
            "target": verified_target,
            "verification_reason": reason,
        }
    )


async def verify_discovered_companies(
    companies: list[DiscoveredCompany],
    *,
    client: httpx.AsyncClient | None = None,
    timeout_seconds: float = 10.0,
    user_agent: str = DEFAULT_VERIFY_USER_AGENT,
) -> list[DiscoveredCompany]:
    """Verify all discovered candidates and re-deduplicate by final normalized_domain."""
    if not companies:
        return []

    owned_client = client is None
    active_client = client or public_http_client(
        timeout=timeout_seconds,
        follow_redirects=True,
        headers={"User-Agent": user_agent},
    )
    try:
        verified_list: list[DiscoveredCompany] = []
        for comp in companies:
            verified_list.append(
                await verify_company_website(
                    comp,
                    client=active_client,
                    timeout_seconds=timeout_seconds,
                    user_agent=user_agent,
                )
            )
    finally:
        if owned_client:
            await active_client.aclose()

    # Re-deduplicate in case two candidates redirected to the same official domain
    by_domain: dict[str, DiscoveredCompany] = {}
    for comp in verified_list:
        dom = comp.target.normalized_domain
        existing = by_domain.get(dom)
        if existing is None:
            by_domain[dom] = comp
        elif existing.target.verification_status != "verified" and comp.target.verification_status == "verified":
            by_domain[dom] = comp
    return list(by_domain.values())


async def discover_and_normalize(
    provider: SearchProvider,
    config: DiscoveryConfig,
    *,
    verify: bool = True,
    http_client: httpx.AsyncClient | None = None,
    timeout_seconds: float = 10.0,
) -> list[DiscoveredCompany]:
    """Run configured queries through SearchProvider, normalize/dedup, and verify official websites."""
    all_items: list[SearchResultItem] = []
    for q in config.queries:
        items = await provider.search(
            q.query,
            num=config.max_results_per_query,
            gl=q.country or config.country,
            hl=q.language or config.language,
            industry=q.industry,
        )
        all_items.extend(items)
    candidates = normalize_and_dedup_results(all_items, max_companies=config.max_companies_per_run)
    if not verify:
        return candidates
    return await verify_discovered_companies(
        candidates,
        client=http_client,
        timeout_seconds=timeout_seconds,
    )
