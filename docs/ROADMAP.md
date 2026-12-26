---
layout: default
title: Feature Roadmap
permalink: /roadmap/
description: Official feature roadmap for NewsAlerts — SEC dilution intelligence, Agentic AI sidebar, MCP integrations, skills, and distribution milestones.
---

# 🗺️ NewsAlerts Feature Roadmap

<p>
  <a href="https://app.theforgingcompany.lekars.com/" target="_blank" rel="noopener" title="The Forging Company — Software built to endure">
    <img src="../assets/the_forging_company_logo.png" alt="The Forging Company — Software built to endure" height="36" />
  </a>
</p>

**NewsAlerts' Single Source of Truth for planned and in-progress product features.**  
Published live at **[mlgitdev.github.io/NewsAlerts/roadmap](https://mlgitdev.github.io/NewsAlerts/roadmap)** and synchronized with [README.md](../README.md), [docs/SPEC.md](SPEC.md), [Community Polls](POLLS.md) ([mlgitdev.github.io/NewsAlerts/polls](https://mlgitdev.github.io/NewsAlerts/polls)), [GitHub Issues](https://github.com/mlgitdev/NewsAlerts/issues), and the [NewsAlerts Wiki](https://github.com/mlgitdev/NewsAlerts/wiki).

> **Roadmap Policy:**
> - **Features & enhancements only:** Bug fixes (`fix:`) and maintenance patches stay out of this roadmap and are tracked in [GitHub Issues](https://github.com/mlgitdev/NewsAlerts/issues) and [Release Notes](RELEASES.md).
> - **Free-first & non-exclusive:** Core capabilities run locally out of the box with zero mandatory paid third-party subscriptions. External APIs and MCP servers are strictly **opt-in** with transparent disclosure.
> - **Issue-first & direct/issue intake:** New features requested directly by `@mlgitdev` or surfaced via GitHub issues (once `@mlgitdev` directs adding them to the roadmap) are placed into the matching Track table below. Items marked `Planned (Issue pending)` receive a dedicated `feat(...)` GitHub issue once approved for active work by `@mlgitdev`.
> - **Shipped graduation (Option A):** Active Tracks (1–4) hold only unshipped work; when a feature ships in a release, its row moves into the **`✅ Shipped Features`** table at the bottom with its version, Issue/PR, and Release Notes link.

### Status Legend
- **In Review / PR Open** — Implemented and verified in an open Pull Request awaiting release merge.
- **Tracked** — Dedicated `feat(...)` GitHub issue open and scoped.
- **Planned (Issue pending)** — Approved roadmap direction; `feat(...)` GitHub issue will be created when work begins.
- **Parked** — Ready structurally, waiting on external criteria (e.g., repository notability or code-signing milestone).

---

## 📑 Track 1 — SEC Filings, Dilution Intelligence & Catalyst Integrations

| Feature | Status | Issue / PR | Summary |
| :--- | :--- | :--- | :--- |
| **Zero-Key SEC XBRL Cash Runway, Share-Dilution Curve & Baby-Shelf Overhang** | **Tracked** | [#212](https://github.com/mlgitdev/NewsAlerts/issues/212) | Pure-Python zero-key SEC EDGAR `companyfacts` + `submissions` dilution overhang intelligence in **Stock Info** & **BamSEC Offerings**: cash vs. de-cumulated quarterly operating burn & **cash runway in months**, 8–12 quarter **shares-outstanding expansion sparkline** (with reverse-split guard), active 3-year `S-3`/`F-3` shelf status & **SEC `I.B.6` Baby-Shelf (`< $75M` float `1/3` 12m cap)** check, trailing `424B*`/`Item 3.02` offering velocity, plus an MCP-ready Layer 2 footnote-context hook for Track 2 BYOK AI warrant/ATM parsing. |
| **Expanded SEC EDGAR & Multi-Provider Catalyst Integrations** | **Planned (Issue pending)** | *Pending `feat` issue* | Modular, opt-in filing and catalyst enrichment hooks (e.g., official SEC EDGAR `submissions` metadata and additional free/BYOK financial event feeds) built on the same free-first, non-blocking overlay contract. |
| **Official Benzinga API Provider & Dedicated Ticker Tab** | **Tracked** | [#160](https://github.com/mlgitdev/NewsAlerts/issues/160) | Opt-in BYOK integration with the [Official Benzinga API Suite](https://www.benzinga.com/apis/data) alongside the free zero-key wire: Settings onboarding with Benzinga branding icon + **Register / Get API Key** link ([request-trial](https://www.benzinga.com/apis/request-trial), key stored locally in `keys.toml`), plus a **dedicated Benzinga stock sub-tab** showing structured per-ticker catalysts beyond headlines (Newsroom, Why Is It Moving, Analyst Ratings & Price Targets, Earnings/Guidance, and Signals adapted to key entitlements). Built on the MCP-Ready Service Layer so future MCP tools can query Benzinga data directly. |
| **Optional Paid / Trial-Only BYOK Data Feeds (e.g., Intrinio — Gated on Poll #178)** | **Tracked (Community Poll)** | [#208](https://github.com/mlgitdev/NewsAlerts/issues/208) · [Poll #178](https://github.com/mlgitdev/NewsAlerts/discussions/178) | Community-gated policy & opt-in BYOK connectors for providers offering only a time-limited free trial followed by a paid license — **full disclosure:** Intrinio offers a **14-day self-serve free trial, then $150/month** Individual license (no permanent free tier); strictly **disabled by default** if approved. |

---

## 🤖 Track 2 — Agentic AI Workspace, MCP & Skills Ecosystem

Designed for NewsAlerts' zero-bloat architecture (pure Python 3.11 + Bottle + `pywebview` + Vanilla HTML/CSS/JS — zero Node.js/Electron overhead):

> **MCP-Ready Service Contract:** Every new backend capability (Screener, Tape, News, BamSEC, Stock Info, AlphAI, Official Benzinga, Rules, Settings) is engineered as a UI-independent, pure-Python service module returning clean JSON-serializable payloads—never coupled to `pywebview` or Bottle request globals—so both the desktop UI and NewsAlerts' MCP Server invoke the exact same core layer.

| Feature | Status | Issue / PR | Summary |
| :--- | :--- | :--- | :--- |
| **Opt-Out Collapsible Agentic AI Chat Sidebar (Left or Right)** | **Planned (Issue pending)** | *Pending `feat` issue* | Resizable chat sidebar dockable on **either left or right** (switchable in Settings and sidebar header), fully opt-out (complete DOM & network suppression when disabled), with responsive slide-over drawer behavior on narrow viewports and active-ticker context attachment. |
| **Dedicated `Agentic AI` Settings Tab (Left Nav + Scrollable + JSON View)** | **Planned (Issue pending)** | *Pending `feat` issue* | Dedicated Settings tab with a sticky left section navigation rail, continuous smooth-scrolling main pane (no nested sub-tabs), and a validated **JSON View / Editor** (with secret redaction sentinels) enabling rapid manual or agent-assisted configuration updates. |
| **Multi-Provider LLM Keys & Local Cross-Platform Sessions** | **Planned (Issue pending)** | *Pending `feat` issue* | Native zero-SDK streaming adapters for **Anthropic Claude**, **OpenAI**, **OpenRouter**, **Google Gemini**, and OpenAI-compatible endpoints (**Ollama**, **LM Studio**, **Groq**, **DeepSeek**, **xAI**, **Mistral**, custom URLs), with isolated keys in `keys.toml` and atomic local session persistence in `APP_DIR/ai/sessions/` across Windows, macOS, and Linux. |
| **In-App NewsAlerts MCP Server & MCP-Ready Service Layer (Phase 1)** | **Planned (Issue pending)** | *Pending `feat` issue* | Bundled domain agent prompt (`NEWSALERTS_AGENT.md`) + indexed access to `docs/SPEC.md` and live Settings schema, backed by an in-process **In-App NewsAlerts MCP Server** running inside the open terminal and exposing every core capability (Screener, Tape, News, BamSEC, Stock Info, AlphAI/Benzinga providers, Spec, Settings) as live read tools plus user-approved write tools (validated JSON settings patches, screener/strategy edits, watchlist & ban controls). |
| **Headless / Standalone NewsAlerts MCP Server Mode (Phase 2)** | **Planned (Issue pending)** | *Pending `feat` issue* | Run NewsAlerts strictly as a lightweight headless MCP server (`newsalerts --mcp` over `stdio` or localhost Streamable HTTP) **without launching the `pywebview` desktop GUI**—reusing the exact same UI-independent Python services, `APP_DIR` config/keys, and background workers so external AI clients (Claude Desktop, Cursor, Antigravity, Codex, Gemini CLI) can query live market data even when the desktop window is closed. |
| **Skills Management (`APP_DIR/ai/skills/`)** | **Planned (Issue pending)** | *Pending `feat` issue* | Install, create, edit, enable/disable Markdown skills (with slash-command triggers like `/dilution`, `/catalyst`, `/premarket`, `/settings-helper`) stored cross-platform in `APP_DIR/ai/skills/`. |
| **External MCP Client & Out-of-the-Box AlphAI MCP** | **Planned (Issue pending)** | *Pending `feat` issue* | Lightweight JSON-RPC 2.0 MCP client supporting Streamable HTTP and opt-in `stdio` servers, shipping with a pre-configured opt-in **AlphAI MCP** preset (`https://mcp.alphai.io/mcp`, Bearer auth, `detail="compact"`, free-tier quota tracking, read-only default) plus an expandable catalog for custom MCP servers. |

---

## 🖥️ Track 3 — Terminal UX & Trader Workflow Enhancements

| Feature | Status | Issue / PR | Summary |
| :--- | :--- | :--- | :--- |
| **Zero-Key US Equity LULD Trading Halt & Resumption Countdown Feed** | **Tracked** | [#211](https://github.com/mlgitdev/NewsAlerts/issues/211) | Live consolidated **NASDAQ / NYSE / AMEX** trading halt & resumption monitor fusing official NYSE current halts (`15–20s` active-session conditional poll) and NASDAQ Trader Halts RSS (`>= 60s` enrichment for `LUDP`/`M`/`T1`/`T2`/`T12`/`H10` codes, `PauseThresholdPrice`, and `ResumptionTradeTime`): dedicated **`⏸ Halts`** sub-tab with zero-network 1-second `05:00` LULD countdowns & 1-click watchlist/chart controls, inline `⏸ HALTED` badges across Screener & Tape, and optional audio/Telegram alerts. |
| **Native OS Toast Notifications** | **Planned (Issue pending)** | *Pending `feat` issue* | Cross-platform desktop notification alerts (Windows / macOS / Linux) complementing in-app audio chimes and Telegram push alerts. |
| **Mini Chart on Symbol Click** | **Planned (Issue pending)** | *Pending `feat` issue* | Lightweight inline intraday price/VWAP preview alongside the existing 1-click TradingView chart popout. |
| **Per-Symbol Trade Notes** | **Planned (Issue pending)** | *Pending `feat` issue* | Local per-ticker desk notes persisted in `APP_DIR` for tracking key levels, dilution history, and catalyst memos across sessions. |

---

## 📦 Track 4 — Code Signing & Upstream Distribution

| Feature | Status | Issue / PR | Summary |
| :--- | :--- | :--- | :--- |
| **SignPath Foundation Windows Code Signing** | **Parked (Popularity gate)** | [Policy](CODE_SIGNING_POLICY.md) | Automated Authenticode signing of Windows release binaries and installers via SignPath.io / SignPath Foundation (free OSS certificate). Policy, `SHA256SUMS.txt`, and Sigstore Build Provenance Attestations are already live; SignPath onboarding is parked until the repository reaches sufficient community popularity / GitHub stars (exact threshold not disclosed by SignPath Foundation). |
| **Upstream Homebrew (`formulae.brew.sh` / `homebrew-core` & `homebrew-cask`)** | **Parked (> 95 stars)** | *Notability gate* | Both `Formula/newsalerts.rb` and `Casks/newsalerts.rb` already conform to Homebrew DSL and run live via our same-repo tap (`mlgitdev/newsalerts`); upstream submission is parked until the repository passes **> 95 GitHub stars** (and Homebrew Cask's self-submission threshold of `≥ 225 stars`, `≥ 90 forks`, or `≥ 90 watchers` plus Apple notarization for Cask). |

---

## ✅ Shipped Features

Completed feature milestones moved out of active Tracks upon release (most recent first; once this table exceeds ~15 entries, older rows fold into a collapsible `<details>` block — see [`docs/RELEASES.md`](RELEASES.md) for the complete chronological changelog including patches):

| Version | Track | Feature | Issue / PR | Release Notes |
| :--- | :--- | :--- | :--- | :--- |
| **v3.15.0** | Terminal UX | **TradingView Desktop 9-Color Workspace Linking** (1-click color-coded workspace dot right next to `+` across Screener, Running Tape docked/pop-out, News header & Radar matching all 9 TradingView Tab Linking colors, topbar `#btn-tv-link` live window scanner + Tab `1–9` targeting + optional focus return, pure-Python MCP-ready `app/tv_link.py`, CSRF-guarded `/api/tv_link/*` routes, live-verified on Windows x64 with macOS/Linux X11 cross-OS backends) | [#209](https://github.com/mlgitdev/NewsAlerts/issues/209) | [v3.15.0](releases/v3.15.0.md) |
| **v3.14.0** | Terminal UX | **Full-Height Right News/Intelligence Rail & Screener-Width Running Tape** (2-column `#main-grid` layout with `#left-col` stacking Screener + `#split-h` + Screener-width `#tape-host` beside full-height `#news-pane`, live container splitter clamping in `app.js` & `config.py`, clean Tape pop-out collapse, and `48px` `#corner-version-badge` bottom-clearance across all `#news-pane` views) | [#202](https://github.com/mlgitdev/NewsAlerts/issues/202) | [v3.14.0](releases/v3.14.0.md) |
| **v3.13.0** | SEC & Catalysts | Opt-in BYOK **AlphAI SEC Form 4 Insider Trading Tracker** (`GET /api/bamsec/alphai_insider` → `/api/news/insider/?min_relevance=1&page_size=20` with `filing: null` tolerance, 18-digit dashless string accession 1-to-many grouping, amended `3/A`/`4/A`/`5/A` BamSEC Ownership classification & unmatched row preservation, plus `GET /api/alphai/insider_trades` → `/api/symbols/<SYM>/insider-trades/?page_size=200` Stock Info card with `news_uid` ↔ `original.uid` score joining & zero-quota `P`/`S`/`D`/`Scored` filters) | [#170](https://github.com/mlgitdev/NewsAlerts/issues/170) | [v3.13.0](releases/v3.13.0.md) |
| **v3.12.0** | SEC & Catalysts | Opt-in BYOK **Finnhub Earnings & Company News + AlphAI Filing-Read Earnings** (`app/finnhub.py`, `FinnhubNews`, `AlphAIService.get_earnings_analysis`/`get_earnings_calendar`, `[finnhub]` in `keys.toml`, `X-Finnhub-Token` header auth, `60/min` pacing, 4-quarter surprises, UID-matched `report_read` filing verdicts & `numbers_verified_from_document` badges, dual-gated Finnhub Wire News) | [#186](https://github.com/mlgitdev/NewsAlerts/issues/186) | [v3.12.0](releases/v3.12.0.md) |
| **v3.11.0** | SEC & Catalysts | Opt-in **AlphAI AI-Enriched News & 1–10 Relevance Scoring** (`GET /api/alphai/news` → `/api/news/?min_relevance=5&sort=ingested`, dedicated `AI News` sub-tab with zero-quota local `7+`/`8+`/`9+` & sentiment filtering, `ticker_analysis[].impact_analysis` per-ticker AI summaries/confidence, `original.uid` dedupe, 60s LRU cache, cursor backoff polling, and shared `keys.toml` quota guards) | [#168](https://github.com/mlgitdev/NewsAlerts/issues/168) | [v3.11.0](releases/v3.11.0.md) |
| **v3.10.0** | SEC & Catalysts | Zero-key **`📊 Earnings` Pane & Window Highlight Icon** (fusing TradingView schedule/forecasts, sub-minute Wire earnings-flash extraction, and live SEC EDGAR `8-K Item 2.02` / `6-K` + direct `EX-99.1` press release links, synced to `news.recency_hours` with `DUE BMO`/`DUE AMC`/`BEAT`/`MISS`/`8-K 2.02` badges on an MCP-ready `app/earnings.py` service) | [#173](https://github.com/mlgitdev/NewsAlerts/issues/173) | [v3.10.0](releases/v3.10.0.md) |
| **v3.9.0** | SEC & Catalysts | Opt-in **AlphAI News-Activity Radar** (`GET /api/signals/snapshot/`, batched Screener/Watchlist & US Market scan, `news_z` ranking, `model_stories` vs. `stories_expected`, blank-on-null tone, `evidence[]` headlines, shared quota guard & visible-only Free/Basic/Pro polling) | [#169](https://github.com/mlgitdev/NewsAlerts/issues/169) | [v3.9.0](releases/v3.9.0.md) |
| **v3.8.0** | SEC & Catalysts | Opt-in **AlphAI SEC 8-K Offering Overlay** (canonical accession matching for Item 1.01 placements, isolated `keys.toml` storage, Free/Basic/Pro auto-calibration, `429 Retry-After` & UTC daily-quota guards, on-demand `✦ Enrich 8-K` button) | [#153](https://github.com/mlgitdev/NewsAlerts/issues/153) | [v3.8.0](releases/v3.8.0.md) |
| **v3.7.0** | SEC & Catalysts | Zero-key local **8-K / 6-K Offering & Placement Detection** (Item 3.02 / PIPEs / registered directs / ATMs) in BamSEC Offerings & Dilution filter with compact rose `OFFERING` pill | [#149](https://github.com/mlgitdev/NewsAlerts/issues/149) · [PR #154](https://github.com/mlgitdev/NewsAlerts/pull/154) | [v3.7.0](releases/v3.7.0.md) |
| **v3.6.0** | Distribution | Same-repo Homebrew Tap (`Formula` macOS/Linux `x64` & `arm64` + standalone PyInstaller macOS `.app` DMG `Cask`) & Linux `arm64` CI | [#131](https://github.com/mlgitdev/NewsAlerts/issues/131) · [PR #132](https://github.com/mlgitdev/NewsAlerts/pull/132) | [v3.6.0](releases/v3.6.0.md) |
| **v3.5.0** | Terminal UX | Session-aware Screener volume (`≥ 1M`) highlighting (Pre-mkt amber, Regular cyan, Post-mkt violet) | [#120](https://github.com/mlgitdev/NewsAlerts/issues/120) | [v3.5.0](releases/v3.5.0.md) |
| **v3.4.0** | Terminal UX & Distribution | Offline **What's New** modal, Startup Update Notifier, Settings About Software Updates card & official GitHub Pages Download Hub | [#107](https://github.com/mlgitdev/NewsAlerts/issues/107) | [v3.4.0](releases/v3.4.0.md) |
| **v3.3.0** | SEC & Catalysts | Always-reachable **Stock Info & Company Origin** sub-tab + optional resizable **Split View** (`◫ Split`) with foreign-issuer & ISIN warnings | [#104](https://github.com/mlgitdev/NewsAlerts/issues/104) | [v3.3.0](releases/v3.3.0.md) |
| **v3.2.0** | SEC & Catalysts | Screener ticker `🔥` fresh-news flame indicator synced live to `Benzinga only` & recency horizon | [#105](https://github.com/mlgitdev/NewsAlerts/issues/105) | [v3.2.0](releases/v3.2.0.md) |
| **v3.0.0** | Terminal UX | Default **iOS Frosted Glass** theme with compact topbar hover-popover intensity bar (`0%–100%`) & instant Standard toggle | [#96](https://github.com/mlgitdev/NewsAlerts/issues/96) | [v3.0.0](releases/v3.0.0.md) |

---

## 🔗 Related Resources
- **[⬇️ Official Download Hub](../download)** · **[GitHub Releases](https://github.com/mlgitdev/NewsAlerts/releases)**
- **[📘 System Specification (`docs/SPEC.md`)](SPEC.md)** · **[📜 Release History (`docs/RELEASES.md`)](RELEASES.md)**
- **[📚 Documentation Wiki](https://github.com/mlgitdev/NewsAlerts/wiki)** · **[💡 Feature Issues on GitHub](https://github.com/mlgitdev/NewsAlerts/issues?q=is%3Aissue+is%3Aopen+label%3Aenhancement)**
