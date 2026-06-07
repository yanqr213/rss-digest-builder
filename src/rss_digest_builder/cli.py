"""Command line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .config import ConfigError, load_config
from .models import AppConfig
from .pipeline import build_digest
from .reporter import render


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rss-digest-builder",
        description="Build Markdown, HTML, or JSON digests from RSS/Atom feeds.",
    )
    parser.add_argument("-c", "--config", required=True, help="Path to feeds JSON config.")
    parser.add_argument("-f", "--format", choices=("markdown", "html", "json"), default="markdown", help="Output format.")
    parser.add_argument("-o", "--output", help="Write output to this file instead of stdout.")
    parser.add_argument("--since-days", type=int, help="Only keep items newer than this many days.")
    parser.add_argument("--include", action="append", default=[], help="Include keyword. May be repeated.")
    parser.add_argument("--exclude", action="append", default=[], help="Exclude keyword. May be repeated.")
    parser.add_argument("--timeout", type=float, help="HTTP timeout in seconds.")
    parser.add_argument("--user-agent", help="HTTP User-Agent header.")
    parser.add_argument("--cache-file", help="JSON cache file path.")
    parser.add_argument("--sort", choices=("date-desc", "date-asc", "title"), help="Sort order.")
    parser.add_argument("--fail-on-feed-error", action="store_true", help="Exit non-zero if any feed failed.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = _with_overrides(load_config(args.config), args)
    except ConfigError as exc:
        print(f"Config error: {exc}", file=sys.stderr)
        return 2

    result = build_digest(config)
    output = render(result, args.format)
    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(output, encoding="utf-8")
    else:
        sys.stdout.write(output)

    errors = [report for report in result.reports if report.error]
    if errors:
        for report in errors:
            print(f"Feed error: {report.feed.url}: {report.error}", file=sys.stderr)
        if args.fail_on_feed_error:
            return 1
    return 0


def _with_overrides(config: AppConfig, args: argparse.Namespace) -> AppConfig:
    return AppConfig(
        feeds=config.feeds,
        include=config.include + tuple(args.include or ()),
        exclude=config.exclude + tuple(args.exclude or ()),
        since_days=args.since_days if args.since_days is not None else config.since_days,
        timeout=args.timeout if args.timeout is not None else config.timeout,
        user_agent=args.user_agent if args.user_agent else config.user_agent,
        cache_file=args.cache_file if args.cache_file else config.cache_file,
        sort=args.sort if args.sort else config.sort,
        title=config.title,
    )
