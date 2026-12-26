"""Unit & 1:1 local mock-HTTP tests for Issue #173: Zero-Key Earnings Pane & Window Highlight Icon."""
from __future__ import annotations

import ast
import io
import json
import tempfile
import threading
import unittest
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
NY_TZ = ZoneInfo("America/New_York")


class _MockEarningsState:
    """Thread-safe local simulator for TradingView Scanner + SEC EDGAR submissions/EX-99.1."""

    def __init__(self, *, sec_status: int = 200, tv_status: int = 200, stale_tv: bool = False) -> None:
        self.lock = threading.Lock()
        self.sec_status = sec_status
        self.tv_status = tv_status
        self.stale_tv = stale_tv
        self.hits: list[dict] = []


def _start_mock_earnings_server(state: _MockEarningsState) -> tuple[ThreadingHTTPServer, str]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

        def _send_json(self, code: int, payload: dict):
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self):  # noqa: N802
            ln = int(self.headers.get("Content-Length") or "0")
            body = json.loads(self.rfile.read(ln).decode("utf-8")) if ln > 0 else {}
            with state.lock:
                state.hits.append({"method": "POST", "path": self.path, "body": body})
                if state.tv_status != 200:
                    self._send_json(state.tv_status, {"error": "TV down"})
                    return
                # MU reported 2026-12-17 16:01 ET (1797541260); if stale_tv, TV still holds Sept 30 (1790802000)
                last_ts = 1790802000 if state.stale_tv else 1797541260
                next_ts = 1806408000
                self._send_json(200, {
                    "data": [{
                        "s": "NASDAQ:MU",
                        "d": [
                            "MU",
                            "Micron Technology, Inc.",
                            last_ts,
                            last_ts,
                            next_ts,
                            next_ts,
                            1.79 if not state.stale_tv else 1.18,
                            1.76 if not state.stale_tv else 1.11,
                            1.76,
                            1.75,
                            8710000000.0 if not state.stale_tv else 7750000000.0,
                            8700000000.0 if not state.stale_tv else 7650000000.0,
                            8700000000.0,
                            1,
                            1,
                        ],
                    }]
                })

        def do_GET(self):  # noqa: N802
            with state.lock:
                state.hits.append({"method": "GET", "path": self.path, "ua": self.headers.get("User-Agent", "")})
                if state.sec_status != 200:
                    self._send_json(state.sec_status, {"error": "SEC down"})
                    return
                if self.path == "/files/company_tickers.json":
                    self._send_json(200, {
                        "0": {"cik_str": 723125, "ticker": "MU", "title": "MICRON TECHNOLOGY INC"},
                    })
                    return
                if self.path == "/submissions/CIK0000723125.json":
                    self._send_json(200, {
                        "filings": {
                            "recent": {
                                "form": ["8-K", "10-Q", "8-K"],
                                "items": ["2.02,9.01", "", "2.02,9.01"],
                                "filingDate": ["2026-12-17", "2026-10-05", "2026-09-30"],
                                "reportDate": ["2026-12-17", "2026-08-31", "2026-09-30"],
                                "acceptanceDateTime": [
                                    "2026-12-17T21:02:00.000Z",
                                    "2026-10-05T20:15:00.000Z",
                                    "2026-09-30T20:02:22.000Z",
                                ],
                                "accessionNumber": [
                                    "0000723125-26-000042",
                                    "0000723125-26-000025",
                                    "0000723125-26-000018",
                                ],
                                "primaryDocument": [
                                    "mu-20261217.htm",
                                    "mu-20260831.htm",
                                    "mu-20260930.htm",
                                ],
                                "primaryDocDescription": [
                                    "8-K",
                                    "10-Q",
                                    "8-K",
                                ],
                            }
                        }
                    })
                    return
                if self.path.endswith("/index.json"):
                    self._send_json(200, {
                        "directory": {
                            "item": [
                                {"name": "a2027q1ex991-pressrelease.htm"},
                                {"name": "mu-20261217.htm"},
                            ]
                        }
                    })
                    return
                self._send_json(404, {"error": "not found"})

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


