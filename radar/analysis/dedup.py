"""Deduplication — collapse similar signals into one."""

from __future__ import annotations

from radar.models import Signal


def deduplicate(signals: list[Signal], threshold: float = 0.6) -> list[Signal]:
    """Remove near-duplicate signals, keeping the highest-scored version."""
    if not signals:
        return []

    # Sort by relevance descending so we keep the best version
    signals = sorted(signals, key=lambda s: s.relevance_score, reverse=True)
    kept: list[Signal] = []

    for signal in signals:
        is_dup = False
        for existing in kept:
            if _is_similar(signal, existing, threshold):
                is_dup = True
                # Merge source info
                existing.raw_items.extend(signal.raw_items)
                break
        if not is_dup:
            kept.append(signal)

    return kept


def _is_similar(a: Signal, b: Signal, threshold: float) -> bool:
    """Check if two signals are about the same thing."""
    # Same domain and high word overlap
    if a.domain != b.domain:
        return False

    words_a = set(a.headline.lower().split())
    words_b = set(b.headline.lower().split())

    if not words_a or not words_b:
        return False

    overlap = len(words_a & words_b) / min(len(words_a), len(words_b))
    return overlap >= threshold
