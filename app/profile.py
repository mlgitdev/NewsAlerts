"""Stock profile & company origin service (TradingView scanner + symbol metadata + Alpaca snapshot)."""
from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timezone
import html as html_lib
import json
import logging
import re
import threading
import time
from typing import Any, Callable
from urllib.parse import urlparse

import requests

from .tv_client import UA

log = logging.getLogger(__name__)

PROFILE_COLUMNS = [
    "name", "description", "logoid", "exchange", "country", "sector", "industry",
    "type", "subtype", "close", "change", "volume", "market_cap_basic",
    "float_shares_outstanding", "total_shares_outstanding_fundamental",
    "number_of_employees", "price_52_week_high", "price_52_week_low",
    "average_volume_10d_calc", "average_volume_30d_calc", "beta_1_year",
    "price_earnings_ttm", "total_revenue", "net_income", "currency",
]

_ISIN_JURISDICTIONS = {
    "US": "United States",
    "KY": "Cayman Islands",
    "VG": "British Virgin Islands",
    "BM": "Bermuda",
    "HK": "Hong Kong",
    "CN": "China",
    "CA": "Canada",
    "IL": "Israel",
    "GB": "United Kingdom",
    "IE": "Ireland",
    "CH": "Switzerland",
    "NL": "Netherlands",
    "SG": "Singapore",
    "AU": "Australia",
    "JP": "Japan",
    "KR": "South Korea",
    "TW": "Taiwan",
    "DE": "Germany",
    "FR": "France",
    "SE": "Sweden",
    "NO": "Norway",
    "DK": "Denmark",
    "MH": "Marshall Islands",
    "LR": "Liberia",
    "PA": "Panama",
    "BR": "Brazil",
    "MX": "Mexico",
    "IN": "India",
    "MY": "Malaysia",
    "GR": "Greece",
    "CY": "Cyprus",
    "LU": "Luxembourg",
}

_US_ALIASES = {"UNITED STATES", "USA", "US", "UNITED STATES OF AMERICA"}


def isin_jurisdiction(isin: str) -> str:
    """Resolve human-readable incorporation jurisdiction from an ISIN's 2-letter prefix."""
    raw = str(isin or "").strip().upper()
    if len(raw) < 2 or not raw[:2].isalpha():
        return ""
    return _ISIN_JURISDICTIONS.get(raw[:2], raw[:2])


def is_foreign_origin(country: str, isin: str = "") -> bool:
    """Return True when a stock's country or ISIN incorporation prefix is outside the United States."""
    c = str(country or "").strip()
    if c and c.upper() not in _US_ALIASES:
        return True
    raw_isin = str(isin or "").strip().upper()
    if len(raw_isin) >= 2 and raw_isin[:2].isalpha() and raw_isin[:2] != "US":
        return True
    return False


def _safe_http_url(url: str) -> str:
    raw = str(url or "").strip()
    if not raw:
        return ""
    try:
        parsed = urlparse(raw)
        if parsed.scheme.lower() in ("http", "https") and parsed.netloc:
            return raw
    except Exception:
        pass
    return ""


def _extract_json_string(text: str, key: str) -> str:
    """Extract a JSON string value for a named key without catastrophic regex backtracking."""
    needle = f'"{key}"'
    pos = text.find(needle)
    while pos != -1:
        colon = text.find(":", pos + len(needle))
        if colon == -1:
            return ""
        i = colon + 1
        n = len(text)
        while i < n and text[i] in " \t\r\n":
            i += 1
        if i < n and text[i] == '"':
            j = i + 1
            escaped = False
            while j < n and j - i < 2000:
                ch = text[j]
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == '"':
                    try:
                        return str(json.loads(text[i : j + 1])).strip()
                    except Exception:
                        return text[i + 1 : j].strip()
                j += 1
        pos = text.find(needle, pos + len(needle))
    return ""


