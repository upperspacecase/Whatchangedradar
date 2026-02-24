export type Domain = "regulatory" | "ai_capabilities" | "market" | "geopolitical" | "other";

export type Severity = "seismic" | "major" | "notable" | "minor";

export interface RawItem {
  title: string;
  url: string;
  source: string;
  published: string | null; // ISO string
  summary: string;
  content: string;
}

export interface Signal {
  headline: string;
  domain: Domain;
  severity: Severity;
  relevanceScore: number; // 0.0 - 1.0
  whatChanged: string;
  whyItMatters: string;
  implications: string[];
  sourceUrl: string;
  sourceName: string;
  published: string | null;
}

export interface PersonalContext {
  role: string;
  industries: string[];
  technologies: string[];
  regions: string[];
  concerns: string[];
}

export interface RadarConfig {
  context: PersonalContext;
  feeds: string[];
  lookbackHours: number;
  minScore: number;
  maxItems: number;
}

export interface ScanResult {
  signals: Signal[];
  itemsScanned: number;
  signalsExtracted: number;
  timestamp: string;
}

export function scoreLabel(score: number): string {
  if (score >= 0.8) return "DIRECT IMPACT";
  if (score >= 0.6) return "HIGH RELEVANCE";
  if (score >= 0.4) return "MONITOR";
  return "BACKGROUND";
}

export const DEFAULT_CONFIG: RadarConfig = {
  context: {
    role: "",
    industries: [],
    technologies: [],
    regions: [],
    concerns: [],
  },
  feeds: [
    // Regulatory / policy
    "https://www.federalregister.gov/documents/search.atom?conditions%5Btype%5D=RULE",
    // AI / tech
    "https://feeds.arstechnica.com/arstechnica/technology-lab",
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://blog.google/technology/ai/rss/",
    "https://openai.com/blog/rss.xml",
    "https://www.anthropic.com/feed",
    // Markets
    "https://feeds.bloomberg.com/markets/news.rss",
    // Geopolitics
    "https://feeds.bbci.co.uk/news/world/rss.xml",
    "https://rss.nytimes.com/services/xml/rss/nyt/World.xml",
  ],
  lookbackHours: 24,
  minScore: 0.4,
  maxItems: 20,
};

export const DOMAIN_META: Record<Domain, { label: string; color: string; bgColor: string }> = {
  regulatory: { label: "REG", color: "text-red-400", bgColor: "bg-red-950" },
  ai_capabilities: { label: "AI", color: "text-purple-400", bgColor: "bg-purple-950" },
  market: { label: "MKT", color: "text-green-400", bgColor: "bg-green-950" },
  geopolitical: { label: "GEO", color: "text-blue-400", bgColor: "bg-blue-950" },
  other: { label: "OTHER", color: "text-zinc-400", bgColor: "bg-zinc-800" },
};

export const SEVERITY_META: Record<Severity, { icon: string; color: string; label: string }> = {
  seismic: { icon: "!!!", color: "text-red-500", label: "SEISMIC" },
  major: { icon: "!!", color: "text-amber-400", label: "MAJOR" },
  notable: { icon: "!", color: "text-cyan-400", label: "NOTABLE" },
  minor: { icon: "·", color: "text-zinc-500", label: "MINOR" },
};
