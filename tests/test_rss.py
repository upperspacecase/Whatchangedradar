"""Tests for RSS/Atom feed parsing."""

import unittest
from datetime import datetime, timezone, timedelta

from radar.sources.rss import _parse_rss, _parse_atom, _parse_date_text

import xml.etree.ElementTree as ET


SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test Feed</title>
    <item>
      <title>Breaking: New AI regulation announced</title>
      <link>https://example.com/1</link>
      <pubDate>Mon, 23 Feb 2026 12:00:00 GMT</pubDate>
      <description>The government announced sweeping AI regulations.</description>
    </item>
    <item>
      <title>Old news from last year</title>
      <link>https://example.com/2</link>
      <pubDate>Mon, 01 Jan 2024 12:00:00 GMT</pubDate>
      <description>This is old.</description>
    </item>
  </channel>
</rss>"""

SAMPLE_ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Atom Test Feed</title>
  <entry>
    <title>Market disruption detected</title>
    <link href="https://example.com/atom/1" rel="alternate"/>
    <published>2026-02-23T10:00:00Z</published>
    <summary>Major market shift observed.</summary>
  </entry>
</feed>"""


class TestRSSParsing(unittest.TestCase):
    def test_parse_rss_items(self):
        root = ET.fromstring(SAMPLE_RSS)
        # Use a very old cutoff so both items pass
        cutoff = datetime(2020, 1, 1, tzinfo=timezone.utc)
        items = _parse_rss(root, "https://test.com/feed", cutoff)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].source, "Test Feed")
        self.assertIn("AI regulation", items[0].title)

    def test_parse_rss_filters_old(self):
        root = ET.fromstring(SAMPLE_RSS)
        # Use a recent cutoff to filter old items
        cutoff = datetime(2026, 1, 1, tzinfo=timezone.utc)
        items = _parse_rss(root, "https://test.com/feed", cutoff)
        self.assertEqual(len(items), 1)
        self.assertIn("AI regulation", items[0].title)

    def test_parse_atom_items(self):
        root = ET.fromstring(SAMPLE_ATOM)
        cutoff = datetime(2020, 1, 1, tzinfo=timezone.utc)
        items = _parse_atom(root, "https://test.com/atom", cutoff)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].source, "Atom Test Feed")
        self.assertEqual(items[0].url, "https://example.com/atom/1")

    def test_parse_rss_no_channel(self):
        root = ET.fromstring("<rss></rss>")
        cutoff = datetime(2020, 1, 1, tzinfo=timezone.utc)
        items = _parse_rss(root, "https://test.com", cutoff)
        self.assertEqual(items, [])


class TestDateParsing(unittest.TestCase):
    def test_rfc2822(self):
        dt = _parse_date_text("Mon, 23 Feb 2026 12:00:00 GMT")
        self.assertIsNotNone(dt)
        self.assertEqual(dt.year, 2026)

    def test_iso8601(self):
        dt = _parse_date_text("2026-02-23T10:00:00Z")
        self.assertIsNotNone(dt)
        self.assertEqual(dt.month, 2)

    def test_none(self):
        self.assertIsNone(_parse_date_text(None))

    def test_invalid(self):
        self.assertIsNone(_parse_date_text("not a date at all xyz"))


if __name__ == "__main__":
    unittest.main()
