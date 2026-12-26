"""Test-first unit & contract tests for Issue #186 (Opt-In Finnhub + AlphAI Earnings & Finnhub News)
and Issue #199 (Windows Settings Open Folder navigation).
"""
from __future__ import annotations

import ast
import copy
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.api import Api
from app.config import DEFAULT_CONFIG, _merge, read_secret_value
from app.earnings import EarningsService
from app.server import make_app

ROOT = Path(__file__).resolve().parent.parent

# Low-entropy synthetic fixtures for unit tests (never real keys; Gitleaks-safe)
_SYNTH_FH_KEY = "test-finnhub-key-" + "0000" + "-4444"
_SYNTH_AI_KEY = "test-alphai-earn-" + "0000" + "-8888"


def _fake_resp(status_code: int = 200, payload=None, headers: dict | None = None):
    r = MagicMock()
    r.status_code = status_code
    r.headers = headers or {}
    r.json.return_value = payload if payload is not None else {}
    r.text = json.dumps(payload) if payload is not None else ""
    return r


def _wsgi_call(wsgi_app, method: str, path: str, body: bytes = b"", origin: str = "http://127.0.0.1:49281"):
    qs = ""
    if "?" in path:
        path, qs = path.split("?", 1)
    env = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": qs,
        "SERVER_NAME": "127.0.0.1",
        "SERVER_PORT": "49281",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "http",
        "wsgi.input": io.BytesIO(body),
        "wsgi.errors": io.StringIO(),
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
        "CONTENT_LENGTH": str(len(body)),
        "CONTENT_TYPE": "application/json",
    }
    if origin:
        env["HTTP_ORIGIN"] = origin
    status_holder = []

    def start_response(status, headers, exc_info=None):
        status_holder.append(status)

    chunks = b"".join(wsgi_app(env, start_response))
    code = int(status_holder[0].split(" ", 1)[0])
    try:
        data = json.loads(chunks.decode("utf-8"))
    except Exception:
        data = chunks.decode("utf-8", errors="replace")
    return code, data


