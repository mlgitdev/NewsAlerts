"""Unit tests for Running Tape floating Back-to-Top button and sibling entry-point parity."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestTapeBackToTop(unittest.TestCase):
    def test_tape_js_mounts_float_bar_and_scroll_top_button(self):
        js = (ROOT / "web" / "js" / "tape.js").read_text(encoding="utf-8")
        self.assertIn('id: "tape-scroll-top"', js)
        self.assertIn("tape-float-bar", js)
        self.assertIn("SCROLL_TOP_THRESHOLD", js)
        self.assertIn("updateScrollTopBtn()", js)
        self.assertIn("scrollToTop()", js)

    def test_tape_css_uses_non_overlapping_float_bar_and_vertical_bob(self):
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn(".tape-float-bar", css)
        self.assertIn(".tape-scroll-top", css)
        self.assertIn(".tape-scroll-top.show", css)
        # Anchor float bar near the bottom of .tape-pane so it never occludes .pane-head or sticky <thead>
        self.assertRegex(css, r"\.tape-float-bar\s*\{[^}]*bottom:\s*\d+px;")
        # @keyframes bob must translate vertically only once centered by .tape-float-bar
        self.assertRegex(css, r"@keyframes\s+bob\s*\{\s*50%\s*\{\s*transform:\s*translateY\(")

    def test_index_and_popout_tape_html_share_asset_cache_buster_version(self):
        idx_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        tape_html = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        for asset in ("css/app.css", "js/util.js", "js/tape.js"):
            m_idx = re.search(rf'{re.escape(asset)}\?v=(\d+)', idx_html)
            m_tape = re.search(rf'{re.escape(asset)}\?v=(\d+)', tape_html)
            self.assertIsNotNone(m_idx, f"{asset} version missing in index.html")
            self.assertIsNotNone(m_tape, f"{asset} version missing in tape.html")
            self.assertEqual(
                m_idx.group(1),
                m_tape.group(1),
                f"Cache-buster mismatch for {asset}: index.html v={m_idx.group(1)} vs tape.html v={m_tape.group(1)}",
            )

    def test_spec_md_documents_tape_back_to_top_control(self):
        spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        self.assertIn("#tape-scroll-top", spec)
        self.assertIn("Back to Top", spec)


if __name__ == "__main__":
    unittest.main()
