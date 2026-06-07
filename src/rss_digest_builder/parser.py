"""RSS and Atom parsing utilities."""

from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from typing import Iterable
from urllib.parse import urljoin
from xml.etree import ElementTree as ET

from .models import FeedItem


class FeedParseError(ValueError):
    """Raised when feed XML cannot be parsed."""


def parse_feed(xml_text: str, feed_url: str = "", fallback_title: str = "") -> list[FeedItem]:
    """Parse RSS 2.x, RDF/RSS 1.0, or Atom XML into normalized items."""

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise FeedParseError(f"Invalid XML: {exc}") from exc

    root_name = _local(root.tag).lower()
    if root_name == "rss":
        return _parse_rss(root, feed_url, fallback_title)
    if root_name == "rdf":
        return _parse_rdf(root, feed_url, fallback_title)
    if root_name == "feed":
        return _parse_atom(root, feed_url, fallback_title)
    raise FeedParseError(f"Unsupported feed root: {_local(root.tag)}")


def _parse_rss(root: ET.Element, feed_url: str, fallback_title: str) -> list[FeedItem]:
    channel = _first(root, "channel")
    if channel is None:
        channel = root
    feed_title = _text(channel, "title") or fallback_title
    items = []
    for item in _children(channel, "item"):
        items.append(
            FeedItem(
                title=_clean(_text(item, "title")) or "(untitled)",
                link=_absolute(_text(item, "link") or _text(item, "guid"), feed_url),
                published=_parse_date(_text(item, "pubDate") or _text(item, "date")),
                summary=_clean(_text(item, "description") or _text(item, "summary")),
                feed_title=feed_title,
                feed_url=feed_url,
                author=_clean(_text(item, "author") or _text(item, "creator")),
                id=_clean(_text(item, "guid")),
            )
        )
    return items


def _parse_rdf(root: ET.Element, feed_url: str, fallback_title: str) -> list[FeedItem]:
    feed_title = _text(root, "title") or fallback_title
    return [
        FeedItem(
            title=_clean(_text(item, "title")) or "(untitled)",
            link=_absolute(_text(item, "link"), feed_url),
            published=_parse_date(_text(item, "date")),
            summary=_clean(_text(item, "description")),
            feed_title=feed_title,
            feed_url=feed_url,
            id=_clean(_attr(item, "about")),
        )
        for item in _children(root, "item")
    ]


def _parse_atom(root: ET.Element, feed_url: str, fallback_title: str) -> list[FeedItem]:
    feed_title = _text(root, "title") or fallback_title
    items = []
    for entry in _children(root, "entry"):
        link = _atom_link(entry) or _text(entry, "id")
        items.append(
            FeedItem(
                title=_clean(_text(entry, "title")) or "(untitled)",
                link=_absolute(link, feed_url),
                published=_parse_date(_text(entry, "published") or _text(entry, "updated")),
                summary=_clean(_text(entry, "summary") or _text(entry, "content")),
                feed_title=feed_title,
                feed_url=feed_url,
                author=_atom_author(entry),
                id=_clean(_text(entry, "id")),
            )
        )
    return items


def _children(element: ET.Element, local_name: str) -> Iterable[ET.Element]:
    return (child for child in list(element) if _local(child.tag).lower() == local_name.lower())


def _first(element: ET.Element, local_name: str) -> ET.Element | None:
    for child in _children(element, local_name):
        return child
    return None


def _text(element: ET.Element, local_name: str) -> str:
    found = _first(element, local_name)
    if found is None:
        return ""
    return "".join(found.itertext()).strip()


def _attr(element: ET.Element, local_name: str) -> str:
    for key, value in element.attrib.items():
        if _local(key).lower() == local_name.lower():
            return value.strip()
    return ""


def _atom_link(entry: ET.Element) -> str:
    alternate = ""
    first = ""
    for link in _children(entry, "link"):
        href = link.attrib.get("href", "").strip()
        if not href:
            continue
        if not first:
            first = href
        rel = link.attrib.get("rel", "alternate")
        if rel == "alternate":
            alternate = href
            break
    return alternate or first


def _atom_author(entry: ET.Element) -> str:
    author = _first(entry, "author")
    if author is None:
        return ""
    return _clean(_text(author, "name") or "".join(author.itertext()))


def _parse_date(value: str) -> datetime | None:
    value = value.strip()
    if not value:
        return None
    try:
        parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError):
        parsed = None
    if parsed is None:
        iso_value = value.replace("Z", "+00:00")
        try:
            parsed = datetime.fromisoformat(iso_value)
        except ValueError:
            return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _absolute(link: str, feed_url: str) -> str:
    link = _clean(link)
    if not link:
        return ""
    return urljoin(feed_url, link)


def _clean(value: str) -> str:
    return " ".join(unescape(value or "").split())


def _local(tag: str) -> str:
    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag.rsplit(":", 1)[-1]