class TestFinnhubService(unittest.TestCase):
    def test_finnhub_module_is_pure_python_mcp_ready(self):
        src = (ROOT / "app" / "finnhub.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    imported.add(a.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertNotIn("webview", imported)
        self.assertNotIn("bottle", imported)

    def test_keys_toml_example_includes_finnhub_section(self):
        txt = (ROOT / "keys.toml.example").read_text(encoding="utf-8")
        self.assertIn("[finnhub]", txt)
        self.assertIn('api_key = ""', txt)

    def test_key_saved_exclusively_in_keys_toml_and_sent_via_header_only(self):
        from app.finnhub import FinnhubService

        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)
            svc = FinnhubService(app_dir=app_dir)
            st = svc.set_api_key(_SYNTH_FH_KEY)
            self.assertTrue(st["ok"])
            self.assertTrue(st["configured"])
            self.assertEqual(read_secret_value("finnhub", "api_key", path=app_dir / "keys.toml"), _SYNTH_FH_KEY)
            self.assertNotIn(_SYNTH_FH_KEY, st["key_masked"])

            captured = {}

            def fake_get(url, params=None, headers=None, timeout=None, allow_redirects=None):
                captured["url"] = url
                captured["params"] = dict(params or {})
                captured["headers"] = dict(headers or {})
                return _fake_resp(200, [{"actual": 1.5, "estimate": 1.4, "period": "2026-09-30", "quarter": 3, "year": 2026, "surprise": 0.1, "surprisePercent": 7.14}])

            with patch("app.finnhub.requests.get", side_effect=fake_get):
                res = svc.validate_key()

            self.assertTrue(res["ok"])
            self.assertEqual(captured["headers"].get("X-Finnhub-Token"), _SYNTH_FH_KEY)
            self.assertNotIn("token", captured["params"])
            self.assertNotIn(_SYNTH_FH_KEY, captured["url"])

    def test_finnhub_earnings_enrichment_caches_and_never_caches_429(self):
        from app.finnhub import FinnhubService

        clock = {"t": 1700000000.0}
        with tempfile.TemporaryDirectory() as tmp:
            svc = FinnhubService(app_dir=Path(tmp), api_key_override=_SYNTH_FH_KEY, now_fn=lambda: clock["t"])
            calls = {"n": 0}

            def fake_get(url, params=None, headers=None, timeout=None, allow_redirects=None):
                calls["n"] += 1
                if calls["n"] == 1:
                    return _fake_resp(429, {"error": "API limit reached"}, headers={"Retry-After": "10"})
                if "calendar/earnings" in url:
                    return _fake_resp(200, {
                        "earningsCalendar": [{
                            "date": "2026-12-20", "epsActual": 2.15, "epsEstimate": 1.95,
                            "hour": "amc", "quarter": 4, "revenueActual": 9.8e9,
                            "revenueEstimate": 9.2e9, "symbol": "MU", "year": 2026,
                        }]
                    })
                return _fake_resp(200, [
                    {"actual": 2.15, "estimate": 1.95, "period": "2026-12-20", "quarter": 4, "year": 2026, "surprise": 0.20, "surprisePercent": 10.26},
                    {"actual": 1.72, "estimate": 1.65, "period": "2026-09-20", "quarter": 3, "year": 2026, "surprise": 0.07, "surprisePercent": 4.24},
                ])

            with patch("app.finnhub.requests.get", side_effect=fake_get):
                r_err = svc.get_earnings_enrichment("MU")
                self.assertFalse(r_err["ok"])
                self.assertTrue(r_err.get("rate_limited"))

                clock["t"] += 15.0
                r_ok = svc.get_earnings_enrichment("MU")
                self.assertTrue(r_ok["ok"])
                self.assertEqual(len(r_ok["surprises"]), 2)
                self.assertEqual(r_ok["latest_calendar"]["eps_actual"], 2.15)
                self.assertEqual(r_ok["latest_calendar"]["session"], "AMC")

                before = calls["n"]
                r_cached = svc.get_earnings_enrichment("MU")
                self.assertTrue(r_cached["cached"])
                self.assertEqual(calls["n"], before)

    def test_finnhub_company_news_sanitizes_urls_and_respects_dual_opt_in(self):
        from app.finnhub import FinnhubService
        from app.news import CombinedNews, FinnhubNews, NewsProvider

        class DummyTV(NewsProvider):
            def headlines(self, ticker: str) -> list[dict]:
                return [{"id": "tv1", "title": "Shared Headline", "provider": "benzinga", "source": "Benzinga", "published": 1700000100, "link": "https://tv.example/1", "symbols": ["NVDA"], "summary": ""}]

            def story(self, story_id: str) -> dict:
                return {"html": "", "source_url": ""}

        with tempfile.TemporaryDirectory() as tmp:
            svc = FinnhubService(app_dir=Path(tmp), api_key_override=_SYNTH_FH_KEY, now_fn=lambda: 1700000200.0)
            flags = {"fh": False, "fh_news": True}
            fh_provider = FinnhubNews(svc, is_enabled=lambda: flags["fh"] and flags["fh_news"])
            combo = CombinedNews([DummyTV(), fh_provider])

            with patch("app.finnhub.requests.get") as mock_get:
                # Master Finnhub disabled -> 0 calls
                items = combo.headlines("NASDAQ:NVDA")
                self.assertEqual(len(items), 1)
                mock_get.assert_not_called()

                # Master enabled, news unchecked -> 0 calls
                flags["fh"] = True
                flags["fh_news"] = False
                items = combo.headlines("NASDAQ:NVDA")
                self.assertEqual(len(items), 1)
                mock_get.assert_not_called()

                # Both checked -> fetches, deduplicates "Shared Headline", strips javascript: URL
                flags["fh_news"] = True
                mock_get.return_value = _fake_resp(200, [
                    {"id": 101, "headline": "Shared Headline", "source": "Reuters", "datetime": 1700000050, "url": "https://reuters.example/dup", "summary": "dup"},
                    {"id": 102, "headline": "Finnhub Exclusive Catalyst", "source": "Yahoo", "datetime": 1700000150, "url": "javascript:alert(1)", "summary": "Clean summary"},
                    {"id": 103, "headline": "Finnhub Valid Link", "source": "CNBC", "datetime": 1700000180, "url": "https://cnbc.example/valid", "summary": "Valid summary"},
                ])
                items = combo.headlines("NASDAQ:NVDA")
                self.assertEqual(len(items), 3)
                by_title = {it["title"]: it for it in items}
                self.assertEqual(by_title["Finnhub Exclusive Catalyst"]["link"], "")
                self.assertEqual(by_title["Finnhub Valid Link"]["link"], "https://cnbc.example/valid")
                self.assertEqual(by_title["Finnhub Valid Link"]["provider"], "finnhub")


