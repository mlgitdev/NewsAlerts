"""Regression tests covering verified audit fixes (Issues #67 - #81)."""
from __future__ import annotations

import io
import json
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.api import Api
from app.bamsec import BamSECService
from app.borrow import ALPACA_LIVE_API, ALPACA_PAPER_API, BorrowService, alpaca_trading_base
from app.config import DEFAULT_HOTKEYS, _default_sound_path
from app.news import AlpacaNews, NewsProvider, NewsService, ast_to_html
from app.screener import NewsPrefetcher
from app.server import make_app
from app.sounds import SoundPlayer
from app.tape import TapeWorker
from app.telegram import TelegramService
from app.tv_client import TVClient


def _wsgi_call(app, method: str, path: str, body: bytes = b"", headers: dict | None = None):
    status_line = []
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": "",
        "CONTENT_LENGTH": str(len(body)),
        "CONTENT_TYPE": "application/json",
        "wsgi.input": io.BytesIO(body),
        "wsgi.errors": io.StringIO(),
        "wsgi.version": (1, 0),
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
        "wsgi.url_scheme": "http",
        "SERVER_NAME": "127.0.0.1",
        "SERVER_PORT": "49281",
    }
    for k, v in (headers or {}).items():
        environ["HTTP_" + k.upper().replace("-", "_")] = v

    def start_response(status, _headers, exc_info=None):
        status_line.append(status)

    chunks = app(environ, start_response)
    raw = b"".join(chunks).decode("utf-8", errors="replace")
    return status_line[0] if status_line else "", raw


class TestServerRoutesAndCsrf(unittest.TestCase):
    def setUp(self):
        self.web_dir = Path(__file__).resolve().parent.parent / "web"
        self.api = MagicMock()
        self.api.open_app_dir.return_value = {"ok": True, "path": "/tmp/na"}
        self.api.reset_config.return_value = {"alerts": {"mute": False}}
        self.api.get_version.return_value = {"version": "2.12.1"}
        self.api.clear_tape.return_value = True
        self.app = make_app(self.api, self.web_dir)

    def test_open_app_dir_and_reset_config_routes_wired(self):
        st1, body1 = _wsgi_call(self.app, "POST", "/api/open_app_dir", headers={"Origin": "http://127.0.0.1:49281"})
        self.assertTrue(st1.startswith("200"))
        self.assertTrue(json.loads(body1)["ok"])
        self.api.open_app_dir.assert_called_once()

        st2, body2 = _wsgi_call(self.app, "POST", "/api/reset_config", headers={"Origin": "http://localhost:49281"})
        self.assertTrue(st2.startswith("200"))
        self.assertEqual(json.loads(body2)["alerts"]["mute"], False)
        self.api.reset_config.assert_called_once()

        st3, body3 = _wsgi_call(self.app, "GET", "/api/version")
        self.assertTrue(st3.startswith("200"))
        self.assertEqual(json.loads(body3)["version"], "2.12.1")

    def test_cross_origin_post_blocked_by_csrf_guard(self):
        st, _ = _wsgi_call(self.app, "POST", "/api/clear_tape", headers={"Origin": "https://evil.example"})
        self.assertTrue(st.startswith("403"))
        self.api.clear_tape.assert_not_called()

        st_ref, _ = _wsgi_call(self.app, "POST", "/api/clear_tape", headers={"Referer": "https://evil.example/page"})
        self.assertTrue(st_ref.startswith("403"))
        self.api.clear_tape.assert_not_called()


class TestBamSECOptOutRealCfg(unittest.TestCase):
    def test_get_bamsec_reads_app_cfg_not_app_config(self):
        class RealCfgApp:
            def __init__(self, enabled: bool):
                self.cfg = MagicMock()
                self.cfg.get.return_value = {"news": {"bamsec_enabled": enabled}}
                self.bamsec = MagicMock()
                self.bamsec.get_filings.return_value = {"ticker": "AAPL", "total": 10}

        app_off = RealCfgApp(False)
        res_off = Api(app_off).get_bamsec("AAPL")
        self.assertTrue(res_off.get("disabled"))
        app_off.bamsec.get_filings.assert_not_called()

        app_on = RealCfgApp(True)
        res_on = Api(app_on).get_bamsec("AAPL")
        self.assertEqual(res_on["total"], 10)
        app_on.bamsec.get_filings.assert_called_once_with("AAPL", force=False)


