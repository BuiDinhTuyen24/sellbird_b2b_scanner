"""sitemap.xml parser supporting <urlset> and <sitemapindex> (T02 Section 3.3)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import dataclass


@dataclass(frozen=True)
class SitemapParseResult:
    urls: list[str]
    child_sitemaps: list[str]


def _local_name(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1].lower()
    return tag.lower()


def parse_sitemap_xml(xml_text: str, max_urls: int = 500) -> SitemapParseResult:
    """Extract page URLs and nested child sitemap URLs from XML text."""
    if not xml_text or not xml_text.strip():
        return SitemapParseResult(urls=[], child_sitemaps=[])

    try:
        root = ET.fromstring(xml_text.strip())
    except ET.ParseError:
        return SitemapParseResult(urls=[], child_sitemaps=[])

    root_tag = _local_name(root.tag)
    urls: list[str] = []
    child_sitemaps: list[str] = []

    if root_tag == "sitemapindex":
        for elem in root:
            if _local_name(elem.tag) != "sitemap":
                continue
            for child in elem:
                if _local_name(child.tag) == "loc" and child.text:
                    loc = child.text.strip()
                    if loc.startswith(("http://", "https://")):
                        child_sitemaps.append(loc)
                        if len(child_sitemaps) >= max_urls:
                            return SitemapParseResult(urls=urls, child_sitemaps=child_sitemaps)
    elif root_tag == "urlset":
        for elem in root:
            if _local_name(elem.tag) != "url":
                continue
            for child in elem:
                if _local_name(child.tag) == "loc" and child.text:
                    loc = child.text.strip()
                    if loc.startswith(("http://", "https://")):
                        urls.append(loc)
                        if len(urls) >= max_urls:
                            return SitemapParseResult(urls=urls, child_sitemaps=child_sitemaps)

    return SitemapParseResult(urls=urls, child_sitemaps=child_sitemaps)
