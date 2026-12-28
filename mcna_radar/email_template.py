"""HTML Landing-Page email template builder for MCNA B2B Training outreach.

Uses table-based layout + inline CSS for broad compatibility with Gmail, Outlook,
and Apple Mail. Supports inline CID images from `data/email_images/` (or data URIs
for local browser preview).
"""

from __future__ import annotations

import base64
import html
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, urlsplit

ALLOWED_IMAGE_EXTS: frozenset[str] = frozenset({".png", ".jpg", ".jpeg", ".webp", ".gif"})
MAX_INLINE_IMAGES = 3
MAX_IMAGE_BYTES = 3 * 1024 * 1024  # 3 MB per image


@dataclass(frozen=True)
class InlineImage:
    cid: str
    filename: str
    maintype: str
    subtype: str
    data: bytes
    caption: str


def _safe_http_url(url: str) -> str:
    raw = (url or "").strip()
    try:
        parsed = urlsplit(raw)
    except ValueError:
        return ""
    if parsed.scheme.lower() in ("http", "https") and parsed.netloc:
        return raw
    return ""


DEFAULT_LOGO_PATH = Path(__file__).resolve().parent / "assets" / "mcna-logo.png"


def load_brand_logo(logo_path: Path | None = None) -> InlineImage | None:
    """Load the official MCNA brand logo PNG for inline CID / data-URI embedding."""
    path = logo_path or DEFAULT_LOGO_PATH
    if not path.is_file():
        return None
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    if not raw or len(raw) > MAX_IMAGE_BYTES:
        return None
    mime, _ = mimetypes.guess_type(path.name)
    if not mime or not mime.startswith("image/"):
        maintype, subtype = "image", "png"
    else:
        maintype, subtype = mime.split("/", 1)
    return InlineImage(
        cid="mcna-brand-logo@mcna.vn",
        filename=path.name,
        maintype=maintype,
        subtype=subtype,
        data=raw,
        caption="MCNA Technology School",
    )


def load_training_images(
    images_dir: Path | None,
    *,
    max_images: int = MAX_INLINE_IMAGES,
) -> list[InlineImage]:
    """Load up to `max_images` corporate training photos from `data/email_images/`."""
    if images_dir is None or not images_dir.is_dir():
        return []

    default_captions = (
        "Đào tạo AI & Dữ liệu thực chiến tại doanh nghiệp",
        "Thực hành trực tiếp trên bài toán & dữ liệu thật",
        "Hoàn thành khóa học & cấp chứng nhận MCNA",
    )
    loaded: list[InlineImage] = []
    files = sorted(
        (p for p in images_dir.iterdir() if p.is_file() and p.suffix.lower() in ALLOWED_IMAGE_EXTS),
        key=lambda p: p.name.lower(),
    )

    for idx, path in enumerate(files[:max_images], start=1):
        try:
            raw = path.read_bytes()
        except OSError:
            continue
        if not raw or len(raw) > MAX_IMAGE_BYTES:
            continue
        mime, _ = mimetypes.guess_type(path.name)
        if not mime or not mime.startswith("image/"):
            ext = path.suffix.lower().lstrip(".")
            subtype = "jpeg" if ext == "jpg" else ext
            maintype = "image"
        else:
            maintype, subtype = mime.split("/", 1)
        caption = default_captions[idx - 1] if idx <= len(default_captions) else path.stem
        loaded.append(
            InlineImage(
                cid=f"mcna-training-{idx}@mcna.vn",
                filename=path.name,
                maintype=maintype,
                subtype=subtype,
                data=raw,
                caption=caption,
            )
        )
    return loaded