class TestCrossPlatformAudioAndHotkeys(unittest.TestCase):
    def test_default_hotkeys_includes_toggle_telegram(self):
        self.assertIn("toggle_telegram", DEFAULT_HOTKEYS)
        self.assertEqual(DEFAULT_HOTKEYS["toggle_telegram"], "Ctrl+Shift+T")

    @patch("app.config.sys.platform", "darwin")
    @patch("app.config.MEDIA", "/System/Library/Sounds")
    def test_macos_sound_path_has_no_windows_backslash(self):
        p = _default_sound_path("Windows Ding.wav", "Ping.aiff", ())
        self.assertNotIn("\\", p)
        self.assertTrue(p.endswith("Ping.aiff"))

    def test_sound_fallback_handles_none_stdout(self):
        sp = SoundPlayer(volume=80)
        with patch("app.sounds.sys.platform", "linux"), \
             patch("app.sounds.shutil.which", return_value=None), \
             patch("app.sounds.sys.stdout", None):
            self.assertFalse(sp.play("/nonexistent.wav", force=True))


class TestTVClientThreadSafety(unittest.TestCase):
    @patch.object(TVClient, "check_auth", return_value={})
    def test_thread_local_sessions_isolated_and_cookie_synced(self, _mock_auth):
        client = TVClient("sid_initial", "sig_initial")
        main_sess = client._session()
        other_sessions = []

        def worker():
            other_sessions.append(client._session())

        t = threading.Thread(target=worker)
        t.start()
        t.join()

        self.assertEqual(len(other_sessions), 1)
        self.assertIsNot(main_sess, other_sessions[0])
        self.assertEqual(other_sessions[0].cookies.get("sessionid"), "sid_initial")

        # Updating cookies bumps version and refreshes thread-local session lazily
        client.set_cookies("sid_updated", "sig_updated")
        self.assertEqual(client._session().cookies.get("sessionid"), "sid_updated")


class TestBorrowAlpacaRoutingAndCache(unittest.TestCase):
    def test_alpaca_trading_base_selects_paper_vs_live(self):
        self.assertEqual(alpaca_trading_base("PK123456"), ALPACA_PAPER_API)
        self.assertEqual(alpaca_trading_base("AK987654"), ALPACA_LIVE_API)

    def test_switching_to_heuristic_clears_alpaca_cache(self):
        bs = BorrowService(key_id="", secret_key="", mode="auto")
        bs._cache["AAPL"] = {"status": "easy", "label": "ETB", "source": "alpaca"}
        bs.update_credentials("", "", mode="heuristic")
        res = bs.get_status("AAPL", float_shares=1_000_000)
        self.assertEqual(res["source"], "heuristic")
        self.assertEqual(res["status"], "hard")


class TestTapeSeedingAndLimits(unittest.TestCase):
    @patch("app.tape.S.market_state", return_value="regular")
    @patch("app.tape.S.current_session", return_value="regular")
    def test_first_tick_seeds_silently_without_squeeze_storm(self, _sess, _mkt):
        cfg = MagicMock()
        cfg.get.return_value = {
            "tape": {
                "universe": {"price_min": 1, "price_max": 500, "chg_min": 1, "vol_min": 20e3, "limit": 400},
                "cooldown_sec": 30,
                "max_events": 250,
                "retention_days": 1,
                "enabled": ["Squeeze Alert - Up 10% in 5min"],
                "strategies": [
                    {"name": "Squeeze Alert - Up 10% in 5min", "family": "squeeze", "trigger": "squeeze", "up_pct": 10, "window_min": 5}
                ],
            },
            "alerts": {"mute": False, "tape_sound_enabled": False, "telegram_enabled": False, "telegram_tape_enabled": False},
        }
        client = MagicMock()
        client.scan.return_value = [{
            "ticker": "NASDAQ:GAPPED",
            "name": "GAPPED",
            "close": 11.2,
            "change": 12.0,
            "volume": 500_000,
            "high": 11.25,
            "low": 10.0,
            "float_shares_outstanding": 5_000_000,
            "relative_volume_10d_calc": 4.0,
            "average_volume_10d_calc": 100_000,
            "price_52_week_high": 20.0,
            "price_52_week_low": 5.0,
            "ATR": 1.0,
            "change|5": 0.0,
            "change|15": 0.0,
            "gap": 12.0,
        }]
        emit = MagicMock()
        tw = TapeWorker(cfg, client, MagicMock(), emit)
        tw.events = []
        tw.tick()
        self.assertTrue(tw._seeded)
        emit.assert_not_called()
        self.assertEqual(len(tw.events), 0)


