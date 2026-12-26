"""BamSEC SEC filings provider, parser, and caching service."""
from __future__ import annotations

from collections import OrderedDict
import html
import logging
import re
import threading
import time
from typing import Any

import requests

log = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)

# Categorization for form badges
OFFERING_FORMS = {"S-1", "S-1/A", "S-3", "S-3/A", "F-1", "F-1/A", "F-3", "F-3/A",
                  "424B1", "424B2", "424B3", "424B4", "424B5", "424B7", "424B8",
                  "DRS", "DRS/A", "RW", "POS AM", "POS EX", "20FR12B"}
NEWS_FORMS = {"8-K", "8-K/A", "6-K", "6-K/A"}
OWNERSHIP_FORMS = {"3", "3/A", "4", "4/A", "5", "5/A", "SC 13D", "SC 13D/A", "SC 13G", "SC 13G/A", "144"}
FINANCIAL_FORMS = {"10-K", "10-K/A", "10-Q", "10-Q/A", "20-F", "20-F/A", "40-F"}


def form_group(form: str) -> str:
    """Return semantic group for a SEC filing form."""
    norm = form.strip().upper()
    if norm in NEWS_FORMS:
        return "news"
    if norm in OFFERING_FORMS:
        return "offering"
    if norm in OWNERSHIP_FORMS:
        return "ownership"
    if norm in FINANCIAL_FORMS:
        return "financial"
    return "other"


_ACCESSION_URL_RE = re.compile(
    r"^(?:https://(?:www\.)?bamsec\.com)?/filing/([0-9]{9,18})/?(?:[?#].*)?$"
)

# High-precision, linear-time patterns identifying offering/dilution disclosures inside 8-K / 6-K titles.
# Intentionally avoids generic Item 1.01 ("Material Definitive Agreement") alone to prevent false positives.
_OFFERING_NEWS_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(?:item\s*3\.02|unregistered\s+sales?\s+of\s+equity\s+securities)\b", re.I), "Item 3.02 · Unregistered Equity"),
    (re.compile(r"\b(?:private\s+placement|pipe\s+financing)\b", re.I), "Private Placement"),
    (re.compile(r"\bregistered\s+direct\b", re.I), "Registered Direct"),
    (re.compile(r"\b(?:at-the-market|atm\s+(?:offering|equity|program|sales?\s+agreement|facility)|equity\s+distribution\s+agreement|standby\s+equity\s+purchase\s+agreement)\b", re.I), "ATM / Equity Line"),
    (re.compile(r"\b(?:public|underwritten|best\s+efforts|follow-on|secondary|direct|equity|share|stock|unit)\s+offering\b", re.I), "Public / Equity Offering"),
    (re.compile(r"\b(?:securities\s+purchase\s+agreement|underwriting\s+agreement|placement\s+agency\s+agreement|shelf\s+takedown)\b", re.I), "Offering Agreement"),
    (re.compile(r"\b(?:warrant\s+inducement|inducement\s+offer|pre-funded\s+warrants?|convertible\s+(?:note|debenture)s?\s+(?:offering|financing|purchase))\b", re.I), "Warrants / Convertible"),
)


def extract_accession(url: str | None) -> str | None:
    """Normalize a BamSEC filing path/URL into a canonical 18-digit SEC accession number."""
    if not isinstance(url, str):
        return None
    m = _ACCESSION_URL_RE.match(url.strip())
    if not m:
        return None
    digits = m.group(1).zfill(18)
    return f"{digits[:10]}-{digits[10:12]}-{digits[12:]}"


def classify_offering_news(form: str, title: str) -> str:
    """Return a concise offering reason if an 8-K/6-K title discloses a financing/offering, else ''."""
    if form.strip().upper() not in NEWS_FORMS:
        return ""
    text = (title or "").strip()
    if not text:
        return ""
    for pattern, label in _OFFERING_NEWS_RULES:
        if pattern.search(text):
            return label
    return ""


def _build_filing_item(cat_name: str, href: str, form_raw: str, title_raw: str, date_raw: str) -> dict[str, Any]:
    form = form_raw.strip()
    clean_t = re.sub(r"<[^>]+>", " ", title_raw)
    clean_t = re.sub(r"\s+", " ", html.unescape(clean_t)).strip()
    if not clean_t or set(clean_t).issubset({"#", " "}):
        clean_t = f"{form} Filing"

    link = f"https://www.bamsec.com{href.strip()}"
    date = date_raw.strip()
    group = form_group(form)
    offering_reason = classify_offering_news(form, clean_t)
    offering_related = (group == "offering") or bool(offering_reason)

    return {
        "category": cat_name,
        "form": form,
        "group": group,
        "title": clean_t,
        "date": date,
        "url": link,
        "accession": extract_accession(link),
        "offering_related": offering_related,
        "offering_reason": offering_reason,
    }


