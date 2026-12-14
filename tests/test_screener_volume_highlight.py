"""Regression tests for Issue #120: Session-aware Screener volume >= 1M highlighting."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from app.version import SemVer

ROOT = Path(__file__).resolve().parent.parent


class TestScreenerVolumeHighlightContracts(unittest.TestCase):
    def test_screener_js_implements_session_aware_volume_highlight_helper(self):
        scr_js = (ROOT / "web" / "js" / "screener.js").read_text(encoding="utf-8")
        self.assertIn("VOL_HIGHLIGHT_MIN = 1e6", scr_js)
        self.assertIn("volHighlightClass", scr_js)
        self.assertIn("vol-hi-pre", scr_js)
        self.assertIn("vol-hi-post", scr_js)
        self.assertIn("vol-hi-regular", scr_js)
        # Ensure multi-class tokens from c.c(r, sessKey) are split safely before classList.add
        self.assertIn("c.c(r, sessKey)", scr_js)
        self.assertRegex(scr_js, r"classList\.add\(\.\.\.")

    def test_css_defines_distinct_session_volume_highlight_classes(self):
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        for cls in (".grid td.vol-hi", ".grid td.vol-hi-pre", ".grid td.vol-hi-regular", ".grid td.vol-hi-post"):
            self.assertIn(cls, css)

    def test_html_cache_busters_spec_version_and_release_notes_parity(self):
        ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertGreaterEqual(SemVer.parse(ver), SemVer.parse("3.5.0"))
        self.assertIn(f"v{ver}", (ROOT / "docs" / "wiki" / "_Footer.md").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "docs" / "releases" / "v3.5.0.md").is_file())

        spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        self.assertIn("vol-hi-pre", spec)
        self.assertIn("vol-hi-regular", spec)
        self.assertIn("vol-hi-post", spec)

        idx_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        tape_html = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        for asset in ("css/app.css", "js/util.js", "js/tape.js"):
            m_idx = re.search(rf"{re.escape(asset)}\?v=(\d+)", idx_html)
            m_tape = re.search(rf"{re.escape(asset)}\?v=(\d+)", tape_html)
            self.assertIsNotNone(m_idx)
            self.assertIsNotNone(m_tape)
            self.assertEqual(m_idx.group(1), m_tape.group(1))
            self.assertGreaterEqual(int(m_idx.group(1)), 19)


if __name__ == "__main__":
    unittest.main()