def _extract_summary(text: str) -> str:
    """Extract plain-text company overview from TradingView ast_description or business_description."""
    direct = _extract_json_string(text, "business_description")
    if direct:
        return html_lib.unescape(re.sub(r"<[^>]+>", " ", direct)).strip()[:900]

    anchor = text.find('"ast_description"')
    if anchor != -1:
        brace = text.find("{", anchor)
        if brace != -1:
            snippet = text[brace : brace + 4000]
            # Collect quoted strings inside "children":[...] safely
            ch_idx = snippet.find('"children"')
            if ch_idx != -1:
                lb = snippet.find("[", ch_idx)
                rb = snippet.find("]", lb + 1) if lb != -1 else -1
                if lb != -1 and rb != -1:
                    try:
                        parts = json.loads(snippet[lb : rb + 1])
                        if isinstance(parts, list):
                            joined = " ".join(str(p).strip() for p in parts if isinstance(p, str) and p.strip())
                            if joined:
                                return html_lib.unescape(re.sub(r"<[^>]+>", " ", joined)).strip()[:900]
                    except Exception:
                        pass
    return ""


def parse_symbol_page_html(raw_html: str) -> dict[str, Any]:
    """Parse company profile fields from TradingView symbol HTML safely."""
    text = str(raw_html or "")
    if not text:
        return {}
    out: dict[str, Any] = {
        "ceo": _extract_json_string(text, "ceo"),
        "location": _extract_json_string(text, "location"),
        "founded": _extract_json_string(text, "founded"),
        "isin": _extract_json_string(text, "isin_displayed"),
        "cusip": _extract_json_string(text, "cusip"),
        "website": _safe_http_url(_extract_json_string(text, "web_site_url")),
        "summary": _extract_summary(text),
        "exchange_name": "",
        "listed_date": "",
    }
    src2 = text.find('"source2"')
    if src2 != -1:
        sub = text[src2 : src2 + 400]
        out["exchange_name"] = _extract_json_string(sub, "name") or _extract_json_string(sub, "description")
    m_ipo = re.search(r'"first_bar_time_1d"\s*:\s*(\d{9,11})', text)
    if m_ipo:
        try:
            dt = datetime.fromtimestamp(int(m_ipo.group(1)), tz=timezone.utc)
            out["listed_date"] = dt.strftime("%Y-%m-%d")
        except Exception:
            pass
    return out


