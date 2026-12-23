
"""Offline tests for the URL review and Supabase coordination workflow."""

import asyncio
import json
import smtplib
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from threading import Barrier, Lock
from types import SimpleNamespace
from unittest.mock import MagicMock

import httpx
import pytest

from mcna_radar import emailer, scanner, telegram
from mcna_radar.db import Database
from mcna_radar.review_queue import ReviewQueue
from mcna_radar.supabase_store import SupabaseStore, StoreError
from mcna_radar.workflow import Workflow


def lead(url="https://example.vn/a"):
    return dict(
        url=url,
        company="Example",
        domain="example.vn",
        title="Training",
        snippet="snippet",
        quote="quote",
        topic="ChatGPT",
        score=80,
        email="hr@example.vn",
    )


class FakeStore:
    def __init__(self):
        self.rows = {}
        self.lock = Lock()

    def get(self, url):
        with self.lock:
            row = self.rows.get(url)
            return deepcopy(row) if row else None

    def approve(self, lead):
        with self.lock:
            return self.rows.setdefault(
                lead["url"],
                dict(lead, id=len(self.rows) + 1, email_status="pending"),
            )

    def claim(self, url, retry=False):
        with self.lock:
            row = self.rows.get(url)

            if not row or not (
                row["email_status"] == "pending"
                or (retry and row["email_status"] == "failed")
            ):
                return None

            row["email_status"] = "sending"
            return deepcopy(row)

    def finish(self, url, status):
        with self.lock:
            self.rows[url]["email_status"] = status
            return True


def telegram_settings():
    return SimpleNamespace(
        validate_bot=lambda: None,
        telegram_admin_ids={1},
        telegram_bot_token="dummy",
        telegram_chat_id="-100123456789",
    )


def prepare_telegram_callback(queue, ident, action):
    message_id = 123

    assert queue.set_message(ident, message_id)

    return {
        "id": "callback-1",
        "from": {"id": 1},
        "data": f"{action}:{ident}",
        "message": {
            "message_id": message_id,
            "chat": {"id": "-100123456789"},
        },
    }


