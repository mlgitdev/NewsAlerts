"""Unit tests for Issue #170: Opt-in AlphAI SEC Form 4 Insider Trading Tracker.

Covers @makeev's exact API contract:
- BamSEC Ownership classification of amended Form 3/A, 4/A, 5/A filings
- GET /api/news/insider/?symbol=<SYM>&min_relevance=1&page_size=20 with filing=null
- 18-digit dashless string accession extraction from original.url and 1-to-many grouping
  (e.g. META 0000950103-26-016962 having direct sale score 4 + indirect sale score 3)
- Preserving ALL unmatched BamSEC Ownership rows (option exercises M, grants A, 3/5/13D/144)
- GET /api/symbols/<SYM>/insider-trades/?page_size=200 across all plans + news_uid <-> original.uid join
- Strict ticker validation, zero-call disabled gate, cache/quota/429 safety, config whitelisting
- Bottle HTTP routes (/api/bamsec/alphai_insider, /api/alphai/insider_trades) & UI/cache-buster parity
"""
from __future__ import annotations

import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from app import alphai, bamsec, config as cfg_mod, server as srv_mod
from app.api import Api

# Split low-entropy synthetic fixture so secret scanners never flag it
_SYNTH_KEY = "test-insider-" + "0000" + "-8888"


def _mock_resp(status: int = 200, payload: dict | None = None, headers: dict | None = None):
    r = MagicMock()
    r.status_code = status
    r.headers = headers or {
        "X-RateLimit-Limit": "100",
        "X-RateLimit-Remaining": "99",
        "X-RateLimit-Reset": "1893456000",
    }
    if payload is not None:
        r.json.return_value = payload
        r.text = json.dumps(payload)
    else:
        r.json.side_effect = ValueError("No JSON body")
        r.text = ""
    return r


def _wsgi_get(app, path: str, query: str = ""):
    status_box = {}

    def start_response(status, headers, exc_info=None):
        status_box["status"] = status
        status_box["headers"] = headers

    env = {
        "REQUEST_METHOD": "GET",
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "SERVER_NAME": "127.0.0.1",
        "SERVER_PORT": "49281",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "http",
        "wsgi.input": io.BytesIO(b""),
        "wsgi.errors": io.StringIO(),
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
    }
    chunks = list(app(env, start_response))
    body = b"".join(chunks).decode("utf-8")
    return int(status_box["status"].split()[0]), json.loads(body)


class TestBamsecOwnershipForms(unittest.TestCase):
    def test_amended_form_3_4_5_classify_as_ownership(self):
        for form in ("3", "3/A", "4", "4/A", "5", "5/A", "SC 13D", "SC 13D/A", "SC 13G", "SC 13G/A", "144"):
            self.assertEqual(bamsec.form_group(form), "ownership", f"Expected {form} in ownership group")


