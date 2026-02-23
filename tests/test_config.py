"""Tests for configuration management."""

import tempfile
import unittest
from pathlib import Path

import yaml

from radar.config import PersonalContext, RadarConfig, _deep_merge


class TestPersonalContext(unittest.TestCase):
    def test_empty_context(self):
        ctx = PersonalContext()
        self.assertEqual(ctx.to_prompt(), "No personal context configured.")

    def test_full_context(self):
        ctx = PersonalContext(
            role="CTO at a fintech startup",
            industries=["fintech", "banking"],
            technologies=["python", "kubernetes"],
            regions=["US", "EU"],
            concerns=["AI regulation", "data privacy"],
        )
        prompt = ctx.to_prompt()
        self.assertIn("CTO", prompt)
        self.assertIn("fintech", prompt)
        self.assertIn("python", prompt)
        self.assertIn("US", prompt)
        self.assertIn("AI regulation", prompt)


class TestDeepMerge(unittest.TestCase):
    def test_simple_override(self):
        base = {"a": 1, "b": 2}
        override = {"b": 3}
        self.assertEqual(_deep_merge(base, override), {"a": 1, "b": 3})

    def test_nested_merge(self):
        base = {"a": {"x": 1, "y": 2}}
        override = {"a": {"y": 3}}
        self.assertEqual(_deep_merge(base, override), {"a": {"x": 1, "y": 3}})

    def test_no_mutation(self):
        base = {"a": 1}
        override = {"b": 2}
        _deep_merge(base, override)
        self.assertNotIn("b", base)


class TestRadarConfig(unittest.TestCase):
    def test_load_defaults(self):
        config = RadarConfig.load(Path("/nonexistent/path/config.yaml"))
        self.assertGreater(len(config.rss_feeds), 0)
        self.assertEqual(config.lookback_hours, 24)
        self.assertAlmostEqual(config.min_signal_score, 0.4)

    def test_load_with_overrides(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump({
                "radar": {"lookback_hours": 48, "max_items": 5},
                "context": {"role": "test engineer"},
            }, f)
            f.flush()

            config = RadarConfig.load(Path(f.name))
            self.assertEqual(config.lookback_hours, 48)
            self.assertEqual(config.max_items, 5)
            self.assertEqual(config.context.role, "test engineer")
            self.assertGreater(len(config.rss_feeds), 0)

    def test_init_default_creates_file(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "config.yaml"
            result = RadarConfig.init_default(path)
            self.assertTrue(result.exists())
            data = yaml.safe_load(path.read_text())
            self.assertIn("sources", data)
            self.assertIn("radar", data)
            self.assertIn("context", data)


if __name__ == "__main__":
    unittest.main()
