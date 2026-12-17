"""Unit & integration tests for Crawler, Content Processing, and Pipeline Orchestrator.

Uses saved HTML fixtures (no external network calls required) aligned with T06 Section 7.
"""

from __future__ import annotations

import asyncio
import unittest

from app.contracts import AttachmentMeta, CompanyTarget, CrawledPage, CrawlerConfig
from app.crawling.crawler import WebsiteCrawler, extract_links, looks_like_js_only_spa
from app.crawling.robots import RobotsPolicy
from app.crawling.sitemap import parse_sitemap_xml
from app.crawling.upstream_adapter import is_third_party_or_junk_domain, looks_like_challenge
from app.crawling.url_priority import infer_page_type, is_attachment_url, score_url_priority
from app.extraction.content_processor import ContentProcessor
from app.pipeline.orchestrator import (
    InMemoryCheckpointStore,
    PipelineOrchestrator,
    serialize_run_output,
)

FIXTURE_TRAINING_HTML = """<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="utf-8" />
  <title>Thông báo tìm đối tác đào tạo Power BI &amp; AI - Công ty ABC</title>
  <link rel="canonical" href="https://abc.vn/tin-tuc/tim-doi-tac-dao-tao-power-bi" />
  <meta property="og:updated_time" content="2026-12-10T08:00:00+07:00" />
  <script type="application/ld+json">
    {"@context": "https://schema.org", "@type": "NewsArticle", "datePublished": "2026-11-20T09:00:00+07:00"}
  </script>
</head>
<body>
  <nav>Trang chủ | Giới thiệu | Sản phẩm | Liên hệ</nav>
  <main>
    <article>
      <h1>Thông báo mời chào giá đối tác đào tạo Power BI và Generative AI</h1>
      <p>Công ty ABC đang tìm kiếm đơn vị đào tạo bên ngoài để triển khai chương trình nâng cao năng lực phân tích dữ liệu với Power BI, SQL và Generative AI cho 50 nhân sự khối vận hành trong Quý 1/2027.</p>
      <p>Các đơn vị quan tâm vui lòng xem hồ sơ yêu cầu đính kèm và gửi đề xuất trước ngày 30/12/2026.</p>
      <a href="/files/ho-so-moi-thau-dao-tao-ai.pdf">Tải hồ sơ mời thầu (PDF)</a>
    </article>
  </main>
  <footer>Bản quyền 2026 Công ty ABC. Khóa học miễn phí quảng cáo footer.</footer>
</body>
</html>
"""

FIXTURE_UPDATED_ONLY_HTML = """<!DOCTYPE html>
<html lang="vi">
<head>
  <title>Học viện nội bộ ABC</title>
  <meta property="og:updated_time" content="2026-12-14T10:00:00+07:00" />
</head>
<body>
  <main>
    <h1>Học viện nội bộ</h1>
    <p>Học viện nội bộ công ty xây dựng lộ trình phát triển năng lực số, dữ liệu và quản trị hiện đại cho toàn bộ cán bộ nhân viên tại Việt Nam nhằm đáp ứng mục tiêu tăng trưởng bền vững.</p>
  </main>
</body>
</html>
"""

FIXTURE_SPA_SHELL_HTML = """<!DOCTYPE html>
<html>
<head><title>App</title></head>
<body>
  <div id="root"></div>
  <script src="/static/bundle.js"></script>
</body>
</html>
"""

FIXTURE_CLOUDFLARE_HTML = """<!DOCTYPE html>
<html>
<head><title>Just a moment...</title></head>
<body>Checking your browser before accessing the site. cf-browser-verification</body>
</html>
"""


