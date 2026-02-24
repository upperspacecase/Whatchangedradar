"use client";

import { useState, useEffect } from "react";
import type { RadarConfig } from "@/lib/types";
import { DEFAULT_CONFIG } from "@/lib/types";

const STORAGE_KEY = "radar_config";

function loadConfig(): RadarConfig {
  if (typeof window === "undefined") return DEFAULT_CONFIG;
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored) return { ...DEFAULT_CONFIG, ...JSON.parse(stored) };
  } catch {}
  return DEFAULT_CONFIG;
}

export default function SettingsPage() {
  const [config, setConfig] = useState<RadarConfig>(DEFAULT_CONFIG);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    setConfig(loadConfig());
  }, []);

  const updateContext = (field: string, value: string) => {
    setConfig((prev) => ({
      ...prev,
      context: {
        ...prev.context,
        [field]: field === "role" ? value : value.split(",").map((s) => s.trim()).filter(Boolean),
      },
    }));
    setSaved(false);
  };

  const updateFeeds = (value: string) => {
    setConfig((prev) => ({
      ...prev,
      feeds: value.split("\n").map((s) => s.trim()).filter(Boolean),
    }));
    setSaved(false);
  };

  const save = () => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(config));
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="container">
      <header className="header">
        <div>
          <h1>Settings</h1>
          <span className="header-subtitle">Configure your radar context.</span>
        </div>
        <nav className="nav-links">
          <a href="/">← Back to radar</a>
        </nav>
      </header>

      <div className="settings-form">
        <div className="form-group">
          <label>Your role</label>
          <input
            type="text"
            value={config.context.role}
            onChange={(e) => updateContext("role", e.target.value)}
            placeholder="e.g. CTO at a fintech startup"
          />
          <div className="form-hint">Who you are — helps score relevance.</div>
        </div>

        <div className="form-group">
          <label>Industries</label>
          <input
            type="text"
            value={config.context.industries.join(", ")}
            onChange={(e) => updateContext("industries", e.target.value)}
            placeholder="e.g. fintech, payments, SaaS"
          />
          <div className="form-hint">Comma-separated.</div>
        </div>

        <div className="form-group">
          <label>Technologies</label>
          <input
            type="text"
            value={config.context.technologies.join(", ")}
            onChange={(e) => updateContext("technologies", e.target.value)}
            placeholder="e.g. python, kubernetes, LLMs"
          />
          <div className="form-hint">Comma-separated.</div>
        </div>

        <div className="form-group">
          <label>Regions</label>
          <input
            type="text"
            value={config.context.regions.join(", ")}
            onChange={(e) => updateContext("regions", e.target.value)}
            placeholder="e.g. US, EU, Southeast Asia"
          />
          <div className="form-hint">Comma-separated.</div>
        </div>

        <div className="form-group">
          <label>Active concerns</label>
          <input
            type="text"
            value={config.context.concerns.join(", ")}
            onChange={(e) => updateContext("concerns", e.target.value)}
            placeholder="e.g. AI regulation, Series B fundraising, compute costs"
          />
          <div className="form-hint">What&apos;s on your mind right now.</div>
        </div>

        <hr style={{ border: "none", borderTop: "1px solid var(--border)", margin: "0.5rem 0" }} />

        <div className="form-group">
          <label>RSS / Atom feeds</label>
          <textarea
            value={config.feeds.join("\n")}
            onChange={(e) => updateFeeds(e.target.value)}
            rows={10}
            placeholder="One feed URL per line"
          />
          <div className="form-hint">One URL per line. These are fetched server-side when you scan.</div>
        </div>

        <div style={{ display: "flex", gap: "1.5rem" }}>
          <div className="form-group" style={{ flex: 1 }}>
            <label>Lookback (hours)</label>
            <input
              type="number"
              value={config.lookbackHours}
              onChange={(e) => {
                setConfig((prev) => ({ ...prev, lookbackHours: Number(e.target.value) || 24 }));
                setSaved(false);
              }}
              min={1}
              max={168}
            />
          </div>
          <div className="form-group" style={{ flex: 1 }}>
            <label>Min relevance score</label>
            <input
              type="number"
              value={config.minScore}
              onChange={(e) => {
                setConfig((prev) => ({ ...prev, minScore: Number(e.target.value) || 0.4 }));
                setSaved(false);
              }}
              min={0}
              max={1}
              step={0.1}
            />
          </div>
          <div className="form-group" style={{ flex: 1 }}>
            <label>Max signals</label>
            <input
              type="number"
              value={config.maxItems}
              onChange={(e) => {
                setConfig((prev) => ({ ...prev, maxItems: Number(e.target.value) || 20 }));
                setSaved(false);
              }}
              min={1}
              max={100}
            />
          </div>
        </div>

        <button className="save-btn" onClick={save}>
          {saved ? "Saved ✓" : "Save settings"}
        </button>

        <div className="form-hint" style={{ marginTop: "-0.5rem" }}>
          Settings are stored in your browser. To enable AI-powered classification, set <code>ANTHROPIC_API_KEY</code> as an environment variable on your Vercel deployment.
        </div>
      </div>
    </div>
  );
}
