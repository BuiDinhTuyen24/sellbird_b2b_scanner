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
    assert edit_calls[0]["reply_markup"] == bot._email_keyboard(id_approve)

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

    settings = make_settings(email_dry_run=True)
    bot = TelegramBot(settings, q)
    store = FakeStore()
    mail = MagicMock()

    monkeypatch.setattr(
        telegram,
        "make_workflow",
        lambda *_: Workflow(q, store, settings, mail),
    )

    api = MagicMock()
    monkeypatch.setattr(bot, "call", api)

    bot.handle_callback(make_callback(ident, "approve", message_id=555))

    assert q.get(ident)["status"] == "approved"
    assert len(store.rows) == 1
    mail.assert_not_called()

    edit_calls = [
        kw for method, kw in recorded_calls(api)
        if method == "editMessageText"
    ]
    assert len(edit_calls) == 1
    assert edit_calls[0]["reply_markup"] == bot._email_keyboard(ident)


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
    mail = MagicMock()
    monkeypatch.setattr(
        telegram,
        "make_workflow",
        lambda *_: Workflow(q, store, settings, mail),
    )

    calls = []

    def fake_call(method, **kwargs):
        calls.append((method, kwargs))
        # Giả lập Telegram báo message is not modified khi refresh thẻ.
        if method == "editMessageText" and kwargs.get("reply_markup", {}).get("inline_keyboard"):
            raise TelegramFatalError("message is not modified")
        return True

    monkeypatch.setattr(bot, "call", fake_call)

    # 1. /setemail cập nhật DB dù Telegram refresh thẻ thất bại.
    bot._handle_message(make_message(f"/setemail {ident} hr@company.vn"))
    assert q.get(ident)["contact_email"] == "hr@company.vn"
    assert [m for m, _ in calls] == ["editMessageText", "sendMessage"]
    assert f"Đã cập nhật email cho Lead #{ident}" in calls[1][1]["text"]

    # 2. Duyệt thành công, lưu Supabase và hiện nút Gửi email.
    calls.clear()
    bot.handle_callback(make_callback(ident, "approve", message_id=901))

    assert q.get(ident)["status"] == "approved"
    assert len(store.rows) == 1
    mail.assert_not_called()

    edit_calls = [
        kwargs for method, kwargs in calls
        if method == "editMessageText"
    ]
    assert len(edit_calls) == 1
    assert edit_calls[0]["reply_markup"] == bot._email_keyboard(ident)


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

