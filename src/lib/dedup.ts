import type { Signal } from "./types";

/**
 * Collapse near-duplicate signals, keeping the highest-scored version.
 */
export function deduplicate(signals: Signal[], threshold = 0.6): Signal[] {
  if (!signals.length) return [];

  // Sort by relevance descending so we keep the best version
  const sorted = [...signals].sort((a, b) => b.relevanceScore - a.relevanceScore);
  const kept: Signal[] = [];

  for (const signal of sorted) {
    const isDup = kept.some((existing) => isSimilar(signal, existing, threshold));
    if (!isDup) {
      kept.push(signal);
    }
  }

  return kept;
}

function isSimilar(a: Signal, b: Signal, threshold: number): boolean {
  if (a.domain !== b.domain) return false;

  const wordsA = new Set(a.headline.toLowerCase().split(/\s+/));
  const wordsB = new Set(b.headline.toLowerCase().split(/\s+/));

  if (!wordsA.size || !wordsB.size) return false;

  let overlap = 0;
  for (const w of wordsA) {
    if (wordsB.has(w)) overlap++;
  }

  return overlap / Math.min(wordsA.size, wordsB.size) >= threshold;
}