def _render_gallery_html(images: list[InlineImage], *, preview_mode: bool) -> str:
    if not images:
        return (
            '<tr><td style="padding:0 32px 24px 32px;">'
            '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
            'style="background:#F0F9FF;border:1px dashed #009FBD;border-radius:10px;">'
            '<tr><td style="padding:20px;text-align:center;font-family:Arial,Helvetica,sans-serif;'
            'font-size:13px;color:#0369A1;line-height:1.5;">'
            '<strong>Khu vực Hình ảnh Đào tạo Doanh nghiệp MCNA</strong><br/>'
            'Thêm 2–3 ảnh đào tạo thực tế (.jpg/.png) vào thư mục <code>data/email_images/</code> '
            'để tự động hiển thị tại đây.'
            "</td></tr></table></td></tr>"
        )

    def img_src(img: InlineImage) -> str:
        if preview_mode:
            b64 = base64.b64encode(img.data).decode("ascii")
            return f"data:{img.maintype}/{img.subtype};base64,{b64}"
        return f"cid:{img.cid}"

    hero = images[0]
    hero_block = (
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom:12px;">'
        '<tr><td style="border-radius:10px;overflow:hidden;border:1px solid #E2E8F0;background:#F8FAFC;">'
        f'<img src="{img_src(hero)}" alt="{html.escape(hero.caption)}" '
        'style="display:block;width:100%;max-width:100%;height:auto;border:0;" />'
        f'<div style="padding:8px 12px;font-family:Arial,Helvetica,sans-serif;font-size:12px;'
        f'color:#475569;text-align:center;">{html.escape(hero.caption)}</div>'
        "</td></tr></table>"
    )

    extra_block = ""
    if len(images) >= 2:
        cells = []
        sub_images = images[1:3]
        col_width = "50%" if len(sub_images) == 2 else "100%"
        for idx, img in enumerate(sub_images):
            pad = "padding-right:6px;" if (len(sub_images) == 2 and idx == 0) else (
                "padding-left:6px;" if (len(sub_images) == 2 and idx == 1) else ""
            )
            cells.append(
                f'<td class="stack-col" width="{col_width}" valign="top" style="{pad}">'
                '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
                'style="border-radius:8px;overflow:hidden;border:1px solid #E2E8F0;background:#F8FAFC;">'
                '<tr><td>'
                f'<img class="sub-img" src="{img_src(img)}" alt="{html.escape(img.caption)}" '
                'style="display:block;width:100%;height:176px;object-fit:cover;border:0;" />'
                f'<div style="padding:8px 10px;font-family:Arial,Helvetica,sans-serif;font-size:11px;'
                f'color:#475569;text-align:center;">{html.escape(img.caption)}</div>'
                "</td></tr></table></td>"
            )
        extra_block = (
            '<table role="presentation" width="100%" cellspacing="0" cellpadding="0">'
            f"<tr>{''.join(cells)}</tr></table>"
        )

    return (
        '<tr><td class="section-pad" style="padding:0 32px 24px 32px;">'
        '<div style="font-family:Arial,Helvetica,sans-serif;font-size:12px;font-weight:700;'
        'letter-spacing:0.08em;text-transform:uppercase;color:#009FBD;margin-bottom:10px;">'
        "HÌNH ẢNH ĐÀO TẠO DOANH NGHIỆP THỰC TẾ"
        "</div>"
        f"{hero_block}{extra_block}"
        "</td></tr>"
    )


