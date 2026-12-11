"""HTTP client for the TradingView scanner and news endpoints."""
from __future__ import annotations

import logging
import math
import re
import threading
import time

from typing import Callable

import requests

from .sessions import COLUMNS

log = logging.getLogger(__name__)

SCAN_URL = "https://scanner.tradingview.com/america/scan"
HEADLINES_URL = "https://news-headlines.tradingview.com/v2/headlines"
STORY_URL = "https://news-headlines.tradingview.com/v2/story"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/130.0 Safari/537.36")

BASE_FILTERS = [
    {"left": "type", "operation": "equal", "right": "stock"},
    {"left": "exchange", "operation": "in_range", "right": ["AMEX", "NASDAQ", "NYSE"]},
    {"left": "is_primary", "operation": "equal", "right": True},
]


class TVError(Exception):
    pass


def sanitize_http_error(status_code: int, body: str = "", content_type: str = "") -> str:
    """Turn raw HTTP/HTML error responses (e.g. CloudFront 403 pages) into concise status text."""
    raw = str(body or "")
    ct = str(content_type or "").lower()
    low = raw.lower()
    is_html = ("text/html" in ct) or any(tok in low for tok in ("<!doctype", "<html", "<head", "<body"))
    if status_code == 403:
        return "HTTP 403 — Access blocked (retrying)"
    if status_code == 429:
        return "HTTP 429 — Rate limited (retrying)"
    if status_code in (502, 503, 504):
        return f"HTTP {status_code} — Service unavailable"
    if is_html:
        m = re.search(r"<title[^>]*>(.*?)</title>", raw, flags=re.I | re.S)
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(1))).strip() if m else ""
        if title:
            return f"HTTP {status_code} — {title[:45]}"
        return f"HTTP {status_code}"
    clean = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw)).strip()
    if clean:
        return f"HTTP {status_code}: {clean[:60]}"
    return f"HTTP {status_code}"


def _parse_retry_after(header_val: str | None) -> float | None:
    """Parse numeric Retry-After seconds header clamped to [5, 120]."""
    if header_val is None:
        return None
    raw = str(header_val).strip()
    if not raw:
        return None
    try:
        secs = float(raw)
    except ValueError:
        return None
    if not math.isfinite(secs) or secs <= 0:
        return None
    return max(5.0, min(secs, 120.0))


