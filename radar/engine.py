"""Core radar engine — orchestrates fetch, classify, filter, deduplicate."""

from __future__ import annotations

import logging

from radar.analysis.classifier import classify_batch
from radar.analysis.dedup import deduplicate
from radar.config import RadarConfig
from radar.models import Signal
from radar.sources.rss import fetch_feeds
from radar.sources.web import fetch_web_sources

logger = logging.getLogger(__name__)


def scan(config: RadarConfig) -> list[Signal]:
    """Run a full radar scan. Returns scored, filtered, deduplicated signals."""

    # 1. Fetch from all sources
    logger.info("Fetching RSS feeds...")
    rss_items = fetch_feeds(config.rss_feeds, config.lookback_hours)
    logger.info("Got %d items from RSS", len(rss_items))

    web_items: list = []
    if config.web_sources:
        logger.info("Checking web sources...")
        web_items = fetch_web_sources(config.web_sources)
        logger.info("Got %d changed web pages", len(web_items))

    all_items = rss_items + web_items
    if not all_items:
        logger.info("No items found in the lookback window.")
        return []

    # 2. Classify — extract signals from noise
    logger.info("Classifying %d items...", len(all_items))
    signals = classify_batch(all_items, config)
    logger.info("Extracted %d signals", len(signals))

    # 3. Filter by minimum relevance
    signals = [s for s in signals if s.relevance_score >= config.min_signal_score]

    # 4. Deduplicate
    signals = deduplicate(signals)

    # 5. Sort: severity first, then relevance
    severity_order = {"seismic": 0, "major": 1, "notable": 2, "minor": 3}
    signals.sort(key=lambda s: (severity_order.get(s.severity.value, 4), -s.relevance_score))

    # 6. Trim to max
    signals = signals[:config.max_items]

    return signals
