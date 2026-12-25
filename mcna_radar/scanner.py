
"""Public-web scanner for MCNA B2B training leads."""
from __future__ import annotations

import asyncio
import re
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from .ai_filter import evaluate_lead_with_ai, resolve_ai_provider
from .db import lead_url_key

NOISE_DOMAINS = (
    "google.com",
    "google.com.vn",
    "facebook.com",
    "fb.com",
    "tiktok.com",
    "youtube.com",
    "youtu.be",
    "instagram.com",
    "threads.net",
    "reddit.com",
    "shopee.vn",
    "lazada.vn",
    "tiki.vn",
)


def is_noise_domain(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    if not host:
        return True
    return any(
        host == bad or host.endswith(f".{bad}")
        for bad in NOISE_DOMAINS
    )


POSITIVE = [
    "tìm kiếm đối tác đào tạo",
    "tìm đơn vị đào tạo",
    "đơn vị đào tạo",
    "đối tác đào tạo",
    "thuê đơn vị đào tạo",
    "tổ chức đào tạo cho nhân viên",
    "đào tạo nhân sự",
    "đào tạo nội bộ",
    "training partner",
    "training provider",
    "corporate training",
    "employee training",
    "đào tạo chatgpt",
    "đào tạo power bi",
    "đào tạo trí tuệ nhân tạo",
]

NEGATIVE = [
    "tuyển dụng",
    "việc làm",
    "job description",
    "tuyển nhân viên",
    "bán khóa học cá nhân",
]

TRACKING_EMAIL_DOMAINS = (
    "example.com",
    "sentry.io",
    "w3.org",
    "cloudflare.com",
)

USER_AGENT = (
    "MCNA-B2B-Radar/1.0 "
    "(contact: admin@mcna.edu.vn)"
)


def classify(text: str, topics: list[str]):
    normalized = " ".join(text.lower().split())

    matched = [
        phrase
        for phrase in POSITIVE
        if phrase in normalized
    ]

    negative_match = any(
        phrase in normalized
        for phrase in NEGATIVE
    )

    topic = next(
        (
            item
            for item in topics
            if item.lower() in normalized
        ),
        "Đào tạo công nghệ",
    )

    score = min(
        100,
        25
        + len(matched) * 18
        + (
            20
            if any(
                word in normalized
                for word in (
                    "đối tác",
                    "thuê",
                    "tìm kiếm",
                    "tìm đơn vị",
                    "training provider",
                )
            )
            else 0
        ),
    )

    if negative_match:
        score = max(0, score - 45)

    qualified = bool(matched) and not negative_match

    return topic, score, qualified


def company_from(title: str, url: str):
    domain = (
        urlparse(url).netloc.lower().removeprefix("www.")
    )

    name = re.sub(
        r"\s*[|–-].*$",
        "",
        title,
    ).strip()

    return name[:120] or domain, domain


async def search_serper(
    client: httpx.AsyncClient,
    key: str,
    query: str,
    country: str,
    language: str,
    num: int,
):
    response = await client.post(
        "https://google.serper.dev/search",
        headers={
            "X-API-KEY": key,
            "Content-Type": "application/json",
        },
        json={
            "q": query,
            "gl": country,
            "hl": language,
            "num": num,
        },
        timeout=45,
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        return []

    organic = data.get("organic", [])

    return organic if isinstance(organic, list) else []


async def enrich(
    client: httpx.AsyncClient,
    url: str,
):
    """Fetch public article text and find a possible contact email."""
    try:
        response = await client.get(
            url,
            timeout=20,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT},
        )

        if response.status_code >= 400:
            return "", ""

        content_type = response.headers.get(
            "content-type",
            "",
        ).lower()

        if "text/html" not in content_type:
            return "", ""

        html = response.text[:1_500_000]

        soup = BeautifulSoup(
            html,
            "html.parser",
        )

        for element in soup(
            [
                "script",
                "style",
                "nav",
                "footer",
                "header",
                "noscript",
            ]
        ):
            element.decompose()

        page_text = " ".join(
            soup.get_text(" ", strip=True).split()
        )[:12000]

        emails = re.findall(
            r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}",
            html,
            re.I,
        )

        email = ""

        for candidate in dict.fromkeys(emails):
            candidate = candidate.strip()

            if any(
                bad in candidate.lower()
                for bad in TRACKING_EMAIL_DOMAINS
            ):
                continue

            email = candidate
            break

        return page_text, email

    except (
        httpx.HTTPError,
        ValueError,
        UnicodeError,
    ):
        return "", ""


