"""Unit tests for topbar horizontal scrolling arrows and narrow-window support."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestTopbarScrollArrows(unittest.TestCase):
    def test_index_html_has_topbar_track_and_scroll_buttons(self):
        html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="topbar"', html)
        self.assertIn('id="topbar-scroll-left"', html)
        self.assertIn('id="topbar-track"', html)
        self.assertIn('id="topbar-scroll-right"', html)
        # Ensure left arrow precedes track and right arrow follows track
        self.assertLess(html.index('id="topbar-scroll-left"'), html.index('id="topbar-track"'))
        self.assertLess(html.index('id="topbar-track"'), html.index('id="topbar-scroll-right"'))

    def test_css_defines_overflow_scroll_rules_without_padding_oscillation(self):
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.assertIn(".topbar-track", css)
        self.assertIn(".topbar-scroll-btn", css)
        self.assertIn(".topbar.has-overflow .topbar-scroll-btn", css)
        self.assertNotIn(".topbar.has-overflow .topbar-track", css)

    def test_app_js_wires_topbar_scroll_controller(self):
        js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.assertIn("function initTopbarScroll()", js)
        self.assertIn("initTopbarScroll();", js)
        self.assertIn("App.updateTopbarScroll", js)
        self.assertIn("ResizeObserver", js)
        self.assertIn("MutationObserver", js)

    def test_main_window_allows_narrow_width(self):
        main_py = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn("min_size=(640, 520)", main_py)


if __name__ == "__main__":
    unittest.main()
