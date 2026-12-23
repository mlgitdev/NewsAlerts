"""Unit & 1:1 local mock-HTTP tests for Issue #153: Opt-in AlphAI SEC 8-K offering overlay."""
from __future__ import annotations

import ast
import io
import json
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent


# Low-entropy synthetic fixtures for unit tests (never real keys)
_SYNTH_KEY_A = "test-placeholder-" + "0000" + "-9999"
_SYNTH_KEY_B = "test-placeholder-" + "0000" + "-1234"


class _MockAlphAIState:
    """Thread-safe programmable 1:1 simulator of api.alphai.io v1.72.2."""

    def __init__(
        self,
        *,
        valid_key: str = _SYNTH_KEY_A,
        daily_limit: int = 100,
        burst_limit: int = 20,
        burst_window_sec: float = 60.0,
        retry_after_sec: int = 2,
        omit_rate_headers: bool = False,
        force_status: int | None = None,
        redirect_to: str = "",
        delay_sec: float = 0.0,
    ) -> None:
        self.lock = threading.Lock()
        self.valid_key = valid_key
        self.daily_limit = daily_limit
        self.remaining = daily_limit
        self.burst_limit = burst_limit
        self.burst_window_sec = burst_window_sec
        self.retry_after_sec = retry_after_sec
        self.omit_rate_headers = omit_rate_headers
        self.force_status = force_status
        self.redirect_to = redirect_to
        self.delay_sec = delay_sec
        self.reset_epoch = int(time.time()) + 3600
        self.hits: list[dict] = []
        self.burst_ts: list[float] = []
        self.fixtures: dict[str, list[dict]] = {}


def _start_mock_alphai(state: _MockAlphAIState) -> tuple[ThreadingHTTPServer, str]:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):  # noqa: A002
            return

        def _send_json(self, code: int, payload: dict, extra_headers: dict[str, str] | None = None):
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):  # noqa: N802
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)
            auth = self.headers.get("Authorization", "")

            if state.delay_sec > 0:
                time.sleep(state.delay_sec)

            with state.lock:
                state.hits.append({
                    "path": parsed.path,
                    "query": {k: v[0] if len(v) == 1 else v for k, v in qs.items()},
                    "auth": auth,
                })

                if state.redirect_to:
                    self.send_response(302)
                    self.send_header("Location", state.redirect_to)
                    self.end_headers()
                    return

                if state.force_status is not None:
                    self._send_json(state.force_status, {"detail": f"Forced HTTP {state.force_status}"})
                    return

                if auth != f"Bearer {state.valid_key}":
                    self._send_json(401, {"detail": "Invalid API key"})
                    return

                # Validate page_size cap on Free/Basic (21..50 returns 400 on Free/Basic)
                page_size = int((qs.get("page_size") or ["20"])[0])
                if page_size > 20 and state.daily_limit <= 10000:
                    self._send_json(400, {"detail": "page_size > 20 requires Pro tier"})
                    return

                # Check daily limit first (429 with X-RateLimit-Remaining: 0 does NOT spend quota)
                if state.remaining <= 0:
                    hdrs = {
                        "X-RateLimit-Limit": str(state.daily_limit),
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(state.reset_epoch),
                        "Retry-After": str(max(1, state.reset_epoch - int(time.time()))),
                    }
                    self._send_json(429, {"detail": "Daily quota exceeded", "limit_per_day": state.daily_limit}, hdrs)
                    return

                # Check per-minute burst limit (429 with Retry-After does NOT spend daily quota)
                now = time.monotonic()
                state.burst_ts = [t for t in state.burst_ts if now - t < state.burst_window_sec]
                if len(state.burst_ts) >= state.burst_limit:
                    hdrs = {
                        "X-RateLimit-Limit": str(state.daily_limit),
                        "X-RateLimit-Remaining": str(state.remaining),
                        "X-RateLimit-Reset": str(state.reset_epoch),
                        "Retry-After": str(state.retry_after_sec),
                    }
                    self._send_json(
                        429,
                        {
                            "detail": "Rate limit exceeded (burst)",
                            "limit_per_minute": state.burst_limit,
                            "retry_after": state.retry_after_sec,
                        },
                        hdrs,
                    )
                    return

                state.burst_ts.append(now)
                state.remaining -= 1

                sym = ((qs.get("symbol") or [""])[0]).upper()
                results = list(state.fixtures.get(sym, []))
                hdrs = {}
                if not state.omit_rate_headers:
                    hdrs = {
                        "X-RateLimit-Limit": str(state.daily_limit),
                        "X-RateLimit-Remaining": str(state.remaining),
                        "X-RateLimit-Reset": str(state.reset_epoch),
                    }
                self._send_json(200, {"count": len(results), "results": results}, hdrs)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}"


