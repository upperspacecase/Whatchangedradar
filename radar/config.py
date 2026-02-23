"""Configuration management — your context, your priorities, your radar."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml


CONFIG_PATH = Path.home() / ".config" / "radar" / "config.yaml"

DEFAULT_CONFIG = {
    "context": {
        "description": "Describe who you are and what you're working on so the radar can filter for relevance.",
        "role": "",
        "industries": [],
        "technologies": [],
        "regions": [],
        "concerns": [],
    },
    "sources": {
        "rss": [
            # Regulatory / policy
            "https://www.federalregister.gov/documents/search.atom?conditions%5Btype%5D=RULE",
            "https://www.govinfo.gov/rss/bills.xml",
            # AI / tech
            "https://feeds.arstechnica.com/arstechnica/technology-lab",
            "https://techcrunch.com/category/artificial-intelligence/feed/",
            "https://blog.google/technology/ai/rss/",
            "https://openai.com/blog/rss.xml",
            "https://www.anthropic.com/feed",
            # Markets
            "https://feeds.bloomberg.com/markets/news.rss",
            "https://www.ft.com/rss/home",
            # Geopolitics
            "https://feeds.bbci.co.uk/news/world/rss.xml",
            "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
        ],
        "web": [],
    },
    "radar": {
        "domains": ["regulatory", "ai_capabilities", "market", "geopolitical"],
        "lookback_hours": 24,
        "min_signal_score": 0.4,
        "max_items": 20,
    },
    "llm": {
        "model": "claude-sonnet-4-20250514",
        "api_key_env": "ANTHROPIC_API_KEY",
    },
}


@dataclass
class PersonalContext:
    role: str = ""
    industries: list[str] = field(default_factory=list)
    technologies: list[str] = field(default_factory=list)
    regions: list[str] = field(default_factory=list)
    concerns: list[str] = field(default_factory=list)

    def to_prompt(self) -> str:
        parts = []
        if self.role:
            parts.append(f"Role: {self.role}")
        if self.industries:
            parts.append(f"Industries: {', '.join(self.industries)}")
        if self.technologies:
            parts.append(f"Technologies: {', '.join(self.technologies)}")
        if self.regions:
            parts.append(f"Regions: {', '.join(self.regions)}")
        if self.concerns:
            parts.append(f"Active concerns: {', '.join(self.concerns)}")
        return "\n".join(parts) if parts else "No personal context configured."


@dataclass
class RadarConfig:
    context: PersonalContext
    rss_feeds: list[str]
    web_sources: list[str]
    domains: list[str]
    lookback_hours: int
    min_signal_score: float
    max_items: int
    llm_model: str
    api_key: str

    @classmethod
    def load(cls, path: Path | None = None) -> RadarConfig:
        path = path or CONFIG_PATH
        if path.exists():
            with open(path) as f:
                raw = yaml.safe_load(f) or {}
        else:
            raw = {}

        # Merge with defaults
        cfg = _deep_merge(DEFAULT_CONFIG, raw)

        ctx_data = cfg["context"]
        context = PersonalContext(
            role=ctx_data.get("role", ""),
            industries=ctx_data.get("industries", []),
            technologies=ctx_data.get("technologies", []),
            regions=ctx_data.get("regions", []),
            concerns=ctx_data.get("concerns", []),
        )

        api_key = os.environ.get(cfg["llm"]["api_key_env"], "")

        return cls(
            context=context,
            rss_feeds=cfg["sources"]["rss"],
            web_sources=cfg["sources"]["web"],
            domains=cfg["radar"]["domains"],
            lookback_hours=cfg["radar"]["lookback_hours"],
            min_signal_score=cfg["radar"]["min_signal_score"],
            max_items=cfg["radar"]["max_items"],
            llm_model=cfg["llm"]["model"],
            api_key=api_key,
        )

    @staticmethod
    def init_default(path: Path | None = None) -> Path:
        path = path or CONFIG_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            yaml.dump(DEFAULT_CONFIG, f, default_flow_style=False, sort_keys=False)
        return path


def _deep_merge(base: dict, override: dict) -> dict:
    result = base.copy()
    for key, val in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(val, dict):
            result[key] = _deep_merge(result[key], val)
        else:
            result[key] = val
    return result