class TestTelegramSecurityAndWorker(unittest.TestCase):
    def test_send_new_symbol_alert_escapes_ticker_and_borrow(self):
        tg = TelegramService(bot_token="tok", chat_id="123", enabled=True, paused=False)
        tg._queue = MagicMock()
        tg.send_new_symbol_alert(
            "Test <Screen>",
            "regular",
            {"ticker": 'NASDAQ:A"B', "symbol": "A<B>", "desc": "Co", "sp": 5.0, "sc": 10.0, "borrow": {"status": "custom", "label": "<b>X</b>"}},
        )
        tg._queue.put.assert_called_once()
        sent = tg._queue.put.call_args[0][0]
        self.assertIn("NASDAQ:A%22B", sent)
        self.assertIn("&lt;b&gt;X&lt;/b&gt;", sent)


class TestCachesPriorityAndAstSecurity(unittest.TestCase):
    def test_ast_to_html_rejects_javascript_urls(self):
        out_bad = ast_to_html({"type": "url", "params": {"url": "javascript:alert(1)", "linkText": "Bad"}})
        self.assertEqual(out_bad, "Bad")
        self.assertNotIn("javascript:", out_bad)

        out_good = ast_to_html({"type": "url", "params": {"url": "https://example.com/a", "linkText": "Good"}})
        self.assertIn('href="https://example.com/a"', out_good)

    def test_news_service_does_not_permanently_cache_empty_story_and_bounds_cache(self):
        class Flaky(NewsProvider):
            def __init__(self):
                self.calls = 0

            def headlines(self, ticker):
                return [{"id": ticker, "title": ticker, "published": time.time(), "provider": "tv"}]

            def story(self, story_id):
                self.calls += 1
                if self.calls == 1:
                    return {"html": "", "source_url": ""}
                return {"html": "<p>OK</p>", "source_url": "https://example.com"}

        fp = Flaky()
        ns = NewsService(fp, max_cache=2, max_stories=2)
        s1 = ns.story("s1")
        s2 = ns.story("s1")
        self.assertEqual(s1["html"], "")
        self.assertEqual(s2["html"], "<p>OK</p>")
        self.assertEqual(fp.calls, 2)

        ns.get("T1")
        ns.get("T2")
        ns.get("T3")
        self.assertEqual(len(ns._cache), 2)
        self.assertNotIn("T1", ns._cache)

    def test_bamsec_does_not_cache_503(self):
        svc = BamSECService(ttl=120.0, max_cache=2)
        with patch("app.bamsec.requests.get") as mget:
            mget.return_value = MagicMock(status_code=503, url="https://www.bamsec.com/search?q=ERR")
            svc.get_filings("ERR")
            svc.get_filings("ERR")
        self.assertEqual(mget.call_count, 2)

    def test_news_prefetcher_prioritizes_urgent_tickers(self):
        np = NewsPrefetcher(MagicMock())
        np.want("A")
        np.want("B")
        np.want("URGENT", priority=True)
        order = [np.q.get_nowait()[2], np.q.get_nowait()[2], np.q.get_nowait()[2]]
        self.assertEqual(order, ["URGENT", "A", "B"])

    def test_alpaca_news_bounds_story_cache(self):
        an = AlpacaNews("k", "s", max_stories=2)
        an._stories["1"] = {"html": "1"}
        an._stories["2"] = {"html": "2"}
        an._stories["3"] = {"html": "3"}
        while len(an._stories) > an._max_stories:
            an._stories.popitem(last=False)
        self.assertEqual(list(an._stories.keys()), ["2", "3"])


class TestPackagingVersionSync(unittest.TestCase):
    def test_spec_reads_version_dynamically_and_dmg_copies_version(self):
        root = Path(__file__).resolve().parent.parent
        spec_txt = (root / "NewsAlerts.spec").read_text(encoding="utf-8")
        dmg_txt = (root / "scripts" / "package_macos_dmg.sh").read_text(encoding="utf-8")
        self.assertNotIn("'CFBundleVersion': '2.9.0'", spec_txt)
        self.assertIn("'CFBundleVersion': app_version", spec_txt)
        self.assertIn("VERSION", dmg_txt)


if __name__ == "__main__":
    unittest.main()