class TestUpstreamAndUrlPriority(unittest.TestCase):
    def test_vietnam_third_party_domains_filtered(self) -> None:
        self.assertTrue(is_third_party_or_junk_domain("masothue.com"))
        self.assertTrue(is_third_party_or_junk_domain("www.topcv.vn"))
        self.assertTrue(is_third_party_or_junk_domain("facebook.com"))
        self.assertFalse(is_third_party_or_junk_domain("fpt.com.vn"))

    def test_url_priority_prefers_training_and_rfp(self) -> None:
        p_training = score_url_priority("https://abc.vn/dao-tao/chuong-trinh-ai")
        p_rfp = score_url_priority("https://abc.vn/thong-bao/moi-thau-dao-tao")
        p_about = score_url_priority("https://abc.vn/gioi-thieu")
        p_random = score_url_priority("https://abc.vn/san-pham/may-in-123")
        self.assertGreater(p_training, p_about)
        self.assertGreater(p_rfp, p_about)
        self.assertGreater(p_about, p_random)

    def test_infer_page_type(self) -> None:
        self.assertEqual(infer_page_type("https://abc.vn/dao-tao-noi-bo"), "training")
        self.assertEqual(infer_page_type("https://abc.vn/tuyen-dung/data-analyst"), "careers")
        self.assertEqual(infer_page_type("https://abc.vn/san-pham/ai-platform"), "products")
        self.assertEqual(infer_page_type("https://abc.vn/tin-tuc/chuyen-doi-so"), "news")
        self.assertEqual(infer_page_type("https://abc.vn/gioi-thieu"), "about")

    def test_attachment_detection(self) -> None:
        self.assertTrue(is_attachment_url("https://abc.vn/files/rfp.pdf"))
        self.assertTrue(is_attachment_url("https://abc.vn/docs/yeu-cau.docx"))
        self.assertFalse(is_attachment_url("https://abc.vn/tin-tuc/dao-tao"))


class TestRobotsAndSitemap(unittest.TestCase):
    def test_robots_disallow_and_crawl_delay(self) -> None:
        robots_txt = """
        User-agent: *
        Disallow: /private/
        Crawl-delay: 3
        """
        policy = RobotsPolicy(robots_txt, user_agent="SellbirdB2BTrainingRadar/0.1")
        self.assertTrue(policy.is_allowed("https://abc.vn/tin-tuc/dao-tao"))
        self.assertFalse(policy.is_allowed("https://abc.vn/private/internal"))
        self.assertEqual(policy.crawl_delay(), 3.0)

    def test_sitemap_urlset_and_index(self) -> None:
        urlset = """<?xml version="1.0" encoding="UTF-8"?>
        <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://abc.vn/dao-tao</loc></url>
          <url><loc>https://abc.vn/tin-tuc/ai</loc></url>
        </urlset>"""
        res = parse_sitemap_xml(urlset)
        self.assertEqual(res.urls, ["https://abc.vn/dao-tao", "https://abc.vn/tin-tuc/ai"])
        self.assertEqual(res.child_sitemaps, [])


