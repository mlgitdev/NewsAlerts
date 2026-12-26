"""Pure-Python, MCP-ready opt-in Finnhub BYOK integration for NewsAlerts (#186).

Strictly opt-in and disabled by default (`news.finnhub_enabled: false`).
Stores the user's personal Finnhub API key exclusively in `<APP_DIR>/keys.toml`
under `[finnhub] api_key = "..."` (never in `config.json`, backups, URL query
strings, or logs) and authenticates exclusively via the `X-Finnhub-Token` HTTP
header.

Capabilities (callable directly by Bottle routes or future NewsAlerts MCP servers):
  1. Earnings Calendar & 4-Quarter Surprises (`GET /api/v1/calendar/earnings` + `GET /api/v1/stock/earnings`)
  2. Company News Feed (`GET /api/v1/company-news`) — merged into Wire News only
     when BOTH `news.finnhub_enabled` and `news.finnhub_news_enabled` are enabled.
  3. Key Validation (`validate_key`) with Free-tier `60 req/min` sliding-window
     pacing, `429 Retry-After` cooldowns, and bounded LRU caching (never caching errors).
"""
from __future__ import annotations

from collections import OrderedDict, deque
import copy
from datetime import datetime, timedelta, timezone
import logging
import math
from pathlib import Path
import re
import threading
import time
from typing import Any, Callable
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import requests

from .config import APP_DIR, find_secrets_file, read_secret_value, save_secret_value
from .version import get_version

log = logging.getLogger(__name__)

FINNHUB_BASE_URL = "https://finnhub.io/api/v1"
FINNHUB_DOCS_URL = "https://finnhub.io/docs/api"
FINNHUB_REGISTER_URL = "https://finnhub.io/register"

NY_TZ = ZoneInfo("America/New_York")

FREE_BURST_PER_MIN = 60
SOFT_BURST_PER_MIN = 55


def mask_api_key(key: str) -> str:
    """Mask an API key for safe UI/status display without exposing secret material."""
    s = str(key or "").strip()
    if not s:
        return ""
    if len(s) <= 8:
        return "*" * len(s)
    return f"{s[:4]}...{s[-4:]}"


def _safe_http_url(raw: Any) -> str:
    text = str(raw or "").strip()
    if not text:
        return ""
    try:
        parsed = urlparse(text)
    except Exception:
        return ""
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return ""
    return text


def _safe_float(raw: Any) -> float | None:
    if raw is None or isinstance(raw, bool):
        return None
    try:
        val = float(raw)
        return val if math.isfinite(val) else None
    except (TypeError, ValueError):
        return None


def _safe_int(raw: Any) -> int | None:
    if raw is None or isinstance(raw, bool):
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def _normalize_symbol(raw: str) -> str:
    s = str(raw or "").strip().upper()
    if ":" in s:
        s = s.split(":", 1)[1]
    return re.sub(r"[^A-Z0-9.\-]", "", s)


def _normalize_hour(raw: Any) -> str:
    low = str(raw or "").strip().lower()
    if low == "bmo":
        return "BMO"
    if low == "amc":
        return "AMC"
    if low == "dmh":
        return "DMH"
    return ""


def _parse_retry_after(headers: Any, default_sec: int = 15) -> int:
    try:
        raw = headers.get("Retry-After") or headers.get("retry-after") or ""
        if raw:
            v = int(float(str(raw).strip()))
            if 1 <= v <= 600:
                return v
    except Exception:
        pass
    return default_sec