class TestAlphAIEarningsContract(unittest.TestCase):
    def test_exclusive_to_date_and_null_session_and_204_and_uid_mismatch(self):
        from app.alphai import AlphAIService

        with tempfile.TemporaryDirectory() as tmp:
            svc = AlphAIService(app_dir=Path(tmp), api_key_override=_SYNTH_AI_KEY, now_fn=lambda: 1700000000.0)

            # 1) Exclusive to_date enforced on /api/calendar/earnings/
            seen_params = {}

            def fake_cal(url, params=None, headers=None, timeout=None, allow_redirects=None):
                seen_params.update(params or {})
                return _fake_resp(200, {
                    "results": [
                        {"ticker": "MU", "session": None, "reported_at": "2026-12-17T21:05:00Z", "form": "8-K"},
                    ]
                })

            with patch("app.alphai.requests.get", side_effect=fake_cal):
                cal = svc.get_earnings_calendar(["MU", "NKE"], from_date="2026-12-17", to_date="2026-12-17")
            self.assertTrue(cal["ok"])
            self.assertEqual(seen_params["from_date"], "2026-12-17")
            self.assertEqual(seen_params["to_date"], "2026-12-18")  # auto-bumped exclusive end date!
            self.assertEqual(cal["results"][0]["session"], "")
            self.assertTrue(cal["results"][0]["reported_at"])

            # 2) HTTP 204 No Content on ETF (SPY) handled cleanly as empty, not error
            with patch("app.alphai.requests.get", return_value=_fake_resp(204, None)):
                spy = svc.get_earnings_analysis("SPY", force=True)
            self.assertTrue(spy["ok"])
            self.assertTrue(spy["empty"])

            # 3) report_read.uid matched strictly to reports[].uid (detects stale prior-quarter read!)
            payload_mismatch = {
                "reports": [
                    {"uid": "rep_q4_2026", "period": "Q4 2026", "form": "8-K", "reported_at": "2026-12-17T21:05:00Z", "session": None},
                    {"uid": "rep_q3_2026", "period": "Q3 2026", "form": "8-K", "reported_at": "2026-09-18T20:10:00Z", "session": None},
                ],
                "report_read": {
                    "uid": "rep_q3_2026",
                    "analysis": {
                        "verdict": "strong",
                        "vs_prior_guidance": "raised",
                        "summary": "Prior quarter filing summary",
                        "numbers_verified_from_document": False,
                    },
                },
            }
            with patch("app.alphai.requests.get", return_value=_fake_resp(200, payload_mismatch)):
                mu = svc.get_earnings_analysis("MU", force=True)
            self.assertTrue(mu["ok"])
            self.assertTrue(mu["stale_read_mismatch"])
            self.assertEqual(mu["matched_report_period"], "Q3 2026")
            self.assertEqual(mu["verdict"], "strong")
            self.assertEqual(mu["vs_prior_guidance"], "raised")
            self.assertFalse(mu["numbers_verified"])

            # 4) Exact UID match + numbers_verified_from_document === True
            payload_match = copy.deepcopy(payload_mismatch)
            payload_match["report_read"]["uid"] = "rep_q4_2026"
            payload_match["report_read"]["analysis"]["numbers_verified_from_document"] = True
            with patch("app.alphai.requests.get", return_value=_fake_resp(200, payload_match)):
                mu2 = svc.get_earnings_analysis("MU", force=True)
            self.assertTrue(mu2["ok"])
            self.assertTrue(mu2["uid_matched"])
            self.assertFalse(mu2["stale_read_mismatch"])
            self.assertTrue(mu2["numbers_verified"])