class TestContentProcessor(unittest.TestCase):
    def setUp(self) -> None:
        self.processor = ContentProcessor()

    def test_training_page_extraction_and_boilerplate_removal(self) -> None:
        links, attachments = extract_links(FIXTURE_TRAINING_HTML, "https://abc.vn/tin-tuc/tim-doi-tac-dao-tao-power-bi")
        self.assertEqual(len(attachments), 1)
        self.assertEqual(attachments[0].url, "https://abc.vn/files/ho-so-moi-thau-dao-tao-ai.pdf")
        self.assertEqual(attachments[0].filename, "ho-so-moi-thau-dao-tao-ai.pdf")
        self.assertEqual(attachments[0].file_ext, "pdf")
        self.assertEqual(attachments[0].anchor_text, "Tải hồ sơ mời thầu (PDF)")

        crawled = CrawledPage(
            company_id="comp_abc",
            url="https://abc.vn/tin-tuc/tim-doi-tac-dao-tao-power-bi?utm_source=google",
            canonical_url="https://abc.vn/tin-tuc/tim-doi-tac-dao-tao-power-bi",
            http_status=200,
            raw_html=FIXTURE_TRAINING_HTML,
            discovered_attachments=attachments,
        )
        processed = self.processor.process(crawled, normalized_domain="abc.vn")

        self.assertEqual(processed.canonical_url, "https://abc.vn/tin-tuc/tim-doi-tac-dao-tao-power-bi")
        self.assertEqual(processed.published_at, "2026-11-20")  # JSON-LD datePublished, NOT og:updated_time!
        self.assertIn("Power BI", processed.clean_text)
        self.assertNotIn("quảng cáo footer", processed.clean_text)
        self.assertNotIn("Trang chủ | Giới thiệu", processed.clean_text)
        self.assertEqual(processed.language, "vi")
        self.assertEqual(processed.page_type, "training")
        self.assertFalse(processed.low_context)
        self.assertFalse(processed.truncated)
        self.assertEqual(processed.unprocessed_char_count, 0)
        self.assertEqual(processed.processing_status, "processed")
        self.assertGreaterEqual(len(processed.chunks), 1)
        # Verify exact chunk offset matches clean_text slice
        first_chunk = processed.chunks[0]
        self.assertEqual(processed.clean_text[first_chunk.char_start:first_chunk.char_end], first_chunk.text)
        self.assertTrue(len(processed.content_hash) == 64)
        self.assertEqual(processed.discovered_attachments[0].file_ext, "pdf")

    def test_chunking_limits_and_truncation_tracking(self) -> None:
        long_paragraphs = "".join(
            f"<p>Đoạn {i}: Doanh nghiệp triển khai chương trình đào tạo Power BI và AI cho nhân sự nội bộ.</p>"
            for i in range(1, 25)
        )
        long_html = f"<html><head><title>Long</title></head><body><main><h1>Đào tạo</h1>{long_paragraphs}</main></body></html>"
        crawled = CrawledPage(
            company_id="comp_abc",
            url="https://abc.vn/dao-tao/ke-hoach-nam",
            canonical_url="https://abc.vn/dao-tao/ke-hoach-nam",
            http_status=200,
            raw_html=long_html,
        )
        small_processor = ContentProcessor(max_chunk_chars=250, max_chunks_per_page=3)
        processed = small_processor.process(crawled, normalized_domain="abc.vn")

        self.assertEqual(len(processed.chunks), 3)
        self.assertTrue(processed.truncated)
        self.assertGreater(processed.unprocessed_char_count, 0)
        self.assertEqual(processed.processing_status, "partial_truncated")
        for c in processed.chunks:
            self.assertEqual(processed.clean_text[c.char_start:c.char_end], c.text)

    def test_og_updated_time_never_used_as_published_at(self) -> None:
        crawled = CrawledPage(
            company_id="comp_abc",
            url="https://abc.vn/hoc-vien",
            canonical_url="https://abc.vn/hoc-vien",
            http_status=200,
            raw_html=FIXTURE_UPDATED_ONLY_HTML,
        )
        processed = self.processor.process(crawled, normalized_domain="abc.vn")
        self.assertIsNone(processed.published_at)
        self.assertEqual(processed.page_type, "training")

    def test_spa_and_challenge_detection(self) -> None:
        self.assertTrue(looks_like_js_only_spa(FIXTURE_SPA_SHELL_HTML))
        self.assertFalse(looks_like_js_only_spa(FIXTURE_TRAINING_HTML))
        self.assertTrue(looks_like_challenge(FIXTURE_CLOUDFLARE_HTML, 403))


class _FakeCrawler(WebsiteCrawler):
    """Offline crawler stub returning deterministic fixtures for orchestrator tests."""

    def __init__(self, responses: dict[str, list[CrawledPage] | Exception]) -> None:
        super().__init__(CrawlerConfig(crawl_delay_seconds=0.0))
        self._responses = responses

    async def crawl_company(self, target: CompanyTarget) -> list[CrawledPage]:
        res = self._responses[target.company_id]
        if isinstance(res, Exception):
            raise res
        return res


