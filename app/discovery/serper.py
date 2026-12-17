"""Search provider protocol and Serper Google Search API adapter (Task D02)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol

import httpx
from pydantic import BaseModel, Field


SERPER_ENDPOINT = "https://google.serper.dev/search"


class SerperAPIError(RuntimeError):
    """Raised when Serper API key is missing or request fails."""


class DiscoveryQuery(BaseModel):
    """Single search query entry loaded from config/queries.yml."""

    id: str
    query: str
    industry: str = "general"
    language: str = "vi"
    country: str = "vn"


class DiscoveryConfig(BaseModel):
    """Bounded discovery settings to control Search API quota."""

    country: str = "vn"
    language: str = "vi"
    max_results_per_query: int = Field(default=10, ge=1, le=20)
    max_companies_per_run: int = Field(default=30, ge=1, le=200)
    queries: list[DiscoveryQuery] = Field(default_factory=list)


class SearchResultItem(BaseModel):
    """Normalized organic SERP item returned by any SearchProvider."""

    title: str = ""
    link: str
    snippet: str = ""
    position: int | None = None
    discovery_query: str = ""
    industry: str = "general"
    provider: str = "serper"


class SearchProvider(Protocol):
    """Pluggable search adapter interface so providers can be swapped without touching pipeline."""

    async def search(
        self,
        query: str,
        *,
        num: int = 10,
        gl: str = "vn",
        hl: str = "vi",
        industry: str = "general",
    ) -> list[SearchResultItem]:
        ...


class SerperSearchProvider:
    """Serper Google Search API adapter (reads SERPER_API_KEY from env, never hardcoded)."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        endpoint: str = SERPER_ENDPOINT,
        timeout_seconds: float = 15.0,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.api_key = (api_key if api_key is not None else os.getenv("SERPER_API_KEY", "")).strip()
        self.endpoint = endpoint
        self.timeout_seconds = timeout_seconds
        self._external_client = client

    async def search(
        self,
        query: str,
        *,
        num: int = 10,
        gl: str = "vn",
        hl: str = "vi",
        industry: str = "general",
    ) -> list[SearchResultItem]:
        if not self.api_key:
            raise SerperAPIError("SERPER_API_KEY is missing. Set it in .env or GitHub Secrets.")

        payload = {"q": query, "gl": gl, "hl": hl, "num": num}
        headers = {"X-API-KEY": self.api_key, "Content-Type": "application/json"}

        try:
            if self._external_client is not None:
                resp = await self._external_client.post(
                    self.endpoint, json=payload, headers=headers, timeout=self.timeout_seconds
                )
            else:
                async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                    resp = await client.post(self.endpoint, json=payload, headers=headers)
        except httpx.HTTPError as exc:
            raise SerperAPIError(f"Serper request failed: {exc}") from exc

        if resp.status_code >= 400:
            raise SerperAPIError(f"Serper HTTP {resp.status_code}: {resp.text[:200]}")

        data = resp.json()
        items: list[SearchResultItem] = []
        for idx, row in enumerate(data.get("organic", []), start=1):
            link = (row.get("link") or "").strip()
            if not link:
                continue
            items.append(
                SearchResultItem(
                    title=(row.get("title") or "").strip(),
                    link=link,
                    snippet=(row.get("snippet") or "").strip(),
                    position=row.get("position", idx),
                    discovery_query=query,
                    industry=industry,
                    provider="serper",
                )
            )
        return items


def load_queries_config(path: str | Path) -> DiscoveryConfig:
    """Load config/queries.yml using PyYAML if installed, or a minimal stdlib parser."""
    text = Path(path).read_text(encoding="utf-8")
    try:
        import yaml  # type: ignore

        raw = yaml.safe_load(text) or {}
        defaults = raw.get("defaults") or {}
        queries = [
            DiscoveryQuery(
                id=q["id"],
                query=q["query"],
                industry=q.get("industry", "general"),
                language=q.get("language", defaults.get("language", "vi")),
                country=q.get("country", defaults.get("country", "vn")),
            )
            for q in (raw.get("queries") or [])
        ]
        return DiscoveryConfig(
            country=defaults.get("country", "vn"),
            language=defaults.get("language", "vi"),
            max_results_per_query=int(defaults.get("max_results_per_query", 10)),
            max_companies_per_run=int(defaults.get("max_companies_per_run", 30)),
            queries=queries,
        )
    except ImportError:
        return _parse_simple_queries_yml(text)


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1]
    return val


def _parse_simple_queries_yml(text: str) -> DiscoveryConfig:
    defaults: dict[str, str] = {}
    queries_raw: list[dict[str, str]] = []
    section = ""
    current: dict[str, str] | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line == "defaults:":
            section = "defaults"
            continue
        if line == "queries:":
            section = "queries"
            continue
        if section == "defaults" and ":" in line:
            k, v = line.split(":", 1)
            defaults[k.strip()] = _strip_quotes(v)
        elif section == "queries":
            if line.startswith("- "):
                if current:
                    queries_raw.append(current)
                current = {}
                line = line[2:].strip()
            if current is not None and ":" in line:
                k, v = line.split(":", 1)
                current[k.strip()] = _strip_quotes(v)

    if current:
        queries_raw.append(current)

    queries = [
        DiscoveryQuery(
            id=q["id"],
            query=q["query"],
            industry=q.get("industry", "general"),
            language=q.get("language", defaults.get("language", "vi")),
            country=q.get("country", defaults.get("country", "vn")),
        )
        for q in queries_raw
        if "id" in q and "query" in q
    ]
    return DiscoveryConfig(
        country=defaults.get("country", "vn"),
        language=defaults.get("language", "vi"),
        max_results_per_query=int(defaults.get("max_results_per_query", 10)),
        max_companies_per_run=int(defaults.get("max_companies_per_run", 30)),
        queries=queries,
    )
