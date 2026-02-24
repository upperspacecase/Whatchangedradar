import type { Domain, PersonalContext, RawItem, Severity, Signal, RadarConfig } from "./types";

const BATCH_SIZE = 15;

const TRIAGE_SYSTEM = `You are a signal analyst for a personal radar system. Your job is to separate signal from noise.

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
- Be ruthless. Most items are noise. That's fine. Return empty for noise.`;

function contextToPrompt(ctx: PersonalContext): string {
  const parts: string[] = [];
  if (ctx.role) parts.push(`Role: ${ctx.role}`);
  if (ctx.industries.length) parts.push(`Industries: ${ctx.industries.join(", ")}`);
  if (ctx.technologies.length) parts.push(`Technologies: ${ctx.technologies.join(", ")}`);
  if (ctx.regions.length) parts.push(`Regions: ${ctx.regions.join(", ")}`);
  if (ctx.concerns.length) parts.push(`Active concerns: ${ctx.concerns.join(", ")}`);
  return parts.length ? parts.join("\n") : "No personal context configured.";
}

/**
 * Classify items using Claude API. Falls back to keyword matching if no API key.
 */
export async function classifyItems(
  items: RawItem[],
  config: RadarConfig,
  apiKey: string | undefined
): Promise<Signal[]> {
  if (!items.length) return [];
  if (!apiKey) return fallbackClassify(items, config);

  const allSignals: Signal[] = [];
  for (let i = 0; i < items.length; i += BATCH_SIZE) {
    const batch = items.slice(i, i + BATCH_SIZE);
    const signals = await classifyOneBatch(batch, config, apiKey);
    allSignals.push(...signals);
  }
  return allSignals;
}

async function classifyOneBatch(
  items: RawItem[],
  config: RadarConfig,
  apiKey: string
): Promise<Signal[]> {
  const itemsData = items.map((item, idx) => ({
    index: idx,
    title: item.title,
    source: item.source,
    url: item.url,
    text: textForAnalysis(item).slice(0, 1500),
  }));

  const userMsg = `## Your user's context
${contextToPrompt(config.context)}

## Items to triage (JSON array)
${JSON.stringify(itemsData, null, 2)}

## Instructions
For each item that represents an ACTUAL CHANGE, return a JSON object. Skip items that are noise.

Return a JSON array of signal objects. Each signal object:
{
  "item_index": <int>,
  "headline": "<crisp one-line headline of what changed>",
  "domain": "regulatory|ai_capabilities|market|geopolitical|other",
  "severity": "seismic|major|notable|minor",
  "relevance_score": <float 0.0-1.0>,
  "what_changed": "<one sentence: what specifically shifted>",
  "why_it_matters": "<one sentence: concrete impact on the user>",
  "implications": ["<downstream effect 1>", "<downstream effect 2>"]
}

Return ONLY the JSON array. No markdown, no explanation.`;

  try {
    const resp = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "x-api-key": apiKey,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
      },
      body: JSON.stringify({
        model: "claude-sonnet-4-20250514",
        max_tokens: 4096,
        system: TRIAGE_SYSTEM,
        messages: [{ role: "user", content: userMsg }],
      }),
    });

    if (!resp.ok) {
      console.error(`Claude API error: ${resp.status}`);
      return [];
    }

    const data = await resp.json();
    let text: string = data.content[0].text.trim();

    // Strip markdown code fences if present
    if (text.startsWith("```")) {
      text = text.split("\n").slice(1).join("\n");
      if (text.endsWith("```")) text = text.slice(0, -3);
      text = text.trim();
    }

    let parsed = JSON.parse(text);
    if (!Array.isArray(parsed)) parsed = [parsed];

    const signals: Signal[] = [];
    for (const obj of parsed) {
      const idx = obj.item_index;
      if (typeof idx !== "number" || idx < 0 || idx >= items.length) continue;

      const raw = items[idx];
      signals.push({
        headline: obj.headline || raw.title,
        domain: obj.domain || "other",
        severity: obj.severity || "minor",
        relevanceScore: Number(obj.relevance_score) || 0,
        whatChanged: obj.what_changed || "",
        whyItMatters: obj.why_it_matters || "",
        implications: obj.implications || [],
        sourceUrl: raw.url,
        sourceName: raw.source,
        published: raw.published,
      });
    }
    return signals;
  } catch (e) {
    console.error("LLM classification failed:", e);
    return [];
  }
}

// ── Keyword fallback ──────────────────────────────────────────

const DOMAIN_KEYWORDS: Record<Domain, string[]> = {
  regulatory: [
    "regulation", "regulatory", "law", "legislation", "compliance",
    "executive order", "ruling", "mandate", "ban", "sanction",
    "fda", "sec", "ftc", "eu", "gdpr", "act",
  ],
  ai_capabilities: [
    "ai", "artificial intelligence", "model", "gpt", "claude",
    "llm", "neural", "training", "benchmark", "capability",
    "machine learning", "deep learning", "transformer",
  ],
  market: [
    "market", "stock", "acquisition", "merger", "ipo", "funding",
    "valuation", "revenue", "earnings", "billion", "startup",
    "investment", "venture", "layoff",
  ],
  geopolitical: [
    "war", "conflict", "treaty", "election", "sanctions",
    "trade", "tariff", "diplomacy", "nato",
    "china", "russia", "ukraine", "taiwan",
  ],
  other: [],
};

const SEVERITY_KEYWORDS: [Severity, string[]][] = [
  ["seismic", ["unprecedented", "historic", "emergency", "crisis", "war"]],
  ["major", ["announces", "launches", "acquires", "bans", "passes"]],
  ["notable", ["plans", "considers", "updates", "releases", "reveals"]],
];

export function fallbackClassify(items: RawItem[], config: RadarConfig): Signal[] {
  const signals: Signal[] = [];

  for (const item of items) {
    const text = textForAnalysis(item).toLowerCase();

    // Determine domain
    let domain: Domain = "other";
    let bestCount = 0;
    for (const [d, keywords] of Object.entries(DOMAIN_KEYWORDS) as [Domain, string[]][]) {
      if (d === "other") continue;
      const count = keywords.filter((kw) => text.includes(kw)).length;
      if (count > bestCount) {
        bestCount = count;
        domain = d;
      }
    }

    if (domain === "other") continue; // Filter noise

    // Determine severity
    let severity: Severity = "minor";
    for (const [sev, keywords] of SEVERITY_KEYWORDS) {
      if (keywords.some((kw) => text.includes(kw))) {
        severity = sev;
        break;
      }
    }

    // Relevance score
    const relevance = keywordRelevance(text, config.context);

    signals.push({
      headline: item.title,
      domain,
      severity,
      relevanceScore: relevance,
      whatChanged: item.title,
      whyItMatters: "Matched by keyword analysis (no API key configured).",
      implications: [],
      sourceUrl: item.url,
      sourceName: item.source,
      published: item.published,
    });
  }

  return signals;
}

function keywordRelevance(text: string, ctx: PersonalContext): number {
  const terms = [...ctx.industries, ...ctx.technologies, ...ctx.regions, ...ctx.concerns];
  if (!terms.length) return 0.5;
  const matches = terms.filter((t) => text.includes(t.toLowerCase())).length;
  return Math.min(1.0, matches / Math.max(terms.length * 0.3, 1));
}

function textForAnalysis(item: RawItem): string {
  const parts = [item.title];
  if (item.summary) parts.push(item.summary);
  if (item.content) parts.push(item.content.slice(0, 2000));
  return parts.join("\n\n");
}
