
from __future__ import annotations

import ssl
import smtplib
from email.message import EmailMessage
from email.utils import formataddr, parseaddr


def send_portfolio(settings, lead):
    # Validate configuration before any network operation.
    settings.validate_email()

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
    try:
        with settings.portfolio_path.open("rb") as f:
            data = f.read()
    except OSError as exc:
        raise ValueError("Không thể đọc file portfolio PDF.") from exc

    if not data.startswith(b"%PDF-"):
        raise ValueError("Portfolio không phải file PDF hợp lệ.")

    # Build message before opening the SMTP connection.
    msg = EmailMessage()
    msg["Subject"] = settings.email_subject
    msg["From"] = formataddr(
        (settings.smtp_from_name, settings.smtp_from)
    )
    msg["To"] = recipient

    msg.set_content(body)

    msg.add_attachment(
        data,
        maintype="application",
        subtype="pdf",
        filename=settings.portfolio_path.name,
    )

    context = ssl.create_default_context()

    with smtplib.SMTP(
        settings.smtp_host,
        settings.smtp_port,
        timeout=30,
    ) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()

        server.login(
            settings.smtp_username,
            settings.smtp_password,
        )

        # A timeout/disconnect during this operation may be uncertain.
        refused = server.send_message(msg)

        if refused:
            raise smtplib.SMTPRecipientsRefused(refused)