class BamSECService:
    """Fetches, parses, and caches SEC filings directly from BamSEC."""

    def __init__(self, ttl: float = 120.0, timeout: float = 7.0, max_cache: int = 200) -> None:
        self.ttl = ttl
        self.timeout = timeout
        self._max_cache = max_cache
        self._cache: OrderedDict[str, tuple[float, float, dict[str, Any]]] = OrderedDict()
        self._lock = threading.Lock()

    def get_filings(self, ticker: str, force: bool = False) -> dict[str, Any]:
        """Fetch categorized filings for ticker. Returns cached result if within TTL."""
        sym = ticker.split(":")[-1].strip().upper()
        if not sym:
            return {
                "ticker": "",
                "company": "",
                "bamsec_url": "",
                "categories": {},
                "all_filings": [],
                "total": 0,
                "error": "Empty symbol",
            }

        now = time.time()
        with self._lock:
            hit = self._cache.get(sym)
            if hit and not force and (now - hit[0] < hit[1]):
                self._cache.move_to_end(sym)
                return hit[2]

        url = f"https://www.bamsec.com/search?q={sym}"
        headers = {
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

        try:
            r = requests.get(url, headers=headers, timeout=self.timeout, allow_redirects=True)
            if r.status_code != 200:
                res = {
                    "ticker": sym,
                    "company": sym,
                    "bamsec_url": r.url or url,
                    "categories": {},
                    "all_filings": [],
                    "total": 0,
                    "error": f"BamSEC returned HTTP {r.status_code}",
                }
                # Do not cache transient 429 / 5xx errors; use short 15s negative TTL for 4xx not-found
                if r.status_code not in (429,) and r.status_code < 500:
                    with self._lock:
                        self._cache[sym] = (now, min(15.0, self.ttl), res)
                        self._cache.move_to_end(sym)
                        while len(self._cache) > self._max_cache:
                            self._cache.popitem(last=False)
                return res

            parsed = self.parse_html(sym, r.text, r.url)
            with self._lock:
                self._cache[sym] = (now, self.ttl, parsed)
                self._cache.move_to_end(sym)
                while len(self._cache) > self._max_cache:
                    self._cache.popitem(last=False)
            return parsed

        except Exception as e:
            log.warning("BamSEC request failed for %s: %s", sym, e)
            return {
                "ticker": sym,
                "company": sym,
                "bamsec_url": url,
                "categories": {},
                "all_filings": [],
                "total": 0,
                "error": str(e),
            }

    @staticmethod
    def parse_html(sym: str, raw_html: str, final_url: str) -> dict[str, Any]:
        """Parse BamSEC HTML into structured categorized filings."""
        # Check if BamSEC redirected to entity search or no results
        if "/companies/" not in final_url and "filing" not in raw_html:
            return {
                "ticker": sym,
                "company": sym,
                "bamsec_url": final_url,
                "categories": {},
                "all_filings": [],
                "total": 0,
                "error": "No company page found on BamSEC",
            }

        # Parse company name
        comp_match = re.search(r'<h1[^>]*class="[^"]*company-name[^"]*"[^>]*>([\s\S]*?)</h1>', raw_html)
        if comp_match:
            comp_name = re.sub(r'<[^>]+>', '', comp_match.group(1)).strip()
        else:
            title_match = re.search(r'<title>([\s\S]*?)</title>', raw_html)
            if title_match:
                raw_t = title_match.group(1)
                # e.g. "AI OKTO CORP. – Filings and Transcripts – BamSEC"
                clean_t = html.unescape(raw_t).replace("&ndash;", "-").split("–")[0].split("-")[0].strip()
                comp_name = re.sub(r'\s+', ' ', clean_t)
            else:
                comp_name = sym

        # Regex to match individual filing anchor items in BamSEC
        filing_pattern = re.compile(
            r'<a\s+[^>]*href="(/filing/[^"]+)"[^>]*>'
            r'[\s\S]*?<span class="label-left"[^>]*>\s*([^<]+?)\s*</span>'
            r'[\s\S]*?<div class="label-center[^"]*">\s*([\s\S]*?)\s*</div>'
            r'[\s\S]*?<div class="label-right">\s*([^<]+?)\s*</div>',
            re.DOTALL
        )

        # Split by category headers: <h2>Category Name ...</h2>
        # Typically: Financials, Prospectuses and Registrations, Ownership, News, Proxies, Other
        cat_splits = re.split(r'<h2[^>]*>\s*([A-Za-z0-9 &/\-]+?)\s*(?:<small[\s\S]*?)?</h2>', raw_html)

        categories: dict[str, list[dict[str, Any]]] = {}
        all_filings: list[dict[str, Any]] = []

        if len(cat_splits) > 1:
            for i in range(1, len(cat_splits), 2):
                cat_name = cat_splits[i].strip()
                cat_html = cat_splits[i + 1]
                cat_items = []
                for href, form_raw, title_raw, date_raw in filing_pattern.findall(cat_html):
                    item = _build_filing_item(cat_name, href, form_raw, title_raw, date_raw)
                    cat_items.append(item)
                    all_filings.append(item)
                categories[cat_name] = cat_items
        else:
            # Fallback when sections are not split by H2
            for href, form_raw, title_raw, date_raw in filing_pattern.findall(raw_html):
                item = _build_filing_item("Filings", href, form_raw, title_raw, date_raw)
                all_filings.append(item)
            categories["Filings"] = all_filings

        return {
            "ticker": sym,
            "company": comp_name,
            "bamsec_url": final_url,
            "categories": categories,
            "all_filings": all_filings,
            "total": len(all_filings),
            "timestamp": time.time(),
        }
