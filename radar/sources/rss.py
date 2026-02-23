"""RSS/Atom feed source adapter — uses stdlib XML parsing + requests."""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
from html import unescape

import requests
from dateutil.parser import parse as parse_date

from radar.models import RawItem

logger = logging.getLogger(__name__)

HEADERS = {"User-Agent": "WhatChangedRadar/0.1"}
TIMEOUT = 15


def fetch_feeds(
    feed_urls: list[str],
    lookback_hours: int = 24,
    max_workers: int = 8,
) -> list[RawItem]:
    """Fetch multiple RSS/Atom feeds concurrently, return recent items."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=lookback_hours)
    items: list[RawItem] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {pool.submit(_fetch_one, url, cutoff): url for url in feed_urls}
        for future in as_completed(futures):
            url = futures[future]
            try:
                result = future.result()
                items.extend(result)
            except Exception as e:
                logger.warning("Feed fetch failed for %s: %s", url, e)

    items.sort(
        key=lambda x: x.published or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    return items


def _fetch_one(url: str, cutoff: datetime) -> list[RawItem]:
    """Fetch and parse a single feed."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
        resp.raise_for_status()
    except requests.RequestException as e:
        logger.debug("HTTP error fetching %s: %s", url, e)
        return []

    try:
        root = ET.fromstring(resp.content)
    except ET.ParseError as e:
        logger.debug("XML parse error for %s: %s", url, e)
        return []

    # Detect feed type and parse accordingly
    if root.tag == "{http://www.w3.org/2005/Atom}feed" or root.tag == "feed":
        return _parse_atom(root, url, cutoff)
    else:
        return _parse_rss(root, url, cutoff)


def _parse_rss(root: ET.Element, feed_url: str, cutoff: datetime) -> list[RawItem]:
    """Parse an RSS 2.0 feed."""
    channel = root.find("channel")
    if channel is None:
        return []

    source_name = _text(channel, "title") or feed_url
    items = []

    for item_el in channel.findall("item"):
        published = _parse_date_text(_text(item_el, "pubDate"))
        if published and published < cutoff:
            continue

        title = _text(item_el, "title") or ""
        link = _text(item_el, "link") or ""
        summary = _text(item_el, "description") or ""

        items.append(RawItem(
            title=unescape(title),
            url=link,
            source=source_name,
            published=published,
            summary=unescape(summary)[:1000],
        ))

    return items


def _parse_atom(root: ET.Element, feed_url: str, cutoff: datetime) -> list[RawItem]:
    """Parse an Atom feed."""
    ns = ""
    if root.tag.startswith("{"):
        ns = root.tag.split("}")[0] + "}"

    source_name = _text(root, f"{ns}title") or feed_url
    items = []

    for entry in root.findall(f"{ns}entry"):
        published = (
            _parse_date_text(_text(entry, f"{ns}published"))
            or _parse_date_text(_text(entry, f"{ns}updated"))
        )
        if published and published < cutoff:
            continue

        title = _text(entry, f"{ns}title") or ""

        # Get link — prefer rel="alternate"
        link = ""
        for link_el in entry.findall(f"{ns}link"):
            href = link_el.get("href", "")
            rel = link_el.get("rel", "alternate")
            if rel == "alternate" or not link:
                link = href

        summary_el = entry.find(f"{ns}summary")
        summary = (summary_el.text or "") if summary_el is not None else ""

        content_el = entry.find(f"{ns}content")
        content = (content_el.text or "") if content_el is not None else ""

        items.append(RawItem(
            title=unescape(title),
            url=link,
            source=source_name,
            published=published,
            summary=unescape(summary)[:1000],
            content=unescape(content)[:2000] if content else "",
        ))

    return items


def _text(parent: ET.Element, tag: str) -> str | None:
    """Get text content of a child element."""
    el = parent.find(tag)
    if el is not None and el.text:
        return el.text.strip()
    return None


def _parse_date_text(text: str | None) -> datetime | None:
    """Parse a date string into a timezone-aware datetime."""
    if not text:
        return None
    try:
        dt = parse_date(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError):
        return None