class TestAccessionDigitsAndOverlay(unittest.TestCase):
    def test_extract_accession_digits_preserves_18_digit_string(self):
        # Exact META filing referenced by @makeev in Issue #170
        sec_url = "https://www.sec.gov/Archives/edgar/data/1564475/000095010326016962/0000950103-26-016962-index.htm"
        res = alphai.extract_accession_digits(sec_url)
        self.assertIsInstance(res, str)
        self.assertEqual(res, "000095010326016962")
        self.assertEqual(len(res), 18)

        # Leading zeros preserved for dashed, dashless, and BamSEC URL formats
        self.assertEqual(alphai.extract_accession_digits("0000950103-26-016962"), "000095010326016962")
        self.assertEqual(alphai.extract_accession_digits("https://www.bamsec.com/filing/95010326016962"), "000095010326016962")
        self.assertEqual(
            alphai.extract_accession_digits("https://www.sec.gov/Archives/edgar/data/1564475/000095010326016962/xslF345X05/form4.xml"),
            "000095010326016962",
        )
        self.assertIsNone(alphai.extract_accession_digits("https://example.com/no-accession"))
        self.assertIsNone(alphai.extract_accession_digits(None))

    def test_one_to_many_accession_grouping_and_unmatched_rows_preserved(self):
        bamsec_payload = {
            "ticker": "META",
            "company": "Meta Platforms, Inc.",
            "bamsec_url": "https://www.bamsec.com/companies/1326801",
            "categories": {
                "Ownership": [
                    {
                        "category": "Ownership",
                        "form": "4",
                        "group": "ownership",
                        "title": "Statement of Changes in Beneficial Ownership",
                        "date": "04/12/26",
                        "url": "https://www.bamsec.com/filing/95010326016962",
                        "accession": "0000950103-26-016962",
                        "offering_related": False,
                        "offering_reason": "",
                    },
                    {
                        "category": "Ownership",
                        "form": "4",
                        "group": "ownership",
                        "title": "Option Exercise (Code M) - Unmatched by AlphAI",
                        "date": "04/10/26",
                        "url": "https://www.bamsec.com/filing/95010326010001",
                        "accession": "0000950103-26-010001",
                        "offering_related": False,
                        "offering_reason": "",
                    },
                    {
                        "category": "Ownership",
                        "form": "SC 13G",
                        "group": "ownership",
                        "title": "Passive Institutional Stake",
                        "date": "02/14/26",
                        "url": "https://www.bamsec.com/filing/110465926000055",
                        "accession": "0001104659-26-000055",
                        "offering_related": False,
                        "offering_reason": "",
                    },
                ],
            },
            "all_filings": [
                {
                    "category": "Ownership",
                    "form": "4",
                    "group": "ownership",
                    "title": "Statement of Changes in Beneficial Ownership",
                    "date": "04/12/26",
                    "url": "https://www.bamsec.com/filing/95010326016962",
                    "accession": "0000950103-26-016962",
                    "offering_related": False,
                    "offering_reason": "",
                },
                {
                    "category": "Ownership",
                    "form": "4",
                    "group": "ownership",
                    "title": "Option Exercise (Code M) - Unmatched by AlphAI",
                    "date": "04/10/26",
                    "url": "https://www.bamsec.com/filing/95010326010001",
                    "accession": "0000950103-26-010001",
                    "offering_related": False,
                    "offering_reason": "",
                },
                {
                    "category": "Ownership",
                    "form": "SC 13G",
                    "group": "ownership",
                    "title": "Passive Institutional Stake",
                    "date": "02/14/26",
                    "url": "https://www.bamsec.com/filing/110465926000055",
                    "accession": "0001104659-26-000055",
                    "offering_related": False,
                    "offering_reason": "",
                },
            ],
            "total": 3,
        }

        insider_payload = {
            "ok": True,
            "ticker": "META",
            "events_by_accession": {
                "000095010326016962": [
                    {
                        "uid": "uid-direct-4",
                        "accession_digits": "000095010326016962",
                        "insider_name": "Jane Exec",
                        "is_officer": True,
                        "is_director": False,
                        "is_ten_percent_owner": False,
                        "officer_title": "CFO",
                        "transaction_code": "S",
                        "total_value_usd": 4500000.0,
                        "relevance_score": 4,
                        "ownership_type": "direct",
                    },
                    {
                        "uid": "uid-indirect-3",
                        "accession_digits": "000095010326016962",
                        "insider_name": "Jane Exec",
                        "is_officer": True,
                        "is_director": False,
                        "is_ten_percent_owner": False,
                        "officer_title": "CFO",
                        "transaction_code": "S",
                        "total_value_usd": 1200000.0,
                        "relevance_score": 3,
                        "ownership_type": "indirect",
                    },
                ]
            },
        }

        merged = alphai.apply_alphai_insider_overlay(bamsec_payload, insider_payload)
        # All 3 rows remain visible (unmatched Form 4 option exercise & SC 13G preserved)
        self.assertEqual(len(merged["all_filings"]), 3)
        self.assertEqual(len(merged["categories"]["Ownership"]), 3)

        row0 = merged["all_filings"][0]
        self.assertTrue(row0["alphai_insider_enriched"])
        self.assertEqual(len(row0["alphai_insider_events"]), 2)
        self.assertEqual([e["relevance_score"] for e in row0["alphai_insider_events"]], [4, 3])
        self.assertEqual(row0["alphai_insider_top_score"], 4)
        self.assertAlmostEqual(row0["alphai_insider_total_value_usd"], 5700000.0)

        # Unmatched rows untouched
        self.assertFalse(merged["all_filings"][1].get("alphai_insider_enriched", False))
        self.assertFalse(merged["all_filings"][2].get("alphai_insider_enriched", False))


