from __future__ import annotations

import re
import ssl
import smtplib
import html as html_lib
from email.message import EmailMessage
from email.utils import formataddr, parseaddr
from pathlib import Path

_DATA_IMAGE_RE = re.compile(r"data:(image/[a-zA-Z0-9.+-]+);base64,([A-Za-z0-9+/=\r\n]+)")


def _valid_recipient(value: str) -> str:
    recipient = str(value or "").strip()
    _, parsed = parseaddr(recipient)
    if not parsed or parsed != recipient or "\n" in recipient or "\r" in recipient:
        raise ValueError("Địa chỉ email người nhận không hợp lệ.")
    return recipient


def _html_body(settings, company: str, topic: str, reference_url: str):
    template_path = getattr(settings, "email_template_path", Path("assets/mcna_email_preview.html"))
    try:
        content = Path(template_path).read_text(encoding="utf-8")
    except OSError as exc:
        raise ValueError(f"Không thể đọc mẫu email HTML: {template_path}") from exc

    safe_company = html_lib.escape(company)
    safe_topic = html_lib.escape(topic)
    content = content.replace("Công ty Cổ phần Công nghệ ABC", safe_company)
    content = content.replace("AI, Copilot &amp; Power BI", safe_topic)
    content = content.replace("AI, Copilot & Power BI", safe_topic)
    content = content.replace("mcna-portfolio.pdf", html_lib.escape(Path(settings.portfolio_path).name))
    # Make contact details actionable in common email clients.
    content = content.replace("cskh@mcna.vn", '<a href="mailto:cskh@mcna.vn">cskh@mcna.vn</a>')
    content = content.replace("mcna.vn</", '<a href="https://mcna.vn">mcna.vn</a></')
    if reference_url:
        link = html_lib.escape(reference_url, quote=True)
        addition = f'<p style="font-size:12px;color:#64748b">Nguồn tham khảo: <a href="{link}">{html_lib.escape(reference_url)}</a></p>'
        content = re.sub(r"</body\s*>", addition + "</body>", content, count=1, flags=re.I)

    inline_images = []
    def replace_image(match):
        import base64
        mime, payload = match.groups()
        subtype = mime.split("/", 1)[1].lower()
        cid = f"mcna-inline-{len(inline_images)+1}"
        inline_images.append((cid, mime, base64.b64decode(re.sub(r"\s+", "", payload))))
        return f"cid:{cid}"
    content = _DATA_IMAGE_RE.sub(replace_image, content)
    return content, inline_images


def _send(settings, recipient: str, lead: dict):
    settings.validate_email()
    recipient = _valid_recipient(recipient)
    try:
        company = str(lead["company"]).strip()
        topic = str(lead["topic"]).strip()
        reference_url = str(lead.get("url", "")).strip()
        if not company or not topic:
            raise ValueError("Thiếu thông tin cần thiết của Lead.")
        plain = settings.email_body.format(topic=topic, company=company)
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError("Mẫu email có placeholder không hợp lệ.") from exc

    plain += (f"\n\nThông tin tham khảo: {reference_url}" if reference_url else "")
    plain += "\n\nNếu Quý Công ty không muốn nhận email giới thiệu tương tự, vui lòng phản hồi email này với nội dung từ chối."
    try:
        data = settings.portfolio_path.read_bytes()
    except OSError as exc:
        raise ValueError("Không thể đọc file portfolio PDF.") from exc
    if not data.startswith(b"%PDF-"):
        raise ValueError("Portfolio không phải file PDF hợp lệ.")

    msg = EmailMessage()
    msg["Subject"] = settings.email_subject
    msg["From"] = formataddr((settings.smtp_from_name, settings.smtp_from))
    msg["To"] = recipient
    msg.set_content(plain)
    html_content, images = _html_body(settings, company, topic, reference_url)
    msg.add_alternative(html_content, subtype="html")
    html_part = msg.get_payload()[-1]
    for cid, mime, image_data in images:
        maintype, subtype = mime.split("/", 1)
        html_part.add_related(image_data, maintype=maintype, subtype=subtype, cid=f"<{cid}>")
    msg.add_attachment(data, maintype="application", subtype="pdf", filename=settings.portfolio_path.name)

    security = getattr(settings, "smtp_security", "starttls")
    context = ssl.create_default_context()
    if security == "ssl":
        client = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=30, context=context)
    else:
        client = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30)
    with client as server:
        server.ehlo()
        if security == "starttls":
            server.starttls(context=context)
            server.ehlo()
        server.login(settings.smtp_username, settings.smtp_password)
        refused = server.send_message(msg)
        if refused:
            raise smtplib.SMTPRecipientsRefused(refused)


def send_portfolio(settings, lead):
    """Send the approved lead to its stored contact address."""
    _send(settings, str(lead.get("contact_email", "")), lead)


def send_test_email(settings, recipient: str):
    """Send a test only to the explicitly supplied address; never reads a lead email."""
    _send(settings, recipient, {
        "company": "MCNA - Kiểm tra cấu hình email",
        "topic": "Kiểm tra gửi email SMTP",
        "url": "https://mcna.vn",
    })
