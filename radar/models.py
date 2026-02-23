"""Core data models for radar signals."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Domain(str, Enum):
    REGULATORY = "regulatory"
    AI_CAPABILITIES = "ai_capabilities"
    MARKET = "market"
    GEOPOLITICAL = "geopolitical"
    OTHER = "other"


class Severity(str, Enum):
    """How much did things actually change?"""
    SEISMIC = "seismic"       # Rewrites the rules of the game
    MAJOR = "major"           # Changes plans for many people
    NOTABLE = "notable"       # Worth knowing, may require action
    MINOR = "minor"           # Background shift, watch list


@dataclass
class RawItem:
    """A raw item from a source before analysis."""
    title: str
    url: str
    source: str
    published: datetime | None = None
    summary: str = ""
    content: str = ""

    def text_for_analysis(self) -> str:
        parts = [self.title]
        if self.summary:
            parts.append(self.summary)
        if self.content:
            parts.append(self.content[:2000])
        return "\n\n".join(parts)


@dataclass
class Signal:
    """A processed, scored signal — the output of the radar."""
    headline: str
    domain: Domain
    severity: Severity
    relevance_score: float          # 0.0 to 1.0 — how much this affects YOU
    what_changed: str               # One-line: what actually shifted
    why_it_matters: str             # One-line: why you should care
    implications: list[str]         # Concrete downstream effects
    source_url: str
    source_name: str
    published: datetime | None = None
    raw_items: list[RawItem] = field(default_factory=list)

    @property
    def score_label(self) -> str:
        if self.relevance_score >= 0.8:
            return "DIRECT IMPACT"
        if self.relevance_score >= 0.6:
            return "HIGH RELEVANCE"
        if self.relevance_score >= 0.4:
            return "MONITOR"
        return "BACKGROUND"
