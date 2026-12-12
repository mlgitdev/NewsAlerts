"""Unit tests for Screener ticker news flame indicator and live Benzinga/timeframe re-projection."""
from __future__ import annotations

import re
import time
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from app.api import Api
from app.config import DEFAULT_CONFIG
from app.news import NewsProvider, NewsService
from app.screener import ScreenerWorker

ROOT = Path(__file__).resolve().parent.parent


class _StubNewsProvider(NewsProvider):
    def __init__(self, by_ticker: dict[str, list[dict]]) -> None:
        self.by_ticker = by_ticker

    def headlines(self, ticker: str) -> list[dict]:
        return list(self.by_ticker.get(ticker, []))

    def story(self, story_id: str) -> dict:
        return {}


class _StubConfig:
    def __init__(self, data: dict) -> None:
        self._data = data

    def get(self) -> dict:
        import copy
        return copy.deepcopy(self._data)

    def update(self, new: dict) -> None:
        import copy
        self._data = copy.deepcopy(new)


class TestScreenerNewsFlameBackend(unittest.TestCase):
    def _make_worker(self, by_ticker: dict[str, list[dict]], recency_hours: float = 12, benzinga_only: bool = False):
        import copy
        cfg_data = copy.deepcopy(DEFAULT_CONFIG)
        cfg_data["news"]["recency_hours"] = recency_hours
        cfg_data["news"]["benzinga_only"] = benzinga_only
        cfg = _StubConfig(cfg_data)
        news = NewsService(_StubNewsProvider(by_ticker), ttl=300.0)
        for t in by_ticker:
            news.get(t)
        emitted: list[tuple[str, object]] = []
        worker = ScreenerWorker(
            cfg=cfg,
            client=MagicMock(),
            news=news,
            sounds=MagicMock(),
            emit=lambda ev, payload: emitted.append((ev, payload)),
        )
        worker.last_rows = {
            "screen_id": "s1",
            "session": "regular",
            "seeded": True,
            "rows": [
                {"ticker": t, "symbol": t.split(":")[-1], "news": 0, "news_ts": None, "news_bz": False}
                for t in by_ticker
            ],
        }
        return worker, cfg, emitted

    def test_reproject_news_honors_benzinga_only_and_recency_hours_immediately(self):
        now = time.time()
        worker, cfg, emitted = self._make_worker(
            {
                "NASDAQ:BZHOT": [
                    {"id": "1", "title": "BZ PR", "provider": "benzinga", "published": now - 600},
                ],
                "NASDAQ:TVONLY": [
                    {"id": "2", "title": "Wire PR", "provider": "reuters", "published": now - 600},
                ],
                "NASDAQ:OLD": [
                    {"id": "3", "title": "Old BZ", "provider": "benzinga", "published": now - 5 * 3600},
                ],
            },
            recency_hours=12,
            benzinga_only=False,
        )

        changed = worker.reproject_news()
        self.assertTrue(changed)
        self.assertEqual(len(emitted), 1)
        by_t = {r["ticker"]: r for r in worker.last_rows["rows"]}
        self.assertEqual(by_t["NASDAQ:BZHOT"]["news"], 1)
        self.assertTrue(by_t["NASDAQ:BZHOT"]["news_bz"])
        self.assertEqual(by_t["NASDAQ:TVONLY"]["news"], 1)
        self.assertFalse(by_t["NASDAQ:TVONLY"]["news_bz"])
        self.assertEqual(by_t["NASDAQ:OLD"]["news"], 1)

        # Calling again with identical filter/cache must not emit redundantly
        self.assertFalse(worker.reproject_news())
        self.assertEqual(len(emitted), 1)

        # Enable benzinga_only -> TVONLY loses flame immediately
        cfg._data["news"]["benzinga_only"] = True
        self.assertTrue(worker.reproject_news())
        by_t = {r["ticker"]: r for r in worker.last_rows["rows"]}
        self.assertEqual(by_t["NASDAQ:BZHOT"]["news"], 1)
        self.assertEqual(by_t["NASDAQ:TVONLY"]["news"], 0)
        self.assertIsNone(by_t["NASDAQ:TVONLY"]["news_ts"])
        self.assertEqual(by_t["NASDAQ:OLD"]["news"], 1)

        # Tighten recency_hours to 1h -> OLD (5h ago) loses flame immediately, BZHOT (10m ago) keeps flame
        cfg._data["news"]["recency_hours"] = 1
        self.assertTrue(worker.reproject_news())
        by_t = {r["ticker"]: r for r in worker.last_rows["rows"]}
        self.assertEqual(by_t["NASDAQ:BZHOT"]["news"], 1)
        self.assertEqual(by_t["NASDAQ:OLD"]["news"], 0)
        self.assertIsNone(by_t["NASDAQ:OLD"]["news_ts"])

    def test_save_config_triggers_screener_news_reprojection(self):
        fake_app = MagicMock()
        fake_app.cfg.get.return_value = {
            "tv": {}, "borrow": {}, "alerts": {}, "news": {"recency_hours": 2, "benzinga_only": True}
        }
        api = Api(fake_app)
        api.save_config(fake_app.cfg.get.return_value)
        fake_app.screener.reproject_news.assert_called_once()


class TestScreenerNewsFlameFrontendAndDocs(unittest.TestCase):
    def test_screener_renders_flame_next_to_ticker_and_tape_stays_uncluttered(self):
        scr_js = (ROOT / "web" / "js" / "screener.js").read_text(encoding="utf-8")
        tape_js = (ROOT / "web" / "js" / "tape.js").read_text(encoding="utf-8")
        css = (ROOT / "web" / "css" / "app.css").read_text(encoding="utf-8")

        self.assertIn("sym-news-flame", scr_js)
        self.assertIn("🔥", scr_js)
        # Explicitly Screener-only per #105 decision (never overload Running Tape)
        self.assertNotIn("sym-news-flame", tape_js)
        self.assertIn(".sym-news-flame", css)

    def test_version_3_2_0_html_parity_and_spec_docs(self):
        from app.version import SemVer

        ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertGreaterEqual(SemVer.parse(ver), SemVer.parse("3.2.0"))
        self.assertIn(f"v{ver}", (ROOT / "docs" / "wiki" / "_Footer.md").read_text(encoding="utf-8"))
        spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        self.assertIn("sym-news-flame", spec)

        idx_html = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        tape_html = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        for asset in ("css/app.css", "js/util.js", "js/tape.js"):
            m_idx = re.search(rf"{re.escape(asset)}\?v=(\d+)", idx_html)
            m_tape = re.search(rf"{re.escape(asset)}\?v=(\d+)", tape_html)
            self.assertIsNotNone(m_idx)
            self.assertIsNotNone(m_tape)
            self.assertEqual(m_idx.group(1), m_tape.group(1))


if __name__ == "__main__":
    unittest.main()