class TestPipelineOrchestrator(unittest.TestCase):
    def test_error_isolation_and_idempotency(self) -> None:
        page_ok = CrawledPage(
            company_id="comp_1",
            url="https://abc.vn/tin-tuc/tim-doi-tac-dao-tao-power-bi",
            canonical_url="https://abc.vn/tin-tuc/tim-doi-tac-dao-tao-power-bi",
            http_status=200,
            raw_html=FIXTURE_TRAINING_HTML,
        )
        page_spa = CrawledPage(
            company_id="comp_1",
            url="https://abc.vn/app",
            canonical_url="https://abc.vn/app",
            http_status=200,
            raw_html=FIXTURE_SPA_SHELL_HTML,
            crawl_status="js_rendered_skipped",
        )
        store = InMemoryCheckpointStore()
        crawler = _FakeCrawler(
            {
                "comp_1": [page_ok, page_spa],
                "comp_2": RuntimeError("Simulated domain failure"),
            }
        )
        orchestrator = PipelineOrchestrator(crawler=crawler, checkpoint_store=store)
        targets = [
            CompanyTarget(
                company_id="comp_1",
                company_name="ABC",
                normalized_domain="abc.vn",
                official_url="https://abc.vn",
            ),
            CompanyTarget(
                company_id="comp_2",
                company_name="Broken Co",
                normalized_domain="broken.vn",
                official_url="https://broken.vn",
            ),
        ]

        # First run: comp_1 succeeds, comp_2 fails -> partial run (fault isolated)
        summary1, pages1 = asyncio.run(orchestrator.run_batch(targets, scan_run_id="run_1"))
        self.assertEqual(summary1.status, "partial")
        self.assertEqual(summary1.companies_succeeded, 1)
        self.assertEqual(summary1.companies_failed, 1)
        self.assertEqual(summary1.pages_processed, 1)
        self.assertEqual(summary1.pages_js_skipped, 1)
        self.assertEqual(len(pages1), 1)

        # Second run with new run_id & identical HTML + same detection_version: skipped!
        summary2, pages2 = asyncio.run(orchestrator.run_batch([targets[0]], scan_run_id="run_2"))
        self.assertEqual(summary2.status, "completed")
        self.assertEqual(summary2.pages_processed, 0)
        self.assertEqual(summary2.pages_unchanged, 1)
        self.assertEqual(len(pages2), 0)

        # Resume same scan_run_id="run_1" after comp_2 is fixed: comp_1 skipped, comp_2 runs!
        crawler._responses["comp_2"] = [
            CrawledPage(
                company_id="comp_2",
                url="https://broken.vn/hoc-vien",
                canonical_url="https://broken.vn/hoc-vien",
                http_status=200,
                raw_html=FIXTURE_UPDATED_ONLY_HTML,
            )
        ]
        summary_resume, pages_resume = asyncio.run(orchestrator.run_batch(targets, scan_run_id="run_1"))
        self.assertEqual(summary_resume.status, "completed")
        self.assertEqual(summary_resume.companies_skipped_resumed, 1)
        self.assertEqual(summary_resume.companies_attempted, 1)
        self.assertEqual(summary_resume.companies_succeeded, 1)
        self.assertEqual(len(pages_resume), 1)

    def test_versioned_reprocessing_and_detector_json_output(self) -> None:
        page_ok = CrawledPage(
            company_id="comp_1",
            url="https://abc.vn/tin-tuc/tim-doi-tac-dao-tao-power-bi",
            canonical_url="https://abc.vn/tin-tuc/tim-doi-tac-dao-tao-power-bi",
            http_status=200,
            raw_html=FIXTURE_TRAINING_HTML,
        )
        store = InMemoryCheckpointStore()
        crawler = _FakeCrawler({"comp_1": [page_ok]})
        target = CompanyTarget(
            company_id="comp_1",
            company_name="ABC",
            normalized_domain="abc.vn",
            official_url="https://abc.vn",
        )

        def fake_detector(page):
            quote = next(p for p in page.paragraphs if "đang tìm kiếm đơn vị" in p)
            start = page.clean_text.index(quote)
            return {
                "schema_version": "detection-output-v1",
                "detection_version": page.detection_version,
                "company_id": page.company_id, "page_id": page.page_id,
                "source_url": page.canonical_url, "content_hash": page.content_hash,
                "processing_status": "classified", "truncated": page.truncated,
                "unprocessed_char_count": page.unprocessed_char_count,
                "chunk_results": [{"chunk_index": c.chunk_index, "processing_status": "classified", "error_code": None}
                                  for c in page.chunks],
                "signals": [{
                    "intent": "looking_for_provider", "demand_status": "unknown",
                    "business_role": "buyer", "qualification": "direct_demand",
                    "topics": ["TOP03", "TOP04"], "evidence_text": quote,
                    "evidence_start": start, "evidence_end": start + len(quote),
                    "chunk_indexes": [0], "evidence_validated": True,
                    "classification_source": "rules", "confidence": None,
                    "confidence_method": "not_calibrated", "review_status": "needs_review",
                    "review_reasons": ["status_policy_unresolved"], "reason": "Synthetic integration fixture.",
                }], "errors": [],
            }

        orch_v1 = PipelineOrchestrator(
            crawler=crawler,
            checkpoint_store=store,
            detector=fake_detector,
            detection_version="rules-v1",
        )
        summary_v1, pages_v1 = asyncio.run(orch_v1.run_batch([target], scan_run_id="run_v1"))
        self.assertEqual(summary_v1.pages_processed, 1)
        self.assertEqual(pages_v1[0].processing_status, "classified")
        self.assertEqual(pages_v1[0].detection_version, "rules-v1")
        self.assertEqual(pages_v1[0].detection_output["signals"][0]["intent"], "looking_for_provider")
        self.assertEqual(pages_v1[0].chunks[0].processing_status, "classified")

        # Upgrading detection_version -> forces reprocessing even though content_hash is unchanged!
        orch_v2 = PipelineOrchestrator(
            crawler=crawler,
            checkpoint_store=store,
            detector=fake_detector,
            detection_version="rules-v2",
        )
        summary_v2, pages_v2 = asyncio.run(orch_v2.run_batch([target], scan_run_id="run_v2"))
        self.assertEqual(summary_v2.pages_reprocessed, 1)
        self.assertEqual(summary_v2.pages_unchanged, 0)
        self.assertEqual(pages_v2[0].detection_version, "rules-v2")

        # Verify JSON output helper serializes cleanly
        json_text = serialize_run_output(summary_v2, pages_v2)
        self.assertIn("looking_for_provider", json_text)
        self.assertIn("rules-v2", json_text)