class TestAlphAIInsiderService(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.app_dir = Path(self._tmp.name)
        self.clock = [1760000000.0]
        self.svc = alphai.AlphAIService(
            app_dir=self.app_dir,
            api_key_override=_SYNTH_KEY,
            now_fn=lambda: self.clock[0],
        )

    def tearDown(self):
        self._tmp.cleanup()

    @patch("app.alphai.requests.get")
    def test_get_insider_news_uses_min_relevance_1_and_handles_null_filing(self, mock_get):
        payload = {
            "results": [
                {
                    "original": {
                        "uid": "ins-uid-direct",
                        "title": "META CFO Direct Sale $4.5M",
                        "url": "https://www.sec.gov/Archives/edgar/data/1564475/000095010326016962/0000950103-26-016962-index.htm",
                        "published_at": "2026-04-12T20:15:00Z",
                    },
                    "filing": None,
                    "insider": {
                        "insider_name": "Susan Li",
                        "is_director": False,
                        "is_officer": True,
                        "is_ten_percent_owner": False,
                        "officer_title": "Chief Financial Officer",
                        "transaction_code": "S",
                        "total_value_usd": 4500000.0,
                        "shares": 7500,
                        "price_per_share": 600.0,
                        "ownership_type": "direct",
                    },
                    "enrichment": {"relevance_score": 4},
                },
                {
                    "original": {
                        "uid": "ins-uid-indirect",
                        "title": "META CFO Indirect Sale $1.2M",
                        "url": "https://www.sec.gov/Archives/edgar/data/1564475/000095010326016962/0000950103-26-016962-index.htm",
                        "published_at": "2026-04-12T20:15:00Z",
                    },
                    "filing": None,
                    "insider": {
                        "insider_name": "Susan Li",
                        "is_director": False,
                        "is_officer": True,
                        "is_ten_percent_owner": False,
                        "officer_title": "Chief Financial Officer",
                        "transaction_code": "S",
                        "total_value_usd": 1200000.0,
                        "shares": 2000,
                        "price_per_share": 600.0,
                        "ownership_type": "indirect",
                    },
                    "enrichment": {"relevance_score": 3},
                },
            ]
        }
        mock_get.return_value = _mock_resp(200, payload)

        res = self.svc.get_insider_news("NASDAQ:META")
        self.assertTrue(res["ok"])
        self.assertEqual(res["ticker"], "META")
        self.assertEqual(res["event_count"], 2)
        self.assertIn("000095010326016962", res["events_by_accession"])
        grouped = res["events_by_accession"]["000095010326016962"]
        self.assertEqual(len(grouped), 2)
        self.assertEqual([e["relevance_score"] for e in grouped], [4, 3])
        self.assertEqual(res["scores_by_uid"]["ins-uid-direct"]["relevance_score"], 4)
        self.assertEqual(res["scores_by_uid"]["ins-uid-indirect"]["relevance_score"], 3)

        # Verify exact query contract requested by @makeev
        call_url = mock_get.call_args.args[0]
        call_params = mock_get.call_args.kwargs["params"]
        self.assertEqual(call_url, "https://api.alphai.io/api/news/insider/")
        self.assertEqual(call_params["symbol"], "META")
        self.assertEqual(call_params["min_relevance"], 1)
        self.assertEqual(call_params["page_size"], 20)
        self.assertFalse(mock_get.call_args.kwargs["allow_redirects"])

        # Second call hits cache with 0 extra network requests
        res2 = self.svc.get_insider_news("META")
        self.assertTrue(res2["cached"])
        self.assertEqual(mock_get.call_count, 1)

    @patch("app.alphai.requests.get")
    def test_get_symbol_insider_trades_joins_cached_news_uid_and_uses_page_size_200(self, mock_get):
        # 1. Seed scored insider news cache first
        news_payload = {
            "results": [
                {
                    "original": {
                        "uid": "uid-buy-9",
                        "title": "META Director Open Market Purchase $2.4M",
                        "url": "https://www.sec.gov/Archives/edgar/data/1564475/000095010326019999/0000950103-26-019999-index.htm",
                        "published_at": "2026-04-14T21:00:00Z",
                    },
                    "filing": None,
                    "insider": {
                        "insider_name": "Alex Board",
                        "is_director": True,
                        "is_officer": False,
                        "is_ten_percent_owner": False,
                        "transaction_code": "P",
                        "total_value_usd": 2400000.0,
                    },
                    "enrichment": {"relevance_score": 9},
                }
            ]
        }
        trades_payload = {
            "results": [
                {
                    "news_uid": "uid-buy-9",
                    "insider_name": "Alex Board",
                    "is_director": True,
                    "is_officer": False,
                    "is_ten_percent_owner": False,
                    "transaction_code": "P",
                    "shares": 4000,
                    "price_per_share": 600.0,
                    "total_value_usd": 2400000.0,
                    "transaction_date": "2026-04-14",
                    "filed_at": "2026-04-14T21:00:00Z",
                    "url": "https://www.sec.gov/Archives/edgar/data/1564475/000095010326019999/0000950103-26-019999-index.htm",
                },
                {
                    "news_uid": None,
                    "insider_name": "Pat Issuer",
                    "is_director": False,
                    "is_officer": True,
                    "officer_title": "VP Engineering",
                    "is_ten_percent_owner": False,
                    "transaction_code": "D",
                    "shares": 1000,
                    "price_per_share": 595.0,
                    "total_value_usd": 595000.0,
                    "transaction_date": "2026-03-01",
                    "filed_at": "2026-03-02T22:00:00Z",
                    "url": "javascript:alert(1)",
                },
            ],
            "next_cursor": "cur-page-2",
        }
        mock_get.side_effect = [_mock_resp(200, news_payload), _mock_resp(200, trades_payload)]

        self.svc.get_insider_news("META")
        tr = self.svc.get_symbol_insider_trades("META")

        self.assertTrue(tr["ok"])
        self.assertEqual(tr["ticker"], "META")
        self.assertEqual(tr["next_cursor"], "cur-page-2")
        self.assertEqual(len(tr["results"]), 2)
        # First row joined relevance_score=9 from cached news_uid with 0 extra calls
        self.assertEqual(tr["results"][0]["relevance_score"], 9)
        self.assertTrue(tr["results"][0]["score_joined"])
        self.assertEqual(tr["results"][0]["transaction_code"], "P")
        # Second row sanitizes malicious javascript: URL and keeps disposition D
        self.assertEqual(tr["results"][1]["url"], "")
        self.assertEqual(tr["results"][1]["transaction_code"], "D")
        self.assertIsNone(tr["results"][1]["relevance_score"])
        # Summary counts
        self.assertEqual(tr["summary"]["buy_count"], 1)
        self.assertEqual(tr["summary"]["disposition_count"], 1)
        self.assertEqual(tr["summary"]["scored_count"], 1)

        # Verify exact endpoint and page_size=200
        trades_call = mock_get.call_args_list[1]
        self.assertEqual(trades_call.args[0], "https://api.alphai.io/api/symbols/META/insider-trades/")
        self.assertEqual(trades_call.kwargs["params"]["page_size"], 200)
        self.assertFalse(trades_call.kwargs["allow_redirects"])

    @patch("app.alphai.requests.get")
    def test_get_symbol_insider_trades_parses_live_openapi_events_schema(self, mock_get):
        """Regression test for AlphAI OpenAPI TickerInsiderTrades schema (`events[]`, `insider_title`, `avg_price_usd`, `ownership_form`)."""
        live_payload = {
            "ticker": "META",
            "coverage_start": "2024-01-01",
            "summary": None,
            "events": [
                {
                    "side": "sell",
                    "transaction_code": "S",
                    "ownership_form": "D",
                    "shares": "837",
                    "avg_price_usd": "725.50",
                    "total_value_usd": "607243.50",
                    "tranche_count": 3,
                    "is_10b5_1": True,
                    "late_filing": False,
                    "insider_name": "Olivan Javier",
                    "insider_title": "Chief Operating Officer",
                    "is_officer": True,
                    "is_director": False,
                    "is_ten_percent_owner": False,
                    "transaction_date": "2026-12-21",
                    "filed_at": "2026-12-21T21:10:00Z",
                    "news_uid": "uid-live-olivan",
                    "news_title": "META COO Sale $607K",
                    "news_published": "2026-12-21T21:10:00Z",
                    "has_article": True,
                    "duplicate_of": None,
                }
            ],
            "next_cursor": "cur-live-2",
        }
        mock_get.return_value = _mock_resp(200, live_payload)
        tr = self.svc.get_symbol_insider_trades("META")
        self.assertTrue(tr["ok"])
        self.assertFalse(tr["empty"])
        self.assertEqual(len(tr["results"]), 1)
        row = tr["results"][0]
        self.assertEqual(row["insider_name"], "Olivan Javier")
        self.assertEqual(row["officer_title"], "Chief Operating Officer")
        self.assertEqual(row["ownership_type"], "direct")
        self.assertAlmostEqual(row["price_per_share"], 725.50)
        self.assertAlmostEqual(row["total_value_usd"], 607243.50)
        self.assertEqual(row["news_title"], "META COO Sale $607K")
        self.assertEqual(tr["summary"]["sell_count"], 1)

    @patch("app.alphai.requests.get")
    def test_invalid_ticker_rejected_before_url_interpolation(self, mock_get):
        res = self.svc.get_symbol_insider_trades("../../admin")
        self.assertFalse(res["ok"])
        self.assertEqual(res["error_kind"], "invalid_ticker")
        mock_get.assert_not_called()

    @patch("app.alphai.requests.get")
    def test_429_and_redirect_not_cached(self, mock_get):
        mock_get.return_value = _mock_resp(302, None, headers={"Location": "https://evil.example"})
        res = self.svc.get_insider_news("META")
        self.assertFalse(res["ok"])
        self.assertEqual(res["error_kind"], "redirect_blocked")
        self.assertEqual(len(self.svc._insider_news_cache), 0)

        mock_get.return_value = _mock_resp(
            429,
            {"retry_after": 30},
            headers={"Retry-After": "30", "X-RateLimit-Remaining": "50"},
        )
        res429 = self.svc.get_symbol_insider_trades("META")
        self.assertFalse(res429["ok"])
        self.assertTrue(res429.get("rate_limited"))
        self.assertEqual(len(self.svc._insider_trades_cache), 0)

    def test_set_api_key_clears_insider_caches(self):
        self.svc._insider_news_cache["META"] = (self.clock[0], 3600.0, {"ok": True})
        self.svc._insider_trades_cache["META"] = (self.clock[0], 3600.0, {"ok": True})
        self.svc.set_api_key("")
        self.assertEqual(len(self.svc._insider_news_cache), 0)
        self.assertEqual(len(self.svc._insider_trades_cache), 0)


class TestConfigAndApiGating(unittest.TestCase):
    def test_config_defaults_opt_in_and_strict_whitelisting(self):
        d = cfg_mod.get_default_config()["news"]
        self.assertFalse(d["alphai_insider_enabled"])
        self.assertEqual(d["alphai_insider_mode"], "manual")
        self.assertEqual(d["alphai_insider_cache_hours"], 6)

        merged = cfg_mod._merge(
            cfg_mod.DEFAULT_CONFIG,
            {
                "news": {
                    "alphai_insider_enabled": "yes",
                    "alphai_insider_mode": "INVALID_MODE",
                    "alphai_insider_cache_hours": 9999,
                }
            },
        )
        self.assertTrue(merged["news"]["alphai_insider_enabled"])
        self.assertEqual(merged["news"]["alphai_insider_mode"], "manual")
        self.assertEqual(merged["news"]["alphai_insider_cache_hours"], 24)

        merged_low = cfg_mod._merge(
            cfg_mod.DEFAULT_CONFIG,
            {"news": {"alphai_insider_cache_hours": -5}},
        )
        self.assertEqual(merged_low["news"]["alphai_insider_cache_hours"], 1)

    @patch("app.alphai.requests.get")
    def test_routes_disabled_by_default_spend_zero_calls(self, mock_get):
        with tempfile.TemporaryDirectory() as td:
            dummy_app = MagicMock()
            cfg = copy.deepcopy(cfg_mod.DEFAULT_CONFIG)
            dummy_app.cfg.get.return_value = cfg
            dummy_app.alphai = alphai.AlphAIService(app_dir=Path(td), api_key_override=_SYNTH_KEY)
            dummy_app.bus = MagicMock()
            api = Api(dummy_app)
            bottle_app = srv_mod.make_app(api, Path("web"))

            code1, body1 = _wsgi_get(bottle_app, "/api/bamsec/alphai_insider", "ticker=META")
            self.assertEqual(code1, 200)
            self.assertTrue(body1.get("disabled"))

            code2, body2 = _wsgi_get(bottle_app, "/api/alphai/insider_trades", "ticker=META")
            self.assertEqual(code2, 200)
            self.assertTrue(body2.get("disabled"))

            mock_get.assert_not_called()

            # Enable opt-in flag and verify route reaches AlphAI
            cfg["news"]["alphai_insider_enabled"] = True
            mock_get.return_value = _mock_resp(200, {"results": []})
            code3, body3 = _wsgi_get(bottle_app, "/api/alphai/insider_trades", "ticker=META&page_size=200")
            self.assertEqual(code3, 200)
            self.assertTrue(body3["ok"])
            self.assertEqual(mock_get.call_count, 1)


class TestFrontendAndCacheBusterParity(unittest.TestCase):
    def test_cache_busters_and_ui_hooks_present(self):
        root = Path(__file__).resolve().parent.parent
        idx = (root / "web" / "index.html").read_text(encoding="utf-8")
        tape = (root / "web" / "tape.html").read_text(encoding="utf-8")
        util_js = (root / "web" / "js" / "util.js").read_text(encoding="utf-8")
        news_js = (root / "web" / "js" / "news.js").read_text(encoding="utf-8")
        settings_js = (root / "web" / "js" / "settings.js").read_text(encoding="utf-8")

        self.assertIn("app.css?v=28", idx)
        self.assertIn("util.js?v=28", idx)
        self.assertIn("app.css?v=28", tape)
        self.assertIn("util.js?v=28", tape)

        self.assertIn("/api/bamsec/alphai_insider", util_js)
        self.assertIn("/api/alphai/insider_trades", util_js)
        self.assertIn("get_bamsec_insider", news_js)
        self.assertIn("get_alphai_insider_trades", news_js)
        self.assertIn("alphai_insider_enabled", settings_js)


if __name__ == "__main__":
    unittest.main()
