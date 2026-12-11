"""Regression tests for Issue #102 (cross-thread scanner pacing, adaptive backoff, and clock visibility)."""
from __future__ import annotations

import threading
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.screener import ScreenerWorker
from app.tv_client import TVClient, TVError


class TestTVClientPacingAndAdaptiveBackoff(unittest.TestCase):
    @patch.object(TVClient, "check_auth", return_value={})
    def test_concurrent_scans_are_paced_by_min_scan_gap(self, _mock_auth):
        client = TVClient("sid", "sig", min_scan_gap=0.12)
        post_times: list[float] = []
        lock = threading.Lock()
        barrier = threading.Barrier(2)

        def fake_post(self_sess, *args, **kwargs):
            with lock:
                post_times.append(time.monotonic())
            resp = MagicMock(status_code=200)
            resp.json.return_value = {"data": []}
            return resp

        errors: list[Exception] = []

        def worker():
            try:
                barrier.wait(timeout=2)
                client.scan([], "change", True, 10)
            except Exception as e:
                errors.append(e)

        with patch("requests.Session.post", autospec=True, side_effect=fake_post):
            t1 = threading.Thread(target=worker)
            t2 = threading.Thread(target=worker)
            t1.start()
            t2.start()
            t1.join(timeout=5)
            t2.join(timeout=5)

        self.assertEqual(errors, [])
        self.assertEqual(len(post_times), 2)
        post_times.sort()
        self.assertGreaterEqual(post_times[1] - post_times[0], 0.09)

    @patch.object(TVClient, "check_auth", return_value={})
    def test_adaptive_exponential_backoff_retry_after_and_reset_on_200(self, _mock_auth):
        client = TVClient("sid", "sig", min_scan_gap=0.0)

        def _make_resp(code: int, headers: dict | None = None, payload: dict | None = None):
            r = MagicMock(status_code=code, text="rate limit", headers=headers or {})
            r.json.return_value = payload if payload is not None else {"data": []}
            return r

        # 1st 429 -> ~10s backoff
        with patch("requests.Session.post", return_value=_make_resp(429)):
            with self.assertRaises(TVError):
                client.scan([], "change", True, 10)
        rem1 = client.backoff_remaining()
        self.assertGreaterEqual(rem1, 8)
        self.assertLessEqual(rem1, 11)

        # Calling during backoff raises concise countdown message without posting
        with patch("requests.Session.post") as mock_post:
            with self.assertRaises(TVError) as ctx:
                client.scan([], "change", True, 10)
            mock_post.assert_not_called()
        self.assertIn("retrying in", str(ctx.exception).lower())

        # Expire timer without clearing streak -> 2nd 429 escalates to ~20s
        client._backoff_until = 0.0
        with patch("requests.Session.post", return_value=_make_resp(429)):
            with self.assertRaises(TVError):
                client.scan([], "change", True, 10)
        rem2 = client.backoff_remaining()
        self.assertGreaterEqual(rem2, 18)
        self.assertLessEqual(rem2, 21)

        # 3rd 429 with explicit Retry-After: 50 honors Retry-After
        client._backoff_until = 0.0
        with patch("requests.Session.post", return_value=_make_resp(429, headers={"Retry-After": "50"})):
            with self.assertRaises(TVError):
                client.scan([], "change", True, 10)
        rem3 = client.backoff_remaining()
        self.assertGreaterEqual(rem3, 48)
        self.assertLessEqual(rem3, 51)

        # Successful 200 resets streak so next 429 starts back at ~10s
        client._backoff_until = 0.0
        with patch("requests.Session.post", return_value=_make_resp(200)):
            self.assertEqual(client.scan([], "change", True, 10), [])
        self.assertEqual(client.backoff_remaining(), 0)

        with patch("requests.Session.post", return_value=_make_resp(429)):
            with self.assertRaises(TVError):
                client.scan([], "change", True, 10)
        rem_reset = client.backoff_remaining()
        self.assertGreaterEqual(rem_reset, 8)
        self.assertLessEqual(rem_reset, 11)


class TestScreenerBackoffShortCircuitAndStatusPayload(unittest.TestCase):
    @patch("app.screener.S.resolve", return_value="pre")
    @patch("app.screener.S.market_state", return_value="pre")
    @patch("app.screener.S.current_session", return_value="pre")
    def test_screener_tick_breaks_early_on_backoff_and_exposes_backoff_sec(self, _cs, _ms, _res):
        cfg = MagicMock()
        cfg.get.return_value = {
            "active_screen": "s1",
            "alerts": {"reentry_min": 15, "mute": True, "sound_new_symbol": "", "news_sound_enabled": False},
            "news": {"recency_hours": 12, "benzinga_only": False},
            "screens": [
                {"id": "s1", "name": "First", "session": "pre", "alert": True,
                 "filters": [{"field": "vol", "min": 50000, "max": None}], "sort": {"field": "sc", "dir": "desc"}},
                {"id": "s2", "name": "Second", "session": "pre", "alert": True,
                 "filters": [{"field": "vol", "min": 100000, "max": None}], "sort": {"field": "sc", "dir": "desc"}},
            ],
        }
        scan_calls = []

        class _BackoffClient:
            def __init__(self):
                self._rem = 0

            def scan(self, filters, col, desc, limit=150):
                scan_calls.append(filters[0]["right"])
                self._rem = 10
                raise TVError("HTTP 429 — Rate limited (retrying)")

            def backoff_remaining(self):
                return self._rem

            def get_auth_status(self):
                return {"connected": True}

        emitted = []
        news = MagicMock()
        news.cached.return_value = None
        news.status.return_value = {"ok": True, "state": "online"}

        worker = ScreenerWorker(cfg, _BackoffClient(), news, MagicMock(), lambda ev, data: emitted.append((ev, data)))
        worker.tick()

        # Must short-circuit after active screen enters backoff and not poll background screen s2
        self.assertEqual(scan_calls, [50000])
        status_events = [data for ev, data in emitted if ev == "status"]
        self.assertEqual(len(status_events), 1)
        self.assertFalse(status_events[0]["ok"])
        self.assertEqual(status_events[0]["backoff_sec"], 10)
        self.assertIn("429", status_events[0]["error"])


class TestFrontendStatusPillClockVisibility(unittest.TestCase):
    def test_frontend_status_pill_preserves_clock_and_supports_warn_state(self):
        root = Path(__file__).resolve().parent.parent
        app_js = (root / "web" / "js" / "app.js").read_text(encoding="utf-8")
        css = (root / "web" / "css" / "app.css").read_text(encoding="utf-8")

        self.assertIn("backoff_sec", app_js)
        self.assertIn("status-warn", app_js)
        self.assertIn("dot warn", app_js)
        self.assertIn("#status-pill.status-warn", css)
        self.assertIn("body.theme-glass #status-pill.status-warn", css)


if __name__ == "__main__":
    unittest.main()