class TestEarningsService(unittest.TestCase):
    def test_wire_flash_parser_extracts_beat_miss_and_ignores_previews(self):
        from app.earnings import parse_wire_earnings_flashes

        now = 1797541500.0  # 2026-12-17 16:05 ET
        items = [
            {
                "id": "w1",
                "provider": "Benzinga",
                "published": now - 120,
                "title": "Micron Technology Q1 Adj. EPS $1.79 Beats $1.76 Estimate, Sales $8.71B Beat $8.70B Estimate",
                "link": "https://example.com/mu-q1",
            },
            {
                "id": "w2",
                "provider": "Benzinga",
                "published": now - 300,
                "title": "MicroCap Co Q3 EPS $(0.12) Misses $(0.08) Estimate, Revenue $42.5M Misses $48.0M Est.",
                "link": "javascript:alert(1)",
            },
            {
                "id": "w3",
                "provider": "Business Wire",
                "published": now - 600,
                "title": "FedEx Freight to Report Earnings on January 28, 2027",
                "link": "https://example.com/fdx-preview",
            },
            {
                "id": "w4",
                "provider": "TradingView",
                "published": now - 900,
                "title": "Weekly Recap: Micron reports record Q1 revenue and secures power deal",
                "link": "https://example.com/recap",
            },
        ]
        flashes = parse_wire_earnings_flashes(items, symbol="MU", now_ts=now, recency_hours=12)
        self.assertEqual(len(flashes), 2, "Preview and Weekly Recap must be excluded")
        by_id = {f["id"]: f for f in flashes}
        self.assertAlmostEqual(by_id["w1"]["eps_actual"], 1.79)
        self.assertAlmostEqual(by_id["w1"]["eps_estimate"], 1.76)
        self.assertEqual(by_id["w1"]["eps_outcome"], "beat")
        self.assertAlmostEqual(by_id["w1"]["revenue_actual"], 8.71e9)
        self.assertEqual(by_id["w1"]["revenue_outcome"], "beat")
        self.assertTrue(by_id["w1"]["in_window"])
        self.assertEqual(by_id["w1"]["url"], "https://example.com/mu-q1")

        # Negative EPS miss + unsafe javascript: URL stripped
        self.assertAlmostEqual(by_id["w2"]["eps_actual"], -0.12)
        self.assertAlmostEqual(by_id["w2"]["eps_estimate"], -0.08)
        self.assertEqual(by_id["w2"]["eps_outcome"], "miss")
        self.assertEqual(by_id["w2"]["url"], "")

    def test_window_state_machine_reacts_to_recency_hours_and_et_today(self):
        from app.earnings import compute_window_state

        now = datetime(2026, 12, 17, 16, 10, tzinfo=NY_TZ).timestamp()
        # Just beat 5 minutes ago -> BEAT highlight within 1h
        st_beat = compute_window_state(
            now_ts=now,
            recency_hours=1,
            latest_release_ts=now - 300,
            next_report_ts=None,
            actual_reported=True,
            eps_outcome="beat",
            has_recent_wire_flash=True,
        )
        self.assertTrue(st_beat["highlight"])
        self.assertEqual(st_beat["badge_kind"], "beat")
        self.assertEqual(st_beat["badge_text"], "BEAT")

        # 8-K 2.02 filed 3 hours ago: outside 1h window, inside 12h window
        st_out = compute_window_state(
            now_ts=now,
            recency_hours=1,
            latest_release_ts=now - 3 * 3600,
            next_report_ts=None,
            has_recent_8k_202=True,
        )
        self.assertFalse(st_out["highlight"])
        st_in = compute_window_state(
            now_ts=now,
            recency_hours=12,
            latest_release_ts=now - 3 * 3600,
            next_report_ts=None,
            has_recent_8k_202=True,
        )
        self.assertTrue(st_in["highlight"])
        self.assertEqual(st_in["badge_text"], "8-K 2.02")

        # Due today AMC (at 10:00 AM ET before 4:00 PM ET report)
        morning = datetime(2026, 12, 17, 10, 0, tzinfo=NY_TZ).timestamp()
        amc_ts = datetime(2026, 12, 17, 16, 5, tzinfo=NY_TZ).timestamp()
        st_due = compute_window_state(
            now_ts=morning,
            recency_hours=4,
            latest_release_ts=None,
            next_report_ts=amc_ts,
            next_session="AMC",
        )
        self.assertTrue(st_due["highlight"])
        self.assertEqual(st_due["badge_kind"], "due")
        self.assertEqual(st_due["badge_text"], "DUE AMC")

    def test_zero_key_fusion_stale_tv_guard_ex99_and_wire_promotion(self):
        from app.earnings import EarningsService

        # Simulate report night: SEC 8-K 2.02 just landed (21:02Z), TV fundamentals still stale from prior quarter!
        state = _MockEarningsState(stale_tv=True)
        srv, base = _start_mock_earnings_server(state)
        now = 1797541500.0  # 2026-12-17 21:05:00 UTC (3 min after 8-K acceptance!)
        try:
            with tempfile.TemporaryDirectory() as td:
                svc = EarningsService(
                    app_dir=Path(td),
                    tv_scan_url=f"{base}/america/scan",
                    sec_cik_url=f"{base}/files/company_tickers.json",
                    sec_submissions_tmpl=f"{base}/submissions/CIK{{cik}}.json",
                    sec_index_tmpl=f"{base}/Archives/edgar/data/{{cik_int}}/{{acc_nodash}}/index.json",
                    sec_archive_tmpl=f"{base}/Archives/edgar/data/{{cik_int}}/{{acc_nodash}}/{{doc}}",
                    now_fn=lambda: now,
                )
                # 1. Without Wire flash yet: TV stale actuals MUST NOT be shown as current; EX-99.1 + 8-K 2.02 badge active
                res = svc.get_earnings("NASDAQ:MU", recency_hours=12)
                self.assertTrue(res["ok"], res)
                self.assertTrue(res["latest"]["tv_actuals_stale"])
                self.assertFalse(res["latest"]["actual_reported"])
                self.assertIsNone(res["latest"]["eps_actual"])
                self.assertEqual(res["window"]["badge_text"], "8-K 2.02")
                self.assertIn("a2027q1ex991-pressrelease.htm", res["latest"]["sec_filing"]["ex99_url"])
                self.assertEqual(len(res["sec_filings"]), 2)
                # Disk CIK cache created
                self.assertTrue((Path(td) / "sec_cik_cache.json").is_file())

                # 2. Second call within 60s intraday TTL uses cache AND promotes live Wire flash with 0 extra HTTP hits!
                hits_before = len(state.hits)
                wire = [{
                    "id": "bz1",
                    "provider": "Benzinga",
                    "published": now - 180,
                    "title": "Micron Q1 Adj. EPS $1.79 Beats $1.76 Estimate, Sales $8.71B Beat $8.70B Estimate",
                    "link": "https://example.com/mu-flash",
                }]
                res2 = svc.get_earnings("NASDAQ:MU", recency_hours=12, news_items=wire)
                self.assertTrue(res2["cached"])
                self.assertEqual(len(state.hits), hits_before, "Cached TV/SEC snapshot should spend 0 extra HTTP calls")
                self.assertTrue(res2["latest"]["actual_reported"])
                self.assertAlmostEqual(res2["latest"]["eps_actual"], 1.79)
                self.assertEqual(res2["latest"]["eps_outcome"], "beat")
                self.assertEqual(res2["window"]["badge_kind"], "beat")
                self.assertEqual(res2["window"]["badge_text"], "BEAT")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_transient_errors_not_cached_and_bottle_route_opt_out(self):
        from app.api import Api
        from app.config import DEFAULT_CONFIG
        from app.earnings import EarningsService
        from app.server import make_app

        state = _MockEarningsState(sec_status=503, tv_status=503)
        srv, base = _start_mock_earnings_server(state)
        try:
            with tempfile.TemporaryDirectory() as td:
                svc = EarningsService(
                    app_dir=Path(td),
                    tv_scan_url=f"{base}/america/scan",
                    sec_cik_url=f"{base}/files/company_tickers.json",
                    sec_submissions_tmpl=f"{base}/submissions/CIK{{cik}}.json",
                    sec_index_tmpl=f"{base}/Archives/edgar/data/{{cik_int}}/{{acc_nodash}}/index.json",
                    sec_archive_tmpl=f"{base}/Archives/edgar/data/{{cik_int}}/{{acc_nodash}}/{{doc}}",
                )
                r_err = svc.get_earnings("MU")
                self.assertFalse(r_err["ok"])
                # Recover upstream -> next call must succeed (503 was not cached)
                state.sec_status = 200
                state.tv_status = 200
                r_ok = svc.get_earnings("MU")
                self.assertTrue(r_ok["ok"])

                # Bottle WSGI route respects news.earnings_enabled opt-out
                cfg_data = json.loads(json.dumps(DEFAULT_CONFIG))

                class _FakeCfg:
                    def get(self_inner):
                        return cfg_data

                class _FakeApp:
                    cfg = _FakeCfg()
                    bus = None
                    earnings = svc

                wsgi = make_app(Api(_FakeApp()), ROOT / "web")

                def _call(qs: str) -> dict:
                    status_box = []
                    env = {
                        "REQUEST_METHOD": "GET",
                        "PATH_INFO": "/api/earnings",
                        "QUERY_STRING": qs,
                        "SERVER_NAME": "127.0.0.1",
                        "SERVER_PORT": "8080",
                        "wsgi.url_scheme": "http",
                        "wsgi.input": io.BytesIO(b""),
                        "wsgi.errors": io.StringIO(),
                        "wsgi.version": (1, 0),
                        "wsgi.multithread": False,
                        "wsgi.multiprocess": False,
                        "wsgi.run_once": False,
                    }
                    chunks = wsgi(env, lambda st, hdrs, exc=None: status_box.append(st))
                    self.assertTrue(status_box[0].startswith("200"), status_box)
                    return json.loads(b"".join(chunks).decode("utf-8"))

                hits_before = len(state.hits)
                cfg_data["news"]["earnings_enabled"] = False
                off_res = _call("ticker=MU")
                self.assertFalse(off_res["ok"])
                self.assertTrue(off_res.get("disabled"))
                self.assertEqual(len(state.hits), hits_before)

                cfg_data["news"]["earnings_enabled"] = True
                on_res = _call("ticker=MU")
                self.assertTrue(on_res["ok"])
                self.assertEqual(on_res["ticker"], "MU")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_earnings_service_is_mcp_ready_and_frontend_parity(self):
        tree = ast.parse((ROOT / "app" / "earnings.py").read_text(encoding="utf-8"))
        forbidden = {"webview", "bottle"}
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    found.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                found.add(node.module.split(".")[0])
        self.assertEqual(found & forbidden, set(), f"app/earnings.py must have zero GUI/Bottle imports: {found & forbidden}")

        idx = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        tape = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        self.assertIn('id="subtab-earnings"', idx)
        self.assertIn('id="earnings-view"', idx)
        self.assertIn('id="earnings-win-dot"', idx)
        self.assertIn('id="earnings-tab-badge"', idx)
        self.assertIn("app.css?v=26", idx)
        self.assertIn("app.css?v=26", tape)
        self.assertIn("util.js?v=26", idx)
        self.assertIn("util.js?v=26", tape)


if __name__ == "__main__":
    unittest.main()
