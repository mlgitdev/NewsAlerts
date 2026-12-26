"""Opt-in AlphAI intelligence service — SEC 8-K offerings & News Radar (MCP-ready, pure Python).

Zero GUI/WebView or Bottle dependencies so both Bottle HTTP routes and future
NewsAlerts MCP servers (Phase 1 In-App and Phase 2 Headless --mcp) invoke the
exact same service layer.
"""
from __future__ import annotations

from collections import OrderedDict, deque
import copy
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import json
import logging
import math
from pathlib import Path
import re
import threading
import time
from typing import Any, Callable
from zoneinfo import ZoneInfo

import requests

from .config import APP_DIR, find_secrets_file, read_secret_value, save_secret_value
from .version import get_version

log = logging.getLogger(__name__)

NY_TZ = ZoneInfo("America/New_York")

ALPHAI_BASE_URL = "https://api.alphai.io"
ALPHAI_SIGNUP_URL = "https://alphai.io/auth/register?returnUrl=%2Faccount%2Fapi-keys"
ALPHAI_DOCS_URL = "https://alphai.io/developers"

TIER_PROFILES: dict[str, dict[str, Any]] = {
    "free": {
        "tier": "free",
        "burst_per_min": 20,
        "daily_limit": 100,
        "soft_daily_cap": 80,
        "page_size": 20,
        "archive_days": 30,
        "radar_poll_sec": 0,
    },
    "basic": {
        "tier": "basic",
        "burst_per_min": 60,
        "daily_limit": 10000,
        "soft_daily_cap": 10000,
        "page_size": 20,
        "archive_days": 90,
        "radar_poll_sec": 300,
    },
    "pro": {
        "tier": "pro",
        "burst_per_min": 150,
        "daily_limit": 100000,
        "soft_daily_cap": 100000,
        "page_size": 50,
        "archive_days": 180,
        "radar_poll_sec": 60,
    },
}

RADAR_WINDOWS = ("4h", "24h")
RADAR_SCOPES = ("market", "watchlist")
RADAR_MARKETS = ("all", "us_equity", "crypto", "international")
RADAR_SENTIMENTS = ("all", "positive", "negative", "mixed")
RADAR_SORTS = ("score", "stories", "model_stories", "sentiment", "sentiment_change")
RADAR_ORDERS = ("desc", "asc")
NEWS_SORTS = ("ingested", "published", "relevance")

_ACCESSION_DIGITS_RE = re.compile(r"[^0-9]")
_ACCESSION_DASHED_IN_STR_RE = re.compile(r"(\d{10})-(\d{2})-(\d{6})")
_ACCESSION_EDGAR_PATH_RE = re.compile(r"/Archives/edgar/data/\d+/(\d{18})(?:/|$)", re.I)
_ACCESSION_BAMSEC_PATH_RE = re.compile(r"/filing/(\d{9,18})(?:/|[?#]|$)", re.I)
_RADAR_TICKER_RE = re.compile(r"^[A-Z0-9\-]{1,20}$")


def recommended_radar_poll_sec(tier: str | None) -> int:
    """Return tier-aligned Radar polling interval in seconds (0 = manual refresh only)."""
    key = str(tier or "free").strip().lower()
    prof = TIER_PROFILES.get(key) or TIER_PROFILES["free"]
    return int(prof.get("radar_poll_sec", 0))


def recommended_news_poll_sec(tier: str | None) -> int:
    """Return tier-aligned AI News live-polling interval in seconds (Free: 0 = manual)."""
    return recommended_radar_poll_sec(tier)


def _normalize_news_sentiment(raw: Any) -> str:
    s = str(raw or "").strip().lower()
    if s in ("positive", "bullish", "pos"):
        return "positive"
    if s in ("negative", "bearish", "neg"):
        return "negative"
    if s in ("mixed", "volatile"):
        return "mixed"
    if s in ("neutral", "none"):
        return "neutral"
    return ""


def _parse_news_article(row: Any, target_ticker: str = "") -> dict[str, Any] | None:
    """Parse an AlphAI /api/news/ item using @makeev's exact enrichment schema.

    Reads `enrichment.relevance_score` (1-10), matches `target_ticker` inside
    `enrichment.ai_trading_insights.ticker_analysis[]`, extracts `summary`,
    `sentiment`, and `confidence` from `impact_analysis`, deduplicates via
    `original.uid`, and strictly validates external URLs to http(s).
    """
    if not isinstance(row, dict):
        return None
    orig = row.get("original") if isinstance(row.get("original"), dict) else {}
    enrich = row.get("enrichment") if isinstance(row.get("enrichment"), dict) else {}
    insights = (
        enrich.get("ai_trading_insights")
        if isinstance(enrich.get("ai_trading_insights"), dict)
        else {}
    )
    ticker_analysis = insights.get("ticker_analysis")
    if not isinstance(ticker_analysis, list):
        ticker_analysis = []

    title = str(
        orig.get("title")
        or orig.get("headline")
        or row.get("title")
        or row.get("headline")
        or ""
    ).strip()
    if not title:
        return None

    url = _sanitize_http_url(orig.get("url") or row.get("url"))
    uid = str(
        orig.get("uid")
        or row.get("uid")
        or row.get("id")
        or url
        or title
    ).strip()

    source = str(
        orig.get("source")
        or orig.get("source_domain")
        or row.get("source")
        or row.get("source_domain")
        or ""
    ).strip()
    source_domain = str(orig.get("source_domain") or row.get("source_domain") or "").strip()
    published_at = str(
        orig.get("published_at")
        or orig.get("time_published")
        or row.get("published_at")
        or row.get("time_published")
        or ""
    ).strip()
    ingested_at = str(orig.get("ingested_at") or row.get("ingested_at") or "").strip()

    rel_raw = _parse_float(enrich.get("relevance_score"))
    if rel_raw is None:
        rel_raw = _parse_float(row.get("relevance_score"))
    relevance_score = max(1, min(10, int(round(rel_raw)))) if rel_raw is not None else None

    target_norm = str(target_ticker or "").split(":")[-1].strip().upper().replace(".", "-")
    mentioned_tickers: list[str] = []
    matched_entry: dict[str, Any] | None = None
    first_entry: dict[str, Any] | None = None

    for entry in ticker_analysis:
        if not isinstance(entry, dict):
            continue
        t_sym = str(entry.get("ticker") or entry.get("symbol") or "").split(":")[-1].strip().upper().replace(".", "-")
        if t_sym and t_sym not in mentioned_tickers:
            mentioned_tickers.append(t_sym)
        if first_entry is None:
            first_entry = entry
        if target_norm and t_sym == target_norm and matched_entry is None:
            matched_entry = entry

    chosen = matched_entry or first_entry or {}
    impact = chosen.get("impact_analysis") if isinstance(chosen.get("impact_analysis"), dict) else {}
    chosen_ticker = str(chosen.get("ticker") or chosen.get("symbol") or target_norm or "").split(":")[-1].strip().upper()

    summary = str(
        impact.get("summary")
        or chosen.get("summary")
        or enrich.get("summary")
        or row.get("summary")
        or ""
    ).strip()
    sentiment = _normalize_news_sentiment(
        impact.get("sentiment")
        or chosen.get("sentiment")
        or enrich.get("sentiment")
    )
    confidence = _parse_float(impact.get("confidence"))
    if confidence is None:
        confidence = _parse_float(chosen.get("confidence"))
    if confidence is not None:
        if confidence > 1.0 and confidence <= 100.0:
            confidence = round(confidence / 100.0, 3)
        confidence = max(0.0, min(1.0, round(confidence, 3)))

    raw_cat = (
        enrich.get("category")
        or enrich.get("catalyst")
        or (row["event"].get("type") if isinstance(row.get("event"), dict) else "")
        or ""
    )
    category = str(raw_cat).strip()

    return {
        "uid": uid,
        "title": title,
        "url": url,
        "source": source,
        "source_domain": source_domain,
        "published_at": published_at,
        "ingested_at": ingested_at,
        "relevance_score": relevance_score,
        "ticker": chosen_ticker,
        "mentioned_tickers": mentioned_tickers[:12],
        "summary": summary,
        "sentiment": sentiment,
        "confidence": confidence,
        "category": category,
    }


def normalize_radar_tickers(
    tickers: list[str] | tuple[str, ...] | str | None,
    *,
    max_chars: int = 16000,
) -> list[str]:
    """Normalize exact US symbols for /api/signals/snapshot/ tickers query param.

    Strips EXCHANGE: prefixes, converts share-class dots to hyphens (BRK.B -> BRK-B),
    deduplicates preserving order, and respects AlphAI's 16,384-char query cap.
    """
    if tickers is None:
        return []
    raw_items: list[str] = []
    if isinstance(tickers, str):
        raw_items = tickers.split(",")
    elif isinstance(tickers, (list, tuple, set)):
        for item in tickers:
            if isinstance(item, str):
                raw_items.extend(item.split(","))
    out: list[str] = []
    seen: set[str] = set()
    total_len = 0
    for item in raw_items:
        sym = str(item or "").split(":")[-1].strip().upper().replace(".", "-")
        if not sym or not _RADAR_TICKER_RE.fullmatch(sym):
            continue
        if sym in seen:
            continue
        added = len(sym) + (1 if out else 0)
        if total_len + added > max_chars:
            break
        seen.add(sym)
        out.append(sym)
        total_len += added
    return out


def _sanitize_http_url(raw: Any) -> str:
    s = str(raw or "").strip()
    if s and s.lower().startswith(("http://", "https://")):
        return s
    return ""


def _parse_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        f = float(val)
        return f if math.isfinite(f) else None
    except (TypeError, ValueError, OverflowError):
        return None


def _tone_from_sentiment(sent_obj: dict[str, Any] | None) -> str:
    """Return 'positive'/'negative'/'mixed', or strictly '' when sent.value is null."""
    if not isinstance(sent_obj, dict):
        return ""
    val = _parse_float(sent_obj.get("value"))
    if val is None:
        return ""
    if val > 0.15:
        return "positive"
    if val < -0.15:
        return "negative"
    return "mixed"


def _parse_radar_row(row: Any) -> dict[str, Any] | None:
    if not isinstance(row, dict):
        return None
    ticker = str(row.get("ticker") or "").strip().upper()
    if not ticker:
        return None
    raw_sent = row.get("sent") if isinstance(row.get("sent"), dict) else {}
    sent_val = _parse_float(raw_sent.get("value"))
    sent_clean = {
        "value": sent_val,
        "usable_stories": _parse_int(raw_sent.get("usable_stories")) or 0,
        "coverage": _parse_float(raw_sent.get("coverage")),
        "reason": str(raw_sent.get("reason") or "").strip() or None,
    }
    raw_ev = row.get("evidence")
    evidence: list[dict[str, Any]] = []
    if isinstance(raw_ev, list):
        for item in raw_ev[:10]:
            if not isinstance(item, dict):
                continue
            title = str(item.get("title") or "").strip()
            if not title:
                continue
            evidence.append({
                "uid": str(item.get("uid") or "").strip(),
                "title": title,
                "url": _sanitize_http_url(item.get("url")),
                "source_domain": str(item.get("source_domain") or "").strip(),
                "time_published": str(item.get("time_published") or "").strip(),
            })
    return {
        "ticker": ticker,
        "name": str(row.get("name") or "").strip(),
        "sector": str(row.get("sector") or "").strip(),
        "market": str(row.get("market") or "").strip(),
        "stories": _parse_int(row.get("stories")) or 0,
        "articles": _parse_int(row.get("articles")) or 0,
        "outlets": _parse_int(row.get("outlets")) or 0,
        "model_stories": _parse_int(row.get("model_stories")) or 0,
        "model_outlets": _parse_int(row.get("model_outlets")) or 0,
        "baseline_stories": _parse_int(row.get("baseline_stories")) or 0,
        "baseline_active_days": _parse_int(row.get("baseline_active_days")) or 0,
        "stories_expected": _parse_float(row.get("stories_expected")),
        "news_z": _parse_float(row.get("news_z")),
        "tail_probability": _parse_float(row.get("tail_probability")),
        "candidate_news_spike": bool(row.get("candidate_news_spike", False)),
        "anomaly_reason": str(row.get("anomaly_reason") or "").strip() or None,
        "sent": sent_clean,
        "sent_delta": _parse_float(row.get("sent_delta")),
        "tone": _tone_from_sentiment(sent_clean),
        "evidence": evidence,
    }


def mask_api_key(key: str | None) -> str:
    """Return a non-sensitive masked preview of an API key."""
    raw = str(key or "").strip()
    if not raw:
        return ""
    if len(raw) <= 8:
        return "*" * len(raw)
    prefix = raw[:6]
    suffix = raw[-4:]
    return f"{prefix}...{suffix}"


def infer_tier_profile(daily_limit: int | None) -> dict[str, Any]:
    """Infer AlphAI plan profile from X-RateLimit-Limit (fallback: Free baseline)."""
    if daily_limit is None or daily_limit <= 0:
        return dict(TIER_PROFILES["free"])
    if daily_limit > 10000:
        p = dict(TIER_PROFILES["pro"])
        p["daily_limit"] = daily_limit
        p["soft_daily_cap"] = daily_limit
        return p
    if daily_limit > 100:
        p = dict(TIER_PROFILES["basic"])
        p["daily_limit"] = daily_limit
        p["soft_daily_cap"] = daily_limit
        return p
    p = dict(TIER_PROFILES["free"])
    p["daily_limit"] = daily_limit
    p["soft_daily_cap"] = max(1, int(daily_limit * 0.8)) if daily_limit >= 10 else daily_limit
    return p


def normalize_accession(raw: str | None) -> str | None:
    """Normalize a canonical or digit-only SEC accession number into 10-2-6 format."""
    if not isinstance(raw, str):
        return None
    digits = _ACCESSION_DIGITS_RE.sub("", raw.strip())
    if len(digits) < 9 or len(digits) > 18:
        return None
    padded = digits.zfill(18)
    return f"{padded[:10]}-{padded[10:12]}-{padded[12:]}"


