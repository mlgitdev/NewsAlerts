# Parked Handover Plan — Issue #212: Zero-Key SEC XBRL Cash Runway, Share-Dilution Curve & Baby-Shelf Overhang

- **Tracking Issue**: [#212 — `feat(dilution): add zero-key SEC XBRL cash runway, dilution curve, and baby-shelf overhang`](https://github.com/mlgitdev/NewsAlerts/issues/212)
- **Roadmap Track**: Track 1 — SEC Filings, Dilution Intelligence & Catalyst Integrations ([`docs/ROADMAP.md`](../../docs/ROADMAP.md))
- **Baseline Snapshot**: Authored against `v3.14.0` (`main` @ `a646436`; inspect `app/earnings.py`, `app/bamsec.py`, `app/profile.py`, and `web/js/news.js` before coding).

---

## 1. Problem Statement & Two-Layer Architecture

NewsAlerts already flags *filing events* (`S-3`, `F-3`, `424B*`, `8-K`/`6-K` placements via `app/bamsec.py` and opt-in `app/alphai.py`), but small-cap momentum traders also need the **quantitative overhang metrics** that paid tools like *DilutionTracker* (`$49–$89/mo`) calculate:
1. **Cash & Short-Term Investments vs. Quarterly Operating Burn -> Cash Runway (in Months)** (immediacy of dilution risk),
2. **Historical Share-Count Expansion (`8–12` Quarters)** (exposing serial diluters that expanded shares `200%–500%+`),
3. **Active 3-Year `S-3`/`F-3` Shelf Lifespan & SEC General Instruction `I.B.6` ("Baby Shelf") `< $75M` Float `1/3` Cap**,
4. **Trailing `6m / 12m / 24m` Offering Frequency ("Serial Diluter" Counter)**, and
5. **Unstructured Footnote Overhang** (remaining ATM `$` capacity and active warrant / convertible-note strike tables).

### Why Two Layers (Critical Design Invariant)
- **Layer 1 (Ship First — 100% Deterministic, Zero-Key Pure Python)**: Uses official SEC EDGAR `companyfacts` XBRL JSON + `submissions` JSON. Zero API keys, zero heuristics on unstructured prose.
- **Layer 2 (MCP-Ready Footnote Context Hook for Track 2 BYOK AI)**: Remaining ATM dollars and warrant strike/reset tables live in free-form `424B5` and `10-Q` HTML prose footnotes and are frequently invalidated by subsequent `1-for-N` reverse splits (`8-K Item 5.03`). **Never use fragile regex to guess warrant strike tables**—unsplit-adjusted pre-split strikes (`4.2M warrants @ $0.50` after a `1:20` split) mislead traders worse than showing nothing. Instead, `app/dilution.py` exposes `get_dilution_filing_context(ticker)` returning bounded plain-text slices (`<= 24 KB`) of the latest `424B*` cover, `10-Q`/`10-K` Equity/Warrant/Debt footnotes, and subsequent `8-K` split filings for Track 2's planned BYOK LLM / `/dilution` skill, kept visually separate from verified XBRL numbers.

---

## 2. Verified Zero-Key SEC EDGAR Endpoints, Pacing & Memory Safety

### 2.1 Shared SEC EDGAR Client Helper (Refactor Cleanly with `app/earnings.py`)
`app/earnings.py` already defines:
- `SEC_CIK_MAP_URL = "https://www.sec.gov/files/company_tickers.json"` cached for 24h in `APP_DIR/sec_cik_cache.json`
- `SEC_SUBMISSIONS_TMPL = "https://data.sec.gov/submissions/CIK{cik}.json"`
- SEC Fair-Access `User-Agent` header (`NewsAlerts/<version> ...`).

**Refactor Rule (`ponytail-review` Lean Check)**: Extract or share the `ticker -> 10-digit CIK` lookup, SEC `User-Agent` header builder, and a **process-wide thread-safe SEC request pacer (`min_sec_gap = 0.20s` -> max `5 req/s`, well below SEC's `10 req/s` fair-access limit)** between `app/earnings.py` and `app/dilution.py` (e.g., `app/sec_edgar.py` or shared helper) so concurrent Earnings + Dilution fetches never race `sec_cik_cache.json` writes or exceed SEC rate limits.

### 2.2 `companyfacts` XBRL Endpoint & Memory Cap
- **URL**: `https://data.sec.gov/api/xbrl/companyfacts/CIK{cik.zfill(10)}.json`
- **Memory Guardrail (Mandatory)**: For decades-old large-cap filers, raw `companyfacts` JSON can reach `5–18 MB`.
  1. Stream response bytes with a hard ceiling (`MAX_COMPANYFACTS_BYTES = 25 * 1024 * 1024`, `timeout=10.0s`).
  2. Immediately extract only the compact normalized summary dict (`< 4 KB`: latest cash, de-cumulated burn, 12 share-count points, shelf & offering summary) and discard the parsed `companyfacts` dict before storing in `_cache` (`OrderedDict`, `max_entries=150`, `ttl=1800s`). **Never cache raw `companyfacts` payloads in memory**, and never cache HTTP `403`/`429`/`5xx` or transient network errors.

---

## 3. Exact XBRL Extraction Rules & Accounting Edge Cases

### 3.1 Currency / Foreign-Issuer Unit Guard (`20-F` / `40-F`)
- Every XBRL tag stores facts under `facts[taxonomy][tag]["units"][unit_code]`.
- Many foreign small-cap runners (`20-F` / `6-K` filers in China, Hong Kong, Canada, Israel, Europe) report XBRL monetary facts in `CNY`, `HKD`, `CAD`, `ILS`, or `EUR` rather than `USD`!
- **Rule**: Always record `currency` (`"USD"`, `"CNY"`, `"CAD"`, etc.) from `units`. Prefer `"USD"` when available; if only a non-USD currency exists, format cash & burn with that explicit ISO currency prefix (e.g., `CNY 38.4M`) and **never** format non-USD values with bare `$` or mix non-USD cash against a `USD` market-cap/float number. (Note: `Runway (Months) = Cash / Monthly Burn` is dimensionless and still valid when Cash and Operating Cash Flow share the exact same currency & period!)

### 3.2 Latest Cash & Short-Term Investments (Instant Balance-Sheet Facts)
Filter facts from periodic forms (`10-Q`, `10-Q/A`, `10-K`, `10-K/A`, `20-F`, `20-F/A`, `40-F`, `40-F/A`) that are **instant** balance-sheet frames (`"end"` present, `"start"` absent), picking the most recent `end` date (within trailing 18 months so defunct 5-year-old filings aren't treated as current cash; tie-break by latest `filed` date):
1. `us-gaap:CashCashEquivalentsAndShortTermInvestments`
2. `us-gaap:CashAndCashEquivalentsAtCarryingValue` (+ add `us-gaap:ShortTermInvestments` or `us-gaap:MarketableSecuritiesCurrent` **only** if reported for the exact same `end` date & `accn`)
3. `us-gaap:CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents` (fallback; set `includes_restricted_cash = True` so UI shows `*incl. restricted`)
4. `ifrs-full:CashAndCashEquivalents` (+ `ifrs-full:OtherCurrentFinancialAssets` only when clearly short-term deposits, or keep conservative `CashAndCashEquivalents` alone for IFRS `20-F`).

### 3.3 De-Cumulating YTD Operating Cash Flow (`10-Q` 6M/9M Trap!)
In SEC XBRL, `us-gaap:NetCashProvidedByUsedInOperatingActivities` (and `ifrs-full:CashFlowsFromUsedInOperatingActivities`) in Q2 and Q3 `10-Q` filings is normally tagged as **6-month YTD (`~180d`)** and **9-month YTD (`~270d`)**, **not** standalone 3-month burn! Dividing a 9-month YTD burn by `3` overstates monthly burn by **3×** and understates cash runway by **3×**.

**Mandatory De-Cumulation Algorithm**:
For duration facts (`start` and `end` both present, `days = (end_date - start_date).days`) matching or closest to the latest cash `end` date:
- **`75 <= days <= 105` (`3M` standalone quarter)**: `monthly_burn_cf = val / 3.0`, `burn_basis = "3M Qtr"`.
- **`165 <= days <= 195` (`6M` YTD)**: Look for a `75..105d` fact sharing the exact same `start` date (`val_3m`). If found, standalone Q2 = `val - val_3m` -> `monthly_burn_cf = (val - val_3m) / 3.0` (`burn_basis = "3M Qtr (derived)"`); otherwise `monthly_burn_cf = val / 6.0` (`burn_basis = "6M YTD avg"`).
- **`255 <= days <= 285` (`9M` YTD)**: Look for a `165..195d` fact sharing the exact same `start` date (`val_6m`). If found, standalone Q3 = `val - val_6m` -> `monthly_burn_cf = (val - val_6m) / 3.0` (`burn_basis = "3M Qtr (derived)"`); otherwise `monthly_burn_cf = val / 9.0` (`burn_basis = "9M YTD avg"`).
- **`345 <= days <= 380` (`12M` FY `10-K`/`20-F`)**: Look for a `255..285d` fact sharing the exact same `start` date (`val_9m`). If found, standalone Q4 = `val - val_9m` -> `monthly_burn_cf = (val - val_9m) / 3.0`; otherwise `monthly_burn_cf = val / 12.0` (`burn_basis = "12M FY avg"`).
- **Runway Classification**:
  - `monthly_burn_cf >= 0`: `runway_status = "cash_flow_positive"`, `runway_months = None` (green badge: `Cash-Flow Positive`).
  - `monthly_burn_cf < 0`: `runway_months = round(cash_total / abs(monthly_burn_cf), 1)`:
    - `< 6.0`: `"high_risk"` (rose/red badge: `X.X mo Runway · High Dilution Risk`)
    - `6.0 .. 12.0`: `"watch"` (amber badge: `X.X mo Runway · Watch`)
    - `> 12.0`: `"healthy"` (mint/green badge: `X.X mo Runway`).

### 3.4 Historical Share-Count Dilution Curve & Reverse-Split Guard
- Tag priority (`shares` unit, instant frames across periodic filings, deduplicated by `end` date keeping latest `filed`, last `12` periods):
  1. `dei:EntityCommonStockSharesOutstanding` (cover-page actual shares as of filing)
  2. `us-gaap:CommonStockSharesOutstanding`
  3. `ifrs-full:NumberOfSharesIssued` / `ifrs-full:IssuedCapital` (only when `units` contains `"shares"`).
- **Reverse-Split Guard**: Cover-page `EntityCommonStockSharesOutstanding` is reported unadjusted as of each historical filing date. If any sequential period drops by `> 60%` (`curr_shares < 0.40 * prev_shares`) OR `submissions` contains an `8-K` / `6-K` whose title/items indicate a reverse stock split, set `split_detected = True` and show an amber **`Reverse Split in Window`** pill instead of reporting a negative YoY `% dilution` that looks like a share buyback!

### 3.5 Active `S-3` / `F-3` Shelf Lifespan & SEC `I.B.6` "Baby Shelf" 1/3 Cap
From `submissions/CIK{cik10}.json` (`filings.recent`):
- Locate `S-3`, `F-3`, `S-3/A`, `F-3/A`, `S-3ASR`, `F-3ASR`, and `EFFECT` filings within the trailing **3 years (`1,095 days`)** per SEC Rule 415(a)(5):
  - Distinguish `Effective Shelf` (`S-3ASR`/`F-3ASR` auto-effective on filing, or `S-3`/`F-3` followed by an `EFFECT` notice / `424B5` takedown) vs. `Pending Shelf` (`S-3`/`F-3` filed with no `EFFECT` or `424B5` yet) vs. `No Active Shelf`.
- **SEC Baby Shelf (`General Instruction I.B.6`) Check**:
  - Using `float_shares` and `price` from `StockProfileService` / `TVClient` (`float_mv_usd = float_shares * price` when both are finite and `> 0`):
    - If `float_mv_usd < 75_000_000`: `baby_shelf_restricted = True`, `est_12m_baby_shelf_cap_usd = round(float_mv_usd / 3.0)`. Label in UI as **`Baby Shelf (I.B.6 < $75M Float) · Est. 1/3 Cap ~$X.XM / 12m`** with tooltip noting SEC `I.B.6` computes exact legal capacity off the highest 60-day non-affiliate float price minus prior 12-month `I.B.6` sales.
    - If `float_mv_usd >= 75_000_000`: `baby_shelf_restricted = False` (**`Full Shelf Eligible (I.B.1 >= $75M Float)`**).
- **Trailing Offering Velocity**:
  - Count `424B1..424B8`, `S-1`, `F-1`, and `app.bamsec.classify_offering_news()`-positive `8-K`/`6-K` filings in `submissions` over trailing `6m (180d)`, `12m (365d)`, and `24m (730d)`, plus `last_offering_date` and `days_since_last_offering`.

---

## 4. Exact Files, Config & UI Contracts Touched

1. **`app/sec_edgar.py` *(Optional small shared helper)* & `app/dilution.py` *(NEW — Pure-Python MCP-Ready Service)***:
   - Zero `pywebview` or `bottle` imports.
   - `DilutionService.get_dilution_summary(ticker, float_shares=None, price=None, force=False) -> dict` (Layer 1 deterministic JSON).
   - `DilutionService.get_dilution_filing_context(ticker) -> dict` (Layer 2 bounded plain-text context hook `<= 24 KB` for future Track 2 BYOK Agentic AI `/dilution` skill).
2. **`app/config.py`**:
   - `DEFAULT_CONFIG["news"]["dilution_enabled"] = True` (whitelisted as `bool` in `_merge()`).
3. **`app/api.py` & `app/server.py`**:
   - `GET /api/dilution?ticker=<SYM>&force=0|1` -> passes cached/live `float_shares` & `price` from `StockProfileService` / quote into `DilutionService.get_dilution_summary()`. When `news.dilution_enabled` is `False`, returns `{"enabled": False}` with zero SEC network calls.
4. **Frontend (`web/index.html`, `web/tape.html`, `web/css/app.css`, `web/js/util.js`, `web/js/news.js`, `web/js/settings.js`)**:
   - Keep `?v=...` cache-busters identical in `web/index.html` and `web/tape.html`.
   - **Stock Info View (`#stock-info-view` in `web/js/news.js`)**: Render a **`💰 Dilution, Cash Runway & Shelf Overhang`** card right above the Insider Trading card (works automatically inside `◫ Split` view!), featuring:
     - Cash, Quarterly Burn (with `3M Qtr` / `YTD avg` & filing period badge `10-Q · 2026-09-30`), and color-coded **Cash Runway** pill;
     - Active `S-3`/`F-3` Shelf badge + **Baby Shelf (`I.B.6`)** `1/3` float cap vs. `I.B.1` eligibility + trailing `12m` offering count;
     - Zero-dependency inline **Vanilla SVG 8–12 Quarter Share-Count Sparkline / Bar Chart** with `1Y / 2Y` change pill (or `Reverse Split in Window` badge when `split_detected` is true).
   - **BamSEC Offerings Filter Banner**: When viewing `Offerings & Dilution` in BamSEC Drawer or Sub-Tabs, display a compact 1-line overhang strip (`Runway: X.X mo · Shelf: Active S-3 (Baby Shelf ~$X.XM cap) · 12m Offerings: N`) linking straight to Stock Info.
   - **Settings -> News**: `Enable SEC XBRL Dilution & Cash Runway Intelligence` checkbox (`news.dilution_enabled`).

---

## 5. Test-First Plan (`tests/test_dilution.py`)

Write these unit tests first with synthetic SEC `companyfacts` & `submissions` JSON payloads (zero live network calls) and confirm they fail before implementing `app/dilution.py`:

1. `test_decumulates_6m_and_9m_ytd_operating_cash_flow_into_true_quarterly_burn`
2. `test_cash_flow_positive_company_reports_positive_status_without_negative_runway`
3. `test_non_usd_foreign_20f_filer_preserves_currency_code_and_skips_usd_only_ratios`
4. `test_share_history_flags_reverse_split_drop_instead_of_false_share_buyback`
5. `test_baby_shelf_ib6_triggers_below_75m_float_and_clears_at_or_above_75m`
6. `test_active_vs_pending_vs_expired_3yr_s3_shelf_and_trailing_offering_counts`
7. `test_lru_cache_stores_compact_summary_only_and_never_caches_http_errors`
8. `test_dilution_disabled_suppresses_sec_requests`

---

## 6. Verification, Release & Plan Cleanup Checklist

- [ ] Bump root `VERSION` (`MINOR`) and `docs/wiki/_Footer.md` in lockstep (`release-prep`).
- [ ] Run `.venv\Scripts\python.exe -m compileall -q app run_app.py` and full `unittest discover`.
- [ ] Run `spec-sync` (`docs/SPEC.md` + `docs/wiki/`) and `api-contract-check`.
- [ ] Run `ui-qa-pass` across `3840x2160`, `2560x1440`, `1920x1080`, `1600x900`, build portable packages (`.\build.ps1 -Task build` & `verify-packages`), and stage `1440p` `screenshot_review/` for `@mlgitdev` approval before opening PR.
- [ ] Run `ponytail-review`, `security-reviewer`, `cross-os-parity-reviewer`, and `post-build-verifier`.
- [ ] Graduate `#212` on `docs/ROADMAP.md` to `✅ Shipped Features` and **delete this parked plan file** (`.agents/plans/issue-212-sec-xbrl-dilution-overhang.md` + entry in `.agents/plans/README.md`) in the shipping PR.
