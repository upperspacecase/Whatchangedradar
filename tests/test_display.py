"""Tests for display rendering."""

import io
import unittest
from datetime import datetime, timezone

from radar.display import render_radar, render_summary_table
from radar.models import Domain, Severity, Signal


def _make_signal(headline, domain=Domain.AI_CAPABILITIES, severity=Severity.NOTABLE, score=0.7):
    return Signal(
        headline=headline,
        domain=domain,
        severity=severity,
        relevance_score=score,
        what_changed=f"Changed: {headline}",
        why_it_matters="It matters because reasons.",
        implications=["Effect 1", "Effect 2"],
        source_url="https://example.com/article",
        source_name="Test Source",
        published=datetime(2026, 2, 23, 12, 0, tzinfo=timezone.utc),
    )


class TestRenderRadar(unittest.TestCase):
    def test_empty_signals(self):
        buf = io.StringIO()
        render_radar([], file=buf)
        output = buf.getvalue()
        self.assertIn("all clear", output)

    def test_renders_signals(self):
        signals = [
            _make_signal("AI model released", severity=Severity.MAJOR),
            _make_signal("EU regulation passed", Domain.REGULATORY, Severity.SEISMIC, 0.95),
        ]
        buf = io.StringIO()
        render_radar(signals, file=buf)
        output = buf.getvalue()
        self.assertIn("WHAT CHANGED RADAR", output)
        self.assertIn("2 signals", output)
        self.assertIn("AI model released", output)
        self.assertIn("EU regulation passed", output)
        self.assertIn("What changed:", output)
        self.assertIn("Why it matters:", output)

    def test_renders_implications(self):
        signals = [_make_signal("Test signal")]
        buf = io.StringIO()
        render_radar(signals, file=buf)
        output = buf.getvalue()
        self.assertIn("Effect 1", output)
        self.assertIn("Effect 2", output)


class TestRenderTable(unittest.TestCase):
    def test_table_output(self):
        signals = [
            _make_signal("Signal one"),
            _make_signal("Signal two", Domain.MARKET),
        ]
        buf = io.StringIO()
        render_summary_table(signals, file=buf)
        output = buf.getvalue()
        self.assertIn("Signal one", output)
        self.assertIn("Signal two", output)
        self.assertIn("70%", output)


if __name__ == "__main__":
    unittest.main()
