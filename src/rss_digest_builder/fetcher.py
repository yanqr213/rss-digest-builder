"""HTTP feed fetching with a small JSON cache."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class FetchError(RuntimeError):
    """Raised when a feed cannot be fetched."""


@dataclass
class FetchResult:
    url: str
    text: str
    from_cache: bool = False
    status: int | None = None


class FeedFetcher:
    """Fetch feeds from HTTP(S) URLs, optionally falling back to cache."""

    def __init__(self, timeout: float = 20.0, user_agent: str = "rss-digest-builder/0.1", cache_file: str | None = None):
        self.timeout = timeout
        self.user_agent = user_agent
        self.cache_path = Path(cache_file) if cache_file else None
        self.cache = self._load_cache()

    def fetch(self, url: str) -> FetchResult:
        request = Request(url, headers={"User-Agent": self.user_agent, "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.8"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                raw = response.read()
                charset = response.headers.get_content_charset() or "utf-8"
                text = raw.decode(charset, errors="replace")
                status = getattr(response, "status", None)
        except (HTTPError, URLError, TimeoutError, OSError) as exc:
            cached = self.cache.get(url)
            if isinstance(cached, dict) and isinstance(cached.get("text"), str):
                return FetchResult(url=url, text=cached["text"], from_cache=True)
            raise FetchError(f"Failed to fetch {url}: {exc}") from exc
        self.cache[url] = {"text": text, "fetched_at": datetime.now(timezone.utc).isoformat(), "status": status}
        return FetchResult(url=url, text=text, from_cache=False, status=status)

    def save(self) -> None:
        if not self.cache_path:
            return
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        data = {"version": 1, "feeds": self.cache}
        self.cache_path.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")

    def _load_cache(self) -> dict[str, dict[str, Any]]:
        if not self.cache_path or not self.cache_path.exists():
            return {}
        try:
            raw = json.loads(self.cache_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {}
        feeds = raw.get("feeds") if isinstance(raw, dict) else None
        if not isinstance(feeds, dict):
            return {}
        return {str(key): value for key, value in feeds.items() if isinstance(value, dict)}
