import collections
import json
import logging
import threading
import urllib.parse
import webbrowser

from . import sessions as S
from .borrow import ALPACA_LIVE_API, ALPACA_PAPER_API, alpaca_trading_base
from .news import NewsService
from .sounds import list_sounds
from .version import get_version, get_version_info

log = logging.getLogger(__name__)


class Bus:
    """Thread-safe event journal for reliable UI streaming without COM thread deadlocks."""

    def __init__(self, maxlen: int = 1000) -> None:
        self._lock = threading.Lock()
        self._seq = 0
        self._events: collections.deque = collections.deque(maxlen=maxlen)

    def add(self, w) -> None:
        pass

    def remove(self, w) -> None:
        pass

    def emit(self, event: str, payload) -> None:
        with self._lock:
            self._seq += 1
            self._events.append({
                "id": self._seq,
                "event": event,
                "payload": payload,
            })

    def latest_id(self) -> int:
        with self._lock:
            return self._seq

    def poll(self, after_id: int = 0) -> list[dict]:
        with self._lock:
            if not self._events:
                return []
            if after_id <= 0:
                return list(self._events)
            return [e for e in self._events if e["id"] > after_id]


class Api:
    # Attributes prefixed with "_" are not exposed to JS by pywebview.
    def __init__(self, app) -> None:
        self._app = app
        self._focused = True

    # ----------------------------------------------------------------- state
    def get_state(self):
        a = self._app
        kid = a.borrow.key_id
        tv_auth = a.client.get_auth_status() if hasattr(a.client, "get_auth_status") else {}
        from .config import APP_DIR, find_secrets_file
        sec_file = find_secrets_file()
        return {
            "version": get_version(),
            "semver": get_version_info(),
            "config": a.cfg.get(),
            "sounds": list_sounds(),
            "status": a.screener.status_payload(),
            "screener": a.screener.last_rows,
            "tape": a.tape.snapshot(),
            "tape_popped": a.tape_window is not None,
            "last_event_id": a.bus.latest_id(),
            "alpaca_active": bool(kid and a.borrow.secret_key),
            "alpaca_key_masked": (kid[:6] + "..." + kid[-4:]) if kid else "",
            "tv_connected": tv_auth.get("connected", False),
            "tv_username": tv_auth.get("username", ""),
            "tv_pro_plan": tv_auth.get("pro_plan", ""),
            "tv_error": tv_auth.get("error", ""),
            "news_status": (
                a.news.status()
                if hasattr(a.news, "status")
                else {"ok": None, "state": "idle", "sources": [], "last_ok": 0.0, "error": ""}
            ),
            "app_dir": str(APP_DIR),
            "secrets_file": str(sec_file) if sec_file else "",
            "has_keys_toml": bool(sec_file and sec_file.is_file()),
            "alphai_status": self.get_alphai_status(),
            "finnhub_status": self.get_finnhub_status(),
        }

    def get_version(self) -> dict:
        """Return Semantic Version metadata to frontend callers."""
        return get_version_info()

    # ------------------------------------------------- updates & what's new
    def _updates_service(self):
        svc = getattr(self._app, "updates", None)
        if svc is None:
            from .updates import UpdateService
            svc = UpdateService()
            self._app.updates = svc
        return svc

    def get_whats_new(self) -> dict:
        c = self._app.cfg.get()
        last_seen = c.get("ui", {}).get("last_seen_version", "")
        return self._updates_service().get_whats_new(get_version(), last_seen)

    def mark_whats_new_seen(self, version: str = "") -> dict:
        ver = str(version or get_version()).strip().lstrip("vV") or get_version()
        cfg = self._app.cfg.get()
        cfg.setdefault("ui", {})["last_seen_version"] = ver
        self._app.cfg.update(cfg)
        self._app.bus.emit("config", cfg)
        return {"ok": True, "last_seen_version": ver}

    def check_update(self, force: bool = False) -> dict:
        c = self._app.cfg.get()
        skipped = c.get("updates", {}).get("skipped_version", "")
        return self._updates_service().check_for_update(get_version(), skipped_version=skipped, force=bool(force))

    def skip_update_version(self, version: str = "") -> dict:
        ver = str(version or "").strip().lstrip("vV")
        cfg = self._app.cfg.get()
        cfg.setdefault("updates", {"check_on_startup": True, "skipped_version": ""})["skipped_version"] = ver
        self._app.cfg.update(cfg)
        self._app.bus.emit("config", cfg)
        return {"ok": True, "skipped_version": ver}

    def poll_events(self, after_id: int = 0):
        return self._app.bus.poll(int(after_id))

    def save_config(self, cfg: dict):
        a = self._app
        a.cfg.update(cfg)
        c = a.cfg.get()
        tv = c.get("tv", {})
        a.client.set_cookies(tv.get("sessionid", ""), tv.get("sessionid_sign", ""))
        bc = c.get("borrow", {})
        a.borrow.update_credentials(bc.get("alpaca_key_id", ""), bc.get("alpaca_secret_key", ""), bc.get("mode", "auto"))
        if hasattr(a, "alp_news"):
            a.alp_news.update_credentials(a.borrow.key_id, a.borrow.secret_key)
        ac = c.get("alerts", {})
        is_paused = bool(ac.get("mute", False))
        a.telegram.update(
            bot_token=ac.get("telegram_bot_token", ""),
            chat_id=ac.get("telegram_chat_id", ""),
            enabled=bool(ac.get("telegram_enabled", True)),
            paused=False
        )
        a.sounds.muted = is_paused
        a.sounds.suppressed = bool(self._focused) and bool(ac.get("quiet_when_focused", False))
        if "volume" in ac:
            a.sounds.set_volume(int(ac["volume"]))
        if hasattr(a, "power") and a.power is not None:
            a.power.apply_config(c)
        if hasattr(a, "screener") and hasattr(a.screener, "reproject_news"):
            a.screener.reproject_news()
        a.screener.poke()
        a.bus.emit("config", c)
        return True

    def set_volume(self, volume: int):
        a = self._app
        vol = max(0, min(100, int(volume)))
        a.sounds.set_volume(vol)
        cfg = a.cfg.get()
        cfg.setdefault("alerts", {})["volume"] = vol
        a.cfg.update(cfg)
        a.bus.emit("config", cfg)
        return {"ok": True, "volume": vol}

    def send_telegram_test(self, bot_token: str = "", chat_id: str = ""):
        ok, msg = self._app.telegram.send_test_message(bot_token=bot_token, chat_id=chat_id)
        return {"ok": ok, "message": msg}

    def test_alpaca(self, key_id: str = "", secret_key: str = ""):
        a = self._app
        kid = (key_id or "").strip() or a.borrow.key_id
        sec = (secret_key or "").strip() or a.borrow.secret_key
        if not (kid and sec):
            return {"ok": False, "message": "No Alpaca keys found in secrets/keys.toml or settings."}
        try:
            import requests
            headers = {"APCA-API-KEY-ID": kid, "APCA-API-SECRET-KEY": sec}
            base = alpaca_trading_base(kid)
            r = requests.get(f"{base}/v2/account", headers=headers, timeout=6)
            if r.status_code in (401, 403):
                alt_base = ALPACA_LIVE_API if base == ALPACA_PAPER_API else ALPACA_PAPER_API
                r = requests.get(f"{alt_base}/v2/account", headers=headers, timeout=6)
            if r.status_code == 200:
                acc = r.json()
                bp = acc.get("buying_power", "0")
                status = acc.get("status", "ACTIVE")
                return {
                    "ok": True,
                    "message": f"Connected! Account {status} · Buying Power: ${float(bp):,.2f}",
                    "account_id": acc.get("id"),
                }
            return {"ok": False, "message": f"Alpaca error {r.status_code}: {r.text}"}
        except Exception as e:
            return {"ok": False, "message": str(e)}

    def set_focused(self, focused: bool):
        a = self._app
        self._focused = bool(focused)
        a.sounds.suppressed = self._focused and bool(a.cfg["alerts"]["quiet_when_focused"])
        return True

    # ------------------------------------------------------------------ news
    def get_news(self, ticker: str, force: bool = False):
        a = self._app
        c = a.cfg.get()
        items = a.news.get(ticker, force=force)
        if hasattr(a, "screener") and hasattr(a.screener, "reproject_news"):
            a.screener.reproject_news(ticker=ticker)
        return {
            "ticker": ticker,
            "items": NewsService.recent(items, c["news"]["recency_hours"], c["news"]["benzinga_only"]),
            "total": len(items),
            "status": (
                a.news.status()
                if hasattr(a.news, "status")
                else {"ok": None, "state": "idle", "sources": [], "last_ok": 0.0, "error": ""}
            ),
        }

    def get_story(self, story_id: str):
        return self._app.news.story(story_id)

    def get_bamsec(self, ticker: str, force: bool = False):
        raw_cfg = None
        if hasattr(self._app, "cfg") and hasattr(self._app.cfg, "get"):
            cand = self._app.cfg.get()
            if isinstance(cand, dict):
                raw_cfg = cand
        if raw_cfg is None:
            cand = getattr(self._app, "config", None)
            raw_cfg = cand if isinstance(cand, dict) else {}
        cfg = raw_cfg.get("news", {})
        if not cfg.get("bamsec_enabled", True):
            return {"ticker": ticker, "company": ticker, "bamsec_url": "", "categories": {}, "all_filings": [], "total": 0, "disabled": True}
        if hasattr(self._app, "bamsec"):
            return self._app.bamsec.get_filings(ticker, force=force)
        return {"ticker": ticker, "company": ticker, "bamsec_url": "", "categories": {}, "all_filings": [], "total": 0, "error": "BamSEC not available"}

    # -------------------------------------------------------- alphai overlay
    def _alphai_service(self):
        svc = getattr(self._app, "alphai", None)
        if svc is None:
            from .alphai import AlphAIService
            from .config import APP_DIR
            svc = AlphAIService(app_dir=APP_DIR)
            self._app.alphai = svc
        return svc

    def _earnings_service(self):
        svc = getattr(self._app, "earnings", None)
        if svc is None:
            from .config import APP_DIR
            from .earnings import EarningsService
            svc = EarningsService(app_dir=APP_DIR)
            self._app.earnings = svc
        return svc

    def _finnhub_service(self):
        svc = getattr(self._app, "finnhub", None)
        if svc is None:
            from .config import APP_DIR
            from .finnhub import FinnhubService
            svc = FinnhubService(app_dir=APP_DIR)
            self._app.finnhub = svc
        return svc

    def get_finnhub_status(self) -> dict:
        ncfg = self._news_cfg()
        st = self._finnhub_service().get_status()
        st["enabled"] = bool(ncfg.get("finnhub_enabled", False))
        st["earnings_enabled"] = bool(ncfg.get("finnhub_earnings_enabled", True))
        st["news_enabled"] = bool(ncfg.get("finnhub_news_enabled", False))
        return st

    def save_finnhub_key(self, api_key: str = "") -> dict:
        st = self._finnhub_service().set_api_key(api_key)
        full = self.get_finnhub_status()
        full.update({k: v for k, v in st.items() if k not in ("enabled", "earnings_enabled", "news_enabled")})
        if hasattr(self._app, "bus") and self._app.bus is not None:
            self._app.bus.emit("finnhub_status", full)
        return full

    def test_finnhub(self, api_key: str = "") -> dict:
        res = self._finnhub_service().validate_key(api_key=api_key)
        st = self.get_finnhub_status()
        if hasattr(self._app, "bus") and self._app.bus is not None:
            self._app.bus.emit("finnhub_status", st)
        if isinstance(res, dict):
            res["status"] = st
        return res

    def get_earnings_alphai(self, ticker: str, force: bool = False) -> dict:
        ncfg = self._news_cfg()
        if ncfg.get("earnings_enabled", True) is False or not ncfg.get("alphai_earnings_enabled", False):
            return {
                "ok": True,
                "disabled": True,
                "ticker": ticker,
                "status": self.get_alphai_status(),
            }
        cap = max(0, self._safe_int(ncfg.get("alphai_daily_cap"), 0))
        res = self._alphai_service().get_earnings_analysis(
            ticker,
            force=bool(force),
            cache_sec=120,
            daily_cap_override=cap if cap > 0 else None,
        )
        if hasattr(self._app, "bus") and self._app.bus is not None and isinstance(res, dict) and res.get("status"):
            self._app.bus.emit("alphai_status", self.get_alphai_status())
        return res

    def get_earnings(self, ticker: str, force: bool = False) -> dict:
        ncfg = self._news_cfg()
        if ncfg.get("earnings_enabled", True) is False:
            return {"ok": False, "disabled": True, "ticker": ticker}
        hours = max(1, min(168, self._safe_int(ncfg.get("recency_hours"), 12)))
        news_items = None
        news_svc = getattr(self._app, "news", None)
        if news_svc is not None and hasattr(news_svc, "_cache"):
            try:
                bare_q = str(ticker or "").split(":")[-1].strip().upper()
                with news_svc._lock:
                    cached = news_svc._cache.get(ticker)
                    if cached is None and bare_q:
                        for ck, cv in news_svc._cache.items():
                            if str(ck or "").split(":")[-1].strip().upper() == bare_q:
                                cached = cv
                                break
                    if cached and isinstance(cached, tuple) and len(cached) >= 2 and isinstance(cached[1], list):
                        news_items = list(cached[1])
            except Exception:
                news_items = None
        earn_svc = self._earnings_service()
        payload = earn_svc.get_earnings(
            ticker,
            recency_hours=hours,
            news_items=news_items,
            force=bool(force),
        )
        # Optional BYOK Finnhub earnings enrichment (0 calls unless both enabled & key configured)
        if ncfg.get("finnhub_enabled", False) and ncfg.get("finnhub_earnings_enabled", True):
            fh_svc = self._finnhub_service()
            if fh_svc.get_status().get("configured"):
                fh_data = fh_svc.get_earnings_enrichment(ticker, force=bool(force))
                payload = earn_svc.apply_finnhub_enrichment(payload, fh_data, recency_hours=hours)
        payload["finnhub_earnings_enabled"] = bool(ncfg.get("finnhub_enabled", False) and ncfg.get("finnhub_earnings_enabled", True))
        payload["alphai_earnings_enabled"] = bool(ncfg.get("alphai_earnings_enabled", False))
        aemode = str(ncfg.get("alphai_earnings_mode", "manual") or "manual").strip().lower()
        payload["alphai_earnings_mode"] = aemode if aemode in ("manual", "auto") else "manual"
        return payload

    def _news_cfg(self) -> dict:
        raw_cfg = None
        if hasattr(self._app, "cfg") and hasattr(self._app.cfg, "get"):
            cand = self._app.cfg.get()
            if isinstance(cand, dict):
                raw_cfg = cand
        if raw_cfg is None:
            cand = getattr(self._app, "config", None)
            raw_cfg = cand if isinstance(cand, dict) else {}
        news = raw_cfg.get("news", {})
        return news if isinstance(news, dict) else {}

    @staticmethod
    def _safe_int(val, default: int = 0) -> int:
        if val is None or isinstance(val, bool):
            return default
        try:
            return int(round(float(val)))
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _safe_float(val, default: float = 0.0) -> float:
        if val is None or isinstance(val, bool):
            return default
        try:
            f = float(val)
            return f if f == f else default
        except (TypeError, ValueError):
            return default

    def get_alphai_status(self) -> dict:
        ncfg = self._news_cfg()
        cap = max(0, self._safe_int(ncfg.get("alphai_daily_cap"), 0))
        st = self._alphai_service().get_status(daily_cap_override=cap if cap > 0 else None)
        st["enabled"] = bool(ncfg.get("alphai_enabled", False))
        mode = str(ncfg.get("alphai_mode", "manual") or "manual").strip().lower()
        st["mode"] = mode if mode in ("manual", "auto") else "manual"
        st["cache_hours"] = max(1, min(24, self._safe_int(ncfg.get("alphai_cache_hours"), 6)))
        st["daily_cap_setting"] = cap
        st["radar_enabled"] = bool(ncfg.get("alphai_radar_enabled", False))
        rsrc = str(ncfg.get("alphai_radar_source", "screener") or "screener").strip().lower()
        st["radar_source"] = rsrc if rsrc in ("screener", "watchlist", "alphai_watchlist", "market") else "screener"
        rwin = str(ncfg.get("alphai_radar_window", "4h") or "4h").strip().lower()
        st["radar_window"] = rwin if rwin in ("4h", "24h") else "4h"
        rref = str(ncfg.get("alphai_radar_refresh", "tier") or "tier").strip().lower()
        st["radar_refresh"] = rref if rref in ("tier", "manual") else "tier"
        st["radar_min_z"] = max(0.0, min(8.0, self._safe_float(ncfg.get("alphai_radar_min_z"), 0.0)))
        st["news_enabled"] = bool(ncfg.get("alphai_news_enabled", False))
        st["news_min_relevance"] = max(1, min(10, self._safe_int(ncfg.get("alphai_news_min_relevance"), 5)))
        st["news_local_cutoff"] = max(1, min(10, self._safe_int(ncfg.get("alphai_news_local_cutoff"), 7)))
        nref = str(ncfg.get("alphai_news_refresh", "tier") or "tier").strip().lower()
        st["news_refresh"] = nref if nref in ("tier", "manual") else "tier"
        st["earnings_enabled"] = bool(ncfg.get("alphai_earnings_enabled", False))
        aemode = str(ncfg.get("alphai_earnings_mode", "manual") or "manual").strip().lower()
        st["earnings_mode"] = aemode if aemode in ("manual", "auto") else "manual"
        st["insider_enabled"] = bool(ncfg.get("alphai_insider_enabled", False))
        aimode = str(ncfg.get("alphai_insider_mode", "manual") or "manual").strip().lower()
        st["insider_mode"] = aimode if aimode in ("manual", "auto") else "manual"
        st["insider_cache_hours"] = max(1, min(24, self._safe_int(ncfg.get("alphai_insider_cache_hours"), 6)))
        return st

    def save_alphai_key(self, api_key: str = "") -> dict:
        st = self._alphai_service().set_api_key(api_key)
        full = self.get_alphai_status()
        full.update({k: v for k, v in st.items() if k != "enabled"})
        if hasattr(self._app, "bus") and self._app.bus is not None:
            self._app.bus.emit("alphai_status", full)
        return full

    def test_alphai(self, api_key: str = "") -> dict:
        res = self._alphai_service().validate_key(api_key=api_key)
        st = self.get_alphai_status()
        if hasattr(self._app, "bus") and self._app.bus is not None:
            self._app.bus.emit("alphai_status", st)
        if isinstance(res, dict):
            res["status"] = st
        return res

    def get_bamsec_alphai(self, ticker: str, force: bool = False) -> dict:
        ncfg = self._news_cfg()
        if not ncfg.get("bamsec_enabled", True) or not ncfg.get("alphai_enabled", False):
            return {
                "ok": False,
                "disabled": True,
                "ticker": ticker,
                "matches_by_accession": {},
                "status": self.get_alphai_status(),
            }
        cap = max(0, self._safe_int(ncfg.get("alphai_daily_cap"), 0))
        ttl_h = max(1, min(24, self._safe_int(ncfg.get("alphai_cache_hours"), 6)))
        res = self._alphai_service().enrich_ticker(
            ticker,
            force=bool(force),
            cache_hours=ttl_h,
            daily_cap_override=cap if cap > 0 else None,
        )
        if hasattr(self._app, "bus") and self._app.bus is not None and isinstance(res, dict) and res.get("status"):
            self._app.bus.emit("alphai_status", self.get_alphai_status())
        return res

    def get_bamsec_insider(self, ticker: str, force: bool = False) -> dict:
        ncfg = self._news_cfg()
        if not ncfg.get("bamsec_enabled", True) or not ncfg.get("alphai_insider_enabled", False):
            return {
                "ok": False,
                "disabled": True,
                "ticker": ticker,
                "events_by_accession": {},
                "scores_by_uid": {},
                "events": [],
                "event_count": 0,
                "status": self.get_alphai_status(),
            }
        cap = max(0, self._safe_int(ncfg.get("alphai_daily_cap"), 0))
        ttl_h = max(1, min(24, self._safe_int(ncfg.get("alphai_insider_cache_hours"), 6)))
        res = self._alphai_service().get_insider_news(
            ticker,
            force=bool(force),
            cache_hours=ttl_h,
            daily_cap_override=cap if cap > 0 else None,
        )
        if hasattr(self._app, "bus") and self._app.bus is not None and isinstance(res, dict) and res.get("status"):
            self._app.bus.emit("alphai_status", self.get_alphai_status())
        return res

    def get_alphai_insider_trades(
        self,
        ticker: str,
        *,
        page_size: int = 200,
        cursor: str = "",
        force: bool = False,
    ) -> dict:
        ncfg = self._news_cfg()
        if not ncfg.get("alphai_insider_enabled", False):
            return {
                "ok": False,
                "disabled": True,
                "ticker": ticker,
                "results": [],
                "total": 0,
                "next_cursor": None,
                "summary": {},
                "status": self.get_alphai_status(),
            }
        cap = max(0, self._safe_int(ncfg.get("alphai_daily_cap"), 0))
        ttl_h = max(1, min(24, self._safe_int(ncfg.get("alphai_insider_cache_hours"), 6)))
        ps = max(1, min(200, self._safe_int(page_size, 200)))
        res = self._alphai_service().get_symbol_insider_trades(
            ticker,
            page_size=ps,
            cursor=cursor,
            force=bool(force),
            cache_hours=ttl_h,
            daily_cap_override=cap if cap > 0 else None,
        )
        if hasattr(self._app, "bus") and self._app.bus is not None and isinstance(res, dict) and res.get("status"):
            self._app.bus.emit("alphai_status", self.get_alphai_status())
        return res

    def get_alphai_news(
        self,
        *,
        ticker: str = "",
        min_relevance: int | None = None,
        page_size: int | None = None,
        sort: str = "ingested",
        cursor: str = "",
        force: bool = False,
    ) -> dict:
        ncfg = self._news_cfg()
        if not ncfg.get("alphai_news_enabled", False):
            return {
                "ok": False,
                "disabled": True,
                "ticker": ticker,
                "results": [],
                "total": 0,
                "next_cursor": None,
                "status": self.get_alphai_status(),
            }
        cap = max(0, self._safe_int(ncfg.get("alphai_daily_cap"), 0))
        eff_min_rel = (
            max(1, min(10, self._safe_int(min_relevance, 5)))
            if min_relevance is not None
            else max(1, min(10, self._safe_int(ncfg.get("alphai_news_min_relevance"), 5)))
        )
        res = self._alphai_service().get_scored_news(
            ticker=ticker,
            min_relevance=eff_min_rel,
            page_size=page_size,
            sort=sort,
            cursor=cursor,
            force=bool(force),
            cache_sec=60,
            daily_cap_override=cap if cap > 0 else None,
        )
        if hasattr(self._app, "bus") and self._app.bus is not None and isinstance(res, dict) and res.get("status"):
            self._app.bus.emit("alphai_status", self.get_alphai_status())
        return res

    def get_alphai_radar(
        self,
        *,
        scope: str = "market",
        window: str = "4h",
        market: str = "us_equity",
        ticker: str = "",
        tickers: str | list[str] | None = None,
        search: str = "",
        sentiment: str = "all",
        min_z: float | None = None,
        sort: str = "score",
        order: str = "desc",
        limit: int = 50,
        cursor: str = "",
        force: bool = False,
    ) -> dict:
        ncfg = self._news_cfg()
        if not ncfg.get("alphai_radar_enabled", False):
            return {
                "ok": False,
                "disabled": True,
                "results": [],
                "total": 0,
                "status": self.get_alphai_status(),
            }
        cap = max(0, self._safe_int(ncfg.get("alphai_daily_cap"), 0))
        res = self._alphai_service().get_radar_snapshot(
            scope=scope,
            window=window,
            market=market,
            ticker=ticker,
            tickers=tickers,
            search=search,
            sentiment=sentiment,
            min_z=min_z,
            sort=sort,
            order=order,
            limit=limit,
            cursor=cursor,
            force=bool(force),
            daily_cap_override=cap if cap > 0 else None,
        )
        if hasattr(self._app, "bus") and self._app.bus is not None and isinstance(res, dict) and res.get("status"):
            self._app.bus.emit("alphai_status", self.get_alphai_status())
        return res

    def get_stock_info(self, ticker: str, force: bool = False):
        if hasattr(self._app, "profiles") and self._app.profiles is not None:
            return self._app.profiles.get_profile(ticker, force=force)
        return {"ok": False, "ticker": ticker, "error": "Stock profile service not available"}

    def reset_config(self):
        """Restore all application configurations back to factory defaults."""
        c = self._app.cfg.reset()
        self.save_config(c)
        return c

    def get_default_config(self):
        """Return fresh copy of DEFAULT_CONFIG for inspection or schema reference."""
        from .config import get_default_config
        return get_default_config()

    def get_quote(self, ticker: str):
        """Snapshot for the news header when a tape symbol is clicked or custom symbol entered."""
        try:
            sym = str(ticker).split(":")[-1].strip().upper()
            if not sym:
                return None
            rows = self._app.client.scan([{"left": "name", "operation": "equal",
                                           "right": sym}], "volume", True, 5)
            # Find exact match by name or ticker
            row = next((r for r in rows if r["name"].upper() == sym or r["ticker"].upper() == ticker.upper()), rows[0] if rows else None)
            if not row:
                return None
            lg = S.logical_row(row, S.current_session())
            borrow_info = self._app.borrow.get_status(row["ticker"], lg["float"])
            details = self._app.borrow.get_details(row["ticker"])
            snapshot = self._app.borrow.get_snapshot(row["ticker"])
            return {"ticker": row["ticker"], "symbol": row["name"], "desc": row["description"],
                    "logoid": row.get("logoid"), "sp": lg["price"], "sc": lg["chg"],
                    "float": lg["float"], "sector": lg["sector"], "borrow": borrow_info,
                    "details": details, "snapshot": snapshot}
        except Exception as e:
            log.warning("get_quote %s failed: %s", ticker, e)
            return None

    # ---------------------------------------------------------------- misc
    def play_sound(self, path: str):
        return self._app.sounds.play(path, force=True)

    def play_alert(self, kind: str):
        c = self._app.cfg["alerts"]
        if kind == "news" and c["news_sound_enabled"]:
            return self._app.sounds.play(c["sound_news"])
        return False

    def open_url(self, url: str):
        raw = str(url or "").strip()
        if raw.lower().startswith(("http://", "https://")):
            webbrowser.open(raw)
        return True

    def open_chart(self, ticker: str):
        safe_ticker = urllib.parse.quote(str(ticker or "").strip(), safe=":")
        webbrowser.open(f"https://www.tradingview.com/chart/?symbol={safe_ticker}")
        return True

    def open_app_dir(self):
        """Open the central application directory in the native OS file explorer."""
        from .config import APP_DIR
        from pathlib import Path
        import os
        import sys
        import subprocess
        try:
            cfg_obj = getattr(self._app, "cfg", None)
            cfg_path = getattr(cfg_obj, "path", None)
            if isinstance(cfg_path, (str, Path)) and str(cfg_path).strip():
                target = Path(cfg_path).expanduser().resolve().parent
            else:
                target = Path(APP_DIR).expanduser().resolve()
            target.mkdir(parents=True, exist_ok=True)
            norm_path = os.path.normpath(str(target))
            if sys.platform == "win32":
                sys_root = Path(os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows")
                explorer = sys_root / "explorer.exe"
                try:
                    if explorer.is_file():
                        subprocess.Popen([str(explorer), norm_path])
                    else:
                        os.startfile(norm_path)
                except OSError:
                    os.startfile(norm_path)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", norm_path])
            else:
                subprocess.Popen(["xdg-open", norm_path])
            return {"ok": True, "path": norm_path}
        except Exception as e:
            log.warning("open_app_dir failed: %s", e)
            return {"ok": False, "error": str(e)}

    def pop_tape(self):
        self._app.open_tape_window()
        return True

    def refresh(self):
        """Trigger an immediate screener re-scan."""
        if hasattr(self._app.client, "clear_backoff"):
            self._app.client.clear_backoff()
        self._app.screener.poke()
        return True

    def select_symbol(self, ticker: str):
        self._app.bus.emit("select", ticker)
        return True

    def set_on_top(self, on: bool):
        try:
            w = self._app.main_window
            if w is None:
                return True
            target = bool(on)
            if getattr(w, "_on_top_state", None) == target:
                return True
            w._on_top_state = target

            import sys
            if sys.platform == "win32":
                import ctypes
                hwnd = None
                try:
                    from webview.platforms import winforms
                    form = winforms.BrowserView.instances.get(w.uid)
                    if form is not None and hasattr(form, "Handle"):
                        hwnd = form.Handle.ToInt64()
                except Exception:
                    pass
                if hwnd:
                    HWND_TOPMOST = -1 if target else -2
                    SWP_FLAGS = 0x0002 | 0x0001 | 0x0010  # SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
                    ctypes.windll.user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_FLAGS)
                    return True

            w.on_top = target
        except Exception:
            pass
        return True

    def clear_tape(self):
        self._app.tape.clear()
        self._app.bus.emit("tape_cleared", {})
        return True

    # ------------------------------------------------------------- watchlists
    def get_watchlists(self) -> dict:
        a = self._app
        cfg = a.cfg.get()
        wl_cfg = cfg.setdefault("watchlist", {
            "active_id": "",
            "active_title": "Default",
            "custom_lists": [{"id": "local_default", "title": "Momentum Watchlist", "symbols": []}],
        })

        # Query TradingView if session is available
        res = a.client.get_watchlists()
        if res.get("ok") and res.get("watchlists"):
            tv_lists = res["watchlists"]
            # Ensure an active_id is set
            active_id = wl_cfg.get("active_id")
            if not active_id or not any(x["id"] == active_id for x in tv_lists):
                wl_cfg["active_id"] = tv_lists[0]["id"]
                wl_cfg["active_title"] = tv_lists[0]["title"]
                a.cfg.update(cfg)
            return {
                "ok": True,
                "source": "tradingview",
                "connected": True,
                "authenticated": True,
                "active_id": wl_cfg.get("active_id", ""),
                "active_title": wl_cfg.get("active_title", ""),
                "watchlists": tv_lists,
            }

        # Fallback to local watchlists
        local_lists = wl_cfg.get("custom_lists", [{"id": "local_default", "title": "Momentum Watchlist", "symbols": []}])
        active_id = wl_cfg.get("active_id")
        if not active_id or not any(x["id"] == active_id for x in local_lists):
            wl_cfg["active_id"] = local_lists[0]["id"]
            wl_cfg["active_title"] = local_lists[0]["title"]
            a.cfg.update(cfg)
        return {
            "ok": True,
            "source": "local",
            "connected": False,
            "authenticated": False,
            "message": res.get("message") or "TradingView session not connected. Using local watchlists.",
            "active_id": wl_cfg.get("active_id", ""),
            "active_title": wl_cfg.get("active_title", ""),
            "watchlists": local_lists,
        }

    def select_watchlist(self, list_id: str, title: str = "") -> dict:
        a = self._app
        cfg = a.cfg.get()
        wl_cfg = cfg.setdefault("watchlist", {})
        wl_cfg["active_id"] = str(list_id or "").strip()
        if title:
            wl_cfg["active_title"] = str(title).strip()
        a.cfg.update(cfg)
        return {"ok": True, "active_id": wl_cfg["active_id"], "active_title": wl_cfg.get("active_title", "")}

    def add_to_watchlist(self, list_id: str, symbol: str) -> dict:
        a = self._app
        sym = str(symbol or "").strip().upper()
        if not sym:
            return {"ok": False, "message": "Symbol is required."}

        # Resolve full exchange prefix if missing (e.g. SMCI -> NASDAQ:SMCI)
        full_ticker = sym
        if ":" not in full_ticker:
            q = self.get_quote(sym)
            if q and q.get("ticker"):
                full_ticker = q["ticker"]
            else:
                full_ticker = f"NASDAQ:{sym}"

        # If list_id starts with local_ or no list_id provided, store locally
        cfg = a.cfg.get()
        wl_cfg = cfg.setdefault("watchlist", {})
        target_id = str(list_id or wl_cfg.get("active_id") or "local_default").strip()

        if target_id.startswith("local_") or not a.client.sessionid:
            lists = wl_cfg.setdefault("custom_lists", [{"id": "local_default", "title": "Momentum Watchlist", "symbols": []}])
            target = next((x for x in lists if x["id"] == target_id), None)
            if not target:
                target = {"id": target_id, "title": "Momentum Watchlist", "symbols": []}
                lists.append(target)
            if full_ticker not in target["symbols"] and sym not in target["symbols"]:
                target["symbols"].append(full_ticker)
                a.cfg.update(cfg)
                return {"ok": True, "source": "local", "message": f"Added {full_ticker} to local watchlist", "symbol": full_ticker, "list_id": target_id}
            return {"ok": True, "already_exists": True, "source": "local", "message": f"{full_ticker} already in watchlist", "symbol": full_ticker, "list_id": target_id}

        # Target is a TradingView list
        res = a.client.add_to_watchlist(target_id, full_ticker)
        if res.get("ok"):
            # Mirror in local custom_lists
            lists = wl_cfg.setdefault("custom_lists", [])
            target = next((x for x in lists if x["id"] == target_id), None)
            if not target:
                target = {"id": target_id, "title": wl_cfg.get("active_title", "TradingView Watchlist"), "symbols": []}
                lists.append(target)
            if full_ticker not in target["symbols"]:
                target["symbols"].append(full_ticker)
                a.cfg.update(cfg)
        return res

    # ------------------------------------------------------------- banned symbols
    def ban_symbol(self, symbol: str) -> dict:
        """Add symbol to banned/closing-only list and emit config update."""
        sym = str(symbol).split(":")[-1].strip().upper()
        if not sym:
            return {"ok": False, "error": "Empty symbol"}
        cfg = self._app.cfg.get()
        banned = cfg.setdefault("banned_symbols", [])
        if sym not in banned:
            banned.append(sym)
            self._app.cfg.update(cfg)
            self._app.bus.emit("config", cfg)
        return {"ok": True, "banned_symbols": banned, "symbol": sym}

    def unban_symbol(self, symbol: str) -> dict:
        """Remove symbol from banned/closing-only list and emit config update."""
        sym = str(symbol).split(":")[-1].strip().upper()
        cfg = self._app.cfg.get()
        banned = cfg.setdefault("banned_symbols", [])
        if sym in banned:
            banned.remove(sym)
            self._app.cfg.update(cfg)
            self._app.bus.emit("config", cfg)
        return {"ok": True, "banned_symbols": banned, "symbol": sym}

    def toggle_filter_banned(self, enabled: bool | None = None) -> dict:
        """Toggle or set filter_banned state."""
        cfg = self._app.cfg.get()
        if enabled is None:
            new_val = not bool(cfg.get("filter_banned", False))
        else:
            new_val = bool(enabled)
        cfg["filter_banned"] = new_val
        self._app.cfg.update(cfg)
        self._app.bus.emit("config", cfg)
        return {"ok": True, "filter_banned": new_val}

    # ----------------------------------------------------------------- power
    def set_power(
        self,
        prevent_lock: bool | None = None,
        prevent_sleep: bool | None = None,
        prevent_display_off: bool | None = None,
    ) -> dict:
        """Update keep-awake power flags, persist config, and apply OS assertions."""
        cfg = self._app.cfg.get()
        power = cfg.setdefault("power", {
            "prevent_lock": False,
            "prevent_sleep": False,
            "prevent_display_off": False,
        })
        if prevent_lock is not None:
            power["prevent_lock"] = bool(prevent_lock)
        if prevent_sleep is not None:
            power["prevent_sleep"] = bool(prevent_sleep)
        if prevent_display_off is not None:
            power["prevent_display_off"] = bool(prevent_display_off)
        self._app.cfg.update(cfg)
        if hasattr(self._app, "power") and self._app.power is not None:
            applied = self._app.power.apply_config(cfg)
        else:
            applied = dict(power)
        self._app.bus.emit("config", cfg)
        return {"ok": True, "power": applied}

    # ---------------------------------------- TradingView Desktop workspace link
    def _tv_link_service(self):
        svc = getattr(self._app, "tv_link", None)
        if svc is None:
            from .tv_link import TVLinkService
            svc = TVLinkService()
            self._app.tv_link = svc
        return svc

    def list_tv_windows(self) -> dict:
        return self._tv_link_service().list_windows()

    def get_tv_link_status(self) -> dict:
        return self._tv_link_service().status(self._app.cfg.get())

    def push_tv_link(self, symbol: str, color: str = "") -> dict:
        cfg = self._app.cfg.get()
        svc = self._tv_link_service()
        res = svc.push_symbol(symbol=symbol, color=color, cfg=cfg)
        # Keep stored HWND fresh when matched by layout/monitor across TV restarts (skip volatile macOS z-order indices)
        if res.get("ok") and svc._platform != "darwin" and isinstance(res.get("window"), dict):
            w = res["window"]
            c_id = res.get("color", "")
            slots = cfg.setdefault("tv_link", {}).setdefault("slots", {})
            if c_id in slots and isinstance(slots[c_id], dict):
                new_hwnd = int(w.get("hwnd") or 0)
                if new_hwnd and slots[c_id].get("hwnd") != new_hwnd:
                    slots[c_id]["hwnd"] = new_hwnd
                    if w.get("title"):
                        slots[c_id]["title_hint"] = w["title"]
                    self._app.cfg.update(cfg)
        return res

    def bind_tv_link(
        self,
        color: str,
        hwnd: int = 0,
        layout: str = "",
        title_hint: str = "",
        monitor: int = 1,
        tab: int = 0,
        clear: bool = False,
    ) -> dict:
        from .tv_link import TV_LINK_COLOR_MAP, normalize_color, sanitize_slot

        c_id = str(color or "").strip().lower()
        if c_id not in TV_LINK_COLOR_MAP:
            return {"ok": False, "error": f"Unknown TradingView link color: {color}"}

        cfg = self._app.cfg.get()
        tl = cfg.setdefault("tv_link", {
            "enabled": True,
            "active_color": "orange",
            "return_focus": True,
            "include_exchange": False,
            "slots": {},
        })
        slots = tl.setdefault("slots", {})
        if clear:
            slots.pop(c_id, None)
        else:
            san = sanitize_slot({
                "hwnd": hwnd,
                "layout": layout,
                "title_hint": title_hint,
                "monitor": monitor,
                "tab": tab,
            })
            if san is None:
                return {"ok": False, "error": "Select a TradingView Desktop window before binding."}
            slots[c_id] = san
            tl["active_color"] = normalize_color(c_id, "orange")
        self._app.cfg.update(cfg)
        saved = self._app.cfg.get()
        self._app.bus.emit("config", saved)
        return {"ok": True, "color": c_id, "status": self._tv_link_service().status(saved)}

    def set_tv_link_active(self, color: str) -> dict:
        from .tv_link import TV_LINK_COLOR_MAP

        c_id = str(color or "").strip().lower()
        if c_id not in TV_LINK_COLOR_MAP:
            return {"ok": False, "error": f"Unknown TradingView link color: {color}"}
        cfg = self._app.cfg.get()
        tl = cfg.setdefault("tv_link", {
            "enabled": True,
            "active_color": "orange",
            "return_focus": True,
            "include_exchange": False,
            "slots": {},
        })
        tl["active_color"] = c_id
        self._app.cfg.update(cfg)
        saved = self._app.cfg.get()
        self._app.bus.emit("config", saved)
        return {"ok": True, "active_color": c_id, "status": self._tv_link_service().status(saved)}


