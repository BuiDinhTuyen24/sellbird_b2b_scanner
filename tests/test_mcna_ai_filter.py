"""Offline tests for AI pre-filtering (Gemini & OpenAI-compatible) and tuned Telegram UI."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import httpx

from mcna_radar import ai_filter, scanner
from mcna_radar.review_queue import ReviewQueue
from mcna_radar.telegram import TelegramBot


def _ai_settings(
    *,
    ai_filter_enabled=True,
    ai_provider="auto",
    gemini_api_key="",
    openai_api_key="",
    ai_base_url="https://api.openai.com/v1",
    ai_model="",
    ai_fail_open=False,
):
    return SimpleNamespace(
        validate_scan=lambda: None,
        topics=("Power Automate",),
        serper_api_key="dummy-serper",
        search_country="vn",
        search_language="vi",
        max_results_per_query=5,
        ai_filter_enabled=ai_filter_enabled,
        ai_provider=ai_provider,
        gemini_api_key=gemini_api_key,
        openai_api_key=openai_api_key,
        ai_base_url=ai_base_url,
        ai_model=ai_model,
        ai_fail_open=ai_fail_open,
    )


def test_resolve_ai_provider_modes():
    assert ai_filter.resolve_ai_provider(_ai_settings()) is None
    assert ai_filter.resolve_ai_provider(_ai_settings(gemini_api_key="g-key", ai_filter_enabled=False)) is None
    assert ai_filter.resolve_ai_provider(_ai_settings(gemini_api_key="g-key", openai_api_key="o-key")) == "gemini"
    assert ai_filter.resolve_ai_provider(_ai_settings(openai_api_key="o-key")) == "openai"
    assert ai_filter.resolve_ai_provider(_ai_settings(ai_provider="openai", gemini_api_key="g-key", openai_api_key="o-key")) == "openai"


def test_gemini_filter_rejects_course_promo_and_accepts_b2b_lead():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("x-goog-api-key") == "test-gemini-key"
        body = json.loads(request.content.decode("utf-8"))
        user_text = body["contents"][0]["parts"][0]["text"]
        if "Trainocate" in user_text:
            reply = {
                "is_b2b_lead": False,
                "company_name": "Trainocate Vietnam",
                "topic": "Copilot",
                "summary": "",
                "reason": "Bài PR bán khóa học của trung tâm đào tạo",
            }
        else:
            reply = {
                "is_b2b_lead": True,
                "company_name": "Công ty Cổ phần Sản xuất ABC",
                "topic": "Power BI",
                "summary": "Doanh nghiệp đang tìm đối tác đào tạo Power BI cho 50 nhân viên.",
                "reason": "Nhu cầu thuê đơn vị đào tạo B2B rõ ràng",
            }
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": json.dumps(reply, ensure_ascii=False)}]}}]},
        )

    settings = _ai_settings(gemini_api_key="test-gemini-key")

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            rej = await ai_filter.evaluate_lead_with_ai(
                client,
                settings,
                url="https://trainocate.com.vn/copilot",
                title="Trainocate Vietnam đào tạo Microsoft 365 Copilot",
                snippet="Đối tác đào tạo ủy quyền của Microsoft, ưu đãi học phí 60%",
                page_text="Trainocate mở lớp chiêu sinh khóa học Copilot...",
                detected_topic="Copilot",
            )
            acc = await ai_filter.evaluate_lead_with_ai(
                client,
                settings,
                url="https://abc-mfg.vn/thong-bao-dao-tao",
                title="Thông báo tìm đối tác đào tạo Power BI",
                snippet="Công ty ABC tìm đơn vị đào tạo Power BI cho nhân viên",
                page_text="Công ty Cổ phần Sản xuất ABC cần thuê đơn vị đào tạo Power BI...",
                detected_topic="Power BI",
            )
            return rej, acc

    rej, acc = asyncio.run(_run())
    assert rej is not None and rej.is_b2b_lead is False and rej.provider == "gemini"
    assert acc is not None and acc.is_b2b_lead is True
    assert acc.company_name == "Công ty Cổ phần Sản xuất ABC"
    assert "Power BI" in acc.summary


def test_openai_compatible_filter_parses_fenced_json():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("Authorization") == "Bearer test-openai-key"
        content = '```json\n{"is_b2b_lead": true, "company_name": "Ngân hàng XYZ", "topic": "ChatGPT", "summary": "Triển khai đào tạo AI nội bộ cho khối vận hành.", "reason": "B2B internal training"}\n```'
        return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})

    settings = _ai_settings(openai_api_key="test-openai-key", ai_base_url="https://api.groq.com/openai/v1")

    async def _run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await ai_filter.evaluate_lead_with_ai(
                client,
                settings,
                url="https://xyzbank.vn/tin-tuc/ai",
                title="XYZ Bank đào tạo ChatGPT nội bộ",
                snippet="Chương trình đào tạo nhân sự ứng dụng AI",
                page_text="Ngân hàng XYZ tìm đối tác đào tạo ChatGPT cho nhân viên.",
                detected_topic="ChatGPT",
            )

    decision = asyncio.run(_run())
    assert decision is not None
    assert decision.is_b2b_lead is True
    assert decision.company_name == "Ngân hàng XYZ"
    assert decision.provider == "openai"


def test_ai_error_respects_fail_open_setting():
    def error_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, text="Service Unavailable")

    async def _run(fail_open: bool):
        settings = _ai_settings(gemini_api_key="k", ai_fail_open=fail_open)
        async with httpx.AsyncClient(transport=httpx.MockTransport(error_handler)) as client:
            return await ai_filter.evaluate_lead_with_ai(
                client,
                settings,
                url="https://abc.vn/ai",
                title="Đào tạo AI",
                snippet="Tìm đơn vị đào tạo AI",
                page_text="Tìm đơn vị đào tạo AI cho nhân viên",
                detected_topic="AI",
            )

    closed_decision = asyncio.run(_run(fail_open=False))
    open_decision = asyncio.run(_run(fail_open=True))
    assert closed_decision is not None and closed_decision.is_b2b_lead is False
    assert open_decision is not None and open_decision.is_b2b_lead is True


def test_scanner_skips_noise_domains_and_uses_ai_filter(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")

    async def fake_search(*args):
        return [
            {
                "link": "https://www.google.com/search?q=dao+tao",
                "title": "lụm thoi, cám ơn mấy shop",
                "snippet": "tìm đơn vị đào tạo power automate",
            },
            {
                "link": "https://masterlearning.vn/khoa-hoc-power-automate",
                "title": "Đào tạo trực tuyến khóa học Power Automate RPA",
                "snippet": "Master Learning Hub Academy - đối tác đào tạo toàn cầu",
            },
            {
                "link": "https://hoaphat-example.vn/tin-tuc/dao-tao-rpa",
                "title": "Tìm đối tác đào tạo Power Automate cho nhân viên",
                "snippet": "Chúng tôi đang tìm kiếm đối tác đào tạo Power Automate",
            },
        ]

    enriched_urls = []

    async def fake_enrich(client, url):
        enriched_urls.append(url)
        return "Nội dung tìm kiếm đối tác đào tạo Power Automate cho doanh nghiệp", "hr@hoaphat-example.vn"

    async def fake_ai(client, settings, *, url, title, snippet, page_text, detected_topic):
        if "masterlearning" in url:
            return ai_filter.AIFilterDecision(is_b2b_lead=False, reason="Bài bán khóa học", provider="gemini")
        return ai_filter.AIFilterDecision(
            is_b2b_lead=True,
            company_name="Tập đoàn Hòa Phát",
            topic="Power Automate",
            summary="Doanh nghiệp tìm đối tác đào tạo Power Automate cho nhân viên.",
            reason="Nhu cầu B2B thật",
            provider="gemini",
        )

    monkeypatch.setattr(scanner, "search_serper", fake_search)
    monkeypatch.setattr(scanner, "enrich", fake_enrich)
    monkeypatch.setattr(scanner, "evaluate_lead_with_ai", fake_ai)

    settings = _ai_settings(gemini_api_key="dummy-gemini")
    added = asyncio.run(scanner.scan(settings, q))

    assert added == 1
    # google.com must be skipped before enrich
    assert not any("google.com" in u for u in enriched_urls)
    pending = q.pending()
    assert len(pending) == 1
    assert pending[0]["company"] == "Tập đoàn Hòa Phát"
    assert pending[0]["domain"] == "hoaphat-example.vn"
    assert "đối tác đào tạo Power Automate" in pending[0]["quote"]


def test_tuned_telegram_message_hides_score_and_has_clean_layout(tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    settings = SimpleNamespace(
        validate_bot=lambda: None,
        telegram_admin_ids={1},
        telegram_bot_token="dummy",
        telegram_chat_id="-100123",
    )
    bot = TelegramBot(settings, q)

    msg = bot._build_lead_message(
        {
            "id": 35,
            "company": "Công ty ABC",
            "domain": "abc.vn",
            "topic": "Power Automate",
            "score": 81,
            "contact_email": "",
            "title": "Tìm đối tác đào tạo Power Automate",
            "quote": "Doanh nghiệp cần đào tạo Power Automate cho 40 nhân sự.",
            "url": "https://abc.vn/tin-tuc/dao-tao",
        }
    )

    assert "MCNA · LEAD B2B #35" in msg
    assert "Điểm:" not in msg
    assert "/100" not in msg
    assert "<b>Doanh nghiệp:</b> Công ty ABC" in msg
    assert "/setemail 35 email" in msg
    assert "Xem bài viết gốc" in msg
