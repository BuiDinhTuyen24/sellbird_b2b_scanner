"""Controlled adapter over selected upstream Sellbird modules.

Directly reuses:
- upstream/sellbird/public_http.py (SSRF-safe HTTP client & UnsafeURLError)
- upstream/sellbird/collectors/discover.py (domain normalization & junk helpers)
- upstream/sellbird/collectors/profile.py (challenge detection, title/date/unicode helpers)

Intentionally does NOT expose ProfileCollector or detect_people (out of T01 scope).
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure upstream/ is importable without altering repository layout.
_UPSTREAM_ROOT = Path(__file__).resolve().parents[2] / "upstream"
if str(_UPSTREAM_ROOT) not in sys.path:
    sys.path.insert(0, str(_UPSTREAM_ROOT))

from sellbird.public_http import (  # noqa: E402
    PublicHTTPTransport,
    UnsafeURLError,
    public_http_client,
)
from sellbird.collectors.discover import (  # noqa: E402
    is_junk as _upstream_is_junk,
    name_matches_domain,
    normalize_domain,
    site_name_from_html,
)
from sellbird.collectors.profile import (  # noqa: E402
    _page_date as upstream_page_date,
    _page_title as upstream_page_title,
    fold_accents,
    looks_like_challenge,
    nfc,
)

# Vietnam third-party directories, job boards, news portals & social platforms
# that must not be treated as a company's official website (T02 Section 3.2).
VN_THIRD_PARTY_DOMAINS: frozenset[str] = frozenset(
    {
        "masothue.com",
        "hosocongty.vn",
        "trangvangvietnam.com",
        "yellowpages.vn",
        "infodoanhnghiep.com",
        "thongtincongty.com",
        "tratencongty.com",
        "topcv.vn",
        "vietnamworks.com",
        "careerbuilder.vn",
        "careerlink.vn",
        "itviec.com",
        "topdev.vn",
        "glints.com",
        "jobsgo.vn",
        "vieclam24h.vn",
        "vnexpress.net",
        "tuoitre.vn",
        "thanhnien.vn",
        "cafef.vn",
        "cafebiz.vn",
        "dantri.com.vn",
        "baodautu.vn",
        "vietnamnet.vn",
        "facebook.com",
        "linkedin.com",
        "tiktok.com",
        "instagram.com",
        "youtube.com",
        "zalo.me",
    }
)


def is_third_party_or_junk_domain(domain: str, company_name: str = "") -> bool:
    """Return True if the domain is a known directory, job board, news site, or junk."""
    norm = normalize_domain(domain)
    if not norm:
        return True
    if norm in VN_THIRD_PARTY_DOMAINS:
        return True
    if any(norm.endswith(f".{blocked}") for blocked in VN_THIRD_PARTY_DOMAINS):
        return True
    return _upstream_is_junk(norm, company_name)


__all__ = [
    "PublicHTTPTransport",
    "UnsafeURLError",
    "public_http_client",
    "normalize_domain",
    "name_matches_domain",
    "site_name_from_html",
    "is_third_party_or_junk_domain",
    "looks_like_challenge",
    "upstream_page_title",
    "upstream_page_date",
    "fold_accents",
    "nfc",
]
