import type { RawItem } from "./types";

/**
 * Fetch and parse multiple RSS/Atom feeds, return items within the lookback window.
 * Runs server-side only.
 */
export async function fetchFeeds(
  feedUrls: string[],
  lookbackHours: number
): Promise<RawItem[]> {
  const cutoff = new Date(Date.now() - lookbackHours * 60 * 60 * 1000);

  const results = await Promise.allSettled(
    feedUrls.map((url) => fetchOneFeed(url, cutoff))
  );

  const items: RawItem[] = [];
  for (const result of results) {
    if (result.status === "fulfilled") {
      items.push(...result.value);
    }
  }

  // Sort by published date descending
  items.sort((a, b) => {
    const da = a.published ? new Date(a.published).getTime() : 0;
    const db = b.published ? new Date(b.published).getTime() : 0;
    return db - da;
  });

  return items;
}

async function fetchOneFeed(url: string, cutoff: Date): Promise<RawItem[]> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15000);

  try {
    const resp = await fetch(url, {
      signal: controller.signal,
      headers: { "User-Agent": "WhatChangedRadar/0.1" },
    });
    if (!resp.ok) return [];
    const xml = await resp.text();
    return parseFeed(xml, url, cutoff);
  } catch {
    return [];
  } finally {
    clearTimeout(timeout);
  }
}

/**
 * Parse RSS 2.0 or Atom feed XML using regex-based extraction.
 * No external XML parser needed — RSS/Atom are simple enough.
 */
function parseFeed(xml: string, feedUrl: string, cutoff: Date): RawItem[] {
  // Detect feed type
  if (xml.includes("<feed") && xml.includes("xmlns=\"http://www.w3.org/2005/Atom\"")) {
    return parseAtom(xml, feedUrl, cutoff);
  }
  return parseRSS(xml, feedUrl, cutoff);
}

function parseRSS(xml: string, feedUrl: string, cutoff: Date): RawItem[] {
  const sourceName = extractTag(xml, "title") || feedUrl;
  const items: RawItem[] = [];

  const itemBlocks = xml.match(/<item[\s>][\s\S]*?<\/item>/gi) || [];
  for (const block of itemBlocks) {
    const pubDateStr = extractTag(block, "pubDate");
    const published = pubDateStr ? parseDate(pubDateStr) : null;

    if (published && published < cutoff) continue;

    const title = stripCdata(extractTag(block, "title") || "");
    const link = extractTag(block, "link") || "";
    const description = stripCdata(extractTag(block, "description") || "");

    if (!title) continue;

    items.push({
      title: decodeEntities(title),
      url: link.trim(),
      source: decodeEntities(sourceName),
      published: published?.toISOString() || null,
      summary: decodeEntities(description).slice(0, 1000),
      content: "",
    });
  }

  return items;
}

function parseAtom(xml: string, feedUrl: string, cutoff: Date): RawItem[] {
  const sourceName = extractTag(xml.split(/<entry[\s>]/)[0], "title") || feedUrl;
  const items: RawItem[] = [];

  const entryBlocks = xml.match(/<entry[\s>][\s\S]*?<\/entry>/gi) || [];
  for (const block of entryBlocks) {
    const publishedStr = extractTag(block, "published") || extractTag(block, "updated");
    const published = publishedStr ? parseDate(publishedStr) : null;

    if (published && published < cutoff) continue;

    const title = stripCdata(extractTag(block, "title") || "");

    // Extract link href from <link ... href="..." />
    const linkMatch = block.match(/<link[^>]*rel=["']alternate["'][^>]*href=["']([^"']+)["']/i)
      || block.match(/<link[^>]*href=["']([^"']+)["']/i);
    const link = linkMatch ? linkMatch[1] : "";

    const summary = stripCdata(extractTag(block, "summary") || "");
    const content = stripCdata(extractTag(block, "content") || "");

    if (!title) continue;

    items.push({
      title: decodeEntities(title),
      url: link,
      source: decodeEntities(sourceName),
      published: published?.toISOString() || null,
      summary: decodeEntities(summary).slice(0, 1000),
      content: decodeEntities(content).slice(0, 2000),
    });
  }

  return items;
}

function extractTag(xml: string, tag: string): string | null {
  // Match both <tag>content</tag> and <ns:tag>content</ns:tag>
  const re = new RegExp(`<(?:[a-z0-9]+:)?${tag}[^>]*>([\\s\\S]*?)<\\/(?:[a-z0-9]+:)?${tag}>`, "i");
  const match = xml.match(re);
  return match ? match[1].trim() : null;
}

function stripCdata(text: string): string {
  return text.replace(/^<!\[CDATA\[/, "").replace(/\]\]>$/, "").trim();
}

function decodeEntities(text: string): string {
  return text
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/&apos;/g, "'")
    .replace(/<[^>]+>/g, ""); // Strip any remaining HTML tags
}

function parseDate(str: string): Date | null {
  const d = new Date(str);
  return isNaN(d.getTime()) ? null : d;
}
