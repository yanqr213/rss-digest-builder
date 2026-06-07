"""Digest processing pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from .fetcher import FeedFetcher
from .models import AppConfig, FeedConfig, FeedItem
from .parser import parse_feed


@dataclass
class FeedReport:
    feed: FeedConfig
    fetched: bool = False
    from_cache: bool = False
    parsed_count: int = 0
    kept_count: int = 0
    error: str = ""


@dataclass
class DigestResult:
    title: str
    items: list[FeedItem]
    reports: list[FeedReport] = field(default_factory=list)
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


def build_digest(config: AppConfig) -> DigestResult:
    """Fetch feeds and return filtered, deduplicated digest items."""

    fetcher = FeedFetcher(config.timeout, config.user_agent, config.cache_file)
    reports: list[FeedReport] = []
    collected: list[FeedItem] = []

    for feed in config.feeds:
        report = FeedReport(feed=feed)
        reports.append(report)
        try:
            fetched = fetcher.fetch(feed.url)
            report.fetched = True
            report.from_cache = fetched.from_cache
            parsed = parse_feed(fetched.text, feed.url, feed.name)
            report.parsed_count = len(parsed)
            filtered = filter_items(parsed, include=config.include + feed.include, exclude=config.exclude + feed.exclude, since_days=config.since_days)
            report.kept_count = len(filtered)
            collected.extend(filtered)
        except Exception as exc:  # noqa: BLE001 - CLI should continue across feeds.
            report.error = str(exc)

    fetcher.save()
    items = sort_items(dedupe_items(collected), config.sort)
    return DigestResult(title=config.title, items=items, reports=reports)


def filter_items(items: list[FeedItem], include: tuple[str, ...] = (), exclude: tuple[str, ...] = (), since_days: int | None = None, now: datetime | None = None) -> list[FeedItem]:
    """Apply keyword and recency filters."""

    include_terms = tuple(term.casefold() for term in include if term)
    exclude_terms = tuple(term.casefold() for term in exclude if term)
    cutoff = None
    if since_days is not None:
        current = now or datetime.now(timezone.utc)
        if current.tzinfo is None:
            current = current.replace(tzinfo=timezone.utc)
        cutoff = current.astimezone(timezone.utc) - timedelta(days=since_days)

    result: list[FeedItem] = []
    for item in items:
        haystack = " ".join([item.title, item.summary, item.link, item.feed_title]).casefold()
        if include_terms and not any(term in haystack for term in include_terms):
            continue
        if exclude_terms and any(term in haystack for term in exclude_terms):
            continue
        if cutoff and item.published and item.comparable_date < cutoff:
            continue
        result.append(item)
    return result


def dedupe_items(items: list[FeedItem]) -> list[FeedItem]:
    """Deduplicate by normalized link first, then normalized title."""

    seen_links: set[str] = set()
    seen_titles: set[str] = set()
    result: list[FeedItem] = []
    for item in items:
        link_key = _normalize_link(item.link)
        title_key = _normalize_title(item.title)
        if link_key and link_key in seen_links:
            continue
        if title_key and title_key in seen_titles:
            continue
        if link_key:
            seen_links.add(link_key)
        if title_key:
            seen_titles.add(title_key)
        result.append(item)
    return result


def sort_items(items: list[FeedItem], sort: str = "date-desc") -> list[FeedItem]:
    """Sort digest items."""

    if sort == "date-asc":
        return sorted(items, key=lambda item: (item.comparable_date, item.title.casefold()))
    if sort == "title":
        return sorted(items, key=lambda item: (item.title.casefold(), item.comparable_date))
    return sorted(items, key=lambda item: (item.comparable_date, item.title.casefold()), reverse=True)


def _normalize_link(link: str) -> str:
    link = (link or "").strip()
    if not link:
        return ""
    return link.rstrip("/").casefold()


def _normalize_title(title: str) -> str:
    return " ".join((title or "").split()).casefold()
