from pathlib import Path
from mcna_radar.db import Database
from mcna_radar.scanner import classify

def test_classify_training_partner_signal():
    topic, score, qualified = classify('Công ty đang tìm kiếm đối tác đào tạo ChatGPT cho nhân viên', ('ChatGPT','Power BI'))
    assert qualified and topic == 'ChatGPT' and score >= 60

def test_classify_job_posting_is_not_training_lead():
    _, _, qualified = classify('Công ty tuyển dụng nhân viên biết Power BI', ('Power BI',))
    assert not qualified

def test_db_deduplicates_url_and_approval_is_one_time(tmp_path):
    db=Database(tmp_path/'leads.sqlite3')
    lead={'url':'https://example.vn/news/1','company':'Example','domain':'example.vn','title':'Training','snippet':'s','quote':'q','topic':'ChatGPT','score':80,'email':'hr@example.vn'}
    first=db.add_lead(lead); second=db.add_lead(lead)
    assert first and second is None
    assert db.claim_approval(first) is True
    assert db.claim_approval(first) is False


def test_phuoc_query_groups_and_legacy_topic_aliases():
    from mcna_radar.scanner import build_search_queries

    procurement, internal, fdi = build_search_queries("Power BI")
    assert [q[:2] for q in (procurement, internal, fdi)] == [
        ("VI-THAU", "vi"), ("VI-NOI-BO", "vi"), ("EN-FDI", "en")
    ]
    assert '"Power BI"' in procurement[2]
    assert '"mời thầu"' in procurement[2] and '"yêu cầu báo giá"' in procurement[2]
    assert '"tập huấn cho CBNV"' in internal[2] and '"tổ chức khóa đào tạo"' in internal[2]
    assert '"training RFP"' in fdi[2] and '"hiring trainer"' in fdi[2]
    assert "Vietnam" in fdi[2] and "-site:linkedin.com" in fdi[2]
    assert all("-site:mcna.vn" in q[2] for q in (procurement, internal, fdi))
    assert build_search_queries("đào tạo AI")[0][2].startswith('"AI" ')
    assert build_search_queries("Copilot")[0][2].startswith('"Microsoft Copilot" ')
    assert build_search_queries("Chuyển đổi số")[2][2].startswith('"digital transformation" ')


def test_new_b2b_signals_pass_rule_filter():
    samples = [
        ("Thông báo mời chào giá: tổ chức tập huấn Power BI", "Power BI"),
        ("Ngân hàng ABC tập huấn cho CBNV về ChatGPT", "ChatGPT"),
        ("Công ty triển khai chương trình nâng cao năng lực AI", "AI"),
        ("Vietnam manufacturing company seeks an in-house training partner for Power BI", "Power BI"),
        ("Vietnam company hiring a trainer for Microsoft Copilot", "Microsoft Copilot"),
        ("Tuyển dụng giảng viên đào tạo Power Automate cho nhân viên", "Power Automate"),
        ("Company request for proposal: training on digital transformation", "Chuyển đổi số"),
    ]
    topics = ("AI", "ChatGPT", "Microsoft Copilot", "Power BI", "Power Automate", "Chuyển đổi số")
    for text, expected in samples:
        topic, _, qualified = classify(text, topics)
        assert qualified, text
        assert topic == expected, text


def test_recruitment_navigation_is_not_a_veto_but_ordinary_job_is():
    title = "Công ty ABC mời thầu tổ chức tập huấn Power BI"
    assert classify(
        title + " Trang chủ | Tuyển dụng | Liên hệ",
        ("Power BI",), headline=title,
    )[2]
    ordinary = "Tuyển dụng chuyên viên Power BI"
    assert not classify(
        ordinary + " Có chương trình đào tạo nội bộ",
        ("Power BI",), headline=ordinary,
    )[2]
    assert not classify(
        "Vietnam company now hiring Data Analyst with Power BI. Employee training available.",
        ("Power BI",),
    )[2]


def test_ai_topic_does_not_match_inside_training_word():
    topic, _, _ = classify("Generic training catalog", ("AI",))
    assert topic == "Đào tạo công nghệ"


def test_noise_domains_exclude_mcna_and_course_marketplaces():
    from mcna_radar.scanner import is_noise_domain
    assert is_noise_domain("https://mcna.vn/course/ai")
    assert is_noise_domain("https://www.mcna.vn/course/ai")
    assert is_noise_domain("https://www.studocu.vn/document")
    assert is_noise_domain("https://www.udemy.com/course/power-bi")
    assert not is_noise_domain("https://example-mcna.vn/training")


def test_scan_uses_three_language_groups_and_calls_ai_once_per_candidate(monkeypatch, tmp_path, capsys):
    import asyncio
    from types import SimpleNamespace
    from mcna_radar import scanner
    from mcna_radar.ai_filter import AIFilterDecision
    from mcna_radar.review_queue import ReviewQueue

    queries = []
    enriched = []
    ai_calls = []
    q = ReviewQueue(tmp_path / "queue.db")

    async def fake_search(client, key, query, country, language, num):
        queries.append((language, country, query))
        return [
            {"link": "https://abc.example.org/tender", "title": "Mời chào giá dịch vụ tập huấn Power BI", "snippet": "Tập đoàn ABC thông báo"},
            {"link": "https://xyz.example.org/notice", "title": "Vietnam enterprise hiring a trainer for Power BI", "snippet": "In-house training"},
            {"link": "https://xyz.example.org/careers", "title": "Tuyển dụng chuyên viên Power BI", "snippet": "Đào tạo nội bộ"},
            {"link": "https://mcna.vn/course", "title": "Khóa học Power BI", "snippet": "Đào tạo cho doanh nghiệp"},
        ]

    async def fake_enrich(client, url):
        enriched.append(url)
        return "Trang chủ | Tuyển dụng | Liên hệ", ""

    async def fake_ai(client, settings, **kwargs):
        ai_calls.append(kwargs["url"])
        return AIFilterDecision(
            is_b2b_lead="/tender" in kwargs["url"],
            provider="gemini",
            reason="Mock decision",
        )

    monkeypatch.setattr(scanner, "search_serper", fake_search)
    monkeypatch.setattr(scanner, "enrich", fake_enrich)
    monkeypatch.setattr(scanner, "evaluate_lead_with_ai", fake_ai)

    settings = SimpleNamespace(
        validate_scan=lambda: None, topics=("Power BI",), search_country="vn",
        search_language="vi", max_results_per_query=5, serper_api_key="dummy",
        ai_filter_enabled=True, ai_provider="gemini", gemini_api_key="dummy",
    )
    assert asyncio.run(scanner.scan(settings, q)) == 1
    assert [lang for lang, _, _ in queries] == ["vi", "vi", "en"]
    assert all(country == "vn" for _, country, _ in queries)
    assert len(ai_calls) == 2
    assert all("mcna.vn" not in link for link in enriched)
    assert q.pending()[0]["url"] == "https://abc.example.org/tender"
    logs = capsys.readouterr().out
    assert "raw=12 noise=3 duplicates=6 invalid=0 rejected=1 candidates=2 search_errors=0" in logs
    assert "accepted=1 rejected=1 errors=0" in logs
