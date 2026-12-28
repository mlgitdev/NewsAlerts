"""Regression & contract tests for Issue #218: News pane reading scroll & DOM stability across syncs."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestNewsScrollStabilityContracts(unittest.TestCase):
    def setUp(self):
        self.news_js = (ROOT / "web" / "js" / "news.js").read_text(encoding="utf-8")
        self.spec_md = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        self.index_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        self.tape_html = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")

    def test_wire_news_reconciles_existing_items_and_anchors_scroll(self):
        # News must cache fetched stories and reconcile existing .news-item nodes in place
        self.assertIn("storyCache", self.news_js)
        self.assertIn("captureWireScrollAnchor", self.news_js)
        self.assertIn("restoreWireScrollAnchor", self.news_js)

        # render() must inspect existing [data-id] nodes rather than unconditionally tearing down open stories
        m = re.search(r"render\(items,\s*freshIds,\s*total\)\s*\{([\s\S]*?)\n    \},", self.news_js)
        self.assertIsNotNone(m, "Could not locate News.render(items, freshIds, total)")
        body = m.group(1)
        self.assertIn("captureWireScrollAnchor", body)
        self.assertIn("restoreWireScrollAnchor", body)
        self.assertIn("existingMap", body)
        # Must NOT collapse open stories back to expand() when an existing .story-wrap is already mounted
        self.assertIn("story-wrap", body)

    def test_expand_uses_cache_and_guards_stale_async_resolution(self):
        m = re.search(r"async expand\(item,\s*id\)\s*\{([\s\S]*?)\n    \},", self.news_js)
        self.assertIsNotNone(m, "Could not locate News.expand(item, id)")
        body = m.group(1)
        self.assertIn("storyCache", body)
        self.assertIn("News.open.has(id)", body)
        self.assertIn("isConnected", body)

    def test_sibling_news_views_preserve_scroll_across_background_syncs(self):
        # renderEarnings preserves scrollTop
        m_earn = re.search(r"renderEarnings\(\)\s*\{([\s\S]*?)\n    \},", self.news_js)
        self.assertIsNotNone(m_earn)
        self.assertIn("scrollTop", m_earn.group(1))

        # renderStockInfo preserves scrollTop
        m_info = re.search(r"renderStockInfo\(\)\s*\{([\s\S]*?)\n    \},", self.news_js)
        self.assertIsNotNone(m_info)
        self.assertIn("scrollTop", m_info.group(1))

        # renderBamsecDrawer preserves .bamsec-filing-list scrollTop
        m_drw = re.search(r"renderBamsecDrawer\(\)\s*\{([\s\S]*?)\n    \},", self.news_js)
        self.assertIsNotNone(m_drw)
        self.assertIn("scrollTop", m_drw.group(1))

        # renderBamsecFullView preserves News.fullView scrollTop and .bamsec-search-input focus
        m_full = re.search(r"renderBamsecFullView\(\)\s*\{([\s\S]*?)\n    \},", self.news_js)
        self.assertIsNotNone(m_full)
        self.assertIn("scrollTop", m_full.group(1))
        self.assertIn("activeElement", m_full.group(1))

    def test_ticker_switch_resets_scroll_to_top(self):
        m_sel = re.search(r"async select\(ticker,\s*info\)\s*\{([\s\S]*?)\n    \},", self.news_js)
        self.assertIsNotNone(m_sel)
        self.assertIn("News.list.scrollTop = 0", m_sel.group(1))

    def test_cache_buster_v30_parity_across_index_and_tape(self):
        self.assertIn("js/news.js?v=30", self.index_html)
        self.assertIn("js/util.js?v=30", self.index_html)
        self.assertIn("css/app.css?v=30", self.index_html)
        self.assertIn("js/util.js?v=30", self.tape_html)
        self.assertIn("css/app.css?v=30", self.tape_html)
        self.assertIn("js/tape.js?v=30", self.tape_html)

    def test_spec_documents_reading_scroll_and_dom_stability_contract(self):
        self.assertIn("Reading Scroll & DOM Stability", self.spec_md)
        self.assertIn("data-id", self.spec_md)


if __name__ == "__main__":
    unittest.main()
