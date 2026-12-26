# Configuration Guide

NewsAlerts provides extensive customization options via the **In-App Settings Modal** or via `<APP_DIR>/keys.toml` (Windows `%APPDATA%\NewsAlerts\`, macOS `~/Library/Application Support/NewsAlerts/`, Linux `~/.config/NewsAlerts/` or `$HOME/.newsalerts`). Custom data directories can also be set via the `NEWSALERTS_DIR` or `NEWSALERTS_HOME` environment variables.

---

## 1. TradingView Real-Time Data

By default, TradingView provides 15-minute delayed market data. Subscribers of TradingView Pro / Premium can enable real-time data by supplying their session cookie:

1. Open [TradingView](https://www.tradingview.com) in Chrome, Edge, or Brave.
2. Press `F12` to open Developer Tools → Navigate to **Application** → **Cookies** → `https://www.tradingview.com`.
3. Copy the value of the `sessionid` cookie (and optionally `sessionid_sign`).
4. In NewsAlerts, click the **TradingView Status Pill** in the top-right corner (or open Settings → **General & TV Login**).
5. Paste your `sessionid` and click **Save Settings**.
6. The status pill will immediately switch to 🟢 `[▲ TradingView — Connected]`.

---

## 2. Short Borrow Locates (Alpaca Integration)

To see real-time short borrow indicators (`ETB`, `HTB`, `NO BORROW`):
1. In Settings, open the **Short Borrow** tab.
2. Enter your Alpaca **API Key ID** and **Secret Key** (Paper or Live account keys).
3. Select Locate Mode:
   - `Auto (Alpaca + Fallback Heuristics)` — queries Alpaca with fallback to float/exchange thresholds.
   - `Alpaca Only` — strict API lookup.
   - `Heuristics Only` — estimate based on market float (<15M = HTB, <5M = NO BORROW).
4. Click **▶ Test Alpaca Connection** to verify your account status.

---

## 3. Telegram Bot Push Alerts

Receive instant push notifications on your phone or desktop when a runner pops up:
1. Talk to `@BotFather` on Telegram to create a bot and get your **Bot Token**.
2. Start your bot and message `@userinfobot` to get your numerical **Chat ID**.
3. In NewsAlerts, open Settings → **Sound Alerts**.
4. Enter your Bot Token and Chat ID.
5. Click **✈️ Send Test Message** to verify delivery.
6. Toggle **Tape Momentum Alerts** and customize the per-symbol cooldown (default: 60s).

---

## 4. Tape Strategies & Quick-Filter Popout

The Tape monitors the momentum universe (configurable: Price $1–$500, Min Change 1%, up to 400 symbols) and evaluates real-time momentum strategies:
- **Low Float – Former Momo Stock**: Float < 20M, RelVol ≥ 1.5, 52w high ratio ≥ 2.0.
- **Low Float – High Rel Vol**: Float < 20M, RelVol ≥ 5.0.
- **Low Float – High Rel Vol – Price $20+**: Float < 20M, RelVol ≥ 5.0, Price ≥ $20.
- **Low Float – Med Rel Vol**: Float < 20M, 2.0 ≤ RelVol < 5.0.
- **Medium Float – High Rel Vol – Price $20+**: 20M ≤ Float < 100M, RelVol ≥ 5.0, Price ≥ $20.
- **Medium Float – High Rel Vol – Price under $20**: 20M ≤ Float < 100M, RelVol ≥ 5.0, Price < $20.
- **Medium Float – Med Rel Vol – Price $20+**: 20M ≤ Float < 100M, 2.0 ≤ RelVol < 5.0, Price ≥ $20.
- **Large Cap / High Float – Momentum Squeeze**: Float ≥ 100M, 5% gain in 5 minutes (monitors runners like SMCI, NVDA, TSLA).
- **Large Cap / High Float – High Rel Vol – Price $20+**: Float ≥ 100M, RelVol ≥ 2.0, Price ≥ $20.
- **Squeeze Alert – 52wk Breakout**: New 52-week high breakout.
- **Squeeze Alert – Up 10% in 5min**: 10% gain in 5 minutes (high-velocity breakout).
- **Squeeze Alert – Up 10% in 10min**: 10% gain in 10 minutes (up-only within active window).
- **Squeeze Alert – Up 5% in 5min**: 5% gain in 5 minutes (up-only within active window).

### Quick-Filter Popout (Tape Header)
Active traders do not need to open Settings to adjust strategies during fast sessions. Clicking the `🔔 Strategies [N/M]` button directly in the running tape header launches a floating quick-toggle menu:

<p align="center">
  <a href="img/tape_strategies_menu.png">
    <img src="img/tape_strategies_menu.png" alt="Tape Strategies Quick-Filter Menu" width="380" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Tape header quick-toggle dropdown: One-click strategy toggles with matching color bullets and master select/unselect.</em></small>
</p>

- **Select / Unselect All**: Instant master checkbox to enable or disable all strategy streams with one click.
- **Color Bullet Indicators**: Colored markers correlate directly with tape highlight rows (mint for Low Float, sand for Med Float, violet for Large Cap, cyan for Squeeze).
- **Live Active Counter**: Header badge updates dynamically (e.g. `Strategies 11/13`) showing active rule filters.

---

## 5. Keyboard Shortcuts & Hotkeys Configuration

NewsAlerts includes a dedicated **Hotkeys** tab in Settings to customize keyboard shortcuts to user preferences:
- **Interactive Rebinding**: Click any shortcut input in the Hotkeys tab and press the desired key to rebind it immediately.
- **Restore Defaults**: Click **↺ Reset Defaults** to restore institutional trading defaults anytime.
- **Configuration Schema (`config.json`)**:
  ```json
  "hotkeys": {
    "mute": "m",
    "popout_tape": "t",
    "pause_tape": "Space",
    "settings": "s",
    "refresh": "r",
    "close_modal": "Escape",
    "focus_story": "Enter",
    "preset_1": "1",
    "preset_2": "2",
    "preset_3": "3",
    "preset_4": "4",
    "preset_5": "5"
  }
  ```
- **Focus Protection**: Shortcuts automatically yield when typing inside text boxes or search inputs to prevent accidental triggers.

---

## 6. Interactive Strategy Builder (Settings)

NewsAlerts provides an interactive Strategy Builder inside Settings → **Tape Strategies**:

<p align="center">
  <a href="img/strategy_builder.png">
    <img src="img/strategy_builder.png" alt="Interactive Strategy Builder" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Settings → Tape Strategies: Rule definition table, trigger selectors, family tags, inline export/import, and universe thresholds.</em></small>
</p>

- **Add Custom Strategy (`+ Add Strategy`)**: Click to append a new custom strategy row.
- **Trigger Type**:
  - `New HOD`: Fires when a matching stock prints a new session high.
  - `52w Breakout`: Fires when the price crosses above the 52-week high.
  - `Up X% in N min`: Momentum squeeze monitoring percent gain over a rolling time window.
- **Family Classification**: Set strategy family to `Low Float`, `Med Float`, `Large Cap`, `Squeeze`, or `Custom`.
- **Delete Strategy (`🗑️`)**: Click the trash icon to delete any strategy. Deletions are remembered in `deleted_strategies` so factory defaults do not resurrect upon reboot.
- **Rapid Preset Export/Import**: Use the inline `💾 Export` and `📂 Import` buttons directly above the table to share strategy presets.

---

## 7. Backup / Import & Export Sync Center

The **Backup & Sync** tab in Settings allows full disaster recovery, strategy sharing, and clean state resets:

<p align="center">
  <a href="img/backup_sync.png">
    <img src="img/backup_sync.png" alt="Backup & Sync Center" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Settings → Backup & Sync: Full application backup, strategy definition sync, and destructive factory reset.</em></small>
</p>

- **Full Application Backup (`Complete State`)**:
  - `💾 Export Full Backup (.json)`: Saves complete terminal state (`screeners`, `alerts`, `hotkeys`, `news`, `tape`).
  - `📂 Import Backup File`: Validates and restores complete configuration with immediate UI live-reload.
- **Tape Strategies Only Sync (`N Active`)**:
  - `💾 Export Strategies (.json)`: Saves only the `strategies` and `enabled` arrays.
  - `📂 Import Strategies`: Merges or updates strategies into the active running tape.
- **Factory Defaults Reset (`Destructive`)**:
  - `↺ Restore Factory Defaults`: Reverts configuration to factory baseline while securely preserving `keys.toml`.

---

## 8. Transparent Secrets Storage & Management Architecture

NewsAlerts enforces clean environment separation and complete transparency for user credentials:

| Operating System | Central Application Directory (`APP_DIR`) | Fallback Location |
| :--- | :--- | :--- |
| **Windows** | `%APPDATA%\NewsAlerts\` (`C:\Users\<user>\AppData\Roaming\NewsAlerts\`) | `$HOME/.newsalerts\` |
| **macOS** | `~/Library/Application Support/NewsAlerts/` | `$HOME/.newsalerts/` |
| **Linux / BSD** | `$XDG_CONFIG_HOME/NewsAlerts/` (default `~/.config/NewsAlerts/`) | `$HOME/.newsalerts/` |

### Direct In-App Inspection:
In **Settings (`S`) &rarr; About** and **Settings &rarr; Backup & Sync**, the terminal displays the active resolved directory path alongside an interactive **📂 Open Folder** button that launches Windows Explorer, macOS Finder, or the Linux file manager.

### Where Credentials Live:
1. **Unified Storage (`config.json`)**:
   By default, credentials entered through the Settings dialog are stored in `<APP_DIR>/config.json` under `"tv"` (cookies), `"borrow"` (Alpaca keys), and `"alerts"` (Telegram bot tokens). All fields are password-masked in the UI and written atomically via temporary file replacement.
2. **Dedicated Standalone Secrets (`keys.toml`)**:
   Users who prefer separating private credentials from UI configurations can place a `keys.toml` file in `<APP_DIR>/keys.toml`. When present, values in `keys.toml` override those in `config.json`.
3. **In-Flight Validation**:
   - TradingView: Live header badge reflects authenticated session status.
   - Alpaca: **▶ Test Alpaca Connection** checks account buying power and active status.
   - Telegram: **✈️ Send Test Message** dispatches an instant probe ping to the configured chat.

---

## 9. Broker Closing-Only & Banned Stock Filter

For day traders using Interactive Brokers (IBKR) or other brokerages, certain volatile micro-caps or penny stocks (e.g. `YMAT` on `NASDAQ.SCM`) may be placed into "closing-only" or margin-restricted status by broker risk management desks, blocking new buy orders.

NewsAlerts provides an integrated filtering and blacklisting engine:
1. **Top Banner Toggle Switch (`[🚫 Banned: ON / OFF]`)**:
   - Toggles filtering across both the **Screener grid** and the **Tape momentum stream**.
   - Suppresses audio chimes and Telegram alerts for blacklisted symbols when active.
2. **1-Click 🚫 Symbol Blacklist**:
   - Click the `🚫` icon button next to any symbol in the Screener, Tape, or News header to ban it immediately.
3. **Settings Banned Stocks Manager (`Settings → 🚫 Banned Stocks`)**:
   - View, add, or remove banned tickers (`config.json` &rarr; `banned_symbols`).
   - Add tickers manually using the `+ Add Symbol` input.

---

## 10. BamSEC SEC Filings Intelligence & Opt-Out Configuration

NewsAlerts integrates live SEC EDGAR filing intelligence via BamSEC (by AlphaSense) directly in the News pane:
1. **Default Opt-In (`news.bamsec_enabled: true`)**:
   - Enabled by default to provide day traders with immediate access to offerings (S-1/S-3/F-3/424B), dilution, insider filings (Form 3/4/SC 13D), and material disclosures (8-K/6-K).
2. **Complete Opt-Out Option (`Settings → General`)**:
   - Unchecking **Enable BamSEC Filings** completely removes all BamSEC visual elements from the interface:
     - The `[📑 BamSEC ↗]` external launch button in the news header is omitted.
     - The `📑 N SEC` count badge is omitted.
     - The collapsible top drawer and sub-tabs navigation are completely removed.
     - The layout mode toggle button (`⊞ Tabs View` / `⊟ Drawer View`) is omitted.
   - Completely halts background network requests and scraping calls to BamSEC (`/api/bamsec`), saving network bandwidth and compute for traders who only require pure wire news.
3. **Display Layout Modes (`news.bamsec_mode`)**:
   - `⚡ Collapsible Drawer (Top Accordion)`: Default accordion above news headlines with category filter pills and color-coded badges.
   - `📑 Sub-Tabs (Wire News / BamSEC Filings)`: Dedicated full-pane explorer with instant keyword search and category filters.

---

## 11. Opt-In AlphAI SEC 8-K Offerings, AI-Scored News & News-Activity Radar (BYOK)

NewsAlerts' local zero-key BamSEC 8-K/6-K offering detection runs out of the box. For traders who want optional **Item 1.01-only 8-K offering detection** (`v3.8.0`), **AI-Enriched News with `1–10` relevance scoring** (`v3.11.0`), and/or **AlphAI News-Activity Radar** (`v3.9.0` — abnormal news volume `news_z`, tone, and driving headlines), all three modules are configured under one unified **AlphAI** card in **Settings → News**:

<p align="center">
  <a href="img/news_settings.png">
    <img src="img/news_settings.png" alt="Settings -> News: Opt-In AlphAI SEC Form 8-K Offerings, AI News & Radar (v3.11.0)" width="88%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Settings → News (v3.11.0): Opt-in AlphAI SEC Form 8-K Offerings, AI-Scored News &amp; News Radar sharing one isolated <code>keys.toml</code> API key, automatic tier calibration, and live shared quota telemetry.</em></small>
</p>

<p align="center">
  <a href="img/alphai_news_pane.png">
    <img src="img/alphai_news_pane.png" alt="AlphAI AI News Sub-Tab at Default 7+ Cutoff with Per-Ticker AI Impact Cards" width="48%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <a href="img/alphai_news_market.png">
    <img src="img/alphai_news_market.png" alt="AlphAI AI News All Market Scope with Cross-Ticker Relevance Scoring" width="48%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>AlphAI AI News (v3.11.0): Left — focused-ticker view at default <code>7+</code> cutoff showing <code>1–10</code> relevance badges, per-ticker AI Impact callouts, header <code>✦ 9/10</code> badge, and zero-quota local filter bar. Right — <code>All Market</code> cross-ticker high-relevance feed with clickable ticker pills.</em></small>
</p>

<p align="center">
  <a href="img/alphai_radar_controls.png">
    <img src="img/alphai_radar_controls.png" alt="AlphAI Radar Sticky Top Bar with Min Z Filter, Calendar Dates, and Focused-Stock Header Pill" width="48%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <a href="img/alphai_radar_alphai_list.png">
    <img src="img/alphai_radar_alphai_list.png" alt="AlphAI Radar Saved AlphAI List Mode with Live Pro Delay and Quiet Coverage" width="48%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>AlphAI Radar (v3.9.0): Left — sticky top controls with Source switcher, <code>4h</code>/<code>24h</code> window, <code>z: Any</code> Min-Z selector, <code>📅 Dates</code> From/To calendar with <code>Today</code> quick buttons, and focused-ticker <code>📡 z=X.X</code> header pill. Right — saved <code>AlphAI List</code> (<code>scope=watchlist</code>) with <code>Live</code> Pro status, <code>Manage AlphAI List ↗</code>, active ticker cards, and <code>Quiet in 4h</code> coverage.</em></small>
</p>

<p align="center">
  <a href="img/alphai_radar_sources.png">
    <img src="img/alphai_radar_sources.png" alt="Radar Default Source Selector" width="75%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4); margin-bottom:8px;" />
  </a>
  <br>
  <a href="img/alphai_radar_minz.png">
    <img src="img/alphai_radar_minz.png" alt="Radar Min Z Activity Filter Selector" width="75%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4); margin-bottom:8px;" />
  </a>
  <br>
  <a href="img/alphai_radar_windows.png">
    <img src="img/alphai_radar_windows.png" alt="Radar Window Selector (4h vs 24h)" width="75%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4); margin-bottom:8px;" />
  </a>
  <br>
  <a href="img/alphai_radar_refresh.png">
    <img src="img/alphai_radar_refresh.png" alt="Radar Auto-Refresh Selector" width="75%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4);" />
  </a>
  <br>
  <small><em>Radar Settings dropdowns: Default Source (Screener, NewsAlerts Watchlist, Saved AlphAI List with <code>Manage AlphAI List ↗</code>, or US Market), Min Z Activity Filter, Lookback Window (<code>4h</code> / <code>24h</code>), and Visible-Only Auto-Refresh cadence.</em></small>
</p>

1. **Strictly Opt-In (`news.alphai_enabled: false`, `news.alphai_radar_enabled: false` by default)**:
   - When disabled, zero calls are made to `api.alphai.io`.
   - When enabled, NewsAlerts sends only the queried US equity ticker symbol (8-K overlay or focused-ticker `ticker=` lookup) or active Screener/Watchlist tickers (Radar) to `api.alphai.io` using your personal key (no telemetry; zero browser CORS calls).
2. **Isolated Key Storage (`<APP_DIR>/keys.toml`) & Malformed-JSON Safety**:
   - Your AlphAI key is saved exclusively under `[alphai]` (`api_key = "..."`) in `<APP_DIR>/keys.toml`—never written to `config.json`, never exported in Settings backups, and masked in UI status badges. Both 8-K Offerings and Radar share this single key and quota guard.
   - Local JSON files (`config.json` and `alphai_quota.json`) are strictly whitelisted and clamped on load so hand-edited or corrupt values can never halt startup or weaken rate limits.
3. **Where Is `AlphAI List` (`scope=watchlist`) Managed?**:
   - **`Watchlist`** batches the symbols from your active **NewsAlerts TradingView / Local Watchlist** (or Custom Chips) in 1 call (`scope=market&tickers=...`).
   - **`AlphAI List`** reads the saved watchlist stored in your **AlphAI account** (`scope=watchlist`). Because AlphAI's public REST API is read-only for watchlists, click **`Manage AlphAI List ↗`** in Settings or the Radar sticky header to open [alphai.io/radar](https://alphai.io/radar) and edit your saved AlphAI symbols.
4. **Focused-Stock Header `z`-Score, Free-Tier Protection & Automatic Basic/Pro Tier Calibration**:
   - **8-K On-Demand Default (`news.alphai_mode: "manual"`)**: Adds a compact **`✦ Enrich 8-K`** button to BamSEC Drawer and Full-Tab headers so browsing tickers never silently spends your `100/day` Free budget. Optional `Auto on ticker select` mode is backed by a configurable `1–24h` per-ticker cache (default `6h`).
   - **Focused-Stock Radar Lookup (`ticker=`)**: When Radar is enabled and you inspect a ticker not already in the current Radar list, NewsAlerts supports single-symbol `scope=market&ticker=<SYM>` lookups cached locally per `(symbol, window)` until explicitly refreshed (`↻ Refresh` or a Radar scan): **Basic/Pro** plans fetch the focused stock automatically on first visit (`0` extra calls on revisit), while **Free** tier shows a clickable **`📡 Radar`** header pill so browsing never silently burns your `100/day` quota.
   - **News-Activity Radar (`news.alphai_radar_enabled`, `news.alphai_radar_min_z`)**: Adds a dedicated **`Radar`** sub-tab with sticky non-scrolling controls (Source, `4h`/`24h` Window, `Min z` filter level, Sentiment filter, and custom `📅 Dates` From/To calendar with `Today` shortcuts). Polls **strictly while the Radar tab is open and visible**, aligned to your tier (**Free:** manual only, **Basic:** 5m / `15m delay`, **Pro:** 1m / `Live`) with a 45-second list snapshot cache and 300-second single-ticker backend cache.
   - **AI-Scored News (`news.alphai_news_enabled`, `v3.11.0`)**: Adds a dedicated **`AI News`** sub-tab (`#subtab-ai-news`) querying `/api/news/?min_relevance=5&page_size=20&sort=ingested` (60s LRU cache, `original.uid` deduplication), surfacing `1–10` relevance badges and per-ticker `impact_analysis` summaries/sentiment/confidence with zero-quota local `5+`/`7+`/`8+`/`9+` & sentiment filters, manual on-demand fetches on Free tier, and cursor-backed empty-page backoff polling while visible on Basic/Pro.
   - **Test / Validate Key**: Probes `GET /api/news/?page_size=1` and auto-calibrates rate limits upward from the Free baseline (`20/min`, `100/day`, `80/day` soft cap, `page_size=20`) to **Basic** (`60/min`, `10,000/day`) or **Pro** (`150/min`, `100,000/day`, `page_size=50`).
   - **Automatic Rate-Limit Cooldowns**: Honors HTTP `429` `Retry-After` burst cooldowns and pauses automatically until `00:00 UTC` (`X-RateLimit-Reset`) when daily quota hits `0` (persisted in `<APP_DIR>/alphai_quota.json` across restarts), while strictly preserving all local BamSEC offering matches.

---

## 12. Zero-Key `📊 Earnings` Pane & Window Highlight Icon (`v3.10.0`)

NewsAlerts includes a dedicated **`📊 Earnings`** sub-tab inside the News panel that works **100% out of the box with zero API keys or third-party accounts**:

<p align="center">
  <a href="img/earnings_pane.png">
    <img src="img/earnings_pane.png" alt="Zero-Key Earnings Pane showing Latest Release, Upcoming Schedule, and SEC EDGAR 8-K Item 2.02 Filings" width="54%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45); vertical-align:top;" />
  </a>
  <a href="img/news_settings.png">
    <img src="img/news_settings.png" alt="Settings -> News showing Enable Earnings Pane toggle and Recency window" width="44%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45); vertical-align:top;" />
  </a>
  <br>
  <small><em>Left: Live <b>📊 Earnings</b> pane (<code>v3.12.0</code>) displaying latest EPS/Revenue surprises, optional <b>Finnhub 4-Quarter Surprises</b>, visually separate <b>AlphAI Filing-Read Analysis</b> (<code>STRONG</code>, <code>vs Guidance</code>, <code>✓ Verified from Filing</code>), Wire Flashes, and direct SEC EDGAR <code>8-K Item 2.02</code> releases. Right: <b>Settings &rarr; News</b> showing opt-in AlphAI Earnings &amp; Finnhub controls (<code>Get API Key ↗</code>, <code>API Docs ↗</code>, Earnings &amp; Company News toggles).</em></small>
</p>

1. **Enabled by Default (`news.earnings_enabled: true`)**:
   - Uncheck **Enable Earnings Pane** in **Settings → News** to completely hide `#subtab-earnings`, suppress the header earnings badge, and make zero `/api/earnings` or SEC EDGAR earnings calls.
2. **Window Highlight Synced to `Recency (hours)` (`news.recency_hours`)**:
   - The `📊 Earnings` tab dot/badge (`DUE BMO` / `DUE AMC` / `TODAY` / `BEAT` / `MISS` / `8-K 2.02`) and header pill light up strictly when earnings are due or just released inside your active News recency window (`1h`–`7d`).
3. **Zero-Key Multi-Source Fusion**:
   - Combines **TradingView** schedule & consensus forecasts, sub-minute **Wire** earnings-flash parsing (`0 ms` extra network calls), and direct **SEC EDGAR** `data.sec.gov` `8-K Item 2.02` / `6-K` + `EX-99.1` press release links (with automatic stale-actuals protection when a fresh `8-K Item 2.02` lands ahead of TradingView backfill).
4. **Optional BYOK Enrichments — Finnhub & AlphAI (`v3.12.0`, 100% Disabled by Default)**:
   - **Finnhub (`news.finnhub_enabled`, `news.finnhub_earnings_enabled`, `news.finnhub_news_enabled`)**: Add your free key (`[finnhub] api_key = "..."`, signup at [finnhub.io/register](https://finnhub.io/register), [API Docs](https://finnhub.io/docs/api)) in `<APP_DIR>/keys.toml` or via **Settings → News**. Authenticates strictly via `X-Finnhub-Token` header with `60 req/min` client-side pacing, overlaying consensus actuals & a **4-Quarter Surprises** mini-table onto the Earnings pane and optionally merging deduplicated **Finnhub Company News** into Wire News when both **Enable Finnhub** and **Finnhub News** are checked.
   - **AlphAI Filing-Read Earnings (`news.alphai_earnings_enabled`, `news.alphai_earnings_mode`)**: Reuses `[alphai].api_key` and `alphai_quota.json` (defaults to `On-Demand` `✦ Enrich Earnings` button to protect Free-tier budgets). Renders AlphAI's filing verdict (`strong`/`solid`/`mixed`/`weak`) and `vs_prior_guidance` visually separate from consensus Beat/Miss, enforces strict `report_read.uid` ↔ `reports[].uid` matching, handles `session: null` (`"Filed Xm ago"`) and HTTP `204` cleanly, and displays the `✓ Verified from Filing` badge strictly when `numbers_verified_from_document === true`.


