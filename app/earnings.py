"""Pure-Python, MCP-ready zero-key Earnings Intelligence service for NewsAlerts (#173).

Fuses three zero-key sources out of the box (zero external accounts or API keys):
  1. NewsAlerts' existing Wire News (Benzinga / PR Newswire / Business Wire flash parser — seconds)
  2. SEC EDGAR direct API (data.sec.gov 8-K Item 2.02 / 6-K + EX-99.1 press release — ~1-5 min)
  3. TradingView Scanner API (earnings schedule, BMO/AMC session, EPS & revenue forecasts — ~250 ms)

Designed with clean, UI-independent pure-Python interfaces (zero pywebview or Bottle imports)
so both local HTTP routes and future NewsAlerts MCP servers invoke the exact same service layer,
and so optional BYOK enrichments (#186: Finnhub / AlphAI) can plug in cleanly later.
"""
from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timezone
import json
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

from .version import get_version

log = logging.getLogger(__name__)

NY_TZ = ZoneInfo("America/New_York")

TV_SCAN_URL = "https://scanner.tradingview.com/america/scan"
SEC_CIK_MAP_URL = "https://www.sec.gov/files/company_tickers.json"
SEC_SUBMISSIONS_TMPL = "https://data.sec.gov/submissions/CIK{cik}.json"
SEC_INDEX_TMPL = "https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_nodash}/index.json"
SEC_ARCHIVE_TMPL = "https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_nodash}/{doc}"

TV_EARNINGS_COLUMNS = [
    "name",
    "description",
    "earnings_release_date",
    "earnings_release_trading_date_fq",
    "earnings_release_next_date",
    "earnings_release_next_trading_date_fq",
    "earnings_per_share_fq",
    "earnings_per_share_forecast_fq",
    "earnings_per_share_forecast_next_fq",
    "earnings_per_share_diluted_fq",
    "total_revenue_fq",
    "revenue_forecast_fq",
    "revenue_forecast_next_fq",
    "earnings_release_time",
    "earnings_release_next_time",
]

# Conservative wire earnings-flash patterns (never guess on preview/commentary headlines)
_PREVIEW_EXCLUSION_RE = re.compile(
    r"\b(?:to report|will report|scheduled to report|sets? date|announces? date|"
    r"preview|what to expect|ahead of earnings|earnings calendar|earnings scorecard|"
    r"weekly recap|analyst|downgrade|upgrade|price target|cramer)\b",
    re.IGNORECASE,
)

_EARNINGS_TOPIC_RE = re.compile(
    r"\b(?:eps|earnings|q[1-4]\b|fy\d{2,4}|fiscal\s+(?:first|second|third|fourth)|"
    r"quarterly results|financial results|beats?\b|misses?\b|sales\s+\$|revenue\s+\$)\b",
    re.IGNORECASE,
)

_EPS_NUM = r"(?:\$?\([-+]?\$?\d+(?:\.\d+)?\)|[-+]?\$?[-+]?\d+(?:\.\d+)?)"

_EPS_VS_RE = re.compile(
    rf"\b(?:adj\.?\s*|adjusted\s+|non[- ]gaap\s+|gaap\s+|diluted\s+)?eps\s+"
    rf"(?:of\s+)?(?P<act>{_EPS_NUM})\s+"
    rf"(?P<verb>beats?|tops?|exceeds?|misses?|below|trails?|in[- ]line(?:\s+with)?|matches?|vs\.?)\s+"
    rf"(?P<est>{_EPS_NUM})\s*(?:est\.?|estimate|consensus)?",
    re.IGNORECASE,
)

_EPS_BY_RE = re.compile(
    rf"\b(?:adj\.?\s*|adjusted\s+|non[- ]gaap\s+|gaap\s+)?eps\s+"
    rf"(?:of\s+)?(?P<act>{_EPS_NUM})\s+"
    rf"(?P<verb>beats?|misses?)\s+by\s+(?P<diff>\$?\d+(?:\.\d+)?)",
    re.IGNORECASE,
)

_REV_VS_RE = re.compile(
    r"\b(?:sales|revenue|revenues)\s+(?:of\s+)?(?P<act>\$?\d+(?:\.\d+)?\s*[KMBT])\s+"
    r"(?P<verb>beats?|tops?|exceeds?|misses?|below|trails?|in[- ]line(?:\s+with)?|matches?|vs\.?)\s+"
    r"(?P<est>\$?\d+(?:\.\d+)?\s*[KMBT])\s*(?:est\.?|estimate|consensus)?",
    re.IGNORECASE,
)

_QUARTER_RE = re.compile(r"\b(Q[1-4](?:\s*FY?\d{2,4})?|FY\d{2,4})\b", re.IGNORECASE)

_SIX_K_EARNINGS_RE = re.compile(
    r"\b(?:earnings|financial results|quarterly results|interim results|half[- ]year results|"
    r"first quarter|second quarter|third quarter|fourth quarter|q[1-4]\s*20\d{2}|press release)\b",
    re.IGNORECASE,
)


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


def normalize_symbol(raw: str) -> tuple[str, str]:
    """Return (bare_symbol, tv_exchange_or_empty) for inputs like 'NASDAQ:MU' or 'mu'."""
    text = str(raw or "").strip().upper()
    if not text:
        return "", ""
    if ":" in text:
        exch, sym = text.split(":", 1)
        exch = re.sub(r"[^A-Z0-9_]", "", exch)
        sym = re.sub(r"[^A-Z0-9.\-]", "", sym)
        return sym, exch
    sym = re.sub(r"[^A-Z0-9.\-]", "", text)
    return sym, ""


