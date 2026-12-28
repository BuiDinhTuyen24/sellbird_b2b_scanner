
"""Command-line entry point for MCNA B2B Training Demand Radar."""
from __future__ import annotations

import argparse
import asyncio
import threading
import time

import httpx

from .config import Settings
from .review_queue import ReviewQueue
from .workflow import make_workflow
from .supabase_store import StoreError
from .scanner import scan
from .telegram import TelegramBot
from .emailer import send_test_email
from .ai_filter import evaluate_lead_with_ai, resolve_ai_provider, resolve_ai_model


def build_parser():
    parser = argparse.ArgumentParser(
        description="MCNA B2B Training Demand Radar"
    )

    parser.add_argument(
        "command",
        choices=["scan", "bot", "run", "status", "retry", "test-email", "test-ai"],
    )

    parser.add_argument(
        "review_id",
        type=str,
        nargs="?",
    )

    parser.add_argument(
        "--env-file",
        default=".env",
    )

    return parser


def run_scan(settings, queue):
    return asyncio.run(scan(settings, queue))


def command_scan(settings, queue):
    settings.validate_scan()

    count = run_scan(settings, queue)
    print(f"Quét xong. Lead mới: {count}")

    if (
        settings.telegram_bot_token
        and settings.telegram_chat_id
        and settings.telegram_admin_ids
    ):
        settings.validate_bot()
        bot = TelegramBot(settings, queue)
        bot.notify_pending()


def command_bot(settings, queue):
    settings.validate_bot()
    settings.validate_supabase()

    TelegramBot(settings, queue).run()


def command_status(settings, queue):
    print(f"Database: {settings.database_path}")

    counts = queue.counts()

    for status in ("pending", "approved", "rejected"):
        print(f"{status}: {counts.get(status, 0)}")


def command_retry(settings, queue, review_id):
    if review_id is None:
        raise ValueError("Lệnh retry cần review_id.")

    settings.validate_supabase()

    workflow = make_workflow(queue, settings)
    result = workflow.retry(review_id)

    print(f"Kết quả retry: {result}")


def command_run(settings, queue):
    settings.validate_scan()
    settings.validate_bot()
    settings.validate_supabase()

    interval = settings.scan_interval_minutes * 60

    if interval <= 0:
        raise ValueError(
            "scan_interval_minutes phải lớn hơn 0."
        )

    bot = TelegramBot(settings, queue)

    bot_thread = threading.Thread(
        target=bot.run,
        name="mcna-telegram-bot",
        daemon=True,
    )
    bot_thread.start()

    print("[START] Telegram bot đã khởi động.")

    while True:
        if not bot_thread.is_alive():
            raise RuntimeError(
                "Telegram bot đã dừng. Radar cần được khởi động lại."
            )

        try:
            count = run_scan(settings, queue)
            print(f"[SCAN] Lead mới: {count}")

            if not bot_thread.is_alive():
                raise RuntimeError(
                    "Telegram bot đã dừng trong lúc quét."
                )

            bot.notify_pending()

        except KeyboardInterrupt:
            print("[STOP] Nhận yêu cầu dừng.")
            raise

        except RuntimeError:
            raise

        except Exception as exc:
            print(
                f"[SCAN ERROR] {type(exc).__name__}: "
                "Lượt quét hoặc thông báo gặp lỗi."
            )

        remaining = interval

        while remaining > 0:
            if not bot_thread.is_alive():
                raise RuntimeError(
                    "Telegram bot đã dừng. "
                    "Radar cần được khởi động lại."
                )

            step = min(5, remaining)
            time.sleep(step)
            remaining -= step


def command_test_ai(settings):
    """Make two live AI requests without scanning or writing any Lead."""
    settings.validate_ai()
    provider = resolve_ai_provider(settings)
    if not provider:
        raise ValueError("Bật MCNA_AI_FILTER_ENABLED và cấu hình API trước khi test-ai.")
    print(f"[AI TEST] provider={provider} | model={resolve_ai_model(settings, provider)}")

    cases = (
        ("B2B thật", True, "Công ty sản xuất ABC tìm đối tác đào tạo Power BI",
         "Phòng nhân sự Công ty ABC cần thuê đơn vị đào tạo Power BI cho 50 nhân viên, đang nhận báo giá."),
        ("Bài bán khóa học", False, "Học viện XYZ khai giảng khóa học Power BI",
         "Đăng ký khóa học Power BI cá nhân hôm nay để nhận ưu đãi giảm học phí 30%."),
    )

    async def run_cases():
        passed = 0
        async with httpx.AsyncClient(timeout=30.0) as client:
            for name, expected, title, body in cases:
                decision = await evaluate_lead_with_ai(
                    client, settings, url="https://example.org/mcna-ai-test",
                    title=title, snippet=body, page_text=body, detected_topic="Power BI",
                )
                if decision is None or decision.error:
                    reason = decision.reason if decision else "no_decision"
                    raise RuntimeError(f"AI TEST lỗi API: {reason}")
                ok = decision.is_b2b_lead == expected
                print(
                    f"[AI TEST] {'PASS' if ok else 'FAIL'} | {name} | "
                    f"expected={expected} actual={decision.is_b2b_lead} | {decision.reason}"
                )
                passed += int(ok)
        if passed != len(cases):
            raise RuntimeError(f"AI phân loại đúng {passed}/{len(cases)} mẫu.")
        print(f"[AI TEST] PASS {passed}/{len(cases)} | Không gửi Telegram/email, không ghi database.")

    asyncio.run(run_cases())


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.command in ("retry", "test-email") and args.review_id is None:
        parser.error("Lệnh này cần tham số: review_id hoặc địa chỉ email nhận test.")
    if args.command == "retry":
        try:
            args.review_id = int(args.review_id)
        except (TypeError, ValueError):
            parser.error("review_id phải là số nguyên.")

    try:
        settings = Settings.load(args.env_file)
        if args.command == "test-ai":
            command_test_ai(settings)
            return

        if args.command == "test-email":
            send_test_email(settings, args.review_id)
            print(f"[EMAIL TEST] Đã gửi email kiểm tra tới {args.review_id}")
            return

        queue = ReviewQueue(settings.database_path)

        if args.command == "scan":
            command_scan(settings, queue)

        elif args.command == "bot":
            command_bot(settings, queue)

        elif args.command == "status":
            command_status(settings, queue)

        elif args.command == "retry":
            command_retry(
                settings,
                queue,
                args.review_id,
            )

        elif args.command == "run":
            command_run(settings, queue)

    except StoreError as exc:
        print(f"[SUPABASE ERROR] {exc}")
        raise SystemExit(1) from None

    except KeyboardInterrupt:
        print("\n[STOP] MCNA Radar đã dừng.")

    except (ValueError, RuntimeError, OSError) as exc:
        print(f"[ERROR] {exc}")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
