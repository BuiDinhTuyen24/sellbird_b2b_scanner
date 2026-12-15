"""robots.txt parser and crawl-delay helper (T02 Section 3.3 & T06 Section 7.4)."""

from __future__ import annotations

from urllib.robotparser import RobotFileParser


class RobotsPolicy:
    """Thin wrapper over stdlib RobotFileParser with safe defaults."""

    def __init__(self, robots_txt: str = "", user_agent: str = "*") -> None:
        self._user_agent = user_agent
        self._parser = RobotFileParser()
        if robots_txt.strip():
            self._parser.parse(robots_txt.splitlines())
            self._has_rules = True
        else:
            self._has_rules = False

    def is_allowed(self, url: str) -> bool:
        if not self._has_rules:
            return True
        try:
            return self._parser.can_fetch(self._user_agent, url)
        except Exception:
            return True

    def crawl_delay(self) -> float | None:
        if not self._has_rules:
            return None
        try:
            delay = self._parser.crawl_delay(self._user_agent)
            if delay is None:
                delay = self._parser.crawl_delay("*")
            return float(delay) if delay is not None else None
        except Exception:
            return None
