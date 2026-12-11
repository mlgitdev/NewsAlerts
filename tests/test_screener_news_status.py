"""Regression tests for Issues #98 (screener stuck/title/alignment), #99 (news online status), #100 (topbar HTML error)."""
from __future__ import annotations

import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.api import Api
from app.news import AlpacaNews, CombinedNews, NewsService, TradingViewNews
from app.screener import ScreenerWorker
from app.tv_client import TVClient, TVError

CLOUDFRONT_403_HTML = (
    '<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN" '
    '"http://www.w3.org/TR/html4/loose.dtd">\n'
    '<HTML><HEAD><META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=iso-8859-1">\n'
    '<TITLE>ERROR: The request could not be satisfied</TITLE></HEAD>'
    '<BODY><H1>403 ERROR</H1></BODY></HTML>'
)


class TestTVClientErrorSanitizationAndRecovery(unittest.TestCase):
    @patch.object(TVClient, "check_auth", return_value={})
    def test_tvclient_http_403_html_sanitized_resets_session_and_backs_off(self, _mock_auth):
        client = TVClient("sid", "sig")
        sess_before = client._session()

        resp = MagicMock()
        resp.status_code = 403
        resp.text = CLOUDFRONT_403_HTML
        resp.headers = {"Content-Type": "text/html"}

        with patch.object(sess_before, "post", return_value=resp):
            with self.assertRaises(TVError) as ctx:
                client.scan([], "change", True, 50)

        msg = str(ctx.exception)
        self.assertIn("403", msg)
        self.assertNotIn("<html", msg.lower())
        self.assertNotIn("<!doctype", msg.lower())
        self.assertNotIn("<head", msg.lower())
        self.assertLessEqual(len(msg), 90)
        self.assertGreater(client._backoff_until, time.time())
        # Thread-local session must be replaced so stale WAF cookies/connections do not stick
        sess_after = client._session()
        self.assertIsNot(sess_after, sess_before)

    @patch.object(TVClient, "check_auth", return_value={})
    def test_tvclient_add_to_watchlist_html_error_sanitized(self, _mock_auth):
        client = TVClient("sid", "sig")
        sess = client._session()
        get_resp = MagicMock(status_code=404, text="")
        post_resp = MagicMock(status_code=403, text=CLOUDFRONT_403_HTML, headers={"Content-Type": "text/html"})

        with patch.object(sess, "get", return_value=get_resp), \
             patch.object(sess, "post", return_value=post_resp):
            res = client.add_to_watchlist("12345", "NASDAQ:AAPL")

        self.assertFalse(res["ok"])
        self.assertNotIn("<html", res["message"].lower())
        self.assertNotIn("<!doctype", res["message"].lower())


class TestScreenerActivePriorityAndRecovery(unittest.TestCase):
    @patch("app.screener.S.resolve", return_value="pre")
    @patch("app.screener.S.market_state", return_value="pre")
    @patch("app.screener.S.current_session", return_value="pre")
    def test_screener_worker_polls_active_screen_first(self, _cs, _ms, _res):
        cfg = MagicMock()
        cfg.get.return_value = {
            "active_screen": "s2",
            "alerts": {"reentry_min": 15, "mute": True, "sound_new_symbol": "", "news_sound_enabled": False},
            "news": {"recency_hours": 12, "benzinga_only": False},
            "screens": [
                {"id": "s1", "name": "First", "session": "pre", "alert": True,
                 "filters": [{"field": "vol", "min": 50000, "max": None}], "sort": {"field": "sc", "dir": "desc"}},
                {"id": "s2", "name": "Second", "session": "pre", "alert": True,
                 "filters": [{"field": "vol", "min": 100000, "max": None}], "sort": {"field": "sc", "dir": "desc"}},
            ],
        }
        polled_min_vols = []

        def fake_scan(filters, col, desc, limit=150):
            polled_min_vols.append(filters[0]["right"])
            return []

        client = MagicMock()
        client.scan.side_effect = fake_scan
        client.get_auth_status.return_value = {"connected": True}
        news = MagicMock()
        news.cached.return_value = None
        news.status.return_value = {"ok": None, "state": "idle"}

        worker = ScreenerWorker(cfg, client, news, MagicMock(), MagicMock())
        worker.tick()
        self.assertEqual(polled_min_vols, [100000, 50000])