def extract_accession_digits(raw: str | None) -> str | None:
    """Extract an SEC accession number from a URL or accession string as an 18-digit str.

    Strictly preserves leading zeros (never casts to int), strips dashes, and handles:
    - SEC EDGAR URLs (/Archives/edgar/data/<cik>/<18digits>/... or <10>-<2>-<6>-index.htm)
    - BamSEC URLs (https://www.bamsec.com/filing/<9..18digits>)
    - Canonical dashed (0000950103-26-016962) or dashless 9-18 digit accession strings
    """
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    if not s:
        return None
    m_dashed = _ACCESSION_DASHED_IN_STR_RE.search(s)
    if m_dashed:
        return f"{m_dashed.group(1)}{m_dashed.group(2)}{m_dashed.group(3)}"
    m_edgar = _ACCESSION_EDGAR_PATH_RE.search(s)
    if m_edgar:
        return m_edgar.group(1).zfill(18)
    m_bam = _ACCESSION_BAMSEC_PATH_RE.search(s)
    if m_bam:
        return m_bam.group(1).zfill(18)
    # Plain accession string (only digits and optional dashes)
    if re.fullmatch(r"[0-9\-]{9,20}", s):
        digits = _ACCESSION_DIGITS_RE.sub("", s)
        if 9 <= len(digits) <= 18:
            return digits.zfill(18)
    return None


def _build_insider_role_tags(
    *,
    is_officer: bool = False,
    is_director: bool = False,
    is_ten_percent_owner: bool = False,
    officer_title: str = "",
) -> list[str]:
    tags: list[str] = []
    title = str(officer_title or "").strip()
    if is_officer:
        tags.append(title if title else "Officer")
    if is_director:
        tags.append("Director")
    if is_ten_percent_owner:
        tags.append("10% Owner")
    return tags


def _parse_insider_news_event(row: Any) -> dict[str, Any] | None:
    """Parse an AlphAI /api/news/insider/ Form 4 item (@makeev's Issue #170 contract).

    Tolerates `filing: null`, extracts the 18-digit dashless accession string from
    `original.url`, reads role flags / `transaction_code` / `total_value_usd` from
    `insider`, and reads `relevance_score` (1-10) from `enrichment.relevance_score`.
    """
    if not isinstance(row, dict):
        return None
    orig = row.get("original") if isinstance(row.get("original"), dict) else {}
    enrich = row.get("enrichment") if isinstance(row.get("enrichment"), dict) else {}
    ins = row.get("insider") if isinstance(row.get("insider"), dict) else {}
    filing = row.get("filing") if isinstance(row.get("filing"), dict) else {}

    raw_url = orig.get("url") or row.get("url") or ins.get("url") or filing.get("exhibit_url") or ""
    url = _sanitize_http_url(raw_url)

    acc_digits = (
        extract_accession_digits(str(orig.get("url") or ""))
        or extract_accession_digits(str(ins.get("accession_number") or ins.get("accession") or ""))
        or extract_accession_digits(str(filing.get("accession_number") or ""))
        or extract_accession_digits(str(row.get("url") or ""))
    )

    uid = str(
        orig.get("uid")
        or row.get("uid")
        or row.get("id")
        or (f"{acc_digits}:{ins.get('transaction_code') or ''}:{ins.get('total_value_usd') or ''}" if acc_digits else "")
    ).strip()

    insider_name = str(
        ins.get("insider_name")
        or ins.get("reporting_owner_name")
        or ins.get("owner_name")
        or ins.get("name")
        or ""
    ).strip()
    is_director = bool(ins.get("is_director", False))
    is_officer = bool(ins.get("is_officer", False))
    is_ten_pct = bool(ins.get("is_ten_percent_owner", False))
    officer_title = str(ins.get("insider_title") or ins.get("officer_title") or "").strip()

    tx_code = str(ins.get("transaction_code") or row.get("transaction_code") or "").strip().upper()[:4]
    total_value_usd = _parse_float(ins.get("total_value_usd"))
    if total_value_usd is None:
        total_value_usd = _parse_float(ins.get("value_usd"))
    shares = _parse_float(ins.get("shares") or ins.get("total_shares") or ins.get("transaction_shares"))
    price_per_share = _parse_float(
        ins.get("avg_price_usd")
        or ins.get("price_per_share")
        or ins.get("avg_price")
        or ins.get("price")
    )
    ownership_type = str(
        ins.get("ownership_form")
        or ins.get("ownership_type")
        or ins.get("direct_or_indirect")
        or ""
    ).strip().lower()
    if ownership_type == "d":
        ownership_type = "direct"
    elif ownership_type == "i":
        ownership_type = "indirect"

    rel_raw = _parse_float(enrich.get("relevance_score"))
    if rel_raw is None:
        rel_raw = _parse_float(row.get("relevance_score"))
    relevance_score = max(1, min(10, int(round(rel_raw)))) if rel_raw is not None else None

    title = str(orig.get("title") or row.get("title") or "").strip()
    filed_at = str(ins.get("filed_at") or orig.get("published_at") or row.get("published_at") or "").strip()
    tx_date = str(ins.get("transaction_date") or "").strip()

    if not acc_digits and not uid and not insider_name and not title:
        return None

    return {
        "uid": uid,
        "accession_digits": acc_digits,
        "accession": (
            f"{acc_digits[:10]}-{acc_digits[10:12]}-{acc_digits[12:]}" if acc_digits and len(acc_digits) == 18 else None
        ),
        "title": title,
        "url": url,
        "insider_name": insider_name,
        "is_director": is_director,
        "is_officer": is_officer,
        "is_ten_percent_owner": is_ten_pct,
        "officer_title": officer_title,
        "role_tags": _build_insider_role_tags(
            is_officer=is_officer,
            is_director=is_director,
            is_ten_percent_owner=is_ten_pct,
            officer_title=officer_title,
        ),
        "transaction_code": tx_code,
        "total_value_usd": total_value_usd,
        "shares": shares,
        "price_per_share": price_per_share,
        "ownership_type": ownership_type,
        "transaction_date": tx_date,
        "filed_at": filed_at,
        "date": _format_short_date(tx_date, filed_at),
        "relevance_score": relevance_score,
    }


def _parse_insider_trade_row(row: Any, scores_by_uid: dict[str, dict[str, Any]] | None = None) -> dict[str, Any] | None:
    """Parse an item from /api/symbols/<SYM>/insider-trades/ and join cached news_uid score."""
    if not isinstance(row, dict):
        return None
    ins = row.get("insider") if isinstance(row.get("insider"), dict) else row
    raw_url = row.get("url") or row.get("filing_url") or ins.get("url") or ""
    url = _sanitize_http_url(raw_url)
    acc_digits = (
        extract_accession_digits(str(row.get("accession_number") or row.get("accession") or ""))
        or extract_accession_digits(str(raw_url))
    )

    news_uid = str(row.get("news_uid") or "").strip() or None
    insider_name = str(
        ins.get("insider_name")
        or ins.get("reporting_owner_name")
        or ins.get("owner_name")
        or ins.get("name")
        or row.get("insider_name")
        or ""
    ).strip()
    is_director = bool(ins.get("is_director", row.get("is_director", False)))
    is_officer = bool(ins.get("is_officer", row.get("is_officer", False)))
    is_ten_pct = bool(ins.get("is_ten_percent_owner", row.get("is_ten_percent_owner", False)))
    officer_title = str(
        ins.get("insider_title")
        or row.get("insider_title")
        or ins.get("officer_title")
        or row.get("officer_title")
        or ""
    ).strip()

    tx_code = str(row.get("transaction_code") or ins.get("transaction_code") or "").strip().upper()[:4]
    total_value_usd = _parse_float(row.get("total_value_usd"))
    if total_value_usd is None:
        total_value_usd = _parse_float(ins.get("total_value_usd") or row.get("value_usd"))
    shares = _parse_float(row.get("shares") or row.get("total_shares") or row.get("transaction_shares") or ins.get("shares"))
    price_per_share = _parse_float(
        row.get("avg_price_usd")
        or ins.get("avg_price_usd")
        or row.get("price_per_share")
        or row.get("avg_price")
        or row.get("price")
        or ins.get("price_per_share")
    )
    ownership_type = str(
        row.get("ownership_form")
        or ins.get("ownership_form")
        or row.get("ownership_type")
        or row.get("direct_or_indirect")
        or ins.get("ownership_type")
        or ""
    ).strip().lower()
    if ownership_type == "d":
        ownership_type = "direct"
    elif ownership_type == "i":
        ownership_type = "indirect"

    tx_date = str(row.get("transaction_date") or row.get("date") or "").strip()
    filed_at = str(row.get("filed_at") or row.get("filing_date") or "").strip()

    # Inline relevance_score if upstream provides it, otherwise join via news_uid -> original.uid
    rel_raw = _parse_float(row.get("relevance_score"))
    relevance_score = max(1, min(10, int(round(rel_raw)))) if rel_raw is not None else None
    score_joined = False
    news_title = str(row.get("news_title") or row.get("title") or "").strip()
    news_url = ""

    if news_uid and isinstance(scores_by_uid, dict) and news_uid in scores_by_uid:
        hit = scores_by_uid[news_uid]
        if isinstance(hit, dict):
            if hit.get("relevance_score") is not None:
                relevance_score = int(hit["relevance_score"])
                score_joined = True
            if not news_title and hit.get("title"):
                news_title = str(hit["title"]).strip()
            if hit.get("url"):
                news_url = _sanitize_http_url(hit["url"])
            if not url and news_url:
                url = news_url

    if not insider_name and not tx_code and total_value_usd is None and not acc_digits:
        return None

    return {
        "news_uid": news_uid,
        "accession_digits": acc_digits,
        "accession": (
            f"{acc_digits[:10]}-{acc_digits[10:12]}-{acc_digits[12:]}" if acc_digits and len(acc_digits) == 18 else None
        ),
        "insider_name": insider_name,
        "is_director": is_director,
        "is_officer": is_officer,
        "is_ten_percent_owner": is_ten_pct,
        "officer_title": officer_title,
        "role_tags": _build_insider_role_tags(
            is_officer=is_officer,
            is_director=is_director,
            is_ten_percent_owner=is_ten_pct,
            officer_title=officer_title,
        ),
        "transaction_code": tx_code,
        "total_value_usd": total_value_usd,
        "shares": shares,
        "price_per_share": price_per_share,
        "ownership_type": ownership_type,
        "transaction_date": tx_date,
        "filed_at": filed_at,
        "date": _format_short_date(tx_date, filed_at),
        "url": url,
        "relevance_score": relevance_score,
        "score_joined": score_joined,
        "news_title": news_title,
    }


def apply_alphai_insider_overlay(bamsec_payload: dict[str, Any], insider_payload: dict[str, Any]) -> dict[str, Any]:
    """Attach AlphAI Form 4 insider events (1-to-many by 18-digit dashless accession) onto BamSEC filings.

    Strictly preserves ALL unmatched BamSEC Ownership rows (option exercises M, grants A,
    Form 3/5, SC 13D/13G, Form 144) visible and untouched.
    """
    out = copy.deepcopy(bamsec_payload or {})
    if not isinstance(insider_payload, dict) or not insider_payload.get("ok"):
        return out
    events_by_acc = insider_payload.get("events_by_accession")
    if not isinstance(events_by_acc, dict) or not events_by_acc:
        return out

    def _enrich_item(item: dict[str, Any]) -> None:
        acc_digits = (
            extract_accession_digits(item.get("accession"))
            or extract_accession_digits(item.get("url"))
        )
        if not acc_digits or acc_digits not in events_by_acc:
            return
        evs = events_by_acc[acc_digits]
        if not isinstance(evs, list) or not evs:
            return
        clean_evs = [copy.deepcopy(e) for e in evs if isinstance(e, dict)]
        if not clean_evs:
            return
        scores = [int(e["relevance_score"]) for e in clean_evs if e.get("relevance_score") is not None]
        codes: list[str] = []
        total_val = 0.0
        has_val = False
        for e in clean_evs:
            tc = str(e.get("transaction_code") or "").strip().upper()
            if tc and tc not in codes:
                codes.append(tc)
            val = _parse_float(e.get("total_value_usd"))
            if val is not None:
                total_val += val
                has_val = True
        item["alphai_insider_enriched"] = True
        item["alphai_insider_events"] = clean_evs
        item["alphai_insider_top_score"] = max(scores) if scores else None
        item["alphai_insider_codes"] = codes
        item["alphai_insider_total_value_usd"] = round(total_val, 2) if has_val else None

    for f in out.get("all_filings") or []:
        if isinstance(f, dict):
            _enrich_item(f)
    cats = out.get("categories")
    if isinstance(cats, dict):
        for items in cats.values():
            if isinstance(items, list):
                for f in items:
                    if isinstance(f, dict):
                        _enrich_item(f)
    return out


