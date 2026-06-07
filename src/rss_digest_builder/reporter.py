"""Render digest results as Markdown, HTML, or JSON."""

from __future__ import annotations

import json
from html import escape

from .models import FeedItem
from .pipeline import DigestResult


def render(result: DigestResult, output_format: str) -> str:
    """Render a digest in the requested format."""

    if output_format == "markdown":
        return render_markdown(result)
    if output_format == "html":
        return render_html(result)
    if output_format == "json":
        return render_json(result)
    raise ValueError(f"Unsupported output format: {output_format}")


def render_markdown(result: DigestResult) -> str:
    """Render Markdown digest."""

    lines = [f"# {result.title}", "", f"_Generated at {result.generated_at.isoformat()}_", ""]
    if result.items:
        for item in result.items:
            title = _md_escape(item.title)
            link = item.link or "#"
            date = _date(item)
            source = f" - {item.feed_title}" if item.feed_title else ""
            lines.append(f"- [{title}]({link})")
            meta = " ".join(part for part in [date, source.strip()] if part)
            if meta:
                lines.append(f"  - {meta}")
            if item.summary:
                lines.append(f"  - {truncate(item.summary, 240)}")
    else:
        lines.append("_No items matched the current filters._")
    lines.extend(["", "## Feed Report", ""])
    for report in result.reports:
        status = "ok" if not report.error else "error"
        cache_note = " cache" if report.from_cache else ""
        name = report.feed.name or report.feed.url
        lines.append(f"- {status}: {name} ({report.kept_count}/{report.parsed_count} kept){cache_note}")
        if report.error:
            lines.append(f"  - {report.error}")
    return "\n".join(lines).rstrip() + "\n"


def render_html(result: DigestResult) -> str:
    """Render standalone HTML digest."""

    items = []
    for item in result.items:
        meta = " ".join(part for part in [_date(item), escape(item.feed_title)] if part)
        summary = f"<p>{escape(truncate(item.summary, 360))}</p>" if item.summary else ""
        items.append(
            "<article>"
            f"<h2><a href=\"{escape(item.link, quote=True)}\">{escape(item.title)}</a></h2>"
            f"<div class=\"meta\">{meta}</div>"
            f"{summary}"
            "</article>"
        )
    if not items:
        items.append("<p>No items matched the current filters.</p>")

    reports = []
    for report in result.reports:
        name = escape(report.feed.name or report.feed.url)
        status = "ok" if not report.error else "error"
        error = f"<div class=\"error\">{escape(report.error)}</div>" if report.error else ""
        cache_note = " from cache" if report.from_cache else ""
        reports.append(f"<li><strong>{status}</strong>: {name} ({report.kept_count}/{report.parsed_count} kept{cache_note}){error}</li>")

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(result.title)}</title>
  <style>
    body {{ color: #202124; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; line-height: 1.55; margin: 0 auto; max-width: 880px; padding: 32px 20px; }}
    header {{ border-bottom: 1px solid #d8dee4; margin-bottom: 24px; }}
    h1 {{ margin-bottom: 4px; }}
    article {{ border-bottom: 1px solid #eaeef2; padding: 18px 0; }}
    article h2 {{ font-size: 1.1rem; margin: 0 0 4px; }}
    a {{ color: #0969da; }}
    .meta {{ color: #57606a; font-size: 0.92rem; }}
    .error {{ color: #b42318; }}
  </style>
</head>
<body>
  <header>
    <h1>{escape(result.title)}</h1>
    <p class="meta">Generated at {escape(result.generated_at.isoformat())}</p>
  </header>
  <main>
    {''.join(items)}
  </main>
  <section>
    <h2>Feed Report</h2>
    <ul>{''.join(reports)}</ul>
  </section>
</body>
</html>
"""


def render_json(result: DigestResult) -> str:
    """Render JSON digest."""

    payload = {
        "title": result.title,
        "generated_at": result.generated_at.isoformat(),
        "count": len(result.items),
        "items": [
            {
                "title": item.title,
                "link": item.link,
                "published": item.published.isoformat() if item.published else None,
                "summary": item.summary,
                "feed_title": item.feed_title,
                "feed_url": item.feed_url,
                "author": item.author,
                "id": item.id,
            }
            for item in result.items
        ],
        "feeds": [
            {
                "name": report.feed.name,
                "url": report.feed.url,
                "fetched": report.fetched,
                "from_cache": report.from_cache,
                "parsed_count": report.parsed_count,
                "kept_count": report.kept_count,
                "error": report.error,
            }
            for report in result.reports
        ],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def truncate(value: str, limit: int) -> str:
    """Truncate text at a word boundary where possible."""

    value = " ".join(value.split())
    if len(value) <= limit:
        return value
    shortened = value[: limit - 1].rsplit(" ", 1)[0]
    return (shortened or value[: limit - 1]) + "..."


def _date(item: FeedItem) -> str:
    if not item.published:
        return ""
    return item.comparable_date.date().isoformat()


def _md_escape(value: str) -> str:
    return value.replace("[", "\\[").replace("]", "\\]")