def render_landing_page_html(
    *,
    company: str,
    topic: str,
    reference_url: str,
    portfolio_filename: str,
    reply_email: str = "cskh@mcna.vn",
    images: list[InlineImage] | None = None,
    logo: InlineImage | None = None,
    preview_mode: bool = False,
) -> str:
    """Render an executive, table-based HTML landing page email for MCNA B2B outreach."""
    safe_company = html.escape(company.strip())
    safe_topic = html.escape(topic.strip())
    safe_portfolio = html.escape(portfolio_filename.strip() or "MCNA-Portfolio.pdf")
    safe_reply = html.escape(reply_email.strip() or "cskh@mcna.vn")
    clean_ref = _safe_http_url(reference_url)

    logo_src = ""
    if logo is not None:
        if preview_mode:
            logo_b64 = base64.b64encode(logo.data).decode("ascii")
            logo_src = f"data:{logo.maintype}/{logo.subtype};base64,{logo_b64}"
        else:
            logo_src = f"cid:{logo.cid}"

    hero_logo_cell = ""
    footer_logo_cell = ""
    if logo_src:
        hero_logo_cell = (
            '<td width="46" valign="middle" style="padding-right:12px;">'
            '<div style="display:inline-block;background:#FFFFFF;border-radius:8px;padding:6px;">'
            f'<img src="{logo_src}" alt="MCNA" width="32" style="display:block;width:32px;height:auto;border:0;" />'
            "</div></td>"
        )
        footer_logo_cell = (
            '<td width="38" valign="top" style="padding-right:10px;">'
            f'<img src="{logo_src}" alt="MCNA" width="28" style="display:block;width:28px;height:auto;border:0;" />'
            "</td>"
        )

    gallery_html = _render_gallery_html(images or [], preview_mode=preview_mode)

    # Keep outbound HTTP links out of cold B2B emails to avoid enterprise IT spam filters.
    _ = clean_ref

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>MCNA Technology School — Đề xuất đào tạo {safe_topic}</title>
  <style>
    @media only screen and (max-width: 600px) {{
      .outer-pad {{ padding: 12px 8px !important; }}
      .hero-pad {{ padding: 24px 20px !important; }}
      .section-pad {{ padding: 0 20px 20px 20px !important; }}
      .greeting-pad {{ padding: 22px 20px 18px 20px !important; }}
      .footer-pad {{ padding: 18px 20px !important; }}
      .hero-title {{ font-size: 21px !important; }}
      .stack-col {{ display: block !important; width: 100% !important; padding: 0 0 12px 0 !important; box-sizing: border-box !important; }}
      .card-desc {{ font-size: 13px !important; }}
      .sub-img {{ height: auto !important; }}
      .cta-btn {{ display: block !important; width: 100% !important; box-sizing: border-box !important; margin: 6px 0 !important; }}
    }}
  </style>