def _parse_money_float(raw: str) -> float | None:
    s = str(raw or "").strip()
    if not s:
        return None
    neg = False
    if s.startswith("$(") and s.endswith(")"):
        neg = True
        s = s[2:-1].strip()
    elif s.startswith("(") and s.endswith(")"):
        neg = True
        s = s[1:-1].strip()
    s = s.replace("$", "").replace(",", "").strip()
    if not s:
        return None
    mult = 1.0
    suffix = s[-1].upper()
    if suffix in ("K", "M", "B", "T"):
        mult = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}[suffix]
        s = s[:-1].strip()
    try:
        val = float(s) * mult
    except ValueError:
        return None
    if not math.isfinite(val):
        return None
    return -abs(val) if neg else val


def _classify_verb(verb: str, actual: float | None, estimate: float | None) -> str:
    low = str(verb or "").strip().lower()
    if any(low.startswith(k) for k in ("beat", "top", "exceed")):
        return "beat"
    if any(low.startswith(k) for k in ("miss", "below", "trail")):
        return "miss"
    if any(low.startswith(k) for k in ("in-line", "in line", "match")):
        return "inline"
    if actual is not None and estimate is not None:
        if actual > estimate + 1e-6:
            return "beat"
        if actual < estimate - 1e-6:
            return "miss"
        return "inline"
    return ""


def _safe_float(raw: Any) -> float | None:
    if raw is None or isinstance(raw, bool):
        return None
    try:
        v = float(raw)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def _parse_iso_epoch(raw: str) -> float | None:
    text = str(raw or "").strip()
    if not text:
        return None
    try:
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        return None


def _format_et_date(ts: float | None) -> str:
    if not ts or not math.isfinite(ts):
        return ""
    try:
        return datetime.fromtimestamp(ts, tz=NY_TZ).strftime("%Y-%m-%d")
    except Exception:
        return ""


def _infer_session(tv_time_code: Any, ts: float | None) -> str:
    """Resolve BMO/AMC conservatively from TradingView time code or non-midnight ET timestamp."""
    if tv_time_code == 1:
        return "AMC"
    if tv_time_code == -1:
        return "BMO"
    if ts and math.isfinite(ts):
        try:
            dt = datetime.fromtimestamp(ts, tz=NY_TZ)
            # Midnight (00:00) or UTC midnight (19:00/20:00 ET) placeholders are date-only
            utc_dt = datetime.fromtimestamp(ts, tz=timezone.utc)
            if utc_dt.hour == 0 and utc_dt.minute == 0 and utc_dt.second == 0:
                return ""
            if dt.hour == 0 and dt.minute == 0:
                return ""
            mins = dt.hour * 60 + dt.minute
            if mins < 9 * 60 + 30:
                return "BMO"
            if mins >= 16 * 60:
                return "AMC"
        except Exception:
            return ""
    return ""


def parse_wire_earnings_flashes(
    news_items: list[dict[str, Any]] | None,
    *,
    symbol: str = "",
    now_ts: float | None = None,
    recency_hours: int = 12,
) -> list[dict[str, Any]]:
    """Conservatively parse unambiguous earnings-release headlines from existing Wire items.

    Never guesses on preview/commentary headlines. Extracts EPS/Revenue actual vs. estimate
    only when explicitly printed in the headline text.
    """
    if not news_items or not isinstance(news_items, list):
        return []
    now = float(now_ts if now_ts is not None else time.time())
    window_sec = max(1, min(168, int(recency_hours or 12))) * 3600
    max_lookback_sec = max(window_sec, 14 * 86400)
    bare_sym = normalize_symbol(symbol)[0]

    flashes: list[dict[str, Any]] = []
    for item in news_items:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        if _PREVIEW_EXCLUSION_RE.search(title):
            continue
        if not _EARNINGS_TOPIC_RE.search(title):
            continue

        pub = _safe_float(item.get("published"))
        if pub is not None and (now - pub) > max_lookback_sec:
            continue

        eps_act: float | None = None
        eps_est: float | None = None
        eps_out = ""
        m_eps = _EPS_VS_RE.search(title)
        if m_eps:
            eps_act = _parse_money_float(m_eps.group("act"))
            eps_est = _parse_money_float(m_eps.group("est"))
            eps_out = _classify_verb(m_eps.group("verb"), eps_act, eps_est)
        else:
            m_by = _EPS_BY_RE.search(title)
            if m_by:
                eps_act = _parse_money_float(m_by.group("act"))
                diff = _parse_money_float(m_by.group("diff"))
                eps_out = _classify_verb(m_by.group("verb"), eps_act, None)
                if eps_act is not None and diff is not None:
                    if eps_out == "beat":
                        eps_est = round(eps_act - diff, 4)
                    elif eps_out == "miss":
                        eps_est = round(eps_act + diff, 4)

        rev_act: float | None = None
        rev_est: float | None = None
        rev_out = ""
        m_rev = _REV_VS_RE.search(title)
        if m_rev:
            rev_act = _parse_money_float(m_rev.group("act"))
            rev_est = _parse_money_float(m_rev.group("est"))
            rev_out = _classify_verb(m_rev.group("verb"), rev_act, rev_est)

        has_numbers = (eps_act is not None) or (rev_act is not None)
        is_direct_release = bool(
            has_numbers
            or re.search(
                r"\b(?:reports?\s+(?:q[1-4]|first|second|third|fourth|fiscal|full[- ]year|quarterly)\s+.*?(?:results|earnings)|"
                r"announces?\s+(?:q[1-4]|quarterly|fiscal)\s+.*?(?:results|earnings))\b",
                title,
                re.IGNORECASE,
            )
        )
        if not is_direct_release:
            continue

        q_match = _QUARTER_RE.search(title)
        in_window = bool(pub is not None and 0 <= (now - pub) <= window_sec)
        url = _safe_http_url(item.get("link") or item.get("url") or "")
        flashes.append({
            "id": str(item.get("id") or ""),
            "symbol": bare_sym,
            "title": title,
            "provider": str(item.get("provider") or "Wire").strip() or "Wire",
            "published": pub,
            "in_window": in_window,
            "quarter": q_match.group(1).upper() if q_match else "",
            "has_numbers": has_numbers,
            "eps_actual": eps_act,
            "eps_estimate": eps_est,
            "eps_outcome": eps_out,
            "revenue_actual": rev_act,
            "revenue_estimate": rev_est,
            "revenue_outcome": rev_out,
            "url": url,
        })

    flashes.sort(key=lambda f: (bool(f.get("has_numbers")), f.get("published") or 0.0), reverse=True)
    return flashes[:8]


