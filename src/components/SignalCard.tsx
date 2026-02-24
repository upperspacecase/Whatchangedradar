"use client";

import type { Signal } from "@/lib/types";
import { scoreLabel, DOMAIN_META, SEVERITY_META } from "@/lib/types";

export function SignalCard({ signal }: { signal: Signal }) {
  const sev = SEVERITY_META[signal.severity];
  const dom = DOMAIN_META[signal.domain];
  const relLabel = scoreLabel(signal.relevanceScore);
  const relClass =
    signal.relevanceScore >= 0.7 ? "relevance-high" :
    signal.relevanceScore >= 0.4 ? "relevance-med" : "relevance-low";

  const published = signal.published
    ? new Date(signal.published).toLocaleString("en-US", {
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
        timeZoneName: "short",
      })
    : null;

  return (
    <div className={`signal-card severity-${signal.severity}`}>
      <div className="signal-header">
        <span className={`signal-severity sev-${signal.severity}`}>
          {sev.label}
        </span>
        <span className={`signal-domain domain-${signal.domain}`}>
          {dom.label}
        </span>
        <span className="signal-headline">{signal.headline}</span>
      </div>

      <dl className="signal-body">
        <dt>What changed: </dt>
        <dd>{signal.whatChanged}</dd>

        <dt>Why it matters: </dt>
        <dd>{signal.whyItMatters}</dd>
      </dl>

      {signal.implications.length > 0 && (
        <ul className="signal-implications">
          {signal.implications.map((imp, i) => (
            <li key={i}>{imp}</li>
          ))}
        </ul>
      )}

      <div className="signal-meta">
        <span>
          {signal.sourceName}
          {published && ` · ${published}`}
          {signal.sourceUrl && (
            <>
              {" · "}
              <a href={signal.sourceUrl} target="_blank" rel="noopener noreferrer">
                source
              </a>
            </>
          )}
        </span>
        <span className={`signal-relevance ${relClass}`}>
          {Math.round(signal.relevanceScore * 100)}% — {relLabel}
        </span>
      </div>
    </div>
  );
}
