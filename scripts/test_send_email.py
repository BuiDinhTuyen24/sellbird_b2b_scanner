"""Preview or test-send the MCNA B2B HTML Landing-Page email + PDF portfolio.

Usage:
  1) Preview in browser (no SMTP credentials needed):
     python scripts/test_send_email.py --preview

  2) Send a real test email using SMTP settings in .env (cskh@mcna.vn):
     python scripts/test_send_email.py --to your-email@gmail.com
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from mcna_radar.config import Settings  # noqa: E402
from mcna_radar.email_template import load_brand_logo, load_training_images, render_landing_page_html  # noqa: E402
from mcna_radar.emailer import send_portfolio  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Preview or test-send MCNA B2B Landing-Page email.")
    parser.add_argument("--preview", action="store_true", help="Render standalone HTML preview file (no SMTP).")
    parser.add_argument("--preview-out", default="data/mcna_email_preview.html", help="Output path for HTML preview.")
    parser.add_argument("--to", default="", help="Recipient email address for live SMTP test send.")
    parser.add_argument("--company", default="Công ty Cổ phần Công nghệ ABC", help="Sample company name.")
    parser.add_argument("--topic", default="AI, Copilot & Power BI", help="Sample training topic.")
    parser.add_argument("--url", default="", help="Optional sample reference URL.")
    parser.add_argument("--images-dir", default="data/email_images", help="Folder with corporate training photos.")
    parser.add_argument("--portfolio", default="", help="Optional override path to Portfolio PDF in data/.")
    parser.add_argument("--env-file", default=".env", help="Path to .env file with SMTP credentials.")
    args = parser.parse_args()

    if args.preview:
        brand_logo = load_brand_logo()
        images = load_training_images(Path(args.images_dir))
        pdf_name = Path(args.portfolio).name if args.portfolio else "mcna-portfolio.pdf"
        html_out = render_landing_page_html(
            company=args.company,
            topic=args.topic,
            reference_url=args.url,
            portfolio_filename=pdf_name,
            reply_email="cskh@mcna.vn",
            images=images,
            logo=brand_logo,
            preview_mode=True,
        )
        out_path = Path(args.preview_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html_out, encoding="utf-8")
        print(f"[PREVIEW] Da tao file xem truoc: {out_path.resolve()} (so anh nhung: {len(images)})")
        return 0

    if not args.to.strip():
        parser.error("Can truyen --preview hoac --to <email_nhan_test>.")

    settings = Settings.load(args.env_file)
    if args.portfolio:
        from dataclasses import replace

        settings = replace(settings, portfolio_path=Path(args.portfolio).expanduser())

    lead = {
        "company": args.company,
        "topic": args.topic,
        "url": args.url,
        "contact_email": args.to.strip(),
    }
    send_portfolio(settings, lead)
    print(f"[SENT] Da gui email test thanh cong tu {settings.smtp_from} toi {args.to.strip()}!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