def compute_window_state(
    *,
    now_ts: float,
    recency_hours: int,
    latest_release_ts: float | None,
    next_report_ts: float | None,
    next_session: str = "",
    actual_reported: bool = False,
    eps_outcome: str = "",
    has_recent_8k_202: bool = False,
    has_recent_wire_flash: bool = False,
) -> dict[str, Any]:
    """Compute deterministic window highlight state strictly against news.recency_hours & ET."""
    hours = max(1, min(168, int(recency_hours or 12)))
    window_sec = hours * 3600.0

    release_age_sec: int | None = None
    if latest_release_ts is not None and math.isfinite(latest_release_ts):
        delta = now_ts - latest_release_ts
        if -300.0 <= delta <= window_sec:
            release_age_sec = max(0, int(round(delta)))

    if release_age_sec is not None and (actual_reported or has_recent_8k_202 or has_recent_wire_flash):
        if actual_reported and eps_outcome == "beat":
            kind = "beat"
            badge = "BEAT"
            tip = f"Earnings BEAT released within {hours}h window"
        elif actual_reported and eps_outcome == "miss":
            kind = "miss"
            badge = "MISS"
            tip = f"Earnings MISS released within {hours}h window"
        elif has_recent_8k_202:
            kind = "released"
            badge = "8-K 2.02"
            tip = f"SEC Form 8-K Item 2.02 filed within {hours}h window"
        else:
            kind = "released"
            badge = "NEW"
            tip = f"Earnings release detected within {hours}h window"
        return {
            "state": "released_recent",
            "highlight": True,
            "badge_kind": kind,
            "badge_text": badge,
            "tooltip": tip,
            "recency_hours": hours,
            "release_age_sec": release_age_sec,
            "due_in_sec": None,
        }

    # Check if next scheduled earnings is today in America/New_York OR within recency_hours ahead
    if next_report_ts is not None and math.isfinite(next_report_ts):
        due_delta = next_report_ts - now_ts
        now_et_date = datetime.fromtimestamp(now_ts, tz=NY_TZ).date()
        next_et_date = datetime.fromtimestamp(next_report_ts, tz=NY_TZ).date()
        is_today = next_et_date == now_et_date
        is_within_ahead = 0.0 <= due_delta <= window_sec
        if is_today or is_within_ahead:
            sess = str(next_session or "").upper()
            if sess in ("BMO", "AMC"):
                badge = f"DUE {sess}"
            elif is_today:
                badge = "TODAY"
            else:
                hrs_left = max(1, int(math.ceil(due_delta / 3600.0)))
                badge = f"IN {hrs_left}H" if hrs_left < 24 else f"IN {max(1, int(round(hrs_left / 24.0)))}D"
            return {
                "state": "due_soon",
                "highlight": True,
                "badge_kind": "due",
                "badge_text": badge,
                "tooltip": f"Earnings scheduled {next_et_date.isoformat()}{' (' + sess + ')' if sess else ''} — within {hours}h window",
                "recency_hours": hours,
                "release_age_sec": None,
                "due_in_sec": max(0, int(round(due_delta))),
            }
        if due_delta > 0:
            return {
                "state": "upcoming",
                "highlight": False,
                "badge_kind": "",
                "badge_text": "",
                "tooltip": f"Next scheduled earnings: {next_et_date.isoformat()}",
                "recency_hours": hours,
                "release_age_sec": None,
                "due_in_sec": int(round(due_delta)),
            }

    return {
        "state": "none",
        "highlight": False,
        "badge_kind": "",
        "badge_text": "",
        "tooltip": "No earnings due or released inside active news window",
        "recency_hours": hours,
        "release_age_sec": None,
        "due_in_sec": None,
    }


def _compute_surprise_pct(actual: float | None, estimate: float | None) -> float | None:
    if actual is None or estimate is None or abs(estimate) < 1e-9:
        return None
    return round(((actual - estimate) / abs(estimate)) * 100.0, 2)