class TestSafetyAndDateValidation(unittest.TestCase):
    def test_future_and_invalid_dates_rejected(self) -> None:
        from datetime import date
        from app.extraction.content_processor import _extract_iso_date

        ref = date(2026, 12, 17)
        self.assertEqual(_extract_iso_date("2026-11-20T09:00:00Z", reference_date=ref), "2026-11-20")
        self.assertEqual(_extract_iso_date("2026-12-17", reference_date=ref), "2026-12-17")
        # +1 day tolerance for UTC+7..UTC+14 vs UTC
        self.assertEqual(_extract_iso_date("2026-12-18", reference_date=ref), "2026-12-18")
        # Future dates rejected
        self.assertIsNone(_extract_iso_date("2026-12-25", reference_date=ref))
        self.assertIsNone(_extract_iso_date("2029-05-01", reference_date=ref))
        # Invalid calendar dates rejected
        self.assertIsNone(_extract_iso_date("2026-02-30", reference_date=ref))
        self.assertIsNone(_extract_iso_date("1999-12-31", reference_date=ref))

    def test_ssrf_blocks_private_loopback_and_metadata_ips(self) -> None:
        from app.crawling.upstream_adapter import UnsafeURLError, public_http_client

        async def _check() -> None:
            async with public_http_client(timeout=2.0) as client:
                for url in (
                    "http://127.0.0.1/",
                    "http://169.254.169.254/latest/meta-data/",
                    "http://192.168.1.1/",
                    "http://10.0.0.1/",
                ):
                    with self.assertRaises(UnsafeURLError):
                        await client.get(url)

        asyncio.run(_check())

    def test_retry_policy_skips_403_404_and_retries_503(self) -> None:
        import httpx

        calls: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            calls.append(request.url.path)
            if request.url.path == "/forbidden":
                return httpx.Response(403, request=request)
            if request.url.path == "/missing":
                return httpx.Response(404, request=request)
            return httpx.Response(503, request=request)

        crawler = WebsiteCrawler(CrawlerConfig(max_retries=1, crawl_delay_seconds=0.0))

        async def _run() -> None:
            transport = httpx.MockTransport(handler)
            async with httpx.AsyncClient(transport=transport) as client:
                _, _, s403 = await crawler._fetch_with_retry(client, "https://abc.vn/forbidden")
                _, _, s404 = await crawler._fetch_with_retry(client, "https://abc.vn/missing")
                _, _, s503 = await crawler._fetch_with_retry(client, "https://abc.vn/flaky")
                self.assertEqual(s403, "http_error")
                self.assertEqual(s404, "http_error")
                self.assertEqual(s503, "ok")

        asyncio.run(_run())
        self.assertEqual(calls.count("/forbidden"), 1)
        self.assertEqual(calls.count("/missing"), 1)
        self.assertEqual(calls.count("/flaky"), 2)

    def test_robots_sitemaps_and_config_from_env(self) -> None:
        from unittest import mock

        robots_txt = """
        User-agent: *
        Disallow: /admin/
        Sitemap: https://abc.vn/sitemap_index.xml
        Sitemap: https://abc.vn/wp-sitemap.xml # inline comment
        Sitemap: https://abc.vn/sitemap_index.xml
        """
        policy = RobotsPolicy(robots_txt)
        self.assertEqual(
            policy.sitemaps(),
            ["https://abc.vn/sitemap_index.xml", "https://abc.vn/wp-sitemap.xml"],
        )

        with mock.patch.dict(
            "os.environ",
            {
                "MAX_PAGES_PER_DOMAIN": "20",
                "REQUEST_TIMEOUT_SECONDS": "12.5",
                "CRAWL_DELAY_SECONDS": "2.0",
                "CRAWLER_USER_AGENT": "CustomBot/1.0",
            },
            clear=False,
        ):
            cfg = CrawlerConfig.from_env()
            self.assertEqual(cfg.max_pages_per_domain, 20)
            self.assertEqual(cfg.request_timeout_seconds, 12.5)
            self.assertEqual(cfg.crawl_delay_seconds, 2.0)
            self.assertEqual(cfg.user_agent, "CustomBot/1.0")

    def test_streaming_aborts_oversized_response(self) -> None:
        import httpx

        def handler(request: httpx.Request) -> httpx.Response:
            if request.url.path == "/huge-header":
                return httpx.Response(200, headers={"content-length": "9999999"}, content=b"x", request=request)
            return httpx.Response(200, content=b"a" * 70000, request=request)

        crawler = WebsiteCrawler(CrawlerConfig(max_response_bytes=65536, max_retries=0))

        async def _run() -> None:
            async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
                r1, _, s1 = await crawler._fetch_with_retry(client, "https://abc.vn/huge-header")
                r2, _, s2 = await crawler._fetch_with_retry(client, "https://abc.vn/huge-body")
                self.assertIsNone(r1)
                self.assertEqual(s1, "too_large")
                self.assertIsNone(r2)
                self.assertEqual(s2, "too_large")

        asyncio.run(_run())


if __name__ == "__main__":
    unittest.main()
