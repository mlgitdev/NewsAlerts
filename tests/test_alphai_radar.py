"""Test-first unit & 1:1 local mock-HTTP tests for Issue #169: Opt-in AlphAI Radar."""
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
_SYNTH_KEY = "test-radar-key-" + "0000" + "-7777"


class _MockRadarState:
    """Thread-safe 1:1 local simulator for api.alphai.io /api/signals/snapshot/ & /api/news/."""

    def __init__(
        self,
        *,
        valid_key: str = _SYNTH_KEY,
        tier: str = "free",
        daily_limit: int = 100,
        burst_limit: int = 20,
        delay_seconds: int = 3600,
        effective_delay_seconds: int | None = None,
        market_summary_override: dict | None = None,
        retry_after_sec: int = 3,
        force_status: int | None = None,
        conflict_once_on_cursor: bool = False,
        redirect_to: str = "",
    ) -> None:
        self.lock = threading.Lock()
        self.valid_key = valid_key
        self.tier = tier
        self.daily_limit = daily_limit
        self.remaining = daily_limit
        self.burst_limit = burst_limit
        self.delay_seconds = delay_seconds
        self.effective_delay_seconds = effective_delay_seconds
        self.market_summary_override = market_summary_override
        self.retry_after_sec = retry_after_sec
        self.force_status = force_status
        self.conflict_once_on_cursor = conflict_once_on_cursor
        self._did_conflict = False
        self.redirect_to = redirect_to
        self.reset_epoch = int(time.time()) + 3600
        self.hits: list[dict] = []
        self.burst_ts: list[float] = []
        self.radar_rows: list[dict] = [
            {
                "ticker": "NVDA",
                "name": "NVIDIA Corporation",
                "sector": "Technology",
                "market": "us_equity",
                "market_exposure_baseline": 10,
                "market_exposure_current": 18,
                "collection": {"status": "healthy", "reasons": [], "required_channels": []},
                "stories": 16,
                "articles": 24,
                "outlets": 9,
                "model_stories": 14,
                "model_outlets": 8,
                "baseline_stories": 30,
                "baseline_active_days": 14,
                "stories_per_window_unadjusted": 2.1,
                "stories_expected": 2.5,
                "tail_probability": 0.0004,
                "news_z": 4.25,
                "anomaly_reason": None,
                "candidate_news_spike": True,
                "sent": {"value": 0.48, "usable_stories": 11, "coverage": 0.79, "reason": None},
                "sent_prev": {"value": 0.12, "usable_stories": 5, "coverage": 0.71, "reason": None},
                "sent_delta": 0.36,
                "evidence_uids": ["ev-nvda-1", "ev-nvda-2"],
                "evidence": [
                    {
                        "uid": "ev-nvda-1",
                        "title": "NVIDIA Announces Next-Gen AI Rack Shipment Milestone",
                        "url": "https://example.com/nvda-rack",
                        "source_domain": "reuters.com",
                        "time_published": "2026-12-24T15:30:00Z",
                    },
                    {
                        "uid": "ev-nvda-2",
                        "title": "Unsafe link test",
                        "url": "javascript:alert(1)",
                        "source_domain": "bad.invalid",
                        "time_published": "2026-12-24T15:10:00Z",
                    },
                ],
            },
            {
                "ticker": "AAPL",
                "name": "Apple Inc.",
                "sector": "Technology",
                "market": "us_equity",
                "market_exposure_baseline": 12,
                "market_exposure_current": 12,
                "collection": {"status": "healthy", "reasons": [], "required_channels": []},
                "stories": 3,
                "articles": 4,
                "outlets": 2,
                "model_stories": 2,
                "model_outlets": 2,
                "baseline_stories": 22,
                "baseline_active_days": 14,
                "stories_per_window_unadjusted": 1.6,
                "stories_expected": 1.8,
                "tail_probability": 0.31,
                "news_z": 0.42,
                "anomaly_reason": None,
                "candidate_news_spike": False,
                "sent": {
                    "value": None,
                    "usable_stories": 1,
                    "coverage": 0.33,
                    "reason": "too_few_analyzed_stories",
                },
                "sent_prev": {"value": None, "usable_stories": 0, "coverage": 0.0, "reason": "too_few_analyzed_stories"},
                "sent_delta": None,
                "evidence_uids": ["ev-aapl-1"],
                "evidence": [
                    {
                        "uid": "ev-aapl-1",
                        "title": "Apple Suppliers Prepare Spring Assembly Ramp",
                        "url": "https://example.com/aapl-ramp",
                        "source_domain": "bloomberg.com",
                        "time_published": "2026-12-24T14:55:00Z",
                    }
                ],
            },
            {
                "ticker": "SMCI",
                "name": "Super Micro Computer, Inc.",
                "sector": "Technology",
                "market": "us_equity",
                "market_exposure_baseline": 5,
                "market_exposure_current": 9,
                "collection": {"status": "healthy", "reasons": [], "required_channels": []},
                "stories": 9,
                "articles": 12,
                "outlets": 6,
                "model_stories": 8,
                "model_outlets": 5,
                "baseline_stories": 10,
                "baseline_active_days": 10,
                "stories_per_window_unadjusted": 1.0,
                "stories_expected": 1.2,
                "tail_probability": 0.012,
                "news_z": 2.85,
                "anomaly_reason": None,
                "candidate_news_spike": True,
                "sent": {"value": -0.41, "usable_stories": 7, "coverage": 0.87, "reason": None},
                "sent_prev": {"value": -0.05, "usable_stories": 3, "coverage": 0.6, "reason": None},
                "sent_delta": -0.36,
                "evidence_uids": ["ev-smci-1"],
                "evidence": [
                    {
                        "uid": "ev-smci-1",
                        "title": "SMCI Faces Margin Compression Concerns Ahead of Filing",
                        "url": "https://example.com/smci-margin",
                        "source_domain": "wsj.com",
                        "time_published": "2026-12-24T15:20:00Z",
                    }
                ],
            },
        ]


