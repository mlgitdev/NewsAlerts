"""Tests for TradingView Desktop 9-color Workspace Linking (app/tv_link.py, config, HTTP API, UI)."""
from __future__ import annotations

import inspect
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

WORKTREE_ROOT = Path(__file__).resolve().parent.parent


class TestTVLinkServiceAndContracts(unittest.TestCase):
    def test_colors_match_all_9_tradingview_tab_linking_colors(self):
        from app.tv_link import TV_LINK_COLORS, TV_LINK_COLOR_IDS

        expected = ("red", "green", "blue", "yellow", "orange", "cyan", "purple", "pink", "violet")
        self.assertEqual(TV_LINK_COLOR_IDS, expected)
        self.assertEqual(tuple(c["id"] for c in TV_LINK_COLORS), expected)
        for c in TV_LINK_COLORS:
            self.assertTrue(c["hex"].startswith("#") and len(c["hex"]) == 7)
            self.assertTrue(c["name"])

    def test_pure_python_mcp_ready_boundary(self):
        import app.tv_link as tv_link

        src = inspect.getsource(tv_link)
        self.assertNotIn("import webview", src)
        self.assertNotIn("from bottle", src)
        self.assertNotIn("import bottle", src)
        # Cross-platform ctypes ABI rule: never use ABI-dependent c_long
        self.assertNotIn("c_long", src)
        self.assertNotIn("shell=True", src)

    def test_parse_tradingview_window_title(self):
        from app.tv_link import parse_tv_window_title

        p1 = parse_tv_window_title("COOT 1.04 0% / Daytrading")
        self.assertEqual(p1["symbol"], "COOT")
        self.assertEqual(p1["layout"], "Daytrading")

        p2 = parse_tv_window_title("SMCI ▲ 27.68 +1.02% / 1Min-4-Stocha")
        self.assertEqual(p2["symbol"], "SMCI")
        self.assertEqual(p2["layout"], "1Min-4-Stocha")

        p3 = parse_tv_window_title("NVDA 141.83")
        self.assertEqual(p3["symbol"], "NVDA")
        self.assertEqual(p3["layout"], "")

    def test_sanitize_symbol_rejects_injection_and_handles_exchange(self):
        from app.tv_link import sanitize_symbol

        self.assertEqual(sanitize_symbol("NASDAQ:nvda", include_exchange=False), "NVDA")
        self.assertEqual(sanitize_symbol("NASDAQ:nvda", include_exchange=True), "NASDAQ:NVDA")
        self.assertEqual(sanitize_symbol("NYSE:BRK.B", include_exchange=False), "BRK.B")
        self.assertEqual(sanitize_symbol("NYSE:BRK-A", include_exchange=True), "NYSE:BRK-A")

        for bad in ("", "   ", "NVDA\nrm -rf", "NVDA;calc", "NVDA$(whoami)", "A" * 40, "BAD SYMBOL"):
            self.assertEqual(sanitize_symbol(bad), "", f"Expected empty for unsafe symbol: {bad!r}")

    def test_config_merge_whitelists_and_clamps_tv_link(self):
        from app.config import DEFAULT_CONFIG, _merge

        self.assertIn("tv_link", DEFAULT_CONFIG)
        self.assertEqual(DEFAULT_CONFIG["tv_link"]["active_color"], "orange")
        self.assertTrue(DEFAULT_CONFIG["tv_link"]["enabled"])

        corrupt = {
            "tv_link": {
                "enabled": "yes",
                "active_color": "chartreuse_invalid",
                "return_focus": 0,
                "include_exchange": True,
                "slots": {
                    "orange": {"layout": "Daytrading", "title_hint": "COOT / Daytrading", "hwnd": "999", "monitor": 99, "tab": 42},
                    "yellow": {"layout": "", "hwnd": 1234, "monitor": -5, "tab": -2},
                    "invalid_color": {"layout": "Evil"},
                    "red": "not-a-dict",
                },
            }
        }
        merged = _merge(DEFAULT_CONFIG, corrupt)
        tl = merged["tv_link"]
        self.assertEqual(tl["active_color"], "orange")
        self.assertFalse(tl["return_focus"])
        self.assertTrue(tl["include_exchange"])
        self.assertIn("orange", tl["slots"])
        self.assertIn("yellow", tl["slots"])
        self.assertNotIn("invalid_color", tl["slots"])
        self.assertNotIn("red", tl["slots"])
        self.assertEqual(tl["slots"]["orange"]["tab"], 9)
        self.assertEqual(tl["slots"]["orange"]["monitor"], 16)
        self.assertEqual(tl["slots"]["orange"]["hwnd"], 999)
        self.assertEqual(tl["slots"]["yellow"]["tab"], 0)
        self.assertEqual(tl["slots"]["yellow"]["monitor"], 1)

        # Scalar tv_link must never clobber the dict section
        merged2 = _merge(DEFAULT_CONFIG, {"tv_link": "broken"})
        self.assertIsInstance(merged2["tv_link"], dict)
        self.assertEqual(merged2["tv_link"]["active_color"], "orange")

        # Recursive _merge must NEVER inject tv_link into nested sections and must strip unknown keys
        merged3 = _merge(DEFAULT_CONFIG, {"tv_link": {"unknown_extra": 123, "slots": {"orange": {"hwnd": float("inf"), "monitor": float("nan"), "tab": True, "layout": "Daytrading"}}}})
        self.assertNotIn("tv_link", merged3["poll"])
        self.assertNotIn("tv_link", merged3["ui"])
        self.assertNotIn("tv_link", merged3["news"])
        self.assertNotIn("tv_link", merged3["tv_link"])
        self.assertNotIn("unknown_extra", merged3["tv_link"])
        self.assertEqual(merged3["tv_link"]["slots"]["orange"]["hwnd"], 0)
        self.assertEqual(merged3["tv_link"]["slots"]["orange"]["monitor"], 1)
        self.assertEqual(merged3["tv_link"]["slots"]["orange"]["tab"], 0)

    def test_darwin_prefers_layout_over_volatile_index_and_linux_wayland_degrades(self):
        import os
        from app.tv_link import TVLinkService, match_target_window

        windows = [
            {"hwnd": 1, "title": "SMCI / Other", "layout": "Other", "monitor": 1},
            {"hwnd": 2, "title": "COOT / Daytrading", "layout": "Daytrading", "monitor": 1},
        ]
        # On darwin, prefer_hwnd=False matches layout 'Daytrading' (index 2) rather than stale z-order index 1
        m = match_target_window({"hwnd": 1, "layout": "Daytrading", "monitor": 1, "tab": 0}, windows, prefer_hwnd=False)
        self.assertEqual(m["hwnd"], 2)

        # On Linux Wayland, is_supported() cleanly returns False with explanation
        svc_linux = TVLinkService(platform_name="linux")
        with mock.patch.dict(os.environ, {"XDG_SESSION_TYPE": "wayland", "DISPLAY": ":0"}, clear=False):
            self.assertFalse(svc_linux.is_supported())
            st = svc_linux.list_windows()
            self.assertFalse(st["supported"])
            self.assertIn("Wayland", st["error"])

    def test_win32_does_not_mutate_global_ctypes_windll(self):
        import app.tv_link as tv_link

        src = inspect.getsource(tv_link)
        self.assertNotIn("ctypes.windll", src)
        self.assertIn('ctypes.WinDLL("user32"', src)

    def test_window_matching_priority_hwnd_then_layout_then_unique_monitor(self):
        from app.tv_link import match_target_window

        windows = [
            {"hwnd": 101, "title": "COOT 1.04 0% / Daytrading", "layout": "Daytrading", "monitor": 1},
            {"hwnd": 202, "title": "SMCI 27.68 / 1Min-4-Stocha", "layout": "1Min-4-Stocha", "monitor": 2},
            {"hwnd": 303, "title": "SMCI 27.68 / 8Charts-Daytr", "layout": "8Charts-Daytr", "monitor": 3},
        ]

        # 1. Live HWND wins even if active tab title changed on multi-tab window
        m1 = match_target_window({"hwnd": 202, "layout": "3TF", "monitor": 2, "tab": 5}, windows)
        self.assertEqual(m1["hwnd"], 202)

        # 2. After restart (old hwnd gone), exact layout match finds Window 1 automatically
        m2 = match_target_window({"hwnd": 99999, "layout": "Daytrading", "monitor": 1, "tab": 0}, windows)
        self.assertEqual(m2["hwnd"], 101)

        # 3. After restart on multi-tab window whose active tab changed, unique monitor fallback finds Window 2
        m3 = match_target_window({"hwnd": 88888, "layout": "OldTabLayout", "monitor": 2, "tab": 5}, windows)
        self.assertEqual(m3["hwnd"], 202)

        # 4. Ambiguous monitor with 2 windows on same monitor and no layout match refuses to guess
        two_same_mon = [
            {"hwnd": 401, "title": "A / L1", "layout": "L1", "monitor": 2},
            {"hwnd": 402, "title": "B / L2", "layout": "L2", "monitor": 2},
        ]
        m4 = match_target_window({"hwnd": 88888, "layout": "Other", "monitor": 2, "tab": 5}, two_same_mon)
        self.assertIsNone(m4)

    def test_push_symbol_dispatches_to_bound_window_and_blocks_unbound(self):
        from app.tv_link import TVLinkService

        svc = TVLinkService(platform_name="win32")
        fake_windows = [
            {"hwnd": 555, "title": "COOT 1.04 / Daytrading", "layout": "Daytrading", "symbol": "COOT", "monitor": 1, "minimized": False},
        ]
        cfg = {
            "tv_link": {
                "enabled": True,
                "active_color": "orange",
                "return_focus": True,
                "include_exchange": False,
                "slots": {
                    "orange": {"hwnd": 555, "layout": "Daytrading", "title_hint": "COOT 1.04 / Daytrading", "monitor": 1, "tab": 0},
                    "yellow": {"hwnd": 999, "layout": "MissingLayout", "title_hint": "Missing", "monitor": 3, "tab": 5},
                },
            }
        }

        dispatched = []

        def fake_dispatch(win, symbol, tab, return_focus):
            dispatched.append((win["hwnd"], symbol, tab, return_focus))
            return {"ok": True}

        with mock.patch.object(svc, "_enumerate_windows", return_value=fake_windows), \
             mock.patch.object(svc, "_dispatch_to_window", side_effect=fake_dispatch):
            res = svc.push_symbol("NASDAQ:NVDA", "orange", cfg)
            self.assertTrue(res["ok"])
            self.assertEqual(res["symbol"], "NVDA")
            self.assertEqual(res["color"], "orange")
            self.assertEqual(dispatched, [(555, "NVDA", 0, True)])

            # Unbound color returns structured not_bound error without dispatching
            res_unb = svc.push_symbol("NASDAQ:NVDA", "red", cfg)
            self.assertFalse(res_unb["ok"])
            self.assertEqual(res_unb["code"], "not_bound")

            # Bound color whose window is closed returns window_not_found without dispatching
            res_miss = svc.push_symbol("NASDAQ:NVDA", "yellow", cfg)
            self.assertFalse(res_miss["ok"])
            self.assertEqual(res_miss["code"], "window_not_found")
            self.assertEqual(len(dispatched), 1)

            # Unsafe symbol is rejected before touching any window
            res_bad = svc.push_symbol("NVDA;evil", "orange", cfg)
            self.assertFalse(res_bad["ok"])
            self.assertEqual(res_bad["code"], "invalid_symbol")
            self.assertEqual(len(dispatched), 1)

    def test_http_routes_and_csrf_guard(self):
        from app.api import Api, Bus
        from app.config import Config
        from app.server import make_app
        from app.tv_link import TVLinkService

        class DummyApp:
            def __init__(self, cfg):
                self.cfg = cfg
                self.bus = Bus()
                self.tv_link = TVLinkService(platform_name="win32")

        with tempfile.TemporaryDirectory() as td:
            with mock.patch("app.config.APP_DIR", Path(td)), \
                 mock.patch("app.config.CONFIG_PATH", Path(td) / "config.json"):
                cfg = Config()
                api = Api(DummyApp(cfg))
                wsgi_app = make_app(api, WORKTREE_ROOT / "web")

                def call(method: str, path: str, body: dict | None = None, origin: str = "http://127.0.0.1:8765"):
                    raw = json.dumps(body).encode("utf-8") if body is not None else b""
                    env = {
                        "REQUEST_METHOD": method,
                        "PATH_INFO": path,
                        "QUERY_STRING": "",
                        "CONTENT_TYPE": "application/json",
                        "CONTENT_LENGTH": str(len(raw)),
                        "wsgi.input": io.BytesIO(raw),
                        "wsgi.errors": io.StringIO(),
                        "wsgi.url_scheme": "http",
                        "SERVER_NAME": "127.0.0.1",
                        "SERVER_PORT": "8765",
                        "HTTP_ORIGIN": origin,
                    }
                    status_box = []

                    def start_resp(status, headers, exc_info=None):
                        status_box.append(status)

                    chunks = b"".join(wsgi_app(env, start_resp))
                    return int(status_box[0].split()[0]), chunks.decode("utf-8", errors="replace")

                # Cross-origin POST must be blocked with 403
                code, _ = call("POST", "/api/tv_link/push", {"symbol": "NVDA", "color": "orange"}, origin="https://evil.example")
                self.assertEqual(code, 403)

                # Local status GET
                code, txt = call("GET", "/api/tv_link/status")
                self.assertEqual(code, 200)
                st = json.loads(txt)
                self.assertEqual(len(st["colors"]), 9)
                self.assertEqual(st["active_color"], "orange")

                # Bind Orange via local POST
                code, txt = call("POST", "/api/tv_link/bind", {
                    "color": "orange", "hwnd": 777, "layout": "Daytrading",
                    "title_hint": "COOT / Daytrading", "monitor": 1, "tab": 0,
                })
                self.assertEqual(code, 200)
                self.assertTrue(json.loads(txt)["ok"])

                # Switch active color to yellow
                code, txt = call("POST", "/api/tv_link/active", {"color": "yellow"})
                self.assertEqual(code, 200)
                self.assertEqual(json.loads(txt)["active_color"], "yellow")
                self.assertEqual(cfg.get()["tv_link"]["active_color"], "yellow")

    def test_frontend_parity_and_cache_busters(self):
        idx = (WORKTREE_ROOT / "web" / "index.html").read_text(encoding="utf-8")
        tape_html = (WORKTREE_ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        self.assertIn("css/app.css?v=30", idx)
        self.assertIn("js/util.js?v=30", idx)
        self.assertIn("css/app.css?v=30", tape_html)
        self.assertIn("js/util.js?v=30", tape_html)
        self.assertIn("js/tape.js?v=30", tape_html)
        self.assertIn('id="btn-tv-link"', idx)

        for rel in ("web/js/screener.js", "web/js/tape.js", "web/js/news.js"):
            js = (WORKTREE_ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("makeTvLinkBtn", js, f"{rel} must render the color workspace link button next to '+'")


if __name__ == "__main__":
    unittest.main()
