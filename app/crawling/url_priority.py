"""URL normalization, same-domain filtering, VI/EN priority scoring, and page_type inference."""

from __future__ import annotations

import re
from urllib.parse import parse_qsl, urlencode, urljoin, urlparse, urlunparse

from app.contracts import PageType
from app.crawling.upstream_adapter import fold_accents, normalize_domain

_SKIP_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico", ".bmp",
        ".mp4", ".mp3", ".avi", ".mov", ".webm", ".wav",
        ".zip", ".rar", ".7z", ".tar", ".gz",
        ".css", ".js", ".woff", ".woff2", ".ttf", ".eot", ".map",
    }
)

_ATTACHMENT_EXTENSIONS: frozenset[str] = frozenset({".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"})

_SKIP_PATH_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"/(login|signin|sign-in|register|signup|cart|checkout|account|my-account|wp-admin|wp-login)(/|$)", re.I),
    re.compile(r"/(search|tim-kiem|tag|author|feed|rss)(/|$)", re.I),
    re.compile(r"/page/([3-9]|[1-9]\d+)(/|$)", re.I),
)

_TRACKING_QUERY_PREFIXES = ("utm_", "fbclid", "gclid", "mc_cid", "mc_eid", "ref")

# Priority rules aligned with T02 Section 3.3 & T06 Section 9.4 (VI + EN)
_PRIORITY_RULES: tuple[tuple[int, re.Pattern[str]], ...] = (
    (100, re.compile(r"(dao-tao|hoc-vien|training|academy|upskilling|reskilling|corporate-learning|learning-development)", re.I)),
    (95, re.compile(r"(moi-thau|dau-thau|thong-bao-moi|rfp|tender|procurement|nha-cung-cap|tim-doi-tac)", re.I)),
    (80, re.compile(r"(workshop|seminar|hoi-thao|su-kien|event|bootcamp)", re.I)),
    (70, re.compile(r"(tin-tuc|news|blog|bai-viet|thong-bao|press|media|chuyen-doi-so)", re.I)),
    (60, re.compile(r"(hop-tac|partnership|partner|doi-tac)", re.I)),
    (45, re.compile(r"(tuyen-dung|careers|career|jobs|nhan-su|viec-lam)", re.I)),
    (40, re.compile(r"(gioi-thieu|about|ve-chung-toi|company)", re.I)),
)


def normalize_url(url: str, base_url: str = "") -> str | None:
    """Resolve relative URLs, strip fragments/tracking params, and return clean http(s) URL."""
    raw = (url or "").strip()
    if not raw or raw.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
        return None
    full = urljoin(base_url, raw) if base_url else raw
    parsed = urlparse(full)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return None

    clean_query_items = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if not any(k.lower().startswith(p) for p in _TRACKING_QUERY_PREFIXES)
    ]
    clean_path = re.sub(r"/{2,}", "/", parsed.path or "/")
    if clean_path != "/" and clean_path.endswith("/"):
        clean_path = clean_path.rstrip("/")

    return urlunparse(
        (
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            clean_path,
            "",
            urlencode(clean_query_items, doseq=True),
            "",
        )
    )


def is_same_domain(url: str, normalized_domain: str) -> bool:
    """Return True if URL belongs to the target company domain (or its subdomain)."""
    host = normalize_domain(url)
    target = normalize_domain(normalized_domain)
    if not host or not target:
        return False
    return host == target or host.endswith(f".{target}")


def is_attachment_url(url: str) -> bool:
    """Return True for document attachments (PDF/DOCX/etc.) recorded as URLs in MVP."""
    path = urlparse(url).path.lower()
    return any(path.endswith(ext) for ext in _ATTACHMENT_EXTENSIONS)


def should_skip_url(url: str) -> bool:
    """Return True if URL is media, auth/cart/search boilerplate, or deep pagination."""
    parsed = urlparse(url)
    path = parsed.path.lower()
    if any(path.endswith(ext) for ext in _SKIP_EXTENSIONS):
        return True
    if is_attachment_url(url):
        return True
    for pat in _SKIP_PATH_PATTERNS:
        if pat.search(path):
            return True
    return False


def score_url_priority(url: str, anchor_text: str = "") -> int:
    """Assign crawl priority score based on URL path and anchor text (VI/EN)."""
    parsed = urlparse(url)
    path = parsed.path or "/"
    if path in ("", "/"):
        return 85  # Homepage is always high priority for discovery & context

    combined = f"{fold_accents(path)} {fold_accents(anchor_text or '')}"
    best = 10
    for weight, pattern in _PRIORITY_RULES:
        if pattern.search(combined):
            best = max(best, weight)
    # Slightly prefer shallower paths when scores tie
    depth_penalty = min(path.count("/") * 2, 10)
    return max(1, best - depth_penalty)


def infer_page_type(url: str) -> PageType:
    """Infer page_type from URL path to support T04 Negative Rules context."""
    path = fold_accents(urlparse(url).path.lower())
    if re.search(r"(dao-tao|hoc-vien|training|academy|workshop|seminar|hoi-thao|learning)", path):
        return "training"
    if re.search(r"(tuyen-dung|careers|career|jobs|viec-lam|recruitment)", path):
        return "careers"
    if re.search(r"(san-pham|dich-vu|products|product|services|solutions|giai-phap|khoa-hoc|courses)", path):
        return "products"
    if re.search(r"(tin-tuc|news|blog|bai-viet|su-kien|events|thong-bao|press|moi-thau|rfp|tender)", path):
        return "news"
    if re.search(r"(gioi-thieu|about|ve-chung-toi|company|hop-tac|partnership)", path):
        return "about"
    return "other"
