"""Configuration loading and validation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import AppConfig, FeedConfig


class ConfigError(ValueError):
    """Raised when a configuration file is invalid."""


def _string_list(value: Any, field: str) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    if not isinstance(value, list):
        raise ConfigError(f"{field} must be a string or list of strings")
    result: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise ConfigError(f"{field} must contain only strings")
        cleaned = item.strip()
        if cleaned:
            result.append(cleaned)
    return tuple(result)


def _feed_from_data(data: Any, index: int) -> FeedConfig:
    if isinstance(data, str):
        return FeedConfig(url=data)
    if not isinstance(data, dict):
        raise ConfigError(f"feeds[{index}] must be an object or URL string")
    url = data.get("url")
    if not isinstance(url, str) or not url.strip():
        raise ConfigError(f"feeds[{index}].url is required")
    name = data.get("name", "")
    if name is None:
        name = ""
    if not isinstance(name, str):
        raise ConfigError(f"feeds[{index}].name must be a string")
    enabled = data.get("enabled", True)
    if not isinstance(enabled, bool):
        raise ConfigError(f"feeds[{index}].enabled must be boolean")
    return FeedConfig(
        url=url.strip(),
        name=name.strip(),
        include=_string_list(data.get("include"), f"feeds[{index}].include"),
        exclude=_string_list(data.get("exclude"), f"feeds[{index}].exclude"),
        enabled=enabled,
    )


def load_config(path: str | Path) -> AppConfig:
    """Load a JSON feed configuration file."""

    config_path = Path(path)
    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"Cannot read config file: {config_path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Invalid JSON in config file: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError("Config root must be an object")

    feeds_raw = raw.get("feeds")
    if not isinstance(feeds_raw, list) or not feeds_raw:
        raise ConfigError("Config must contain a non-empty feeds array")
    feeds = tuple(feed for index, item in enumerate(feeds_raw) if (feed := _feed_from_data(item, index)).enabled)
    if not feeds:
        raise ConfigError("No enabled feeds in config")

    timeout = raw.get("timeout", 20.0)
    if not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ConfigError("timeout must be a positive number")

    since_days = raw.get("since_days")
    if since_days is not None and (not isinstance(since_days, int) or since_days < 0):
        raise ConfigError("since_days must be a non-negative integer")

    sort = raw.get("sort", "date-desc")
    if sort not in {"date-desc", "date-asc", "title"}:
        raise ConfigError("sort must be one of: date-desc, date-asc, title")

    user_agent = raw.get("user_agent", "rss-digest-builder/0.1 (+https://github.com/yanqr213/rss-digest-builder)")
    if not isinstance(user_agent, str) or not user_agent.strip():
        raise ConfigError("user_agent must be a non-empty string")

    title = raw.get("title", "RSS Digest")
    if not isinstance(title, str) or not title.strip():
        raise ConfigError("title must be a non-empty string")

    cache_file = raw.get("cache_file")
    if cache_file is not None and not isinstance(cache_file, str):
        raise ConfigError("cache_file must be a string")

    return AppConfig(
        feeds=feeds,
        include=_string_list(raw.get("include"), "include"),
        exclude=_string_list(raw.get("exclude"), "exclude"),
        since_days=since_days,
        timeout=float(timeout),
        user_agent=user_agent.strip(),
        cache_file=cache_file,
        sort=sort,
        title=title.strip(),
    )