class TestNewsStatusTracking(unittest.TestCase):
    @patch.object(TVClient, "check_auth", return_value={})
    def test_news_service_tracks_online_and_offline_provider_status(self, _mock_auth):
        client = TVClient("sid", "sig")
        tv_news = TradingViewNews(client)
        alp_news = AlpacaNews("", "")  # unconfigured
        svc = NewsService(CombinedNews([alp_news, tv_news]))

        st0 = svc.status()
        self.assertEqual(st0["state"], "idle")
        self.assertIsNone(st0["ok"])

        # Successful TradingView headlines fetch (even with 0 headlines) -> online
        ok_resp = MagicMock(status_code=200)
        ok_resp.raise_for_status.return_value = None
        ok_resp.json.return_value = {"items": []}
        with patch.object(client._session(), "get", return_value=ok_resp):
            items = svc.get("NASDAQ:AAPL", force=True)
        self.assertEqual(items, [])
        st1 = svc.status()
        self.assertTrue(st1["ok"])
        self.assertEqual(st1["state"], "online")
        self.assertIn("TradingView", st1["sources"])
        self.assertGreater(st1["last_ok"], 0)

        # Failing TradingView headlines fetch (HTTP 403 HTML) -> error with sanitized message
        err_resp = MagicMock(status_code=403, text=CLOUDFRONT_403_HTML, headers={"Content-Type": "text/html"})
        err_resp.raise_for_status.side_effect = Exception("403 Client Error")
        with patch.object(client._session(), "get", return_value=err_resp):
            svc.get("NASDAQ:NVDA", force=True)
        st2 = svc.status()
        self.assertFalse(st2["ok"])
        self.assertEqual(st2["state"], "error")
        self.assertNotIn("<html", st2["error"].lower())

    def test_api_get_news_and_get_state_expose_news_status(self):
        mock_app = MagicMock()
        mock_app.cfg.get.return_value = {"news": {"recency_hours": 12, "benzinga_only": False}}
        mock_app.news.get.return_value = []
        mock_app.news.status.return_value = {
            "ok": True, "state": "online", "sources": ["TradingView"], "last_ok": 1700000000.0, "error": "",
        }
        mock_app.borrow.key_id = ""
        mock_app.borrow.secret_key = ""
        mock_app.client.get_auth_status.return_value = {}
        mock_app.screener.status_payload.return_value = {"ok": True}
        mock_app.screener.last_rows = {}
        mock_app.tape.snapshot.return_value = []
        mock_app.tape_window = None
        mock_app.bus.latest_id.return_value = 0

        api = Api(mock_app)
        news_res = api.get_news("NASDAQ:AAPL")
        self.assertIn("status", news_res)
        self.assertEqual(news_res["status"]["state"], "online")

        state_res = api.get_state()
        self.assertIn("news_status", state_res)
        self.assertEqual(state_res["news_status"]["state"], "online")


class TestFrontendContractsForIssues98To100(unittest.TestCase):
    def test_css_and_js_contracts(self):
        root = Path(__file__).resolve().parent.parent
        css = (root / "web" / "css" / "app.css").read_text(encoding="utf-8")
        news_js = (root / "web" / "js" / "news.js").read_text(encoding="utf-8")
        scr_js = (root / "web" / "js" / "screener.js").read_text(encoding="utf-8")

        # #98: centered table empty/loading cell & retry recovery
        self.assertIn(".grid td.empty", css)
        self.assertIn("Retry", scr_js)
        # #99: live news online status pill in news-tools
        self.assertIn("news-status-pill", news_js)
        self.assertIn("news-status-pill", css)
        # #100: bounded topbar status pill width with ellipsis
        self.assertIn("#status-pill", css)
        self.assertIn("text-overflow: ellipsis", css)


if __name__ == "__main__":
    unittest.main()