class FinnhubService:
    """Thread-safe, pure-Python Finnhub client with keys.toml isolation and 60/min pacing."""

    def __init__(
        self,
        app_dir: Path | None = None,
        *,
        base_url: str = FINNHUB_BASE_URL,
        timeout: float = 8.0,
        max_cache: int = 128,
        api_key_override: str | None = None,
        now_fn: Callable[[], float] | None = None,
    ) -> None:
        self._app_dir = Path(app_dir) if app_dir is not None else APP_DIR
        self._explicit_app_dir = app_dir is not None
        self._base_url = str(base_url or FINNHUB_BASE_URL).rstrip("/")
        self._timeout = max(2.0, min(30.0, float(timeout)))
        self._max_cache = max(16, min(512, int(max_cache)))
        self._api_key_override = api_key_override
        self._now = now_fn or time.time
        self._lock = threading.RLock()
        self._call_times: deque[float] = deque()
        self._cooldown_until: float = 0.0
        self._last_error: str = ""
        self._earnings_cache: OrderedDict[str, tuple[float, float, dict[str, Any]]] = OrderedDict()
        self._news_cache: OrderedDict[str, tuple[float, float, dict[str, Any]]] = OrderedDict()

    # --------------------------------------------------------- key management
    def _read_api_key(self) -> str:
        if self._api_key_override is not None:
            return str(self._api_key_override).strip()
        local_keys = self._app_dir / "keys.toml"
        if local_keys.is_file():
            val = read_secret_value("finnhub", "api_key", path=local_keys)
            if val:
                return val
            if self._explicit_app_dir:
                return ""
        if self._explicit_app_dir:
            return ""
        sec_file = find_secrets_file()
        if sec_file is not None:
            val = read_secret_value("finnhub", "api_key", path=sec_file)
            if val:
                return val
        return ""

    def set_api_key(self, api_key: str) -> dict[str, Any]:
        """Atomically save or clear `[finnhub].api_key` strictly inside `<APP_DIR>/keys.toml`."""
        cleaned = str(api_key or "").strip()
        with self._lock:
            target = self._app_dir / "keys.toml"
            save_secret_value("finnhub", "api_key", cleaned, path=target)
            if self._api_key_override is not None:
                self._api_key_override = cleaned
            self._earnings_cache.clear()
            self._news_cache.clear()
            self._cooldown_until = 0.0
            self._last_error = ""
            st = self.get_status()
            st["ok"] = True
            return st

    def _headers(self, key: str) -> dict[str, str]:
        return {
            "X-Finnhub-Token": key,
            "Accept": "application/json",
            "User-Agent": f"NewsAlerts/{get_version()}",
        }

    def _prune_window_locked(self, now: float) -> None:
        cutoff = now - 60.0
        while self._call_times and self._call_times[0] <= cutoff:
            self._call_times.popleft()

    def _check_pacing_locked(self, now: float) -> tuple[str, dict[str, Any] | None]:
        key = self._read_api_key()
        if not key:
            return "", {
                "ok": False,
                "error_kind": "no_key",
                "error": "Finnhub API key not configured in keys.toml.",
            }
        if self._cooldown_until > now:
            retry_after = max(1, int(math.ceil(self._cooldown_until - now)))
            return "", {
                "ok": False,
                "error_kind": "rate_limited",
                "rate_limited": True,
                "retry_after": retry_after,
                "error": f"Finnhub rate-limit cooldown ({retry_after}s remaining).",
            }
        self._prune_window_locked(now)
        if len(self._call_times) >= SOFT_BURST_PER_MIN:
            oldest = self._call_times[0]
            retry_after = max(1, int(math.ceil(60.0 - (now - oldest))))
            return "", {
                "ok": False,
                "error_kind": "rate_limited",
                "rate_limited": True,
                "retry_after": retry_after,
                "error": f"Local 60/min Finnhub pacing guard ({retry_after}s).",
            }
        return key, None

    def _request_json(
        self,
        path: str,
        params: dict[str, Any],
        *,
        key_override: str = "",
    ) -> tuple[Any, dict[str, Any] | None, int]:
        """Perform a single paced, redirect-blocked Finnhub GET request."""
        with self._lock:
            now = self._now()
            if key_override:
                key = str(key_override).strip()
                blocked = None
                if not key:
                    blocked = {"ok": False, "error_kind": "no_key", "error": "Finnhub API key is empty."}
            else:
                key, blocked = self._check_pacing_locked(now)
            if blocked is not None:
                return None, blocked, 0
            self._call_times.append(now)

        url = f"{self._base_url}/{path.lstrip('/')}"
        try:
            r = requests.get(
                url,
                params=params,
                headers=self._headers(key),
                timeout=self._timeout,
                allow_redirects=False,
            )
        except requests.Timeout:
            with self._lock:
                self._last_error = "Finnhub request timed out."
            return None, {"ok": False, "error_kind": "timeout", "error": "Finnhub request timed out."}, 0
        except requests.RequestException as exc:
            msg = f"Finnhub network error ({type(exc).__name__})."
            with self._lock:
                self._last_error = msg
            return None, {"ok": False, "error_kind": "network", "error": msg}, 0

        if 300 <= r.status_code < 400:
            msg = f"Finnhub redirect HTTP {r.status_code} blocked."
            with self._lock:
                self._last_error = msg
            return None, {"ok": False, "error_kind": "redirect_blocked", "error": msg, "status_code": r.status_code}, r.status_code

        with self._lock:
            now_after = self._now()
            if r.status_code == 429:
                wait_s = _parse_retry_after(r.headers, default_sec=15)
                self._cooldown_until = max(self._cooldown_until, now_after + wait_s)
                msg = f"Finnhub HTTP 429 rate limit reached — cooling down {wait_s}s."
                self._last_error = msg
                return None, {
                    "ok": False,
                    "error_kind": "rate_limited",
                    "rate_limited": True,
                    "retry_after": wait_s,
                    "status_code": 429,
                    "error": msg,
                }, 429
            if r.status_code in (401, 403):
                msg = f"Finnhub API key rejected (HTTP {r.status_code})."
                self._last_error = msg
                return None, {"ok": False, "error_kind": "auth", "status_code": r.status_code, "error": msg}, r.status_code
            if r.status_code != 200:
                msg = f"Finnhub returned HTTP {r.status_code}."
                self._last_error = msg
                return None, {"ok": False, "error_kind": "http", "status_code": r.status_code, "error": msg}, r.status_code
            self._last_error = ""

        try:
            data = r.json()
        except Exception:
            return None, {"ok": False, "error_kind": "parse", "error": "Finnhub returned invalid JSON."}, 200
        return data, None, 200

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            now = self._now()
            self._prune_window_locked(now)
            key = self._read_api_key()
            used = len(self._call_times)
            cooldown_sec = max(0, int(math.ceil(self._cooldown_until - now))) if self._cooldown_until > now else 0
            return {
                "configured": bool(key),
                "key_masked": mask_api_key(key) if key else "",
                "keys_path": str(self._app_dir / "keys.toml"),
                "burst_per_min": FREE_BURST_PER_MIN,
                "soft_burst_per_min": SOFT_BURST_PER_MIN,
                "calls_in_window": used,
                "remaining_window": max(0, SOFT_BURST_PER_MIN - used),
                "cooldown_sec": cooldown_sec,
                "last_error": self._last_error,
                "docs_url": FINNHUB_DOCS_URL,
                "register_url": FINNHUB_REGISTER_URL,
            }

    # ------------------------------------------------------------ key testing
    def validate_key(self, api_key: str = "") -> dict[str, Any]:
        """Validate a Finnhub API key via 1 lightweight earnings probe call."""
        probe_key = str(api_key or "").strip() or self._read_api_key()
        if not probe_key:
            return {
                "ok": False,
                "message": "Enter a Finnhub API key or save one to keys.toml first.",
                "status": self.get_status(),
            }
        data, err, code = self._request_json(
            "/stock/earnings",
            {"symbol": "AAPL", "limit": 1},
            key_override=probe_key,
        )
        if err is not None:
            return {
                "ok": False,
                "status_code": code,
                "message": err.get("error") or "Finnhub validation failed.",
                "error_kind": err.get("error_kind", "error"),
                "status": self.get_status(),
            }
        return {
            "ok": True,
            "status_code": code,
            "message": "Finnhub key verified (60 req/min Free pacing active).",
            "sample_count": len(data) if isinstance(data, list) else 0,
            "status": self.get_status(),
        }

    # ---------------------------------------------------- earnings enrichment
    def get_earnings_enrichment(self, ticker: str, *, force: bool = False) -> dict[str, Any]:
        """Fetch Finnhub real-time US earnings calendar + last 4Q surprises for a ticker."""
        sym = _normalize_symbol(ticker)
        if not sym:
            return {"ok": False, "ticker": "", "error": "Invalid ticker symbol."}

        with self._lock:
            now = self._now()
            if not force:
                hit = self._earnings_cache.get(sym)
                if hit is not None and (now - hit[0]) < hit[1]:
                    self._earnings_cache.move_to_end(sym)
                    cached = copy.deepcopy(hit[2])
                    cached["cached"] = True
                    cached["status"] = self.get_status()
                    return cached

        today_et = datetime.fromtimestamp(self._now(), tz=NY_TZ).date()
        from_str = (today_et - timedelta(days=30)).isoformat()
        to_str = (today_et + timedelta(days=35)).isoformat()

        cal_data, cal_err, _ = self._request_json(
            "/calendar/earnings",
            {"symbol": sym, "from": from_str, "to": to_str},
        )
        if cal_err is not None and cal_err.get("error_kind") in ("no_key", "auth", "rate_limited"):
            out = dict(cal_err)
            out["ticker"] = sym
            out["surprises"] = []
            out["status"] = self.get_status()
            return out

        surp_data, surp_err, _ = self._request_json(
            "/stock/earnings",
            {"symbol": sym, "limit": 4},
        )
        if cal_err is not None and surp_err is not None:
            out = dict(surp_err)
            out["ticker"] = sym
            out["surprises"] = []
            out["status"] = self.get_status()
            return out

        # Normalize calendar entries (split latest reported vs upcoming scheduled)
        cal_rows = (cal_data or {}).get("earningsCalendar") if isinstance(cal_data, dict) else []
        if not isinstance(cal_rows, list):
            cal_rows = []
        norm_cal: list[dict[str, Any]] = []
        for row in cal_rows:
            if not isinstance(row, dict):
                continue
            row_sym = _normalize_symbol(row.get("symbol") or "")
            if row_sym and row_sym != sym:
                continue
            dt_str = str(row.get("date") or "").strip()[:10]
            if not dt_str:
                continue
            eps_act = _safe_float(row.get("epsActual"))
            eps_est = _safe_float(row.get("epsEstimate"))
            rev_act = _safe_float(row.get("revenueActual"))
            rev_est = _safe_float(row.get("revenueEstimate"))
            norm_cal.append({
                "date": dt_str,
                "session": _normalize_hour(row.get("hour")),
                "quarter": _safe_int(row.get("quarter")),
                "year": _safe_int(row.get("year")),
                "eps_actual": eps_act,
                "eps_estimate": eps_est,
                "revenue_actual": rev_act,
                "revenue_estimate": rev_est,
                "actual_reported": bool(eps_act is not None or rev_act is not None),
            })

        today_iso = today_et.isoformat()
        reported_rows = [r for r in norm_cal if r["actual_reported"] or r["date"] <= today_iso]
        reported_rows.sort(key=lambda r: (r["date"], 1 if r["actual_reported"] else 0), reverse=True)
        upcoming_rows = [r for r in norm_cal if not r["actual_reported"] and r["date"] >= today_iso]
        upcoming_rows.sort(key=lambda r: r["date"])

        latest_cal = reported_rows[0] if reported_rows else None
        upcoming_cal = upcoming_rows[0] if upcoming_rows else None

        # Normalize last 4Q surprises (/stock/earnings)
        surprises: list[dict[str, Any]] = []
        if isinstance(surp_data, list):
            for it in surp_data[:4]:
                if not isinstance(it, dict):
                    continue
                act = _safe_float(it.get("actual"))
                est = _safe_float(it.get("estimate"))
                surp = _safe_float(it.get("surprise"))
                surp_pct = _safe_float(it.get("surprisePercent"))
                period = str(it.get("period") or "").strip()[:10]
                q = _safe_int(it.get("quarter"))
                yr = _safe_int(it.get("year"))
                outcome = ""
                if act is not None and est is not None:
                    if act > est + 1e-6:
                        outcome = "beat"
                    elif act < est - 1e-6:
                        outcome = "miss"
                    else:
                        outcome = "inline"
                surprises.append({
                    "period": period,
                    "quarter": q,
                    "year": yr,
                    "label": f"Q{q} {yr}" if (q and yr) else (period or "—"),
                    "actual": act,
                    "estimate": est,
                    "surprise": surp,
                    "surprise_pct": surp_pct,
                    "outcome": outcome,
                })

        partial_errs = [e["error"] for e in (cal_err, surp_err) if e and e.get("error")]
        payload: dict[str, Any] = {
            "ok": True,
            "ticker": sym,
            "cached": False,
            "latest_calendar": latest_cal,
            "upcoming_calendar": upcoming_cal,
            "surprises": surprises,
            "errors": partial_errs,
            "fetched_at": self._now(),
            "status": self.get_status(),
        }

        if not partial_errs:
            ttl = 180.0 if (latest_cal or upcoming_cal) else 900.0
            with self._lock:
                self._earnings_cache[sym] = (self._now(), ttl, copy.deepcopy(payload))
                self._earnings_cache.move_to_end(sym)
                while len(self._earnings_cache) > self._max_cache:
                    self._earnings_cache.popitem(last=False)

        return payload

    # ----------------------------------------------------------- company news
    def get_company_news(
        self,
        ticker: str,
        *,
        days: int = 7,
        limit: int = 30,
        force: bool = False,
    ) -> dict[str, Any]:
        """Fetch Finnhub company news (`GET /api/v1/company-news`) normalized for Wire News."""
        sym = _normalize_symbol(ticker)
        if not sym:
            return {"ok": False, "ticker": "", "items": [], "error": "Invalid ticker symbol."}

        win_days = max(1, min(30, int(days or 7)))
        max_items = max(1, min(50, int(limit or 30)))
        cache_key = f"{sym}|{win_days}"

        with self._lock:
            now = self._now()
            if not force:
                hit = self._news_cache.get(cache_key)
                if hit is not None and (now - hit[0]) < hit[1]:
                    self._news_cache.move_to_end(cache_key)
                    cached = copy.deepcopy(hit[2])
                    cached["cached"] = True
                    return cached

        now_ts = self._now()
        today_et = datetime.fromtimestamp(now_ts, tz=NY_TZ).date()
        today_utc = datetime.fromtimestamp(now_ts, tz=timezone.utc).date()
        from_str = (today_et - timedelta(days=win_days)).isoformat()
        to_str = max(today_et, today_utc).isoformat()

        data, err, _ = self._request_json(
            "/company-news",
            {"symbol": sym, "from": from_str, "to": to_str},
        )
        if err is not None:
            out = dict(err)
            out["ticker"] = sym
            out["items"] = []
            out["status"] = self.get_status()
            return out

        items: list[dict[str, Any]] = []
        seen_ids: set[str] = set()
        if isinstance(data, list):
            for raw in data:
                if not isinstance(raw, dict):
                    continue
                headline = str(raw.get("headline") or "").strip()
                if not headline:
                    continue
                raw_id = str(raw.get("id") or "").strip()
                sid = f"fh_{raw_id}" if raw_id else f"fh_{abs(hash((sym, headline)))}"
                if sid in seen_ids:
                    continue
                seen_ids.add(sid)
                ts = _safe_float(raw.get("datetime")) or self._now()
                source = str(raw.get("source") or "Finnhub").strip()
                link = _safe_http_url(raw.get("url"))
                summary = str(raw.get("summary") or "").strip()
                items.append({
                    "id": sid,
                    "title": headline,
                    "provider": "finnhub",
                    "source": source,
                    "published": ts,
                    "link": link,
                    "symbols": [sym],
                    "summary": summary[:240],
                })
                if len(items) >= max_items:
                    break

        items.sort(key=lambda x: x["published"], reverse=True)
        payload = {
            "ok": True,
            "ticker": sym,
            "cached": False,
            "items": items,
            "fetched_at": self._now(),
            "status": self.get_status(),
        }
        with self._lock:
            self._news_cache[cache_key] = (self._now(), 60.0, copy.deepcopy(payload))
            self._news_cache.move_to_end(cache_key)
            while len(self._news_cache) > self._max_cache:
                self._news_cache.popitem(last=False)
        return payload