</head>
<body style="margin:0;padding:0;background-color:#F1F5F9;-webkit-font-smoothing:antialiased;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color:#F1F5F9;">
    <tr>
      <td class="outer-pad" align="center" style="padding:24px 12px;">
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="width:100%;max-width:640px;table-layout:fixed;background-color:#FFFFFF;border-radius:14px;overflow:hidden;box-shadow:0 4px 20px rgba(5,24,63,0.08);">

          <!-- HERO BANNER -->
          <tr>
            <td class="hero-pad" style="background-color:#05183F;padding:30px 32px 28px 32px;border-bottom:4px solid #009FBD;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin-bottom:14px;">
                <tr>
                  {hero_logo_cell}
                  <td valign="middle">
                    <div style="font-family:Arial,Helvetica,sans-serif;font-size:13px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#22D3EE;line-height:1.3;">
                      MCNA TECHNOLOGY SCHOOL
                    </div>
                    <div style="font-family:Arial,Helvetica,sans-serif;font-size:11px;letter-spacing:0.06em;text-transform:uppercase;color:#94A3B8;margin-top:2px;">
                      Đào tạo &amp; Chuyển đổi số Doanh nghiệp B2B
                    </div>
                  </td>
                </tr>
              </table>
              <h1 class="hero-title" style="margin:0 0 12px 0;font-family:Arial,Helvetica,sans-serif;font-size:26px;line-height:1.3;font-weight:700;color:#FFFFFF;">
                Giải pháp đào tạo <span style="color:#22D3EE;">{safe_topic}</span> thực chiến dành cho {safe_company}
              </h1>
              <p style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.6;color:#CBD5E1;">
                Thiết kế lộ trình phù hợp theo bài toán thực tế, giúp đội ngũ nhân sự làm chủ công nghệ AI, Dữ liệu và Tự động hóa ngay trong công việc hằng ngày.
              </p>
            </td>
          </tr>

          <!-- PERSONALIZED GREETING -->
          <tr>
            <td class="greeting-pad" style="padding:26px 32px 20px 32px;">
              <p style="margin:0 0 10px 0;font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:1.6;color:#0F172A;">
                Kính gửi Quý Anh/Chị đại diện <strong>{safe_company}</strong>,
              </p>
              <p style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:1.7;color:#334155;">
                Nếu Quý Công ty đang tìm kiếm giải pháp nâng cao năng lực đội ngũ về <strong>{safe_topic}</strong>, <strong>MCNA Technology School</strong> trân trọng gửi kèm <strong>Hồ sơ năng lực (Portfolio)</strong> để Quý Anh/Chị tham khảo các chương trình đào tạo doanh nghiệp (AI, Dữ liệu, BI &amp; Tự động hóa) đã triển khai thực tế.
              </p>
            </td>
          </tr>

          <!-- CORPORATE TRAINING PHOTO GALLERY -->
          {gallery_html}

          <!-- 4 TRAINING PILLARS -->
          <tr>
            <td class="section-pad" style="padding:0 32px 24px 32px;">
              <div style="font-family:Arial,Helvetica,sans-serif;font-size:12px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:#009FBD;margin-bottom:12px;">
                CHƯƠNG TRÌNH ĐÀO TẠO TRỌNG TÂM TẠI MCNA
              </div>
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                <tr>
                  <td class="stack-col" width="50%" valign="top" style="padding:0 6px 12px 0;">
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#F8FAFC;border:1px solid #E2E8F0;border-left:3px solid #009FBD;border-radius:8px;">
                      <tr><td style="padding:14px;height:82px;vertical-align:top;">
                        <div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;font-weight:700;color:#05183F;margin-bottom:4px;">
                          AI, ChatGPT &amp; Copilot
                        </div>
                        <div class="card-desc" style="font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.5;color:#475569;">Ứng dụng AI tạo sinh &amp; Microsoft 365 Copilot nâng hiệu suất nhân sự, bảo mật dữ liệu nội bộ.</div>
                      </td></tr>
                    </table>
                  </td>
                  <td class="stack-col" width="50%" valign="top" style="padding:0 0 12px 6px;">
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#F8FAFC;border:1px solid #E2E8F0;border-left:3px solid #009FBD;border-radius:8px;">
                      <tr><td style="padding:14px;height:82px;vertical-align:top;">
                        <div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;font-weight:700;color:#05183F;margin-bottom:4px;">
                          Power BI &amp; Data Analytics
                        </div>
                        <div class="card-desc" style="font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.5;color:#475569;">Chuẩn hóa báo cáo tự động, trực quan hóa KPI bằng Power BI, SQL &amp; Python trên dữ liệu thật.</div>
                      </td></tr>
                    </table>
                  </td>
                </tr>
                <tr>
                  <td class="stack-col" width="50%" valign="top" style="padding:0 6px 0 0;">
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#F8FAFC;border:1px solid #E2E8F0;border-left:3px solid #05183F;border-radius:8px;">
                      <tr><td style="padding:14px;height:82px;vertical-align:top;">
                        <div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;font-weight:700;color:#05183F;margin-bottom:4px;">
                          Power Automate &amp; RPA
                        </div>
                        <div class="card-desc" style="font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.5;color:#475569;">Tự động hóa quy trình lặp, phê duyệt chứng từ và kết nối hệ thống, giảm thao tác thủ công.</div>
                      </td></tr>
                    </table>
                  </td>
                  <td class="stack-col" width="50%" valign="top" style="padding:0 0 0 6px;">
                    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#F8FAFC;border:1px solid #E2E8F0;border-left:3px solid #05183F;border-radius:8px;">
                      <tr><td style="padding:14px;height:82px;vertical-align:top;">
                        <div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;font-weight:700;color:#05183F;margin-bottom:4px;">
                          Chuyển đổi số thực chiến
                        </div>
                        <div class="card-desc" style="font-family:Arial,Helvetica,sans-serif;font-size:12px;line-height:1.5;color:#475569;">Khảo sát năng lực, thiết kế chương trình riêng theo đặc thù ngành và nghiệm thu đầu ra.</div>
                      </td></tr>
                    </table>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- 3 VALUE HIGHLIGHTS -->
          <tr>
            <td class="section-pad" style="padding:0 32px 24px 32px;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#05183F;border-radius:10px;">
                <tr>
                  <td width="33%" align="center" style="padding:16px 6px;border-right:1px solid #1E3A5F;">
                    <div style="font-family:Arial,Helvetica,sans-serif;font-size:17px;font-weight:700;color:#22D3EE;">Thực chiến</div>
                    <div style="font-family:Arial,Helvetica,sans-serif;font-size:11px;color:#E2E8F0;margin-top:4px;">Bài toán &amp; dữ liệu<br/>tại doanh nghiệp</div>
                  </td>
                  <td width="34%" align="center" style="padding:16px 6px;border-right:1px solid #1E3A5F;">
                    <div style="font-family:Arial,Helvetica,sans-serif;font-size:17px;font-weight:700;color:#22D3EE;">Customized</div>
                    <div style="font-family:Arial,Helvetica,sans-serif;font-size:11px;color:#E2E8F0;margin-top:4px;">Lộ trình riêng<br/>theo phòng ban</div>
                  </td>
                  <td width="33%" align="center" style="padding:16px 6px;">
                    <div style="font-family:Arial,Helvetica,sans-serif;font-size:17px;font-weight:700;color:#22D3EE;">In-house</div>
                    <div style="font-family:Arial,Helvetica,sans-serif;font-size:11px;color:#E2E8F0;margin-top:4px;">Bảo mật cao &amp;<br/>đồng hành sau khóa</div>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- PORTFOLIO ATTACHMENT & CTA -->
          <tr>
            <td class="section-pad" style="padding:0 32px 28px 32px;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#F0F9FF;border:1px solid #BAE6FD;border-radius:10px;">
                <tr>
                  <td style="padding:20px 20px;text-align:center;">
                    <div style="font-family:Arial,Helvetica,sans-serif;font-size:13px;font-weight:700;color:#05183F;margin-bottom:6px;">
                      &#128206; Tài liệu đính kèm trong email: <span style="color:#0284C7;">{safe_portfolio}</span>
                    </div>
                    <p style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:13px;color:#334155;line-height:1.5;">
                      Quý Anh/Chị có thể phản hồi trực tiếp email này để nhận đề xuất khung chương trình và lịch tư vấn.
                    </p>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- FOOTER -->
          <tr>
            <td class="footer-pad" style="background-color:#F8FAFC;padding:20px 32px;border-top:1px solid #E2E8F0;">
              <table role="presentation" width="100%" cellspacing="0" cellpadding="0">
                <tr>
                  {footer_logo_cell}
                  <td valign="top">
                    <p style="margin:0 0 4px 0;font-family:Arial,Helvetica,sans-serif;font-size:13px;font-weight:700;color:#05183F;">
                      MCNA Technology School
                    </p>
                    <p style="margin:0;font-family:Arial,Helvetica,sans-serif;font-size:12px;color:#475569;line-height:1.7;">
                      Email: {safe_reply} &nbsp;|&nbsp; Hotline: 0939.866.825 &nbsp;|&nbsp; Website: mcna.vn
                    </p>
                  </td>
                </tr>
              </table>
              <p style="margin:12px 0 0 0;font-family:Arial,Helvetica,sans-serif;font-size:11px;color:#94A3B8;line-height:1.5;">
                Nếu Quý Công ty không muốn nhận email giới thiệu tương tự từ MCNA, vui lòng phản hồi email này để chúng tôi ngừng gửi thông tin.
              </p>
            </td>
          </tr>

        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""
