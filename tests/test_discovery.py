"""Offline unit tests for Company Discovery & Official Website Verification (Tasks D02 & D03)."""

from __future__ import annotations

import asyncio
from pathlib import Path
import unittest
from unittest.mock import patch

import httpx

from app.discovery import (
    DiscoveryConfig,
    DiscoveryQuery,
    SearchResultItem,
    SerperAPIError,
    SerperSearchProvider,
    build_company_id,
    discover_and_normalize,
    is_valid_http_url,
    load_queries_config,
    normalize_and_dedup_results,
    verify_company_website,
    verify_discovered_companies,
)


class TestDiscovery(unittest.TestCase):
    def test_default_verifier_constructs_and_closes_real_client_factory(self) -> None:
        from app.crawling.upstream_adapter import public_http_client
        created = []

        def factory(**kwargs):
            # Keep the real factory signature/behavior; only replace its network
            # transport. Injecting an AsyncClient here hid unsupported kwargs.
            client = public_http_client(**kwargs)
            created.append(client)
            return client

        def handler(request):
            return httpx.Response(200,headers={"content-type":"text/html"},
                text="<html><head><title>Example</title></head><body>Example</body></html>")

        candidate = normalize_and_dedup_results([
            SearchResultItem(title="Example",link="https://example.com/news")])[0]
        with patch("app.discovery.verifier.public_http_client",side_effect=factory), \
             patch("sellbird.public_http.PublicHTTPTransport",side_effect=lambda:httpx.MockTransport(handler)):
            single = asyncio.run(verify_company_website(candidate))
            batch = asyncio.run(verify_discovered_companies([candidate]))
        self.assertEqual(single.target.verification_status,"verified")
        self.assertEqual(batch[0].target.verification_status,"verified")
        self.assertEqual(len(created),2)
        self.assertTrue(all(client.follow_redirects and client.is_closed for client in created))

    def test_load_queries_yml(self) -> None:
        cfg_path = Path(__file__).resolve().parents[1] / "config" / "queries.yml"
        cfg = load_queries_config(cfg_path)
        self.assertEqual(cfg.country, "vn")
        self.assertGreaterEqual(len(cfg.queries), 3)
        self.assertLessEqual(cfg.max_companies_per_run, 200)

    def test_rejects_non_http_urls_before_normalization(self) -> None:
        self.assertFalse(is_valid_http_url("javascript:alert(1)"))
        self.assertFalse(is_valid_http_url("mailto:info@fpt.com.vn"))
        self.assertFalse(is_valid_http_url("ftp://files.fpt.com.vn/doc"))
        self.assertFalse(is_valid_http_url("fpt.com.vn"))
        self.assertTrue(is_valid_http_url("https://fpt.com.vn/vi"))
        self.assertTrue(is_valid_http_url("http://vng.com.vn"))

        raw_items = [
            SearchResultItem(title="JS", link="javascript:void(0)"),
            SearchResultItem(title="Mail", link="mailto:hr@fpt.com.vn"),
            SearchResultItem(title="FTP", link="ftp://fpt.com.vn/file.pdf"),
            SearchResultItem(title="Tập đoàn FPT", link="https://www.fpt.com.vn/vi"),
        ]
        discovered = normalize_and_dedup_results(raw_items, max_companies=10)
        self.assertEqual([d.target.normalized_domain for d in discovered], ["fpt.com.vn"])

    def test_filters_vn_third_party_dedups_and_defaults_unverified(self) -> None:
        raw_items = [
            SearchResultItem(
                title="Tập đoàn FPT - Đào tạo AI nội bộ",
                link="https://www.fpt.com.vn/tin-tuc/dao-tao-ai",
                industry="technology",
            ),
            SearchResultItem(
                title="FPT tuyển dụng",
                link="https://fpt.com.vn/tuyen-dung",
                industry="technology",
            ),
            SearchResultItem(
                title="Mã số thuế FPT",
                link="https://masothue.com/0101248141-cong-ty-co-phan-fpt",
                industry="technology",
            ),
            SearchResultItem(
                title="Việc làm Data Analyst - TopCV",
                link="https://www.topcv.vn/viec-lam/data-analyst",
                industry="technology",
            ),
            SearchResultItem(
                title="Facebook Page",
                link="https://www.facebook.com/fptcorp",
                industry="technology",
            ),
            SearchResultItem(
                title="Viettel Group | Chuyển đổi số",
                link="https://viettel.com.vn/vi/tin-tuc",
                industry="technology",
            ),
        ]

        discovered = normalize_and_dedup_results(raw_items, max_companies=10)
        domains = [d.target.normalized_domain for d in discovered]
        self.assertEqual(domains, ["fpt.com.vn", "viettel.com.vn"])
        self.assertEqual(discovered[0].target.company_id, build_company_id("fpt.com.vn"))
        self.assertEqual(discovered[0].target.official_url, "https://fpt.com.vn")
        # Must NOT auto-mark verified from SERP results alone
        self.assertTrue(all(d.target.verification_status == "unverified" for d in discovered))
        self.assertEqual(discovered[0].verification_reason, "pending_http_verification")

    def test_http_verification_accepts_official_and_rejects_invalid_cases(self) -> None:
        raw_items = [
            SearchResultItem(title="Tập đoàn Hòa Phát", link="https://hoaphat.com.vn/tin-tuc"),
            SearchResultItem(title="Challenge Corp", link="https://challenge-co.vn"),
            SearchResultItem(title="Parked Corp", link="https://parked-co.vn"),
            SearchResultItem(title="Broken Corp", link="https://broken-co.vn"),
            SearchResultItem(title="Unrelated Blog", link="https://random-xyz.vn"),
            SearchResultItem(title="Công ty XYZ", link="https://congtyabc.vn"),
            SearchResultItem(title="Redirect Junk", link="https://redirect-junk.vn"),
        ]
        candidates = normalize_and_dedup_results(raw_items, max_companies=10)

        def handler(request: httpx.Request) -> httpx.Response:
            host = request.url.host or ""
            if host == "hoaphat.com.vn":
                return httpx.Response(
                    200,
                    headers={"content-type": "text/html; charset=utf-8"},
                    text=(
                        '<html><head><meta property="og:site_name" content="Tập đoàn Hòa Phát" />'
                        "<title>Tập đoàn Hòa Phát - Trang chủ</title></head>"
                        "<body><h1>Hòa Phát</h1></body></html>"
                    ),
                )
            if host == "challenge-co.vn":
                return httpx.Response(
                    200,
                    headers={"content-type": "text/html"},
                    text="<html><head><title>Just a moment...</title></head><body>Checking your browser before accessing</body></html>",
                )
            if host == "parked-co.vn":
                return httpx.Response(
                    200,
                    headers={"content-type": "text/html"},
                    text="<html><head><title>parked-co.vn</title></head><body>This domain is for sale! Buy this domain now.</body></html>",
                )
            if host == "broken-co.vn":
                return httpx.Response(503, text="Service Unavailable")
            if host == "random-xyz.vn":
                return httpx.Response(
                    200,
                    headers={"content-type": "text/html"},
                    text="<html><head><title>Welcome to My Personal Cooking Recipes</title></head><body>Hello</body></html>",
                )
            if host == "congtyabc.vn":
                return httpx.Response(
                    200,
                    headers={"content-type": "text/html; charset=utf-8"},
                    text="<html><head><title>Công ty XYZ - Trang chủ</title></head><body>Xin chào</body></html>",
                )
            if host == "redirect-junk.vn":
                return httpx.Response(
                    302,
                    headers={"location": "https://www.facebook.com/somepage"},
                )
            if host == "www.facebook.com":
                return httpx.Response(200, headers={"content-type": "text/html"}, text="<html><title>Facebook</title></html>")
            return httpx.Response(404)

        async def _run():
            async with httpx.AsyncClient(
                transport=httpx.MockTransport(handler), follow_redirects=True
            ) as client:
                return await verify_discovered_companies(candidates, client=client)

        verified = asyncio.run(_run())
        by_domain = {c.target.normalized_domain: c for c in verified}

        self.assertEqual(by_domain["hoaphat.com.vn"].target.verification_status, "verified")
        self.assertEqual(by_domain["challenge-co.vn"].target.verification_status, "unverified")
        self.assertEqual(by_domain["challenge-co.vn"].verification_reason, "bot_challenge")
        self.assertEqual(by_domain["parked-co.vn"].target.verification_status, "unverified")
        self.assertEqual(by_domain["parked-co.vn"].verification_reason, "parked_or_for_sale_domain")
        self.assertEqual(by_domain["broken-co.vn"].target.verification_status, "unverified")
        self.assertEqual(by_domain["broken-co.vn"].verification_reason, "http_status_503")
        self.assertEqual(by_domain["random-xyz.vn"].target.verification_status, "unverified")
        self.assertEqual(by_domain["random-xyz.vn"].verification_reason, "brand_domain_mismatch")
        self.assertEqual(by_domain["congtyabc.vn"].target.verification_status, "unverified")
        self.assertEqual(by_domain["congtyabc.vn"].verification_reason, "brand_domain_mismatch")
        self.assertEqual(by_domain["redirect-junk.vn"].target.verification_status, "unverified")
        self.assertEqual(
            by_domain["redirect-junk.vn"].verification_reason,
            "redirected_to_third_party_or_junk",
        )

    def test_serper_missing_api_key_raises(self) -> None:
        provider = SerperSearchProvider(api_key="")
        with self.assertRaises(SerperAPIError):
            asyncio.run(provider.search("đào tạo AI doanh nghiệp"))

    def test_serper_mock_http_response_with_verification(self) -> None:
        def serper_handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.headers.get("X-API-KEY"), "test-key")
            return httpx.Response(
                200,
                json={
                    "organic": [
                        {
                            "title": "Vinamilk - Chương trình đào tạo Data",
                            "link": "https://www.vinamilk.com.vn/vi/tin-tuc",
                            "snippet": "Đào tạo nâng cao năng lực dữ liệu",
                            "position": 1,
                        }
                    ]
                },
            )

        def site_handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                headers={"content-type": "text/html; charset=utf-8"},
                text="<html><head><title>Vinamilk - Vươn cao Việt Nam</title></head><body>Vinamilk</body></html>",
            )

        async def _run():
            async with httpx.AsyncClient(transport=httpx.MockTransport(serper_handler)) as serper_client:
                async with httpx.AsyncClient(transport=httpx.MockTransport(site_handler)) as verify_client:
                    provider = SerperSearchProvider(api_key="test-key", client=serper_client)
                    cfg = DiscoveryConfig(
                        max_results_per_query=5,
                        max_companies_per_run=5,
                        queries=[DiscoveryQuery(id="q1", query="vinamilk data training")],
                    )
                    return await discover_and_normalize(provider, cfg, http_client=verify_client)

        discovered = asyncio.run(_run())
        self.assertEqual(len(discovered), 1)
        self.assertEqual(discovered[0].target.normalized_domain, "vinamilk.com.vn")
        self.assertEqual(discovered[0].target.verification_status, "verified")


if __name__ == "__main__":
    unittest.main()
