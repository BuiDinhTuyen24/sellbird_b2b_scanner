
"""Telegram admin review bot for MCNA B2B Training Radar."""
from __future__ import annotations

import html
import time
from unittest import result
from urllib.parse import urlsplit

import httpx

from .supabase_store import StoreError
from .workflow import make_workflow


class TelegramError(RuntimeError):
    """Base Telegram API error."""


class TelegramRetryableError(TelegramError):
    """A temporary Telegram API error."""


class TelegramFatalError(TelegramError):
    """A non-retryable Telegram API error."""


class TelegramDeliveryUncertainError(TelegramFatalError):
    """A send operation may have succeeded without confirmation."""


class TelegramBot:
    MESSAGE_LIMIT = 3900

    def __init__(self, settings, db):
        settings.validate_bot()

        self.s = settings
        self.db = db

        self.base = (
            "https://api.telegram.org/bot"
            f"{settings.telegram_bot_token}"
        )

        self.admin_ids = {
            int(user_id)
            for user_id in settings.telegram_admin_ids
        }

        self.chat_id = str(settings.telegram_chat_id)

    # ---------------------------------------------------------
    # Telegram API
    # ---------------------------------------------------------

 
    def call(self, method, **data):
        """Call Telegram API and preserve safe diagnostic details."""
        try:
            with httpx.Client(timeout=35) as client:
                response = client.post(
                    f"{self.base}/{method}",
                    json=data,
                )

                try:
                    payload = response.json()
                except ValueError:
                    payload = {}

                if response.status_code == 429:
                    raise TelegramRetryableError(
                        f"Telegram rate limit: {method}"
                    )

                if response.status_code >= 500:
                    raise TelegramRetryableError(
                        f"Telegram server error: {method}"
                    )

                if response.status_code >= 400:
                    description = (
                        payload.get("description", "Không có mô tả")
                        if isinstance(payload, dict)
                        else "Phản hồi không hợp lệ"
                    )
                    raise TelegramFatalError(
                        f"Telegram HTTP {response.status_code}: "
                        f"{method}: {description}"
                    )

        except TelegramError:
            raise
        except httpx.TransportError:
            raise TelegramRetryableError(
                f"Lỗi kết nối Telegram: {method}"
            ) from None
        except httpx.HTTPError:
            raise TelegramRetryableError(
                f"Lỗi HTTP Telegram: {method}"
            ) from None

        if not isinstance(payload, dict):
            raise TelegramFatalError(
                f"Telegram trả về JSON không hợp lệ: {method}"
            )

        if not payload.get("ok"):
            error_code = payload.get("error_code")
            description = payload.get(
                "description", "Không có mô tả"
            )

            if error_code == 429 or (
                isinstance(error_code, int) and error_code >= 500
            ):
                raise TelegramRetryableError(
                    f"Telegram {error_code}: {method}: {description}"
                )

            raise TelegramFatalError(
                f"Telegram {error_code}: {method}: {description}"
            )

        return payload.get("result")


    # ---------------------------------------------------------
    # Validation
    # ---------------------------------------------------------

    @staticmethod
    def _escape(value, limit=500):
        return html.escape(
            str(value or "")[:limit],
            quote=True,
        )

    @staticmethod
    def _valid_url(value):
        if not isinstance(value, str) or not value.strip():
            return False

        try:
            parsed = urlsplit(value.strip())

            return (
                parsed.scheme.lower() in ("http", "https")
                and bool(parsed.hostname)
                and parsed.username is None
                and parsed.password is None
                and parsed.port != 0
            )
        except ValueError:
            return False

    @staticmethod
    def _valid_email(email):
        if not isinstance(email, str) or len(email) > 254:
            return False

        email = email.strip()

        if (
            not email
            or any(char.isspace() for char in email)
            or email.count("@") != 1
        ):
            return False

        local, domain = email.rsplit("@", 1)

        if (
            not local
            or not domain
            or len(local) > 64
            or domain.startswith(".")
            or domain.endswith(".")
            or "." not in domain
        ):
            return False

        if any(
            not label
            or label.startswith("-")
            or label.endswith("-")
            for label in domain.split(".")
        ):
            return False

        return True

    def _is_admin(self, user_id):
        try:
            return int(user_id) in self.admin_ids
        except (TypeError, ValueError):
            return False

    def _is_configured_chat(self, chat):
        if not isinstance(chat, dict):
            return False

        return str(chat.get("id", "")) == self.chat_id

    # ---------------------------------------------------------
    # Build review message
    # ---------------------------------------------------------

    def _build_lead_message(self, lead):
        company = self._escape(lead.get("company"), 180)
        domain = self._escape(lead.get("domain"), 200)
        topic = self._escape(lead.get("topic"), 120)

        email = self._escape(
            lead.get("contact_email")
            or "Chưa tìm thấy – cần bổ sung thủ công",
            254,
        )

        title = self._escape(lead.get("title"), 350)

        quote = self._escape(
            lead.get("quote") or lead.get("snippet"),
            650,
        )

        raw_url = str(lead.get("url") or "").strip()

        try:
            score = max(
                0,
                min(100, int(lead.get("score") or 0)),
            )
        except (TypeError, ValueError):
            score = 0

        lines = [
            "🟡 <b>MCNA – LEAD MỚI</b>",
            "",
            f"<b>Doanh nghiệp:</b> {company}",
            f"<b>Website:</b> {domain}",
            f"<b>Nhu cầu:</b> {topic}",
            f"<b>Điểm:</b> {score}/100",
            f"<b>Email tìm thấy:</b> {email}",
            "",
            f"<b>Bài viết:</b> {title}",
            f"<b>Trích dẫn:</b> {quote}",
            "",
        ]

        if self._valid_url(raw_url):
            safe_url = self._escape(raw_url, 1000)
            lines.append(
                f'<a href="{safe_url}">Mở bài viết gốc</a>'
            )
        else:
            lines.append("Không có URL bài viết hợp lệ.")

        lines.extend([
            "",
            f"<b>ID:</b> {int(lead['id'])}",
        ])

        message = "\n".join(lines)

        if len(message) > self.MESSAGE_LIMIT:
            raise TelegramFatalError(
                "Nội dung Lead vượt giới hạn Telegram."
            )

        return message

    # ---------------------------------------------------------
    # Send pending review messages
    # ---------------------------------------------------------

    @staticmethod
    def _review_keyboard(lead_id):
        return {
            "inline_keyboard": [
                [
                    {
                        "text": "✅ Duyệt",
                        "callback_data": f"approve:{lead_id}",
                    },
                    {
                        "text": "❌ Từ chối",
                        "callback_data": f"reject:{lead_id}",
                    },
                ]
            ],
        }
    @staticmethod
    def _email_keyboard(lead_id):
        return {
            "inline_keyboard": [
                [
                    {
                        "text": "📧 Gửi email",
                        "callback_data": f"send_email:{lead_id}",
                    }
                ]
            ]
        }
    def send_lead(self, lead_id):
        lead = self.db.get(lead_id)

        if (
            not lead
            or lead.get("status") != "pending"
            or lead.get("telegram_message_id") is not None
        ):
            return False

        text = self._build_lead_message(lead)
        keyboard = self._review_keyboard(lead_id)

        try:
            result = self.call(
                "sendMessage",
                chat_id=self.chat_id,
                text=text,
                parse_mode="HTML",
                reply_markup=keyboard,
                disable_web_page_preview=True,
            )

        except TelegramRetryableError:
            raise TelegramDeliveryUncertainError(
                "Chưa xác định được Telegram đã nhận tin nhắn hay chưa. "
                "Cần đối soát trước khi gửi lại."
            ) from None

        if (
            not isinstance(result, dict)
            or not isinstance(result.get("message_id"), int)
        ):
            raise TelegramDeliveryUncertainError(
                "Telegram có thể đã gửi tin nhưng không xác nhận message_id."
            )

        saved = self.db.set_message(
            lead_id,
            result["message_id"],
        )

        if not saved:
            raise TelegramDeliveryUncertainError(
                "Telegram đã gửi tin nhưng SQLite không lưu được "
                "message_id. Cần đối soát."
            )

        return True

    def notify_pending(self):
        """Notify pending Leads without a saved Telegram message ID."""
        sent = 0

        for lead in self.db.pending():
            if lead.get("telegram_message_id") is not None:
                continue

            if self.send_lead(lead["id"]):
                sent += 1

        return sent

    # ---------------------------------------------------------
    # Callback helpers
    # ---------------------------------------------------------

    def _answer(self, callback_id, text, show_alert=False):
        if not callback_id:
            return False

        try:
            self.call(
                "answerCallbackQuery",
                callback_query_id=callback_id,
                text=str(text)[:200],
                show_alert=show_alert,
            )
            return True
        except TelegramError as exc:
            print(
                f"[TELEGRAM ANSWER ERROR] "
                f"{type(exc).__name__}: {exc}",
                flush=True,
            )
            return False

    def _mark_processed(self, callback, text, keyboard=None):
        """Edit the review message and remove its inline buttons."""
        message = callback.get("message") or {}
        chat = message.get("chat") or {}
        message_id = message.get("message_id")

        if (
            not message_id
            or not self._is_configured_chat(chat)
        ):
            return False

        try:
            self.call(
                "editMessageText",
                chat_id=chat["id"],
                message_id=message_id,
                text=text,
                parse_mode="HTML",
                disable_web_page_preview=True,
                reply_markup=keyboard or {"inline_keyboard": []},
            )
            return True

        except TelegramError as exc:
            print(
                f"[TELEGRAM EDIT ERROR] "
                f"{type(exc).__name__}: {exc}",
                flush=True,
            )
            return False

    def _get_valid_callback_lead(self, lead_id, message, action):
        """Verify callback belongs to the stored Telegram message."""
        if not isinstance(message, dict):
            return None

        lead = self.db.get(lead_id)

        if not lead:
            return None

        expected_status = (
            "approved" if action == "send_email" else "pending"
        )

        if lead.get("status") != expected_status:
            return None

        stored_message_id = lead.get("telegram_message_id")
        callback_message_id = message.get("message_id")

        if (
            stored_message_id is None
            or callback_message_id is None
            or str(stored_message_id) != str(callback_message_id)
        ):
            return None

        return lead

    # ---------------------------------------------------------
    # Approve / reject callbacks
    # ---------------------------------------------------------

    def handle_callback(self, callback):
        if not isinstance(callback, dict):
            return

        callback_id = callback.get("id")
        user_id = (callback.get("from") or {}).get("id")
        data = callback.get("data", "")

        message = callback.get("message") or {}
        chat = message.get("chat") or {}

        if not self._is_admin(user_id):
            self._answer(
                callback_id,
                "Bạn không có quyền duyệt Lead.",
                show_alert=True,
            )
            return

        if not self._is_configured_chat(chat):
            self._answer(
                callback_id,
                "Thao tác không thuộc nhóm quản trị đã cấu hình.",
                show_alert=True,
            )
            return

        if not isinstance(data, str):
            self._answer(
                callback_id,
                "Dữ liệu thao tác không hợp lệ.",
                show_alert=True,
            )
            return

        action, separator, raw_id = data.partition(":")

        if (
            not separator
            or action not in ("approve", "reject", "send_email")
            or not raw_id.isdigit()
            or len(raw_id) > 18
        ):
            self._answer(
                callback_id,
                "Thao tác không hợp lệ.",
                show_alert=True,
            )
            return

        lead_id = int(raw_id)

        if lead_id <= 0:
            self._answer(
                callback_id,
                "Lead ID không hợp lệ.",
                show_alert=True,
            )
            return

        lead = self._get_valid_callback_lead(
            lead_id,
            message,
            action
        )

        if not lead:
            self._answer(
                callback_id,
                "Thông báo không hợp lệ, đã cũ hoặc Lead đã được xử lý.",
                show_alert=True,
            )
            return

        # -----------------------------------------------------
        # Reject
        # -----------------------------------------------------

        if action == "reject":
            try:
                changed = self.db.reject(lead_id)
            except Exception as exc:
                print(
                    f"[REJECT ERROR] Lead #{lead_id}: "
                    f"{type(exc).__name__}: {exc}",
                    flush=True,
                )
                self._answer(
                    callback_id,
                    "Lỗi xử lý Reject. Chưa thay đổi trạng thái Lead.",
                    show_alert=True,
                )
                return

            if not changed:
                self._answer(
                    callback_id,
                    "Lead đang chờ đối soát, đã được xử lý hoặc không tồn tại.",
                    show_alert=True,
                )
                return

            self._answer(
                callback_id,
                "Đã từ chối Lead.",
                show_alert=False,
            )

            self._mark_processed(
                callback,
                "❌ <b>ĐÃ TỪ CHỐI LEAD</b>\n\n"
                "Lead này đã được đánh dấu từ chối.",
            )
            return

        # -----------------------------------------------------
        # Approve
        # -----------------------------------------------------
        # -----------------------------------------------------
        # Send email
        # -----------------------------------------------------

        if action == "send_email":
            try:
                result = make_workflow(
                    self.db,
                    self.s,
                ).deliver(lead.get("url"))

            except StoreError as exc:
                print(
                    f"[EMAIL STORE ERROR] Lead #{lead_id}: {exc}",
                    flush=True,
                )
                self._answer(
                    callback_id,
                    "Chưa xác nhận được trạng thái gửi email. Cần đối soát.",
                    show_alert=True,
                )
                return

            except Exception as exc:
                print(
                    f"[EMAIL ERROR] Lead #{lead_id}: "
                    f"{type(exc).__name__}: {exc}",
                    flush=True,
                )
                self._answer(
                    callback_id,
                    "Lỗi gửi email. Kiểm tra log terminal.",
                    show_alert=True,
                )
                return

            email_messages = {
                "sent": "Đã gửi email thành công.",
                "failed": "Gửi email thất bại.",
                "uncertain": "Chưa xác định được email đã gửi hay chưa. Cần đối soát.",
                "email_required": "Không có email — hãy liên hệ trực tiếp với doanh nghiệp.",
                "dry_run": "Chế độ thử nghiệm: chưa gửi email.",
                "already_claimed": "Email đã được xử lý hoặc đang gửi.",
                "not_approved": "Lead chưa được duyệt trên Supabase.",
            }

            self._answer(
                callback_id,
                email_messages.get(
                    result,
                    f"Chưa hoàn tất gửi email: {result}",
                ),
                show_alert=(result != "sent"),
            )

            if result == "sent":
                self._mark_processed(
                    callback,
                    "📧 <b>ĐÃ GỬI EMAIL</b>\n\n"
                    "Email liên hệ đã được gửi thành công.",
                )

            return
        try:
            result = make_workflow(
                self.db,
                self.s,
            ).approve(lead_id)

        except StoreError as exc:
            print(
                f"[APPROVE STORE ERROR] Lead #{lead_id}: {exc}",
                flush=True,
            )
            self._answer(
                callback_id,
                "Chưa xác nhận được trạng thái Supabase. "
                "Kiểm tra log trước khi thử lại.",
                show_alert=True,
            )
            return

        except Exception as exc:
            print(
                f"[APPROVE ERROR] Lead #{lead_id}: "
                f"{type(exc).__name__}: {exc}",
                flush=True,
            )
            self._answer(
                callback_id,
                "Lỗi xử lý Approve. Kiểm tra log terminal.",
                show_alert=True,
            )
            return

        processed_outcomes = {
            "approved_dry_run": (
                "Đã duyệt và lưu Supabase (chế độ thử nghiệm).",
                False,
                "✅ <b>ĐÃ DUYỆT LEAD</b>\n\n"
                "Lead đã được lưu vào Supabase.\n"
                "Chọn Gửi email nếu muốn liên hệ.",
            ),
            "sent": (
                "Đã duyệt Lead.",
                False,
                "✅ <b>ĐÃ DUYỆT LEAD</b>\n\n"
                "Lead đã được lưu vào Supabase.",
            ),
            "failed": (
                "Đã duyệt Lead.",
                False,
                "✅ <b>ĐÃ DUYỆT LEAD</b>\n\n"
                "Lead đã được lưu vào Supabase.",
            ),
            "uncertain": (
                "Đã duyệt Lead.",
                False,
                "✅ <b>ĐÃ DUYỆT LEAD</b>\n\n"
                "Lead đã được lưu vào Supabase.",
            ),
            "approved": (
                "Đã duyệt và lưu Lead vào Supabase.",
                False,
                "✅ <b>ĐÃ DUYỆT LEAD</b>\n\n"
                "Lead đã được lưu vào Supabase.\n"
                "Nhấn Gửi email nếu muốn liên hệ.",
            ),
        }

        if result in processed_outcomes:
            answer_text, show_alert, processed_text = processed_outcomes[result]
            self._answer(
                callback_id,
                answer_text,
                show_alert=show_alert,
            )
            self._mark_processed(
                callback,
                processed_text,
                keyboard=(
                    self._email_keyboard(lead_id)
                    if result in ("approved", "approved_dry_run")
                    else None
                ),
            )
            return

        result_messages = {
            "email_required": (
                "Lead chưa có email hợp lệ. Hãy bổ sung bằng /setemail."
            ),
            "not_pending": "Lead đã được xử lý.",
            "approval_in_progress": (
                "Lead đang duyệt hoặc cần đối soát Supabase. "
                "Không bấm lại; kiểm tra log và dữ liệu trước khi xử lý tiếp."
            ),
            "not_approved": "Lead chưa được duyệt.",
            "already_claimed": (
                "Email đã được xử lý hoặc đang gửi."
            ),
            "dry_run": "Chế độ thử nghiệm đang bật.",
        }

        self._answer(
            callback_id,
            result_messages.get(
                result,
                f"Chưa hoàn tất thao tác: {result}",
            ),
            show_alert=True,
        )

    # ---------------------------------------------------------
    # Admin commands
    # ---------------------------------------------------------

    def _handle_message(self, message):
        if not isinstance(message, dict):
            return

        user = message.get("from") or {}
        user_id = user.get("id")

        if not self._is_admin(user_id):
            return

        chat = message.get("chat") or {}

        if not self._is_configured_chat(chat):
            return

        text = message.get("text", "")

        if not isinstance(text, str):
            return

        parts = text.strip().split()

        if not parts:
            return

        command = parts[0].split("@", 1)[0].lower()

        if command == "/pending":
            if len(parts) != 1:
                self.call(
                    "sendMessage",
                    chat_id=chat["id"],
                    text="Cú pháp: /pending",
                )
                return

            try:
                sent = self.notify_pending()
                count = len(self.db.pending())
            except Exception as exc:
                print(
                    f"[PENDING ERROR] {type(exc).__name__}: {exc}",
                    flush=True,
                )
                self.call(
                    "sendMessage",
                    chat_id=chat["id"],
                    text="Lỗi khi gửi danh sách Lead chờ duyệt. Kiểm tra log terminal.",
                )
                return

            self.call(
                "sendMessage",
                chat_id=chat["id"],
                text=(
                    f"Đã gửi thông báo mới: {sent}\n"
                    f"Lead đang chờ duyệt: {count}"
                ),
            )
            return

        if command == "/setemail":
            if (
                len(parts) != 3
                or not parts[1].isdigit()
                or len(parts[1]) > 18
                or int(parts[1]) <= 0
                or not self._valid_email(parts[2])
            ):
                self.call(
                    "sendMessage",
                    chat_id=chat["id"],
                    text=(
                        "Cú pháp: "
                        "/setemail ID email@example.com"
                    ),
                )
                return

            lead_id = int(parts[1])
            email = parts[2].strip()

            try:
                changed = self.db.set_email(
                    lead_id,
                    email,
                )
            except Exception as exc:
                print(
                    f"[SETEMAIL ERROR] Lead #{lead_id}: "
                    f"{type(exc).__name__}: {exc}",
                    flush=True,
                )
                self.call(
                    "sendMessage",
                    chat_id=chat["id"],
                    text=(
                        f"Lỗi khi cập nhật email cho Lead #{lead_id}. "
                        "Chưa thay đổi dữ liệu."
                    ),
                )
                return

            if changed:
                updated_lead = self.db.get(lead_id)
                msg_id = (
                    updated_lead.get("telegram_message_id")
                    if isinstance(updated_lead, dict)
                    else None
                )
                if msg_id is not None:
                    try:
                        self.call(
                            "editMessageText",
                            chat_id=self.chat_id,
                            message_id=msg_id,
                            text=self._build_lead_message(updated_lead),
                            parse_mode="HTML",
                            disable_web_page_preview=True,
                            reply_markup=self._review_keyboard(lead_id),
                        )
                    except TelegramError as exc:
                        print(
                            f"[TELEGRAM REFRESH ERROR] Lead #{lead_id}: "
                            f"{type(exc).__name__}: {exc}",
                            flush=True,
                        )

            self.call(
                "sendMessage",
                chat_id=chat["id"],
                text=(
                    f"Đã cập nhật email cho Lead #{lead_id}."
                    if changed
                    else "Lead không còn chờ cập nhật."
                ),
            )

    # ---------------------------------------------------------
    # Long polling
    # ---------------------------------------------------------

    def run(self):
        offset = None

        print("Telegram bot is polling...", flush=True)

        while True:
            try:
                updates = self.call(
                    "getUpdates",
                    offset=offset,
                    timeout=25,
                    allowed_updates=[
                        "callback_query",
                        "message",
                    ],
                )

            except TelegramRetryableError as exc:
                print(
                    "[TELEGRAM RETRY] "
                    f"{type(exc).__name__}. "
                    "Thử kết nối lại sau 5 giây.",
                    flush=True,
                )
                time.sleep(5)
                continue

            if not isinstance(updates, list):
                raise TelegramFatalError(
                    "Telegram trả về danh sách update không hợp lệ."
                )

            for update in updates:
                if not isinstance(update, dict):
                    raise TelegramFatalError(
                        "Telegram trả về update không hợp lệ."
                    )

                update_id = update.get("update_id")

                if (
                    not isinstance(update_id, int)
                    or isinstance(update_id, bool)
                ):
                    raise TelegramFatalError(
                        "Telegram update thiếu update_id hợp lệ."
                    )

                try:
                    if "callback_query" in update:
                        self.handle_callback(
                            update["callback_query"]
                        )

                    elif "message" in update:
                        self._handle_message(
                            update["message"]
                        )
                except Exception as exc:
                    print(
                        f"[TELEGRAM UPDATE ERROR] update_id={update_id}: "
                        f"{type(exc).__name__}: {exc}",
                        flush=True,
                    )

                offset = update_id + 1
