"""Unit tests for Stock Info tab, StockProfileService, foreign origin detection, and /api/stock_info."""
from __future__ import annotations

import json
import unittest
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import MagicMock

ROOT = Path(__file__).resolve().parent.parent


class TestStockProfileService(unittest.TestCase):
    def test_foreign_origin_and_isin_jurisdiction_detection(self):
        from app.profile import is_foreign_origin, isin_jurisdiction

        self.assertFalse(is_foreign_origin("United States", "US0378331005"))
        self.assertTrue(is_foreign_origin("Hong Kong", "KYG1993R1267"))
        self.assertTrue(is_foreign_origin("China", "US01609W1027"))
        self.assertTrue(is_foreign_origin("United States", "KYG1993R1267"))
        self.assertEqual(isin_jurisdiction("KYG1993R1267"), "Cayman Islands")
        self.assertEqual(isin_jurisdiction("US0378331005"), "United States")
        self.assertEqual(isin_jurisdiction(""), "")

    def test_parse_symbol_page_extracts_metadata_and_rejects_unsafe_urls(self):
        from app.profile import parse_symbol_page_html

        sample_html = (
            '{"ast_description":{"children":["CCSC Technology designs interconnect cables &amp; harnesses."]},'
            '"sector":"Electronic Technology","industry":"Electronic Components",'
            '"isin_displayed":"KYG1993R1267","cusip":"G1993R126","ceo":"Kung Lok Chiu",'
            '"web_site_url":"javascript:alert(1)","location":"Hong Kong","founded":"2021",'
            '"source2":{"name":"Nasdaq Stock Market"},"first_bar_time_1d":1705536000}'
        )
        parsed = parse_symbol_page_html(sample_html)
        self.assertEqual(parsed["ceo"], "Kung Lok Chiu")
        self.assertEqual(parsed["location"], "Hong Kong")
        self.assertEqual(parsed["founded"], "2021")
        self.assertEqual(parsed["isin"], "KYG1993R1267")
        self.assertEqual(parsed["cusip"], "G1993R126")
        self.assertEqual(parsed["exchange_name"], "Nasdaq Stock Market")
        self.assertEqual(parsed["website"], "")  # javascript: URL strictly rejected
        self.assertIn("CCSC Technology designs interconnect cables & harnesses.", parsed["summary"])

        safe_html = '{"web_site_url":"https://www.example.com/about"}'
        self.assertEqual(parse_symbol_page_html(safe_html)["website"], "https://www.example.com/about")

    def test_profile_service_merges_scanner_borrow_and_caches_with_graceful_fallback(self):
        from app.profile import StockProfileService

        client = MagicMock()
        client.scan.return_value = [
            {
                "ticker": "NASDAQ:CCTG",
                "name": "CCTG",
                "description": "CCSC Technology International Holdings Limited",
                "logoid": "ccsc",
                "exchange": "NASDAQ",
                "country": "Hong Kong",
                "sector": "Electronic Technology",
                "industry": "Electronic Components",
                "type": "stock",
                "subtype": "common",
                "close": 12.31,
                "change": 145.95,
                "volume": 20430000,
                "market_cap_basic": 9027425,
                "float_shares_outstanding": 654009,
                "total_shares_outstanding_fundamental": 1308018,
                "number_of_employees": 243,
                "price_52_week_high": 112.8,
                "price_52_week_low": 3.4,
                "average_volume_10d_calc": 2192637,
                "average_volume_30d_calc": 804663,
                "beta_1_year": 1.04,
                "currency": "USD",
            }
        ]
        borrow = MagicMock()
        borrow.get_status.return_value = {"status": "hard", "label": "HTB"}
        borrow.get_details.return_value = {"marginable": False, "shortable": True}
        borrow.get_snapshot.return_value = {"bid": 12.25, "bid_size": 300, "ask": 12.35, "ask_size": 200, "vwap": 11.80}

        svc = StockProfileService(client=client, borrow=borrow, fetch_page_fn=lambda ex, sym: "")
        info = svc.get_profile("NASDAQ:CCTG")
        self.assertTrue(info["ok"])
        self.assertEqual(info["symbol"], "CCTG")
        self.assertEqual(info["exchange"], "NASDAQ")
        self.assertEqual(info["country"], "Hong Kong")
        self.assertTrue(info["is_foreign"])
        self.assertAlmostEqual(info["float_pct"], 50.0, places=1)
        self.assertEqual(info["borrow"]["label"], "HTB")
        self.assertEqual(info["snapshot"]["vwap"], 11.80)

        # Second call served from cache without re-scanning
        info2 = svc.get_profile("NASDAQ:CCTG")
        self.assertEqual(info2["country"], "Hong Kong")
        self.assertEqual(client.scan.call_count, 1)


