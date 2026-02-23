"""CLI entry point for the What Changed Radar."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from radar.config import RadarConfig
from radar.display import render_radar, render_summary_table
from radar.engine import scan


def main():
    parser = argparse.ArgumentParser(
        prog="radar",
        description="What Changed Radar — Signal, not noise.",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # scan command
    scan_parser = subparsers.add_parser("scan", help="Run a radar scan")
    scan_parser.add_argument(
        "--config", "-c",
        type=Path,
        default=None,
        help="Path to config file (default: ~/.config/radar/config.yaml)",
    )
    scan_parser.add_argument(
        "--lookback",
        type=int,
        default=None,
        help="Override lookback window in hours",
    )
    scan_parser.add_argument(
        "--table",
        action="store_true",
        help="Show compact table view instead of detailed cards",
    )
    scan_parser.add_argument(
        "--domain",
        choices=["regulatory", "ai_capabilities", "market", "geopolitical"],
        action="append",
        help="Filter to specific domain(s)",
    )
    scan_parser.add_argument(
        "--min-score",
        type=float,
        default=None,
        help="Override minimum relevance score (0.0-1.0)",
    )
    scan_parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Verbose logging",
    )

    # init command
    subparsers.add_parser("init", help="Create default config file")

    # config command
    subparsers.add_parser("config", help="Show current config location and status")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    if args.command == "init":
        _cmd_init()
    elif args.command == "config":
        _cmd_config()
    elif args.command == "scan":
        _cmd_scan(args)


def _cmd_init():
    path = RadarConfig.init_default()
    print(f"Config created at: {path}")
    print()
    print("Edit this file to personalize your radar:")
    print("  - Set your role, industries, technologies, regions")
    print("  - Add/remove RSS feeds and web sources")
    print("  - Set your ANTHROPIC_API_KEY for LLM-powered classification")
    print()
    print("Then run: radar scan")


def _cmd_config():
    from radar.config import CONFIG_PATH
    if CONFIG_PATH.exists():
        print(f"Config found: {CONFIG_PATH}")
        config = RadarConfig.load()
        print(f"  Feeds: {len(config.rss_feeds)}")
        print(f"  Web sources: {len(config.web_sources)}")
        print(f"  Domains: {', '.join(config.domains)}")
        print(f"  LLM: {config.llm_model}")
        print(f"  API key: {'configured' if config.api_key else 'NOT SET'}")
        print(f"  Context: {config.context.role or '(not configured)'}")
    else:
        print(f"No config found. Run 'radar init' to create one.")


def _cmd_scan(args):
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s: %(message)s",
    )

    config = RadarConfig.load(args.config)

    if args.lookback is not None:
        config.lookback_hours = args.lookback
    if args.min_score is not None:
        config.min_signal_score = args.min_score

    print("Scanning...", file=sys.stderr)
    signals = scan(config)
    print(f"Done. {len(signals)} signals.", file=sys.stderr)

    # Filter by domain if specified
    if args.domain:
        signals = [s for s in signals if s.domain.value in args.domain]

    if args.table:
        render_summary_table(signals)
    else:
        render_radar(signals)


if __name__ == "__main__":
    main()
