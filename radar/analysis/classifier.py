"""Signal classifier — uses Claude API (via requests) to extract real signals from noise."""

from __future__ import annotations

import json
import logging

import requests as http_requests

from radar.config import RadarConfig
from radar.models import Domain, RawItem, Severity, Signal

logger = logging.getLogger(__name__)

BATCH_SIZE = 15  # Items per LLM call
API_URL = "https://api.anthropic.com/v1/messages"

TRIAGE_SYSTEM = """You are a signal analyst for a personal radar system. Your job is to separate signal from noise.

You will receive a batch of recent items from various sources. For each item, determine:
1. Is this an actual CHANGE (something shifted, was announced, happened) or just commentary/opinion/recap?
2. If it's a change, which domain does it fall in: regulatory, ai_capabilities, market, geopolitical, or other?
3. How severe is the change: seismic (rewrites rules), major (changes plans for many), notable (worth knowing), minor (background)?
4. Rate relevance 0.0-1.0 to the user's personal context (provided below).

CRITICAL RULES:
- Only surface CHANGES. Not predictions, not opinions, not recaps.
- "Company X is reportedly considering Y" is NOT a change. "Company X announced Y" IS.
- Mergers, acquisitions, new regulations, capability demonstrations, policy shifts = changes.
- Op-eds, analysis pieces, roundups, "what we think about X" = NOT changes.
- Be ruthless. Most items are noise. That's fine. Return empty for noise."""

TRIAGE_USER = """## Your user's context
{context}

## Items to triage (JSON array)
{items_json}

## Instructions
For each item that represents an ACTUAL CHANGE, return a JSON object. Skip items that are noise.

Return a JSON array of signal objects. Each signal object:
{{
  "item_index": <int>,
  "headline": "<crisp one-line headline of what changed>",
  "domain": "regulatory|ai_capabilities|market|geopolitical|other",
  "severity": "seismic|major|notable|minor",
  "relevance_score": <float 0.0-1.0>,
  "what_changed": "<one sentence: what specifically shifted>",
  "why_it_matters": "<one sentence: concrete impact on the user>",
  "implications": ["<downstream effect 1>", "<downstream effect 2>"]
}}

Return ONLY the JSON array. No markdown, no explanation."""


def classify_batch(
    items: list[RawItem],
    config: RadarConfig,
) -> list[Signal]:
    """Classify a batch of raw items into signals using Claude."""
    if not items:
        return []

    if not config.api_key:
        logger.warning("No API key configured. Set ANTHROPIC_API_KEY. Using keyword fallback.")
        return _fallback_classify(items, config)

    all_signals: list[Signal] = []

    for i in range(0, len(items), BATCH_SIZE):
        batch = items[i:i + BATCH_SIZE]
        signals = _classify_one_batch(batch, config)
        all_signals.extend(signals)

    return all_signals


def _classify_one_batch(
    items: list[RawItem],
    config: RadarConfig,
) -> list[Signal]:
    """Send one batch to Claude for classification."""
    items_data = [
        {
            "index": idx,
            "title": item.title,
            "source": item.source,
            "url": item.url,
            "text": item.text_for_analysis()[:1500],
        }
        for idx, item in enumerate(items)
    ]

    user_msg = TRIAGE_USER.format(
        context=config.context.to_prompt(),
        items_json=json.dumps(items_data, indent=2),
    )

    try:
        resp = http_requests.post(
            API_URL,
            headers={
                "x-api-key": config.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": config.llm_model,
                "max_tokens": 4096,
                "system": TRIAGE_SYSTEM,
                "messages": [{"role": "user", "content": user_msg}],
            },
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()

        text = data["content"][0]["text"].strip()
        # Handle potential markdown wrapping
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

        parsed = json.loads(text)
        if not isinstance(parsed, list):
            parsed = [parsed]

    except (json.JSONDecodeError, http_requests.RequestException, KeyError, IndexError) as e:
        logger.warning("LLM classification failed: %s", e)
        return []

    signals = []
    for obj in parsed:
        try:
            idx = obj["item_index"]
            if idx < 0 or idx >= len(items):
                continue
            raw = items[idx]

            signal = Signal(
                headline=obj["headline"],
                domain=Domain(obj.get("domain", "other")),
                severity=Severity(obj.get("severity", "minor")),
                relevance_score=float(obj.get("relevance_score", 0.0)),
                what_changed=obj.get("what_changed", ""),
                why_it_matters=obj.get("why_it_matters", ""),
                implications=obj.get("implications", []),
                source_url=raw.url,
                source_name=raw.source,
                published=raw.published,
                raw_items=[raw],
            )
            signals.append(signal)
        except (ValueError, KeyError) as e:
            logger.debug("Skipping malformed signal: %s", e)
            continue

    return signals


def _fallback_classify(items: list[RawItem], config: RadarConfig) -> list[Signal]:
    """Keyword-based fallback when no API key is available."""
    domain_keywords = {
        Domain.REGULATORY: [
            "regulation", "regulatory", "law", "legislation", "compliance",
            "executive order", "ruling", "mandate", "ban", "sanction",
            "fda", "sec", "ftc", "eu", "gdpr", "act",
        ],
        Domain.AI_CAPABILITIES: [
            "ai", "artificial intelligence", "model", "gpt", "claude",
            "llm", "neural", "training", "benchmark", "capability",
            "machine learning", "deep learning", "transformer",
        ],
        Domain.MARKET: [
            "market", "stock", "acquisition", "merger", "ipo", "funding",
            "valuation", "revenue", "earnings", "billion", "startup",
            "investment", "venture", "layoff",
        ],
        Domain.GEOPOLITICAL: [
            "war", "conflict", "treaty", "election", "sanctions",
            "trade", "tariff", "diplomacy", "nato", "un",
            "china", "russia", "ukraine", "taiwan",
        ],
    }

    severity_keywords = {
        Severity.SEISMIC: ["unprecedented", "historic", "emergency", "crisis", "war"],
        Severity.MAJOR: ["announces", "launches", "acquires", "bans", "passes"],
        Severity.NOTABLE: ["plans", "considers", "updates", "releases", "reveals"],
    }

    signals = []
    for item in items:
        text_lower = item.text_for_analysis().lower()

        # Determine domain
        domain = Domain.OTHER
        best_count = 0
        for d, keywords in domain_keywords.items():
            count = sum(1 for kw in keywords if kw in text_lower)
            if count > best_count:
                best_count = count
                domain = d

        if domain == Domain.OTHER:
            continue

        # Determine severity
        severity = Severity.MINOR
        for sev, keywords in severity_keywords.items():
            if any(kw in text_lower for kw in keywords):
                severity = sev
                break

        # Basic relevance scoring against personal context
        relevance = _keyword_relevance(text_lower, config)

        signals.append(Signal(
            headline=item.title,
            domain=domain,
            severity=severity,
            relevance_score=relevance,
            what_changed=item.title,
            why_it_matters="Matched by keyword analysis (no LLM available).",
            implications=[],
            source_url=item.url,
            source_name=item.source,
            published=item.published,
            raw_items=[item],
        ))

    return signals


def _keyword_relevance(text: str, config: RadarConfig) -> float:
    """Score relevance based on keyword overlap with personal context."""
    context_terms = (
        config.context.industries
        + config.context.technologies
        + config.context.regions
        + config.context.concerns
    )
    if not context_terms:
        return 0.5  # No context configured, everything is medium

    matches = sum(1 for term in context_terms if term.lower() in text)
    return min(1.0, matches / max(len(context_terms) * 0.3, 1))
