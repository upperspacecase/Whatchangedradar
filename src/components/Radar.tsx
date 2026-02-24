"use client";

import { useState, useCallback, useEffect } from "react";
import type { Signal, ScanResult, RadarConfig, Domain, PersonalContext } from "@/lib/types";
import { DEFAULT_CONFIG, DOMAIN_META, SEVERITY_META } from "@/lib/types";
import { SignalCard } from "./SignalCard";

const STORAGE_KEY = "radar_config";
const CACHE_KEY = "radar_last_scan";

function loadConfig(): RadarConfig {
  if (typeof window === "undefined") return DEFAULT_CONFIG;
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) {
      const parsed = JSON.parse(stored);
      return { ...DEFAULT_CONFIG, ...parsed };
    }
  } catch {}
  return DEFAULT_CONFIG;
}

function loadCache(): ScanResult | null {
  if (typeof window === "undefined") return null;
  try {
    const stored = localStorage.getItem(CACHE_KEY);
    if (stored) return JSON.parse(stored);
  } catch {}
  return null;
}

const ALL_DOMAINS: Domain[] = ["regulatory", "ai_capabilities", "market", "geopolitical"];

export function Radar() {
  const [result, setResult] = useState<ScanResult | null>(null);
  const [scanning, setScanning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [domainFilter, setDomainFilter] = useState<Domain | null>(null);

  // Load cached results on mount
  useEffect(() => {
    const cached = loadCache();
    if (cached) setResult(cached);
  }, []);

  const runScan = useCallback(async () => {
    setScanning(true);
    setError(null);

    try {
      const config = loadConfig();
      const resp = await fetch("/api/scan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });

      if (!resp.ok) throw new Error(`Scan failed: ${resp.status}`);

      const data: ScanResult = await resp.json();
      setResult(data);
      localStorage.setItem(CACHE_KEY, JSON.stringify(data));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Scan failed");
    } finally {
      setScanning(false);
    }
  }, []);

  const signals = result?.signals || [];
  const filtered = domainFilter
    ? signals.filter((s) => s.domain === domainFilter)
    : signals;

  const seismicCount = signals.filter((s) => s.severity === "seismic").length;
  const majorCount = signals.filter((s) => s.severity === "major").length;
  const notableCount = signals.filter((s) => s.severity === "notable").length;

  return (
    <>
      {/* Stats bar */}
      {result && (
        <div className="stats-bar">
          <span className="stat">
            <strong>{result.itemsScanned}</strong> items scanned
          </span>
          <span className="stat">
            <strong>{result.signalsExtracted}</strong> signals
          </span>
          {seismicCount > 0 && (
            <span className="stat" style={{ color: "var(--red)" }}>
              <strong>{seismicCount}</strong> seismic
            </span>
          )}
          {majorCount > 0 && (
            <span className="stat" style={{ color: "var(--amber)" }}>
              <strong>{majorCount}</strong> major
            </span>
          )}
          {notableCount > 0 && (
            <span className="stat" style={{ color: "var(--cyan)" }}>
              <strong>{notableCount}</strong> notable
            </span>
          )}
          <span className="stat" style={{ marginLeft: "auto" }}>
            {new Date(result.timestamp).toLocaleTimeString()}
          </span>
        </div>
      )}

      {/* Scan button + filters */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
        <div className="filter-bar" style={{ marginBottom: 0 }}>
          <button
            className={`filter-btn ${domainFilter === null ? "active" : ""}`}
            onClick={() => setDomainFilter(null)}
          >
            All
          </button>
          {ALL_DOMAINS.map((d) => (
            <button
              key={d}
              className={`filter-btn ${domainFilter === d ? "active" : ""}`}
              onClick={() => setDomainFilter(domainFilter === d ? null : d)}
            >
              {DOMAIN_META[d].label}
            </button>
          ))}
        </div>

        <button className="scan-btn" onClick={runScan} disabled={scanning}>
          {scanning && <span className="spinner" />}
          {scanning ? "Scanning..." : "Scan now"}
        </button>
      </div>

      {/* Error */}
      {error && (
        <div style={{ color: "var(--red)", padding: "0.75rem", marginBottom: "1rem", fontSize: "0.85rem", border: "1px solid var(--red)", borderRadius: "6px" }}>
          {error}
        </div>
      )}

      {/* Signal list or empty state */}
      {filtered.length > 0 ? (
        <div className="signal-list">
          {filtered.map((signal, i) => (
            <SignalCard key={`${signal.sourceUrl}-${i}`} signal={signal} />
          ))}
        </div>
      ) : result && !scanning ? (
        <div className="empty-state">
          <h2>All clear</h2>
          <p>No signals detected in the lookback window.</p>
          <p>Either nothing changed, or configure your context in settings for better filtering.</p>
        </div>
      ) : !scanning ? (
        <div className="empty-state">
          <h2>Ready to scan</h2>
          <p>Hit &quot;Scan now&quot; to pull the latest signals from your configured sources.</p>
          <p style={{ marginTop: "0.5rem" }}>
            <a href="/settings">Configure your context</a> for personalized relevance scoring.
          </p>
        </div>
      ) : null}
    </>
  );
}
