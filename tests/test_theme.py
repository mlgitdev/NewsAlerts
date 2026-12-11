"""Unit tests for v3.0.0 default iOS Glass theme, intensity clamping, topbar popover, and sibling parity."""
from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import app.config as cfg_mod
from app.config import Config, DEFAULT_CONFIG, _merge

ROOT = Path(__file__).resolve().parent.parent


class TestGlassThemeConfig(unittest.TestCase):
    def test_defaults_enable_ios_glass_theme_at_65_percent(self):
        self.assertEqual(DEFAULT_CONFIG["ui"]["theme"], "glass")
        self.assertEqual(DEFAULT_CONFIG["ui"]["glass_intensity"], 65)

    def test_legacy_config_upgrades_to_glass_default_without_losing_ui_prefs(self):
        legacy = {"ui": {"always_on_top": True, "font_size": 15, "news_width": 480}}
        merged = _merge(DEFAULT_CONFIG, legacy)
        self.assertEqual(merged["ui"]["theme"], "glass")
        self.assertEqual(merged["ui"]["glass_intensity"], 65)
        self.assertTrue(merged["ui"]["always_on_top"])
        self.assertEqual(merged["ui"]["font_size"], 15)
        self.assertEqual(merged["ui"]["news_width"], 480)

    def test_merge_preserves_standard_theme_and_clamps_intensity(self):
        std = _merge(DEFAULT_CONFIG, {"ui": {"theme": "standard", "glass_intensity": 25}})
        self.assertEqual(std["ui"]["theme"], "standard")
        self.assertEqual(std["ui"]["glass_intensity"], 25)

        self.assertEqual(_merge(DEFAULT_CONFIG, {"ui": {"glass_intensity": -20}})["ui"]["glass_intensity"], 0)
        self.assertEqual(_merge(DEFAULT_CONFIG, {"ui": {"glass_intensity": 180}})["ui"]["glass_intensity"], 100)
        self.assertEqual(_merge(DEFAULT_CONFIG, {"ui": {"glass_intensity": "bad"}})["ui"]["glass_intensity"], 65)
        self.assertEqual(_merge(DEFAULT_CONFIG, {"ui": {"theme": "unknown"}})["ui"]["theme"], "glass")

    def test_theme_and_intensity_persist_across_config_reloads(self):
        with tempfile.TemporaryDirectory() as td:
            app_dir = Path(td)
            cfg_path = app_dir / "config.json"
            with patch.object(cfg_mod, "APP_DIR", app_dir), patch.object(cfg_mod, "CONFIG_PATH", cfg_path):
                c1 = Config()
                data = c1.get()
                self.assertEqual(data["ui"]["theme"], "glass")
                self.assertEqual(data["ui"]["glass_intensity"], 65)

                data["ui"]["theme"] = "standard"
                data["ui"]["glass_intensity"] = 42
                c1.update(data)

                raw = json.loads(cfg_path.read_text(encoding="utf-8"))
                self.assertEqual(raw["ui"]["theme"], "standard")
                self.assertEqual(raw["ui"]["glass_intensity"], 42)

                c2 = Config()
                self.assertEqual(c2.get()["ui"]["theme"], "standard")
                self.assertEqual(c2.get()["ui"]["glass_intensity"], 42)


class TestGlassThemeFrontendAndContracts(unittest.TestCase):
    def test_version_is_major_3_and_wiki_footer_matches(self):
        from app.version import SemVer
        ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        parsed = SemVer.parse(ver)
        self.assertGreaterEqual(parsed.major, 3)
        footer = (ROOT / "docs" / "wiki" / "_Footer.md").read_text(encoding="utf-8")
        self.assertIn(f"v{ver}", footer)

    def test_util_js_exposes_shared_apply_theme_with_readability_floor(self):
        util_js = (ROOT / "web" / "js" / "util.js").read_text(encoding="utf-8")
        self.assertIn("applyTheme(", util_js)
        self.assertIn("theme-glass", util_js)
        self.assertIn("theme-standard", util_js)
        self.assertIn("--g-surface-a", util_js)
        self.assertIn("--g-blur", util_js)

    def test_topbar_has_compact_glass_percentage_trigger_and_popout_tape_syncs_theme(self):
        idx_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        tape_html = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        app_js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")

        self.assertIn('id="btn-glass-theme"', idx_html)
        self.assertIn('id="glass-level-text"', idx_html)
        self.assertIn("initGlassThemeControl", app_js)
        self.assertIn("glass-popover", app_js)
        self.assertIn("App.applyTheme", tape_html)

        for asset in ("css/app.css", "js/util.js", "js/tape.js"):
            m_idx = re.search(rf"{re.escape(asset)}\?v=(\d+)", idx_html)
            m_tape = re.search(rf"{re.escape(asset)}\?v=(\d+)", tape_html)
            self.assertIsNotNone(m_idx)
            self.assertIsNotNone(m_tape)
            self.assertEqual(m_idx.group(1), m_tape.group(1))

    def test_css_implements_ios_glass_theme_without_per_row_backdrop_filter(self):
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn("body.theme-glass", css)
        self.assertIn(".glass-popover", css)
        self.assertIn("-webkit-backdrop-filter", css)
        # Never apply backdrop-filter directly to table rows/cells (protects 3,000-row scroll FPS)
        self.assertNotRegex(css, r"table\.grid\s+t[rd][^{]*\{[^}]*backdrop-filter")

    def test_spec_md_documents_glass_theme_and_topbar_popover(self):
        spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        for token in ("ui.theme", "ui.glass_intensity", "#btn-glass-theme", "#glass-popover"):
            self.assertIn(token, spec)


if __name__ == "__main__":
    unittest.main()
