"""Data models for RSS Digest Builder."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class FeedConfig:
    """Configuration for one feed."""

    url: str
    name: str = ""
    include: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()
    enabled: bool = True


@dataclass(frozen=True)
class AppConfig:
    """Top-level application configuration."""

    feeds: tuple[FeedConfig, ...]
    include: tuple[str, ...] = ()
    exclude: tuple[str, ...] = ()
    since_days: int | None = None
    timeout: float = 20.0
    user_agent: str = "rss-digest-builder/0.1 (+https://github.com/yanqr213/rss-digest-builder)"
    cache_file: str | None = None
    sort: str = "date-desc"
    title: str = "RSS Digest"


@dataclass
class FeedItem:
    """A normalized RSS/Atom entry."""

    title: str
    link: str
    published: datetime | None = None
    summary: str = ""
    feed_title: str = ""
    feed_url: str = ""
    author: str = ""
    id: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def comparable_date(self) -> datetime:
        """Return a timezone-aware datetime suitable for sorting."""

        if self.published is None:
            return datetime.min.replace(tzinfo=timezone.utc)
        if self.published.tzinfo is None:
            return self.published.replace(tzinfo=timezone.utc)
        return self.published.astimezone(timezone.utc)
