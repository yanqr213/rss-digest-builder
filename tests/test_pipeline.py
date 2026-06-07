from datetime import datetime, timezone
import unittest

from rss_digest_builder.models import FeedItem
from rss_digest_builder.pipeline import dedupe_items, filter_items, sort_items


class PipelineTests(unittest.TestCase):
    def test_filter_include_exclude_and_since_days(self):
        now = datetime(2026, 6, 7, tzinfo=timezone.utc)
        items = [
            FeedItem("Python security", "https://e.test/a", datetime(2026, 6, 6, tzinfo=timezone.utc), "useful"),
            FeedItem("Python sponsored", "https://e.test/b", datetime(2026, 6, 6, tzinfo=timezone.utc), "ad"),
            FeedItem("Old Python", "https://e.test/c", datetime(2026, 5, 1, tzinfo=timezone.utc), "old"),
            FeedItem("Gardening", "https://e.test/d", datetime(2026, 6, 6, tzinfo=timezone.utc), "other"),
        ]

        filtered = filter_items(items, include=("python",), exclude=("sponsored",), since_days=7, now=now)

        self.assertEqual([item.title for item in filtered], ["Python security"])

    def test_dedupe_by_link_then_title(self):
        items = [
            FeedItem("One", "https://e.test/a/"),
            FeedItem("Different title", "https://e.test/a"),
            FeedItem("One", "https://e.test/other"),
            FeedItem("Two", "https://e.test/two"),
        ]

        deduped = dedupe_items(items)

        self.assertEqual([item.title for item in deduped], ["One", "Two"])

    def test_sort_items(self):
        newer = FeedItem("B", "b", datetime(2026, 6, 7, tzinfo=timezone.utc))
        older = FeedItem("A", "a", datetime(2026, 6, 1, tzinfo=timezone.utc))

        self.assertEqual(sort_items([older, newer], "date-desc"), [newer, older])
        self.assertEqual(sort_items([newer, older], "date-asc"), [older, newer])
        self.assertEqual(sort_items([newer, older], "title"), [older, newer])


if __name__ == "__main__":
    unittest.main()
