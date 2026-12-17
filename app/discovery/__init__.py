"""Company Discovery & Official Website Verification (Tasks D01-D03)."""

from app.discovery.serper import (
    DiscoveryConfig,
    DiscoveryQuery,
    SearchProvider,
    SearchResultItem,
    SerperAPIError,
    SerperSearchProvider,
    load_queries_config,
)
from app.discovery.verifier import (
    DiscoveredCompany,
    build_company_id,
    discover_and_normalize,
    extract_company_name,
)

__all__ = [
    "DiscoveryConfig",
    "DiscoveryQuery",
    "SearchProvider",
    "SearchResultItem",
    "SerperAPIError",
    "SerperSearchProvider",
    "load_queries_config",
    "DiscoveredCompany",
    "build_company_id",
    "discover_and_normalize",
    "extract_company_name",
]