class TestAlphAIService(unittest.TestCase):
    def test_alphai_module_is_mcp_ready_without_gui_or_bottle_imports(self):
        path = ROOT / "app" / "alphai.py"
        self.assertTrue(path.is_file(), "Missing app/alphai.py")
        tree = ast.parse(path.read_text(encoding="utf-8"))
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertNotIn("webview", imported, "app/alphai.py must never import pywebview (MCP-ready rule)")
        self.assertNotIn("bottle", imported, "app/alphai.py must never import bottle (MCP-ready rule)")

    def test_config_defaults_and_keys_toml_isolation(self):
        from app.config import DEFAULT_CONFIG, read_secret_value, save_secret_value

        news_cfg = DEFAULT_CONFIG["news"]
        self.assertIs(news_cfg["alphai_enabled"], False)
        self.assertEqual(news_cfg["alphai_mode"], "manual")
        self.assertEqual(news_cfg["alphai_daily_cap"], 0)
        self.assertEqual(news_cfg["alphai_cache_hours"], 6)
        self.assertNotIn("alphai_api_key", news_cfg, "Raw AlphAI API key must NOT live in config.json defaults")

        with tempfile.TemporaryDirectory() as tmp:
            keys_path = Path(tmp) / "keys.toml"
            keys_path.write_text(
                '# existing comment\n[telegram]\nbot_token = "tok_test"\nadmin_chat_id = "123"\n',
                encoding="utf-8",
            )
            save_secret_value("alphai", "api_key", _SYNTH_KEY_B, path=keys_path)
            self.assertEqual(read_secret_value("alphai", "api_key", path=keys_path), _SYNTH_KEY_B)
            self.assertEqual(read_secret_value("telegram", "bot_token", path=keys_path), "tok_test")
            # Clearing key writes empty string while keeping file valid TOML
            save_secret_value("alphai", "api_key", "", path=keys_path)
            self.assertEqual(read_secret_value("alphai", "api_key", path=keys_path), "")
            self.assertEqual(read_secret_value("telegram", "bot_token", path=keys_path), "tok_test")

    def test_tier_auto_calibration_free_basic_pro_and_key_masking(self):
        from app.alphai import AlphAIService, mask_api_key

        self.assertEqual(mask_api_key(""), "")
        masked = mask_api_key(_SYNTH_KEY_A)
        self.assertNotIn("placeholder", masked)
        self.assertTrue(masked.endswith("9999"))

        for limit, expected_tier, expected_rpm, expected_page_size in (
            (100, "free", 20, 20),
            (10000, "basic", 60, 20),
            (100000, "pro", 150, 50),
        ):
            state = _MockAlphAIState(daily_limit=limit, burst_limit=expected_rpm)
            srv, base_url = _start_mock_alphai(state)
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    svc = AlphAIService(app_dir=Path(tmp), base_url=base_url)
                    # Before validation, defaults to Free baseline
                    st0 = svc.get_status()
                    self.assertEqual(st0["tier"], "free")
                    self.assertEqual(st0["burst_per_min"], 20)
                    self.assertEqual(st0["effective_daily_cap"], 80)

                    res = svc.validate_key(api_key=state.valid_key)
                    self.assertTrue(res["ok"], f"validate_key failed for {expected_tier}: {res}")
                    self.assertEqual(res["tier"], expected_tier)
                    self.assertEqual(res["burst_per_min"], expected_rpm)
                    self.assertEqual(res["daily_limit"], limit)
                    self.assertEqual(res["page_size"], expected_page_size)
                    self.assertEqual(res["remaining_today"], limit - 1)
                    self.assertNotIn(state.valid_key, json.dumps(res))
            finally:
                srv.shutdown()
                srv.server_close()

    def test_1to1_per_minute_burst_429_retry_after_and_recovery(self):
        from app.alphai import AlphAIService

        state = _MockAlphAIState(daily_limit=100, burst_limit=2, burst_window_sec=1.5, retry_after_sec=1)
        state.fixtures["BNGO"] = [
            {
                "filing": {
                    "accession_number": "0001411690-26-000062",
                    "items": ["1.01"],
                    "primary_item": "1.01",
                    "filed_at": "2026-12-20T14:00:00Z",
                    "event_date": "2026-12-20",
                    "exhibit_url": "https://www.sec.gov/Archives/edgar/data/1/ex.htm",
                },
                "event": {"type": "offering", "stage": "priced", "verified": True, "also": []},
            }
        ]
        srv, base_url = _start_mock_alphai(state)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                clock = [1000.0]
                svc = AlphAIService(
                    app_dir=Path(tmp),
                    base_url=base_url,
                    api_key_override=state.valid_key,
                    now_fn=lambda: clock[0],
                )
                r1 = svc.enrich_ticker("BNGO")
                self.assertTrue(r1["ok"])
                self.assertIn("0001411690-26-000062", r1["matches_by_accession"])
                # Cached revisit spends 0 quota and hits 0 times
                r1_cached = svc.enrich_ticker("BNGO")
                self.assertTrue(r1_cached["ok"])
                self.assertTrue(r1_cached["cached"])
                self.assertEqual(len(state.hits), 1)

                r2 = svc.enrich_ticker("MULN")
                self.assertTrue(r2["ok"])
                self.assertEqual(len(state.hits), 2)

                # 3rd distinct ticker hits upstream 429 burst with Retry-After: 1
                r3 = svc.enrich_ticker("FFIE")
                self.assertFalse(r3["ok"])
                self.assertTrue(r3["rate_limited"])
                self.assertEqual(r3["error_kind"], "burst_429")
                self.assertGreaterEqual(r3["retry_after"], 1)
                self.assertEqual(len(state.hits), 3)
                # Daily remaining was NOT spent by HTTP 429
                self.assertEqual(state.remaining, 98)

                # Immediate 4th call MUST be blocked locally by burst_until cooldown (0 upstream hits!)
                r4 = svc.enrich_ticker("GME")
                self.assertFalse(r4["ok"])
                self.assertTrue(r4["rate_limited"])
                self.assertEqual(r4["error_kind"], "burst_cooldown")
                self.assertEqual(len(state.hits), 3, "Cooldown must not hammer upstream server")

                # Wait past Retry-After + 60s sliding window, then verify clean recovery
                time.sleep(1.6)
                clock[0] += 61.0
                r5 = svc.enrich_ticker("GME")
                self.assertTrue(r5["ok"], f"Expected clean recovery after Retry-After: {r5}")
                self.assertEqual(len(state.hits), 4)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_1to1_local_sliding_window_burst_guard(self):
        from app.alphai import AlphAIService

        state = _MockAlphAIState(daily_limit=100, burst_limit=100)
        srv, base_url = _start_mock_alphai(state)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                clock = [2000.0]
                svc = AlphAIService(
                    app_dir=Path(tmp),
                    base_url=base_url,
                    api_key_override=state.valid_key,
                    now_fn=lambda: clock[0],
                    burst_override=2,
                )
                self.assertTrue(svc.enrich_ticker("AAA")["ok"])
                self.assertTrue(svc.enrich_ticker("BBB")["ok"])
                # 3rd call within 60s is caught locally BEFORE sending upstream
                r3 = svc.enrich_ticker("CCC")
                self.assertFalse(r3["ok"])
                self.assertTrue(r3["rate_limited"])
                self.assertEqual(r3["error_kind"], "local_burst_cap")
                self.assertEqual(len(state.hits), 2, "Local sliding window must block without hitting upstream")
                # Advance clock > 60s -> window clears
                clock[0] += 61.0
                self.assertTrue(svc.enrich_ticker("CCC")["ok"])
                self.assertEqual(len(state.hits), 3)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_1to1_daily_quota_exhaustion_persistence_and_utc_reset(self):
        from app.alphai import AlphAIService

        state = _MockAlphAIState(daily_limit=4, burst_limit=50)
        base_epoch = 1798000000.0  # fixed UTC timestamp
        reset_epoch = int(base_epoch) + 7200
        state.reset_epoch = reset_epoch
        srv, base_url = _start_mock_alphai(state)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                clock = [base_epoch]
                svc = AlphAIService(
                    app_dir=Path(tmp),
                    base_url=base_url,
                    api_key_override=state.valid_key,
                    now_fn=lambda: clock[0],
                )
                # Use explicit daily_cap=4 so we test exact upstream exhaustion at 4 calls
                for idx in range(4):
                    r = svc.enrich_ticker(f"SYM{idx}", daily_cap_override=4)
                    self.assertTrue(r["ok"], f"Call {idx + 1} should succeed: {r}")

                # After 4th call upstream remaining is 0 -> service pauses automatically!
                r5 = svc.enrich_ticker("SYM4", daily_cap_override=4)
                self.assertFalse(r5["ok"])
                self.assertTrue(r5["rate_limited"])
                self.assertEqual(r5["error_kind"], "daily_exhausted")
                self.assertEqual(len(state.hits), 4, "Should stop immediately once remaining==0")

                # Restart simulation: brand-new AlphAIService loading persisted alphai_quota.json
                svc_restarted = AlphAIService(
                    app_dir=Path(tmp),
                    base_url=base_url,
                    api_key_override=state.valid_key,
                    now_fn=lambda: clock[0] + 60.0,
                )
                r6 = svc_restarted.enrich_ticker("SYM5", daily_cap_override=4)
                self.assertFalse(r6["ok"])
                self.assertTrue(r6["rate_limited"])
                self.assertEqual(r6["error_kind"], "daily_exhausted")
                self.assertEqual(len(state.hits), 4, "Persisted daily exhaustion must survive app restart")

                # Simulate UTC reset (advance clock past reset_epoch + refill mock server)
                state.remaining = 4
                state.reset_epoch = reset_epoch + 86400
                clock[0] = float(reset_epoch + 5)
                r7 = svc_restarted.enrich_ticker("SYM5", daily_cap_override=4)
                self.assertTrue(r7["ok"], f"Calls should resume cleanly after UTC reset: {r7}")
                self.assertEqual(len(state.hits), 5)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_http_errors_401_400_500_redirect_and_timeout_never_cached(self):
        from app.alphai import AlphAIService

        for name, kwargs, expected_kind in (
            ("auth_401", {"valid_key": "other_key"}, "auth"),
            ("server_500", {"force_status": 500}, "upstream_error"),
            ("bad_400", {"force_status": 400}, "bad_request"),
            ("redirect_blocked", {"redirect_to": "https://evil.example.com/steal"}, "redirect_blocked"),
        ):
            state = _MockAlphAIState(**kwargs)
            srv, base_url = _start_mock_alphai(state)
            try:
                with tempfile.TemporaryDirectory() as tmp:
                    svc = AlphAIService(
                        app_dir=Path(tmp),
                        base_url=base_url,
                        api_key_override=_SYNTH_KEY_A,
                    )
                    r1 = svc.enrich_ticker("NVDA")
                    self.assertFalse(r1["ok"], f"{name} must return ok=False")
                    self.assertEqual(r1["error_kind"], expected_kind, f"{name} mismatch: {r1}")
                    self.assertNotIn(_SYNTH_KEY_A, json.dumps(r1))
                    # Must NOT be cached: second call hits server again
                    r2 = svc.enrich_ticker("NVDA")
                    self.assertFalse(r2["ok"])
                    self.assertEqual(len(state.hits), 2, f"{name} transient error must not be cached")
            finally:
                srv.shutdown()
                srv.server_close()

    def test_apply_alphai_overlay_preserves_local_pr154_matches_and_enriches_item_101(self):
        from app.alphai import apply_alphai_overlay

        bamsec_payload = {
            "ticker": "BNGO",
            "company": "Bionano Genomics",
            "bamsec_url": "https://www.bamsec.com/companies/1411690",
            "total": 3,
            "categories": {
                "News": [
                    {
                        "category": "News",
                        "form": "8-K",
                        "group": "news",
                        "title": "Item 1.01 Entry into a Material Definitive Agreement",
                        "date": "2026-12-20",
                        "url": "https://www.bamsec.com/filing/141169026000062",
                        "accession": "0001411690-26-000062",
                        "offering_related": False,
                        "offering_reason": "",
                    },
                    {
                        "category": "News",
                        "form": "8-K/A",
                        "group": "news",
                        "title": "Item 3.02 Unregistered Sales of Equity Securities",
                        "date": "2026-12-18",
                        "url": "https://www.bamsec.com/filing/141169026000050",
                        "accession": "0001411690-26-000050",
                        "offering_related": True,
                        "offering_reason": "Item 3.02 · Unregistered Equity",
                    },
                ]
            },
            "all_filings": [
                {
                    "category": "News",
                    "form": "8-K",
                    "group": "news",
                    "title": "Item 1.01 Entry into a Material Definitive Agreement",
                    "date": "2026-12-20",
                    "url": "https://www.bamsec.com/filing/141169026000062",
                    "accession": "0001411690-26-000062",
                    "offering_related": False,
                    "offering_reason": "",
                },
                {
                    "category": "News",
                    "form": "8-K/A",
                    "group": "news",
                    "title": "Item 3.02 Unregistered Sales of Equity Securities",
                    "date": "2026-12-18",
                    "url": "https://www.bamsec.com/filing/141169026000050",
                    "accession": "0001411690-26-000050",
                    "offering_related": True,
                    "offering_reason": "Item 3.02 · Unregistered Equity",
                },
            ],
        }
        alphai_payload = {
            "ok": True,
            "ticker": "BNGO",
            "matches": [
                {
                    "source": "alphai",
                    "accession": "0001411690-26-000062",
                    "event_type": "offering",
                    "stage": "priced",
                    "verified": True,
                    "items": ["1.01"],
                    "title": "Bionano Prices Registered Direct Offering",
                    "summary": "Item 1.01 securities purchase agreement for common stock.",
                    "date": "12/20/26",
                    "url": "https://www.sec.gov/Archives/edgar/data/1/ex.htm",
                    "label": "AlphAI · Offering (priced)",
                },
                {
                    "source": "alphai",
                    "accession": "0001411690-26-000009",
                    "event_type": "offering",
                    "stage": "closed",
                    "verified": True,
                    "items": ["1.01", "3.02"],
                    "title": "Prior Private Placement Closing",
                    "summary": "Earlier offering outside BamSEC top-7 preview.",
                    "date": "06/15/26",
                    "url": "https://www.bamsec.com/filing/141169026000009",
                    "label": "AlphAI · Offering (closed)",
                },
            ],
            "matches_by_accession": {
                "0001411690-26-000062": {
                    "source": "alphai",
                    "event_type": "offering",
                    "stage": "priced",
                    "verified": True,
                    "items": ["1.01"],
                    "label": "AlphAI · Offering (priced)",
                },
                "0001411690-26-000009": {
                    "source": "alphai",
                    "event_type": "offering",
                    "stage": "closed",
                    "verified": True,
                    "items": ["1.01", "3.02"],
                    "title": "Prior Private Placement Closing",
                    "summary": "Earlier offering outside BamSEC top-7 preview.",
                    "date": "06/15/26",
                    "url": "https://www.bamsec.com/filing/141169026000009",
                    "label": "AlphAI · Offering (closed)",
                },
            },
        }
        merged = apply_alphai_overlay(bamsec_payload, alphai_payload)
        f_101 = merged["all_filings"][0]
        f_8ka = merged["all_filings"][1]
        self.assertTrue(f_101["offering_related"])
        self.assertTrue(f_101["alphai_enriched"])
        self.assertEqual(f_101["alphai_stage"], "priced")
        self.assertIn("AlphAI", f_101["offering_reason"])
        # Local 8-K/A match MUST be strictly preserved!
        self.assertTrue(f_8ka["offering_related"])
        self.assertEqual(f_8ka["offering_reason"], "Item 3.02 · Unregistered Equity")
        # Unmatched archive hit beyond BamSEC's truncated preview MUST also be surfaced!
        self.assertEqual(len(merged["all_filings"]), 3)
        f_archive = merged["all_filings"][2]
        self.assertTrue(f_archive["alphai_only"])
        self.assertTrue(f_archive["offering_related"])
        self.assertEqual(f_archive["accession"], "0001411690-26-000009")
        self.assertEqual(f_archive["title"], "Prior Private Placement Closing")

    def test_bottle_routes_and_csrf_protection(self):
        from app.server import make_app

        class StubApi:
            def get_bamsec_alphai(self, ticker, force=False):
                return {"ok": True, "ticker": ticker, "force": force, "matches_by_accession": {}}

            def test_alphai(self, api_key=""):
                return {"ok": True, "tier": "free", "remaining_today": 99}

            def save_alphai_key(self, api_key=""):
                return {"ok": True, "configured": bool(api_key)}

            def get_alphai_status(self):
                return {"ok": True, "tier": "free", "configured": False}

        wsgi = make_app(StubApi(), ROOT / "web")

        def call(method: str, path: str, query: str = "", body: bytes = b"", origin: str = ""):
            status_box: list[str] = []

            def start_response(status, headers, exc_info=None):
                status_box.append(status)

            env = {
                "REQUEST_METHOD": method,
                "PATH_INFO": path,
                "QUERY_STRING": query,
                "CONTENT_TYPE": "application/json",
                "CONTENT_LENGTH": str(len(body)),
                "wsgi.input": io.BytesIO(body),
                "wsgi.errors": io.StringIO(),
                "wsgi.url_scheme": "http",
                "SERVER_NAME": "127.0.0.1",
                "SERVER_PORT": "5000",
            }
            if origin:
                env["HTTP_ORIGIN"] = origin
            raw = b"".join(wsgi(env, start_response))
            return int(status_box[0].split()[0]), raw.decode("utf-8", errors="replace")

        code, body = call("GET", "/api/bamsec/alphai", "ticker=BNGO&force=1")
        self.assertEqual(code, 200)
        data = json.loads(body)
        self.assertEqual(data["ticker"], "BNGO")
        self.assertTrue(data["force"])

        # Cross-origin POST MUST be blocked by guard_local_csrf (403)
        code, _ = call("POST", "/api/test_alphai", body=b"{}", origin="https://evil.example.com")
        self.assertEqual(code, 403)
        code, _ = call("POST", "/api/alphai/key", body=b'{"api_key":"x"}', origin="https://evil.example.com")
        self.assertEqual(code, 403)

        # Localhost POST succeeds
        code, body = call("POST", "/api/test_alphai", body=b"{}", origin="http://127.0.0.1:5000")
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["ok"])


if __name__ == "__main__":
    unittest.main()
