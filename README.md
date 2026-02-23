# What Changed Radar

Signal, not noise.

Monitors regulatory shifts, AI capability jumps, market disruptions, and geopolitical moves — filtered to things that actually affect your life and plans.

## How it works

```
RSS/Atom feeds ──┐
                 ├──► Fetch ──► Classify ──► Score ──► Deduplicate ──► Display
Web pages ───────┘
```

1. **Fetch** — Pulls from RSS feeds and monitored web pages concurrently
2. **Classify** — Claude separates actual *changes* from commentary/noise (falls back to keyword matching without an API key)
3. **Score** — Rates relevance against your personal context (role, industries, technologies, regions, active concerns)
4. **Deduplicate** — Collapses similar signals
5. **Display** — Terminal output with severity levels and domain tags

## Domains

| Tag | Domain |
|-----|--------|
| REG | Regulatory — laws, rulings, compliance changes |
| AI  | AI Capabilities — model releases, benchmarks, capability jumps |
| MKT | Market — acquisitions, funding, disruptions |
| GEO | Geopolitical — conflicts, treaties, policy shifts |

## Severity levels

- **SEISMIC** `!!!` — Rewrites the rules of the game
- **MAJOR** `!!` — Changes plans for many people
- **NOTABLE** `!` — Worth knowing, may require action
- **MINOR** `.` — Background shift, watch list

## Quick start

```bash
# 1. Initialize config
python -m radar.cli init

# 2. Edit ~/.config/radar/config.yaml with your context
#    - Set your role, industries, technologies, regions
#    - Add/remove RSS feeds
#    - Set ANTHROPIC_API_KEY env var for LLM classification

# 3. Run a scan
python -m radar.cli scan

# Compact table view
python -m radar.cli scan --table

# Filter to AI signals only
python -m radar.cli scan --domain ai_capabilities

# Look back 48 hours
python -m radar.cli scan --lookback 48

# Lower the relevance threshold
python -m radar.cli scan --min-score 0.2
```

## Configuration

Config lives at `~/.config/radar/config.yaml`. Key sections:

```yaml
context:
  role: "CTO at a fintech startup"
  industries: [fintech, payments]
  technologies: [python, kubernetes, LLMs]
  regions: [US, EU]
  concerns: [AI regulation, Series B fundraising]

sources:
  rss:
    - https://feeds.arstechnica.com/arstechnica/technology-lab
    - https://www.federalregister.gov/documents/search.atom?conditions%5Btype%5D=RULE
    # ... add your own feeds
  web:
    - https://some-page-to-monitor.com/policy

radar:
  lookback_hours: 24
  min_signal_score: 0.4
  max_items: 20

llm:
  model: claude-sonnet-4-20250514
  api_key_env: ANTHROPIC_API_KEY
```

## Without an API key

Works without Claude. Falls back to keyword-based classification — less precise, but still functional. Set `ANTHROPIC_API_KEY` for the full experience.

## Running tests

```bash
python -m unittest discover -s tests -v
```
