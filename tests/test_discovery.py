"""Offline unit tests for Company Discovery (Tasks D02 & D03)."""

from __future__ import annotations

import asyncio
from pathlib import Path
import unittest

import httpx

from app.discovery import (
    DiscoveryConfig,
    DiscoveryQuery,
    SearchResultItem,
    SerperAPIError,
    SerperSearchProvider,
    build_company_id,
    discover_and_normalize,
    load_queries_config,
)
from app.discovery.verifier import normalize_and_dedup_results


class _FakeSearchProvider:
    def __init__(self, items: list[SearchResultItem]) -> None:
        self._items = items

    async def search(self, query: str, **kwargs) -> list[SearchResultItem]:
        return [item.model_copy(update={"discovery_query": query}) for item in self._items]


class TestDiscovery(unittest.TestCase):
    def test_load_queries_yml(self) -> None:
        cfg_path = Path(__file__).resolve().parents[1] / "config" / "queries.yml"
        cfg = load_queries_config(cfg_path)
        self.assertEqual(cfg.country, "vn")
        self.assertGreaterEqual(len(cfg.queries), 3)
        self.assertLessEqual(cfg.max_companies_per_run, 200)

    def test_filters_vn_third_party_and_deduplicates_domains(self) -> None:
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
        self.assertEqual(discovered[0].target.verification_status, "verified")

    def test_serper_missing_api_key_raises(self) -> None:
        provider = SerperSearchProvider(api_key="")
        with self.assertRaises(SerperAPIError):
            asyncio.run(provider.search("đào tạo AI doanh nghiệp"))

    def test_serper_mock_http_response(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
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

        async def _run():
            transport = httpx.MockTransport(handler)
            async with httpx.AsyncClient(transport=transport) as client:
                provider = SerperSearchProvider(api_key="test-key", client=client)
                cfg = DiscoveryConfig(
                    max_results_per_query=5,
                    max_companies_per_run=5,
                    queries=[DiscoveryQuery(id="q1", query="vinamilk data training")],
                )
                return await discover_and_normalize(provider, cfg)

        discovered = asyncio.run(_run())
        self.assertEqual(len(discovered), 1)
        self.assertEqual(discovered[0].target.normalized_domain, "vinamilk.com.vn")


if __name__ == "__main__":
    unittest.main()