def _start_mock_server(state: _MockRadarState) -> tuple[ThreadingHTTPServer, str]:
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

                if state.remaining <= 0:
                    hdrs = {
                        "X-RateLimit-Limit": str(state.daily_limit),
                        "X-RateLimit-Remaining": "0",
                        "X-RateLimit-Reset": str(state.reset_epoch),
                        "Retry-After": str(max(1, state.reset_epoch - int(time.time()))),
                    }
                    self._send_json(429, {"detail": "Daily quota exceeded"}, hdrs)
                    return

                now = time.monotonic()
                state.burst_ts = [t for t in state.burst_ts if now - t < 60.0]
                if len(state.burst_ts) >= state.burst_limit:
                    hdrs = {
                        "X-RateLimit-Limit": str(state.daily_limit),
                        "X-RateLimit-Remaining": str(state.remaining),
                        "X-RateLimit-Reset": str(state.reset_epoch),
                        "Retry-After": str(state.retry_after_sec),
                    }
                    self._send_json(429, {"detail": "Rate limit exceeded", "retry_after": state.retry_after_sec}, hdrs)
                    return

                if parsed.path == "/api/signals/snapshot/":
                    # Mirror OpenAPI: reject unknown params or cursor conflict
                    allowed = {"window", "scope", "market", "ticker", "tickers", "search", "sort", "order", "sentiment", "min_z", "limit", "offset", "cursor"}
                    unknown = set(qs.keys()) - allowed
                    if unknown:
                        self._send_json(400, {"detail": f"Unknown query params: {sorted(unknown)}"})
                        return
                    if "ticker" in qs and "tickers" in qs:
                        self._send_json(400, {"detail": "ticker and tickers are mutually exclusive"})
                        return
                    if "cursor" in qs and state.conflict_once_on_cursor and not state._did_conflict:
                        state._did_conflict = True
                        self._send_json(409, {"detail": "Snapshot expired or changed"})
                        return

                    state.burst_ts.append(now)
                    state.remaining = max(0, state.remaining - 1)
                    hdrs = {
                        "X-RateLimit-Limit": str(state.daily_limit),
                        "X-RateLimit-Remaining": str(state.remaining),
                        "X-RateLimit-Reset": str(state.reset_epoch),
                    }

                    rows = list(state.radar_rows)
                    req_tickers = []
                    if "ticker" in qs:
                        one = qs["ticker"][0].strip().upper()
                        req_tickers = [one] if one else []
                        rows = [r for r in rows if r["ticker"] == one]
                    elif "tickers" in qs:
                        req_tickers = [t.strip().upper() for t in qs["tickers"][0].split(",") if t.strip()]
                        rows = [r for r in rows if r["ticker"] in req_tickers]
                    sent_filter = (qs.get("sentiment") or ["all"])[0]
                    if sent_filter == "positive":
                        rows = [r for r in rows if r["sent"]["value"] is not None and r["sent"]["value"] > 0.15]
                    elif sent_filter == "negative":
                        rows = [r for r in rows if r["sent"]["value"] is not None and r["sent"]["value"] < -0.15]
                    elif sent_filter == "mixed":
                        rows = [r for r in rows if r["sent"]["value"] is not None and -0.15 <= r["sent"]["value"] <= 0.15]
                    if "min_z" in qs:
                        mz = float(qs["min_z"][0])
                        rows = [r for r in rows if r["news_z"] is not None and r["news_z"] >= mz]

                    rows.sort(key=lambda r: (r["news_z"] is not None, r["news_z"] or -999), reverse=True)
                    found_syms = {r["ticker"] for r in rows}
                    quiet = [t for t in req_tickers if t not in found_syms]

                    payload = {
                        "snapshot_id": "snap-20261224-1540",
                        "methodology_version": "v2",
                        "research_only": True,
                        "point_in_time": False,
                        "as_of": "2026-12-24T15:40:00Z",
                        "preview_reference_at": None,
                        "freshness": {
                            "mode": "live",
                            "effective_delay_seconds": (
                                state.effective_delay_seconds
                                if state.effective_delay_seconds is not None
                                else state.delay_seconds
                            ),
                            "generated_at": "2026-12-24T15:40:05Z",
                            "source_watermark": "2026-12-24T15:39:50Z",
                            "source_checked_at": "2026-12-24T15:40:00Z",
                            "unavailable_reason": None,
                        },
                        "access": {
                            "tier": state.tier,
                            "delay_seconds": state.delay_seconds,
                            "scope": (qs.get("scope") or ["market"])[0],
                            "watchlist_count": 3 if (qs.get("scope") or ["market"])[0] == "watchlist" else None,
                            "watchlist_limit": 10 if state.tier == "free" else None,
                        },
                        "window": (qs.get("window") or ["24h"])[0],
                        "universe": 4200,
                        "summary": state.market_summary_override or {
                            "active_tickers": len(rows),
                            "scored_tickers": len(rows),
                            "elevated_tickers": sum(1 for r in rows if (r["news_z"] or 0) >= 1.5),
                            "verified_candidates": sum(1 for r in rows if r["candidate_news_spike"]),
                            "collection_unverified": 0,
                        },
                        "watchlist_coverage": {
                            "no_recent_news": quiet,
                            "not_in_snapshot": [],
                        } if req_tickers or (qs.get("scope") or ["market"])[0] == "watchlist" else None,
                        "total": len(rows),
                        "offset": 0,
                        "next_offset": None,
                        "next_cursor": None,
                        "previous_cursor": None,
                        "results": rows,
                    }
                    self._send_json(200, payload, hdrs)
                    return

                # /api/news/ for shared #153 + #169 quota guard test
                state.burst_ts.append(now)
                state.remaining = max(0, state.remaining - 1)
                hdrs = {
                    "X-RateLimit-Limit": str(state.daily_limit),
                    "X-RateLimit-Remaining": str(state.remaining),
                    "X-RateLimit-Reset": str(state.reset_epoch),
                }
                self._send_json(200, {"count": 0, "next": None, "results": []}, hdrs)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


