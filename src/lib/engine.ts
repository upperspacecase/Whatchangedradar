import type { RadarConfig, ScanResult, Signal } from "./types";
import { fetchFeeds } from "./feeds";
import { classifyItems } from "./classifier";
import { deduplicate } from "./dedup";

const SEVERITY_ORDER: Record<string, number> = {
  seismic: 0,
  major: 1,
  notable: 2,
  minor: 3,
};

/**
 * Run a full radar scan. Server-side only.
 */
export async function scan(config: RadarConfig, apiKey: string | undefined): Promise<ScanResult> {
  // 1. Fetch from all sources
  const items = await fetchFeeds(config.feeds, config.lookbackHours);

  if (!items.length) {
    return {
      signals: [],
      itemsScanned: 0,
      signalsExtracted: 0,
      timestamp: new Date().toISOString(),
    };
  }

  // 2. Classify — extract signals from noise
  let signals = await classifyItems(items, config, apiKey);

  // 3. Filter by minimum relevance
  signals = signals.filter((s) => s.relevanceScore >= config.minScore);

  // 4. Deduplicate
  signals = deduplicate(signals);

  // 5. Sort: severity first, then relevance
  signals.sort((a, b) => {
    const sevDiff = (SEVERITY_ORDER[a.severity] ?? 4) - (SEVERITY_ORDER[b.severity] ?? 4);
    if (sevDiff !== 0) return sevDiff;
    return b.relevanceScore - a.relevanceScore;
  });

  // 6. Trim
  signals = signals.slice(0, config.maxItems);

  return {
    signals,
    itemsScanned: items.length,
    signalsExtracted: signals.length,
    timestamp: new Date().toISOString(),
  };
}
