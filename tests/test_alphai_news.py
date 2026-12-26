"""Unit & contract tests for Issue #168: opt-in AlphAI AI-enriched news feed with 1-10 relevance scoring."""
from __future__ import annotations

import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from app.alphai import AlphAIService
from app.api import Api
from app.config import DEFAULT_CONFIG, _merge
from app.server import make_app

ROOT = Path(__file__).resolve().parent.parent

# Low-entropy synthetic fixture for unit tests (never a real key)
_SYNTH_KEY = "test-news-key-" + "0000" + "-7777"


def _fake_resp(status_code: int = 200, payload=None, headers: dict | None = None):
    r = MagicMock()
    r.status_code = status_code
    r.headers = headers or {
        "X-RateLimit-Limit": "100",
        "X-RateLimit-Remaining": "99",
        "X-RateLimit-Reset": "1893456000",
    }
    r.json.return_value = payload if payload is not None else {}
    return r


SAMPLE_NEWS_PAYLOAD = {
    "results": [
        {
            "original": {
                "uid": "uid-nvda-1",
                "title": "NVIDIA Unveils Next-Gen AI Rack Architecture with Major Cloud Partners",
                "url": "https://example.com/news/nvda-rack",
                "source": "Benzinga",
                "source_domain": "benzinga.com",
                "published_at": "2026-12-25T14:30:00Z",
                "ingested_at": "2026-12-25T14:30:08Z",
            },
            "enrichment": {
                "relevance_score": 9,
                "category": "Product Launch",
                "ai_trading_insights": {
                    "ticker_analysis": [
                        {
                            "ticker": "AMD",
                            "impact_analysis": {
                                "summary": "Competitive pressure on datacenter GPU margins.",
                                "sentiment": "negative",
                                "confidence": 0.72,
                            },
                        },
                        {
                            "ticker": "NVDA",
                            "impact_analysis": {
                                "summary": "Strong hyperscaler demand catalyst expanding AI rack ASP.",
                                "sentiment": "positive",
                                "confidence": 0.91,
                            },
                        },
                    ]
                },
            },
        },
        {
            # Duplicate original.uid -> must be deduplicated
            "original": {
                "uid": "uid-nvda-1",
                "title": "Duplicate NVDA article",
                "url": "https://example.com/news/nvda-rack-dup",
            },
            "enrichment": {"relevance_score": 9},
        },
        {
            "original": {
                "uid": "uid-nvda-2",
                "title": "Routine Semiconductor Sector Roundup Mentions NVDA",
                "url": "javascript:alert(1)",
                "source": "MarketBlog",
                "published_at": "2026-12-25T13:15:00Z",
            },
            "enrichment": {
                "relevance_score": 5,
                "ai_trading_insights": {
                    "ticker_analysis": [
                        {
                            "ticker": "NVDA",
                            "impact_analysis": {
                                "summary": "Minor passing mention in sector recap.",
                                "sentiment": "neutral",
                                "confidence": 0.45,
                            },
                        }
                    ]
                },
            },
        },
    ],
    "next_cursor": "cur_page_2_abc",
    "total": 2,
}


