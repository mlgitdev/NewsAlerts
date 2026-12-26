# Parked Handover Plan — Issue #211: Zero-Key US Equity LULD Trading Halt & Resumption Countdown Feed

- **Tracking Issue**: [#211 — `feat(halts): add zero-key US equity LULD trading halt and resumption countdown feed`](https://github.com/mlgitdev/NewsAlerts/issues/211)
- **Roadmap Track**: Track 3 — Terminal UX & Trader Workflow Enhancements ([`docs/ROADMAP.md`](../../docs/ROADMAP.md))
- **Baseline Snapshot**: Authored against `v3.14.0` (`main` @ `a646436`; check if `#209` 9-color TradingView Desktop workspace linking has merged before coding so halt rows wire the exact same ticker action buttons).

---

## 1. Problem Statement & Trader Workflow Goal

Intraday low-float runners routinely enter 5-minute **Limit Up / Limit Down (LULD)** volatility pauses (`LUDP`, `M`, `T5`) and **News Pending / News Released** halts (`T1`, `T2`) or regulatory pauses (`T12`, `H10`). Paid retail momentum platforms (*Day Trade Dash*, *MOMO Pro*, *Trade Ideas*, *Benzinga Pro*) include a dedicated halt & resumption countdown monitor; without one, a trader only notices a halt when quotes freeze and misses the resumption cross preparation window.

Both official consolidated US equity halt endpoints (covering Tape A `NYSE`, Tape B `NYSE American / AMEX / Arca`, and Tape C `NASDAQ`) are public and unauthenticated. NewsAlerts can deliver a zero-key, zero-dependency (`requests` + Python stdlib) live halt monitor inside `#news-pane` plus inline `⏸ HALTED` badges across the Screener and Running Tape, wired directly into 1-click TradingView Watchlist (`+`) and 9-color TradingView Desktop window linking (`#209`).

---

## 2. Verified Zero-Key Official Data Sources & Polling Strategy

### 2.1 Source A — NYSE Official Consolidated Current Halts (Fast Poll)
- **Primary JSON URL**: `https://www.nyse.com/api/trade-halts/current`
- **Fallback CSV URL**: `https://www.nyse.com/api/trade-halts/current/download`
- **Coverage**: Consolidated CTA + UTP halts across `NYSE`, `NYSE American`, `NYSE Arca`, and `Nasdaq`.
- **Fields**: `Halt Date` (`YYYY-MM-DD`), `Halt Time` (`HH:MM:SS` in `America/New_York`), `Symbol`, `Name`, `Exchange`, `Reason` (e.g., `LULD Pause`, `News Pending`, `News Dissemination`, `Regulatory Concern`), `Resume Date`, `NYSE Resume Time`.
- **Cadence**: Poll every **`18s`** (configurable/adaptive) strictly during active US market windows (`04:00–20:00 ET` Mon–Fri). Outside `04:00–20:00 ET` or on weekends, do at most one startup seed + `300s` idle refresh so off-hours desktop idle usage spends near-zero bandwidth. Send `If-None-Match` (`ETag`) / `If-Modified-Since` when provided by upstream.

### 2.2 Source B — NASDAQ Trader Official Trade Halts RSS (Rich Metadata Enrichment)
- **XML RSS URL**: `https://www.nasdaqtrader.com/rss.aspx?feed=tradehalts`
- **Fair-Access Rate Limit (Mandatory)**: NASDAQ Trader's documented fair-use guideline asks automated RSS readers to query **no more than once per minute**. Enforce a strict `min_nasdaq_rss_gap = 65.0` seconds inside `HaltService` (even if `force=1` was called <15s ago, coalesce or enforce cooldown on background worker ticks).
- **Coverage & `<ndaq:...>` XML Elements**:
  - `ndaq:HaltDate` (`MM/DD/YYYY` in ET)
  - `ndaq:HaltTime` (`HH:MM:SS` in ET)
  - `ndaq:IssueSymbol` (ticker)
  - `ndaq:IssueName` (company name)
  - `ndaq:Market` (`NASDAQ`, `NYSE`, `AMEX` / `NYSE MKT`, `ARCA`, etc.)
  - `ndaq:ReasonCodes` (e.g. `LUDP`, `LUDS`, `M`, `T1`, `T2`, `T3`, `T5`, `T12`, `H10`, `H11`, `IPO1`; multiple codes may appear space/comma-separated)
  - `ndaq:PauseThresholdPrice` (reference LULD threshold price string when applicable)
  - `ndaq:ResumptionDate` (`MM/DD/YYYY` or empty while halted)
  - `ndaq:ResumptionQuoteTime` (`HH:MM:SS` or empty)
  - `ndaq:ResumptionTradeTime` (`HH:MM:SS` or empty — exact scheduled cross/reopen timestamp!)

### 2.3 Honest Latency Expectation & XML/Network Security Guardrails
- Public web feeds publish ~`5–20s` after raw SIP multicast (`ITCH`/`CTS`). Within a `300s` (5-minute) LULD pause, a `15–20s` detection window gives traders >4.5 minutes to review catalysts/filings and push the symbol to their TradingView Desktop layout.
- **XML Entity / DoS Protection (Mandatory for `security-reviewer`)**:
  - Cap HTTP response reading at `MAX_HALT_FEED_BYTES = 2 * 1024 * 1024` (`2 MB`, reading via `iter_content` so an oversized response aborts immediately).
  - Before calling `xml.etree.ElementTree.fromstring(raw_xml)`, reject any payload containing `<!DOCTYPE` or `<!ENTITY` (case-insensitive) to eliminate XML Billion-Laughs / DTD expansion risks using stdlib alone without adding `defusedxml` to `requirements.txt`.
  - Match XML child elements by local name (`tag.rsplit("}", 1)[-1]`) so namespace URI variations never break parsing.
- **Resilience**:
  - If one source (`nyse.com` or `nasdaqtrader.com`) returns `403`/`429`/`5xx` or times out (`timeout=7.0s`), degrade gracefully to the surviving source without wiping valid in-memory halt records, apply per-source exponential backoff (`20s -> 40s -> 80s -> 120s`, honoring `Retry-After` up to `180s`), and never cache error responses.
  - Exclude exchange test tickers (`ZXZZT`, `ZVZZT`, `ZAZZT`, `ZBZZT`, `ZCZZT`, `ZXYZ.A`, etc.).

---

## 3. Canonical Merge & Countdown State Machine

1. **Event Key & Normalization (`America/New_York`)**:
   - Normalize `halt_date` from either `YYYY-MM-DD` or `MM/DD/YYYY` into ISO `YYYY-MM-DD` (`NY_TZ = ZoneInfo("America/New_York")`).
   - Normalize `symbol` via bare uppercase ticker (`BRK.B` / `SYM`), keeping `exchange` normalized (`NASDAQ`, `NYSE`, `AMEX`).
   - Dedup / merge key: `(halt_date_iso, symbol, halt_time_hhmmss)` (with a `±2s` tolerance window when merging an NYSE record and a NASDAQ RSS record for the same halt so clock-rounding differences of 1 second between feeds don't create duplicate rows!).
2. **Status & Countdown Semantics (Computed Client-Side at 1 FPS)**:
   - Backend emits canonical UTC epoch timestamps alongside ET display strings:
     - `halt_ts` (`int` epoch seconds)
     - `resume_quote_ts` (`int | None`)
     - `resume_trade_ts` (`int | None`)
     - `state`: `"halted"` (when `resume_trade_ts is None` or `now_ts < resume_trade_ts`), `"resuming"` (when `resume_trade_ts is not None` and `0 < resume_trade_ts - now_ts <= 300`), or `"resumed"` (when `resume_trade_ts is not None` and `now_ts >= resume_trade_ts`).
     - `category`: `"luld"` (`LUDP`, `LUDS`, `M`, `T5`, `"LULD Pause"`), `"news_pending"` (`T1`, `H1`, `"News Pending"`), `"news_released"` (`T2`, `T3`, `"News Dissemination"`), or `"regulatory"` (`T12`, `H10`, `H11`, `"Regulatory Concern"`, other).
   - **Client-Side 1-FPS Countdown Display (`web/js/news.js`, `screener.js`, `tape.js`)**:
     - If `resume_trade_ts` is present and `> now_ts`: display **`Resumes MM:SS`** (plus exact `HH:MM:SS ET`).
     - Else if `state === "halted"` and `category === "luld"`:
       - Compute `rem = (halt_ts + 300) - now_ts`.
       - If `rem >= 0`: display **`Est. MM:SS`** (initial 5-minute LULD window).
       - If `rem < 0`: display **`Extended +MM:SS`** (never negative countdown text!).
     - Else if `state === "halted"` (`T1` News Pending / `T12` Regulatory): display **`Halted · <Elapsed MM:SS or Xh Ym>`** (no fake 5-min countdown on indefinite `T1`/`T12` halts!).
   - **Zero-Flicker DOM Updates**: Update countdown `.halt-timer[data-halt-ts]` `textContent` in place via a lightweight 1s timer strictly while active halts exist—never rebuild the table/cards DOM every second.

---

## 4. Exact Files, Config & API Contracts Touched

1. **`app/halts.py` *(NEW — Pure-Python MCP-Ready Module)***:
   - Zero `pywebview` or `bottle` imports (`api-contract-check` compliant).
   - `HaltService`: `fetch_and_merge(force=False)`, `get_snapshot()`, `active_by_symbol()`, XML/CSV/JSON parsers, `65s` NASDAQ RSS pacer, per-source backoff.
   - `HaltWorker` (daemon thread started in `app/main.py` alongside `ScreenerWorker` / `TapeWorker`): polls on cadence, diffs `(symbol, state, reason_code, resume_trade_ts)`, emits `halts` Bus event on state transitions, and dispatches optional halt/resumption audio chime (`Sounds`) + Telegram notification (`TelegramService`) for non-banned symbols when enabled.
2. **`app/config.py`**:
   - `DEFAULT_CONFIG["news"]["halts_enabled"] = True`
   - `DEFAULT_CONFIG["alerts"]["halt_sound_enabled"] = False`
   - `DEFAULT_CONFIG["alerts"]["sound_halt"] = ""` (resolved via cross-platform `default_sounds()` fallback)
   - `DEFAULT_CONFIG["alerts"]["halt_telegram_enabled"] = False`
   - Whitelist booleans/strings in `_merge()` so malformed local `config.json` cannot break startup.
3. **`app/api.py` & `app/server.py`**:
   - `GET /api/halts?force=0|1` -> returns `{ "enabled": bool, "active": [...], "resumed_today": [...], "active_map": { "SYM": {...} }, "status": str, "last_sync_et": str, "error": str }`.
   - Include `"halts"` summary (`enabled`, `active_count`, `active_map`) in `GET /api/state` and emit `"halts"` Bus events so `Screener`, `Tape` (including pop-out `web/tape.html`!), and `News` stay synchronized in real time via `/api/events`.
   - When `news.halts_enabled` is `False`, `HaltWorker` sleeps without network requests and `GET /api/halts` returns `{"enabled": False, "active": [], "resumed_today": [], "active_map": {}}`.
4. **Frontend (`web/index.html`, `web/tape.html`, `web/css/app.css`, `web/js/util.js`, `web/js/news.js`, `web/js/screener.js`, `web/js/tape.js`, `web/js/settings.js`)**:
   - Bump `?v=...` cache-busters identically in **both** `web/index.html` and `web/tape.html`!
   - `#subtab-halts` (`⏸ Halts`, with live active badge count when `active.length > 0`; hidden completely from DOM when `news.halts_enabled === false`).
   - `.halts-view` inside full-height `#news-pane` (`padding-bottom: 48px` for `#corner-version-badge` clearance; zero per-row `backdrop-filter`).
   - Each halt row renders: Ticker (click -> inspect in Wire News) + standard action controls (`[● Color-Link]` if `#209` is present, `[+]` Watchlist quick-add, `[🚫]` Ban) + Exchange + Reason Pill (`LUDP` amber, `T1` rose, `T2` mint, `T12`/`H10` red) + Pause Price + Halt Time + Live Countdown / Resume Time.
   - Inline compact `.badge-halt` (`⏸ LUDP 03:42` / `⏸ T1`) on matching Screener symbol cells, Running Tape rows (`index.html` & `tape.html`), and `#news-pane` header.
   - Settings toggles: `Enable Trading Halts Feed (NASDAQ / NYSE / AMEX)` in **Settings -> News**, plus optional `Play chime on Trading Halt / Resumption` & `Send Telegram alert on Trading Halt / Resumption` in **Settings -> Sound Alerts**.

---

## 5. Test-First Plan (`tests/test_halts.py`)

Write these unit tests first (using synthetic NYSE JSON/CSV & NASDAQ `<ndaq:...>` XML payloads and an injected `America/New_York` clock—zero live internet calls) and verify they fail before implementing `app/halts.py`:

1. `test_merges_nyse_and_nasdaq_rss_events_within_2s_tolerance_without_duplicates`
2. `test_rejects_oversized_or_dtd_entity_xml_payloads_safely`
3. `test_enforces_65s_minimum_nasdaq_rss_poll_interval`
4. `test_luld_countdown_transitions_from_5m_estimate_to_extended_to_scheduled_resumption`
5. `test_t1_news_pending_halt_does_not_emit_fake_5m_luld_countdown`
6. `test_excludes_exchange_test_symbols_and_suppresses_alerts_for_banned_symbols`
7. `test_halts_disabled_halts_background_network_calls_and_clears_state`
8. `test_source_failure_degrades_gracefully_to_surviving_feed_without_caching_error`

---

## 6. Verification, Release & Plan Cleanup Checklist

- [ ] Bump root `VERSION` (`MINOR`) and `docs/wiki/_Footer.md` in lockstep (`release-prep`).
- [ ] Run `.venv\Scripts\python.exe -m compileall -q app run_app.py` and full `unittest discover`.
- [ ] Run `spec-sync` (`docs/SPEC.md` + `docs/wiki/`), update `docs/CODE_SIGNING_POLICY.md` Section 4 (*Direct Outbound Connections* item 1) to list public `nyse.com` / `nasdaqtrader.com` trade-halt feeds (`news.halts_enabled` opt-out), and run `api-contract-check`.
- [ ] Run `ui-qa-pass` across `3840x2160`, `2560x1440`, `1920x1080`, `1600x900`, build portable packages (`.\build.ps1 -Task build` & `verify-packages`), and stage `1440p` `screenshot_review/` for `@mlgitdev` approval before opening PR.
- [ ] Run `ponytail-review`, `security-reviewer`, `cross-os-parity-reviewer`, and `post-build-verifier`.
- [ ] Graduate `#211` on `docs/ROADMAP.md` to `✅ Shipped Features` and **delete this parked plan file** (`.agents/plans/issue-211-luld-trading-halts.md` + entry in `.agents/plans/README.md`) in the shipping PR.