def make_quote(page: str, snippet: str):
    source = page or snippet

    sentences = re.split(
        r"(?<=[.!?])\s+",
        source,
    )

    for sentence in sentences:
        sentence = sentence.strip()

        if any(
            phrase in sentence.lower()
            for phrase in POSITIVE
        ):
            return sentence[:700]

    return snippet[:700]


async def scan(settings, queue):
    """Scan public search results and add qualified URLs to ReviewQueue."""
    settings.validate_scan()

    found = 0
    total_queries = len(settings.topics) * 2
    completed_queries = 0

    print(
        f"[SCAN] Bắt đầu: {len(settings.topics)} chủ đề, "
        f"{total_queries} truy vấn.",
        flush=True,
    )

    timeout = httpx.Timeout(
        connect=15,
        read=45,
        write=30,
        pool=15,
    )

    limits = httpx.Limits(
        max_connections=10,
        max_keepalive_connections=5,
    )

    async with httpx.AsyncClient(
        timeout=timeout,
        limits=limits,
        follow_redirects=True,
    ) as client:

        for topic in settings.topics:
            queries = [
                (
                    f'"{topic}" '
                    '("đào tạo" OR "đối tác đào tạo" OR "training") '
                    "doanh nghiệp Việt Nam"
                ),
                (
                    f'"{topic}" '
                    '("tìm đơn vị" OR "tìm kiếm đối tác" OR "thuê đào tạo") '
                    "công ty"
                ),
            ]

            for query in queries:
                completed_queries += 1

                print(
                    f"[SEARCH] ({completed_queries}/{total_queries}) "
                    f"Đang tìm: {topic}",
                    flush=True,
                )

                try:
                    rows = await search_serper(
                        client,
                        settings.serper_api_key,
                        query,
                        settings.search_country,
                        settings.search_language,
                        settings.max_results_per_query,
                    )
                    print(
                        f"[SEARCH] Nhận {len(rows)} kết quả "
                        f"cho: {topic}",
                        flush=True,
                    )
                except (
                    httpx.HTTPError,
                    ValueError,
                ) as exc:
                    print(
                        f"[WARN] Search failed for {topic}: "
                        f"{type(exc).__name__}"
                    )
                    continue

                for row in rows:
                    if not isinstance(row, dict):
                        continue

                    raw_url = row.get("link", "")
                    title = row.get("title", "")
                    snippet = row.get("snippet", "")

                    if not isinstance(snippet, str):
                        snippet = ""

                    snippet = snippet.strip()

                    if not isinstance(raw_url, str):
                        continue

                    if not isinstance(title, str) or not title.strip():
                        continue

                    try:
                        url = lead_url_key(raw_url)
                    except ValueError:
                        continue

                    # Skip obvious search/social/marketplace noise before fetching.
                    if is_noise_domain(url):
                        continue

                    # Each source URL is an independent review item.
                    if queue.seen(url):
                        continue
                    print(
                        f"[ENRICH] Đang đọc: {url}",
                        flush=True,
                    )
                    page, email = await enrich(
                        client,
                        url,
                    )

                    text = " ".join(
                        (title, snippet, page)
                    ).strip()

                    detected_topic, score, qualified = classify(
                        text,
                        settings.topics,
                    )

                    if not qualified:
                        continue

                    company_name, domain = company_from(title, url)
                    quote = make_quote(page, snippet)

                    if resolve_ai_provider(settings):
                        decision = await evaluate_lead_with_ai(
                            client,
                            settings,
                            url=url,
                            title=title,
                            snippet=snippet,
                            page_text=page,
                            detected_topic=detected_topic,
                        )
                        if decision is not None and not decision.is_b2b_lead:
                            print(
                                f"[AI FILTER REJECT] {domain} | {decision.reason}",
                                flush=True,
                            )
                            continue
                        if decision is not None:
                            if decision.company_name:
                                company_name = decision.company_name
                            if decision.topic:
                                detected_topic = decision.topic
                            if decision.summary:
                                quote = decision.summary

                    lead = {
                        "url": url,
                        "company": company_name,
                        "domain": domain,
                        "title": title[:500],
                        "snippet": snippet[:1200],
                        "quote": quote,
                        "topic": detected_topic,
                        "score": score,
                        "contact_email": email,
                    }

                    # ReviewQueue performs its own unique URL insert.
                    # A concurrent duplicate will safely return None.
                    if queue.add_lead(lead):
                        found += 1

        print(
        f"[SCAN] Hoàn tất. Lead mới: {found}",
        flush=True,
    )
    return found
