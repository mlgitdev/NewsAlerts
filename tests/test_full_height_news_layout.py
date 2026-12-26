"""Regression & contract tests for Issue #202 (v3.14.0):
Full-height right News/Intelligence rail with Screener-width Running Tape.
"""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import re
import unittest

from app.config import DEFAULT_CONFIG, _merge
from app.version import SemVer

ROOT = Path(__file__).resolve().parent.parent


class _IdTreeParser(HTMLParser):
    """Minimal HTML tree builder tracking parent -> direct-child relationships for elements with IDs."""

    VOID_TAGS = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[tuple[str, str | None, dict[str, str]]] = []
        self.children_by_id: dict[str, list[str]] = {}
        self.parent_of_id: dict[str, str | None] = {}
        self.attrs_by_id: dict[str, dict[str, str]] = {}
        self.body_classes: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {k: (v or "") for k, v in attrs}
        if tag == "body":
            self.body_classes = attr_map.get("class", "").split()
        el_id = attr_map.get("id") or None
        if el_id:
            self.attrs_by_id[el_id] = attr_map
            parent_id = next((nid for _, nid, _ in reversed(self.stack) if nid), None)
            self.parent_of_id[el_id] = parent_id
            if parent_id:
                self.children_by_id.setdefault(parent_id, []).append(el_id)
        if tag not in self.VOID_TAGS:
            self.stack.append((tag, el_id, attr_map))

    def handle_endtag(self, tag: str) -> None:
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break


class TestFullHeightNewsRailDOM(unittest.TestCase):
    def setUp(self) -> None:
        self.index_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.tape_html = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        self.parser = _IdTreeParser()
        self.parser.feed(self.index_html)

    def test_main_grid_has_two_column_hierarchy(self):
        # Direct ID'd children of #main-grid must be: #left-col, #split-v, #news-pane
        self.assertEqual(
            self.parser.children_by_id.get("main-grid"),
            ["left-col", "split-v", "news-pane"],
            "#main-grid must contain #left-col, #split-v, and #news-pane as direct siblings",
        )
        self.assertNotIn("upper-grid", self.parser.attrs_by_id)
        self.assertIn("left-col", self.parser.attrs_by_id["left-col"].get("class", "").split())

    def test_left_col_contains_screener_splitter_and_tape_host(self):
        self.assertEqual(
            self.parser.children_by_id.get("left-col"),
            ["screener-pane", "split-h", "tape-host"],
            "#left-col must stack #screener-pane -> #split-h -> #tape-host vertically",
        )
        self.assertEqual(self.parser.parent_of_id.get("screener-pane"), "left-col")
        self.assertEqual(self.parser.parent_of_id.get("split-h"), "left-col")
        self.assertEqual(self.parser.parent_of_id.get("tape-host"), "left-col")
        self.assertEqual(self.parser.parent_of_id.get("news-pane"), "main-grid")

    def test_detached_tape_html_remains_standalone(self):
        tape_parser = _IdTreeParser()
        tape_parser.feed(self.tape_html)
        self.assertIn("tape-only", tape_parser.body_classes)
        self.assertIn("tape-host", tape_parser.attrs_by_id)
        self.assertNotIn("left-col", tape_parser.attrs_by_id)
        self.assertNotIn("main-grid", tape_parser.attrs_by_id)

    def test_cache_buster_v28_parity_across_index_and_tape(self):
        idx_assets = re.findall(r'(?:href|src)="((?:css|js)/[^"]+)"', self.index_html)
        tape_assets = re.findall(r'(?:href|src)="((?:css|js)/[^"]+)"', self.tape_html)
        self.assertGreaterEqual(len(idx_assets), 7)
        self.assertGreaterEqual(len(tape_assets), 3)
        for asset in idx_assets:
            self.assertTrue(asset.endswith("?v=28"), f"index.html asset missing ?v=28: {asset}")
        for asset in tape_assets:
            self.assertTrue(asset.endswith("?v=28"), f"tape.html asset missing ?v=28: {asset}")
        self.assertNotIn("?v=27", self.index_html)
        self.assertNotIn("?v=27", self.tape_html)


