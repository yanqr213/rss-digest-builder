from pathlib import Path
import unittest

from rss_digest_builder.parser import parse_feed


FIXTURES = Path(__file__).parent / "fixtures"


class ParserTests(unittest.TestCase):
    def test_parse_rss(self):
        items = parse_feed((FIXTURES / "rss.xml").read_text(encoding="utf-8"), "https://example.test/feed.xml")

        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].title, "Python security digest")
        self.assertEqual(items[0].feed_title, "Example RSS")
        self.assertEqual(items[0].published.isoformat(), "2026-06-07T02:00:00+00:00")
        self.assertEqual(items[0].author, "editor@example.test")

    def test_parse_atom_with_relative_link(self):
        items = parse_feed((FIXTURES / "atom.xml").read_text(encoding="utf-8"), "https://example.test/atom.xml")

        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].title, "AI research note")
        self.assertEqual(items[0].link, "https://example.test/posts/ai-note")
        self.assertEqual(items[0].author, "Ada")


if __name__ == "__main__":
    unittest.main()
