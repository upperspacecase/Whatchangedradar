"""Web page source adapter — scrapes configured URLs for change detection."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

import requests

from radar.models import RawItem

logger = logging.getLogger(__name__)

STATE_DIR = Path.home() / ".config" / "radar" / "state"
HEADERS = {"User-Agent": "WhatChangedRadar/0.1"}
TIMEOUT = 20


class _TextExtractor(HTMLParser):
    """Simple HTML-to-text extractor using stdlib."""

    SKIP_TAGS = {"script", "style", "nav", "footer", "header", "noscript"}

    def __init__(self):
        super().__init__()
        self._text_parts: list[str] = []
        self._skip_depth = 0
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP_TAGS:
            self._skip_depth += 1
        if tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag in self.SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data.strip()
        if self._skip_depth == 0:
            text = data.strip()
            if text:
                self._text_parts.append(text)

    def get_text(self) -> str:
        return "\n".join(self._text_parts)


def fetch_web_sources(urls: list[str]) -> list[RawItem]:
    """Fetch web pages and detect changes since last check."""
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    items = []

    for url in urls:
        try:
            item = _check_page(url)
            if item:
                items.append(item)
        except Exception as e:
            logger.warning("Failed to check %s: %s", url, e)

    return items


def _check_page(url: str) -> RawItem | None:
    """Fetch a page, extract text, compare with last snapshot."""
    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
    resp.raise_for_status()

    extractor = _TextExtractor()
    extractor.feed(resp.text)
    text = extractor.get_text()
    title = extractor.title or url

    # Check against previous snapshot
    url_hash = hashlib.sha256(url.encode()).hexdigest()[:16]
    state_file = STATE_DIR / f"{url_hash}.json"

    current_hash = hashlib.sha256(text.encode()).hexdigest()

    if state_file.exists():
        prev = json.loads(state_file.read_text())
        if prev.get("hash") == current_hash:
            return None  # No change
        prev_text = prev.get("text", "")
    else:
        prev_text = ""

    # Save current state
    state_file.write_text(json.dumps({
        "url": url,
        "hash": current_hash,
        "text": text[:5000],
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }))

    if not prev_text:
        return None  # First check, no baseline to compare

    return RawItem(
        title=f"Change detected: {title}",
        url=url,
        source=url,
        published=datetime.now(timezone.utc),
        summary="Page content changed since last check.",
        content=f"PREVIOUS (excerpt):\n{prev_text[:1000]}\n\nCURRENT (excerpt):\n{text[:1000]}",
    )