class TestStockInfoRouteAndFrontendContracts(unittest.TestCase):
    def test_server_exposes_get_api_stock_info(self):
        from app.server import make_app

        api = MagicMock()
        api.get_stock_info.return_value = {"ok": True, "symbol": "CCTG", "country": "Hong Kong", "is_foreign": True}
        wsgi = make_app(api, ROOT / "web")
        status_box = {}

        def start_resp(status, headers, exc_info=None):
            status_box["status"] = status

        env = {
            "REQUEST_METHOD": "GET",
            "PATH_INFO": "/api/stock_info",
            "QUERY_STRING": "ticker=NASDAQ:CCTG&force=0",
            "SERVER_NAME": "127.0.0.1",
            "SERVER_PORT": "8080",
            "wsgi.version": (1, 0),
            "wsgi.url_scheme": "http",
            "wsgi.input": BytesIO(b""),
            "wsgi.errors": StringIO(),
            "wsgi.multithread": False,
            "wsgi.multiprocess": False,
            "wsgi.run_once": False,
        }
        body = b"".join(wsgi(env, start_resp))
        self.assertTrue(status_box["status"].startswith("200"))
        payload = json.loads(body.decode("utf-8"))
        self.assertEqual(payload["country"], "Hong Kong")
        self.assertTrue(payload["is_foreign"])

    def test_frontend_and_spec_contracts_for_stock_info_tab(self):
        idx_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        news_js = (ROOT / "web" / "js" / "news.js").read_text(encoding="utf-8")
        util_js = (ROOT / "web" / "js" / "util.js").read_text(encoding="utf-8")
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")
        spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")

        self.assertIn('id="subtab-info"', idx_html)
        self.assertIn('id="stock-info-view"', idx_html)
        self.assertIn('id="news-split-host"', idx_html)
        self.assertIn('id="news-info-split-bar"', idx_html)
        self.assertIn('id="btn-news-split-toggle"', idx_html)
        self.assertIn("get_stock_info", util_js)
        self.assertIn("renderStockInfo", news_js)
        self.assertIn("toggleSplitView", news_js)
        self.assertIn("initSplitBar", news_js)
        self.assertIn("origin-foreign", css)
        self.assertIn(".news-split-host.is-split", css)
        self.assertIn(".news-info-split-bar", css)
        self.assertIn("/api/stock_info", spec)
        self.assertIn("stock_info_split", spec)
        self.assertIn("profile.py", spec)
        from app.version import SemVer
        ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertGreaterEqual(SemVer.parse(ver), SemVer.parse("3.3.0"))
        self.assertIn(f"v{ver}", (ROOT / "docs" / "wiki" / "_Footer.md").read_text(encoding="utf-8"))

    def test_stock_info_split_config_defaults_and_clamping(self):
        from app.config import DEFAULT_CONFIG, _merge

        self.assertIn("stock_info_split", DEFAULT_CONFIG["news"])
        self.assertFalse(DEFAULT_CONFIG["news"]["stock_info_split"])
        self.assertEqual(DEFAULT_CONFIG["news"]["stock_info_split_pct"], 55)

        merged_low = _merge(DEFAULT_CONFIG, {"news": {"stock_info_split": True, "stock_info_split_pct": 5}})
        self.assertTrue(merged_low["news"]["stock_info_split"])
        self.assertEqual(merged_low["news"]["stock_info_split_pct"], 20)

        merged_high = _merge(DEFAULT_CONFIG, {"news": {"stock_info_split_pct": 99}})
        self.assertEqual(merged_high["news"]["stock_info_split_pct"], 80)

        merged_bad = _merge(DEFAULT_CONFIG, {"news": {"stock_info_split_pct": True}})
        self.assertEqual(merged_bad["news"]["stock_info_split_pct"], 55)


if __name__ == "__main__":
    unittest.main()