class TestConfigRoutesAndOpenFolderFix(unittest.TestCase):
    def test_config_defaults_opt_out_and_strict_whitelisting(self):
        n = DEFAULT_CONFIG["news"]
        self.assertFalse(n["finnhub_enabled"])
        self.assertTrue(n["finnhub_earnings_enabled"])
        self.assertFalse(n["finnhub_news_enabled"])
        self.assertFalse(n["alphai_earnings_enabled"])
        self.assertEqual(n["alphai_earnings_mode"], "manual")
        self.assertNotIn("finnhub_api_key", n)

        merged = _merge(DEFAULT_CONFIG, {
            "news": {
                "finnhub_enabled": "bad",
                "finnhub_news_enabled": 0,
                "alphai_earnings_mode": "invalid_mode",
            }
        })
        self.assertEqual(merged["news"]["alphai_earnings_mode"], "manual")
        self.assertIsInstance(merged["news"]["finnhub_enabled"], bool)
        self.assertFalse(merged["news"]["finnhub_news_enabled"])

    def test_bottle_routes_opt_out_and_csrf_guard(self):
        from app.alphai import AlphAIService
        from app.finnhub import FinnhubService

        with tempfile.TemporaryDirectory() as tmp:
            app_stub = MagicMock()
            app_stub.cfg.get.return_value = copy.deepcopy(DEFAULT_CONFIG)
            app_stub.alphai = AlphAIService(app_dir=Path(tmp), api_key_override=_SYNTH_AI_KEY)
            app_stub.finnhub = FinnhubService(app_dir=Path(tmp), api_key_override=_SYNTH_FH_KEY)
            app_stub.earnings = EarningsService(app_dir=Path(tmp))
            api = Api(app_stub)
            wsgi = make_app(api, ROOT / "web")

            with patch("app.alphai.requests.get") as mock_ai:
                code, data = _wsgi_call(wsgi, "GET", "/api/earnings/alphai?ticker=MU")
                self.assertEqual(code, 200)
                self.assertTrue(data["disabled"])
                mock_ai.assert_not_called()

            code, _ = _wsgi_call(wsgi, "POST", "/api/finnhub/key", body=b'{"api_key":"x"}', origin="https://evil.example.com")
            self.assertEqual(code, 403)
            code, _ = _wsgi_call(wsgi, "POST", "/api/test_finnhub", body=b"{}", origin="https://evil.example.com")
            self.assertEqual(code, 403)

    def test_open_app_dir_uses_explorer_exe_with_resolved_config_dir_on_windows(self):
        """Regression test for #199: Open Folder must navigate directly to active APP_DIR via %SystemRoot%\\explorer.exe on Windows."""
        with tempfile.TemporaryDirectory() as tmp:
            target_dir = Path(tmp) / "NewsAlerts"
            fake_sysroot = Path(tmp) / "FakeWindows"
            fake_sysroot.mkdir(parents=True, exist_ok=True)
            fake_explorer = fake_sysroot / "explorer.exe"
            fake_explorer.write_bytes(b"")

            app_stub = MagicMock()
            app_stub.cfg.path = target_dir / "config.json"
            api = Api(app_stub)

            with patch.object(sys, "platform", "win32"), \
                 patch.dict(os.environ, {"SystemRoot": str(fake_sysroot)}), \
                 patch("subprocess.Popen") as mock_popen:
                res = api.open_app_dir()

            self.assertTrue(res["ok"])
            expected_norm = os.path.normpath(str(target_dir.resolve()))
            self.assertEqual(res["path"], expected_norm)
            self.assertTrue(target_dir.is_dir())
            mock_popen.assert_called_once_with([str(fake_explorer), expected_norm])

    def test_index_and_tape_cache_buster_parity(self):
        idx = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        tape = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        self.assertIn("app.css?v=27", idx)
        self.assertIn("app.css?v=27", tape)
        self.assertIn("util.js?v=27", idx)
        self.assertIn("util.js?v=27", tape)


if __name__ == "__main__":
    unittest.main()