class TestAlphAINewsService(unittest.TestCase):
    def test_parses_makeev_contract_dedupes_uid_and_sanitizes_urls(self):
        with tempfile.TemporaryDirectory() as tmp:
            svc = AlphAIService(app_dir=Path(tmp), api_key_override=_SYNTH_KEY, now_fn=lambda: 1700000000.0)
            with patch("app.alphai.requests.get", return_value=_fake_resp(200, SAMPLE_NEWS_PAYLOAD)) as mock_get:
                res = svc.get_scored_news(ticker="NASDAQ:NVDA", min_relevance=5, page_size=20)

            self.assertTrue(res["ok"])
            self.assertEqual(res["ticker"], "NVDA")
            self.assertEqual(res["next_cursor"], "cur_page_2_abc")
            # Duplicate uid-nvda-1 removed -> strictly 2 items
            self.assertEqual(len(res["results"]), 2)

            first = res["results"][0]
            self.assertEqual(first["uid"], "uid-nvda-1")
            self.assertEqual(first["relevance_score"], 9)
            self.assertEqual(first["summary"], "Strong hyperscaler demand catalyst expanding AI rack ASP.")
            self.assertEqual(first["sentiment"], "positive")
            self.assertAlmostEqual(first["confidence"], 0.91, places=2)
            self.assertEqual(first["url"], "https://example.com/news/nvda-rack")
            self.assertIn("AMD", first["mentioned_tickers"])

            second = res["results"][1]
            self.assertEqual(second["uid"], "uid-nvda-2")
            self.assertEqual(second["relevance_score"], 5)
            # Unsafe javascript: URL strictly stripped
            self.assertEqual(second["url"], "")

            # Verify query parameters sent to /api/news/
            call_kwargs = mock_get.call_args.kwargs
            params = call_kwargs["params"]
            self.assertEqual(params["symbol"], "NVDA")
            self.assertEqual(params["min_relevance"], 5)
            self.assertEqual(params["page_size"], 20)
            self.assertEqual(params.get("sort"), "ingested")
            self.assertNotIn("from", params)
            self.assertNotIn("to", params)

    def test_60s_lru_cache_spends_zero_quota_and_errors_not_cached(self):
        clock = {"t": 1700000000.0}
        with tempfile.TemporaryDirectory() as tmp:
            svc = AlphAIService(app_dir=Path(tmp), api_key_override=_SYNTH_KEY, now_fn=lambda: clock["t"])

            # Transient 503 must NOT be cached
            with patch("app.alphai.requests.get", return_value=_fake_resp(503, {})) as m_err:
                r_err = svc.get_scored_news(ticker="BNGO", min_relevance=5)
            self.assertFalse(r_err["ok"])
            self.assertEqual(m_err.call_count, 1)

            # Successful call caches for 60s
            with patch("app.alphai.requests.get", return_value=_fake_resp(200, SAMPLE_NEWS_PAYLOAD)) as m_ok:
                r1 = svc.get_scored_news(ticker="BNGO", min_relevance=5)
                self.assertTrue(r1["ok"])
                self.assertFalse(r1["cached"])
                clock["t"] += 30.0
                r2 = svc.get_scored_news(ticker="BNGO", min_relevance=5)
                self.assertTrue(r2["ok"])
                self.assertTrue(r2["cached"])
                self.assertEqual(m_ok.call_count, 1)

                # After 61s cache expires and fetches fresh
                clock["t"] += 35.0
                r3 = svc.get_scored_news(ticker="BNGO", min_relevance=5)
                self.assertTrue(r3["ok"])
                self.assertFalse(r3["cached"])
                self.assertEqual(m_ok.call_count, 2)

    def test_cursor_pagination_bypasses_cache_and_forwards_cursor(self):
        with tempfile.TemporaryDirectory() as tmp:
            svc = AlphAIService(app_dir=Path(tmp), api_key_override=_SYNTH_KEY, now_fn=lambda: 1700000000.0)
            with patch("app.alphai.requests.get", return_value=_fake_resp(200, {"results": [], "next_cursor": None})) as mock_get:
                res = svc.get_scored_news(ticker="NVDA", min_relevance=5, cursor="cur_page_2_abc", sort="ingested")
            self.assertTrue(res["ok"])
            self.assertEqual(res["results"], [])
            params = mock_get.call_args.kwargs["params"]
            self.assertEqual(params["cursor"], "cur_page_2_abc")
            self.assertEqual(params["sort"], "ingested")

    def test_shares_quota_and_respects_429_burst_cooldown(self):
        clock = {"t": 1700000000.0}
        with tempfile.TemporaryDirectory() as tmp:
            svc = AlphAIService(app_dir=Path(tmp), api_key_override=_SYNTH_KEY, now_fn=lambda: clock["t"])
            r429 = _fake_resp(
                429,
                {"detail": "Rate limit exceeded", "retry_after": 45},
                headers={"Retry-After": "45", "X-RateLimit-Limit": "100", "X-RateLimit-Remaining": "90"},
            )
            with patch("app.alphai.requests.get", return_value=r429):
                res1 = svc.get_scored_news(ticker="NVDA")
            self.assertFalse(res1["ok"])
            self.assertTrue(res1.get("rate_limited"))

            # Subsequent call during cooldown must be blocked locally without hitting network
            with patch("app.alphai.requests.get") as m_blocked:
                res2 = svc.get_scored_news(ticker="AAPL")
            self.assertFalse(res2["ok"])
            self.assertEqual(res2["error_kind"], "burst_cooldown")
            m_blocked.assert_not_called()

    def test_config_defaults_and_sanitization_are_opt_in_and_clamped(self):
        self.assertFalse(DEFAULT_CONFIG["news"]["alphai_news_enabled"])
        self.assertEqual(DEFAULT_CONFIG["news"]["alphai_news_min_relevance"], 5)
        self.assertEqual(DEFAULT_CONFIG["news"]["alphai_news_local_cutoff"], 7)
        self.assertEqual(DEFAULT_CONFIG["news"]["alphai_news_refresh"], "tier")

        merged = _merge(DEFAULT_CONFIG, {
            "news": {
                "alphai_news_enabled": True,
                "alphai_news_min_relevance": 99,
                "alphai_news_local_cutoff": -5,
                "alphai_news_refresh": "bogus",
            }
        })
        self.assertTrue(merged["news"]["alphai_news_enabled"])
        self.assertEqual(merged["news"]["alphai_news_min_relevance"], 10)
        self.assertEqual(merged["news"]["alphai_news_local_cutoff"], 1)
        self.assertEqual(merged["news"]["alphai_news_refresh"], "tier")

    def test_bottle_route_opt_out_gating_and_status_telemetry(self):
        with tempfile.TemporaryDirectory() as tmp:
            app_stub = MagicMock()
            cfg = copy.deepcopy(DEFAULT_CONFIG)
            app_stub.cfg.get.return_value = cfg
            app_stub.alphai = AlphAIService(app_dir=Path(tmp), api_key_override=_SYNTH_KEY)
            api = Api(app_stub)

            # Disabled by default -> zero network calls
            with patch("app.alphai.requests.get") as m_net:
                res_off = api.get_alphai_news(ticker="NVDA")
            self.assertFalse(res_off["ok"])
            self.assertTrue(res_off.get("disabled"))
            m_net.assert_not_called()

            # Status exposes news config fields cleanly
            st = api.get_alphai_status()
            self.assertFalse(st["news_enabled"])
            self.assertEqual(st["news_min_relevance"], 5)
            self.assertEqual(st["news_local_cutoff"], 7)
            self.assertEqual(st["news_refresh"], "tier")

            # Verify Bottle route exists on /api/alphai/news
            bottle_app = make_app(api, ROOT / "web")
            routes = [r.rule for r in bottle_app.routes]
            self.assertIn("/api/alphai/news", routes)

    def test_mcp_ready_zero_gui_imports_and_cache_buster_v25_parity(self):
        tree = ast.parse((ROOT / "app" / "alphai.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotIn(alias.name.split(".")[0], ("webview", "bottle"))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotIn(node.module.split(".")[0], ("webview", "bottle"))

        idx = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        tape = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        self.assertIn("app.css?v=28", idx)
        self.assertIn("util.js?v=28", idx)
        self.assertIn("app.css?v=28", tape)
        self.assertIn("util.js?v=28", tape)
        self.assertIn('id="subtab-ai-news"', idx)
        self.assertIn('id="ai-news-view"', idx)

        news_js = (ROOT / "web" / "js" / "news.js").read_text(encoding="utf-8")
        self.assertNotIn("inspectCustomSymbol", news_js)
        self.assertNotIn("radar-empty-card", news_js)
        self.assertIn("News.selectCustomSymbol(tk)", news_js)
        self.assertIn('const cursorToUse = append ? (News.aiNewsNextCursor || "") : "";', news_js)

    def test_empty_event_dict_and_non_finite_floats_handled_cleanly(self):
        from app.alphai import _parse_float, _parse_news_article
        from app.config import _clamp_int

        art = _parse_news_article(
            {"original": {"uid": "u1", "title": "Headline"}, "event": {}, "enrichment": {"relevance_score": 8}},
            target_ticker="NVDA",
        )
        self.assertIsNotNone(art)
        self.assertEqual(art["category"], "")
        self.assertIsNone(_parse_float("inf"))
        self.assertIsNone(_parse_float("-inf"))
        self.assertEqual(_clamp_int("inf", 5, 1, 10), 5)


if __name__ == "__main__":
    unittest.main()