class TestFullHeightNewsRailCSSAndSplitters(unittest.TestCase):
    def setUp(self) -> None:
        self.css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        self.app_js = (ROOT / "web" / "js" / "app.js").read_text(encoding="utf-8")
        self.settings_js = (ROOT / "web" / "js" / "settings.js").read_text(encoding="utf-8")

    def test_css_two_column_flex_and_popout_collapse_rules(self):
        self.assertRegex(self.css, r"\.main\s*\{[^}]*display:\s*flex;")
        self.assertRegex(
            self.css,
            r"\.left-col\s*\{[^}]*flex:\s*1\s+1\s+auto;[^}]*min-width:\s*0;[^}]*display:\s*flex;[^}]*flex-direction:\s*column;",
        )
        self.assertRegex(self.css, r"\.left-col\s+#tape-host\s*\{[^}]*--tape-h")
        self.assertRegex(self.css, r"\.main\s*>\s*\.news-pane\s*\{[^}]*--news-w[^}]*height:\s*100%;")
        self.assertRegex(self.css, r"\.main\.tape-hidden\s+#tape-host")
        self.assertNotRegex(self.css, r"^\.upper\s*\{", "Legacy .upper horizontal grid rule should be removed")

    def test_css_protects_news_pane_scroll_bodies_from_corner_badge_overlap(self):
        # Corner version badge sits bottom-right over #news-pane; every scrollable view needs bottom clearance
        self.assertRegex(self.css, r"#news-list\s*\{[^}]*padding-bottom:\s*(4[4-9]|[5-9]\d)px")
        self.assertRegex(self.css, r"\.stock-info-view\s*\{[^}]*padding:[^;]*(4[4-9]|[5-9]\d)px")
        self.assertRegex(self.css, r"\.earnings-view\s*\{[^}]*padding:[^;]*(4[4-9]|[5-9]\d)px")
        self.assertRegex(self.css, r"\.bamsec-full-view\s*\{[^}]*padding:[^;]*(4[4-9]|[5-9]\d)px")
        self.assertRegex(self.css, r"\.radar-scroll-body\s*\{[^}]*padding:[^;]*(4[4-9]|[5-9]\d)px")

    def test_splitter_js_uses_live_column_bounds_and_config_clamps_sizes(self):
        self.assertIn("#left-col", self.app_js)
        self.assertIn("#main-grid", self.app_js)
        self.assertIn("--news-w", self.settings_js)
        self.assertIn("--tape-h", self.settings_js)

        self.assertEqual(DEFAULT_CONFIG["ui"]["news_width"], 420)
        self.assertEqual(DEFAULT_CONFIG["ui"]["tape_height"], 300)
        self.assertEqual(_merge(DEFAULT_CONFIG, {"ui": {"news_width": 50}})["ui"]["news_width"], 280)
        self.assertEqual(_merge(DEFAULT_CONFIG, {"ui": {"news_width": 9999}})["ui"]["news_width"], 1200)
        self.assertEqual(_merge(DEFAULT_CONFIG, {"ui": {"news_width": "bad"}})["ui"]["news_width"], 420)
        self.assertEqual(_merge(DEFAULT_CONFIG, {"ui": {"tape_height": 10}})["ui"]["tape_height"], 140)
        self.assertEqual(_merge(DEFAULT_CONFIG, {"ui": {"tape_height": 9999}})["ui"]["tape_height"], 1200)
        self.assertEqual(_merge(DEFAULT_CONFIG, {"ui": {"tape_height": None}})["ui"]["tape_height"], 300)


class TestReleaseAndDocsLockstepV314(unittest.TestCase):
    def test_version_footer_spec_roadmap_and_release_notes_lockstep(self):
        ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertGreaterEqual(SemVer.parse(ver), SemVer.parse("3.14.0"))

        footer = (ROOT / "docs" / "wiki" / "_Footer.md").read_text(encoding="utf-8")
        self.assertIn(f"NewsAlerts v{ver}", footer)

        spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        self.assertIn("#left-col", spec)
        self.assertIn("full-height", spec.lower())

        roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
        shipped_section = roadmap.split("## ✅ Shipped Features", 1)[1]
        self.assertIn("#202", shipped_section)
        self.assertIn("v3.14.0", shipped_section)
        active_section = roadmap.split("## ✅ Shipped Features", 1)[0]
        self.assertNotIn("#202", active_section, "Issue #202 must be graduated out of Track 3 into Shipped Features")

        rel_notes = ROOT / "docs" / "releases" / "v3.14.0.md"
        self.assertTrue(rel_notes.is_file(), "Missing docs/releases/v3.14.0.md")
        rel_text = rel_notes.read_text(encoding="utf-8")
        self.assertIn("#202", rel_text)

        releases_idx = (ROOT / "docs" / "RELEASES.md").read_text(encoding="utf-8")
        self.assertIn("v3.14.0", releases_idx)


if __name__ == "__main__":
    unittest.main()
