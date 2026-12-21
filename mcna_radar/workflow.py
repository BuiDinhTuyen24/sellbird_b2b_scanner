
"""Review and delivery coordination.

Approved Leads are persisted in Supabase before email delivery.
An uncertain SMTP outcome is never retried automatically.
Dry-run mode persists Leads but never attempts SMTP delivery.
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
    def _has_email(lead):
        email = str(lead.get("contact_email") or "").strip()
        return bool(email)

    def approve(self, ident):
        """Persist approval first, then optionally deliver the email."""

        # 1. Check local pending Lead.
        marker = self.queue.get(ident)

        if not marker or marker.get("status") != "pending":
            return "not_pending"

        if not self._has_email(marker):
            return "email_required"

        url = self._normalize_url(marker.get("url"))

        # 2. Reserve locally to prevent concurrent approval callbacks.
        lead = self.queue.reserve_approval(ident)

        if not lead:
            return "not_pending"

        reserved_url = self._normalize_url(lead.get("url"))

        if reserved_url != url:
            raise StoreError(
                "URL Lead thay đổi trong quá trình duyệt."
            )

        if not self._has_email(lead):
            raise StoreError(
                "Lead thiếu email sau khi reserve approval. "
                "Cần đối soát trạng thái SQLite."
            )

        # 3. Persist the approved Lead in Supabase.
        # The RPC must be idempotent by normalized URL.
        saved = self.store.approve(lead)

        if (
            not isinstance(saved, dict)
            or not saved.get("id")
            or self._normalize_url(saved.get("url")) != url
        ):
            raise StoreError(
                "Không xác nhận được Lead đã lưu trong Supabase."
            )

        # 4. Complete the local approval only after Supabase confirms.
        if not self.queue.complete_approval(ident):
            current = self.queue.get(ident)
            if current and current.get("status") == "approved" and self._normalize_url(current.get("url")) == url:
                return "not_pending"
            raise StoreError(
                "Supabase đã lưu Lead nhưng SQLite chưa xác nhận "
                "được trạng thái duyệt. Cần đối soát."
            )

        # 5. Dry-run: stop here. Never claim or call SMTP.
        if getattr(self.settings, "email_dry_run", False):
            return "approved_dry_run"

        # 6. Normal mode: attempt email delivery.
        return self.deliver(url)

    def reject(self, ident):
        """Reject locally; rejected URLs remain permanently marked."""
        return self.queue.reject(ident)

    def deliver(self, url, retry=False):
        """Claim one delivery attempt and record its outcome."""

        if getattr(self.settings, "email_dry_run", False):
            return "dry_run"

        normalized_url = self._normalize_url(url)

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

        # Send once and classify the outcome.
        status = self._send(lead)

        # Persist delivery result.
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

        # Check the current Supabase delivery status first.
        current = self.store.get(url)

        if not isinstance(current, dict):
            return "not_retryable"

        if current.get("email_status") != "failed":
            return "not_retryable"

        # mcna_claim remains the final concurrency guard.
        return self.deliver(url, retry=True)


def make_workflow(queue, settings):
    return Workflow(
        queue=queue,
        store=SupabaseStore(settings),
        settings=settings,
    )