class TestAlphAIRadarService(unittest.TestCase):
    def test_config_defaults_are_strictly_opt_in_and_merge_safely(self):
        from app.config import DEFAULT_CONFIG, _merge

        news_cfg = DEFAULT_CONFIG["news"]
        self.assertIn("alphai_radar_enabled", news_cfg)
        self.assertFalse(news_cfg["alphai_radar_enabled"])
        self.assertEqual(news_cfg["alphai_radar_source"], "screener")
        self.assertEqual(news_cfg["alphai_radar_window"], "4h")
        self.assertEqual(news_cfg["alphai_radar_refresh"], "tier")
        self.assertEqual(news_cfg["alphai_radar_min_z"], 0.0)

        # Older user config without alphai_radar_* merges cleanly without clobbering existing fields
        legacy = {"news": {"recency_hours": 24, "benzinga_only": True, "alphai_enabled": True}}
        merged = _merge(DEFAULT_CONFIG, legacy)
        self.assertEqual(merged["news"]["recency_hours"], 24)
        self.assertTrue(merged["news"]["benzinga_only"])
        self.assertTrue(merged["news"]["alphai_enabled"])
        self.assertFalse(merged["news"]["alphai_radar_enabled"])
        self.assertEqual(merged["news"]["alphai_radar_window"], "4h")

    def test_batched_watchlist_query_ranking_null_sentiment_and_url_sanitization(self):
        from app.alphai import AlphAIService

        state = _MockRadarState(tier="pro", daily_limit=100000, burst_limit=150, delay_seconds=0)
        srv, base_url = _start_mock_server(state)
        try:
            with tempfile.TemporaryDirectory() as td:
                svc = AlphAIService(app_dir=Path(td), base_url=base_url, api_key_override=_SYNTH_KEY)
                res = svc.get_radar_snapshot(
                    scope="market",
                    window="4h",
                    market="us_equity",
                    tickers=["NASDAQ:NVDA", "aapl", "BRK.B", "NVDA", "MSFT"],
                )
                self.assertTrue(res["ok"], res)
                self.assertEqual(len(state.hits), 1, "All tickers must be batched in one API call")
                hit = state.hits[0]
                self.assertEqual(hit["path"], "/api/signals/snapshot/")
                self.assertEqual(hit["query"]["scope"], "market")
                self.assertEqual(hit["query"]["window"], "4h")
                self.assertEqual(hit["query"]["tickers"], "NVDA,AAPL,BRK-B,MSFT")
                self.assertEqual(res["as_of"], "2026-12-24T15:40:00Z")
                self.assertEqual(res["recommended_poll_sec"], 60)

                # Ranked by news_z descending: NVDA (4.25) before AAPL (0.42)
                rows = res["results"]
                self.assertEqual([r["ticker"] for r in rows], ["NVDA", "AAPL"])
                nvda, aapl = rows[0], rows[1]
                self.assertEqual(nvda["model_stories"], 14)
                self.assertAlmostEqual(nvda["stories_expected"], 2.5)
                self.assertAlmostEqual(nvda["news_z"], 4.25)
                self.assertEqual(nvda["tone"], "positive")
                self.assertEqual(len(nvda["evidence"]), 2)
                self.assertEqual(nvda["evidence"][0]["url"], "https://example.com/nvda-rack")
                # Unsafe javascript: URL must be stripped
                self.assertEqual(nvda["evidence"][1]["url"], "")

                # AAPL has sent.value == None & reason == too_few_analyzed_stories -> tone MUST be blank
                self.assertIsNone(aapl["sent"]["value"])
                self.assertEqual(aapl["sent"]["reason"], "too_few_analyzed_stories")
                self.assertEqual(aapl["tone"], "")

                # Quiet tickers surfaced in watchlist_coverage
                self.assertIn("MSFT", res["watchlist_coverage"]["no_recent_news"])
        finally:
            srv.shutdown()
            srv.server_close()

    def test_tier_aligned_polling_cadences_and_caching(self):
        from app.alphai import AlphAIService

        cases = [
            ("free", 100, 3600, 0),
            ("basic", 10000, 900, 300),
            ("pro", 100000, 0, 60),
        ]
        for tier, daily, delay_s, expected_poll in cases:
            state = _MockRadarState(tier=tier, daily_limit=daily, delay_seconds=delay_s)
            srv, base_url = _start_mock_server(state)
            try:
                with tempfile.TemporaryDirectory() as td:
                    svc = AlphAIService(app_dir=Path(td), base_url=base_url, api_key_override=_SYNTH_KEY)
                    r1 = svc.get_radar_snapshot(scope="market", window="4h", market="us_equity")
                    self.assertTrue(r1["ok"])
                    self.assertEqual(r1["recommended_poll_sec"], expected_poll, f"tier={tier}")
                    self.assertFalse(r1["cached"])

                    # Identical call within cache TTL spends 0 upstream calls
                    r2 = svc.get_radar_snapshot(scope="market", window="4h", market="us_equity")
                    self.assertTrue(r2["ok"])
                    self.assertTrue(r2["cached"])
                    self.assertEqual(len(state.hits), 1)
            finally:
                srv.shutdown()
                srv.server_close()

    def test_shared_quota_guard_between_8k_and_radar_and_no_error_caching(self):
        from app.alphai import AlphAIService

        state = _MockRadarState(tier="free", daily_limit=100, burst_limit=2, retry_after_sec=5)
        clock = [1_800_000_000.0]
        state.reset_epoch = int(clock[0]) + 3600
        srv, base_url = _start_mock_server(state)
        try:
            with tempfile.TemporaryDirectory() as td:
                svc = AlphAIService(
                    app_dir=Path(td),
                    base_url=base_url,
                    api_key_override=_SYNTH_KEY,
                    now_fn=lambda: clock[0],
                )
                # 1st call: 8-K overlay (#153)
                r8k = svc.enrich_ticker("NVDA")
                self.assertTrue(r8k["ok"])
                # 2nd call: Radar (#169) shares exact same daily counter & burst window
                rr = svc.get_radar_snapshot(scope="market", window="4h", tickers=["NVDA"])
                self.assertTrue(rr["ok"])
                self.assertEqual(svc.get_status()["local_calls_today"], 2)

                # 3rd call hits upstream 429 burst limit -> blocks BOTH Radar and 8-K during cooldown
                rr2 = svc.get_radar_snapshot(scope="market", window="24h", tickers=["SMCI"], force=True)
                self.assertFalse(rr2["ok"])
                self.assertTrue(rr2.get("rate_limited"))
                self.assertEqual(rr2.get("error_kind"), "burst_429")
                hits_before = len(state.hits)

                r8k_blocked = svc.enrich_ticker("SMCI")
                self.assertFalse(r8k_blocked["ok"])
                self.assertEqual(r8k_blocked.get("error_kind"), "burst_cooldown")
                self.assertEqual(len(state.hits), hits_before, "Shared cooldown must block 8-K too")

                # Transient 503 (producer behind) must NEVER be cached
                clock[0] += 10.0
                state.burst_ts.clear()
                state.force_status = 503
                r503 = svc.get_radar_snapshot(scope="market", window="4h", tickers=["SMCI"], force=True)
                self.assertFalse(r503["ok"])
                self.assertEqual(r503.get("error_kind"), "service_unavailable")

                state.force_status = None
                r_ok = svc.get_radar_snapshot(scope="market", window="4h", tickers=["SMCI"])
                self.assertTrue(r_ok["ok"], "503 failure must not poison Radar cache")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_cursor_409_conflict_auto_recovers_without_cursor(self):
        from app.alphai import AlphAIService

        state = _MockRadarState(tier="pro", daily_limit=100000, conflict_once_on_cursor=True)
        srv, base_url = _start_mock_server(state)
        try:
            with tempfile.TemporaryDirectory() as td:
                svc = AlphAIService(app_dir=Path(td), base_url=base_url, api_key_override=_SYNTH_KEY)
                res = svc.get_radar_snapshot(scope="market", window="4h", cursor="stale-cursor-token")
                self.assertTrue(res["ok"], res)
                self.assertEqual(len(state.hits), 2)
                self.assertIn("cursor", state.hits[0]["query"])
                self.assertNotIn("cursor", state.hits[1]["query"])
        finally:
            srv.shutdown()
            srv.server_close()

    def test_bottle_radar_route_opt_in_disabled_and_enabled(self):
        from app.alphai import AlphAIService
        from app.api import Api
        from app.config import DEFAULT_CONFIG
        from app.server import make_app

        state = _MockRadarState(tier="basic", daily_limit=10000, delay_seconds=900)
        srv, base_url = _start_mock_server(state)
        try:
            with tempfile.TemporaryDirectory() as td:
                cfg_data = json.loads(json.dumps(DEFAULT_CONFIG))

                class _FakeCfg:
                    def get(self_inner):
                        return cfg_data

                class _FakeApp:
                    cfg = _FakeCfg()
                    bus = None
                    alphai = AlphAIService(app_dir=Path(td), base_url=base_url, api_key_override=_SYNTH_KEY)

                wsgi = make_app(Api(_FakeApp()), ROOT / "web")

                def _call(qs: str) -> dict:
                    status_box = []
                    env = {
                        "REQUEST_METHOD": "GET",
                        "PATH_INFO": "/api/alphai/radar",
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
                    raw = b"".join(chunks).decode("utf-8")
                    self.assertTrue(status_box[0].startswith("200"), status_box)
                    return json.loads(raw)

                # Disabled by default -> 0 upstream calls
                off_res = _call("scope=market&window=4h&tickers=NVDA")
                self.assertFalse(off_res["ok"])
                self.assertTrue(off_res.get("disabled"))
                self.assertEqual(len(state.hits), 0)

                # Enabled -> returns live Radar payload
                cfg_data["news"]["alphai_radar_enabled"] = True
                on_res = _call("scope=market&window=4h&tickers=NVDA,AAPL")
                self.assertTrue(on_res["ok"], on_res)
                self.assertEqual([r["ticker"] for r in on_res["results"]], ["NVDA", "AAPL"])
                self.assertEqual(on_res["recommended_poll_sec"], 300)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_alphai_service_remains_mcp_ready_without_gui_imports(self):
        tree = ast.parse((ROOT / "app" / "alphai.py").read_text(encoding="utf-8"))
        forbidden = {"webview", "bottle"}
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    found.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                found.add(node.module.split(".")[0])
        self.assertEqual(found & forbidden, set(), f"app/alphai.py must remain MCP-ready without GUI/Bottle imports: {found & forbidden}")

    def test_frontend_radar_hooks_and_cache_buster_parity(self):
        idx = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        tape = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        self.assertIn('id="subtab-radar"', idx)
        self.assertIn('id="radar-view"', idx)
        self.assertIn("app.css?v=28", idx)
        self.assertIn("app.css?v=28", tape)
        self.assertIn("util.js?v=28", idx)
        self.assertIn("util.js?v=28", tape)
        news_js = (ROOT / "web" / "js" / "news.js").read_text(encoding="utf-8")
        self.assertIn("radar-sticky-top", news_js)
        self.assertIn("radar-scroll-body", news_js)
        self.assertIn("radar-min-z", news_js)
        self.assertIn("radar-date-from", news_js)
        self.assertIn("radar-date-to", news_js)
        self.assertIn("Manage AlphAI List", news_js)
        self.assertIn("loadFocusedTickerRadar", news_js)
        self.assertIn("radarTickerMap", news_js)
        util_js = (ROOT / "web" / "js" / "util.js").read_text(encoding="utf-8")
        self.assertIn('qs.set("ticker"', util_js)

    def test_min_z_filter_parameter_forwarded_to_snapshot_endpoint(self):
        from app.alphai import AlphAIService

        state = _MockRadarState(tier="pro", daily_limit=100000, delay_seconds=0)
        srv, base_url = _start_mock_server(state)
        try:
            with tempfile.TemporaryDirectory() as td:
                svc = AlphAIService(app_dir=Path(td), base_url=base_url, api_key_override=_SYNTH_KEY)
                res = svc.get_radar_snapshot(scope="market", window="4h", market="us_equity", min_z=2.0)
                self.assertTrue(res["ok"], res)
                self.assertEqual(state.hits[0]["query"]["min_z"], "2.0")
                # Only NVDA (4.25) and SMCI (2.85) meet min_z >= 2.0 (AAPL 0.42 excluded)
                self.assertEqual([r["ticker"] for r in res["results"]], ["NVDA", "SMCI"])
        finally:
            srv.shutdown()
            srv.server_close()

    def test_single_ticker_lookup_mutual_exclusion_and_300s_caching(self):
        from app.alphai import AlphAIService

        state = _MockRadarState(tier="pro", daily_limit=100000, delay_seconds=0)
        clock = [1_800_000_000.0]
        state.reset_epoch = int(clock[0]) + 3600
        srv, base_url = _start_mock_server(state)
        try:
            with tempfile.TemporaryDirectory() as td:
                svc = AlphAIService(
                    app_dir=Path(td),
                    base_url=base_url,
                    api_key_override=_SYNTH_KEY,
                    now_fn=lambda: clock[0],
                )
                # Passing both ticker and tickers must only forward ticker (mutually exclusive in OpenAPI)
                r1 = svc.get_radar_snapshot(
                    scope="market",
                    window="4h",
                    market="us_equity",
                    ticker="NASDAQ:SMCI",
                    tickers=["NVDA", "AAPL"],
                )
                self.assertTrue(r1["ok"], r1)
                self.assertFalse(r1["cached"])
                self.assertEqual([r["ticker"] for r in r1["results"]], ["SMCI"])
                self.assertEqual(state.hits[0]["query"].get("ticker"), "SMCI")
                self.assertNotIn("tickers", state.hits[0]["query"])

                # Within 300s single-ticker cache TTL -> 0 extra upstream hits
                clock[0] += 180.0
                r2 = svc.get_radar_snapshot(scope="market", window="4h", market="us_equity", ticker="SMCI")
                self.assertTrue(r2["ok"])
                self.assertTrue(r2["cached"])
                self.assertEqual(len(state.hits), 1)

                # Explicit force=True refreshes immediately
                r3 = svc.get_radar_snapshot(scope="market", window="4h", market="us_equity", ticker="SMCI", force=True)
                self.assertTrue(r3["ok"])
                self.assertFalse(r3["cached"])
                self.assertEqual(len(state.hits), 2)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_filtered_summary_counts_and_pro_live_delay_fidelity(self):
        from app.alphai import AlphAIService

        state = _MockRadarState(
            tier="pro",
            daily_limit=100000,
            delay_seconds=0,
            effective_delay_seconds=60,
            market_summary_override={
                "active_tickers": 702,
                "scored_tickers": 702,
                "elevated_tickers": 12,
                "verified_candidates": 4,
                "collection_unverified": 0,
            },
        )
        srv, base_url = _start_mock_server(state)
        try:
            with tempfile.TemporaryDirectory() as td:
                svc = AlphAIService(app_dir=Path(td), base_url=base_url, api_key_override=_SYNTH_KEY)
                res = svc.get_radar_snapshot(scope="market", window="24h", market="us_equity", tickers=["NVDA", "AAPL"])
                self.assertTrue(res["ok"], res)
                # Pro access.delay_seconds == 0 -> Live (0), not 60s generation lag
                self.assertEqual(res["delay_seconds"], 0)
                self.assertTrue(res["filtered_view"])
                # Summary reflects filtered rows (NVDA + AAPL -> 2 active, 1 elevated, 1 spike)
                self.assertEqual(res["summary"]["active_tickers"], 2)
                self.assertEqual(res["summary"]["elevated_tickers"], 1)
                self.assertEqual(res["summary"]["verified_candidates"], 1)
                # Market-wide counts preserved for tooltip
                self.assertEqual(res["summary"]["market_active_tickers"], 702)
                self.assertEqual(res["summary"]["market_elevated_tickers"], 12)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_corrupt_local_config_and_quota_json_whitelisted_without_crash(self):
        from app.alphai import AlphAIService
        from app.config import DEFAULT_CONFIG, _merge

        # Non-dict root must fall back cleanly to defaults
        merged_root = _merge(DEFAULT_CONFIG, ["not", "a", "dict"])
        self.assertEqual(merged_root["news"]["alphai_radar_source"], "screener")

        # Hand-edited/corrupt local JSON values must be whitelisted and clamped
        corrupt = {
            "poll": {"screener_sec": "fast", "news_sec": -99, "tape_sec": 99999},
            "alerts": {"volume": 999, "telegram_tape_cooldown_sec": -5, "reentry_min": -1},
            "ui": {"theme": "neon", "glass_intensity": 500, "font_size": "huge"},
            "news": {
                "recency_hours": 0,
                "bamsec_mode": "floating",
                "alphai_mode": "unlimited",
                "alphai_daily_cap": "none",
                "alphai_cache_hours": 999,
                "alphai_radar_source": "hacker_list",
                "alphai_radar_window": "99d",
                "alphai_radar_refresh": "1ms",
                "alphai_radar_min_z": 42.0,
            },
            "tape": {"strategies": "corrupted", "deleted_strategies": 123},
        }
        m = _merge(DEFAULT_CONFIG, corrupt)
        self.assertEqual(m["poll"]["screener_sec"], DEFAULT_CONFIG["poll"]["screener_sec"])
        self.assertEqual(m["poll"]["news_sec"], 10)
        self.assertEqual(m["poll"]["tape_sec"], 300)
        self.assertEqual(m["alerts"]["volume"], 100)
        self.assertEqual(m["alerts"]["telegram_tape_cooldown_sec"], 0)
        self.assertEqual(m["alerts"]["reentry_min"], 0)
        self.assertEqual(m["ui"]["theme"], "glass")
        self.assertEqual(m["ui"]["glass_intensity"], 100)
        self.assertEqual(m["ui"]["font_size"], 13)
        self.assertEqual(m["news"]["recency_hours"], 1)
        self.assertEqual(m["news"]["bamsec_mode"], "drawer")
        self.assertEqual(m["news"]["alphai_mode"], "manual")
        self.assertEqual(m["news"]["alphai_daily_cap"], 0)
        self.assertEqual(m["news"]["alphai_cache_hours"], 24)
        self.assertEqual(m["news"]["alphai_radar_source"], "screener")
        self.assertEqual(m["news"]["alphai_radar_window"], "4h")
        self.assertEqual(m["news"]["alphai_radar_refresh"], "tier")
        self.assertEqual(m["news"]["alphai_radar_min_z"], 8.0)
        self.assertIsInstance(m["tape"]["strategies"], list)
        self.assertIsInstance(m["tape"]["deleted_strategies"], list)

        # Corrupt alphai_quota.json must sanitize cleanly without weakening rate limits
        with tempfile.TemporaryDirectory() as td:
            qfile = Path(td) / "alphai_quota.json"
            qfile.write_text(json.dumps({
                "tier": "enterprise_hack",
                "daily_limit": "999999999",
                "burst_per_min": 999999,
                "page_size": -10,
                "local_calls_today": -5,
                "upstream_remaining": "bad",
                "upstream_reset": "not-an-int",
                "burst_until": "nan",
                "daily_exhausted_until": -1,
            }), encoding="utf-8")
            svc = AlphAIService(app_dir=Path(td), api_key_override=_SYNTH_KEY)
            st = svc.get_status()
            self.assertEqual(st["tier"], "free")
            self.assertEqual(st["daily_limit"], 100)
            self.assertEqual(st["burst_per_min"], 20)
            self.assertEqual(st["page_size"], 20)
            self.assertEqual(st["local_calls_today"], 0)

    def test_code_signing_policy_lists_byok_alphai_endpoints_disabled_by_default(self):
        policy = (ROOT / "docs" / "CODE_SIGNING_POLICY.md").read_text(encoding="utf-8")
        self.assertIn("api.alphai.io", policy)
        self.assertIn("mcp.alphai.io", policy)
        self.assertIn("keys.toml", policy)
        self.assertIn("100% Disabled by Default", policy)


if __name__ == "__main__":
    unittest.main()
