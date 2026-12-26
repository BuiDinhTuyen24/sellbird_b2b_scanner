"""SMTP sender for MCNA B2B HTML Landing-Page email + inline images + PDF portfolio."""
from __future__ import annotations

import ssl
import smtplib
from email.message import EmailMessage
from email.utils import formataddr, parseaddr
from pathlib import Path

from .email_template import load_brand_logo, load_training_images, render_landing_page_html


def _resolve_portfolio_pdf(portfolio_path: Path) -> Path:
    """Resolve explicit PDF path, or pick the first .pdf if a directory (e.g. data/) is passed."""
    path = Path(portfolio_path)
    if path.is_dir():
        pdfs = sorted(p for p in path.iterdir() if p.is_file() and p.suffix.lower() == ".pdf")
        if pdfs:
            return pdfs[0]
    return path


def build_portfolio_message(settings, lead) -> EmailMessage:
    """Build multipart email: plain-text fallback + HTML landing page + CID images + PDF attachment."""
    # Validate recipient.
    recipient = str(lead.get("contact_email", "")).strip()
    _, parsed_email = parseaddr(recipient)

    if (
        not parsed_email
        or parsed_email != recipient
        or "\n" in recipient
        or "\r" in recipient
    ):
        raise ValueError("Địa chỉ email người nhận không hợp lệ.")

    # Validate required lead fields.
    try:
        company = str(lead["company"]).strip()
        topic = str(lead["topic"]).strip()
        reference_url = str(lead["url"]).strip()

        if not company or not topic or not reference_url:
            raise ValueError("Thiếu thông tin cần thiết của Lead.")

        body = settings.email_body.format(
            topic=topic,
            company=company,
        )
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("Mẫu email có placeholder không hợp lệ.") from exc

    body += (
        f"\n\nThông tin tham khảo: {reference_url}"
        "\n\nNếu Quý Công ty không muốn nhận email giới thiệu "
        "tương tự, vui lòng phản hồi email này với nội dung từ chối."
    )

    # Read and validate portfolio before connecting to SMTP.
    pdf_path = _resolve_portfolio_pdf(settings.portfolio_path)
    try:
        with pdf_path.open("rb") as f:
            data = f.read()
    except OSError as exc:
        raise ValueError("Không thể đọc file portfolio PDF.") from exc

    if not data.startswith(b"%PDF-"):
        raise ValueError("Portfolio không phải file PDF hợp lệ.")

    # Load brand logo + optional corporate training images from data/email_images/
    brand_logo = load_brand_logo()
    images_dir = getattr(settings, "email_images_dir", None)
    if images_dir is None:
        images_dir = Path("data/email_images")
    inline_images = load_training_images(Path(images_dir))

    html_body = render_landing_page_html(
        company=company,
        topic=topic,
        reference_url=reference_url,
        portfolio_filename=pdf_path.name,
        reply_email=getattr(settings, "smtp_from", "") or "cskh@mcna.vn",
        images=inline_images,
        logo=brand_logo,
        preview_mode=False,
    )

    msg = EmailMessage()
    msg["Subject"] = settings.email_subject
    msg["From"] = formataddr((settings.smtp_from_name, settings.smtp_from))
    msg["To"] = recipient

    # 1. Plain-text fallback + HTML Landing Page alternative
    msg.set_content(body)
    msg.add_alternative(html_body, subtype="html")

    # 2. Embed inline brand logo + corporate training images inside multipart/related
    html_part = msg.get_body(preferencelist=("html",))
    if html_part is not None:
        all_inline = ([brand_logo] if brand_logo is not None else []) + inline_images
        for img in all_inline:
            html_part.add_related(
                img.data,
                maintype=img.maintype,
                subtype=img.subtype,
                cid=f"<{img.cid}>",
                filename=img.filename,
            )

    # 3. Attach Portfolio PDF
    msg.add_attachment(
        data,
        maintype="application",
        subtype="pdf",
        filename=pdf_path.name,
    )
    return msg


def send_portfolio(settings, lead):
    """Validate config, build HTML Landing-Page email + PDF portfolio, and send via SMTP (587 STARTTLS or 465 SSL)."""
    settings.validate_email()
    msg = build_portfolio_message(settings, lead)

    context = ssl.create_default_context()
    port = int(settings.smtp_port)

    if port == 465:
        with smtplib.SMTP_SSL(
            settings.smtp_host,
            port,
            timeout=30,
            context=context,
        ) as server:
            server.ehlo()
            server.login(settings.smtp_username, settings.smtp_password)
            refused = server.send_message(msg)
            if refused:
                raise smtplib.SMTPRecipientsRefused(refused)
    else:
        with smtplib.SMTP(
            settings.smtp_host,
            port,
            timeout=30,
        ) as server:
            server.ehlo()
            server.starttls(context=context)
            server.ehlo()
            server.login(settings.smtp_username, settings.smtp_password)
            # A timeout/disconnect during this operation may be uncertain.
            refused = server.send_message(msg)
            if refused:
                raise smtplib.SMTPRecipientsRefused(refused)
