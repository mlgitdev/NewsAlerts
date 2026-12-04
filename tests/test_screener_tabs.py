"""Unit tests for screener tab management (add, duplicate, delete, inline close) and stale state cleanup."""
from __future__ import annotations

import copy
import unittest
from pathlib import Path
from unittest import mock

from app.config import DEFAULT_CONFIG, _merge
from app.screener import ScreenerWorker, _ScreenState

ROOT = Path(__file__).resolve().parent.parent


class _FakeCfg:
    def __init__(self, data=None):
        self._data = _merge(DEFAULT_CONFIG, data or {})

    def get(self):
        return copy.deepcopy(self._data)

    def __getitem__(self, k):
        return self._data[k]


class TestScreenerTabBackendCleanup(unittest.TestCase):
    def test_tick_prunes_deleted_screen_states(self):
        cfg = _FakeCfg({
            "screens": [
                {"id": "s1", "name": "Main", "session": "regular", "alert": True, "filters": [], "sort": {"field": "sc", "dir": "desc"}},
            ],
            "active_screen": "s1",
        })
        client = mock.MagicMock()
        client.scan.return_value = []
        client.get_auth_status.return_value = {"connected": False}
        worker = ScreenerWorker(cfg, client, mock.MagicMock(), mock.MagicMock(), mock.MagicMock())
        worker._states["s1"] = _ScreenState("sig1")
        worker._states["s_deleted_tab"] = _ScreenState("sig_old")

        worker.tick()

        self.assertIn("s1", worker._states)
        self.assertNotIn("s_deleted_tab", worker._states)


class TestScreenerTabFrontendContracts(unittest.TestCase):
    def test_screener_js_exposes_add_duplicate_delete_and_close_button(self):
        js = (ROOT / "web" / "js" / "screener.js").read_text(encoding="utf-8")
        for needle in (
            "nextTabId()",
            "uniqueTabName(",
            "addTab()",
            "duplicateTab(",
            "deleteTab(",
            "tab-action tab-dup",
            "tab-action tab-close",
            'id: "tab-add"',
            "App.config.screens.length <= 1",
        ):
            self.assertIn(needle, js)

    def test_css_styles_inline_tab_actions_and_close(self):
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        for sel in (".tab .tab-action", ".tab .tab-dup:hover", ".tab .tab-close", ".tab .tab-close:hover"):
            self.assertIn(sel, css)


if __name__ == "__main__":
    unittest.main()
