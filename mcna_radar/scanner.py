
"""Public-web scanner for MCNA B2B training leads."""
from __future__ import annotations

import asyncio
import re
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from .ai_filter import evaluate_lead_with_ai, resolve_ai_model, resolve_ai_provider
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
    "mcna.vn",  # Do not search MCNA's own training catalog / case studies.
    "studocu.vn",
    "studocu.com",
    "udemy.com",
    "coursera.org",
)


def is_noise_domain(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    if not host:
        return True
    return any(
        host == bad or host.endswith(f".{bad}")
        for bad in NOISE_DOMAINS
    )


# Query groups from Phước's proposal: procurement, internal training, FDI/EN.
# Keep topic configuration in MCNA_TOPICS; it supplies subjects, not complete queries.
QUERY_GROUPS = (
    (
        "VI-THAU", "vi",
        '"{topic}" ("mời chào giá" OR "yêu cầu báo giá" OR "mời thầu" OR '
        '"lựa chọn nhà thầu" OR "tìm đối tác đào tạo") '
        '("đào tạo" OR "tập huấn") Việt Nam '
        '-site:facebook.com -site:youtube.com -site:mcna.vn '
        '-"khai giảng" -"học phí" -"ưu đãi"',
    ),
    (
        "VI-NOI-BO", "vi",
        '"{topic}" ("tổ chức khóa đào tạo" OR "tập huấn cho CBNV" OR '
        '"đào tạo cho cán bộ nhân viên" OR ("triển khai" "nâng cao năng lực")) '
        '("công ty" OR "tập đoàn" OR "ngân hàng") '
        '-site:facebook.com -site:youtube.com -site:mcna.vn '
        '-"khai giảng" -"học phí" -"đăng ký học" -"chứng chỉ"',
    ),
    (
        "EN-FDI", "en",
        '"{topic}" ("in-house training" OR "upskilling" OR "employee training" OR '
        '"training RFP" OR "digital transformation" OR "hiring trainer") '
        'Vietnam ("company" OR "enterprise" OR "group") '
        '-site:udemy.com -site:coursera.org -site:linkedin.com '
        '-site:facebook.com -site:mcna.vn -"course fee" -"enroll now"',
    ),
)


def build_search_queries(topic: str) -> list[tuple[str, str, str]]:
    """Return (group, language, query) for each of the three query groups."""
    name = " ".join(topic.replace('"', '').split())
    # Backward-compatible aliases for older MCNA_TOPICS values.
    search_topic = {"đào tạo ai": "AI", "copilot": "Microsoft Copilot"}.get(
        name.casefold(), name
    )
    # The English group must not contain the Vietnamese spelling of this topic.
    english_topic = {"chuyển đổi số": "digital transformation", "trí tuệ nhân tạo": "AI"}.get(
        search_topic.casefold(), search_topic
    )
    return [
        (group, language, template.format(topic=english_topic if language == "en" else search_topic))
        for group, language, template in QUERY_GROUPS
    ]


POSITIVE = (
    "tìm kiếm đối tác đào tạo",
    "tìm đối tác đào tạo",
    "tìm đơn vị đào tạo",
    "đơn vị đào tạo",
    "đối tác đào tạo",
    "thuê đơn vị đào tạo",
    "tổ chức đào tạo cho nhân viên",
    "đào tạo nhân sự",
    "đào tạo nội bộ",
    "tổ chức khóa đào tạo",
    "tổ chức khoá đào tạo",
    "tập huấn cho cbnv",
    "đào tạo cho cán bộ nhân viên",
    "đào tạo cho nhân viên",
    "đào tạo cán bộ",
    "training partner",
    "training provider",
    "corporate training",
    "employee training",
    "in-house training",
    "in house training",
    "upskilling",
    "training rfp",
    "đào tạo chatgpt",
    "đào tạo power bi",
    "đào tạo trí tuệ nhân tạo",
)

PROCUREMENT = (
    "mời chào giá", "yêu cầu báo giá", "mời thầu", "lựa chọn nhà thầu",
    "hồ sơ mời thầu", "gói thầu", "mời báo giá", "request for proposal",
    "request for quotation", "invitation to bid", "rfp", "rfq", "tender",
)

TRAINING_CONTEXT = (
    "đào tạo", "tập huấn", "bồi dưỡng", "training", "trainers", "upskilling",
    "upskill", "workshop", "giảng viên", "trainer",
)

BUSINESS_CONTEXT = (
    "nhân viên", "nhân sự", "cán bộ", "cbnv", "người lao động",
    "doanh nghiệp", "công ty", "tập đoàn", "ngân hàng",
    "employee", "employees", "staff", "workforce", "company",
    "enterprise", "group", "corporate", "in-house",
)

CAPACITY_SIGNALS = (
    "nâng cao năng lực", "phát triển năng lực", "nâng cao kỹ năng",
    "chuyển đổi số", "digital transformation", "skill development",
    "capacity building", "professional development",
)

TRAINER_HIRING = (
    "tìm giảng viên", "tuyển giảng viên", "tuyển dụng giảng viên",
    "thuê giảng viên", "mời giảng viên",
    "tìm trainer", "tuyển trainer", "tuyển dụng trainer", "thuê trainer",
    "hiring trainer", "hiring a trainer", "hire a trainer",
    "looking for a trainer", "seeking a trainer", "trainer wanted",
    "trainer needed", "trainer vacancy",
)

NEGATIVE = (
    "tuyển dụng", "việc làm", "job description", "tuyển nhân viên",
    "tuyển chuyên viên", "job vacancy", "job opening", "now hiring",
    "hiring", "recruitment",
)

# Avoid false matches such as AI inside trAIning.
TOPIC_ALIASES = {
    "ai": ("trí tuệ nhân tạo", "artificial intelligence"),
    "đào tạo ai": ("AI", "trí tuệ nhân tạo", "artificial intelligence"),
    "microsoft copilot": ("Copilot",),
    "chuyển đổi số": ("digital transformation",),
    "rpa": ("robotic process automation",),
    "data analytics": ("phân tích dữ liệu",),
}


def _normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def _contains(text: str, phrase: str) -> bool:
    # For tokens (AI, RPA, RFP, etc.) and multiword phrases, require word
    # boundaries so "AI" does not match "training" and "RPA" does not match
    # part of an unrelated name.
    normalized = _normalize(phrase)
    if not normalized:
        return False
    return re.search(r"(?<!\w)" + re.escape(normalized) + r"(?!\w)", text) is not None


def _matches_any(text: str, phrases) -> bool:
    return any(_contains(text, phrase) for phrase in phrases)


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


def classify(text: str, topics: tuple[str, ...] | list[str], *, headline: str | None = None):
    """Screen candidates before AI, keeping procurement and trainer demand.

    When provided, headline contains the search title and snippet. Generic job
    keywords found only in the full article (e.g. a site's recruitment menu)
    must not veto an otherwise plausible training opportunity.
    """
    normalized = _normalize(text)
    headline_text = normalized if headline is None else _normalize(headline)

    matched = [phrase for phrase in POSITIVE if _contains(normalized, phrase)]
    has_training = _matches_any(normalized, TRAINING_CONTEXT)
    has_business = _matches_any(normalized, BUSINESS_CONTEXT)
    procurement = _matches_any(normalized, PROCUREMENT) and has_training
    # A job title explicitly seeking a trainer is a candidate, not an ordinary
    # technical recruitment post. AI makes the final B2B decision.
    trainer_demand = _matches_any(headline_text, TRAINER_HIRING)
    ordinary_job = _matches_any(headline_text, NEGATIVE) and not trainer_demand
    # An explicitly stated procurement opportunity may mention recruiting.
    if ordinary_job and _matches_any(headline_text, PROCUREMENT) and _matches_any(headline_text, TRAINING_CONTEXT):
        ordinary_job = False

    topic = next(
        (
            item
            for item in sorted(topics, key=len, reverse=True)
            if _matches_any(normalized, (item, *TOPIC_ALIASES.get(_normalize(item), ())))
        ),
        "Đào tạo công nghệ",
    )
    topic_matched = topic != "Đào tạo công nghệ"
    capacity = (
        topic_matched and has_business and _matches_any(normalized, CAPACITY_SIGNALS)
        and (has_training or _matches_any(normalized, ("nâng cao năng lực", "nâng cao kỹ năng", "capacity building", "skill development", "professional development")))
    )
    business_training = topic_matched and has_training and has_business

    score = min(
        100,
        25 + len(matched) * 18
        + 20 * int(_matches_any(normalized, ("đối tác", "thuê", "tìm kiếm", "tìm đơn vị", "training provider")))
        + 25 * int(procurement or trainer_demand)
        + 15 * int(capacity or business_training),
    )
    explicit_consumer_sale = _contains(headline_text, "bán khóa học cá nhân")
    if ordinary_job or explicit_consumer_sale:
        score = max(0, score - 45)

    qualified = (
        bool(matched or procurement or trainer_demand or capacity or business_training)
        and not ordinary_job
        and not explicit_consumer_sale
    )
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

    provider = resolve_ai_provider(settings)
    if getattr(settings, "ai_filter_enabled", False) and not provider:
        raise ValueError("AI filter đang bật nhưng chưa có API key phù hợp.")
    if provider:
        print(f"[AI FILTER] ON | provider={provider} | model={resolve_ai_model(settings, provider)}", flush=True)
    else:
        print("[AI FILTER] OFF | Chỉ lọc theo từ khóa", flush=True)

    found = 0
    seen_this_scan = set()
    ai_accepted = ai_rejected = ai_errors = 0
    total_queries = len(settings.topics) * len(QUERY_GROUPS)
    raw_results = noise_skipped = duplicate_skipped = invalid_skipped = rule_rejected = candidate_count = 0
    search_errors = 0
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
            for group, language, query in build_search_queries(topic):
                completed_queries += 1

                print(
                    f"[SEARCH] ({completed_queries}/{total_queries}) "
                    f"{group} | Đang tìm: {topic}",
                    flush=True,
                )

                try:
                    rows = await search_serper(
                        client,
                        settings.serper_api_key,
                        query,
                        settings.search_country,
                        language,
                        settings.max_results_per_query,
                    )
                    raw_results += len(rows)
                    print(
                        f"[SEARCH] Nhận {len(rows)} kết quả "
                        f"cho: {topic}",
                        flush=True,
                    )
                except (
                    httpx.HTTPError,
                    ValueError,
                ) as exc:
                    search_errors += 1
                    print(
                        f"[WARN] Search failed for {topic}: "
                        f"{type(exc).__name__}"
                    )
                    continue

                for row in rows:
                    if not isinstance(row, dict):
                        invalid_skipped += 1
                        continue

                    raw_url = row.get("link", "")
                    title = row.get("title", "")
                    snippet = row.get("snippet", "")

                    if not isinstance(snippet, str):
                        snippet = ""

                    snippet = snippet.strip()

                    if not isinstance(raw_url, str):
                        invalid_skipped += 1
                        continue

                    if not isinstance(title, str) or not title.strip():
                        invalid_skipped += 1
                        continue

                    try:
                        url = lead_url_key(raw_url)
                    except ValueError:
                        invalid_skipped += 1
                        continue

                    # Skip obvious search/social/marketplace noise before fetching.
                    if is_noise_domain(url):
                        noise_skipped += 1
                        continue

                    # Each source URL is an independent review item.
                    if url in seen_this_scan or queue.seen(url):
                        duplicate_skipped += 1
                        continue
                    seen_this_scan.add(url)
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
                        headline=" ".join((title, snippet)),
                    )

                    if not qualified:
                        rule_rejected += 1
                        continue
                    candidate_count += 1

                    company_name, domain = company_from(title, url)
                    quote = make_quote(page, snippet)

                    if provider:
                        decision = await evaluate_lead_with_ai(
                            client,
                            settings,
                            url=url,
                            title=title,
                            snippet=snippet,
                            page_text=page,
                            detected_topic=detected_topic,
                        )
                        if decision is None or decision.error:
                            ai_errors += 1
                            print(
                                f"[AI FILTER ERROR] {domain} | "
                                f"{decision.reason if decision else 'no_decision'}",
                                flush=True,
                            )
                            if not decision or not decision.is_b2b_lead:
                                continue
                            print("[AI FILTER] Fail-open: dùng bộ lọc từ khóa.", flush=True)
                        elif not decision.is_b2b_lead:
                            ai_rejected += 1
                            print(
                                f"[AI FILTER REJECT] {domain} | {decision.reason}",
                                flush=True,
                            )
                            continue
                        else:
                            ai_accepted += 1
                            print(f"[AI FILTER ACCEPT] {domain} | {decision.reason}", flush=True)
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
        f"[RULE FILTER SUMMARY] raw={raw_results} noise={noise_skipped} "
        f"duplicates={duplicate_skipped} invalid={invalid_skipped} rejected={rule_rejected} "
        f"candidates={candidate_count} search_errors={search_errors}",
        flush=True,
    )
    if provider:
        print(
            f"[AI FILTER SUMMARY] accepted={ai_accepted} rejected={ai_rejected} errors={ai_errors}",
            flush=True,
        )
        if ai_errors and not (ai_accepted or ai_rejected) and not getattr(settings, "ai_fail_open", False):
            raise RuntimeError("AI filter không nhận được quyết định hợp lệ. Kiểm tra API key, model, quota và log.")
        if not (ai_accepted or ai_rejected or ai_errors):
            print("[AI FILTER] Không có ứng viên qua bộ lọc từ khóa; chưa gọi AI.", flush=True)

    print(f"[SCAN] Hoàn tất. Lead mới: {found}", flush=True)
    return found
