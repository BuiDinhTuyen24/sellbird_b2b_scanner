"""Comprehensive offline tests for MCNA Telegram admin review bot (Dung's audit)."""

from __future__ import annotations

from copy import deepcopy
from threading import Lock
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from mcna_radar import telegram
from mcna_radar.review_queue import ReviewQueue
from mcna_radar.supabase_store import StoreError
from mcna_radar.telegram import TelegramBot, TelegramFatalError
from mcna_radar.workflow import Workflow


def make_lead(url="https://example.vn/training-1", email="hr@example.vn"):
    return dict(
        url=url,
        company="Cong ty ABC",
        domain="example.vn",
        title="Tim doi tac dao tao Power BI",
        snippet="Chung toi tim don vi dao tao Power BI",
        quote="Tim don vi dao tao Power BI cho nhan vien",
        topic="Power BI",
        score=85,
        email=email,
    )


def make_settings(*, email_dry_run=False, admin_ids=(1001,), chat_id="-100999"):
    return SimpleNamespace(
        validate_bot=lambda: None,
        telegram_admin_ids=set(admin_ids),
        telegram_bot_token="dummy-token",
        telegram_chat_id=chat_id,
        email_dry_run=email_dry_run,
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


def make_callback(
    ident,
    action,
    *,
    user_id=1001,
    chat_id="-100999",
    message_id=555,
    callback_id="cb-1",
):
    return {
        "id": callback_id,
        "from": {"id": user_id},
        "data": f"{action}:{ident}",
        "message": {
            "message_id": message_id,
            "chat": {"id": chat_id},
        },
    }


def make_message(text, *, user_id=1001, chat_id="-100999"):
    return {
        "from": {"id": user_id},
        "chat": {"id": chat_id},
        "text": text,
    }


def recorded_calls(mock_call):
    return [(c.args[0], c.kwargs) for c in mock_call.call_args_list]


# ---------------------------------------------------------------------------
# 1. Admin & configured chat authorization
# ---------------------------------------------------------------------------


def test_non_admin_and_wrong_chat_cannot_approve_or_reject(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead())
    assert q.set_message(ident, 555)

    bot = TelegramBot(make_settings(), q)
    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    # Non-admin tries to approve
    bot.handle_callback(make_callback(ident, "approve", user_id=9999))
    # Admin in wrong chat tries to reject
    bot.handle_callback(make_callback(ident, "reject", user_id=1001, chat_id="-100000"))

    assert q.get(ident)["status"] == "pending"
    calls = recorded_calls(api)
    methods = [m for m, _ in calls]
    assert methods == ["answerCallbackQuery", "answerCallbackQuery"]
    assert all(kw["show_alert"] is True for _, kw in calls)
    assert "không có quyền" in calls[0][1]["text"].lower()
    assert "nhóm quản trị" in calls[1][1]["text"].lower()


def test_non_admin_and_wrong_chat_commands_are_ignored(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead(email=""))

    bot = TelegramBot(make_settings(), q)
    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    bot._handle_message(make_message("/pending", user_id=9999))
    bot._handle_message(make_message(f"/setemail {ident} a@b.vn", user_id=9999))
    bot._handle_message(make_message(f"/setemail {ident} a@b.vn", user_id=1001, chat_id="-100000"))

    api.assert_not_called()
    assert q.get(ident)["contact_email"] == ""


# ---------------------------------------------------------------------------
# 2. Repeated clicks, stale message IDs, and reject vs in-flight approval
# ---------------------------------------------------------------------------


def test_repeated_approve_and_reject_callbacks_only_process_once(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    id_approve = q.add_lead(make_lead("https://example.vn/1"))
    id_reject = q.add_lead(make_lead("https://example.vn/2"))
    assert q.set_message(id_approve, 501)
    assert q.set_message(id_reject, 502)

    settings = make_settings(email_dry_run=True)
    bot = TelegramBot(settings, q)
    store = FakeStore()
    mail = MagicMock()
    monkeypatch.setattr(telegram, "make_workflow", lambda *_: Workflow(q, store, settings, mail))
    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    # Approve clicked 3 times
    cb_app = make_callback(id_approve, "approve", message_id=501)
    bot.handle_callback(cb_app)
    bot.handle_callback(cb_app)
    bot.handle_callback(cb_app)

    assert q.get(id_approve)["status"] == "approved"
    assert len(store.rows) == 1
    mail.assert_not_called()

    edit_calls = [kw for m, kw in recorded_calls(api) if m == "editMessageText"]
    assert len(edit_calls) == 1
    assert edit_calls[0]["reply_markup"] == {"inline_keyboard": []}

    # Reject clicked twice
    api.reset_mock()
    cb_rej = make_callback(id_reject, "reject", message_id=502)
    bot.handle_callback(cb_rej)
    bot.handle_callback(cb_rej)

    assert q.get(id_reject)["status"] == "rejected"
    edit_calls = [kw for m, kw in recorded_calls(api) if m == "editMessageText"]
    assert len(edit_calls) == 1
    assert edit_calls[0]["reply_markup"] == {"inline_keyboard": []}


def test_stale_message_id_and_invalid_callback_data_rejected_without_hiding_buttons(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead())
    assert q.set_message(ident, 555)

    bot = TelegramBot(make_settings(), q)
    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    # Stale message_id (999 != 555)
    bot.handle_callback(make_callback(ident, "approve", message_id=999))
    # Invalid action / non-numeric ID
    bot.handle_callback({"id": "cb-bad", "from": {"id": 1001}, "data": "delete:1", "message": {"message_id": 555, "chat": {"id": "-100999"}}})
    bot.handle_callback({"id": "cb-bad2", "from": {"id": 1001}, "data": "approve:abc", "message": {"message_id": 555, "chat": {"id": "-100999"}}})

    assert q.get(ident)["status"] == "pending"
    methods = [m for m, _ in recorded_calls(api)]
    assert "editMessageText" not in methods
    assert methods == ["answerCallbackQuery", "answerCallbackQuery", "answerCallbackQuery"]


# ---------------------------------------------------------------------------
# 3. Failure paths must NEVER report success or hide buttons wrongly
# ---------------------------------------------------------------------------


def test_supabase_store_error_does_not_report_success_or_hide_buttons(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead())
    assert q.set_message(ident, 555)

    settings = make_settings(email_dry_run=True)
    bot = TelegramBot(settings, q)
    store = FakeStore()
    store.approve = MagicMock(side_effect=StoreError("Supabase 503"))
    monkeypatch.setattr(telegram, "make_workflow", lambda *_: Workflow(q, store, settings))
    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    bot.handle_callback(make_callback(ident, "approve", message_id=555))

    # Lead remains pending (decision='approve' for safe retry), buttons NOT removed
    assert q.get(ident)["status"] == "pending"
    calls = recorded_calls(api)
    assert [m for m, _ in calls] == ["answerCallbackQuery"]
    assert calls[0][1]["show_alert"] is True
    assert "thành công" not in calls[0][1]["text"].lower()

    # Subsequent reject on this reserved lead must also fail cleanly without hiding buttons
    api.reset_mock()
    bot.handle_callback(make_callback(ident, "reject", message_id=555))
    assert q.get(ident)["status"] == "pending"
    calls = recorded_calls(api)
    assert [m for m, _ in calls] == ["answerCallbackQuery"]
    assert calls[0][1]["show_alert"] is True


def test_approve_missing_email_keeps_buttons_visible(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead(email=""))
    assert q.set_message(ident, 555)

    bot = TelegramBot(make_settings(), q)
    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    bot.handle_callback(make_callback(ident, "approve", message_id=555))

    assert q.get(ident)["status"] == "pending"
    calls = recorded_calls(api)
    assert [m for m, _ in calls] == ["answerCallbackQuery"]
    assert calls[0][1]["show_alert"] is True
    assert "/setemail" in calls[0][1]["text"]


@pytest.mark.parametrize("outcome", ["failed", "uncertain"])
def test_email_failed_or_uncertain_never_reports_success_alert(monkeypatch, tmp_path, outcome):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead())
    assert q.set_message(ident, 555)

    settings = make_settings(email_dry_run=False)
    bot = TelegramBot(settings, q)
    fake_workflow = MagicMock()
    fake_workflow.approve.return_value = outcome
    monkeypatch.setattr(telegram, "make_workflow", lambda *_: fake_workflow)
    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    bot.handle_callback(make_callback(ident, "approve", message_id=555))

    calls = recorded_calls(api)
    assert [m for m, _ in calls] == ["answerCallbackQuery", "editMessageText"]
    answer_kw = calls[0][1]
    edit_kw = calls[1][1]
    assert answer_kw["show_alert"] is True
    assert "thành công" not in answer_kw["text"].lower()
    assert "⚠️" in edit_kw["text"]
    assert edit_kw["reply_markup"] == {"inline_keyboard": []}


def test_reject_db_exception_does_not_report_success_or_hide_buttons(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead())
    assert q.set_message(ident, 555)
    q.reject = MagicMock(side_effect=RuntimeError("disk full"))

    bot = TelegramBot(make_settings(), q)
    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    bot.handle_callback(make_callback(ident, "reject", message_id=555))

    calls = recorded_calls(api)
    assert [m for m, _ in calls] == ["answerCallbackQuery"]
    assert calls[0][1]["show_alert"] is True
    assert "lỗi" in calls[0][1]["text"].lower()


def test_expired_answer_callback_still_hides_buttons_after_confirmed_approve(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead())
    assert q.set_message(ident, 555)

    settings = make_settings(email_dry_run=True)
    bot = TelegramBot(settings, q)
    store = FakeStore()
    monkeypatch.setattr(telegram, "make_workflow", lambda *_: Workflow(q, store, settings))

    edit_called = []

    def fake_call(method, **kwargs):
        if method == "answerCallbackQuery":
            raise TelegramFatalError("query is too old")
        if method == "editMessageText":
            edit_called.append(kwargs)
            return True
        return {}

    monkeypatch.setattr(bot, "call", fake_call)

    # Must not raise and MUST still hide inline buttons
    bot.handle_callback(make_callback(ident, "approve", message_id=555))
    assert q.get(ident)["status"] == "approved"
    assert len(edit_called) == 1
    assert edit_called[0]["reply_markup"] == {"inline_keyboard": []}


# ---------------------------------------------------------------------------
# 4. /pending and /setemail commands + send_lead duplicate guard
# ---------------------------------------------------------------------------


def test_pending_command_sends_only_unsent_and_handles_errors(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    id1 = q.add_lead(make_lead("https://example.vn/p1"))
    id2 = q.add_lead(make_lead("https://example.vn/p2"))
    assert q.set_message(id1, 700)  # already sent

    bot = TelegramBot(make_settings(), q)
    sent_messages = []

    def fake_call(method, **kwargs):
        sent_messages.append((method, kwargs))
        if method == "sendMessage":
            return {"message_id": 701}
        return {}

    monkeypatch.setattr(bot, "call", fake_call)

    # send_lead duplicate guard: id1 already has message_id -> False
    assert bot.send_lead(id1) is False

    # /pending sends only id2, then replies summary (sent=1, pending=2)
    bot._handle_message(make_message("/pending"))
    assert q.get(id2)["telegram_message_id"] == 701
    assert len(sent_messages) == 2
    assert "Đã gửi thông báo mới: 1" in sent_messages[1][1]["text"]
    assert "Lead đang chờ duyệt: 2" in sent_messages[1][1]["text"]

    # /pending with error during notify_pending reports error instead of crashing
    sent_messages.clear()
    monkeypatch.setattr(bot, "notify_pending", MagicMock(side_effect=TelegramFatalError("bad gateway")))
    bot._handle_message(make_message("/pending"))
    assert len(sent_messages) == 1
    assert "lỗi" in sent_messages[0][1]["text"].lower()


def test_setemail_command_validates_updates_and_refreshes_review_card(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead(email=""))
    assert q.set_message(ident, 888)

    bot = TelegramBot(make_settings(), q)
    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    # Invalid syntax & invalid email -> syntax message, DB unchanged
    bot._handle_message(make_message(f"/setemail {ident} bad-email"))
    bot._handle_message(make_message("/setemail 0 hr@abc.vn"))
    assert q.get(ident)["contact_email"] == ""
    assert all("Cú pháp:" in kw["text"] for _, kw in recorded_calls(api))

    # Valid /setemail -> updates DB, refreshes Telegram card keeping buttons, confirms
    api.reset_mock()
    bot._handle_message(make_message(f"/setemail {ident} contact@abc.vn"))
    assert q.get(ident)["contact_email"] == "contact@abc.vn"

    calls = recorded_calls(api)
    assert [m for m, _ in calls] == ["editMessageText", "sendMessage"]
    assert "contact@abc.vn" in calls[0][1]["text"]
    assert calls[0][1]["message_id"] == 888
    assert len(calls[0][1]["reply_markup"]["inline_keyboard"][0]) == 2
    assert f"Đã cập nhật email cho Lead #{ident}" in calls[1][1]["text"]

    # After reject, /setemail reports no longer pending
    assert q.reject(ident)
    api.reset_mock()
    bot._handle_message(make_message(f"/setemail {ident} other@abc.vn"))
    calls = recorded_calls(api)
    assert [m for m, _ in calls] == ["sendMessage"]
    assert "không còn chờ cập nhật" in calls[0][1]["text"].lower()


def test_setemail_then_approve_full_flow_and_refresh_error_tolerance(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead(email=""))
    assert q.set_message(ident, 901)

    settings = make_settings(email_dry_run=True)
    bot = TelegramBot(settings, q)
    store = FakeStore()
    monkeypatch.setattr(telegram, "make_workflow", lambda *_: Workflow(q, store, settings))

    calls = []

    def fake_call(method, **kwargs):
        calls.append((method, kwargs))
        # Simulate Telegram returning "message is not modified" during /setemail refresh
        if method == "editMessageText" and kwargs.get("reply_markup", {}).get("inline_keyboard"):
            raise TelegramFatalError("message is not modified")
        return True

    monkeypatch.setattr(bot, "call", fake_call)

    # 1. Approve before setting email -> blocked, buttons NOT hidden
    bot.handle_callback(make_callback(ident, "approve", message_id=901))
    assert q.get(ident)["status"] == "pending"
    assert [m for m, _ in calls] == ["answerCallbackQuery"]

    # 2. /setemail succeeds even if card refresh fails with TelegramFatalError
    calls.clear()
    bot._handle_message(make_message(f"/setemail {ident} hr@company.vn"))
    assert q.get(ident)["contact_email"] == "hr@company.vn"
    assert [m for m, _ in calls] == ["editMessageText", "sendMessage"]
    assert f"Đã cập nhật email cho Lead #{ident}" in calls[1][1]["text"]

    # 3. Approve now succeeds in dry-run, saves to Supabase, and hides buttons
    calls.clear()
    bot.handle_callback(make_callback(ident, "approve", message_id=901))
    assert q.get(ident)["status"] == "approved"
    assert len(store.rows) == 1
    assert [m for m, _ in calls] == ["answerCallbackQuery", "editMessageText"]
    assert calls[1][1]["reply_markup"] == {"inline_keyboard": []}


def test_setemail_db_exception_never_reports_success(monkeypatch, tmp_path):
    q = ReviewQueue(tmp_path / "queue.db")
    ident = q.add_lead(make_lead(email=""))
    q.set_email = MagicMock(side_effect=RuntimeError("sqlite locked"))

    bot = TelegramBot(make_settings(), q)
    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    bot._handle_message(make_message(f"/setemail {ident} hr@company.vn"))
    calls = recorded_calls(api)
    assert [m for m, _ in calls] == ["sendMessage"]
    assert "lỗi" in calls[0][1]["text"].lower()
    assert "đã cập nhật" not in calls[0][1]["text"].lower()

