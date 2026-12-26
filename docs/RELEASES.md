# Release Governance & Versioning Policy

NewsAlerts adheres strictly to [Semantic Versioning (SemVer 2.0.0)](https://semver.org/):
`v<MAJOR>.<MINOR>.<PATCH>`

- **MAJOR**: Incompatible architectural changes, database schema breaking changes, or major UI overhauls.
- **MINOR**: New trading strategies, platform providers, UI panels, or backwards-compatible features.
- **PATCH**: Bug fixes, reliability updates, performance optimizations, or small documentation corrections.

---

## Single Source of Truth (`VERSION`)

Application version metadata is centrally registered in the root [`VERSION`](../VERSION) plain-text file:
- **Root `VERSION` File**: Contains the plain SemVer string (e.g., `2.4.5`).
- **Automatic Runtime Propagation**: [`app/version.py`](../app/version.py) dynamically reads `VERSION` at launch (and inside frozen PyInstaller executables via `sys._MEIPASS`), automatically calculating `__version__`, `VERSION_INFO = (major, minor, patch)`, and git tag representation.
- **Dynamic Frontend Display**: The frontend terminal queries `App.api().get_state()` and dynamically renders version badges without requiring hardcoded strings in HTML or JavaScript:
  1. The **topbar brand header** (`#brand-version`).
  2. The **bottom-right corner badge** of the terminal window (`#corner-version-badge`). Clicking this badge opens the system and release dialog.
  3. The **popout tape window corner** (`web/tape.html`).
  4. The **Settings -> About tab**, dynamically detailing SemVer component breakdown (`Major`, `Minor`, `Patch`).

---

## Release Pipeline & Automation

All official releases are produced deterministically through GitHub Actions:
1. Every release tag (`v*.*.*`) or merged release PR triggers `.github/workflows/release.yml`.
2. Clean virtual environments build multi-platform release artifacts:
   - **Windows x64**: PyInstaller standalone single-file `.exe` with embedded Win32 standard DIB icon and bundled `VERSION` file.
   - **macOS arm64**: Standalone Apple Silicon app bundle and launcher with native `.icns`.
   - **Linux x64**: Standalone binary, `.desktop` launcher, and `install.sh`.
3. An automated security audit verifies that `keys.toml`, `.env`, and secret directories are 100% absent from all bundles.
4. Release notes are extracted from `docs/releases/<version>.md` and published directly to GitHub Releases.

---

## Release History

- [v3.11.0 Release Notes](releases/v3.11.0.md) — Added strictly opt-in, MCP-ready **AlphAI AI-Enriched News & `1–10` Relevance Scoring** (`AlphAIService.get_scored_news` + `GET /api/alphai/news` + `#subtab-ai-news`) querying `/api/news/?min_relevance=5&sort=ingested`, surfacing per-ticker `ticker_analysis[].impact_analysis.{summary,sentiment,confidence}`, zero-quota local `5+`/`7+`/`8+`/`9+` & sentiment filtering, `original.uid` deduplication, 60s bounded LRU caching, cursor backoff live polling, and shared `keys.toml` quota guards (Resolves #168).
- [v3.10.0 Release Notes](releases/v3.10.0.md) — Added 100% **zero-key `📊 Earnings` Pane & Window Highlight Icon** (`app/earnings.py` + `GET /api/earnings` + `#subtab-earnings`) fusing TradingView earnings schedules/forecasts, sub-minute Wire News earnings-flash extraction, and direct SEC EDGAR `8-K Item 2.02` / `6-K` + `EX-99.1` press releases with live `DUE BMO`/`DUE AMC`/`BEAT`/`MISS`/`8-K 2.02` tab highlights synced to `news.recency_hours` (Resolves #173).
- [v3.9.0 Release Notes](releases/v3.9.0.md) — Added strictly opt-in, MCP-ready **AlphAI News-Activity Radar** (`AlphAIService.get_radar_snapshot` + `GET /api/alphai/radar` + `#subtab-radar`) ranking Screener, Watchlist, AlphAI List, or US Market tickers by `news_z` with `model_stories` vs. `stories_expected`, blank-on-null tone badges, `evidence[]` headlines, `as_of`/delay telemetry, shared `#153` quota & rate-limit guards, and visible-only tier-aligned polling (Free: manual, Basic: 5m, Pro: 1m) (Resolves #169).
- [v3.8.0 Release Notes](releases/v3.8.0.md) — Added strictly opt-in, MCP-ready **AlphAI SEC 8-K Offering Overlay** (`app/alphai.py`) with isolated `[alphai].api_key` storage in `keys.toml`, transparent Settings → News onboarding & live quota telemetry, conservative Free-tier baseline with automatic Basic/Pro tier calibration, `429 Retry-After` & persisted UTC daily-quota guards, and non-blocking `✦ Enrich 8-K` enrichment across BamSEC Drawer & Sub-Tabs views (Resolves #153).
- [v3.7.0 Release Notes](releases/v3.7.0.md) — Added zero-key local 8-K/6-K offering & private-placement detection (`classify_offering_news`, `extract_accession`) in `app/bamsec.py`, unified Drawer & Sub-Tabs filtering via `News.matchesBamsecFilter` in `web/js/news.js` so financing 8-K/6-Ks qualify under **Offerings & Dilution** (with a compact rose `OFFERING` sub-pill) while staying in **News 8-K/6-K** and appearing once under **All** (Resolves #149).
- [v3.6.2 Release Notes](releases/v3.6.2.md) — Fixed Homebrew Linux Formula `gi` ABI mismatch by scoping `python@3.11` to macOS and using OS `/usr/bin/python3 --system-site-packages` on Linux, shipped Homebrew `NewsAlerts.desktop` with absolute paths, updated `install.sh` to write absolute `.desktop` `Exec`/`Icon` paths and warn with shell-specific `$PATH` hints, added friendly Linux WebKit2GTK runtime errors in `app/main.py`, and documented WebKit2GTK prerequisites across Ubuntu/Debian, Fedora, CentOS/RHEL/Rocky/Alma 9 (`webkit2gtk3`), Arch/BredOS, and openSUSE (Resolves #145).
- [v3.6.1 Release Notes](releases/v3.6.1.md) — Updated `install.sh`, `run.sh`, and `Makefile` to pass `--system-site-packages` on Linux and filter out build-only `pyinstaller` during runtime setup, enabling zero-compilation out-of-the-box support on **BredOS**, **Arch Linux ARM (`aarch64`)**, Ubuntu ARM, and Fedora ARM (Resolves #137).
- [v3.6.0 Release Notes](releases/v3.6.0.md) — Added same-repo Homebrew distribution (`Formula/newsalerts.rb` for macOS `arm64` & Linux `x64`/`arm64` + `Casks/newsalerts.rb` for macOS), standalone PyInstaller `NewsAlerts.app` compilation for `NewsAlerts-macOS-arm64.dmg`, Linux `arm64` CI validation (`ubuntu-24.04-arm`), deterministic SHA-256 release sync (`scripts/update_homebrew.py`), and updated Download Hub, Installation Guide, Spec, and Wiki (Resolves #131).
- [v3.5.1 Release Notes](releases/v3.5.1.md) — Branded NewsAlerts under **The Forging Company** across Windows installer metadata (`installer/NewsAlerts.iss`), **Settings → About**, `README.md`, and GitHub Pages; published [`docs/CODE_SIGNING_POLICY.md`](CODE_SIGNING_POLICY.md) for SignPath Foundation free Windows code signing; and added `SHA256SUMS.txt` + Sigstore-backed GitHub Artifact Attestations (`actions/attest-build-provenance@v2`) to `.github/workflows/release.yml` (Resolves #123).
- [v3.5.0 Release Notes](releases/v3.5.0.md) — Added session-aware Screener volume `≥ 1M` cell highlighting: highlights `Pre-mkt vol` in amber (`.vol-hi-pre`), `Vol` during Regular hours in electric cyan (`.vol-hi-regular`), and `Post-mkt vol` in violet (`.vol-hi-post`), while keeping the regular `Vol` column unhighlighted during Pre-market and Post-market sessions (Resolves #120).
- [v3.4.0 Release Notes](releases/v3.4.0.md) — Added automatic post-upgrade & fresh-install **What's New** modal (`#whats-new-modal`) reading offline bundled release notes (`docs/releases/` in `NewsAlerts.spec`), non-blocking **Startup Update Notifier** (`#update-modal`) with per-version skip persistence, live **Software Updates** card in **Settings → About** with direct Download action & manual refresh, and the official **GitHub Pages Download Hub** (`docs/download.md` → `https://mlgitdev.github.io/NewsAlerts/download`) linked from `README.md` (Resolves #107, consolidates #106).
- [v3.3.0 Release Notes](releases/v3.3.0.md) — Added always-reachable `🏢 Stock Info` tab beside `📰 Wire News` with optional resizable Split View (`◫ Split`), displaying exchange listing, country/foreign-origin amber warning badge (plus ISIN jurisdiction), company overview, and live float/Bid-Ask/VWAP/borrow snapshot backed by `app/profile.py` and `GET /api/stock_info` (Resolves #104).
- [v3.2.0 Release Notes](releases/v3.2.0.md) — Added Screener ticker `🔥` fresh-news flame indicator synced live to `Benzinga only` and `recency_hours` settings via instant `ScreenerWorker.reproject_news()` without extra scanner POSTs (Resolves #105).
- [v3.1.1 Release Notes](releases/v3.1.1.md) — Added cross-thread TradingView scanner request pacing (`0.65s` slot spacing) across Screener, Tape, and quote lookups, adaptive exponential backoff (`10s → 20s → 40s → 60s`) honoring `Retry-After`, early background-screen short-circuiting during cooldown, and topbar `#status-pill` amber cooldown state (`Retry Xs · HH:MM:SS`) that keeps the ET clock visible and supports click-to-retry (Resolves #102).
- [v3.1.0 Release Notes](releases/v3.1.0.md) — Hardened screener recovery on HTTP 403/scan errors with active-tab priority, centered empty/loading states, and `↻ Retry now` action; added a live `Online`/`Syncing…`/`Offline` news wire status pill on the `Benzinga only` toolbar; and sanitized raw HTML HTTP error bodies with a bounded topbar `#status-pill` (Resolves #98, #99, #100).
- [v3.0.0 Release Notes](releases/v3.0.0.md) — Major visual milestone introducing the default **iOS Frosted Glass** theme with unified rounded surfaces/icons, compact topbar hover-popover intensity bar (`0%`–`100%` with strict readability floor), instant switch to classic **Standard** mode, persistent saved state, and live `web/tape.html` parity (Resolves #96).
- [v2.16.0 Release Notes](releases/v2.16.0.md) — Added floating `↑ Back to Top` (`#tape-scroll-top`) pill when scrolling the Running Tape, paired side-by-side with `New Events ↑` in `.tape-float-bar` across both main and pop-out `web/tape.html` windows (Resolves #94).
- [v2.15.0 Release Notes](releases/v2.15.0.md) — Added dedicated screener tab Add (`+`), inline Duplicate (`⧉`), and right-side inline Close (`×`) buttons without right-clicking, plus stale screen state pruning in `ScreenerWorker` (Resolves #85).
- [v2.14.0 Release Notes](releases/v2.14.0.md) — Added responsive horizontal topbar scrolling with auto-shown left/right arrow buttons on both sides of the screen for narrow windows and multi-tab layouts (Resolves #84).
- [v2.13.0 Release Notes](releases/v2.13.0.md) — Added cross-platform Power & Keep-Awake controls (prevent screen lock, prevent system sleep, prevent monitors turning off) in General Settings with a 1-click topbar Prevent Screen Lock toggle button (Resolves #83).
- [v2.12.1 Release Notes](releases/v2.12.1.md) — Hardening patch resolving 15 live-verified issues across Settings/API wiring, BamSEC opt-out & search UX, pop-out tape quick-add, modifier hotkeys, thread-safe TradingView sessions, Alpaca live/paper routing, tape startup seeding, Telegram error handling, bounded LRU caches, cross-platform audio, macOS packaging, and local CSRF/XSS protections (Resolves #67–#81).
- [v2.12.0 Release Notes](releases/v2.12.0.md) — Introduced Dual Independent Alert Controls Architecture with dedicated topbar Telegram alert toggle icon (Telegram paper airplane + bell) decoupled from in-app audio chimes for instant desk/mobile alert switching (Resolves #65).
- [v2.11.2 Release Notes](releases/v2.11.2.md) — Refactored documentation feature showcase tables in `README.md` and `docs/SPEC.md` to prominent 68/32 image-first HTML tables for instant visual clarity, and added dedicated cross-platform `make env`, `make env-win`, `make env-linux`, `make env-mac`, and `build.ps1 -Task env` targets (Resolves #63).
- [v2.11.1 Release Notes](releases/v2.11.1.md) — Added toggleable opt-out capability for BamSEC SEC filings in Settings (opt-in by default), with complete DOM element unmounting, background scraper and network call suppression, and instant reactive live update on save (Resolves #61).
- [v2.11.0 Release Notes](releases/v2.11.0.md) — Integrated real-time BamSEC (by AlphaSense) SEC EDGAR filings intelligence into the News pane with both Collapsible Accordion Drawer and Sub-Tabs layouts, color-coded badges for material news, offerings & dilution, ownership, and financials, one-click browser launching, and F11 full-screen showcase protocol (Resolves #57).
- [v2.10.3 Release Notes](releases/v2.10.3.md) — Implemented missing backend `/api/ban_symbol`, `/api/unban_symbol`, and `/api/toggle_filter_banned` routes, added client `_api` helpers, and switched blacklisting UI flow to synchronous optimistic rendering to eliminate button state freezes and count desync (Resolves #54).
- [v2.10.2 Release Notes](releases/v2.10.2.md) — Fixed topbar banned filter badge count synchronization upon saving Settings, standardized bare and qualified ticker matching across Screener, Tape, and News, and updated flagship terminal and settings showcase media across documentation (Resolves #48).
- [v2.10.1 Release Notes](releases/v2.10.1.md) — Eliminated false positive momentum tape squeeze alerts on flat and declining stocks like `STAK`, isolated server velocity calculations to regular session, and added 5-minute background auto-refresh synchronization for TradingView custom watchlists (Resolves #46).
- [v2.10.0 Release Notes](releases/v2.10.0.md) — Introduced Broker Closing-Only & Banned Stock Filter Engine with topbar interactive toggle, 1-click 🚫 blacklisting in Screener, Tape, and News, dedicated Settings manager, and alert suppression for un-tradeable broker tickers like `YMAT` (Resolves #44).
- [v2.9.0 Release Notes](releases/v2.9.0.md) — Introduced Dual Distribution Model (portable single-binary + pre-extracted app in `%LOCALAPPDATA%\Programs\NewsAlerts` with Inno Setup Windows installer), achieving sub-300ms terminal startup, storage transparency with one-click folder access, and universal US-listed stock coverage removing foreign jurisdiction restrictions for tickers like `SAIQ` (Resolves #39, #41).
- [v2.8.1 Release Notes](releases/v2.8.1.md) — Eliminated cross-thread WinForms UI deadlock on save settings and eliminated redundant background auth and bulk asset fetches (Resolves #37).

- [v2.8.0 Release Notes](releases/v2.8.0.md) — TradingView Cloud Watchlist Integration & 1-Click Symbol Quick-Add with 3-second green/red visual flickering feedback (Resolves #33).
- [v2.7.2 Release Notes](releases/v2.7.2.md) — Real-time in-flight credential testing for Telegram and Alpaca without saving and reopening Settings (Resolves #31).
- [v2.7.1 Release Notes](releases/v2.7.1.md) — Issue-First protocol and management skill, standardized templates, automated validation bot, 7-day stale reminders, and post-merge CI release and wiki synchronization.
- [v2.7.0 Release Notes](releases/v2.7.0.md) — Custom US equity symbol search in News wire (AMEX, NASDAQ, NYSE), interactive Strategy Builder with trigger types and deletion in Settings, and Backup / Import & Export JSON synchronization.
- [v2.6.0 Release Notes](releases/v2.6.0.md) — Large-Cap & High-Float Momentum Squeeze strategies, high-velocity 5-min surge alerts (Up 10% in 5min), TradingView change|5 velocity, and expanded universe boundaries ($1–$500).
- [v2.5.0 Release Notes](releases/v2.5.0.md) — Customizable Keyboard Shortcuts & Hotkey Configuration tab in Settings with interactive key capture, institutional defaults, and multi-OS config persistence.
- [v2.4.5 Release Notes](releases/v2.4.5.md) — Single Source of Truth (SSOT) architecture via root `VERSION` file, dynamic runtime propagation, and complete decoupling of static version strings.
- [v2.4.4 Release Notes](releases/v2.4.4.md) — Fix and activate terminal-wide keyboard shortcuts and hotkeys (M, T, Space, S, R, Esc, 1-5, Enter), toast feedback, and input guards.
- [v2.4.3 Release Notes](releases/v2.4.3.md) — Multi-OS data directory resolution, $HOME/.newsalerts and env overrides, auto-provisioning, and test coverage.
- [v2.4.2 Release Notes](releases/v2.4.2.md) — About pane GitHub & Wiki links, README social preview hero, TradingView chart popout docs, and comprehensive Wiki suite.
- [v2.4.1 Release Notes](releases/v2.4.1.md) — Runtime asset routing, Settings grid alignment fix, brand navigation, and social preview card.
- [v2.4.0 Release Notes](releases/v2.4.0.md) — Unified alert pause, triangle volume control, brand identity, multi-OS support, and GitHub CI/CD automation.
