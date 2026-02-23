"""Tests for deduplication logic."""

import unittest

from radar.analysis.dedup import deduplicate
from radar.models import Domain, RawItem, Severity, Signal


def _make_signal(headline, domain=Domain.AI_CAPABILITIES, score=0.7):
    return Signal(
        headline=headline,
        domain=domain,
        severity=Severity.NOTABLE,
        relevance_score=score,
        what_changed=headline,
        why_it_matters="test",
        implications=[],
        source_url="https://example.com",
        source_name="test",
    )


class TestDeduplicate(unittest.TestCase):
    def test_empty_list(self):
        self.assertEqual(deduplicate([]), [])

    def test_no_duplicates(self):
        signals = [
            _make_signal("EU passes AI regulation", Domain.REGULATORY),
            _make_signal("OpenAI launches new model", Domain.AI_CAPABILITIES),
            _make_signal("Fed raises interest rates", Domain.MARKET),
        ]
        result = deduplicate(signals)
        self.assertEqual(len(result), 3)

    def test_removes_similar_same_domain(self):
        signals = [
            _make_signal("OpenAI launches new GPT model", score=0.8),
            _make_signal("OpenAI launches new GPT model today", score=0.6),
        ]
        result = deduplicate(signals)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].relevance_score, 0.8)

    def test_different_domains_not_deduped(self):
        signals = [
            _make_signal("China announces new policy", Domain.GEOPOLITICAL, score=0.7),
            _make_signal("China announces new policy", Domain.REGULATORY, score=0.6),
        ]
        result = deduplicate(signals)
        self.assertEqual(len(result), 2)

    def test_merges_raw_items(self):
        s1 = _make_signal("Big news from OpenAI", score=0.9)
        s1.raw_items = [RawItem(title="t1", url="u1", source="s1")]
        s2 = _make_signal("Big news from OpenAI today", score=0.5)
        s2.raw_items = [RawItem(title="t2", url="u2", source="s2")]

        result = deduplicate([s1, s2])
        self.assertEqual(len(result), 1)
        self.assertEqual(len(result[0].raw_items), 2)


if __name__ == "__main__":
    unittest.main()