def test_url_unique_and_company_can_have_multiple_opportunities(tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")

    first = q.add_lead(lead())
    assert first

    assert q.add_lead(
        lead("https://EXAMPLE.vn/a?utm_source=test#part")
    ) is None

    assert q.reject(first)

    second = q.add_lead(lead("https://example.vn/b"))

    assert second
    assert [r["id"] for r in q.pending()] == [second]


def test_rejected_marker_survives_restart_without_payload(tmp_path):
    path = tmp_path / "queue.db"

    q = ReviewQueue(path)
    ident = q.add_lead(lead())

    assert q.reject(ident)

    restarted = ReviewQueue(path)

    assert restarted.seen("https://example.vn/a")
    assert restarted.add_lead(lead()) is None
    assert restarted.pending() == []

    with restarted.connection() as c:
        row = c.execute(
            "SELECT * FROM radar_reviews"
        ).fetchone()

        assert row["status"] == "rejected"
        assert row["payload"] is None


def test_repeated_approval_only_sends_once(tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(lead())

    store = FakeStore()
    mail = MagicMock()
    flow = Workflow(q, store, None, mail)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(flow.approve, [ident] * 4))

    assert results.count("approved") == 1
    assert (
        results.count("not_pending")
        + results.count("approval_in_progress")
    ) == 3
    assert len(store.rows) == 1
    mail.assert_not_called()
    assert q.get(ident)["status"] == "approved"
    assert store.rows[lead()["url"]]["email_status"] == "pending"


def test_pilot_dry_run_persists_approval_without_email(tmp_path):
    queue = ReviewQueue(tmp_path / "queue.db")
    ident = queue.add_lead(lead())
    store = FakeStore()
    mailer = MagicMock()
    flow = Workflow(queue, store, SimpleNamespace(email_dry_run=True), mailer)

    assert flow.approve(ident) == "approved_dry_run"
    assert flow.approve(ident) == "not_pending"
    assert queue.get(ident)["status"] == "approved"
    assert len(store.rows) == 1
    assert next(iter(store.rows.values()))["email_status"] == "pending"
    mailer.assert_not_called()


def test_smtp_refusal_keeps_lead_and_explicit_retry(tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(lead())

    store = FakeStore()
    mail = MagicMock(
        side_effect=[
            smtplib.SMTPDataError(450, b"refused"),
            None,
        ]
    )

    flow = Workflow(q, store, None, mail)

    # Approve chỉ lưu Lead, không gửi email.
    assert flow.approve(ident) == "approved"
    assert q.get(ident)["status"] == "approved"
    mail.assert_not_called()

    # Gửi email riêng: lần đầu thất bại.
    assert flow.deliver(lead()["url"]) == "failed"
    assert store.rows[lead()["url"]]["email_status"] == "failed"

    # Retry tường minh mới gửi lại.
    assert flow.retry(ident) == "sent"
    assert flow.retry(ident) == "not_retryable"
    assert mail.call_count == 2


def test_uncertain_delivery_never_retries_automatically(tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(lead())

    store = FakeStore()
    mail = MagicMock(side_effect=TimeoutError())
    flow = Workflow(q, store, None, mail)

    assert flow.approve(ident) == "approved"
    assert flow.deliver(lead()["url"]) == "uncertain"
    assert flow.retry(ident) == "not_retryable"

    mail.assert_called_once()


def test_lost_approval_response_requires_reconciliation(tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(lead())

    store = FakeStore()
    original = store.approve

    def lost(payload):
        original(payload)
        raise StoreError("timeout")

    store.approve = lost

    mail = MagicMock()
    flow = Workflow(q, store, None, mail)

    with pytest.raises(StoreError):
        flow.approve(ident)

    assert not q.reject(ident)

    store.approve = original

    assert flow.approve(ident) == "approval_in_progress"
    assert len(store.rows) == 1

    mail.assert_not_called()


def test_finish_failure_does_not_resend(tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(lead())

    store = FakeStore()
    store.finish = MagicMock(side_effect=StoreError("timeout"))

    mail = MagicMock()
    flow = Workflow(q, store, None, mail)

    assert flow.approve(ident) == "approved"

    with pytest.raises(StoreError):
        flow.deliver(lead()["url"])

    assert flow.retry(ident) == "not_retryable"
    mail.assert_called_once()


def test_supabase_rpc_uses_mock_transport():
    calls = []

    def respond(request):
        calls.append(
            (request.url.path, json.loads(request.content))
        )

        assert request.headers["apikey"] == "dummy-key"

        if request.url.path.endswith("/mcna_finish"):
            return httpx.Response(200, json=True)

        return httpx.Response(200, json={"id": 1})

    settings = SimpleNamespace(
        supabase_url="https://example.invalid",
        supabase_service_role_key="dummy-key",
    )

    store = SupabaseStore(
        settings,
        httpx.MockTransport(respond),
    )

    assert store.approve(
        {"url": "https://example.vn/a"}
    )["id"] == 1

    store.claim(
        "https://example.vn/a",
        retry=True,
    )

    store.finish(
        "https://example.vn/a",
        "sent",
    )

    assert [c[0] for c in calls] == [
        "/rest/v1/rpc/mcna_approve",
        "/rest/v1/rpc/mcna_claim",
        "/rest/v1/rpc/mcna_finish",
    ]

    assert calls[1][1]["p_retry"] is True


def test_scan_skips_rejected_before_fetch(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")

    ident = q.add_lead(lead())
    q.reject(ident)

    async def search(*args):
        return [
            {
                "link": "https://example.vn/a",
                "title": "Training",
                "snippet": "Đào tạo ChatGPT",
            }
        ]

    async def enrich(*args):
        raise AssertionError(
            "Rejected URL should be skipped"
        )

    monkeypatch.setattr(scanner, "search_serper", search)
    monkeypatch.setattr(scanner, "enrich", enrich)

    settings = SimpleNamespace(
        validate_scan=lambda: None,
        topics=("ChatGPT",),
        serper_api_key="dummy",
        search_country="vn",
        search_language="vi",
        max_results_per_query=1,
    )

    assert asyncio.run(scanner.scan(settings, q)) == 0


def test_smtp_attachment_mock(monkeypatch, tmp_path):
    pdf = tmp_path / "portfolio.pdf"
    pdf.write_bytes(b"%PDF-test")

    settings = SimpleNamespace(
        validate_email=lambda: None,
        email_subject="MCNA",
        smtp_from_name="MCNA",
        smtp_from="sender@example.vn",
        email_body="Hello {company} {topic}",
        portfolio_path=pdf,
        smtp_host="localhost",
        smtp_port=587,
        smtp_username="user",
        smtp_password="dummy",
    )

    smtp = MagicMock()

    smtp.return_value.__enter__.return_value.send_message.return_value = {}

    monkeypatch.setattr(
        emailer.smtplib,
        "SMTP",
        smtp,
    )

    emailer.send_portfolio(
        settings,
        dict(lead(), contact_email="hr@example.vn"),
    )

    msg = (
        smtp.return_value.__enter__.return_value
        .send_message.call_args.args[0]
    )

    assert next(
        msg.iter_attachments()
    ).get_filename() == "portfolio.pdf"


def test_telegram_reject_does_not_use_supabase(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(lead())

    settings = telegram_settings()
    bot = telegram.TelegramBot(settings, q)

    monkeypatch.setattr(
        bot,
        "call",
        MagicMock(),
    )

    callback = prepare_telegram_callback(
        q,
        ident,
        "reject",
    )

    bot.handle_callback(callback)

    assert q.get(ident)["status"] == "rejected"


def test_same_company_and_email_can_approve_separate_urls(tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")

    ids = [
        q.add_lead(lead("https://example.vn/a")),
        q.add_lead(lead("https://example.vn/b")),
    ]

    store = FakeStore()
    mail = MagicMock()
    flow = Workflow(q, store, None, mail)

    assert [flow.approve(ident) for ident in ids] == [
        "approved",
        "approved",
    ]

    assert len(store.rows) == 2
    mail.assert_not_called()

    assert flow.deliver("https://example.vn/a") == "sent"
    assert flow.deliver("https://example.vn/b") == "sent"
    assert mail.call_count == 2


def test_legacy_rejection_is_imported_and_content_cleared(tmp_path):
    path = tmp_path / "queue.db"

    old = Database(path)
    ident = old.add_lead(lead())
    old.reject(ident)

    q = ReviewQueue(path)

    assert q.get(ident)["status"] == "rejected"
    assert q.add_lead(lead()) is None

    with q.connection() as c:
        assert c.execute(
            "SELECT payload FROM radar_reviews"
        ).fetchone()[0] is None

        assert c.execute(
            "SELECT title FROM leads WHERE id=?",
            (ident,),
        ).fetchone()[0] == ""


def test_telegram_approval_uses_workflow(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(lead())

    settings = telegram_settings()
    settings.email_dry_run = True

    bot = telegram.TelegramBot(settings, q)
    store = FakeStore()
    mail = MagicMock()

    monkeypatch.setattr(
        telegram,
        "make_workflow",
        lambda *_: Workflow(q, store, settings, mail),
    )
    monkeypatch.setattr(bot, "call", MagicMock())

    callback = prepare_telegram_callback(q, ident, "approve")

    bot.handle_callback(callback)
    bot.handle_callback(callback)

    assert q.get(ident)["status"] == "approved"
    assert len(store.rows) == 1
    mail.assert_not_called()


def test_unconfirmed_save_keeps_pending_evidence(tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(lead())

    store = FakeStore()
    mail = MagicMock()

    store.approve = MagicMock(return_value=None)

    with pytest.raises(StoreError):
        Workflow(
            q,
            store,
            None,
            mail,
        ).approve(ident)

    assert q.get(ident)["status"] == "pending"
    assert q.get(ident)["quote"] == "quote"

    mail.assert_not_called()


def test_telegram_blocks_repeat_after_lost_supabase_response(monkeypatch, tmp_path):
    queue = ReviewQueue(tmp_path / "queue.db")
    ident = queue.add_lead(lead("https://example.vn/a?utm_source=test#part"))
    settings = telegram_settings()
    settings.email_dry_run = True
    settings.supabase_url = "https://example.supabase.co"
    settings.supabase_service_role_key = "fake-test-key"
    rows = {}
    requests = []

    def rpc(request):
        assert request.url.path == "/rest/v1/rpc/mcna_approve"
        payload = json.loads(request.content)["p_lead"]
        assert payload["url"] == "https://example.vn/a"
        requests.append(payload)
        row = rows.setdefault(payload["url"], {**payload, "id": 101, "email_status": "pending"})
        if len(requests) == 1:
            raise httpx.ReadTimeout("Simulated lost reply after commit", request=request)
        return httpx.Response(200, json=row)

    store = SupabaseStore(settings, transport=httpx.MockTransport(rpc))
    mailer = MagicMock()
    workflow = Workflow(queue, store, settings, mailer)
    monkeypatch.setattr(telegram, "make_workflow", lambda *_: workflow)
    bot = telegram.TelegramBot(settings, queue)
    monkeypatch.setattr(bot, "call", MagicMock())
    callback = prepare_telegram_callback(queue, ident, "approve")

    bot.handle_callback(callback)
    assert queue.get(ident)["status"] == "pending"
    assert queue.get(ident)["quote"] == "quote"
    assert not any(call.args[0] == "editMessageText" for call in bot.call.call_args_list)
    assert any(call.kwargs.get("show_alert") for call in bot.call.call_args_list)

    bot.call.reset_mock()
    bot.handle_callback({**callback, "id": "callback-retry"})
    edits = [call for call in bot.call.call_args_list if call.args[0] == "editMessageText"]
    assert not edits
    assert queue.get(ident)["status"] == "pending"
    assert len(rows) == 1
    assert len(requests) == 1
    assert any(call.kwargs.get("show_alert") for call in bot.call.call_args_list)

    mailer.assert_not_called()
