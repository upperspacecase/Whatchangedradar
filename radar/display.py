"""Plain-text terminal display for radar signals (no external dependencies)."""

from __future__ import annotations

import sys

from radar.models import Domain, Severity, Signal

SEVERITY_ICONS = {
    Severity.SEISMIC: "!!!",
    Severity.MAJOR: " !!",
    Severity.NOTABLE: "  !",
    Severity.MINOR: "  .",
}

DOMAIN_LABELS = {
    Domain.REGULATORY: "REG",
    Domain.AI_CAPABILITIES: " AI",
    Domain.MARKET: "MKT",
    Domain.GEOPOLITICAL: "GEO",
    Domain.OTHER: "---",
}

TERM_WIDTH = 80


def render_radar(signals: list[Signal], file=None) -> None:
    """Render the radar output to terminal."""
    out = file or sys.stdout

    if not signals:
        _print_box(
            "RADAR — all clear",
            ["No signals detected in the lookback window.",
             "Either nothing changed, or your sources need updating."],
            out=out,
        )
        return

    # Header
    seismic = sum(1 for s in signals if s.severity == Severity.SEISMIC)
    major = sum(1 for s in signals if s.severity == Severity.MAJOR)
    notable = sum(1 for s in signals if s.severity == Severity.NOTABLE)

    header_parts = [f"{len(signals)} signals"]
    if seismic:
        header_parts.append(f"{seismic} SEISMIC")
    if major:
        header_parts.append(f"{major} major")
    if notable:
        header_parts.append(f"{notable} notable")

    print(file=out)
    _print_box("WHAT CHANGED RADAR", [" | ".join(header_parts)], out=out)
    print(file=out)

    # Signal cards
    for i, signal in enumerate(signals):
        _render_signal(out, signal, i + 1)


def _render_signal(out, signal: Signal, index: int) -> None:
    """Render a single signal card."""
    sev_icon = SEVERITY_ICONS.get(signal.severity, "  .")
    domain_label = DOMAIN_LABELS.get(signal.domain, "---")

    title = f"[{sev_icon}] [{domain_label}] {signal.headline}"
    lines = [
        f"  What changed:  {signal.what_changed}",
        f"  Why it matters: {signal.why_it_matters}",
    ]

    if signal.implications:
        lines.append("  Implications:")
        for imp in signal.implications:
            lines.append(f"    -> {imp}")

    source_info = signal.source_name
    if signal.published:
        source_info += f" | {signal.published.strftime('%Y-%m-%d %H:%M UTC')}"
    lines.append(f"  Source: {source_info}")
    lines.append(f"  URL:    {signal.source_url}")
    lines.append(f"  Relevance: {signal.relevance_score:.0%} ({signal.score_label})")

    _print_box(title, lines, out=out)


def render_summary_table(signals: list[Signal], file=None) -> None:
    """Compact table view of all signals."""
    out = file or sys.stdout

    print(file=out)
    print(f"{'#':>3}  {'Sev':>3}  {'Dom':>3}  {'Rel':>5}  {'Headline'}", file=out)
    print("-" * TERM_WIDTH, file=out)

    for i, signal in enumerate(signals, 1):
        sev_icon = SEVERITY_ICONS.get(signal.severity, " .").strip()
        domain_label = DOMAIN_LABELS.get(signal.domain, "---").strip()
        rel = f"{signal.relevance_score:.0%}"

        headline = signal.headline
        max_hl = TERM_WIDTH - 22
        if len(headline) > max_hl:
            headline = headline[:max_hl - 3] + "..."

        print(f"{i:>3}  {sev_icon:>3}  {domain_label:>3}  {rel:>5}  {headline}", file=out)

    print("-" * TERM_WIDTH, file=out)
    print(file=out)


def _print_box(title: str, lines: list[str], out=None) -> None:
    """Print a simple ASCII box."""
    out = out or sys.stdout
    width = max(len(title) + 4, max((len(l) for l in lines), default=0) + 4, TERM_WIDTH)

    border = "+" + "-" * (width - 2) + "+"
    title_line = f"| {title}{' ' * (width - len(title) - 4)} |"

    print(border, file=out)
    print(title_line, file=out)
    print("|" + "-" * (width - 2) + "|", file=out)
    for line in lines:
        padded = line + " " * (width - len(line) - 4)
        print(f"| {padded} |", file=out)
    print(border, file=out)
