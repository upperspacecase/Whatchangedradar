"""Tests for the fallback classifier (no LLM required)."""

import unittest

from radar.analysis.classifier import _fallback_classify, _keyword_relevance
from radar.config import PersonalContext, RadarConfig
from radar.models import Domain, RawItem


def _make_config(**overrides):
    defaults = dict(
        context=PersonalContext(
            role="AI startup founder",
            industries=["AI", "fintech"],
            technologies=["python", "transformers"],
            regions=["US", "EU"],
            concerns=["AI regulation", "funding"],
        ),
        rss_feeds=[],
        web_sources=[],
        domains=["regulatory", "ai_capabilities", "market", "geopolitical"],
        lookback_hours=24,
        min_signal_score=0.3,
        max_items=20,
        llm_model="claude-sonnet-4-20250514",
        api_key="",
    )
    defaults.update(overrides)
    return RadarConfig(**defaults)


class TestFallbackClassifier(unittest.TestCase):
    def test_regulatory_signal(self):
        items = [
            RawItem(
                title="EU passes landmark AI regulation requiring compliance by 2025",
                url="https://example.com/1",
                source="test",
                summary="The European Union has passed comprehensive AI legislation.",
            ),
        ]
        config = _make_config()
        signals = _fallback_classify(items, config)
        self.assertGreaterEqual(len(signals), 1)
        self.assertEqual(signals[0].domain, Domain.REGULATORY)

    def test_ai_signal(self):
        items = [
            RawItem(
                title="New AI model achieves unprecedented benchmark scores in machine learning",
                url="https://example.com/2",
                source="test",
                summary="A new transformer-based model has set records on standard AI benchmarks.",
            ),
        ]
        config = _make_config()
        signals = _fallback_classify(items, config)
        self.assertGreaterEqual(len(signals), 1)
        self.assertEqual(signals[0].domain, Domain.AI_CAPABILITIES)

    def test_market_signal(self):
        items = [
            RawItem(
                title="Major acquisition: BigCorp acquires startup for $5 billion",
                url="https://example.com/3",
                source="test",
                summary="In a landmark merger and acquisition deal worth billions.",
            ),
        ]
        config = _make_config()
        signals = _fallback_classify(items, config)
        self.assertGreaterEqual(len(signals), 1)
        self.assertEqual(signals[0].domain, Domain.MARKET)

    def test_filters_noise(self):
        items = [
            RawItem(
                title="Cat videos are trending on social media today",
                url="https://example.com/4",
                source="test",
                summary="People love cats.",
            ),
        ]
        config = _make_config()
        signals = _fallback_classify(items, config)
        self.assertEqual(len(signals), 0)


class TestKeywordRelevance(unittest.TestCase):
    def test_high_relevance(self):
        config = _make_config()
        text = "ai regulation in the eu affecting python transformers and fintech funding"
        score = _keyword_relevance(text, config)
        self.assertGreater(score, 0.5)

    def test_low_relevance(self):
        config = _make_config()
        text = "local sports team wins championship game yesterday"
        score = _keyword_relevance(text, config)
        self.assertLess(score, 0.5)

    def test_no_context(self):
        config = _make_config(context=PersonalContext())
        score = _keyword_relevance("anything", config)
        self.assertEqual(score, 0.5)


if __name__ == "__main__":
    unittest.main()
