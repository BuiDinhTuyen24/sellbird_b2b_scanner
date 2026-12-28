
"""Environment configuration for MCNA B2B Training Radar."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from string import Formatter
from urllib.parse import urlsplit

from dotenv import load_dotenv


DEFAULT_TOPICS = (
    "ChatGPT",
    "đào tạo AI",
    "Power BI",
    "Power Automate",
    "Automation",
    "Data Analytics",
    "RPA",
    "Copilot",
)

DEFAULT_EMAIL_BODY = """Kính gửi Quý Anh/Chị,

MCNA Technology School là đơn vị đào tạo và phát triển năng lực công nghệ cho doanh nghiệp. Chúng tôi được biết Quý Công ty đang quan tâm đến hoạt động đào tạo/nâng cao năng lực về {topic}.

MCNA xin gửi portfolio để Quý Công ty tham khảo. Nếu phù hợp, chúng tôi rất mong có cơ hội trao đổi thêm về nhu cầu đào tạo.

Trân trọng,
MCNA Technology School"""


@dataclass(frozen=True)
class Settings:
    serper_api_key: str = field(repr=False)
    telegram_bot_token: str = field(repr=False)
    telegram_admin_ids: set[int]
    telegram_chat_id: str

    smtp_host: str
    smtp_port: int
    smtp_username: str = field(repr=False)
    smtp_password: str = field(repr=False)
    smtp_from: str
    smtp_from_name: str

    portfolio_path: Path
    database_path: Path

    scan_interval_minutes: int
    search_country: str
    search_language: str
    topics: tuple[str, ...]
    max_results_per_query: int

    email_subject: str
    email_body: str
    email_dry_run: bool = True
    smtp_security: str = "starttls"
    email_template_path: Path = Path("assets/mcna_email_preview.html")
    email_images_dir: Path = Path("data/email_images")

    supabase_url: str = ""
    supabase_service_role_key: str = field(
        default="",
        repr=False,
    )

    ai_filter_enabled: bool = True
    ai_provider: str = "auto"
    gemini_api_key: str = field(default="", repr=False)
    openai_api_key: str = field(default="", repr=False)
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = ""
    ai_fail_open: bool = False

    @classmethod
    def load(
        cls,
        env_file: str | None = None,
    ) -> "Settings":
        load_dotenv(
            env_file or ".env",
            override=False,
        )

        def env(name: str, default: str = "") -> str:
            return os.getenv(name, default).strip()
        raw_dry_run = env("MCNA_EMAIL_DRY_RUN", "true").lower()

        if raw_dry_run not in ("true", "false", "1", "0", "yes", "no", "on", "off"):
            raise ValueError(
                "MCNA_EMAIL_DRY_RUN phải là true/false."
            )

        email_dry_run = raw_dry_run in ("true", "1", "yes", "on")
        # Admin IDs control approval permissions.
        # Reject malformed and non-positive IDs.
        raw_admins = env("TELEGRAM_ADMIN_IDS")
        admins: set[int] = set()

        if raw_admins:
            for item in raw_admins.split(","):
                item = item.strip()

                if not item:
                    continue

                try:
                    admin_id = int(item)
                except ValueError:
                    raise ValueError(
                        "TELEGRAM_ADMIN_IDS phải là danh sách ID số, "
                        "phân cách bằng dấu phẩy."
                    ) from None

                if admin_id <= 0:
                    raise ValueError(
                        "Mỗi TELEGRAM_ADMIN_IDS phải là số nguyên dương."
                    )

                admins.add(admin_id)

        raw_topics = env(
            "MCNA_TOPICS",
            ",".join(DEFAULT_TOPICS),
        )

        topics = tuple(
            item.strip()
            for item in raw_topics.split(",")
            if item.strip()
        )

        if not topics:
            topics = DEFAULT_TOPICS

        try:
            smtp_port = int(env("SMTP_PORT", "587"))
            scan_interval = int(
                env("MCNA_SCAN_INTERVAL_MINUTES", "360")
            )
            max_results = int(
                env("MCNA_MAX_RESULTS_PER_QUERY", "10")
            )
        except ValueError:
            raise ValueError(
                "SMTP_PORT, MCNA_SCAN_INTERVAL_MINUTES và "
                "MCNA_MAX_RESULTS_PER_QUERY phải là số nguyên."
            ) from None

        if not 1 <= smtp_port <= 65535:
            raise ValueError(
                "SMTP_PORT phải nằm trong khoảng 1–65535."
            )

        if scan_interval < 1:
            raise ValueError(
                "MCNA_SCAN_INTERVAL_MINUTES phải lớn hơn 0."
            )

        if not 1 <= max_results <= 10:
            raise ValueError(
                "MCNA_MAX_RESULTS_PER_QUERY phải nằm trong khoảng 1–10."
            )

        smtp_security = env("SMTP_SECURITY", "starttls").lower()
        if smtp_security not in ("starttls", "ssl", "none"):
            raise ValueError("SMTP_SECURITY phải là starttls, ssl hoặc none.")

        email_template_path = Path(env("MCNA_EMAIL_TEMPLATE_PATH", "assets/mcna_email_preview.html")).expanduser()

        portfolio_path = Path(
            env(
                "MCNA_PORTFOLIO_PATH",
                "data/mcna-portfolio.pdf",
            )
        ).expanduser()

        email_images_dir = Path(
            env(
                "MCNA_EMAIL_IMAGES_DIR",
                "data/email_images",
            )
        ).expanduser()

        database_path = Path(
            env(
                "MCNA_DATABASE_PATH",
                "data/mcna_radar.sqlite3",
            )
        ).expanduser()

        supabase_url = env("SUPABASE_URL").rstrip("/")

        raw_ai_enabled = env("MCNA_AI_FILTER_ENABLED", "true").lower()
        if raw_ai_enabled not in ("true", "false", "1", "0", "yes", "no", "on", "off"):
            raise ValueError("MCNA_AI_FILTER_ENABLED phải là true/false.")
        ai_filter_enabled = raw_ai_enabled in ("true", "1", "yes", "on")

        raw_ai_fail_open = env("MCNA_AI_FAIL_OPEN", "false").lower()
        if raw_ai_fail_open not in ("true", "false", "1", "0", "yes", "no", "on", "off"):
            raise ValueError("MCNA_AI_FAIL_OPEN phải là true/false.")
        ai_fail_open = raw_ai_fail_open in ("true", "1", "yes", "on")

        ai_provider = env("MCNA_AI_PROVIDER", "auto").lower()
        if ai_provider not in ("auto", "gemini", "openai"):
            raise ValueError("MCNA_AI_PROVIDER phải là auto, gemini hoặc openai.")

        return cls(
            serper_api_key=env("SERPER_API_KEY"),

            telegram_bot_token=env("TELEGRAM_BOT_TOKEN"),
            telegram_admin_ids=admins,
            telegram_chat_id=env("TELEGRAM_CHAT_ID"),

            smtp_host=env("SMTP_HOST"),
            smtp_port=smtp_port,
            smtp_username=env("SMTP_USERNAME"),
            smtp_password=env("SMTP_PASSWORD"),
            smtp_from=env(
                "SMTP_FROM",
                env("SMTP_USERNAME"),
            ),
            smtp_from_name=env(
                "SMTP_FROM_NAME",
                "MCNA Technology School",
            ),
            smtp_security=smtp_security,
            email_template_path=email_template_path,

            portfolio_path=portfolio_path,
            database_path=database_path,

            scan_interval_minutes=max(5, scan_interval),
            search_country=env(
                "MCNA_SEARCH_COUNTRY",
                "vn",
            ).lower(),
            search_language=env(
                "MCNA_SEARCH_LANGUAGE",
                "vi",
            ).lower(),

            topics=topics,
            max_results_per_query=max_results,

            email_subject=env(
                "MCNA_EMAIL_SUBJECT",
                "MCNA | Đề xuất hợp tác đào tạo doanh nghiệp",
            ),
            email_body=(
                env("MCNA_EMAIL_BODY")
                or DEFAULT_EMAIL_BODY
            ),

            email_dry_run=email_dry_run,
            email_images_dir=email_images_dir,
            supabase_url=supabase_url,
            supabase_service_role_key=env(
                "SUPABASE_SERVICE_ROLE_KEY"
            ),

            ai_filter_enabled=ai_filter_enabled,
            ai_provider=ai_provider,
            gemini_api_key=env("GEMINI_API_KEY"),
            openai_api_key=env("OPENAI_API_KEY"),
            ai_base_url=env("MCNA_AI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
            ai_model=env("MCNA_AI_MODEL"),
            ai_fail_open=ai_fail_open,
        )

    # ---------------------------------------------------------
    # Validation
    # ---------------------------------------------------------

    def validate_ai(self):
        """Do not silently skip AI when the operator has enabled it."""
        if not self.ai_filter_enabled:
            return
        from .ai_filter import resolve_ai_provider

        provider = resolve_ai_provider(self)
        if provider is None:
            raise ValueError(
                "AI filter đang bật nhưng thiếu API key cho MCNA_AI_PROVIDER. "
                "Kiểm tra GEMINI_API_KEY hoặc OPENAI_API_KEY."
            )
        if provider == "openai":
            try:
                url = urlsplit(self.ai_base_url)
                port = url.port
            except ValueError:
                raise ValueError("MCNA_AI_BASE_URL không hợp lệ.") from None
            if (
                url.scheme != "https" or not url.hostname
                or url.username is not None or url.password is not None
                or url.query or url.fragment
                or port == 0
            ):
                raise ValueError("MCNA_AI_BASE_URL phải là HTTPS, không chứa thông tin đăng nhập, query hoặc fragment.")

    def validate_scan(self):
        self.validate_ai()
        if not self.serper_api_key:
            raise ValueError(
                "Thiếu SERPER_API_KEY. "
                "Tạo key tại https://serper.dev"
            )

        if not self.topics:
            raise ValueError(
                "MCNA_TOPICS chưa có chủ đề quét."
            )

        if not 1 <= self.max_results_per_query <= 10:
            raise ValueError(
                "MCNA_MAX_RESULTS_PER_QUERY phải nằm trong khoảng 1–10."
            )

        if self.scan_interval_minutes < 5:
            raise ValueError(
                "MCNA_SCAN_INTERVAL_MINUTES tối thiểu là 5."
            )

    def validate_bot(self):
        missing = []

        if not self.telegram_bot_token:
            missing.append("TELEGRAM_BOT_TOKEN")

        if not self.telegram_chat_id:
            missing.append("TELEGRAM_CHAT_ID")

        if not self.telegram_admin_ids:
            missing.append("TELEGRAM_ADMIN_IDS")

        if any(admin_id <= 0 for admin_id in self.telegram_admin_ids):
            raise ValueError(
                "TELEGRAM_ADMIN_IDS chỉ được chứa ID số nguyên dương."
            )

        if missing:
            raise ValueError(
                "Thiếu cấu hình Telegram: "
                + ", ".join(missing)
            )

    def validate_supabase(self):
        if not self.supabase_url:
            raise ValueError("Thiếu SUPABASE_URL.")

        if not self.supabase_service_role_key:
            raise ValueError(
                "Thiếu SUPABASE_SERVICE_ROLE_KEY."
            )

        try:
            parsed = urlsplit(self.supabase_url)
            hostname = parsed.hostname
            port = parsed.port
        except ValueError:
            raise ValueError(
                "SUPABASE_URL không hợp lệ."
            ) from None

        if (
            parsed.scheme.lower() != "https"
            or not hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or parsed.path not in ("", "/")
            or port is not None
        ):
            raise ValueError(
                "SUPABASE_URL phải là URL HTTPS ở cấp project, "
                "không chứa credentials, port, path, query hoặc fragment."
            )

    def validate_email(self):
        missing = [
            name
            for name, value in {
                "SMTP_HOST": self.smtp_host,
                "SMTP_USERNAME": self.smtp_username,
                "SMTP_PASSWORD": self.smtp_password,
                "SMTP_FROM": self.smtp_from,
            }.items()
            if not value
        ]

        if missing:
            raise ValueError(
                "Thiếu cấu hình email: "
                + ", ".join(missing)
            )

        if self.smtp_security not in ("starttls", "ssl", "none"):
            raise ValueError("SMTP_SECURITY phải là starttls, ssl hoặc none.")

        if not 1 <= self.smtp_port <= 65535:
            raise ValueError(
                "SMTP_PORT phải nằm trong khoảng 1–65535."
            )

        if not self.portfolio_path.is_file():
            raise ValueError(
                f"Không tìm thấy portfolio: {self.portfolio_path}"
            )

        try:
            if self.portfolio_path.stat().st_size == 0:
                raise ValueError("Portfolio PDF đang rỗng.")
        except OSError:
            raise ValueError(
                f"Không thể đọc thông tin portfolio: {self.portfolio_path}"
            ) from None

        if not self.email_subject:
            raise ValueError(
                "MCNA_EMAIL_SUBJECT không được để trống."
            )

        if "\r" in self.email_subject or "\n" in self.email_subject:
            raise ValueError(
                "MCNA_EMAIL_SUBJECT không được chứa ký tự xuống dòng."
            )

        # Restrict template fields to exactly {topic} and {company}.
        # This prevents unsupported placeholders and attribute/index access.
        allowed_fields = {"topic", "company"}

        try:
            for _, field_name, format_spec, conversion in Formatter().parse(
                self.email_body
            ):
                if field_name is None:
                    continue

                if (
                    field_name not in allowed_fields
                    or format_spec
                    or conversion
                ):
                    raise ValueError(
                        "MCNA_EMAIL_BODY chỉ hỗ trợ {topic} và {company}."
                    )

        except ValueError as exc:
            if str(exc).startswith("MCNA_EMAIL_BODY"):
                raise

            raise ValueError(
                "MCNA_EMAIL_BODY có cú pháp placeholder không hợp lệ."
            ) from None

        try:
            self.email_body.format(
                topic="Chủ đề kiểm tra",
                company="Doanh nghiệp kiểm tra",
            )
        except (KeyError, ValueError, IndexError):
            raise ValueError(
                "MCNA_EMAIL_BODY có placeholder không hợp lệ."
            ) from None