class EarningsService:
    """Pure-Python zero-key Earnings service with bounded adaptive LRU cache."""

    def __init__(
        self,
        *,
        app_dir: Path | None = None,
        tv_scan_url: str = TV_SCAN_URL,
        sec_cik_url: str = SEC_CIK_MAP_URL,
        sec_submissions_tmpl: str = SEC_SUBMISSIONS_TMPL,
        sec_index_tmpl: str = SEC_INDEX_TMPL,
        sec_archive_tmpl: str = SEC_ARCHIVE_TMPL,
        now_fn: Callable[[], float] | None = None,
        max_cache: int = 200,
    ) -> None:
        self._app_dir = Path(app_dir) if app_dir is not None else None
        self._tv_scan_url = tv_scan_url
        self._sec_cik_url = sec_cik_url
        self._sec_submissions_tmpl = sec_submissions_tmpl
        self._sec_index_tmpl = sec_index_tmpl
        self._sec_archive_tmpl = sec_archive_tmpl
        self._now = now_fn or time.time
        self._max_cache = max(16, int(max_cache))

        self._lock = threading.RLock()
        self._sec_pace_lock = threading.Lock()
        self._last_sec_req = 0.0
        self._cache: OrderedDict[str, tuple[float, float, dict[str, Any]]] = OrderedDict()
        self._cik_map: dict[str, str] = {}
        self._cik_loaded_at = 0.0

        ver = get_version()
        self._sec_ua = f"NewsAlerts/{ver} (theforgingcompany-info@lekars.com)"
        self._tv_ua = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        )

    def _sec_get(self, url: str, timeout: float = 8.0) -> requests.Response:
        # Respect SEC EDGAR fair-access guideline (<= 10 req/s)
        with self._sec_pace_lock:
            now = time.monotonic()
            wait = 0.14 - (now - self._last_sec_req)
            if wait > 0:
                time.sleep(wait)
            self._last_sec_req = time.monotonic()
        return requests.get(
            url,
            headers={
                "User-Agent": self._sec_ua,
                "Accept": "application/json",
                "Accept-Encoding": "gzip, deflate",
            },
            timeout=timeout,
        )

    def _cik_cache_path(self) -> Path | None:
        if self._app_dir is None:
            return None
        return self._app_dir / "sec_cik_cache.json"

    def _load_cik_map(self) -> dict[str, str]:
        now = self._now()
        with self._lock:
            if self._cik_map and (now - self._cik_loaded_at) < 86400.0:
                return self._cik_map

        # Try local disk cache first (24h TTL)
        cache_path = self._cik_cache_path()
        if cache_path and cache_path.is_file():
            try:
                raw = json.loads(cache_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    saved_at = float(raw.get("saved_at") or 0.0)
                    mapping = raw.get("tickers")
                    if isinstance(mapping, dict) and mapping and (now - saved_at) < 86400.0:
                        with self._lock:
                            self._cik_map = {str(k).upper(): str(v) for k, v in mapping.items()}
                            self._cik_loaded_at = saved_at
                            return self._cik_map
            except Exception:
                pass

        # Fetch fresh from SEC EDGAR
        try:
            r = self._sec_get(self._sec_cik_url, timeout=10.0)
            if r.status_code != 200:
                return self._cik_map
            data = r.json()
            mapping: dict[str, str] = {}
            if isinstance(data, dict):
                for entry in data.values():
                    if not isinstance(entry, dict):
                        continue
                    t = str(entry.get("ticker") or "").strip().upper()
                    c = entry.get("cik_str")
                    if t and c is not None:
                        try:
                            mapping[t] = f"{int(c):010d}"
                        except (TypeError, ValueError):
                            continue
            if mapping:
                with self._lock:
                    self._cik_map = mapping
                    self._cik_loaded_at = now
                if cache_path:
                    try:
                        cache_path.parent.mkdir(parents=True, exist_ok=True)
                        tmp = cache_path.with_suffix(".tmp")
                        tmp.write_text(
                            json.dumps({"saved_at": now, "tickers": mapping}),
                            encoding="utf-8",
                        )
                        tmp.replace(cache_path)
                    except Exception:
                        pass
        except Exception as exc:
            log.debug("SEC CIK map fetch failed: %s", exc)
        return self._cik_map

    def resolve_cik(self, symbol: str) -> str:
        bare = normalize_symbol(symbol)[0]
        if not bare:
            return ""
        cmap = self._load_cik_map()
        if bare in cmap:
            return cmap[bare]
        alt_dash = bare.replace(".", "-")
        if alt_dash in cmap:
            return cmap[alt_dash]
        alt_dot = bare.replace("-", ".")
        return cmap.get(alt_dot, "")

    def _fetch_tv_earnings(self, symbol: str, exchange: str = "") -> tuple[dict[str, Any] | None, str]:
        candidates = [f"{exchange}:{symbol}"] if exchange else [f"NASDAQ:{symbol}", f"NYSE:{symbol}", f"AMEX:{symbol}"]
        try:
            r = requests.post(
                self._tv_scan_url,
                json={"symbols": {"tickers": candidates}, "columns": TV_EARNINGS_COLUMNS},
                headers={
                    "User-Agent": self._tv_ua,
                    "Origin": "https://www.tradingview.com",
                    "Referer": "https://www.tradingview.com/",
                    "Accept": "application/json",
                },
                timeout=8.0,
            )
            if r.status_code != 200:
                return None, f"TradingView HTTP {r.status_code}"
            rows = r.json().get("data") or []
            if not rows:
                return None, ""
            first = rows[0]
            vals = first.get("d") or []
            row = dict(zip(TV_EARNINGS_COLUMNS, vals))
            last_ts = _safe_float(row.get("earnings_release_date")) or _safe_float(row.get("earnings_release_trading_date_fq"))
            next_ts = _safe_float(row.get("earnings_release_next_date")) or _safe_float(row.get("earnings_release_next_trading_date_fq"))
            last_sess = _infer_session(row.get("earnings_release_time"), last_ts)
            next_sess = _infer_session(row.get("earnings_release_next_time"), next_ts)
            return {
                "tv_ticker": str(first.get("s") or candidates[0]),
                "company": str(row.get("description") or "").strip(),
                "last_release_ts": last_ts,
                "last_release_date": _format_et_date(last_ts),
                "last_session": last_sess,
                "next_report_ts": next_ts,
                "next_report_date": _format_et_date(next_ts),
                "next_session": next_sess,
                "eps_actual_fq": _safe_float(row.get("earnings_per_share_fq")),
                "eps_diluted_fq": _safe_float(row.get("earnings_per_share_diluted_fq")),
                "eps_forecast_fq": _safe_float(row.get("earnings_per_share_forecast_fq")),
                "eps_forecast_next_fq": _safe_float(row.get("earnings_per_share_forecast_next_fq")),
                "revenue_actual_fq": _safe_float(row.get("total_revenue_fq")),
                "revenue_forecast_fq": _safe_float(row.get("revenue_forecast_fq")),
                "revenue_forecast_next_fq": _safe_float(row.get("revenue_forecast_next_fq")),
            }, ""
        except Exception as exc:
            log.debug("TV earnings fetch failed for %s: %s", symbol, exc)
            return None, f"TradingView unavailable ({type(exc).__name__})"

    def _resolve_ex99_url(self, cik_str: str, accession: str) -> str:
        """Resolve official EX-99.1 earnings press release exhibit URL for an 8-K/6-K filing."""
        if not cik_str or not accession:
            return ""
        try:
            cik_int = str(int(cik_str))
            acc_nodash = accession.replace("-", "")
            idx_url = self._sec_index_tmpl.format(cik_int=cik_int, acc_nodash=acc_nodash)
            r = self._sec_get(idx_url, timeout=6.0)
            if r.status_code != 200:
                return ""
            items = (r.json().get("directory") or {}).get("item") or []
            best = ""
            for it in items:
                name = str(it.get("name") or "").strip()
                low = name.lower()
                if not low.endswith((".htm", ".html")):
                    continue
                if "99-1" in low or "99_1" in low or "99.1" in low or "ex991" in low or "ex99" in low or "pressrelease" in low:
                    best = name
                    break
            if not best:
                return ""
            return _safe_http_url(self._sec_archive_tmpl.format(cik_int=cik_int, acc_nodash=acc_nodash, doc=best))
        except Exception:
            return ""

    def _fetch_sec_earnings_filings(self, symbol: str) -> tuple[list[dict[str, Any]], str, str]:
        """Fetch latest 8-K Item 2.02 and earnings 6-K filings from SEC EDGAR data.sec.gov."""
        cik = self.resolve_cik(symbol)
        if not cik:
            return [], "", ""
        try:
            sub_url = self._sec_submissions_tmpl.format(cik=cik)
            r = self._sec_get(sub_url, timeout=8.0)
            if r.status_code != 200:
                return [], cik, f"SEC EDGAR HTTP {r.status_code}"
            body = r.json()
            rec = (body.get("filings") or {}).get("recent") or {}
            forms = rec.get("form") or []
            items_list = rec.get("items") or []
            dates = rec.get("filingDate") or []
            report_dates = rec.get("reportDate") or []
            acc_dts = rec.get("acceptanceDateTime") or []
            accs = rec.get("accessionNumber") or []
            prim_docs = rec.get("primaryDocument") or []
            prim_descs = rec.get("primaryDocDescription") or []

            cik_int = str(int(cik))
            filings: list[dict[str, Any]] = []
            for i, form_raw in enumerate(forms[:160]):
                form = str(form_raw or "").strip().upper()
                raw_items = items_list[i] if i < len(items_list) else []
                if isinstance(raw_items, str):
                    item_tokens = [tok.strip() for tok in raw_items.split(",") if tok.strip()]
                elif isinstance(raw_items, list):
                    item_tokens = [str(tok).strip() for tok in raw_items if str(tok).strip()]
                else:
                    item_tokens = []

                desc = str(prim_descs[i] if i < len(prim_descs) else "").strip()
                pdoc = str(prim_docs[i] if i < len(prim_docs) else "").strip()

                is_8k_202 = form in ("8-K", "8-K/A") and ("2.02" in item_tokens)
                is_6k_earn = form in ("6-K", "6-K/A") and bool(
                    _SIX_K_EARNINGS_RE.search(f"{desc} {pdoc}")
                )
                if not (is_8k_202 or is_6k_earn):
                    continue

                acc = str(accs[i] if i < len(accs) else "").strip()
                acc_nodash = acc.replace("-", "")
                fdate = str(dates[i] if i < len(dates) else "").strip()
                rdate = str(report_dates[i] if i < len(report_dates) else "").strip()
                acc_iso = str(acc_dts[i] if i < len(acc_dts) else "").strip()
                acc_ts = _parse_iso_epoch(acc_iso)
                sec_url = _safe_http_url(
                    self._sec_archive_tmpl.format(cik_int=cik_int, acc_nodash=acc_nodash, doc=pdoc)
                    if (acc_nodash and pdoc)
                    else ""
                )
                filings.append({
                    "form": form,
                    "items": item_tokens,
                    "is_8k_202": is_8k_202,
                    "filing_date": fdate,
                    "report_date": rdate,
                    "acceptance_datetime": acc_iso,
                    "acceptance_ts": acc_ts,
                    "accession": acc,
                    "description": (
                        desc
                        if (desc and desc.upper() not in (form, "8-K", "8-K/A", "6-K", "6-K/A"))
                        else ("Item 2.02 Results of Operations" if is_8k_202 else "Earnings Release")
                    ),
                    "sec_url": sec_url,
                    "ex99_url": "",
                })
                if len(filings) >= 6:
                    break

            # Resolve official EX-99.1 press release exhibit for the most recent filing (1 lightweight call)
            if filings:
                filings[0]["ex99_url"] = self._resolve_ex99_url(cik, filings[0]["accession"])
            return filings, cik, ""
        except Exception as exc:
            log.debug("SEC EDGAR earnings fetch failed for %s: %s", symbol, exc)
            return [], cik, f"SEC EDGAR unavailable ({type(exc).__name__})"

    def get_earnings(
        self,
        ticker: str,
        *,
        recency_hours: int = 12,
        news_items: list[dict[str, Any]] | None = None,
        force: bool = False,
    ) -> dict[str, Any]:
        """Return normalized, JSON-serializable zero-key earnings payload for a US ticker."""
        bare, exch = normalize_symbol(ticker)
        if not bare:
            return {"ok": False, "ticker": "", "error": "Invalid ticker symbol"}

        now = self._now()
        hours = max(1, min(168, int(recency_hours or 12)))
        cache_key = f"{bare}|{hours}"

        if not force:
            with self._lock:
                hit = self._cache.get(cache_key)
                if hit is not None:
                    saved_at, ttl_s, payload = hit
                    if (now - saved_at) < ttl_s:
                        self._cache.move_to_end(cache_key)
                        out = dict(payload)
                        out["cached"] = True
                        # Re-apply live wire flashes on top of cached TV/SEC baseline (0 network cost)
                        if news_items is not None:
                            out = self._apply_wire_flashes(out, news_items, bare, now, hours)
                        return out

        tv_data, tv_err = self._fetch_tv_earnings(bare, exch)
        sec_filings, cik, sec_err = self._fetch_sec_earnings_filings(bare)
        errors = [e for e in (tv_err, sec_err) if e]

        sources_used: list[str] = []
        if tv_data:
            sources_used.append("TradingView")
        if sec_filings:
            sources_used.append("SEC EDGAR")

        latest_sec = sec_filings[0] if sec_filings else None
        sec_ts = latest_sec.get("acceptance_ts") if latest_sec else None
        tv_last_ts = tv_data.get("last_release_ts") if tv_data else None
        tv_next_ts = tv_data.get("next_report_ts") if tv_data else None

        # Choose freshest known release timestamp (prefer SEC acceptance_ts when within 4 days of TV date or newer)
        latest_release_ts = tv_last_ts
        if sec_ts is not None:
            if latest_release_ts is None or sec_ts > latest_release_ts or abs(sec_ts - latest_release_ts) <= 4 * 86400:
                latest_release_ts = sec_ts

        # Determine if TV's quarterly actuals correspond to the latest release (never fabricate actuals when blank)
        eps_actual = tv_data.get("eps_actual_fq") if tv_data else None
        eps_est = tv_data.get("eps_forecast_fq") if tv_data else None
        rev_actual = tv_data.get("revenue_actual_fq") if tv_data else None
        rev_est = tv_data.get("revenue_forecast_fq") if tv_data else None

        # If a brand-new SEC 8-K 2.02 landed >20 days after TV's last_release_ts, TV actuals are stale (prior quarter!)
        tv_actuals_stale = bool(
            sec_ts is not None
            and tv_last_ts is not None
            and (sec_ts - tv_last_ts) > 20 * 86400
        )
        if tv_actuals_stale:
            eps_actual = None
            rev_actual = None
            # Next quarter's forecast on TV is actually the estimate for the quarter just filed
            if tv_data and tv_data.get("eps_forecast_next_fq") is not None:
                eps_est = tv_data.get("eps_forecast_next_fq")
            if tv_data and tv_data.get("revenue_forecast_next_fq") is not None:
                rev_est = tv_data.get("revenue_forecast_next_fq")

        eps_outcome = _classify_verb("", eps_actual, eps_est) if (eps_actual is not None and eps_est is not None) else ""
        rev_outcome = _classify_verb("", rev_actual, rev_est) if (rev_actual is not None and rev_est is not None) else ""

        actual_reported = bool(eps_actual is not None or rev_actual is not None)
        has_recent_8k = bool(
            sec_ts is not None and -300.0 <= (now - sec_ts) <= (hours * 3600.0)
        )

        payload: dict[str, Any] = {
            "ok": bool(tv_data or sec_filings or not errors),
            "ticker": bare,
            "tv_ticker": (tv_data or {}).get("tv_ticker") or (f"{exch}:{bare}" if exch else bare),
            "company": (tv_data or {}).get("company") or "",
            "cik": cik,
            "sources": sources_used,
            "errors": errors,
            "cached": False,
            "fetched_at": now,
            "bamsec_url": f"https://www.bamsec.com/search?q={bare}",
            "schedule": {
                "next_report_ts": tv_next_ts,
                "next_report_date": (tv_data or {}).get("next_report_date") or "",
                "next_session": (tv_data or {}).get("next_session") or "",
                "eps_estimate_next": (tv_data or {}).get("eps_forecast_next_fq"),
                "revenue_estimate_next": (tv_data or {}).get("revenue_forecast_next_fq"),
            },
            "latest": {
                "release_ts": latest_release_ts,
                "release_date": _format_et_date(latest_release_ts) or (latest_sec or {}).get("filing_date", ""),
                "session": (tv_data or {}).get("last_session") or _infer_session(None, latest_release_ts),
                "actual_reported": actual_reported,
                "actuals_source": "TradingView" if actual_reported else "",
                "tv_actuals_stale": tv_actuals_stale,
                "eps_actual": eps_actual,
                "eps_estimate": eps_est,
                "eps_surprise_pct": _compute_surprise_pct(eps_actual, eps_est),
                "eps_outcome": eps_outcome,
                "revenue_actual": rev_actual,
                "revenue_estimate": rev_est,
                "revenue_surprise_pct": _compute_surprise_pct(rev_actual, rev_est),
                "revenue_outcome": rev_outcome,
                "sec_filing": latest_sec,
            },
            "wire_flashes": [],
            "sec_filings": sec_filings,
            "window": compute_window_state(
                now_ts=now,
                recency_hours=hours,
                latest_release_ts=latest_release_ts,
                next_report_ts=tv_next_ts,
                next_session=(tv_data or {}).get("next_session") or "",
                actual_reported=actual_reported,
                eps_outcome=eps_outcome,
                has_recent_8k_202=has_recent_8k,
                has_recent_wire_flash=False,
            ),
        }

        if news_items is not None:
            payload = self._apply_wire_flashes(payload, news_items, bare, now, hours)

        # Never cache transient total failures; use 60s intraday TTL near earnings, 30m otherwise
        if payload["ok"] and not errors:
            wstate = payload["window"]["state"]
            ttl_s = 60.0 if wstate in ("released_recent", "due_soon") else 1800.0
            with self._lock:
                self._cache[cache_key] = (now, ttl_s, payload)
                self._cache.move_to_end(cache_key)
                while len(self._cache) > self._max_cache:
                    self._cache.popitem(last=False)

        return payload

    def _apply_wire_flashes(
        self,
        base_payload: dict[str, Any],
        news_items: list[dict[str, Any]],
        bare: str,
        now: float,
        hours: int,
    ) -> dict[str, Any]:
        """Overlay sub-minute Wire News earnings flashes onto the base TV+SEC snapshot."""
        flashes = parse_wire_earnings_flashes(news_items, symbol=bare, now_ts=now, recency_hours=hours)
        if not flashes:
            return base_payload

        out = dict(base_payload)
        out["wire_flashes"] = flashes
        sources = list(out.get("sources") or [])
        if "Wire Flash" not in sources:
            sources.insert(0, "Wire Flash")
        out["sources"] = sources

        latest = dict(out.get("latest") or {})
        top_flash = flashes[0]
        flash_ts = _safe_float(top_flash.get("published"))
        recent_wire = any(bool(f.get("in_window")) for f in flashes)

        # If a fresh wire flash with explicit numbers landed inside window (or newer than TV), promote it!
        cur_rel_ts = _safe_float(latest.get("release_ts"))
        flash_is_newer = bool(
            flash_ts is not None
            and (cur_rel_ts is None or flash_ts > cur_rel_ts - 3600.0)
        )
        if top_flash.get("has_numbers") and (recent_wire or not latest.get("actual_reported") or flash_is_newer):
            if top_flash.get("eps_actual") is not None:
                latest["eps_actual"] = top_flash["eps_actual"]
                if top_flash.get("eps_estimate") is not None:
                    latest["eps_estimate"] = top_flash["eps_estimate"]
                latest["eps_outcome"] = top_flash.get("eps_outcome") or _classify_verb(
                    "", latest.get("eps_actual"), latest.get("eps_estimate")
                )
                latest["eps_surprise_pct"] = _compute_surprise_pct(
                    latest.get("eps_actual"), latest.get("eps_estimate")
                )
                latest["actual_reported"] = True
                latest["actuals_source"] = f"Wire ({top_flash.get('provider') or 'Benzinga'})"
                latest["tv_actuals_stale"] = False
            if top_flash.get("revenue_actual") is not None:
                latest["revenue_actual"] = top_flash["revenue_actual"]
                if top_flash.get("revenue_estimate") is not None:
                    latest["revenue_estimate"] = top_flash["revenue_estimate"]
                latest["revenue_outcome"] = top_flash.get("revenue_outcome") or _classify_verb(
                    "", latest.get("revenue_actual"), latest.get("revenue_estimate")
                )
                latest["revenue_surprise_pct"] = _compute_surprise_pct(
                    latest.get("revenue_actual"), latest.get("revenue_estimate")
                )
                latest["actual_reported"] = True
                if not latest.get("actuals_source"):
                    latest["actuals_source"] = f"Wire ({top_flash.get('provider') or 'Benzinga'})"

        if recent_wire and flash_ts is not None:
            if cur_rel_ts is None or flash_ts > cur_rel_ts:
                latest["release_ts"] = flash_ts
                latest["release_date"] = _format_et_date(flash_ts)
                if not latest.get("session"):
                    latest["session"] = _infer_session(None, flash_ts)

        out["latest"] = latest
        sec_f = latest.get("sec_filing") or {}
        sec_ts = _safe_float(sec_f.get("acceptance_ts"))
        has_recent_8k = bool(sec_ts is not None and -300.0 <= (now - sec_ts) <= (hours * 3600.0))
        sched = out.get("schedule") or {}
        out["window"] = compute_window_state(
            now_ts=now,
            recency_hours=hours,
            latest_release_ts=_safe_float(latest.get("release_ts")),
            next_report_ts=_safe_float(sched.get("next_report_ts")),
            next_session=str(sched.get("next_session") or ""),
            actual_reported=bool(latest.get("actual_reported")),
            eps_outcome=str(latest.get("eps_outcome") or ""),
            has_recent_8k_202=has_recent_8k,
            has_recent_wire_flash=recent_wire,
        )
        return out

    def apply_finnhub_enrichment(
        self,
        base_payload: dict[str, Any],
        finnhub_data: dict[str, Any] | None,
        *,
        recency_hours: int = 12,
    ) -> dict[str, Any]:
        """Overlay optional Finnhub consensus actuals & 4Q surprises onto a zero-key earnings payload."""
        if not base_payload or not isinstance(base_payload, dict):
            return base_payload
        if not finnhub_data or not isinstance(finnhub_data, dict):
            return base_payload
        out = dict(base_payload)
        if not finnhub_data.get("ok"):
            out["finnhub"] = {
                "active": True,
                "ok": False,
                "error": str(finnhub_data.get("error") or "Finnhub earnings unavailable"),
                "rate_limited": bool(finnhub_data.get("rate_limited")),
                "surprises": [],
            }
            return out

        sources = list(out.get("sources") or [])
        if "Finnhub" not in sources:
            sources.append("Finnhub")
        out["sources"] = sources

        latest = dict(out.get("latest") or {})
        sched = dict(out.get("schedule") or {})
        fh_latest = finnhub_data.get("latest_calendar") if isinstance(finnhub_data.get("latest_calendar"), dict) else None
        fh_upcoming = finnhub_data.get("upcoming_calendar") if isinstance(finnhub_data.get("upcoming_calendar"), dict) else None
        surprises = finnhub_data.get("surprises") if isinstance(finnhub_data.get("surprises"), list) else []

        # Promote Finnhub consensus actuals when fresher or when TradingView actuals are missing/stale
        if fh_latest and fh_latest.get("actual_reported"):
            cur_date = str(latest.get("release_date") or "")
            fh_date = str(fh_latest.get("date") or "")
            use_fh = (
                not latest.get("actual_reported")
                or bool(latest.get("tv_actuals_stale"))
                or (fh_date and (not cur_date or fh_date >= cur_date))
            )
            if use_fh:
                if fh_latest.get("eps_actual") is not None:
                    latest["eps_actual"] = fh_latest["eps_actual"]
                    if fh_latest.get("eps_estimate") is not None:
                        latest["eps_estimate"] = fh_latest["eps_estimate"]
                    latest["eps_outcome"] = _classify_verb("", latest.get("eps_actual"), latest.get("eps_estimate"))
                    latest["eps_surprise_pct"] = _compute_surprise_pct(latest.get("eps_actual"), latest.get("eps_estimate"))
                    latest["actual_reported"] = True
                    latest["actuals_source"] = "Finnhub"
                    latest["tv_actuals_stale"] = False
                if fh_latest.get("revenue_actual") is not None:
                    latest["revenue_actual"] = fh_latest["revenue_actual"]
                    if fh_latest.get("revenue_estimate") is not None:
                        latest["revenue_estimate"] = fh_latest["revenue_estimate"]
                    latest["revenue_outcome"] = _classify_verb("", latest.get("revenue_actual"), latest.get("revenue_estimate"))
                    latest["revenue_surprise_pct"] = _compute_surprise_pct(latest.get("revenue_actual"), latest.get("revenue_estimate"))
                    latest["actual_reported"] = True
                    if not latest.get("actuals_source"):
                        latest["actuals_source"] = "Finnhub"
                if fh_date and not cur_date:
                    latest["release_date"] = fh_date
                if fh_latest.get("session") and not latest.get("session"):
                    latest["session"] = fh_latest["session"]

        # Backfill upcoming schedule if TradingView has no upcoming date
        if fh_upcoming and fh_upcoming.get("date") and not sched.get("next_report_date"):
            sched["next_report_date"] = fh_upcoming["date"]
            if fh_upcoming.get("session"):
                sched["next_session"] = fh_upcoming["session"]
            if sched.get("next_report_ts") is None:
                try:
                    d_obj = datetime.strptime(fh_upcoming["date"][:10], "%Y-%m-%d")
                    hr = 8 if fh_upcoming.get("session") == "BMO" else (16 if fh_upcoming.get("session") == "AMC" else 12)
                    sched["next_report_ts"] = d_obj.replace(hour=hr, minute=0, tzinfo=NY_TZ).timestamp()
                except Exception:
                    pass
            if fh_upcoming.get("eps_estimate") is not None and sched.get("eps_estimate_next") is None:
                sched["eps_estimate_next"] = fh_upcoming["eps_estimate"]
            if fh_upcoming.get("revenue_estimate") is not None and sched.get("revenue_estimate_next") is None:
                sched["revenue_estimate_next"] = fh_upcoming["revenue_estimate"]

        out["latest"] = latest
        out["schedule"] = sched
        out["finnhub"] = {
            "active": True,
            "ok": True,
            "cached": bool(finnhub_data.get("cached")),
            "latest_calendar": fh_latest,
            "upcoming_calendar": fh_upcoming,
            "surprises": surprises,
        }

        now = self._now()
        hours = max(1, min(168, int(recency_hours or 12)))
        sec_f = latest.get("sec_filing") or {}
        sec_ts = _safe_float(sec_f.get("acceptance_ts"))
        has_recent_8k = bool(sec_ts is not None and -300.0 <= (now - sec_ts) <= (hours * 3600.0))
        recent_wire = any(bool(f.get("in_window")) for f in (out.get("wire_flashes") or []))
        out["window"] = compute_window_state(
            now_ts=now,
            recency_hours=hours,
            latest_release_ts=_safe_float(latest.get("release_ts")),
            next_report_ts=_safe_float(sched.get("next_report_ts")),
            next_session=str(sched.get("next_session") or ""),
            actual_reported=bool(latest.get("actual_reported")),
            eps_outcome=str(latest.get("eps_outcome") or ""),
            has_recent_8k_202=has_recent_8k,
            has_recent_wire_flash=recent_wire,
        )
        return out
