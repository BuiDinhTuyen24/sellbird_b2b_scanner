"""Unit tests for MCNA HTML Landing-Page email template, CID images, and SMTP 587/465."""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from mcna_radar import emailer
from mcna_radar.email_template import load_training_images, render_landing_page_html

# Minimal valid 1x1 PNG bytes
_TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00\x01"
    b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
)


class TestMCNAEmailLandingPage(unittest.TestCase):
    def test_html_landing_page_escapes_html_and_embeds_cid_images(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            pdf = root / "mcna-portfolio.pdf"
            pdf.write_bytes(b"%PDF-1.4 sample")
            img_dir = root / "email_images"
            img_dir.mkdir()
            (img_dir / "01_class.png").write_bytes(_TINY_PNG)
            (img_dir / "02_workshop.png").write_bytes(_TINY_PNG)

            settings = SimpleNamespace(
                validate_email=lambda: None,
                email_subject="MCNA | Đề xuất đào tạo",
                smtp_from_name="MCNA Technology School",
                smtp_from="cskh@mcna.vn",
                email_body="Kính gửi {company} về {topic}",
                portfolio_path=pdf,
                email_images_dir=img_dir,
                smtp_host="smtp.mcna.vn",
                smtp_port=587,
                smtp_username="cskh@mcna.vn",
                smtp_password="secret",
            )
            lead = {
                "company": "Công ty <script>alert(1)</script> ABC",
                "topic": "Power BI & AI",
                "url": "https://abc.vn/dao-tao",
                "contact_email": "hr@abc.vn",
            }

            msg = emailer.build_portfolio_message(settings, lead)

            # Plain text + HTML alternative both present
            plain = msg.get_body(preferencelist=("plain",)).get_content()
            html_part = msg.get_body(preferencelist=("html",))
            html_content = html_part.get_content()

            self.assertIn("Power BI & AI", plain)
            self.assertIn("MCNA TECHNOLOGY SCHOOL", html_content)
            self.assertNotIn("<script>alert(1)</script>", html_content)
            self.assertIn("&lt;script&gt;", html_content)
            self.assertIn("cid:mcna-training-1@mcna.vn", html_content)
            self.assertIn("cid:mcna-training-2@mcna.vn", html_content)
            self.assertIn("mcna-portfolio.pdf", html_content)
            self.assertNotIn("https://", html_content)
            self.assertNotIn("http://", html_content)
            self.assertNotIn("<a ", html_content)

            # Top-level attachment is still the PDF portfolio (compatible with existing workflow tests)
            attachments = list(msg.iter_attachments())
            self.assertEqual(len(attachments), 1)
            self.assertEqual(attachments[0].get_filename(), "mcna-portfolio.pdf")

    def test_smtp_port_465_uses_smtp_ssl(self) -> None:
        with TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "mcna-portfolio.pdf"
            pdf.write_bytes(b"%PDF-1.4 sample")
            settings = SimpleNamespace(
                validate_email=lambda: None,
                email_subject="MCNA",
                smtp_from_name="MCNA",
                smtp_from="cskh@mcna.vn",
                email_body="Hello {company} {topic}",
                portfolio_path=pdf,
                email_images_dir=Path(tmp) / "missing_dir",
                smtp_host="smtp.mcna.vn",
                smtp_port=465,
                smtp_username="cskh@mcna.vn",
                smtp_password="secret",
            )
            lead = {
                "company": "ABC",
                "topic": "Copilot",
                "url": "https://abc.vn",
                "contact_email": "hr@abc.vn",
            }

            with patch.object(emailer.smtplib, "SMTP_SSL") as mock_ssl:
                mock_ssl.return_value.__enter__.return_value.send_message.return_value = {}
                emailer.send_portfolio(settings, lead)
                mock_ssl.assert_called_once()

    def test_preview_mode_uses_data_uri_images(self) -> None:
        with TemporaryDirectory() as tmp:
            img_dir = Path(tmp)
            (img_dir / "01.png").write_bytes(_TINY_PNG)
            images = load_training_images(img_dir)
            html_out = render_landing_page_html(
                company="Công ty ABC",
                topic="ChatGPT",
                reference_url="https://abc.vn",
                portfolio_filename="mcna-portfolio.pdf",
                images=images,
                preview_mode=True,
            )
            self.assertIn("data:image/png;base64,", html_out)


if __name__ == "__main__":
    unittest.main()
