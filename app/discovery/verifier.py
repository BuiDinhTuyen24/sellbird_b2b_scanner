"""Company/domain normalization, deduplication, and official website verification (Task D03)."""

from __future__ import annotations

import hashlib
import re
from urllib.parse import urlparse

from pydantic import BaseModel

from app.contracts import CompanyTarget
from app.crawling.upstream_adapter import (
    is_third_party_or_junk_domain,
    normalize_domain,
)
from app.discovery.serper import DiscoveryConfig, SearchProvider, SearchResultItem

_TITLE_SPLIT_RE = re.compile(r"\s+[|\-–—·•]\s+")


class DiscoveredCompany(BaseModel):
    """Discovery output carrying CompanyTarget + provenance metadata for Supabase companies table."""

    target: CompanyTarget
    industry: str = "general"
    discovery_source: str = "serper"
    discovery_query: str = ""
    source_url: str = ""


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


def _to_official_root_url(link: str, normalized_domain: str) -> str:
    parsed = urlparse(link if "://" in link else f"https://{link}")
    scheme = parsed.scheme if parsed.scheme in ("http", "https") else "https"
    return f"{scheme}://{normalized_domain}"


def normalize_and_dedup_results(
    results: list[SearchResultItem],
    *,
    max_companies: int = 30,
) -> list[DiscoveredCompany]:
    """Filter third-party/junk domains, deduplicate by normalized_domain, and build CompanyTargets."""
    seen_domains: set[str] = set()
    discovered: list[DiscoveredCompany] = []

    for item in results:
        if len(discovered) >= max_companies:
            break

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
            verification_status="verified",
        )
        discovered.append(
            DiscoveredCompany(
                target=target,
                industry=item.industry,
                discovery_source=item.provider,
                discovery_query=item.discovery_query,
                source_url=item.link,
            )
        )

    return discovered


async def discover_and_normalize(
    provider: SearchProvider,
    config: DiscoveryConfig,
) -> list[DiscoveredCompany]:
    """Run configured queries through SearchProvider and return deduplicated DiscoveredCompanies."""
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
    return normalize_and_dedup_results(all_items, max_companies=config.max_companies_per_run)
