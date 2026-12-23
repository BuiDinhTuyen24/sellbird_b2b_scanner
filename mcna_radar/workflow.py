"""Review and delivery coordination.

Approved Leads are persisted in Supabase before email delivery.
Email delivery is a separate action after approval.
An uncertain SMTP outcome is never retried automatically.
"""
from __future__ import annotations

import smtplib

from .db import lead_url_key
from .emailer import send_portfolio
from .supabase_store import SupabaseStore, StoreError


class Workflow:
    DEFINITE_FAILURES = (
        smtplib.SMTPRecipientsRefused,
        smtplib.SMTPSenderRefused,
        smtplib.SMTPDataError,
        smtplib.SMTPAuthenticationError,
        smtplib.SMTPConnectError,
        smtplib.SMTPHeloError,
        smtplib.SMTPNotSupportedError,
        FileNotFoundError,
        ValueError,
    )

    def __init__(self, queue, store, settings, mailer=None):
        self.queue = queue
        self.store = store
        self.settings = settings
        self.mailer = mailer or send_portfolio

    @staticmethod
    def _normalize_url(url):
        if not isinstance(url, str) or not url.strip():
            raise StoreError("URL Lead không hợp lệ.")

        try:
            return lead_url_key(url)
        except (TypeError, ValueError):
            raise StoreError("URL Lead không hợp lệ.") from None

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

    def approve(self, ident):
        """Persist approval only. Email is sent separately."""

        marker = self.queue.get(ident)

        if not marker or marker.get("status") != "pending":
            return "not_pending"

        url = self._normalize_url(marker.get("url"))

        # Reserve locally to prevent concurrent approval callbacks.
        lead = self.queue.reserve_approval(ident)

        if not lead:
            current = self.queue.get(ident)

            if (
                current
                and current.get("status") == "pending"
                and current.get("decision") == "approve"
            ):
                return "approval_in_progress"

            return "not_pending"

        reserved_url = self._normalize_url(lead.get("url"))

        if reserved_url != url:
            raise StoreError(
                "URL Lead thay đổi trong quá trình duyệt."
            )

        # Persist the approved Lead in Supabase.
        saved = self.store.approve(lead)

        if (
            not isinstance(saved, dict)
            or not saved.get("id")
            or self._normalize_url(saved.get("url")) != url
        ):
            raise StoreError(
                "Không xác nhận được Lead đã lưu trong Supabase."
            )

        # Complete local approval only after Supabase confirms.
        if not self.queue.complete_approval(ident):
            current = self.queue.get(ident)

            if (
                current
                and current.get("status") == "approved"
                and self._normalize_url(current.get("url")) == url
            ):
                return "approved"

            raise StoreError(
                "Supabase đã lưu Lead nhưng SQLite chưa xác nhận "
                "được trạng thái duyệt. Cần đối soát."
            )

        if getattr(self.settings, "email_dry_run", False):
            return "approved_dry_run"

        return "approved"

    def reject(self, ident):
        """Reject locally; rejected URLs remain permanently marked."""
        return self.queue.reject(ident)

    def deliver(self, url, retry=False):
        """Send email only after checking that a valid email exists."""

        if getattr(self.settings, "email_dry_run", False):
            return "dry_run"

        normalized_url = self._normalize_url(url)

        # Check email before claiming delivery.
        current = self.store.get(normalized_url)

        if not isinstance(current, dict):
            return "not_approved"

        if not self._valid_email(current.get("contact_email")):
            return "email_required"

        # Atomic Supabase claim prevents concurrent delivery.
        lead = self.store.claim(
            normalized_url,
            retry=retry,
        )

        if not lead:
            return "already_claimed"

        if not isinstance(lead, dict):
            raise StoreError(
                "Supabase trả về dữ liệu claim không hợp lệ."
            )

        returned_url = self._normalize_url(lead.get("url"))

        if returned_url != normalized_url:
            raise StoreError(
                "URL trả về từ Supabase không khớp Lead đang xử lý."
            )

        if not self._valid_email(lead.get("contact_email")):
            raise StoreError(
                "Lead thiếu email sau khi claim. Cần đối soát."
            )

        status = self._send(lead)

        confirmed = self.store.finish(
            normalized_url,
            status,
        )

        if confirmed is not True:
            raise StoreError(
                "Không xác nhận được trạng thái gửi. Cần đối soát."
            )

        return status

    def _send(self, lead):
        """Return sent, failed, or uncertain."""

        try:
            self.mailer(self.settings, lead)

        except self.DEFINITE_FAILURES:
            return "failed"

        except Exception:
            # SMTP may have accepted the email before a connection failed.
            # Never automatically retry an uncertain result.
            return "uncertain"

        return "sent"

    def retry(self, ident):
        """Retry only approved Leads with a confirmed failed email status."""

        if getattr(self.settings, "email_dry_run", False):
            return "dry_run"

        marker = self.queue.get(ident)

        if not marker or marker.get("status") != "approved":
            return "not_approved"

        url = self._normalize_url(marker.get("url"))

        current = self.store.get(url)

        if not isinstance(current, dict):
            return "not_retryable"

        if current.get("email_status") != "failed":
            return "not_retryable"

        return self.deliver(url, retry=True)


def make_workflow(queue, settings):
    return Workflow(
        queue=queue,
        store=SupabaseStore(settings),
        settings=settings,
    )