class StockProfileService:
    """Fetches, enriches, and caches stock profile & origin metadata."""

    def __init__(
        self,
        client,
        borrow=None,
        ttl: float = 900.0,
        max_cache: int = 200,
        fetch_page_fn: Callable[[str, str], str] | None = None,
    ) -> None:
        self.client = client
        self.borrow = borrow
        self.ttl = ttl
        self._max_cache = max_cache
        self._fetch_page_fn = fetch_page_fn or self._default_fetch_page
        self._cache: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()
        self._lock = threading.Lock()

    def _default_fetch_page(self, exchange: str, sym: str) -> str:
        ex = re.sub(r"[^A-Z0-9]", "", str(exchange or "").upper())
        clean_sym = re.sub(r"[^A-Z0-9.\-]", "", str(sym or "").upper())
        if not clean_sym:
            return ""
        slug = f"{ex}-{clean_sym}" if ex else clean_sym
        url = f"https://www.tradingview.com/symbols/{slug}/"
        try:
            r = requests.get(
                url,
                headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"},
                timeout=6,
            )
            if r.status_code == 200:
                return r.text
        except Exception as e:
            log.debug("Symbol page enrichment skipped for %s: %s", slug, e)
        return ""

    def get_profile(self, ticker: str, force: bool = False) -> dict[str, Any]:
        raw_t = str(ticker or "").strip().upper()
        sym = raw_t.split(":")[-1].strip()
        if not sym:
            return {"ok": False, "error": "Empty symbol"}

        now = time.time()
        with self._lock:
            hit = self._cache.get(sym)
            if hit and not force and (now - hit[0] < self.ttl):
                self._cache.move_to_end(sym)
                cached = dict(hit[1])
                if self.borrow is not None:
                    live_borrow = self.borrow.get_status(cached.get("ticker", raw_t), cached.get("float"))
                    if live_borrow and live_borrow.get("status") != "na":
                        cached["borrow"] = live_borrow
                    live_snap = self.borrow.get_snapshot(cached.get("ticker", raw_t))
                    if live_snap:
                        cached["snapshot"] = live_snap
                return cached

        try:
            rows = self.client.scan(
                [{"left": "name", "operation": "equal", "right": sym}],
                "volume",
                True,
                5,
                columns=PROFILE_COLUMNS,
            )
        except Exception as e:
            log.warning("StockProfileService scan failed for %s: %s", sym, e)
            return {"ok": False, "symbol": sym, "ticker": raw_t, "error": str(e)}

        row = next(
            (r for r in rows if str(r.get("name", "")).upper() == sym or str(r.get("ticker", "")).upper() == raw_t),
            rows[0] if rows else None,
        )
        if not row:
            return {"ok": False, "symbol": sym, "ticker": raw_t, "error": f"No profile found for {sym}"}

        resolved_ticker = str(row.get("ticker") or raw_t)
        exchange = str(row.get("exchange") or (resolved_ticker.split(":")[0] if ":" in resolved_ticker else ""))
        country = str(row.get("country") or "").strip()

        page_meta: dict[str, Any] = {}
        try:
            page_html = self._fetch_page_fn(exchange, sym)
            if page_html:
                page_meta = parse_symbol_page_html(page_html)
        except Exception as e:
            log.debug("Profile page parse error for %s: %s", sym, e)

        float_sh = row.get("float_shares_outstanding")
        total_sh = row.get("total_shares_outstanding_fundamental")
        float_pct = None
        if float_sh and total_sh and total_sh > 0:
            float_pct = round(min(100.0, (float(float_sh) / float(total_sh)) * 100.0), 1)

        sec_type = str(row.get("type") or "").lower()
        subtype = str(row.get("subtype") or "").lower()
        if sec_type == "dr":
            security_label = "ADR / Depositary Receipt"
        elif subtype == "common":
            security_label = "Common Stock"
        elif subtype:
            security_label = subtype.replace("_", " ").title()
        else:
            security_label = "Equity"

        isin = page_meta.get("isin", "")
        jurisdiction = isin_jurisdiction(isin)
        foreign = is_foreign_origin(country, isin)

        borrow_info = self.borrow.get_status(resolved_ticker, float_sh) if self.borrow else {"status": "na", "label": "N/A"}
        details = self.borrow.get_details(resolved_ticker) if self.borrow else {}
        snapshot = self.borrow.get_snapshot(resolved_ticker) if self.borrow else {}

        profile: dict[str, Any] = {
            "ok": True,
            "ticker": resolved_ticker,
            "symbol": str(row.get("name") or sym),
            "name": str(row.get("description") or sym),
            "logoid": row.get("logoid"),
            "exchange": exchange,
            "exchange_name": page_meta.get("exchange_name") or exchange,
            "country": country,
            "location": page_meta.get("location") or country,
            "isin": isin,
            "cusip": page_meta.get("cusip", ""),
            "jurisdiction": jurisdiction,
            "is_foreign": foreign,
            "security_type": security_label,
            "sector": str(row.get("sector") or ""),
            "industry": str(row.get("industry") or ""),
            "ceo": page_meta.get("ceo", ""),
            "founded": page_meta.get("founded", ""),
            "listed_date": page_meta.get("listed_date", ""),
            "employees": row.get("number_of_employees"),
            "website": page_meta.get("website", ""),
            "summary": page_meta.get("summary", ""),
            "currency": str(row.get("currency") or "USD"),
            "price": row.get("close"),
            "change": row.get("change"),
            "volume": row.get("volume"),
            "mcap": row.get("market_cap_basic"),
            "float": float_sh,
            "shares_outstanding": total_sh,
            "float_pct": float_pct,
            "high_52w": row.get("price_52_week_high"),
            "low_52w": row.get("price_52_week_low"),
            "avg_vol_10d": row.get("average_volume_10d_calc"),
            "avg_vol_30d": row.get("average_volume_30d_calc"),
            "beta": row.get("beta_1_year"),
            "pe_ttm": row.get("price_earnings_ttm"),
            "revenue": row.get("total_revenue"),
            "net_income": row.get("net_income"),
            "borrow": borrow_info,
            "details": details or {},
            "snapshot": snapshot or {},
        }

        with self._lock:
            self._cache[sym] = (now, profile)
            self._cache.move_to_end(sym)
            while len(self._cache) > self._max_cache:
                self._cache.popitem(last=False)

        return dict(profile)