class TVClient:
    def __init__(self, sessionid: str = "", sessionid_sign: str = "",
                 on_auth_change: Callable[[dict], None] | None = None,
                 min_scan_gap: float = 0.65) -> None:
        self._lock = threading.Lock()
        self._scan_lock = threading.Lock()
        self._local = threading.local()
        self._cookie_ver = 0
        self.on_auth_change = on_auth_change
        self._min_scan_gap = max(0.0, float(min_scan_gap))
        self._next_scan_at = 0.0
        self._backoff_until = 0.0
        self._backoff_streak = 0
        self.sessionid = ""
        self.sessionid_sign = ""
        self.auth_info = {
            "connected": False,
            "authenticated": False,
            "username": "",
            "pro_plan": "",
            "error": "",
        }
        self._news_status = {
            "ok": None,
            "error": "",
            "last_ok": 0.0,
            "last_check": 0.0,
        }
        self.set_cookies(sessionid, sessionid_sign)

    def _reset_session(self) -> None:
        """Drop the current thread-local HTTP session so stale WAF/keep-alive state is cleared."""
        sess = getattr(self._local, "session", None)
        if sess is not None:
            try:
                sess.close()
            except Exception:
                pass
        self._local.session = None
        self._local.cookie_ver = -1

    def get_news_status(self) -> dict:
        with self._lock:
            return dict(self._news_status)

    def backoff_remaining(self) -> int:
        with self._lock:
            rem = self._backoff_until - time.time()
        return max(0, int(math.ceil(rem))) if rem > 0 else 0

    def clear_backoff(self) -> None:
        with self._lock:
            self._backoff_until = 0.0
            self._backoff_streak = 0

    def _enter_backoff(self, retry_after: str | None = None) -> float:
        with self._lock:
            self._backoff_streak = min(self._backoff_streak + 1, 4)
            delay = min(10.0 * (2 ** (self._backoff_streak - 1)), 60.0)
            ra = _parse_retry_after(retry_after)
            if ra is not None:
                delay = max(delay, ra)
            self._backoff_until = time.time() + delay
            return delay

    def _reserve_scan_slot(self) -> None:
        """Pace concurrent scanner POSTs across ScreenerWorker, TapeWorker, and quote lookups."""
        gap = self._min_scan_gap
        if gap <= 0:
            return
        while True:
            with self._scan_lock:
                now = time.monotonic()
                wait = self._next_scan_at - now
                if wait <= 0:
                    self._next_scan_at = now + gap
                    return
            time.sleep(min(wait, gap))
            if self.backoff_remaining() > 0:
                return

    def _session(self) -> requests.Session:
        """Return a thread-local requests.Session synchronized with current cookies."""
        with self._lock:
            ver = self._cookie_ver
            sid = self.sessionid
            ssign = self.sessionid_sign
        sess = getattr(self._local, "session", None)
        sess_ver = getattr(self._local, "cookie_ver", -1)
        if sess is None:
            sess = requests.Session()
            sess.headers.update({
                "User-Agent": UA,
                "Origin": "https://www.tradingview.com",
                "Referer": "https://www.tradingview.com/",
                "Accept": "application/json",
            })
            self._local.session = sess
        if sess_ver != ver:
            sess.cookies.clear()
            if sid:
                sess.cookies.set("sessionid", sid, domain=".tradingview.com")
            if ssign:
                sess.cookies.set("sessionid_sign", ssign, domain=".tradingview.com")
            self._local.cookie_ver = ver
        return sess

    @property
    def _s(self) -> requests.Session:
        return self._session()

    def set_cookies(self, sessionid: str, sessionid_sign: str = "") -> None:
        s_id = (sessionid or "").strip()
        s_sign = (sessionid_sign or "").strip()
        with self._lock:
            if s_id == self.sessionid and s_sign == self.sessionid_sign and self.auth_info.get("connected"):
                return
            self.sessionid = s_id
            self.sessionid_sign = s_sign
            self._cookie_ver += 1
        # Eagerly sync caller thread session
        self._session()
        threading.Thread(target=self.check_auth, daemon=True, name="tv-auth-check").start()

    def _set_auth_info(self, info: dict) -> dict:
        with self._lock:
            self.auth_info = info
        if self.on_auth_change:
            try:
                self.on_auth_change(info)
            except Exception:
                pass
        return info

    def check_auth(self) -> dict:
        """Validates sessionid and sessionid_sign cookies against TradingView."""
        with self._lock:
            has_cookies = bool(self.sessionid)
        if not has_cookies:
            return self._set_auth_info({
                "connected": False,
                "authenticated": False,
                "username": "",
                "pro_plan": "",
                "error": "No cookies configured",
            })
        try:
            r = self._s.get("https://www.tradingview.com/", timeout=6)
            if r.status_code == 200:
                auth = "is-authenticated" in r.text
                username = ""
                pro_plan = ""
                m_u = re.search(r'"username"\s*:\s*"([^"]+)"', r.text)
                if m_u:
                    username = m_u.group(1)
                m_p = re.search(r'"pro_plan"\s*:\s*"([^"]+)"', r.text)
                if m_p:
                    pro_plan = m_p.group(1)
                return self._set_auth_info({
                    "connected": auth,
                    "authenticated": auth,
                    "username": username,
                    "pro_plan": pro_plan,
                    "error": "" if auth else "Session expired or invalid",
                })
        except Exception as e:
            log.warning("TradingView auth check error: %s", e)
            return self._set_auth_info({
                "connected": False,
                "authenticated": False,
                "username": "",
                "pro_plan": "",
                "error": str(e),
            })
        return self._set_auth_info({
            "connected": False,
            "authenticated": False,
            "username": "",
            "pro_plan": "",
            "error": "Verification failed",
        })

    def get_auth_status(self) -> dict:
        with self._lock:
            return dict(self.auth_info)

    # ---------------------------------------------------------------- scanner
    def scan(self, filters: list, sort_by: str, sort_desc: bool = True, limit: int = 150,
             columns: list | None = None) -> list[dict]:
        rem = self.backoff_remaining()
        if rem > 0:
            raise TVError(f"Rate limited — retrying in {rem}s")
        self._reserve_scan_slot()
        rem = self.backoff_remaining()
        if rem > 0:
            raise TVError(f"Rate limited — retrying in {rem}s")
        cols = columns or COLUMNS
        body = {
            "markets": ["america"],
            "symbols": {"query": {"types": []}, "tickers": []},
            "options": {"lang": "en"},
            "columns": cols,
            "filter": BASE_FILTERS + filters,
            "sort": {"sortBy": sort_by, "sortOrder": "desc" if sort_desc else "asc",
                     "nullsFirst": False},
            "range": [0, limit],
        }
        try:
            r = self._s.post(SCAN_URL, json=body, timeout=10)
        except requests.RequestException as e:
            raise TVError(f"network: {e}") from e
        headers = r.headers if hasattr(r, "headers") and r.headers is not None else {}
        retry_after = headers.get("Retry-After") if hasattr(headers, "get") else None
        content_type = headers.get("Content-Type", "") if hasattr(headers, "get") else ""
        if r.status_code == 403:
            self._reset_session()
            self._enter_backoff(retry_after)
            raise TVError(sanitize_http_error(r.status_code, r.text, content_type))
        if r.status_code == 429 or r.status_code >= 500:
            self._enter_backoff(retry_after)
            raise TVError(sanitize_http_error(r.status_code, r.text, content_type))
        if r.status_code != 200:
            raise TVError(sanitize_http_error(r.status_code, r.text, content_type))
        try:
            payload = r.json()
        except ValueError as e:
            raise TVError("Invalid JSON response from scanner") from e
        with self._lock:
            self._backoff_streak = 0
            self._backoff_until = 0.0
        out = []
        for item in payload.get("data", []):
            row = dict(zip(cols, item["d"]))
            row["ticker"] = item["s"]
            out.append(row)
        return out

    # ------------------------------------------------------------------- news
    def headlines(self, ticker: str) -> list[dict]:
        params = {"client": "web", "lang": "en", "streaming": "false", "symbol": ticker}
        now = time.time()
        try:
            r = self._s.get(HEADLINES_URL, params=params, timeout=10)
            if getattr(r, "status_code", 200) == 403:
                self._reset_session()
            if getattr(r, "status_code", 200) != 200:
                err_msg = sanitize_http_error(
                    int(getattr(r, "status_code", 0)),
                    getattr(r, "text", ""),
                    getattr(r, "headers", {}).get("Content-Type", "") if hasattr(r, "headers") else "",
                )
                with self._lock:
                    self._news_status.update(ok=False, error=err_msg, last_check=now)
                log.warning("headlines %s failed: %s", ticker, err_msg)
                return []
            r.raise_for_status()
            items = r.json().get("items", [])
            with self._lock:
                self._news_status.update(ok=True, error="", last_ok=now, last_check=now)
            return items
        except Exception as e:
            err_msg = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(e))).strip()[:80]
            with self._lock:
                self._news_status.update(ok=False, error=err_msg, last_check=now)
            log.warning("headlines %s failed: %s", ticker, err_msg)
            return []

    def story(self, story_id: str) -> dict:
        try:
            r = self._s.get(STORY_URL, params={"id": story_id, "lang": "en"}, timeout=10)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            log.warning("story %s failed: %s", story_id, e)
            return {}

    # ------------------------------------------------------------- watchlists
    def get_watchlists(self) -> dict:
        """Fetch user custom watchlists from TradingView using session cookies."""
        with self._lock:
            sessionid = self.sessionid
        if not sessionid:
            return {"ok": False, "authenticated": False, "message": "TradingView sessionid not configured", "watchlists": []}
        try:
            r = self._s.get("https://www.tradingview.com/api/v1/symbols_list/custom/", timeout=8)
            if r.status_code == 200:
                data = r.json()
                lists = data if isinstance(data, list) else data.get("data", [])
                watchlists = []
                for item in lists:
                    if isinstance(item, dict) and "id" in item:
                        watchlists.append({
                            "id": str(item["id"]),
                            "title": str(item.get("title") or item.get("name") or f"Watchlist {item['id']}"),
                            "symbols": list(item.get("symbols") or []),
                            "count": len(item.get("symbols") or []),
                        })
                return {"ok": True, "authenticated": True, "watchlists": watchlists}
            if r.status_code in (401, 403):
                return {"ok": False, "authenticated": False, "message": "TradingView session expired or unauthorized", "watchlists": []}
            return {"ok": False, "authenticated": False, "message": f"TradingView returned status {r.status_code}", "watchlists": []}
        except Exception as e:
            log.warning("get_watchlists error: %s", e)
            return {"ok": False, "authenticated": False, "message": str(e), "watchlists": []}

    def add_to_watchlist(self, list_id: str, symbol: str) -> dict:
        """Add a ticker symbol to a TradingView custom watchlist."""
        with self._lock:
            sessionid = self.sessionid
        if not sessionid:
            return {"ok": False, "message": "TradingView sessionid not configured. Enter it in Settings."}
        list_id = str(list_id or "").strip()
        sym = str(symbol or "").strip().upper()
        if not list_id or not sym:
            return {"ok": False, "message": "Watchlist ID and symbol are required."}

        try:
            # 1. Check if symbol already exists in watchlist
            get_url = f"https://www.tradingview.com/api/v1/symbols_list/custom/{list_id}/"
            gr = self._s.get(get_url, timeout=8)
            if gr.status_code == 200:
                ldata = gr.json()
                cur_syms = list(ldata.get("symbols") or []) if isinstance(ldata, dict) else []
                bare_sym = sym.split(":")[-1]
                if any(s == sym or s.split(":")[-1] == bare_sym for s in cur_syms):
                    return {"ok": True, "already_exists": True, "message": f"{sym} already in watchlist", "symbol": sym, "list_id": list_id}

            # 2. Append endpoint expects a JSON list of symbol strings: ["EXCHANGE:TICKER"]
            append_url = f"https://www.tradingview.com/api/v1/symbols_list/custom/{list_id}/append/"
            r = self._s.post(append_url, json=[sym], timeout=8)
            if r.status_code in (200, 201, 204):
                return {"ok": True, "message": f"Added {sym} to TradingView watchlist", "symbol": sym, "list_id": list_id}
            if r.status_code == 400 and ("already" in r.text.lower() or "exist" in r.text.lower()):
                return {"ok": True, "already_exists": True, "message": f"{sym} already in watchlist", "symbol": sym, "list_id": list_id}

            err_msg = sanitize_http_error(
                r.status_code,
                r.text,
                r.headers.get("Content-Type", "") if hasattr(r, "headers") else "",
            )
            return {"ok": False, "message": f"TradingView error ({err_msg})"}
        except Exception as e:
            log.warning("add_to_watchlist error for %s in %s: %s", sym, list_id, e)
            return {"ok": False, "message": str(e)}
