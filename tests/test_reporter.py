from datetime import datetime, timezone
import json
import unittest

from rss_digest_builder.models import FeedConfig, FeedItem
from rss_digest_builder.pipeline import DigestResult, FeedReport
from rss_digest_builder.reporter import render_html, render_json, render_markdown


class ReporterTests(unittest.TestCase):
    def setUp(self):
        self.result = DigestResult(
            title="Digest",
            generated_at=datetime(2026, 6, 7, tzinfo=timezone.utc),
            items=[
                FeedItem(
                    title="Python <security>",
                    link="https://example.test/post",
                    published=datetime(2026, 6, 7, tzinfo=timezone.utc),
                    summary="A concise summary",
                    feed_title="Example",
                )
            ],
            reports=[FeedReport(FeedConfig("https://example.test/feed.xml", "Example"), True, False, 1, 1)],
        )

    def test_markdown(self):
        markdown = render_markdown(self.result)
        self.assertIn("# Digest", markdown)
        self.assertIn("[Python <security>](https://example.test/post)", markdown)
        self.assertIn("Feed Report", markdown)

    def test_html_escapes_title(self):
        html = render_html(self.result)
        self.assertIn("Python &lt;security&gt;", html)
        self.assertIn("<article>", html)

    def test_json(self):
        payload = json.loads(render_json(self.result))
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["items"][0]["feed_title"], "Example")


if __name__ == "__main__":
    unittest.main()
