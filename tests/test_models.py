"""Tests for data models."""

import unittest

from radar.models import Domain, RawItem, Severity, Signal


class TestRawItem(unittest.TestCase):
    def test_text_for_analysis_title_only(self):
        item = RawItem(title="EU passes AI Act", url="https://example.com", source="test")
        self.assertEqual(item.text_for_analysis(), "EU passes AI Act")

    def test_text_for_analysis_with_summary_and_content(self):
        item = RawItem(
            title="Title",
            url="https://example.com",
            source="test",
            summary="Summary text",
            content="Full content here",
        )
        text = item.text_for_analysis()
        self.assertIn("Title", text)
        self.assertIn("Summary text", text)
        self.assertIn("Full content here", text)

    def test_text_for_analysis_truncates_content(self):
        item = RawItem(
            title="Title",
            url="https://example.com",
            source="test",
            content="x" * 5000,
        )
        text = item.text_for_analysis()
        self.assertLess(len(text), 5100)


class TestSignal(unittest.TestCase):
    def _make(self, score):
        return Signal(
            headline="test", domain=Domain.REGULATORY, severity=Severity.MAJOR,
            relevance_score=score, what_changed="x", why_it_matters="y",
            implications=[], source_url="", source_name="",
        )

    def test_score_label_direct_impact(self):
        self.assertEqual(self._make(0.9).score_label, "DIRECT IMPACT")

    def test_score_label_high_relevance(self):
        self.assertEqual(self._make(0.7).score_label, "HIGH RELEVANCE")

    def test_score_label_monitor(self):
        self.assertEqual(self._make(0.5).score_label, "MONITOR")

    def test_score_label_background(self):
        self.assertEqual(self._make(0.2).score_label, "BACKGROUND")


if __name__ == "__main__":
    unittest.main()
