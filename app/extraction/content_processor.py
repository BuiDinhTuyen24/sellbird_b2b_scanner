"""HTML -> clean_text, metadata, published_at, paragraphs, and content_hash (T02/T03/T04/T05)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import re
from html.parser import HTMLParser
from urllib.parse import urlparse

from app.contracts import (
    ContentChunk,
    CrawledPage,
    LanguageCode,
    ProcessedPage,
    ProcessingStatus,
)
from app.crawling.upstream_adapter import (
    nfc,
    upstream_page_date,
    upstream_page_title,
)
from app.crawling.url_priority import infer_page_type, is_same_domain, normalize_url

_SKIP_TAGS: frozenset[str] = frozenset(
    {"script", "style", "noscript", "nav", "footer", "header", "aside", "svg", "form", "iframe", "button"}
)
_BLOCK_TAGS: frozenset[str] = frozenset(
    {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "blockquote", "tr", "br"}
)
_HEADING_TAGS: frozenset[str] = frozenset({"h1", "h2", "h3"})

# Strictly publication date meta keys (NEVER include og:updated_time / article:modified_time!)
_PUBLISHED_META_KEYS: frozenset[str] = frozenset(
    {
        "article:published_time",
        "og:article:published_time",
        "pubdate",
        "publishdate",
        "publish_date",
        "datepublished",
        "dc.date.issued",
        "dc.date.created",
        "sailthru.date",
    }
)

_ISO_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
_VN_DIACRITIC_RE = re.compile(
    r"[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]",
    re.I,
)
_EN_COMMON_RE = re.compile(
    r"\b(the|and|for|with|our|we|training|employees|company|program|workshop|partner|data)\b",
    re.I,
)


def _extract_iso_date(raw: str | None, *, reference_date: date | None = None) -> str | None:
    """Parse YYYY-MM-DD, validate calendar date, and reject future dates (T05 Section 4.4)."""
    if not raw:
        return None
    m = _ISO_DATE_RE.search(raw.strip())
    if not m:
        return None
    iso = m.group(1)
    try:
        parsed = date.fromisoformat(iso)
    except ValueError:
        return None
    if parsed.year < 2000:
        return None
    # Allow +1 day tolerance for UTC+7..UTC+14 timezone offset vs UTC clock
    max_allowed = (reference_date or datetime.now(timezone.utc).date()) + timedelta(days=1)
    if parsed > max_allowed:
        return None
    return iso


def _find_jsonld_date_published(obj: object) -> str | None:
    if isinstance(obj, dict):
        if "datePublished" in obj and isinstance(obj["datePublished"], str):
            found = _extract_iso_date(obj["datePublished"])
            if found:
                return found
        for value in obj.values():
            found = _find_jsonld_date_published(value)
            if found:
                return found
    elif isinstance(obj, list):
        for item in obj:
            found = _find_jsonld_date_published(item)
            if found:
                return found
    return None


class _PageStructureParser(HTMLParser):
    """Single-pass HTML parser extracting metadata, main content paragraphs, and headings."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.canonical_href: str | None = None
        self.og_title: str | None = None
        self.title_parts: list[str] = []
        self.meta_published: str | None = None
        self.time_published: str | None = None
        self.jsonld_blocks: list[str] = []
        self.headings: list[str] = []

        self._in_title = False
        self._in_jsonld = False
        self._jsonld_buf: list[str] = []
        self._skip_depth = 0
        self._in_main_depth = 0
        self._in_heading_tag: str | None = None
        self._heading_buf: list[str] = []

        self._all_blocks: list[str] = []
        self._main_blocks: list[str] = []
        self._cur_buf: list[str] = []

    def _flush_block(self) -> None:
        text = " ".join("".join(self._cur_buf).split())
        self._cur_buf = []
        if text:
            self._all_blocks.append(text)
            if self._in_main_depth > 0:
                self._main_blocks.append(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if t == "link" and attr_map.get("rel", "").lower() == "canonical" and attr_map.get("href"):
            self.canonical_href = attr_map["href"].strip()

        if t == "meta":
            key = (attr_map.get("property") or attr_map.get("name") or "").strip().lower()
            content = attr_map.get("content", "").strip()
            if key == "og:title" and content and not self.og_title:
                self.og_title = content
            if key in _PUBLISHED_META_KEYS and content and not self.meta_published:
                self.meta_published = _extract_iso_date(content)

        if t == "time" and not self.time_published:
            dt = attr_map.get("datetime", "").strip()
            if dt:
                self.time_published = _extract_iso_date(dt)

        if t == "script" and "ld+json" in attr_map.get("type", "").lower():
            self._in_jsonld = True
            self._jsonld_buf = []

        if t == "title":
            self._in_title = True

        if t in _SKIP_TAGS:
            self._skip_depth += 1
            return

        if self._skip_depth > 0:
            return

        if t in ("main", "article"):
            self._flush_block()
            self._in_main_depth += 1

        if t in _BLOCK_TAGS:
            self._flush_block()

        if t in _HEADING_TAGS:
            self._in_heading_tag = t
            self._heading_buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()

        if t == "title":
            self._in_title = False

        if t == "script" and self._in_jsonld:
            self._in_jsonld = False
            raw = "".join(self._jsonld_buf).strip()
            if raw:
                self.jsonld_blocks.append(raw)
            self._jsonld_buf = []

        if t in _SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return

        if self._skip_depth > 0:
            return

        if t in _HEADING_TAGS and self._in_heading_tag == t:
            h_text = " ".join("".join(self._heading_buf).split())
            if h_text:
                self.headings.append(h_text)
            self._in_heading_tag = None
            self._heading_buf = []

        if t in _BLOCK_TAGS:
            self._flush_block()

        if t in ("main", "article") and self._in_main_depth > 0:
            self._in_main_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
        if self._in_jsonld:
            self._jsonld_buf.append(data)
        if self._skip_depth > 0:
            return
        if self._in_heading_tag is not None:
            self._heading_buf.append(data)
        self._cur_buf.append(data)

    def extracted_paragraphs(self) -> list[str]:
        self._flush_block()
        # Prefer <main>/<article> if it contains substantial content
        main_len = sum(len(p) for p in self._main_blocks)
        source = self._main_blocks if main_len >= 120 else self._all_blocks
        # Deduplicate exact adjacent blocks while preserving order
        deduped: list[str] = []
        for block in source:
            norm = nfc(block)
            if not deduped or deduped[-1] != norm:
                deduped.append(norm)
        return deduped


def detect_language(text: str) -> LanguageCode:
    """Lightweight Vietnamese / English language classifier."""
    if not text or len(text.strip()) < 20:
        return "unknown"
    vi_hits = len(_VN_DIACRITIC_RE.findall(text))
    en_hits = len(_EN_COMMON_RE.findall(text))
    if vi_hits >= 5 and en_hits >= 6:
        return "mixed"
    if vi_hits >= 3:
        return "vi"
    if en_hits >= 2:
        return "en"
    return "unknown"


def compute_content_hash(clean_text: str) -> str:
    """Deterministic SHA-256 hash over normalized clean_text for deduplication."""
    normalized = " ".join(nfc(clean_text).split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def make_page_id(company_id: str, canonical_url: str) -> str:
    """Deterministic page_id keyed on (company_id, canonical_url)."""
    raw = f"{company_id}::{canonical_url}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def build_chunks(
    clean_text: str,
    paragraphs: list[str],
    *,
    section_heading: str | None = None,
    max_chunk_chars: int = 4000,
    max_chunks_per_page: int = 10,
) -> tuple[list[ContentChunk], bool, int]:
    """Split clean_text into bounded chunks with exact char offsets and truncation tracking.

    Guarantees that if content exceeds (max_chunk_chars * max_chunks_per_page),
    `truncated=True` and `unprocessed_char_count > 0` are recorded so downstream
    detection never mistakes truncated pages for full-page negatives (T02 Section 3.4).
    """
    if not clean_text:
        return [], False, 0

    chunks: list[ContentChunk] = []
    total_len = len(clean_text)
    cursor = 0
    chunk_index = 0

    # Walk clean_text using paragraph boundaries ("\n\n") when possible
    while cursor < total_len and chunk_index < max_chunks_per_page:
        remaining = total_len - cursor
        if remaining <= max_chunk_chars:
            end = total_len
        else:
            window_end = cursor + max_chunk_chars
            # Prefer breaking on paragraph boundary, then sentence/space
            split_at = clean_text.rfind("\n\n", cursor, window_end)
            if split_at <= cursor:
                split_at = clean_text.rfind(". ", cursor, window_end)
                if split_at > cursor:
                    split_at += 1
            if split_at <= cursor:
                split_at = clean_text.rfind(" ", cursor, window_end)
            if split_at <= cursor:
                split_at = window_end
            end = split_at

        chunk_text = clean_text[cursor:end].strip()
        if chunk_text:
            actual_start = clean_text.find(chunk_text, cursor, end)
            if actual_start == -1:
                actual_start = cursor
            actual_end = actual_start + len(chunk_text)
            chunks.append(
                ContentChunk(
                    chunk_index=chunk_index,
                    text=chunk_text,
                    char_start=actual_start,
                    char_end=actual_end,
                    section_heading=section_heading,
                    processing_status="pending",
                )
            )
            chunk_index += 1

        cursor = end
        while cursor < total_len and clean_text[cursor] in ("\n", " "):
            cursor += 1

    unprocessed_chars = max(0, total_len - cursor)
    truncated = unprocessed_chars > 0
    return chunks, truncated, unprocessed_chars


class ContentProcessor:
    """Transforms CrawledPage into normalized, chunked, evidence-ready ProcessedPage."""

    def __init__(
        self,
        *,
        max_chunk_chars: int = 4000,
        max_chunks_per_page: int = 10,
    ) -> None:
        self.max_chunk_chars = max_chunk_chars
        self.max_chunks_per_page = max_chunks_per_page

    def process(self, page: CrawledPage, normalized_domain: str = "") -> ProcessedPage:
        parser = _PageStructureParser()
        try:
            parser.feed(page.raw_html or "")
        except Exception:
            pass

        domain = normalized_domain or urlparse(page.canonical_url).netloc

        # 1. Canonical URL (accept <link rel="canonical"> only if same-domain)
        canonical_url = page.canonical_url
        if parser.canonical_href:
            cand = normalize_url(parser.canonical_href, base_url=page.canonical_url)
            if cand and is_same_domain(cand, domain):
                canonical_url = cand

        # 2. Title
        raw_title = (
            " ".join("".join(parser.title_parts).split())
            or (parser.og_title or "")
            or (parser.headings[0] if parser.headings else "")
            or upstream_page_title(page.raw_html or "")
        )
        page_title = nfc(raw_title.strip())

        # 3. Clean text & paragraphs (Unicode NFC)
        paragraphs = parser.extracted_paragraphs()
        clean_text = "\n\n".join(paragraphs)
        section_heading = nfc(parser.headings[0]) if parser.headings else None

        # 4. Published date (JSON-LD -> meta -> <time> -> upstream _page_date; NEVER fetched_at / og:updated_time)
        published_at: str | None = None
        for block in parser.jsonld_blocks:
            try:
                data = json.loads(block)
            except json.JSONDecodeError:
                continue
            published_at = _find_jsonld_date_published(data)
            if published_at:
                break
        if not published_at:
            published_at = parser.meta_published
        if not published_at:
            published_at = parser.time_published
        if not published_at and page.raw_html:
            # Strip og:updated_time / article:modified_time before calling upstream_page_date
            sanitized_html = re.sub(
                r'<meta[^>]+(?:updated_time|modified_time|dateModified)[^>]*>',
                "",
                page.raw_html,
                flags=re.I,
            )
            published_at = _extract_iso_date(upstream_page_date(sanitized_html, canonical_url))

        # 5. Chunking with input limits & truncation tracking (T02 Section 3.4)
        chunks, truncated, unprocessed_chars = build_chunks(
            clean_text,
            paragraphs,
            section_heading=section_heading,
            max_chunk_chars=self.max_chunk_chars,
            max_chunks_per_page=self.max_chunks_per_page,
        )

        # 6. Language, page_type, hash, low_context, processing_status
        language = detect_language(clean_text)
        page_type = infer_page_type(canonical_url)
        content_hash = compute_content_hash(clean_text) if clean_text else ""
        word_count = len(clean_text.split())
        low_context = len(clean_text) < 120 or word_count < 20
        proc_status: ProcessingStatus = "partial_truncated" if truncated else "processed"

        return ProcessedPage(
            page_id=make_page_id(page.company_id, canonical_url),
            company_id=page.company_id,
            canonical_url=canonical_url,
            page_title=page_title,
            clean_text=clean_text,
            section_heading=section_heading,
            paragraphs=paragraphs,
            chunks=chunks,
            truncated=truncated,
            unprocessed_char_count=unprocessed_chars,
            language=language,
            page_type=page_type,
            published_at=published_at,
            fetched_at=page.fetched_at,
            content_hash=content_hash,
            low_context=low_context,
            processing_status=proc_status,
            discovered_attachments=list(page.discovered_attachments),
        )
