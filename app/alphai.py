"""Opt-in AlphAI SEC 8-K offering overlay service (MCP-ready, pure Python).

Zero GUI/WebView or Bottle dependencies so both Bottle HTTP routes and future
NewsAlerts MCP servers (Phase 1 In-App and Phase 2 Headless --mcp) invoke the
exact same service layer.
"""
from __future__ import annotations

from collections import OrderedDict, deque
import copy
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
import logging
from pathlib import Path
import re
import threading
import time
from typing import Any, Callable

import requests

from .config import APP_DIR, find_secrets_file, read_secret_value, save_secret_value
from .version import get_version

log = logging.getLogger(__name__)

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
    },
    "basic": {
        "tier": "basic",
        "burst_per_min": 60,
        "daily_limit": 10000,
        "soft_daily_cap": 10000,
        "page_size": 20,
        "archive_days": 90,
    },
    "pro": {
        "tier": "pro",
        "burst_per_min": 150,
        "daily_limit": 100000,
        "soft_daily_cap": 100000,
        "page_size": 50,
        "archive_days": 180,
    },
}

_ACCESSION_DIGITS_RE = re.compile(r"[^0-9]")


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

    def _load_quota_state(self) -> None:
        try:
            if self._quota_path.is_file():
                raw = json.loads(self._quota_path.read_text(encoding="utf-8"))
                if isinstance(raw, dict):
                    merged = self._default_quota_state()
                    merged.update(raw)
                    self._state = merged
        except Exception as e:
            log.debug("Unable to read %s: %s", self._quota_path, e)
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
            # Reset cached ticker results and daily exhaustion when key changes
            self._cache.clear()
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

            # 2. Check API key
            key = self.get_api_key()
            if not key:
                return {
                    "ok": False,
                    "ticker": sym,
                    "error_kind": "missing_key",
                    "matches_by_accession": {},
                    "error": "No AlphAI API key configured in keys.toml.",
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }

            # 3. Check upstream daily exhaustion pause
            exhausted_until = float(self._state.get("daily_exhausted_until") or 0.0)
            upstream_rem = self._state.get("upstream_remaining")
            if exhausted_until > now or (upstream_rem is not None and int(upstream_rem) <= 0):
                rst = int(self._state.get("upstream_reset") or _next_utc_midnight(now))
                reset_utc = datetime.fromtimestamp(rst, tz=timezone.utc).strftime("%H:%M UTC")
                msg = f"AlphAI daily quota exhausted. Paused until {reset_utc}."
                return {
                    "ok": False,
                    "ticker": sym,
                    "rate_limited": True,
                    "error_kind": "daily_exhausted",
                    "retry_after": max(1, int(rst - now)),
                    "reset_epoch": rst,
                    "reset_utc": reset_utc,
                    "matches_by_accession": {},
                    "error": msg,
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }

            # 4. Check local soft/configured daily cap
            eff_daily_cap = self._effective_daily_cap_locked(daily_cap_override)
            local_calls = int(self._state.get("local_calls_today") or 0)
            if local_calls >= eff_daily_cap:
                rst = int(self._state.get("upstream_reset") or _next_utc_midnight(now))
                reset_utc = datetime.fromtimestamp(rst, tz=timezone.utc).strftime("%H:%M UTC")
                msg = f"Local AlphAI daily cap reached ({local_calls}/{eff_daily_cap}). Resets {reset_utc}."
                return {
                    "ok": False,
                    "ticker": sym,
                    "rate_limited": True,
                    "error_kind": "local_daily_cap",
                    "retry_after": max(1, int(rst - now)),
                    "reset_epoch": rst,
                    "reset_utc": reset_utc,
                    "matches_by_accession": {},
                    "error": msg,
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }

            # 5. Check active Retry-After burst cooldown
            burst_until = float(self._state.get("burst_until") or 0.0)
            if burst_until > now:
                wait_sec = max(1, int(round(burst_until - now)))
                msg = f"AlphAI burst cooldown active — retry in {wait_sec}s."
                return {
                    "ok": False,
                    "ticker": sym,
                    "rate_limited": True,
                    "error_kind": "burst_cooldown",
                    "retry_after": wait_sec,
                    "matches_by_accession": {},
                    "error": msg,
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }

            # 6. Check local sliding 60-second burst guard
            self._prune_burst_window_locked(now)
            eff_burst = self._effective_burst_cap_locked()
            if len(self._burst_window) >= eff_burst:
                oldest = self._burst_window[0]
                wait_sec = max(1, int(round((oldest + 60.0) - now)))
                msg = f"Local AlphAI per-minute cap reached ({eff_burst}/min) — retry in {wait_sec}s."
                return {
                    "ok": False,
                    "ticker": sym,
                    "rate_limited": True,
                    "error_kind": "local_burst_cap",
                    "retry_after": wait_sec,
                    "matches_by_accession": {},
                    "error": msg,
                    "status": self.get_status(daily_cap_override=daily_cap_override),
                }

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