def _utc_date_str(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%Y-%m-%d")


def _next_utc_midnight(epoch: float) -> int:
    dt = datetime.fromtimestamp(epoch, tz=timezone.utc)
    next_day = datetime(dt.year, dt.month, dt.day, tzinfo=timezone.utc).timestamp() + 86400
    return int(next_day)


def _parse_int(val: Any) -> int | None:
    if val is None or isinstance(val, bool):
        return None
    try:
        return int(str(val).strip())
    except (TypeError, ValueError):
        return None


def _parse_retry_after(raw: str | None, now: float) -> int | None:
    if not raw:
        return None
    s = str(raw).strip()
    if not s:
        return None
    ival = _parse_int(s)
    if ival is not None:
        return max(1, ival)
    try:
        dt = parsedate_to_datetime(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(1, int(dt.timestamp() - now))
    except Exception:
        return None


def _is_offering_event(ev: dict[str, Any]) -> bool:
    if not isinstance(ev, dict):
        return False
    if str(ev.get("type") or "").strip().lower() == "offering":
        return True
    also = ev.get("also")
    if isinstance(also, list):
        for sec in also:
            if isinstance(sec, dict) and str(sec.get("type") or "").strip().lower() == "offering":
                return True
    return False


def _format_alphai_label(stage: str | None) -> str:
    st = str(stage or "").strip().lower()
    if st:
        return f"AlphAI · Offering ({st})"
    return "AlphAI · Offering"


def _format_short_date(event_date: str, filed_at: str) -> str:
    """Format YYYY-MM-DD or ISO-8601 timestamp into MM/DD/YY matching BamSEC rows."""
    raw = (event_date or "").strip() or (filed_at or "").strip()
    if not raw:
        return ""
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", raw)
    if m:
        return f"{m.group(2)}/{m.group(3)}/{m.group(1)[2:]}"
    return raw[:10]


def _filing_url_for_hit(accession: str, exhibit_url: str) -> str:
    """Prefer validated SEC exhibit URL; fall back to canonical BamSEC filing URL."""
    if exhibit_url and exhibit_url.lower().startswith(("http://", "https://")):
        return exhibit_url
    digits = _ACCESSION_DIGITS_RE.sub("", accession or "").lstrip("0")
    if digits:
        return f"https://www.bamsec.com/filing/{digits}"
    return "https://www.sec.gov/edgar/searchedgar/companysearch"


def _synth_alphai_filing(hit: dict[str, Any]) -> dict[str, Any]:
    acc = str(hit.get("accession") or "")
    items = list(hit.get("items") or [])
    items_txt = f"Items {', '.join(items)}" if items else "8-K Offering"
    title = str(hit.get("title") or "").strip() or f"{items_txt} — Securities Offering Disclosure"
    return {
        "category": "News",
        "form": "8-K",
        "group": "news",
        "title": title,
        "date": str(hit.get("date") or _format_short_date(str(hit.get("event_date") or ""), str(hit.get("filed_at") or ""))),
        "url": str(hit.get("url") or _filing_url_for_hit(acc, str(hit.get("exhibit_url") or ""))),
        "accession": acc,
        "offering_related": True,
        "offering_reason": str(hit.get("label") or _format_alphai_label(hit.get("stage"))),
        "alphai_enriched": True,
        "alphai_only": True,
        "alphai_stage": str(hit.get("stage") or ""),
        "alphai_verified": bool(hit.get("verified", False)),
        "alphai_items": items,
        "alphai_summary": str(hit.get("summary") or ""),
        "alphai_exhibit_url": str(hit.get("exhibit_url") or ""),
    }


def apply_alphai_overlay(bamsec_payload: dict[str, Any], alphai_payload: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of BamSEC filings enriched with AlphAI offering hits.

    Strictly preserves every local PR #154 offering_related=True match (including
    8-K/A amendments and 6-K filings) even if AlphAI returns empty or errors.
    Any AlphAI offering 8-K beyond BamSEC's truncated landing-page preview is
    appended cleanly (deduplicated by canonical accession) so +N hits are always visible.
    """
    out = copy.deepcopy(bamsec_payload or {})
    if not isinstance(alphai_payload, dict) or not alphai_payload.get("ok"):
        return out
    matches = alphai_payload.get("matches_by_accession")
    if not isinstance(matches, dict) or not matches:
        return out

    matched_accs: set[str] = set()

    def _enrich_item(item: dict[str, Any]) -> None:
        acc = normalize_accession(item.get("accession"))
        if not acc or acc not in matches:
            return
        hit = matches[acc]
        if not isinstance(hit, dict):
            return
        matched_accs.add(acc)
        item["offering_related"] = True
        item["alphai_enriched"] = True
        item["alphai_stage"] = str(hit.get("stage") or "")
        item["alphai_verified"] = bool(hit.get("verified", False))
        item["alphai_items"] = list(hit.get("items") or [])
        item["alphai_summary"] = str(hit.get("summary") or "")
        item["alphai_exhibit_url"] = str(hit.get("exhibit_url") or "")
        label = str(hit.get("label") or _format_alphai_label(hit.get("stage")))
        existing = str(item.get("offering_reason") or "").strip()
        if not existing:
            item["offering_reason"] = label
        elif "alphai" not in existing.lower():
            item["offering_reason"] = f"{existing} · {label}"

    for f in out.get("all_filings") or []:
        if isinstance(f, dict):
            _enrich_item(f)
    cats = out.get("categories")
    if isinstance(cats, dict):
        for items in cats.values():
            if isinstance(items, list):
                for f in items:
                    if isinstance(f, dict):
                        _enrich_item(f)

    # Surface AlphAI offering 8-Ks beyond BamSEC's truncated preview (deduplicated by accession)
    ordered_hits = alphai_payload.get("matches")
    if not isinstance(ordered_hits, list) or not ordered_hits:
        ordered_hits = [dict(v, accession=k) for k, v in matches.items() if isinstance(v, dict)]

    all_list = out.setdefault("all_filings", [])
    cats_dict = out.setdefault("categories", {})
    added = 0
    for hit in ordered_hits:
        if not isinstance(hit, dict):
            continue
        acc = normalize_accession(hit.get("accession"))
        if not acc or acc in matched_accs:
            continue
        matched_accs.add(acc)
        synth = _synth_alphai_filing(hit)
        all_list.append(synth)
        if isinstance(cats_dict, dict):
            cats_dict.setdefault("News", []).append(copy.deepcopy(synth))
        added += 1
    if added:
        out["total"] = len(all_list)
    return out


class AlphAIService:
    """Thread-safe, rate-limit-guarded AlphAI SEC 8-K offering client."""

    def __init__(
        self,
        *,
        app_dir: Path | None = None,
        base_url: str = ALPHAI_BASE_URL,
        timeout: tuple[float, float] = (3.0, 5.0),
        max_cache: int = 256,
        api_key_override: str | None = None,
        now_fn: Callable[[], float] | None = None,
        burst_override: int | None = None,
    ) -> None:
        self._app_dir = Path(app_dir) if app_dir is not None else APP_DIR
        self._base_url = str(base_url or ALPHAI_BASE_URL).rstrip("/")
        self._timeout = timeout
        self._max_cache = max(16, int(max_cache))
        self._api_key_override = api_key_override
        self._now = now_fn or time.time
        self._burst_override = burst_override

        self._lock = threading.RLock()
        self._cache: OrderedDict[str, tuple[float, float, dict[str, Any]]] = OrderedDict()
        self._radar_cache: OrderedDict[str, tuple[float, float, dict[str, Any]]] = OrderedDict()
        self._max_radar_cache = 64
        self._news_cache: OrderedDict[str, tuple[float, float, dict[str, Any]]] = OrderedDict()
        self._max_news_cache = 128
        self._earnings_cache: OrderedDict[str, tuple[float, float, dict[str, Any]]] = OrderedDict()
        self._max_earnings_cache = 128
        self._insider_news_cache: OrderedDict[str, tuple[float, float, dict[str, Any]]] = OrderedDict()
        self._insider_trades_cache: OrderedDict[str, tuple[float, float, dict[str, Any]]] = OrderedDict()
        self._max_insider_cache = 256
        self._burst_window: deque[float] = deque()
        self._quota_path = self._app_dir / "alphai_quota.json"

        self._state: dict[str, Any] = self._default_quota_state()
        self._load_quota_state()

    def _default_quota_state(self) -> dict[str, Any]:
        now = self._now()
        p = TIER_PROFILES["free"]
        return {
            "utc_date": _utc_date_str(now),
            "tier": p["tier"],
            "burst_per_min": p["burst_per_min"],
            "daily_limit": p["daily_limit"],
            "soft_daily_cap": p["soft_daily_cap"],
            "page_size": p["page_size"],
            "archive_days": p["archive_days"],
            "local_calls_today": 0,
            "upstream_remaining": None,
            "upstream_reset": _next_utc_midnight(now),
            "burst_until": 0.0,
            "daily_exhausted_until": 0.0,
            "last_validated_at": 0.0,
            "last_error": "",
        }

    def _sanitize_quota_state(self, raw: Any) -> dict[str, Any]:
        """Whitelist keys and clamp every field from alphai_quota.json so corrupt JSON never halts boot."""
        base = self._default_quota_state()
        if not isinstance(raw, dict):
            return base
        tier_raw = str(raw.get("tier") or "free").strip().lower()
        prof = TIER_PROFILES.get(tier_raw) or TIER_PROFILES["free"]
        base["tier"] = prof["tier"]

        utc_raw = str(raw.get("utc_date") or "").strip()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", utc_raw):
            base["utc_date"] = utc_raw

        def _clamped_int(key: str, default: int, lo: int, hi: int, *, fallback_below_lo: bool = False) -> int:
            v = _parse_int(raw.get(key))
            if v is None or (fallback_below_lo and v < lo):
                return default
            return max(lo, min(hi, v))

        def _clamped_float(key: str, default: float, lo: float, hi: float) -> float:
            v = _parse_float(raw.get(key))
            return max(lo, min(hi, v)) if v is not None else default

        base["burst_per_min"] = _clamped_int("burst_per_min", prof["burst_per_min"], 1, prof["burst_per_min"], fallback_below_lo=True)
        base["daily_limit"] = _clamped_int("daily_limit", prof["daily_limit"], 1, prof["daily_limit"], fallback_below_lo=True)
        base["soft_daily_cap"] = _clamped_int("soft_daily_cap", prof["soft_daily_cap"], 1, base["daily_limit"], fallback_below_lo=True)
        base["page_size"] = _clamped_int("page_size", prof["page_size"], 1, prof["page_size"], fallback_below_lo=True)
        base["archive_days"] = _clamped_int("archive_days", prof["archive_days"], 1, prof["archive_days"], fallback_below_lo=True)
        base["local_calls_today"] = _clamped_int("local_calls_today", 0, 0, base["daily_limit"])
        rem_v = _parse_int(raw.get("upstream_remaining"))
        base["upstream_remaining"] = max(0, min(base["daily_limit"], rem_v)) if rem_v is not None else None
        base["upstream_reset"] = _clamped_int("upstream_reset", int(base["upstream_reset"]), 0, 4_102_444_800)
        base["burst_until"] = _clamped_float("burst_until", 0.0, 0.0, 4_102_444_800.0)
        base["daily_exhausted_until"] = _clamped_float("daily_exhausted_until", 0.0, 0.0, 4_102_444_800.0)
        base["last_validated_at"] = _clamped_float("last_validated_at", 0.0, 0.0, 4_102_444_800.0)
        err_raw = raw.get("last_error")
        base["last_error"] = str(err_raw).strip()[:300] if isinstance(err_raw, str) else ""
        return base

    def _load_quota_state(self) -> None:
        try:
            if self._quota_path.is_file():
                raw = json.loads(self._quota_path.read_text(encoding="utf-8"))
                self._state = self._sanitize_quota_state(raw)
        except Exception as e:
            log.debug("Unable to read %s: %s", self._quota_path, e)
            self._state = self._default_quota_state()
        self._rollover_if_new_day_locked()

    def _save_quota_state_locked(self) -> None:
        try:
            self._app_dir.mkdir(parents=True, exist_ok=True)
            tmp = self._quota_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self._state, indent=2), encoding="utf-8")
            tmp.replace(self._quota_path)
        except Exception as e:
            log.debug("Unable to persist %s: %s", self._quota_path, e)

    def _rollover_if_new_day_locked(self) -> None:
        now = self._now()
        today = _utc_date_str(now)
        reset_ep = float(self._state.get("upstream_reset") or 0)
        exhausted_until = float(self._state.get("daily_exhausted_until") or 0)
        rolled = False
        if self._state.get("utc_date") != today or (reset_ep > 0 and now >= reset_ep):
            self._state["utc_date"] = today
            self._state["local_calls_today"] = 0
            self._state["upstream_remaining"] = None
            self._state["upstream_reset"] = _next_utc_midnight(now)
            self._state["daily_exhausted_until"] = 0.0
            self._state["last_error"] = ""
            rolled = True
        elif exhausted_until > 0 and now >= exhausted_until:
            self._state["daily_exhausted_until"] = 0.0
            rolled = True
        if rolled:
            self._save_quota_state_locked()

    def get_api_key(self) -> str:
        """Resolve AlphAI API key strictly from override or APP_DIR/keys.toml."""
        if self._api_key_override is not None:
            return str(self._api_key_override).strip()
        # Check explicit app_dir/keys.toml first (isolated tests / custom APP_DIR)
        local_keys = self._app_dir / "keys.toml"
        if local_keys.is_file():
            val = read_secret_value("alphai", "api_key", path=local_keys)
            if val:
                return val
        sec_file = find_secrets_file()
        if sec_file is not None:
            val = read_secret_value("alphai", "api_key", path=sec_file)
            if val:
                return val
        return ""

    def set_api_key(self, api_key: str) -> dict[str, Any]:
        """Persist or clear [alphai].api_key atomically in APP_DIR/keys.toml."""
        cleaned = str(api_key or "").strip()
        with self._lock:
            target = self._app_dir / "keys.toml"
            save_secret_value("alphai", "api_key", cleaned, path=target)
            if self._api_key_override is not None:
                self._api_key_override = cleaned
            # Reset cached ticker, radar & scored-news results and daily exhaustion when key changes
            self._cache.clear()
            self._radar_cache.clear()
            self._news_cache.clear()
            self._earnings_cache.clear()
            self._insider_news_cache.clear()
            self._insider_trades_cache.clear()
            self._state["burst_until"] = 0.0
            self._state["daily_exhausted_until"] = 0.0
            self._state["last_error"] = ""
            if not cleaned:
                p = TIER_PROFILES["free"]
                self._state.update({
                    "tier": p["tier"],
                    "burst_per_min": p["burst_per_min"],
                    "daily_limit": p["daily_limit"],
                    "soft_daily_cap": p["soft_daily_cap"],
                    "page_size": p["page_size"],
                    "archive_days": p["archive_days"],
                    "upstream_remaining": None,
                })
            self._save_quota_state_locked()
            return self.get_status()

    def _effective_daily_cap_locked(self, daily_cap_override: int | None = None) -> int:
        if daily_cap_override is not None and daily_cap_override > 0:
            return int(daily_cap_override)
        return max(1, int(self._state.get("soft_daily_cap") or self._state.get("daily_limit") or 80))

    def _effective_burst_cap_locked(self) -> int:
        if self._burst_override is not None and self._burst_override > 0:
            return int(self._burst_override)
        return max(1, int(self._state.get("burst_per_min") or 20))

    def _prune_burst_window_locked(self, now: float) -> None:
        cutoff = now - 60.0
        while self._burst_window and self._burst_window[0] <= cutoff:
            self._burst_window.popleft()

    def _apply_rate_headers_locked(self, headers: Any, now: float) -> None:
        if not headers:
            return
        lim = _parse_int(headers.get("X-RateLimit-Limit"))
        rem = _parse_int(headers.get("X-RateLimit-Remaining"))
        rst = _parse_int(headers.get("X-RateLimit-Reset"))
        changed = False
        if lim is not None and lim > 0:
            prof = infer_tier_profile(lim)
            self._state["tier"] = prof["tier"]
            self._state["burst_per_min"] = prof["burst_per_min"]
            self._state["daily_limit"] = prof["daily_limit"]
            self._state["soft_daily_cap"] = prof["soft_daily_cap"]
            self._state["page_size"] = prof["page_size"]
            self._state["archive_days"] = prof["archive_days"]
            changed = True
        if rst is not None and rst > 0:
            self._state["upstream_reset"] = rst
            changed = True
        if rem is not None and rem >= 0:
            self._state["upstream_remaining"] = rem
            if rem == 0:
                self._state["daily_exhausted_until"] = float(
                    self._state.get("upstream_reset") or _next_utc_midnight(now)
                )
            changed = True
        if changed:
            self._save_quota_state_locked()

    def get_status(self, daily_cap_override: int | None = None) -> dict[str, Any]:
        """Return safe, non-secret status and quota telemetry for UI & MCP tools."""
        with self._lock:
            self._rollover_if_new_day_locked()
            now = self._now()
            self._prune_burst_window_locked(now)
            key = self.get_api_key()
            eff_cap = self._effective_daily_cap_locked(daily_cap_override)
            daily_limit = int(self._state.get("daily_limit") or 100)
            local_calls = int(self._state.get("local_calls_today") or 0)
            upstream_rem = self._state.get("upstream_remaining")
            local_rem = max(0, eff_cap - local_calls)
            remaining_effective = (
                min(int(upstream_rem), local_rem)
                if upstream_rem is not None
                else local_rem
            )
            burst_wait = max(0, int(round(float(self._state.get("burst_until") or 0.0) - now)))
            daily_paused = bool(
                float(self._state.get("daily_exhausted_until") or 0.0) > now
                or (upstream_rem is not None and int(upstream_rem) <= 0)
                or local_calls >= eff_cap
            )
            reset_epoch = int(self._state.get("upstream_reset") or _next_utc_midnight(now))
            reset_utc = datetime.fromtimestamp(reset_epoch, tz=timezone.utc).strftime("%H:%M UTC")
            return {
                "ok": True,
                "configured": bool(key),
                "key_masked": mask_api_key(key),
                "tier": self._state.get("tier", "free"),
                "burst_per_min": self._effective_burst_cap_locked(),
                "burst_used_last_min": len(self._burst_window),
                "daily_limit": daily_limit,
                "effective_daily_cap": eff_cap,
                "local_calls_today": local_calls,
                "remaining_today": upstream_rem if upstream_rem is not None else max(0, daily_limit - local_calls),
                "remaining_effective": remaining_effective,
                "page_size": int(self._state.get("page_size") or 20),
                "archive_days": int(self._state.get("archive_days") or 30),
                "recommended_radar_poll_sec": recommended_radar_poll_sec(self._state.get("tier", "free")),
                "recommended_news_poll_sec": recommended_news_poll_sec(self._state.get("tier", "free")),
                "reset_epoch": reset_epoch,
                "reset_utc": reset_utc,
                "burst_cooldown_sec": burst_wait,
                "daily_paused": daily_paused,
                "cache_entries": len(self._cache),
                "last_validated_at": float(self._state.get("last_validated_at") or 0.0),
                "last_error": str(self._state.get("last_error") or ""),
                "signup_url": ALPHAI_SIGNUP_URL,
                "docs_url": ALPHAI_DOCS_URL,
            }

    def _headers(self, key: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {key}",
            "Accept": "application/json",
            "User-Agent": f"NewsAlerts/{get_version()}",
        }

    def validate_key(self, api_key: str = "") -> dict[str, Any]:
        """Validate an AlphAI API key via a single minimal probe (`page_size=1`).

        Calibrates tier limits upward automatically for Basic/Pro keys when
        X-RateLimit-Limit is present; falls back safely to Free baseline otherwise.
        """
        key = str(api_key or "").strip() or self.get_api_key()
        if not key:
            return {
                "ok": False,
                "error_kind": "missing_key",
                "message": "No AlphAI API key configured. Enter one in Settings or %APPDATA%\\NewsAlerts\\keys.toml.",
            }

        now = self._now()
        url = f"{self._base_url}/api/news/"
        params = {"source_type": "sec_form8k", "page_size": 1}

        try:
            r = requests.get(
                url,
                params=params,
                headers=self._headers(key),
                timeout=self._timeout,
                allow_redirects=False,
            )
        except requests.Timeout:
            return {"ok": False, "error_kind": "timeout", "message": "AlphAI validation timed out. Try again shortly."}
        except requests.RequestException as e:
            return {"ok": False, "error_kind": "network", "message": f"Network error reaching AlphAI: {type(e).__name__}"}

        if 300 <= r.status_code < 400:
            return {
                "ok": False,
                "error_kind": "redirect_blocked",
                "message": f"Unexpected HTTP {r.status_code} redirect blocked for security.",
            }

        with self._lock:
            self._rollover_if_new_day_locked()
            self._apply_rate_headers_locked(r.headers, now)

            if r.status_code == 200:
                self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
                self._burst_window.append(now)
                self._state["last_validated_at"] = now
                self._state["last_error"] = ""
                self._save_quota_state_locked()
                st = self.get_status()
                tier_lbl = str(st["tier"]).capitalize()
                st["message"] = (
                    f"Connected ({tier_lbl} tier) · {st['remaining_today']:,} / {st['daily_limit']:,} daily left"
                    f" · {st['burst_per_min']}/min burst · page_size={st['page_size']}"
                )
                return st

            if r.status_code in (401, 403):
                msg = f"Invalid or unauthorized AlphAI API key (HTTP {r.status_code})."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return {"ok": False, "error_kind": "auth", "status_code": r.status_code, "message": msg}

            if r.status_code == 429:
                return self._handle_429_locked(r, now, ticker="")

            msg = f"AlphAI returned HTTP {r.status_code} during key validation."
            self._state["last_error"] = msg
            self._save_quota_state_locked()
            return {"ok": False, "error_kind": "upstream_error", "status_code": r.status_code, "message": msg}

    def _handle_429_locked(self, r: requests.Response, now: float, ticker: str) -> dict[str, Any]:
        body: dict[str, Any] = {}
        try:
            parsed = r.json()
            if isinstance(parsed, dict):
                body = parsed
        except Exception:
            body = {}

        # Optional tier/rpm hint inside 429 JSON body
        body_rpm = _parse_int(body.get("limit_per_minute"))
        if body_rpm is not None and body_rpm > 0:
            self._state["burst_per_min"] = body_rpm

        rem = _parse_int(r.headers.get("X-RateLimit-Remaining"))
        rst = _parse_int(r.headers.get("X-RateLimit-Reset")) or int(
            self._state.get("upstream_reset") or _next_utc_midnight(now)
        )
        retry_after = (
            _parse_retry_after(r.headers.get("Retry-After"), now)
            or _parse_int(body.get("retry_after"))
            or 60
        )

        if rem is not None and rem <= 0:
            self._state["upstream_remaining"] = 0
            self._state["upstream_reset"] = rst
            self._state["daily_exhausted_until"] = float(rst)
            reset_utc = datetime.fromtimestamp(rst, tz=timezone.utc).strftime("%H:%M UTC")
            msg = f"AlphAI daily quota exhausted (0 remaining). Paused until {reset_utc}."
            self._state["last_error"] = msg
            self._save_quota_state_locked()
            return {
                "ok": False,
                "ticker": ticker,
                "rate_limited": True,
                "error_kind": "daily_exhausted",
                "retry_after": max(1, int(rst - now)),
                "reset_epoch": rst,
                "reset_utc": reset_utc,
                "matches_by_accession": {},
                "message": msg,
                "error": msg,
                "status": self.get_status(),
            }

        self._state["burst_until"] = now + float(retry_after)
        msg = f"AlphAI burst rate limit reached (HTTP 429). Retrying paused for {retry_after}s."
        self._state["last_error"] = msg
        self._save_quota_state_locked()
        return {
            "ok": False,
            "ticker": ticker,
            "rate_limited": True,
            "error_kind": "burst_429",
            "retry_after": int(retry_after),
            "matches_by_accession": {},
            "message": msg,
            "error": msg,
            "status": self.get_status(),
        }

    def _check_quota_locked(
        self,
        now: float,
        daily_cap_override: int | None = None,
    ) -> tuple[str | None, dict[str, Any] | None]:
        """Shared preflight gate for API key, daily quota, Retry-After cooldown, and 60s burst cap.

        Returns `(api_key, None)` when allowed to proceed, or `(None, block_info)` when blocked.
        """
        key = self.get_api_key()
        if not key:
            return None, {
                "error_kind": "missing_key",
                "error": "No AlphAI API key configured in keys.toml.",
                "rate_limited": False,
            }

        exhausted_until = float(self._state.get("daily_exhausted_until") or 0.0)
        upstream_rem = self._state.get("upstream_remaining")
        if exhausted_until > now or (upstream_rem is not None and int(upstream_rem) <= 0):
            rst = int(self._state.get("upstream_reset") or _next_utc_midnight(now))
            reset_utc = datetime.fromtimestamp(rst, tz=timezone.utc).strftime("%H:%M UTC")
            return None, {
                "error_kind": "daily_exhausted",
                "error": f"AlphAI daily quota exhausted. Paused until {reset_utc}.",
                "rate_limited": True,
                "retry_after": max(1, int(rst - now)),
                "reset_epoch": rst,
                "reset_utc": reset_utc,
            }

        eff_daily_cap = self._effective_daily_cap_locked(daily_cap_override)
        local_calls = int(self._state.get("local_calls_today") or 0)
        if local_calls >= eff_daily_cap:
            rst = int(self._state.get("upstream_reset") or _next_utc_midnight(now))
            reset_utc = datetime.fromtimestamp(rst, tz=timezone.utc).strftime("%H:%M UTC")
            return None, {
                "error_kind": "local_daily_cap",
                "error": f"Local AlphAI daily cap reached ({local_calls}/{eff_daily_cap}). Resets {reset_utc}.",
                "rate_limited": True,
                "retry_after": max(1, int(rst - now)),
                "reset_epoch": rst,
                "reset_utc": reset_utc,
            }

        burst_until = float(self._state.get("burst_until") or 0.0)
        if burst_until > now:
            wait_sec = max(1, int(round(burst_until - now)))
            return None, {
                "error_kind": "burst_cooldown",
                "error": f"AlphAI burst cooldown active — retry in {wait_sec}s.",
                "rate_limited": True,
                "retry_after": wait_sec,
            }

        self._prune_burst_window_locked(now)
        eff_burst = self._effective_burst_cap_locked()
        if len(self._burst_window) >= eff_burst:
            oldest = self._burst_window[0]
            wait_sec = max(1, int(round((oldest + 60.0) - now)))
            return None, {
                "error_kind": "local_burst_cap",
                "error": f"Local AlphAI per-minute cap reached ({eff_burst}/min) — retry in {wait_sec}s.",
                "rate_limited": True,
                "retry_after": wait_sec,
            }

        return key, None

    def enrich_ticker(
        self,
        ticker: str,
        *,
        force: bool = False,
        cache_hours: int = 6,
        daily_cap_override: int | None = None,
    ) -> dict[str, Any]:
        """Fetch AlphAI 8-K offering matches for a US equity ticker.

        Honors per-ticker LRU cache, local daily soft cap, upstream daily exhaustion
        until UTC midnight, Retry-After burst cooldowns, and local sliding 60s burst cap.
        """
        sym = str(ticker or "").split(":")[-1].strip().upper()
        if not sym:
            return {
                "ok": False,
                "ticker": "",
                "error_kind": "invalid_ticker",
                "matches_by_accession": {},
                "error": "Empty ticker symbol",
            }

        ttl_sec = max(1, min(24, int(cache_hours or 6))) * 3600.0

        with self._lock:
            self._rollover_if_new_day_locked()
            now = self._now()

            # 1. Check bounded per-ticker cache (spends 0 quota)
            if not force:
                hit = self._cache.get(sym)
                if hit and (now - hit[0] < hit[1]):
                    self._cache.move_to_end(sym)
                    cached_res = copy.deepcopy(hit[2])
                    cached_res["cached"] = True
                    cached_res["status"] = self.get_status(daily_cap_override=daily_cap_override)
                    return cached_res

            # 2. Shared key/quota/cooldown preflight gate
            key, blocked = self._check_quota_locked(now, daily_cap_override=daily_cap_override)
            if blocked is not None:
                res_err: dict[str, Any] = {
                    "ok": False,
                    "ticker": sym,
                    "error_kind": blocked["error_kind"],
                    "matches_by_accession": {},
                    "error": blocked["error"],
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }
                if blocked.get("rate_limited"):
                    res_err["rate_limited"] = True
                    res_err["retry_after"] = blocked.get("retry_after", 60)
                if "reset_epoch" in blocked:
                    res_err["reset_epoch"] = blocked["reset_epoch"]
                    res_err["reset_utc"] = blocked["reset_utc"]
                return res_err

            page_size = int(self._state.get("page_size") or 20)

        # Perform network request outside self._lock so concurrent UI calls don't stall
        url = f"{self._base_url}/api/news/"
        params = {
            "symbol": sym,
            "source_type": "sec_form8k",
            "event_type": "offering",
            "min_relevance": 1,
            "page_size": page_size,
        }
        try:
            r = requests.get(
                url,
                params=params,
                headers=self._headers(key),
                timeout=self._timeout,
                allow_redirects=False,
            )
        except requests.Timeout:
            return {
                "ok": False,
                "ticker": sym,
                "error_kind": "timeout",
                "matches_by_accession": {},
                "error": "AlphAI request timed out",
                "status": self.get_status(daily_cap_override=daily_cap_override),
            }
        except requests.RequestException as e:
            return {
                "ok": False,
                "ticker": sym,
                "error_kind": "network",
                "matches_by_accession": {},
                "error": f"AlphAI network error ({type(e).__name__})",
                "status": self.get_status(daily_cap_override=daily_cap_override),
            }

        if 300 <= r.status_code < 400:
            return {
                "ok": False,
                "ticker": sym,
                "error_kind": "redirect_blocked",
                "status_code": r.status_code,
                "matches_by_accession": {},
                "error": f"AlphAI redirect HTTP {r.status_code} blocked for security",
                "status": self.get_status(daily_cap_override=daily_cap_override),
            }

        with self._lock:
            now_after = self._now()
            self._rollover_if_new_day_locked()
            self._apply_rate_headers_locked(r.headers, now_after)

            if r.status_code == 429:
                return self._handle_429_locked(r, now_after, ticker=sym)

            if r.status_code in (401, 403):
                msg = f"Invalid or unauthorized AlphAI API key (HTTP {r.status_code})."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return {
                    "ok": False,
                    "ticker": sym,
                    "error_kind": "auth",
                    "status_code": r.status_code,
                    "matches_by_accession": {},
                    "error": msg,
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }

            if r.status_code == 400:
                msg = "AlphAI rejected query parameters (HTTP 400)."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return {
                    "ok": False,
                    "ticker": sym,
                    "error_kind": "bad_request",
                    "status_code": 400,
                    "matches_by_accession": {},
                    "error": msg,
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }

            if r.status_code != 200:
                msg = f"AlphAI returned HTTP {r.status_code}"
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return {
                    "ok": False,
                    "ticker": sym,
                    "error_kind": "upstream_error",
                    "status_code": r.status_code,
                    "matches_by_accession": {},
                    "error": msg,
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }

            # 200 OK — record quota spend and parse offering matches
            self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
            self._burst_window.append(now_after)
            self._state["last_error"] = ""
            self._save_quota_state_locked()

            try:
                data = r.json()
            except Exception:
                return {
                    "ok": False,
                    "ticker": sym,
                    "error_kind": "parse_error",
                    "matches_by_accession": {},
                    "error": "AlphAI returned invalid JSON",
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }

            results = data.get("results") if isinstance(data, dict) else []
            matches_by_accession: dict[str, dict[str, Any]] = {}
            if isinstance(results, list):
                for row in results:
                    if not isinstance(row, dict):
                        continue
                    ev = row.get("event")
                    filing = row.get("filing")
                    if not isinstance(ev, dict) or not isinstance(filing, dict):
                        continue
                    if not _is_offering_event(ev):
                        continue
                    acc = normalize_accession(filing.get("accession_number"))
                    if not acc:
                        continue
                    stage = str(ev.get("stage") or "").strip().lower()
                    raw_items = filing.get("items")
                    items_list = [str(x).strip() for x in raw_items if str(x).strip()] if isinstance(raw_items, list) else []
                    exhibit_url = str(filing.get("exhibit_url") or "").strip()
                    if exhibit_url and not exhibit_url.lower().startswith(("http://", "https://")):
                        exhibit_url = ""
                    filed_at = str(filing.get("filed_at") or row.get("published_at") or "").strip()
                    event_date = str(filing.get("event_date") or "").strip()
                    title = str(
                        row.get("title")
                        or row.get("headline")
                        or ev.get("title")
                        or ""
                    ).strip()
                    summary = str(
                        row.get("summary")
                        or ev.get("summary")
                        or ""
                    ).strip()
                    if not title:
                        items_txt = f"Items {', '.join(items_list)}" if items_list else "Form 8-K"
                        title = f"{items_txt} — Securities Offering"
                    matches_by_accession[acc] = {
                        "source": "alphai",
                        "accession": acc,
                        "event_type": "offering",
                        "stage": stage,
                        "verified": bool(ev.get("verified", False)),
                        "items": items_list,
                        "primary_item": str(filing.get("primary_item") or ""),
                        "filed_at": filed_at,
                        "event_date": event_date,
                        "date": _format_short_date(event_date, filed_at),
                        "title": title,
                        "summary": summary,
                        "exhibit_url": exhibit_url,
                        "url": _filing_url_for_hit(acc, exhibit_url),
                        "label": _format_alphai_label(stage),
                    }

            ordered_matches = sorted(
                matches_by_accession.values(),
                key=lambda x: str(x.get("filed_at") or x.get("event_date") or ""),
                reverse=True,
            )

            payload = {
                "ok": True,
                "ticker": sym,
                "cached": False,
                "match_count": len(ordered_matches),
                "matches": ordered_matches,
                "matches_by_accession": matches_by_accession,
                "timestamp": now_after,
                "status": self.get_status(daily_cap_override=daily_cap_override),
            }
            self._cache[sym] = (now_after, ttl_sec, copy.deepcopy(payload))
            self._cache.move_to_end(sym)
            while len(self._cache) > self._max_cache:
                self._cache.popitem(last=False)
            return payload

    def get_radar_snapshot(
        self,
        *,
        scope: str = "market",
        window: str = "4h",
        market: str = "us_equity",
        ticker: str = "",
        tickers: list[str] | tuple[str, ...] | str | None = None,
        search: str = "",
        sentiment: str = "all",
        min_z: float | None = None,
        sort: str = "score",
        order: str = "desc",
        limit: int = 50,
        cursor: str = "",
        force: bool = False,
        cache_sec: int | None = None,
        daily_cap_override: int | None = None,
    ) -> dict[str, Any]:
        """Fetch an AlphAI News-Activity Radar snapshot (`GET /api/signals/snapshot/`).

        Shares the exact same `keys.toml` auth, `alphai_quota.json` state, sliding 60s
        burst guard, `429 Retry-After` cooldowns, and `00:00 UTC` daily pause with
        `enrich_ticker` (#153). Pure Python / MCP-ready with zero GUI dependencies.
        """
        clean_scope = str(scope or "market").strip().lower()
        if clean_scope not in RADAR_SCOPES:
            clean_scope = "market"
        clean_window = str(window or "4h").strip().lower()
        if clean_window not in RADAR_WINDOWS:
            clean_window = "4h"
        clean_market = str(market or "us_equity").strip().lower()
        if clean_market not in RADAR_MARKETS:
            clean_market = "us_equity"
        clean_sent = str(sentiment or "all").strip().lower()
        if clean_sent not in RADAR_SENTIMENTS:
            clean_sent = "all"
        clean_sort = str(sort or "score").strip().lower()
        if clean_sort not in RADAR_SORTS:
            clean_sort = "score"
        clean_order = str(order or "desc").strip().lower()
        if clean_order not in RADAR_ORDERS:
            clean_order = "desc"
        clean_limit = max(1, min(100, _parse_int(limit) or 50))
        single_list = normalize_radar_tickers(ticker) if ticker else []
        clean_single_ticker = single_list[0] if single_list else ""
        # OpenAPI: `ticker` and `tickers` are mutually exclusive
        clean_tickers = [] if clean_single_ticker else normalize_radar_tickers(tickers)
        clean_search = str(search or "").strip()[:32]
        clean_cursor = str(cursor or "").strip()[:4096]
        clean_min_z = _parse_float(min_z)
        if clean_min_z is not None:
            clean_min_z = max(0.0, min(8.0, clean_min_z))

        # Single-ticker header lookups cache longer (default 5 min) until explicitly refreshed; list snapshots 45s
        default_ttl = 300 if clean_single_ticker else 45
        ttl_sec = max(5.0, min(3600.0, float(cache_sec if cache_sec is not None else default_ttl)))
        cache_key = json.dumps(
            [
                clean_scope,
                clean_window,
                clean_market,
                clean_single_ticker,
                clean_tickers,
                clean_search.lower(),
                clean_sent,
                clean_min_z,
                clean_sort,
                clean_order,
                clean_limit,
            ],
            separators=(",", ":"),
        )

        def _err_payload(
            error_kind: str,
            msg: str,
            *,
            rate_limited: bool = False,
            retry_after: int | None = None,
            status_code: int | None = None,
            extra: dict[str, Any] | None = None,
        ) -> dict[str, Any]:
            st = self.get_status(daily_cap_override=daily_cap_override)
            out: dict[str, Any] = {
                "ok": False,
                "error_kind": error_kind,
                "error": msg,
                "message": msg,
                "results": [],
                "total": 0,
                "scope": clean_scope,
                "window": clean_window,
                "market": clean_market,
                "recommended_poll_sec": st["recommended_radar_poll_sec"],
                "status": st,
            }
            if rate_limited:
                out["rate_limited"] = True
            if retry_after is not None:
                out["retry_after"] = retry_after
            if status_code is not None:
                out["status_code"] = status_code
            if extra:
                out.update(extra)
            return out

        with self._lock:
            self._rollover_if_new_day_locked()
            now = self._now()

            # 1. Bounded LRU snapshot cache (0 quota spend)
            if not force and not clean_cursor:
                hit = self._radar_cache.get(cache_key)
                if hit and (now - hit[0] < hit[1]):
                    self._radar_cache.move_to_end(cache_key)
                    cached_res = copy.deepcopy(hit[2])
                    cached_res["cached"] = True
                    st = self.get_status(daily_cap_override=daily_cap_override)
                    cached_res["status"] = st
                    cached_res["recommended_poll_sec"] = st["recommended_radar_poll_sec"]
                    return cached_res

            # 2. Shared key/quota/cooldown preflight gate
            key, blocked = self._check_quota_locked(now, daily_cap_override=daily_cap_override)
            if blocked is not None:
                extra_blk = {}
                if "reset_epoch" in blocked:
                    extra_blk = {"reset_epoch": blocked["reset_epoch"], "reset_utc": blocked["reset_utc"]}
                return _err_payload(
                    blocked["error_kind"],
                    blocked["error"],
                    rate_limited=bool(blocked.get("rate_limited")),
                    retry_after=blocked.get("retry_after"),
                    extra=extra_blk or None,
                )

        def _build_params(with_cursor: bool) -> dict[str, Any]:
            p: dict[str, Any] = {
                "window": clean_window,
                "scope": clean_scope,
                "market": clean_market,
                "sort": clean_sort,
                "order": clean_order,
                "limit": clean_limit,
            }
            if clean_single_ticker:
                p["ticker"] = clean_single_ticker
            elif clean_tickers:
                p["tickers"] = ",".join(clean_tickers)
            if clean_search:
                p["search"] = clean_search
            if clean_sent != "all":
                p["sentiment"] = clean_sent
            if clean_min_z is not None:
                p["min_z"] = clean_min_z
            if with_cursor and clean_cursor:
                p["cursor"] = clean_cursor
            return p

        url = f"{self._base_url}/api/signals/snapshot/"
        did_cursor_retry = False
        while True:
            try:
                r = requests.get(
                    url,
                    params=_build_params(with_cursor=not did_cursor_retry),
                    headers=self._headers(key),
                    timeout=self._timeout,
                    allow_redirects=False,
                )
            except requests.Timeout:
                return _err_payload("timeout", "AlphAI Radar request timed out.")
            except requests.RequestException as e:
                return _err_payload("network", f"AlphAI Radar network error ({type(e).__name__}).")

            # Auto-recover once on 409 Conflict when an immutable snapshot cursor expired/rotated
            if r.status_code == 409 and clean_cursor and not did_cursor_retry:
                did_cursor_retry = True
                continue
            break

        if 300 <= r.status_code < 400:
            return _err_payload(
                "redirect_blocked",
                f"AlphAI redirect HTTP {r.status_code} blocked for security.",
                status_code=r.status_code,
            )

        with self._lock:
            now_after = self._now()
            self._rollover_if_new_day_locked()
            self._apply_rate_headers_locked(r.headers, now_after)

            if r.status_code == 429:
                rl = self._handle_429_locked(r, now_after, ticker="")
                rl["results"] = []
                rl["total"] = 0
                rl["scope"] = clean_scope
                rl["window"] = clean_window
                rl["market"] = clean_market
                rl["recommended_poll_sec"] = recommended_radar_poll_sec(self._state.get("tier", "free"))
                return rl

            if r.status_code in (401, 403):
                msg = f"Invalid or unauthorized AlphAI API key (HTTP {r.status_code})."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err_payload("auth", msg, status_code=r.status_code)

            if r.status_code == 503:
                msg = "AlphAI Radar snapshot is temporarily unavailable (HTTP 503 — producer behind or delayed history unavailable)."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err_payload("service_unavailable", msg, status_code=503)

            if r.status_code == 409:
                msg = "AlphAI Radar snapshot rotated (HTTP 409). Refresh to fetch the latest snapshot."
                return _err_payload("snapshot_expired", msg, status_code=409)

            if r.status_code == 400:
                msg = "AlphAI Radar rejected query parameters (HTTP 400)."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err_payload("bad_request", msg, status_code=400)

            if r.status_code != 200:
                msg = f"AlphAI Radar returned HTTP {r.status_code}."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err_payload("upstream_error", msg, status_code=r.status_code)

            # 200 OK — record shared quota spend
            self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
            self._burst_window.append(now_after)
            self._state["last_error"] = ""

            try:
                data = r.json()
            except Exception:
                self._save_quota_state_locked()
                return _err_payload("parse_error", "AlphAI Radar returned invalid JSON.")

            if not isinstance(data, dict):
                self._save_quota_state_locked()
                return _err_payload("parse_error", "AlphAI Radar returned unexpected payload shape.")

            # If upstream access.tier is provided and headers didn't calibrate a higher tier, keep tier accurate
            access_raw = data.get("access") if isinstance(data.get("access"), dict) else {}
            access_tier = str(access_raw.get("tier") or "").strip().lower()
            if access_tier in TIER_PROFILES and not r.headers.get("X-RateLimit-Limit"):
                prof = TIER_PROFILES[access_tier]
                self._state["tier"] = prof["tier"]
                self._state["burst_per_min"] = prof["burst_per_min"]
                self._state["daily_limit"] = prof["daily_limit"]
                self._state["soft_daily_cap"] = prof["soft_daily_cap"]
                self._state["page_size"] = prof["page_size"]
                self._state["archive_days"] = prof["archive_days"]
            self._save_quota_state_locked()

            parsed_rows: list[dict[str, Any]] = []
            raw_results = data.get("results")
            if isinstance(raw_results, list):
                for row in raw_results:
                    parsed = _parse_radar_row(row)
                    if parsed is not None:
                        parsed_rows.append(parsed)

            freshness_raw = data.get("freshness") if isinstance(data.get("freshness"), dict) else {}
            access_delay = _parse_int(access_raw.get("delay_seconds"))
            eff_delay = _parse_int(freshness_raw.get("effective_delay_seconds"))
            # Use tier access delay (0 on Pro = Live, 900 Basic, 3600 Free); fall back to effective_delay_seconds
            delay_seconds = access_delay if access_delay is not None else (eff_delay if eff_delay is not None else 0)

            summary_raw = data.get("summary") if isinstance(data.get("summary"), dict) else {}
            filtered_view = bool(clean_single_ticker or clean_tickers or clean_sent != "all" or clean_min_z is not None or clean_search)
            filtered_elevated = sum(1 for r_item in parsed_rows if (r_item.get("news_z") or 0) >= 1.5)
            filtered_spikes = sum(1 for r_item in parsed_rows if r_item.get("candidate_news_spike"))
            coverage_raw = data.get("watchlist_coverage") if isinstance(data.get("watchlist_coverage"), dict) else None
            coverage = None
            if coverage_raw is not None:
                coverage = {
                    "no_recent_news": [str(x).strip().upper() for x in (coverage_raw.get("no_recent_news") or []) if str(x).strip()],
                    "not_in_snapshot": [str(x).strip().upper() for x in (coverage_raw.get("not_in_snapshot") or []) if str(x).strip()],
                }

            st = self.get_status(daily_cap_override=daily_cap_override)
            payload = {
                "ok": True,
                "cached": False,
                "snapshot_id": str(data.get("snapshot_id") or ""),
                "as_of": str(data.get("as_of") or ""),
                "window": str(data.get("window") or clean_window),
                "scope": str(access_raw.get("scope") or clean_scope),
                "market": clean_market,
                "ticker": clean_single_ticker,
                "tickers_requested": clean_tickers,
                "filtered_view": filtered_view,
                "delay_seconds": delay_seconds,
                "freshness": {
                    "mode": str(freshness_raw.get("mode") or "live"),
                    "effective_delay_seconds": eff_delay if eff_delay is not None else delay_seconds,
                    "generated_at": freshness_raw.get("generated_at"),
                },
                "access": {
                    "tier": access_tier or st["tier"],
                    "delay_seconds": delay_seconds,
                    "scope": str(access_raw.get("scope") or clean_scope),
                    "watchlist_count": _parse_int(access_raw.get("watchlist_count")),
                    "watchlist_limit": _parse_int(access_raw.get("watchlist_limit")),
                },
                "summary": {
                    "active_tickers": len(parsed_rows) if filtered_view else (_parse_int(summary_raw.get("active_tickers")) or len(parsed_rows)),
                    "scored_tickers": len(parsed_rows) if filtered_view else (_parse_int(summary_raw.get("scored_tickers")) or len(parsed_rows)),
                    "elevated_tickers": filtered_elevated if filtered_view else (_parse_int(summary_raw.get("elevated_tickers")) or filtered_elevated),
                    "verified_candidates": filtered_spikes if filtered_view else (_parse_int(summary_raw.get("verified_candidates")) or filtered_spikes),
                    "market_active_tickers": _parse_int(summary_raw.get("active_tickers")),
                    "market_elevated_tickers": _parse_int(summary_raw.get("elevated_tickers")),
                },
                "watchlist_coverage": coverage,
                "universe": _parse_int(data.get("universe")) or 0,
                "total": _parse_int(data.get("total")) if _parse_int(data.get("total")) is not None else len(parsed_rows),
                "next_cursor": data.get("next_cursor") or None,
                "results": parsed_rows,
                "timestamp": now_after,
                "recommended_poll_sec": st["recommended_radar_poll_sec"],
                "status": st,
            }
            if not clean_cursor or did_cursor_retry:
                self._radar_cache[cache_key] = (now_after, ttl_sec, copy.deepcopy(payload))
                self._radar_cache.move_to_end(cache_key)
                while len(self._radar_cache) > self._max_radar_cache:
                    self._radar_cache.popitem(last=False)
            return payload

    def get_scored_news(
        self,
        *,
        ticker: str = "",
        min_relevance: int = 5,
        page_size: int | None = None,
        sort: str = "ingested",
        cursor: str = "",
        force: bool = False,
        cache_sec: int = 60,
        daily_cap_override: int | None = None,
    ) -> dict[str, Any]:
        """Fetch AI-enriched financial news with 1-10 relevance scoring (`GET /api/news/`).

        Follows @makeev's recommended contract (#168):
        - Queries `GET /api/news/?symbol=<SYM>&min_relevance=5&page_size=20&sort=ingested`
          without date filters so client-side 7+/8+/9+ filtering costs 0 extra calls.
        - Caches each non-cursor query for 60 seconds in a bounded LRU (`_news_cache`).
        - Deduplicates articles by `original.uid` preserving order and surfaces `next_cursor`
          for live incremental updates and pagination.
        - Shares the exact `keys.toml` key, `alphai_quota.json` state, sliding 60s burst guard,
          `429 Retry-After` cooldown, and `00:00 UTC` daily pause with 8-K & Radar.
        """
        norm_list = normalize_radar_tickers(ticker) if ticker else []
        clean_ticker = norm_list[0] if norm_list else ""
        clean_min_rel = max(1, min(10, _parse_int(min_relevance) or 5))
        clean_sort = str(sort or "ingested").strip().lower()
        if clean_sort not in NEWS_SORTS:
            clean_sort = "ingested"
        clean_cursor = str(cursor or "").strip()[:4096]
        ttl_sec = max(5.0, min(3600.0, float(cache_sec if cache_sec is not None else 60)))

        def _err_payload(
            error_kind: str,
            msg: str,
            *,
            rate_limited: bool = False,
            retry_after: int | None = None,
            status_code: int | None = None,
            extra: dict[str, Any] | None = None,
        ) -> dict[str, Any]:
            st = self.get_status(daily_cap_override=daily_cap_override)
            out: dict[str, Any] = {
                "ok": False,
                "error_kind": error_kind,
                "error": msg,
                "message": msg,
                "ticker": clean_ticker,
                "min_relevance": clean_min_rel,
                "sort": clean_sort,
                "results": [],
                "total": 0,
                "next_cursor": None,
                "recommended_poll_sec": st["recommended_news_poll_sec"],
                "status": st,
            }
            if rate_limited:
                out["rate_limited"] = True
            if retry_after is not None:
                out["retry_after"] = retry_after
            if status_code is not None:
                out["status_code"] = status_code
            if extra:
                out.update(extra)
            return out

        with self._lock:
            self._rollover_if_new_day_locked()
            now = self._now()
            tier_ps = int(self._state.get("page_size") or 20)
            req_ps = _parse_int(page_size)
            clean_page_size = max(1, min(50, req_ps if req_ps is not None and req_ps > 0 else min(20, tier_ps)))
            cache_key = json.dumps(
                [clean_ticker, clean_min_rel, clean_page_size, clean_sort],
                separators=(",", ":"),
            )

            # 1. Bounded 60s LRU cache for non-cursor queries (spends 0 quota)
            if not force and not clean_cursor:
                hit = self._news_cache.get(cache_key)
                if hit and (now - hit[0] < hit[1]):
                    self._news_cache.move_to_end(cache_key)
                    cached_res = copy.deepcopy(hit[2])
                    cached_res["cached"] = True
                    st = self.get_status(daily_cap_override=daily_cap_override)
                    cached_res["status"] = st
                    cached_res["recommended_poll_sec"] = st["recommended_news_poll_sec"]
                    return cached_res

            # 2. Shared key/quota/cooldown preflight gate
            key, blocked = self._check_quota_locked(now, daily_cap_override=daily_cap_override)
            if blocked is not None:
                extra_blk = {}
                if "reset_epoch" in blocked:
                    extra_blk = {"reset_epoch": blocked["reset_epoch"], "reset_utc": blocked["reset_utc"]}
                return _err_payload(
                    blocked["error_kind"],
                    blocked["error"],
                    rate_limited=bool(blocked.get("rate_limited")),
                    retry_after=blocked.get("retry_after"),
                    extra=extra_blk or None,
                )

        params: dict[str, Any] = {
            "min_relevance": clean_min_rel,
            "page_size": clean_page_size,
            "sort": clean_sort,
        }
        if clean_ticker:
            params["symbol"] = clean_ticker
        if clean_cursor:
            params["cursor"] = clean_cursor

        url = f"{self._base_url}/api/news/"
        try:
            r = requests.get(
                url,
                params=params,
                headers=self._headers(key),
                timeout=self._timeout,
                allow_redirects=False,
            )
        except requests.Timeout:
            return _err_payload("timeout", "AlphAI News request timed out.")
        except requests.RequestException as e:
            return _err_payload("network", f"AlphAI News network error ({type(e).__name__}).")

        if 300 <= r.status_code < 400:
            return _err_payload(
                "redirect_blocked",
                f"AlphAI redirect HTTP {r.status_code} blocked for security.",
                status_code=r.status_code,
            )

        with self._lock:
            now_after = self._now()
            self._rollover_if_new_day_locked()
            self._apply_rate_headers_locked(r.headers, now_after)

            if r.status_code == 429:
                rl = self._handle_429_locked(r, now_after, ticker=clean_ticker)
                rl["results"] = []
                rl["total"] = 0
                rl["min_relevance"] = clean_min_rel
                rl["sort"] = clean_sort
                rl["next_cursor"] = None
                rl["recommended_poll_sec"] = recommended_news_poll_sec(self._state.get("tier", "free"))
                return rl

            if r.status_code in (401, 403):
                msg = f"Invalid or unauthorized AlphAI API key (HTTP {r.status_code})."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err_payload("auth", msg, status_code=r.status_code)

            if r.status_code == 400:
                msg = "AlphAI News rejected query parameters (HTTP 400)."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err_payload("bad_request", msg, status_code=400)

            if r.status_code != 200:
                msg = f"AlphAI News returned HTTP {r.status_code}."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err_payload("upstream_error", msg, status_code=r.status_code)

            # 200 OK — record shared quota spend
            self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
            self._burst_window.append(now_after)
            self._state["last_error"] = ""
            self._save_quota_state_locked()

            try:
                data = r.json()
            except Exception:
                return _err_payload("parse_error", "AlphAI News returned invalid JSON.")

            if not isinstance(data, dict):
                return _err_payload("parse_error", "AlphAI News returned unexpected payload shape.")

            raw_results = data.get("results")
            parsed_items: list[dict[str, Any]] = []
            seen_uids: set[str] = set()
            if isinstance(raw_results, list):
                for row in raw_results:
                    item = _parse_news_article(row, target_ticker=clean_ticker)
                    if item is None:
                        continue
                    uid = item["uid"]
                    if uid in seen_uids:
                        continue
                    seen_uids.add(uid)
                    parsed_items.append(item)

            next_cursor = data.get("next_cursor") or data.get("cursor") or None
            if next_cursor is not None:
                next_cursor = str(next_cursor).strip() or None

            st = self.get_status(daily_cap_override=daily_cap_override)
            payload = {
                "ok": True,
                "cached": False,
                "ticker": clean_ticker,
                "min_relevance": clean_min_rel,
                "page_size": clean_page_size,
                "sort": clean_sort,
                "results": parsed_items,
                "total": len(parsed_items),
                "next_cursor": next_cursor,
                "timestamp": now_after,
                "recommended_poll_sec": st["recommended_news_poll_sec"],
                "status": st,
            }
            if not clean_cursor:
                self._news_cache[cache_key] = (now_after, ttl_sec, copy.deepcopy(payload))
                self._news_cache.move_to_end(cache_key)
                while len(self._news_cache) > self._max_news_cache:
                    self._news_cache.popitem(last=False)
            return payload

    def get_earnings_calendar(
        self,
        tickers: list[str] | tuple[str, ...] | str,
        *,
        from_date: str,
        to_date: str = "",
        detail: str = "full",
        force: bool = False,
        daily_cap_override: int | None = None,
    ) -> dict[str, Any]:
        """Batch-query AlphAI earnings calendar (`GET /api/calendar/earnings/`, up to 50 tickers).

        Enforces AlphAI's exclusive `to_date` contract (auto-bumps `to_date = from_date + 1d`
        if `to_date <= from_date` to avoid HTTP 400) and handles `session: null` gracefully.
        """
        clean_tickers = normalize_radar_tickers(tickers)[:50]
        if not clean_tickers:
            return {"ok": False, "error_kind": "invalid_ticker", "error": "No valid tickers provided.", "results": []}

        try:
            start_d = datetime.strptime(str(from_date or "").strip()[:10], "%Y-%m-%d").date()
        except ValueError:
            start_d = datetime.fromtimestamp(self._now(), tz=NY_TZ).date()
        try:
            end_d = datetime.strptime(str(to_date or "").strip()[:10], "%Y-%m-%d").date() if to_date else (start_d + timedelta(days=1))
        except ValueError:
            end_d = start_d + timedelta(days=1)
        # Exclusive to_date contract: to_date MUST be strictly > from_date
        if end_d <= start_d:
            end_d = start_d + timedelta(days=1)

        from_s = start_d.isoformat()
        to_s = end_d.isoformat()
        clean_detail = "full" if str(detail or "full").strip().lower() == "full" else "summary"

        with self._lock:
            self._rollover_if_new_day_locked()
            now = self._now()
            key, blocked = self._check_quota_locked(now, daily_cap_override=daily_cap_override)
            if blocked is not None:
                return {
                    "ok": False,
                    "error_kind": blocked["error_kind"],
                    "error": blocked["error"],
                    "rate_limited": bool(blocked.get("rate_limited")),
                    "retry_after": blocked.get("retry_after"),
                    "results": [],
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }

        url = f"{self._base_url}/api/calendar/earnings/"
        params = {
            "ticker": ",".join(clean_tickers),
            "from_date": from_s,
            "to_date": to_s,
            "detail": clean_detail,
        }
        try:
            r = requests.get(url, params=params, headers=self._headers(key), timeout=self._timeout, allow_redirects=False)
        except requests.Timeout:
            return {"ok": False, "error_kind": "timeout", "error": "AlphAI Earnings Calendar timed out.", "results": [], "status": self.get_status(daily_cap_override=daily_cap_override)}
        except requests.RequestException as e:
            return {"ok": False, "error_kind": "network", "error": f"AlphAI Earnings Calendar network error ({type(e).__name__}).", "results": [], "status": self.get_status(daily_cap_override=daily_cap_override)}

        if 300 <= r.status_code < 400:
            return {"ok": False, "error_kind": "redirect_blocked", "error": f"AlphAI redirect HTTP {r.status_code} blocked.", "results": [], "status": self.get_status(daily_cap_override=daily_cap_override)}

        with self._lock:
            now_after = self._now()
            self._rollover_if_new_day_locked()
            self._apply_rate_headers_locked(r.headers, now_after)
            if r.status_code == 429:
                rl = self._handle_429_locked(r, now_after, ticker="")
                return {"ok": False, "error_kind": "rate_limited", "rate_limited": True, "retry_after": rl.get("retry_after"), "error": rl["error"], "results": [], "status": self.get_status(daily_cap_override=daily_cap_override)}
            if r.status_code in (401, 403):
                msg = f"Invalid or unauthorized AlphAI API key (HTTP {r.status_code})."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return {"ok": False, "error_kind": "auth", "error": msg, "results": [], "status": self.get_status(daily_cap_override=daily_cap_override)}
            if r.status_code != 200:
                msg = f"AlphAI Earnings Calendar returned HTTP {r.status_code}."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return {"ok": False, "error_kind": "upstream_error", "error": msg, "results": [], "status": self.get_status(daily_cap_override=daily_cap_override)}

            self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
            self._burst_window.append(now_after)
            self._state["last_error"] = ""
            self._save_quota_state_locked()

        try:
            data = r.json()
        except Exception:
            return {"ok": False, "error_kind": "parse_error", "error": "AlphAI Earnings Calendar returned invalid JSON.", "results": [], "status": self.get_status(daily_cap_override=daily_cap_override)}

        raw_list = data.get("results") if isinstance(data, dict) else (data if isinstance(data, list) else [])
        results: list[dict[str, Any]] = []
        if isinstance(raw_list, list):
            for row in raw_list:
                if not isinstance(row, dict):
                    continue
                sess_raw = row.get("session")
                sess_clean = str(sess_raw).strip().upper() if isinstance(sess_raw, str) and sess_raw.strip() else ""
                results.append({
                    "ticker": str(row.get("ticker") or row.get("symbol") or "").strip().upper(),
                    "uid": str(row.get("uid") or "").strip(),
                    "form": str(row.get("form") or "").strip(),
                    "period": str(row.get("period") or "").strip(),
                    "session": sess_clean,
                    "reported_at": str(row.get("reported_at") or "").strip(),
                    "report_date": str(row.get("report_date") or row.get("date") or "").strip(),
                })
        return {
            "ok": True,
            "from_date": from_s,
            "to_date": to_s,
            "results": results,
            "total": len(results),
            "status": self.get_status(daily_cap_override=daily_cap_override),
        }

    def get_earnings_analysis(
        self,
        ticker: str,
        *,
        force: bool = False,
        cache_sec: int = 120,
        daily_cap_override: int | None = None,
    ) -> dict[str, Any]:
        """Fetch AlphAI structured filing-read earnings analysis (`GET /api/symbols/{ticker}/earnings/`).

        Honors all verified AlphAI contract invariants (#173 / #186):
          - Handles HTTP 204 No Content & empty `reports: []` cleanly as valid empty state.
          - Matches `report_read.uid` strictly against `reports[].uid` so prior quarter's read is never mislabeled.
          - Keeps `analysis.verdict` & `analysis.vs_prior_guidance` separate from consensus beat/miss.
          - Surfaces `numbers_verified: True` ONLY when `analysis.numbers_verified_from_document is True`.
          - Handles `session: null` gracefully via `reported_at`.
        """
        sym_list = normalize_radar_tickers(ticker) if ticker else []
        sym = sym_list[0] if sym_list else ""
        if not sym:
            return {"ok": False, "ticker": "", "error_kind": "invalid_ticker", "error": "Invalid ticker symbol."}

        ttl_sec = max(15.0, min(3600.0, float(cache_sec or 120)))

        def _err(kind: str, msg: str, *, rate_limited: bool = False, retry_after: int | None = None, status_code: int | None = None):
            st = self.get_status(daily_cap_override=daily_cap_override)
            out: dict[str, Any] = {
                "ok": False,
                "ticker": sym,
                "error_kind": kind,
                "error": msg,
                "message": msg,
                "status": st,
            }
            if rate_limited:
                out["rate_limited"] = True
            if retry_after is not None:
                out["retry_after"] = retry_after
            if status_code is not None:
                out["status_code"] = status_code
            return out

        with self._lock:
            self._rollover_if_new_day_locked()
            now = self._now()
            if not force:
                hit = self._earnings_cache.get(sym)
                if hit and (now - hit[0] < hit[1]):
                    self._earnings_cache.move_to_end(sym)
                    cached = copy.deepcopy(hit[2])
                    cached["cached"] = True
                    cached["status"] = self.get_status(daily_cap_override=daily_cap_override)
                    return cached

            key, blocked = self._check_quota_locked(now, daily_cap_override=daily_cap_override)
            if blocked is not None:
                return _err(
                    blocked["error_kind"],
                    blocked["error"],
                    rate_limited=bool(blocked.get("rate_limited")),
                    retry_after=blocked.get("retry_after"),
                )

        url = f"{self._base_url}/api/symbols/{sym}/earnings/"
        try:
            r = requests.get(url, headers=self._headers(key), timeout=self._timeout, allow_redirects=False)
        except requests.Timeout:
            return _err("timeout", "AlphAI Earnings request timed out.")
        except requests.RequestException as e:
            return _err("network", f"AlphAI Earnings network error ({type(e).__name__}).")

        if 300 <= r.status_code < 400:
            return _err("redirect_blocked", f"AlphAI redirect HTTP {r.status_code} blocked.", status_code=r.status_code)

        with self._lock:
            now_after = self._now()
            self._rollover_if_new_day_locked()
            self._apply_rate_headers_locked(r.headers, now_after)

            if r.status_code == 429:
                rl = self._handle_429_locked(r, now_after, ticker=sym)
                return _err("rate_limited", rl["error"], rate_limited=True, retry_after=rl.get("retry_after"), status_code=429)

            if r.status_code in (401, 403):
                msg = f"Invalid or unauthorized AlphAI API key (HTTP {r.status_code})."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err("auth", msg, status_code=r.status_code)

            if r.status_code == 204:
                self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
                self._burst_window.append(now_after)
                self._state["last_error"] = ""
                self._save_quota_state_locked()
                empty_payload = {
                    "ok": True,
                    "ticker": sym,
                    "empty": True,
                    "cached": False,
                    "reports": [],
                    "uid_matched": False,
                    "stale_read_mismatch": False,
                    "numbers_verified": False,
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }
                self._earnings_cache[sym] = (now_after, ttl_sec, copy.deepcopy(empty_payload))
                self._earnings_cache.move_to_end(sym)
                while len(self._earnings_cache) > self._max_earnings_cache:
                    self._earnings_cache.popitem(last=False)
                return empty_payload

            if r.status_code != 200:
                msg = f"AlphAI Earnings returned HTTP {r.status_code}."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err("upstream_error", msg, status_code=r.status_code)

            self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
            self._burst_window.append(now_after)
            self._state["last_error"] = ""
            self._save_quota_state_locked()

        try:
            data = r.json()
        except Exception:
            return _err("parse_error", "AlphAI Earnings returned invalid JSON.")

        if not isinstance(data, dict):
            return _err("parse_error", "AlphAI Earnings returned unexpected payload shape.")

        raw_reports = data.get("reports")
        reports: list[dict[str, Any]] = []
        if isinstance(raw_reports, list):
            for rep in raw_reports:
                if not isinstance(rep, dict):
                    continue
                sess_raw = rep.get("session")
                sess_clean = str(sess_raw).strip().upper() if isinstance(sess_raw, str) and sess_raw.strip() else ""
                reports.append({
                    "uid": str(rep.get("uid") or "").strip(),
                    "period": str(rep.get("period") or rep.get("fiscal_period") or "").strip(),
                    "form": str(rep.get("form") or rep.get("filing_type") or "").strip(),
                    "reported_at": str(rep.get("reported_at") or rep.get("filed_at") or "").strip(),
                    "session": sess_clean,
                    "url": _sanitize_http_url(rep.get("url") or rep.get("filing_url")),
                })

        report_read = data.get("report_read") if isinstance(data.get("report_read"), dict) else None
        if not reports and not report_read:
            payload = {
                "ok": True,
                "ticker": sym,
                "empty": True,
                "cached": False,
                "reports": [],
                "uid_matched": False,
                "stale_read_mismatch": False,
                "numbers_verified": False,
                "status": self.get_status(daily_cap_override=daily_cap_override),
            }
        else:
            latest_rep = reports[0] if reports else {}
            read_uid = str((report_read or {}).get("uid") or "").strip()
            matched_rep = next((rep for rep in reports if rep["uid"] and rep["uid"] == read_uid), None) if read_uid else None
            latest_uid = str(latest_rep.get("uid") or "").strip()

            uid_matched = bool(read_uid and matched_rep is not None)
            stale_read_mismatch = bool(
                report_read is not None
                and latest_uid
                and read_uid != latest_uid
            )

            analysis = (report_read or {}).get("analysis")
            if not isinstance(analysis, dict):
                analysis = {}
            verdict_raw = str(analysis.get("verdict") or "").strip().lower()
            verdict = verdict_raw if verdict_raw in ("strong", "solid", "mixed", "weak") else ""
            vs_guidance = str(analysis.get("vs_prior_guidance") or "").strip()
            summary = str(analysis.get("summary") or analysis.get("headline") or "").strip()[:600]
            highlights_raw = analysis.get("highlights") or analysis.get("key_points") or []
            highlights = [str(x).strip()[:240] for x in highlights_raw[:5] if str(x or "").strip()] if isinstance(highlights_raw, list) else []
            numbers_verified = analysis.get("numbers_verified_from_document") is True

            payload = {
                "ok": True,
                "ticker": sym,
                "empty": False,
                "cached": False,
                "reports": reports[:6],
                "latest_report": latest_rep,
                "report_read_uid": read_uid,
                "uid_matched": uid_matched,
                "stale_read_mismatch": stale_read_mismatch,
                "matched_report_period": (matched_rep or {}).get("period") or "",
                "matched_report_form": (matched_rep or {}).get("form") or (latest_rep.get("form") or ""),
                "matched_report_at": (matched_rep or {}).get("reported_at") or (latest_rep.get("reported_at") or ""),
                "matched_report_session": (matched_rep or {}).get("session") or (latest_rep.get("session") or ""),
                "verdict": verdict,
                "vs_prior_guidance": vs_guidance,
                "summary": summary,
                "highlights": highlights,
                "numbers_verified": numbers_verified,
                "has_analysis": bool(verdict or vs_guidance or summary or highlights),
                "timestamp": now_after,
                "status": self.get_status(daily_cap_override=daily_cap_override),
            }

        with self._lock:
            self._earnings_cache[sym] = (now_after, ttl_sec, copy.deepcopy(payload))
            self._earnings_cache.move_to_end(sym)
            while len(self._earnings_cache) > self._max_earnings_cache:
                self._earnings_cache.popitem(last=False)
        return payload

    def get_insider_news(
        self,
        ticker: str,
        *,
        force: bool = False,
        cache_hours: int = 6,
        daily_cap_override: int | None = None,
    ) -> dict[str, Any]:
        """Fetch scored AlphAI Form 4 insider events (`GET /api/news/insider/?symbol=<SYM>&min_relevance=1&page_size=20`).

        Strictly follows @makeev's Issue #170 contract:
        - Always passes `min_relevance=1` and `page_size=20` so multiple same-accession
          events (e.g., direct sale score 4 + indirect sale score 3) are never hidden.
        - Handles `filing: null` on Form 4 rows, extracts 18-digit dashless accession
          strings from `original.url`, and groups rows 1-to-many by accession string.
        - Builds `scores_by_uid` keyed by `original.uid` for zero-quota joining with
          `/api/symbols/<SYM>/insider-trades/`.
        """
        sym_list = normalize_radar_tickers(ticker) if ticker else []
        sym = sym_list[0] if sym_list else ""
        if not sym:
            return {
                "ok": False,
                "ticker": "",
                "error_kind": "invalid_ticker",
                "events_by_accession": {},
                "scores_by_uid": {},
                "events": [],
                "event_count": 0,
                "error": "Invalid ticker symbol",
            }

        ttl_sec = max(1, min(24, int(cache_hours or 6))) * 3600.0

        def _err(
            kind: str,
            msg: str,
            *,
            rate_limited: bool = False,
            retry_after: int | None = None,
            status_code: int | None = None,
            extra: dict[str, Any] | None = None,
        ) -> dict[str, Any]:
            st = self.get_status(daily_cap_override=daily_cap_override)
            out: dict[str, Any] = {
                "ok": False,
                "ticker": sym,
                "error_kind": kind,
                "error": msg,
                "message": msg,
                "events_by_accession": {},
                "scores_by_uid": {},
                "events": [],
                "event_count": 0,
                "status": st,
            }
            if rate_limited:
                out["rate_limited"] = True
            if retry_after is not None:
                out["retry_after"] = retry_after
            if status_code is not None:
                out["status_code"] = status_code
            if extra:
                out.update(extra)
            return out

        with self._lock:
            self._rollover_if_new_day_locked()
            now = self._now()
            if not force:
                hit = self._insider_news_cache.get(sym)
                if hit and (now - hit[0] < hit[1]):
                    self._insider_news_cache.move_to_end(sym)
                    cached_res = copy.deepcopy(hit[2])
                    cached_res["cached"] = True
                    cached_res["status"] = self.get_status(daily_cap_override=daily_cap_override)
                    return cached_res

            key, blocked = self._check_quota_locked(now, daily_cap_override=daily_cap_override)
            if blocked is not None:
                extra_blk = {}
                if "reset_epoch" in blocked:
                    extra_blk = {"reset_epoch": blocked["reset_epoch"], "reset_utc": blocked["reset_utc"]}
                return _err(
                    blocked["error_kind"],
                    blocked["error"],
                    rate_limited=bool(blocked.get("rate_limited")),
                    retry_after=blocked.get("retry_after"),
                    extra=extra_blk or None,
                )

        url = f"{self._base_url}/api/news/insider/"
        params = {
            "symbol": sym,
            "min_relevance": 1,
            "page_size": 20,
        }
        try:
            r = requests.get(
                url,
                params=params,
                headers=self._headers(key),
                timeout=self._timeout,
                allow_redirects=False,
            )
        except requests.Timeout:
            return _err("timeout", "AlphAI Form 4 insider request timed out.")
        except requests.RequestException as e:
            return _err("network", f"AlphAI Form 4 insider network error ({type(e).__name__}).")

        if 300 <= r.status_code < 400:
            return _err(
                "redirect_blocked",
                f"AlphAI redirect HTTP {r.status_code} blocked for security.",
                status_code=r.status_code,
            )

        with self._lock:
            now_after = self._now()
            self._rollover_if_new_day_locked()
            self._apply_rate_headers_locked(r.headers, now_after)

            if r.status_code == 429:
                rl = self._handle_429_locked(r, now_after, ticker=sym)
                rl["events_by_accession"] = {}
                rl["scores_by_uid"] = {}
                rl["events"] = []
                rl["event_count"] = 0
                return rl

            if r.status_code in (401, 403):
                msg = f"Invalid or unauthorized AlphAI API key (HTTP {r.status_code})."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err("auth", msg, status_code=r.status_code)

            if r.status_code == 400:
                msg = "AlphAI Form 4 insider rejected query parameters (HTTP 400)."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err("bad_request", msg, status_code=400)

            if r.status_code == 204:
                self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
                self._burst_window.append(now_after)
                self._state["last_error"] = ""
                self._save_quota_state_locked()
                empty_payload = {
                    "ok": True,
                    "ticker": sym,
                    "cached": False,
                    "events_by_accession": {},
                    "scores_by_uid": {},
                    "events": [],
                    "event_count": 0,
                    "accession_count": 0,
                    "timestamp": now_after,
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }
                self._insider_news_cache[sym] = (now_after, ttl_sec, copy.deepcopy(empty_payload))
                self._insider_news_cache.move_to_end(sym)
                while len(self._insider_news_cache) > self._max_insider_cache:
                    self._insider_news_cache.popitem(last=False)
                return empty_payload

            if r.status_code != 200:
                msg = f"AlphAI Form 4 insider returned HTTP {r.status_code}."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err("upstream_error", msg, status_code=r.status_code)

            self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
            self._burst_window.append(now_after)
            self._state["last_error"] = ""
            self._save_quota_state_locked()

            try:
                data = r.json()
            except Exception:
                return _err("parse_error", "AlphAI Form 4 insider returned invalid JSON.")

            if isinstance(data, dict):
                raw_results = data.get("events")
                if not isinstance(raw_results, list):
                    raw_results = data.get("results")
                if not isinstance(raw_results, list):
                    raw_results = []
            elif isinstance(data, list):
                raw_results = data
            else:
                raw_results = []
            events_by_accession: dict[str, list[dict[str, Any]]] = {}
            scores_by_uid: dict[str, dict[str, Any]] = {}
            all_events: list[dict[str, Any]] = []
            seen_uids_by_acc: dict[str, set[str]] = {}
            seen_global_uids: set[str] = set()

            if isinstance(raw_results, list):
                for row in raw_results:
                    ev = _parse_insider_news_event(row)
                    if ev is None:
                        continue
                    uid = str(ev.get("uid") or "").strip()
                    acc_digits = ev.get("accession_digits")
                    if uid:
                        scores_by_uid[uid] = {
                            "relevance_score": ev.get("relevance_score"),
                            "title": ev.get("title") or "",
                            "url": ev.get("url") or "",
                            "transaction_code": ev.get("transaction_code") or "",
                            "total_value_usd": ev.get("total_value_usd"),
                        }
                    if acc_digits:
                        seen_acc = seen_uids_by_acc.setdefault(acc_digits, set())
                        if uid and uid in seen_acc:
                            continue
                        if uid:
                            seen_acc.add(uid)
                        events_by_accession.setdefault(acc_digits, []).append(ev)
                    if uid:
                        if uid in seen_global_uids:
                            continue
                        seen_global_uids.add(uid)
                    all_events.append(ev)

            payload = {
                "ok": True,
                "ticker": sym,
                "cached": False,
                "events_by_accession": events_by_accession,
                "scores_by_uid": scores_by_uid,
                "events": all_events,
                "event_count": len(all_events),
                "accession_count": len(events_by_accession),
                "timestamp": now_after,
                "status": self.get_status(daily_cap_override=daily_cap_override),
            }
            self._insider_news_cache[sym] = (now_after, ttl_sec, copy.deepcopy(payload))
            self._insider_news_cache.move_to_end(sym)
            while len(self._insider_news_cache) > self._max_insider_cache:
                self._insider_news_cache.popitem(last=False)
            return payload

    def get_symbol_insider_trades(
        self,
        ticker: str,
        *,
        page_size: int = 200,
        cursor: str = "",
        force: bool = False,
        cache_hours: int = 6,
        daily_cap_override: int | None = None,
    ) -> dict[str, Any]:
        """Fetch full per-symbol Form 4 insider trade history (`GET /api/symbols/<SYM>/insider-trades/`).

        Supports `page_size=200` across all AlphAI plans (Free/Basic/Pro), strictly validates
        `<SYM>` before URL interpolation, and joins `news_uid` against any locally cached
        `/api/news/insider/` scores at 0 extra quota spend.
        """
        sym_list = normalize_radar_tickers(ticker) if ticker else []
        sym = sym_list[0] if sym_list else ""
        if not sym:
            return {
                "ok": False,
                "ticker": "",
                "error_kind": "invalid_ticker",
                "results": [],
                "total": 0,
                "next_cursor": None,
                "summary": {},
                "error": "Invalid ticker symbol",
            }

        clean_ps = max(1, min(200, _parse_int(page_size) or 200))
        clean_cursor = str(cursor or "").strip()[:4096]
        ttl_sec = max(1, min(24, int(cache_hours or 6))) * 3600.0

        def _summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
            buy_c = sell_c = disp_c = scored_c = 0
            buy_v = sell_v = 0.0
            for it in rows:
                tc = str(it.get("transaction_code") or "").upper()
                v = _parse_float(it.get("total_value_usd")) or 0.0
                if tc == "P":
                    buy_c += 1
                    buy_v += v
                elif tc == "S":
                    sell_c += 1
                    sell_v += v
                elif tc == "D":
                    disp_c += 1
                if it.get("relevance_score") is not None:
                    scored_c += 1
            return {
                "total": len(rows),
                "buy_count": buy_c,
                "sell_count": sell_c,
                "disposition_count": disp_c,
                "buy_value_usd": round(buy_v, 2),
                "sell_value_usd": round(sell_v, 2),
                "scored_count": scored_c,
            }

        def _err(
            kind: str,
            msg: str,
            *,
            rate_limited: bool = False,
            retry_after: int | None = None,
            status_code: int | None = None,
            extra: dict[str, Any] | None = None,
        ) -> dict[str, Any]:
            st = self.get_status(daily_cap_override=daily_cap_override)
            out: dict[str, Any] = {
                "ok": False,
                "ticker": sym,
                "error_kind": kind,
                "error": msg,
                "message": msg,
                "results": [],
                "total": 0,
                "next_cursor": None,
                "summary": _summarize([]),
                "status": st,
            }
            if rate_limited:
                out["rate_limited"] = True
            if retry_after is not None:
                out["retry_after"] = retry_after
            if status_code is not None:
                out["status_code"] = status_code
            if extra:
                out.update(extra)
            return out

        def _rejoin_cached_scores_locked(rows: list[dict[str, Any]]) -> None:
            news_hit = self._insider_news_cache.get(sym)
            if not news_hit or not isinstance(news_hit[2], dict):
                return
            scores_map = news_hit[2].get("scores_by_uid")
            if not isinstance(scores_map, dict) or not scores_map:
                return
            for it in rows:
                nuid = it.get("news_uid")
                if nuid and nuid in scores_map:
                    sc = scores_map[nuid]
                    if isinstance(sc, dict) and sc.get("relevance_score") is not None:
                        it["relevance_score"] = int(sc["relevance_score"])
                        it["score_joined"] = True
                        if not it.get("news_title") and sc.get("title"):
                            it["news_title"] = str(sc["title"]).strip()
                        if not it.get("url") and sc.get("url"):
                            it["url"] = _sanitize_http_url(sc["url"])

        with self._lock:
            self._rollover_if_new_day_locked()
            now = self._now()
            if not force and not clean_cursor:
                hit = self._insider_trades_cache.get(sym)
                if hit and (now - hit[0] < hit[1]):
                    self._insider_trades_cache.move_to_end(sym)
                    cached_res = copy.deepcopy(hit[2])
                    # Re-join any newly cached /api/news/insider/ scores at 0 quota
                    _rejoin_cached_scores_locked(cached_res.get("results") or [])
                    cached_res["summary"] = _summarize(cached_res.get("results") or [])
                    cached_res["cached"] = True
                    cached_res["status"] = self.get_status(daily_cap_override=daily_cap_override)
                    return cached_res

            key, blocked = self._check_quota_locked(now, daily_cap_override=daily_cap_override)
            if blocked is not None:
                extra_blk = {}
                if "reset_epoch" in blocked:
                    extra_blk = {"reset_epoch": blocked["reset_epoch"], "reset_utc": blocked["reset_utc"]}
                return _err(
                    blocked["error_kind"],
                    blocked["error"],
                    rate_limited=bool(blocked.get("rate_limited")),
                    retry_after=blocked.get("retry_after"),
                    extra=extra_blk or None,
                )

        url = f"{self._base_url}/api/symbols/{sym}/insider-trades/"
        params: dict[str, Any] = {"page_size": clean_ps}
        if clean_cursor:
            params["cursor"] = clean_cursor

        try:
            r = requests.get(
                url,
                params=params,
                headers=self._headers(key),
                timeout=self._timeout,
                allow_redirects=False,
            )
        except requests.Timeout:
            return _err("timeout", "AlphAI insider trades request timed out.")
        except requests.RequestException as e:
            return _err("network", f"AlphAI insider trades network error ({type(e).__name__}).")

        if 300 <= r.status_code < 400:
            return _err(
                "redirect_blocked",
                f"AlphAI redirect HTTP {r.status_code} blocked for security.",
                status_code=r.status_code,
            )

        with self._lock:
            now_after = self._now()
            self._rollover_if_new_day_locked()
            self._apply_rate_headers_locked(r.headers, now_after)

            if r.status_code == 429:
                rl = self._handle_429_locked(r, now_after, ticker=sym)
                rl["results"] = []
                rl["total"] = 0
                rl["next_cursor"] = None
                rl["summary"] = _summarize([])
                return rl

            if r.status_code in (401, 403):
                msg = f"Invalid or unauthorized AlphAI API key (HTTP {r.status_code})."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err("auth", msg, status_code=r.status_code)

            if r.status_code == 400:
                msg = "AlphAI insider trades rejected query parameters (HTTP 400)."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err("bad_request", msg, status_code=400)

            if r.status_code == 204:
                self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
                self._burst_window.append(now_after)
                self._state["last_error"] = ""
                self._save_quota_state_locked()
                empty_payload = {
                    "ok": True,
                    "ticker": sym,
                    "empty": True,
                    "cached": False,
                    "page_size": clean_ps,
                    "results": [],
                    "total": 0,
                    "next_cursor": None,
                    "summary": _summarize([]),
                    "timestamp": now_after,
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }
                if not clean_cursor:
                    self._insider_trades_cache[sym] = (now_after, ttl_sec, copy.deepcopy(empty_payload))
                    self._insider_trades_cache.move_to_end(sym)
                    while len(self._insider_trades_cache) > self._max_insider_cache:
                        self._insider_trades_cache.popitem(last=False)
                return empty_payload

            if r.status_code != 200:
                msg = f"AlphAI insider trades returned HTTP {r.status_code}."
                self._state["last_error"] = msg
                self._save_quota_state_locked()
                return _err("upstream_error", msg, status_code=r.status_code)

            self._state["local_calls_today"] = int(self._state.get("local_calls_today") or 0) + 1
            self._burst_window.append(now_after)
            self._state["last_error"] = ""
            self._save_quota_state_locked()

            try:
                data = r.json()
            except Exception:
                return _err("parse_error", "AlphAI insider trades returned invalid JSON.")

            news_hit = self._insider_news_cache.get(sym)
            scores_map = (
                news_hit[2].get("scores_by_uid")
                if news_hit and isinstance(news_hit[2], dict)
                else {}
            )

            if isinstance(data, dict):
                raw_results = data.get("events")
                if not isinstance(raw_results, list):
                    raw_results = data.get("results")
                if not isinstance(raw_results, list):
                    raw_results = []
            elif isinstance(data, list):
                raw_results = data
            else:
                raw_results = []
            parsed_rows: list[dict[str, Any]] = []
            if isinstance(raw_results, list):
                for row in raw_results:
                    parsed = _parse_insider_trade_row(row, scores_by_uid=scores_map)
                    if parsed is not None:
                        parsed_rows.append(parsed)

            next_cursor = None
            if isinstance(data, dict):
                raw_nc = data.get("next_cursor") or data.get("cursor")
                if raw_nc is not None:
                    next_cursor = str(raw_nc).strip() or None

            payload = {
                "ok": True,
                "ticker": sym,
                "empty": len(parsed_rows) == 0,
                "cached": False,
                "page_size": clean_ps,
                "results": parsed_rows,
                "total": len(parsed_rows),
                "next_cursor": next_cursor,
                "summary": _summarize(parsed_rows),
                "timestamp": now_after,
                "status": self.get_status(daily_cap_override=daily_cap_override),
            }
            if not clean_cursor:
                self._insider_trades_cache[sym] = (now_after, ttl_sec, copy.deepcopy(payload))
                self._insider_trades_cache.move_to_end(sym)
                while len(self._insider_trades_cache) > self._max_insider_cache:
                    self._insider_trades_cache.popitem(last=False)
            return payload
