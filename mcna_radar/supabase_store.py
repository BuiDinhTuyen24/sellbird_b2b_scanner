
"""Supabase PostgREST RPC client for approved leads."""
from __future__ import annotations

from urllib.parse import urlsplit

import httpx

from .db import lead_url_key


class StoreError(RuntimeError):
    """Supabase operation could not be safely confirmed."""


class SupabaseStore:
    RPC_METHODS = {
        "mcna_approve",
        "mcna_get",
        "mcna_claim",
        "mcna_finish",
    }

    def __init__(self, settings, transport=None):
        supabase_url = str(settings.supabase_url or "").strip()
        service_role_key = str(
            settings.supabase_service_role_key or ""
        ).strip()

        if not supabase_url or not service_role_key:
            raise StoreError("Thiếu cấu hình Supabase.")

        try:
            parsed = urlsplit(supabase_url)
        except ValueError:
            raise StoreError("Supabase URL không hợp lệ.") from None

        if (
            parsed.scheme != "https"
            or not parsed.netloc
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
        ):
            raise StoreError("Supabase URL không hợp lệ.")

        self.base = (
            supabase_url.rstrip("/")
            + "/rest/v1/rpc/"
        )

        self.headers = {
            "apikey": service_role_key,
            "Authorization": f"Bearer {service_role_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        self.transport = transport

    @staticmethod
    def normalize_url(url):
        try:
            return lead_url_key(url)
        except (TypeError, ValueError):
            raise StoreError("URL Lead không hợp lệ.") from None

    def rpc(self, name, arguments):
        if name not in self.RPC_METHODS:
            raise StoreError("RPC Supabase không được phép.")

        try:
            with httpx.Client(
                timeout=httpx.Timeout(30.0),
                transport=self.transport,
            ) as client:
                response = client.post(
                    self.base + name,
                    headers=self.headers,
                    json=arguments,
                )

                response.raise_for_status()

                try:
                    return response.json()
                except ValueError:
                    raise StoreError(
                        "Supabase trả về dữ liệu không hợp lệ."
                    ) from None

        except StoreError:
            raise

        except httpx.HTTPStatusError as exc:
            response = exc.response
            code = response.status_code

            try:
                body = response.json()
                error_code = body.get("code", "unknown")
                message = body.get("message", "Không có mô tả")
            except (ValueError, AttributeError):
                error_code = "unknown"
                message = "Phản hồi không phải JSON"

            raise StoreError(
                f"Supabase HTTP {code}, "
                f"Postgres {error_code}: {message[:300]}"
            ) from None

        except httpx.HTTPError as exc:
            raise StoreError(
                f"Lỗi kết nối Supabase: {type(exc).__name__}"
            ) from None

    def approve(self, lead):
        if not isinstance(lead, dict):
            raise StoreError("Dữ liệu Lead không hợp lệ.")

        payload = dict(lead)
        payload["url"] = self.normalize_url(payload.get("url"))

        result = self.rpc(
            "mcna_approve",
            {"p_lead": payload},
        )

        if result is not None and not isinstance(result, dict):
            raise StoreError(
                "Supabase trả về dữ liệu Lead không hợp lệ."
            )

        return result

    def get(self, url):
        normalized_url = self.normalize_url(url)

        result = self.rpc(
            "mcna_get",
            {"p_url": normalized_url},
        )

        if result is not None and not isinstance(result, dict):
            raise StoreError(
                "Supabase trả về dữ liệu Lead không hợp lệ."
            )

        return result

    def claim(self, url, retry=False):
        normalized_url = self.normalize_url(url)

        if not isinstance(retry, bool):
            raise StoreError("Tham số retry không hợp lệ.")

        result = self.rpc(
            "mcna_claim",
            {
                "p_url": normalized_url,
                "p_retry": retry,
            },
        )

        if result is not None and not isinstance(result, dict):
            raise StoreError(
                "Supabase trả về dữ liệu claim không hợp lệ."
            )

        return result

    def finish(self, url, status):
        normalized_url = self.normalize_url(url)

        if status not in ("sent", "failed", "uncertain"):
            raise StoreError("Trạng thái email không hợp lệ.")

        result = self.rpc(
            "mcna_finish",
            {
                "p_url": normalized_url,
                "p_status": status,
            },
        )

        if not isinstance(result, bool):
            raise StoreError(
                "Supabase không xác nhận được trạng thái gửi."
            )

        return result
