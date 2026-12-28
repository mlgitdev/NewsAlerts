# NewsAlerts — Momentum Screener, Tape & News (Windows · macOS · Linux)

<p align="center">
  <img src="../assets/hero.jpg" alt="NewsAlerts Hero Banner" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 10px 30px rgba(0,0,0,0.5);" />
</p>

## 1. Goal
A lightweight cross-platform desktop trading terminal (`Windows x64`, `macOS arm64`, `Linux x64`) that replicates the TradingView stock screener workflow (small-float momentum), and adds what TradingView lacks:

1. **A bell & push alerts** when a new symbol enters a screener tab (with multi-tab presets and independent in-app audio & Telegram toggles).
2. **Zero-lag news wire & SEC EDGAR filings** (Benzinga-first wire + BamSEC filings) showing *immediate* breaking headlines and dilution alerts (eliminating the typical 5–15 minute delay seen on standard charting platforms).
3. **A running tape** (Warrior-Trading style "Small Cap – High of Day Momentum") driven by predefined and custom toggleable strategies with 4-day disk persistence.

### 1.1 Institutional Capability & Interface Showcase

<table width="100%">
  <thead>
    <tr>
      <th width="32%" align="left">Terminal Capability &amp; Architecture</th>
      <th width="68%" align="center">Live Institutional Interface Capture (Native Resolution)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td width="32%" valign="top">
        <h3>✨ iOS Frosted Glass Theme &amp; Standard Mode Toggle (v3.0)</h3>
        <p><b>Default rounded frosted glass workspace with compact topbar hover intensity slider</b></p>
        <ul>
          <li><b>Compact Topbar Control (<code>#btn-glass-theme</code>)</b>: Shows only the droplet icon + percentage; hovering, scrolling, or clicking opens <code>#glass-popover</code>.</li>
          <li><b>Readability Floor</b>: Bar-level <code>0%–100%</code> intensity never becomes fully transparent; zero per-row <code>backdrop-filter</code> preserves 60fps tape scrolling.</li>
          <li><b>Classic Standard Mode</b>: Instant 1-click switch back to flat dark theme (persisted in <code>config.json</code> and synced to pop-out <code>web/tape.html</code>).</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/glass_popover.png" target="_blank">
          <img src="img/glass_popover.png" alt="Topbar Glass Intensity Hover Popover" width="380" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.45); margin-bottom:10px;" />
        </a>
        <br>
        <a href="img/theme_standard.png" target="_blank">
          <img src="img/theme_standard.png" alt="Standard Mode Switch and Tape Floating Pills" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>⚡ Real-Time Momentum Screener</h3>
        <p><b>Sub-second low-float scanner built for intraday velocity</b></p>
        <ul>
          <li><b>Live Inbound &amp; Fresh-News Badges</b>: Instant visual <code>NEW</code> badge when a ticker enters criteria, plus a clickable <code>🔥</code> fresh-news flame synced live to your <code>Benzinga only</code> &amp; recency timeframe.</li>
          <li><b>Multi-Tab Presets</b>: Inline <code>+</code> add, <code>⧉</code> duplicate, and right-side <code>×</code> close buttons on every tab without right-clicking.</li>
          <li><b>Dynamic Momentum Filtering</b>: Real-time scan criteria on Float, Price, % Change, and Relative Volume.</li>
          <li><b>Live Shortability Indicators</b>: Broker-grade <code>NO BORROW</code>, <code>HTB</code>, and <code>ETB</code> badges on every row.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/screener.png" target="_blank">
          <img src="img/screener.png" alt="Real-Time Momentum Screener" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>🌊 High-of-Day (HOD) &amp; Squeeze Tape</h3>
        <p><b>Warrior-Trading style real-time momentum prints</b></p>
        <ul>
          <li><b>High-Velocity Prints</b>: Real-time prints streaming new high-of-day momentum triggers and velocity surges.</li>
          <li><b>Broad Coverage</b>: Monitors both low-float runners and high-float momentum squeezes (e.g. SMCI, NVDA, TSLA).</li>
          <li><b>Relative Volume Velocity</b>: Live 5-minute relative volume surges (e.g. +4000%) alongside daily rates.</li>
          <li><b>4-Day Local Persistence</b>: Automatic local disk caching for off-hours and weekend trade reviews.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/tape.png" target="_blank">
          <img src="img/tape.png" alt="Running Momentum Tape" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>🎯 Tape Strategies Quick-Filter Menu</h3>
        <p><b>Instant floating strategy popout directly on the tape</b></p>
        <ul>
          <li><b>Header Popout Toggles</b>: Click <code>Strategies 11/13</code> on the tape header to toggle strategies on the fly without leaving the tape.</li>
          <li><b>Color-Coded Bullet Indicators</b>: Direct visual correlation with tape print highlight families (mint, sand, violet, cyan).</li>
          <li><b>Select / Unselect All</b>: Instant master toggle to enable or disable all strategy streams with one click.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/tape_strategies_menu.png" target="_blank">
          <img src="img/tape_strategies_menu.png" alt="Tape Strategies Quick-Filter Menu" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>🚫 Broker Closing-Only &amp; Banned Stock Filter</h3>
        <p><b>1-click blacklist to eliminate un-tradeable broker stocks</b></p>
        <ul>
          <li><b>Topbar Interactive Filter Pill</b>: Toggle <code>[🚫 Banned: ON / OFF]</code> on the top header to instantly hide blacklisted stocks across Screener and Tape.</li>
          <li><b>1-Click Blacklist Buttons</b>: Click <code>🚫</code> directly beside tickers in Screener rows, Tape cards, and News header.</li>
          <li><b>Dedicated Settings Manager</b>: Interactive chips with <code>✕</code> removal, manual <code>+ Add Symbol</code> input bar, and clear all.</li>
          <li><b>Alert Suppression</b>: Automatic suppression of audio chimes and Telegram alerts for banned tickers.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/banned_stocks.png" target="_blank">
          <img src="img/banned_stocks.png" alt="Banned Stocks Filter Settings" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>⚙️ Interactive Strategy Builder</h3>
        <p><b>Custom trading strategy engine with live rule editing</b></p>
        <ul>
          <li><b>Add Custom Strategies</b>: Click <code>+ Add Strategy</code> to define custom float bounds, relative volume, price, and velocity windows.</li>
          <li><b>Multiple Trigger Types</b>: Choose between <code>New HOD</code>, <code>52w Breakout</code>, or <code>Up X% in N min</code> surges.</li>
          <li><b>Family Classification</b>: Tag strategies as Low Float, Med Float, Large Cap, Squeeze, or Custom.</li>
          <li><b>Inline Preset Sync</b>: Instant <code>💾 Export</code> and <code>📂 Import</code> buttons right in the strategies table.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/strategy_builder.png" target="_blank">
          <img src="img/strategy_builder.png" alt="Interactive Strategy Builder" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>💾 Backup &amp; Strategy Sync Center</h3>
        <p><b>Full terminal disaster recovery and strategy distribution</b></p>
        <ul>
          <li><b>Full Application Backup</b>: Export complete terminal state (screeners, sound alerts, hotkeys, tape universe) into portable JSON.</li>
          <li><b>Tape Strategies Only Sync</b>: Share tactical strategy configurations independently with trading partners.</li>
          <li><b>Factory Reset Safeguard</b>: One-click restore back to factory defaults while securely preserving secret keys.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/backup_sync.png" target="_blank">
          <img src="img/backup_sync.png" alt="Configuration Backup and Sync" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>📰 Catalyst Wire &amp; Stock Info Split View</h3>
        <p><b>Zero-lag Benzinga &amp; PR wire paired with resizable Company Origin &amp; Exchange Listing</b></p>
        <ul>
          <li><b>Optional Resizable Split View (<code>◫ Split</code>)</b>: View live Wire News headlines and Stock Info simultaneously with a draggable internal splitter persisted across restarts.</li>
          <li><b>Origin &amp; Exchange Intelligence</b>: Inspect NYSE/NASDAQ/AMEX listing, country of origin (with amber foreign-issuer &amp; offshore ISIN alerts), headquarters, founded/IPO date, float, Bid/Ask, VWAP, and overview.</li>
          <li><b>Custom US Symbol Search &amp; Chips</b>: Inspect any US equity on demand with pinned quick-access chips and live <code>● Online</code> wire telemetry.</li>
          <li><b>Eliminate the 15-Minute Lag</b>: Retail charts lag by 5–15 min; NewsAlerts surfaces wire PRs the moment they cross with one-click TradingView chart popout.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/news.png" target="_blank">
          <img src="img/news.png" alt="Catalyst News Wire" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>📊 Zero-Key Earnings Pane &amp; Window Highlight (v3.10.0)</h3>
        <p><b>Out-of-the-box EPS/revenue actuals, forecasts &amp; SEC 8-K Item 2.02 releases — zero API keys</b></p>
        <ul>
          <li><b>Three Free Sources Fused (<code>app/earnings.py</code>)</b>: Combines <b>TradingView</b> schedule &amp; consensus forecasts, sub-minute <b>Wire</b> earnings-flash parsing, and direct <b>SEC EDGAR</b> <code>8-K Item 2.02</code> / <code>6-K</code> + <code>EX-99.1</code> press release links.</li>
          <li><b>Window-Synced Highlight Icon</b>: Lights up <code>#subtab-earnings</code> and header pill (<code>DUE BMO</code> / <code>DUE AMC</code> / <code>BEAT</code> / <code>MISS</code> / <code>8-K 2.02</code>) strictly when earnings are due or just released inside <code>news.recency_hours</code>.</li>
          <li><b>Stale-Actuals Guard &amp; Opt-Out</b>: Prevents displaying prior-quarter TV numbers when a fresh <code>8-K Item 2.02</code> lands first; toggleable in <b>Settings &rarr; News</b> (<code>news.earnings_enabled</code>).</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/earnings_pane.png" target="_blank">
          <img src="img/earnings_pane.png" alt="NewsAlerts v3.10.0 Zero-Key Earnings Pane" width="54%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35); vertical-align:top;" />
        </a>
        <a href="img/news_settings.png" target="_blank">
          <img src="img/news_settings.png" alt="Settings -> News with Enable Earnings Pane" width="44%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35); vertical-align:top;" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>📑 BamSEC Real-Time SEC Filings &amp; Dilution Radar</h3>
        <p><b>Zero-latency SEC EDGAR filing intelligence &amp; dilution risk radar</b></p>
        <ul>
          <li><b>Real-Time SEC Filings &amp; 8-K/6-K Placement Detection</b>: Spot shelf registrations (<code>F-3</code>, <code>S-3</code>), dilution offerings (<code>424B</code>), private placements/PIPEs disclosed in <code>8-K</code>/<code>6-K</code> filings (Item 3.02 &amp; offering disclosures highlighted with a rose <code>OFFERING</code> pill), insider stakes (<code>Form 3/4</code>), and material events.</li>
          <li><b>Dual Display Modes (Drawer vs Sub-Tabs)</b>: Toggle between collapsible accordion drawer and full-height sub-tabs via <code>⊞ Layout</code> or Settings.</li>
          <li><b>Shared Category Filter Pills</b>: Instant filtering across All (zero duplicates), News (8-K/6-K), Offerings &amp; Dilution (including 8-K/6-K placements), Ownership &amp; Insiders, and Financials.</li>
          <li><b>Color-Coded Badges</b>: Institutional badges highlighting dilution risk (rose/red), material PR (green + <code>OFFERING</code> sub-pill when financing-related), and ownership (purple).</li>
          <li><b>1-Click External BamSEC Hub</b>: Direct browser launch button to inspect full filing documents and financial tables on BamSEC.</li>
          <li><b>Togglable Opt-Out</b>: Fully enabled out-of-the-box, or toggle off in Settings to completely remove from DOM and suppress background network queries.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/bamsec_8k_offerings.png" target="_blank">
          <img src="img/bamsec_8k_offerings.png" alt="BamSEC Real-Time SEC Filings with 8-K Offering Detection" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3><a href="https://alphai.io/developers" target="_blank">AlphAI</a> Opt-In SEC 8-K Offerings &amp; News-Activity Radar</h3>
        <p><b>Optional BYOK Item 1.01 placement radar + abnormal news-volume &amp; tone signals</b></p>
        <ul>
          <li><b>Strictly Opt-In &amp; Free-First</b>: Both 8-K Overlay and Radar are disabled by default; local BamSEC 8-K/6-K detection runs zero-key out of the box.</li>
          <li><b>Isolated <code>keys.toml</code> &amp; Shared Quota Guard</b>: Single personal API key in <code>APP_DIR/keys.toml</code> (never in <code>config.json</code> or backups) with live Free/Basic/Pro tier calibration, shared daily/burst counters, and visible-only Radar polling (Free: manual · Basic: 5m · Pro: 1m).</li>
          <li><b>Sticky-Header Radar Controls</b>: Batched <b>Screener</b>/<b>Watchlist</b>, saved <b>AlphAI List</b> (with <code>Manage AlphAI List ↗</code> link to <code>alphai.io/radar</code>), and <b>US Market</b> modes; <code>4h</code>/<code>24h</code> windows, <code>Min z</code> filter level, tone filters, and custom calendar <code>From</code>/<code>To</code> dates with <code>Today</code> buttons.</li>
          <li><b>8-K Findings, Focused-Ticker Cache &amp; Radar Spikes</b>: Surfaces matched + archive 8-K offering hits alongside <code>news_z</code> ranked Radar cards (<code>model_stories</code> vs. <code>stories_expected</code>, blank-on-null tone, validated <code>evidence[]</code> headlines, accurate filtered summary counts, Pro <code>Live</code> delay, and a locally cached header <code>📡 z=X.X</code> badge for any focused stock).</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/alphai_settings.png" target="_blank">
          <img src="img/alphai_settings.png" alt="Settings -> News: Opt-In AlphAI SEC Form 8-K Offerings & News Radar" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
        <br><br>
        <a href="img/alphai_radar_controls.png" target="_blank">
          <img src="img/alphai_radar_controls.png" alt="AlphAI Radar Sticky Top Bar with Min Z Filter, Calendar Dates, and Focused-Stock Header Pill" width="49%" style="border-radius:6px; border:1px solid #2a3347; box-shadow:0 4px 12px rgba(0,0,0,0.3);" />
        </a>
        <a href="img/alphai_radar_market.png" target="_blank">
          <img src="img/alphai_radar_market.png" alt="AlphAI Radar US Market Scan showing High news_z Spikes" width="49%" style="border-radius:6px; border:1px solid #2a3347; box-shadow:0 4px 12px rgba(0,0,0,0.3);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>🩳 Institutional Short Borrow Locates</h3>
        <p><b>Real-time broker-grade locate availability and short squeeze detection</b></p>
        <ul>
          <li><b>Alpaca Market Integration</b>: Direct broker locate feeds for real-time borrow availability.</li>
          <li><b>Color-Coded Status</b>: Instant <code>ETB</code> (Easy), <code>HTB</code> (Hard), and <code>NO BORROW</code> badges.</li>
          <li><b>Short Squeeze Edge</b>: Identify short-squeeze candidates instantly before volume cascades.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/borrow.png" target="_blank">
          <img src="img/borrow.png" alt="Short Borrow Settings" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>📲 Instant Telegram Push Alerts</h3>
        <p><b>Sub-second mobile &amp; desktop DM delivery when momentum triggers fire</b></p>
        <ul>
          <li><b>Live Push Alerts</b>: Instant Telegram direct notifications with strategy triggers and volume surges.</li>
          <li><b>Comprehensive Ticker Stats</b>: Symbol, Price, % Change, Volume, Float, and Borrow status in every alert.</li>
          <li><b>One-Click Chart Linking</b>: Instant direct link to TradingView chart for rapid execution.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/telegram_alerts.png" target="_blank">
          <img src="img/telegram_alerts.png" alt="Telegram Push Notifications" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>📋 TradingView Watchlist Sync &amp; Quick-Add</h3>
        <p><b>Seamless cloud watchlist synchronization &amp; 1-click symbol adding</b></p>
        <ul>
          <li><b>Dynamic Watchlist Bar</b>: Integrated selector bar docked directly above the News pane with list dropdown and on-demand sync (<code>🔄</code>).</li>
          <li><b>1-Click Quick-Add (<code>+</code>) Buttons</b>: Embedded next to tickers in Screener rows, Tape prints, and News header.</li>
          <li><b>3-Second Visual Flickering Feedback</b>: Silent green flickering glow (<code>✓</code>) on add/existing symbol; red flickering glow (<code>✕</code>) with toast alert on failure.</li>
          <li><b>Institutional Formatting</b>: Automatic exchange qualification (e.g. <code>NCPL</code> &rarr; <code>NASDAQ:NCPL</code>) before cloud push.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/watchlist_sync.png" target="_blank">
          <img src="img/watchlist_sync.png" alt="TradingView Watchlist Sync" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>🔋 Appearance, Power &amp; Keep-Awake Settings</h3>
        <p><b>Unified General Settings for iOS Glass intensity, cross-platform keep-awake, and BamSEC</b></p>
        <ul>
          <li><b>Window &amp; Appearance</b>: Live-preview theme switcher (<code>iOS Glass</code> default / <code>Standard</code>) and <code>0%–100%</code> Glass intensity slider with Cancel rollback.</li>
          <li><b>Prevent Screen Lock</b>: Keeps OS sessions unlocked and awake, also toggleable with 1 click from the topbar lock icon (<code>#btn-prevent-lock</code>).</li>
          <li><b>Prevent System Sleep</b>: Blocks OS sleep/standby while NewsAlerts is running.</li>
          <li><b>Prevent Monitors Turning Off</b>: Keeps trading displays powered on without changing system-wide power plans.</li>
          <li><b>Cross-Platform &amp; Safe Exit</b>: Native Windows, macOS, and Linux assertions released cleanly on exit.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="img/power_settings.png" target="_blank">
          <img src="img/power_settings.png" alt="Power & Keep-Awake General Settings" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
  </tbody>
</table>

## 2. Tech stack

| Layer | Choice | Why |
|---|---|---|
| Backend | Python 3.11 (Windows x64, macOS arm64, Linux x64) | Native execution, zero Node/Electron runtime |
| Window | `pywebview` (Edge WebView2 / Safari WebKit / WebKit2GTK) | Native OS webview, minimal footprint |
| Local Server | `bottle` + `ThreadingWSGIServer` (`app/server.py`) | Thread-safe localhost HTTP API & static UI with CSRF Origin/Referer guard |
| Frontend | Vanilla HTML5 / CSS3 / ES6+ JS | Zero build step, instant reload, strict dark terminal theme |
| HTTP | `requests` (thread-local sessions in `TVClient`) | Concurrent scanner, news, Alpaca, Telegram, and BamSEC calls |
| Sounds | Windows `winsound` + WinMM `waveOutSetVolume` · macOS `afplay` · Linux `paplay`/`aplay`/`canberra-gtk-play` | Native cross-platform async throttled audio, zero heavy deps |
| Power | `app/power.py` (`SetThreadExecutionState` + `SendInput` / `caffeinate` / `systemd-inhibit`) | Cross-platform keep-awake (prevent sleep, screen lock, monitors off) |
| Workspace Link | `app/tv_link.py` (Win32 private `WinDLL` `SendInput` / macOS `osascript` / Linux X11 `wmctrl`+`xdotool`) | 9-color TradingView Desktop workspace symbol linking without debug flags |
| Time | `zoneinfo` + `tzdata` | Session detection in `America/New_York` |
| Versioning | Root `VERSION` SSOT (`app/version.py`) | Dynamic SemVer 2.0.0 propagation to UI badges, PyInstaller, DMG & Inno Setup |
| Config | Atomic JSON in `<APP_DIR>/config.json` (+ optional `keys.toml`) | Cross-platform persistence (`NEWSALERTS_DIR`, `$HOME/.newsalerts`, `%APPDATA%\NewsAlerts`, `~/Library/Application Support/NewsAlerts`, `~/.config/NewsAlerts`) |

Run: `make env && make run` (or Windows `.\build.ps1 -Task run` / `python -m app.main`).

## 3. Data sources
### 3.1 Screener — TradingView scanner (US-Listed Equities)
- `POST https://scanner.tradingview.com/america/scan` (the endpoint the TV web screener uses).
- **US-Listed Common Equities**: Filtered to primary US-listed stocks across `AMEX`, `NASDAQ`, and `NYSE`:
  `type = "stock"`, `exchange in ["AMEX", "NASDAQ", "NYSE"]`, `is_primary = true` (omits any `country` headquarters restriction so US-listed foreign-incorporated equities like `SAIQ` are included; excludes OTC and funds).
- **Thread-Safe Sessions**: `TVClient` uses version-synchronized thread-local `requests.Session` instances (`threading.local()`) so concurrent Screener, Tape, News, and Watchlist workers never race on `CookieJar` mutations.
- Auth: user pastes `sessionid` (+ optional `sessionid_sign`) cookie from tradingview.com in
  **Settings → General & TV Login** → real-time data for subscribers. Without it data is 15-min delayed.
- **TradingView Connection Status Badge**: Positioned in the topbar to the left of the session & market status pill:
  - `[▲ TradingView — Connected]` (🟢 **Green**): Session cookies are active and verified against TradingView; displays verified username and subscription tier on hover.
  - `[▲ TradingView — Disconnected]` (🔴 **Red**): Session cookies are missing, invalid, or expired. Clicking opens **Settings → General & TV Login**.
- The app reads the `update_mode` field and shows a bounded **RT / 15m** status pill (`#status-pill`, `max-width: 260px` with ellipsis truncation and full tooltip) in the topbar. During transient rate-limit cooldowns (`backoff_sec > 0`), the pill switches to an amber warning badge (`Retry Xs · HH:MM:SS`, `.dot.warn` / `.status-warn`) and keeps the live ET clock visible even on hard errors (`HH:MM:SS · <error>`). Clicking `#status-pill` while in a warning or error state triggers an immediate manual retry (`POST /api/refresh`).
- Default poll interval: **3 s** (configurable 1–30 s). Active screen is always polled first, and `TVClient.scan()` enforces thread-safe cross-worker request pacing (`min_scan_gap = 0.65 s`) across `ScreenerWorker`, `TapeWorker`, and `Api.get_quote()` so concurrent threads never collide in the same millisecond. Adaptive exponential backoff (`10 s → 20 s → 40 s → 60 s` cap, honoring `Retry-After` up to `120 s` and resetting on `200 OK`) triggers on HTTP 403/429/5xx, with automatic thread-local session reset on HTTP 403 (shedding stale CloudFront/WAF state), early loop short-circuiting of background screens in `ScreenerWorker.tick()`, and strict HTML error-body sanitization (`sanitize_http_error`) so raw HTML error pages never leak into the topbar. Clicking `↻ Retry now` or `#status-pill` (via `POST /api/refresh`) clears backoff immediately.

### 3.2 News — Combined Wire Feed (Alpaca + TradingView / Benzinga + Optional Finnhub)
- `CombinedNews` merges `AlpacaNews` (when Alpaca keys are active), `TradingViewNews` (Benzinga, Dow Jones, Reuters, GlobeNewswire, PR Newswire), and optional `FinnhubNews` (strictly disabled by default; active only when BOTH `news.finnhub_enabled` and `news.finnhub_news_enabled` are checked with `[finnhub].api_key` in `keys.toml`), deduplicating by normalized headline title.
- Headlines: `GET https://news-headlines.tradingview.com/v2/headlines?symbol=EXCH:TICKER&lang=en`
- Story body: `GET https://news-headlines.tradingview.com/v2/story?id=<id>&lang=en`
  (AST → rendered HTML in-app with strict `http://`/`https://` link-scheme validation in `ast_to_html()` and `open_url()`; "Open in browser" button for the original link).
- Caching & Prefetch: Bounded LRU caches (`OrderedDict`) prevent unbounded memory growth, empty stories are never permanently cached, and `NewsPrefetcher` uses a `PriorityQueue` so newly alerted screener symbols fetch headlines first.
- Provider filter: **Benzinga only** / All providers (default: All, Benzinga highlighted).
- Recency filter: default **last 12 h** (options: 1 h, 2 h, 4 h, 8 h, 12 h, 24 h, 3 d, 7 d). Designed for weekend and off-hours review where catalyst news broke 2–7 days prior.
- Pluggable `NewsProvider` interface so an official Benzinga API key can be added later.

### 3.3 Short Borrow Availability Indicator (Easy / Hard / No Borrow / NA)
Displays a color-coded status badge directly next to each symbol in both the Screener and the Tape:
- **Easy to Borrow (ETB)**: 🔴 **Red** (`easy is read`) — Easy for shorters to dump / high supply
- **Hard to Borrow (HTB)**: 🟡 **Yellow** (`hard yellow`) — Limited supply / locate fee required
- **No Borrow Available**: 🟢 **Green** (`no borrow is green`) — No shares available to short / highest squeeze potential
- **N/A / Unknown**: 🟠 **Orange** (`na data orange`) — Data unavailable or symbol unlisted for locate
- **Data Source**: Integrated with Alpaca Broker API (auto-selecting `paper-api.alpaca.markets` for `PK...` paper keys and `api.alpaca.markets` for live `AK...` keys, with 401/403 endpoint fallback) for real-time broker locates (`borrow_status: hard_to_borrow` -> HTB Yellow, `easy_to_borrow` -> ETB Red), with a float-based heuristic fallback in `auto`/`heuristic` mode (float < 500K = No Borrow, 500K–50M = HTB, > 50M = ETB). Strict `mode="alpaca"` never silently falls back to heuristics; switching modes or credentials invalidates cached borrow entries.

### 3.4 TradingView Cloud Watchlist Integration & 1-Click Quick-Add
Seamless cloud watchlist synchronization with user TradingView accounts:

<p align="center">
  <img src="img/watchlist_sync.png" alt="TradingView Cloud Watchlist Synchronization & Quick-Add" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  <br>
  <small><em>Live Watchlist Synchronization: Clicking the <code>+</code> button next to a ticker triggers a 3-second green flickering glow (<code>✓</code>) and instantly appends the symbol to the active TradingView cloud watchlist (synchronized live with TradingView Desktop).</em></small>
</p>

- **Watchlist Selector Bar**:
  - Located directly above the News pane (`#watchlist-bar`) for rapid watchlist switching during active trading.
  - Dropdown populated with user TradingView cloud watchlists (`https://www.tradingview.com/api/v1/symbols_list/custom/`), displaying list title and symbol counts.
  - Sync button (`🔄`) for on-demand refresh plus automatic 5-minute background watchlist auto-refresh (`300s`).
  - Live status badge indicating cloud connection (`TV Cloud`) or local fallback mode (`Local`, clicking opens **Settings → General & TV Login**).
- **1-Click Quick-Add (`+`) Buttons**:
  - Shared via `App.handleAddToWatchlist` in `web/js/util.js` so quick-add works identically in:
    1. Screener table (symbol column)
    2. Embedded Momentum Tape rows AND detached pop-out `web/tape.html` window
    3. News pane header (inspected symbol)
  - Automatic exchange qualification: bare tickers (e.g. `SMCI`) are resolved to institutional `EXCHANGE:TICKER` standard (e.g. `NASDAQ:SMCI`) prior to submission.
- **Visual Feedback & Error Feedback**:
  - **Success / Already in Watchlist**: Silent green flickering glow animation (`flicker-green`) on the `+` button for 3 seconds, transforming into `✓`. No disruptive alert or modal popup.
  - **Failure (e.g. session expired, network failure)**: Red flickering glow animation (`flicker-red`) on the `+` button for 3 seconds, transforming into `✕`, paired with an error toast notification.
  - **Offline / Local Fallback**: When unauthenticated, symbols are saved to the persistent local `config.json` watchlist (`local_default`).

## 4. Market sessions
Session selector: **Auto | Pre-market | Regular | Post-market** (Auto uses ET clock:
Pre 04:00–09:30, Regular 09:30–16:00, Post 16:00–20:00, otherwise "Closed" → last session).

Every session-aware filter/column maps to a different TradingView field:

| Logical field | Pre-market | Regular | Post-market |
|---|---|---|---|
| Price | `premarket_close` | `close` | `postmarket_close` |
| Chg % | `premarket_change` | `change` | `postmarket_change` |
| Volume | `premarket_volume` | `volume` | `postmarket_volume` |
| Chg from open % | `premarket_change_from_open` | `change_from_open` | `postmarket_change` |
| Gap % | `premarket_gap` | `gap` | `gap` |
| High | `premarket_high` | `high` | `postmarket_high` |

Non-session fields: `float_shares_outstanding`, `market_cap_basic`, `sector`,
`relative_volume_10d_calc` (Rel vol), `relative_volume_intraday|5` (Rel vol at time),
`price_52_week_high/low`, `change|5`, `change|15`, `average_volume_10d_calc`.

## 5. Window layout
```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│ ‹ [Brand vX.Y.Z] [2-10 small floats 34 ⧉ × | +] [Auto|Pre|Reg|Post] [🚫 Banned]       │
│   [▲ TV Connected] [● RT·PRE] [🔊 ▲ 80%] [🔓] [🔔] [✈️] [📋] [⚙]                     › │
│ Filter chips: [Float 300K–25M ×] [Price 1–20 ×] [Chg% >10 ×] [Vol >50K ×] [+ Add]      │
├───────────────────────────────────────────────┬────────────────────────────────────────┤
│ SCREENER TABLE (#screener-pane inside         │ [📋 Watchlist: Momentum (24)▾ 🔄] [TV] │
│ #left-col)                                    │ NEWS (EVRL 1.73 [+] HTB 35 SEC BamSEC) │
│ Sym | Name | Price | Chg% | S.Price | S.Chg%  │ [🔍 Inspect US symbol... ] [Inspect]   │
│ Float | S.Vol | Vol | RelVol@t | RelVol ...   │ [📰 Wire | 🏢 Info | 📊 Earn | 📑 SEC]  │
│ [CCTG + 🚫 HTB] [QXL + 🚫 HTB]               │ • 7:30 am Breaking catalyst headline... │
├───────────────────────────────────────────────┤ ─── (Resizable Split View / Tabs) ───  │
│ TAPE (#tape-host — matches Screener width)    │ Full-height right rail (#news-pane):   │
│ [🔔 Strategies 11/13] [⏸] [🗑] [⧉]            │ Wire News, Stock Info & Form 4 History,│
│ Time | Sym | Price | Vol | Float | RelVol ... │ Earnings, BamSEC, AI News & Radar      │
│ 5:43 am [EVRL + 🚫 HTB] 1.89 42.7M +311.59%   │                                        │
└───────────────────────────────────────────────┴─────────────────────── [● vX.Y.Z] ────┘
```
- **2-Column Institutional Layout (`#main-grid`, `v3.14.0`, `#202`)**:
  - **Left Column (`#left-col`, `flex: 1 1 auto; min-width: 0`)**: Stacks the Screener table (`#screener-pane`) above the draggable horizontal splitter (`#split-h`, persisted via `ui.tape_height`, clamped `140–1200px` with live container guard) and the Running Momentum Tape (`#tape-host`), so the Running Tape matches the exact horizontal width of the Screener. When the Tape is popped out (`tape_popped` / `web/tape.html`), `#split-h` and `#tape-host` collapse cleanly so `#screener-pane` fills 100% of `#left-col`'s height.
  - **Right Column (`#news-pane`, resizable via `#split-v`, persisted via `ui.news_width`, clamped `280–1200px` with live container guard)**: Runs **full height** from below the filter bar all the way to the bottom edge of the terminal, maximizing vertical room for **Wire News**, **Stock Info** (including Split View & Form 4 Insider History), **📊 Earnings**, **BamSEC Filings**, **AI News**, and **AlphAI Radar**. All scrollable views inside `#news-pane` (`#news-list`, `.stock-info-view`, `.earnings-view`, `.bamsec-full-view`, `.radar-scroll-body`) reserve `48px` bottom padding so the fixed bottom-right `#corner-version-badge` never obscures bottom items or pagination buttons.
- Native window defaults to `1600×950` with `min_size=(640, 520)` (`app/main.py`) so traders can dock NewsAlerts side-by-side with broker or charting windows.
- Panes are resizable (drag splitters `#split-v` and `#split-h`); sizes persisted (`ui.news_width`, `ui.tape_height`) and clamped in both `app/config.py` and `web/js/app.js` so neither column collapses off-screen.
- **Responsive Scrollable Topbar (`#topbar`, `#topbar-track`)**: When the window is narrower than the topbar contents (or when multiple screener tabs are open), left (`#topbar-scroll-left`) and right (`#topbar-scroll-right`) chevron arrow buttons automatically appear on both sides of the topbar. Clicking either arrow scrolls smoothly horizontally, mouse-wheel scrolling over the topbar scrolls horizontally, and boundary arrows automatically disable at the scroll ends. Both arrows hide automatically when the window is wide enough to fit all controls (with `ResizeObserver` / `MutationObserver` hysteresis preventing boundary flicker).
- **Dynamic Semantic Version Badges**: Rendered dynamically from root `VERSION` (`app/version.py` -> `/api/state`) in the topbar brand header (`#brand-version`), bottom-right corner badge (`#corner-version-badge`, clickable to open `Settings → About`), pop-out `web/tape.html`, and `Settings → About`.
- Watchlist Selector Bar (`#watchlist-bar`) positioned directly above the News pane.
- News pane features custom US equity symbol inspection (`#news-sym-input`) and quick watchlist chips.
- Tape header features instant quick-filter popout (`Strategies 11/13`) with color bullets and select/unselect all.
- Tape floating pill bar (`.tape-float-bar`) houses both `New Events ↑` (`#tape-new-events`) and an auto-shown `↑ Back to Top` (`#tape-scroll-top`) scroll utility button side-by-side without overlap across both embedded and pop-out `web/tape.html` views.
- Tape can pop out into its own window (second `pywebview` window serving `web/tape.html` with full watchlist `+`, floating `↑ Back to Top`, and live theme synchronization parity).
- **Default iOS Frosted Glass Theme & Compact Topbar Hover Slider (`v3.0.0`)**:
  - **iOS Frosted Glass (`ui.theme = "glass"`, default)** renders a modern institutional glass-morphism workspace (`body.theme-glass`) layered over a deep ambient dark backdrop, with rounded surfaces (`16px`–`20px`), capsule tabs/pills/buttons/icons (`999px`), specular hairline borders, and strictly bounded `backdrop-filter` / `-webkit-backdrop-filter` applied only to static chrome & pane containers (never to individual table rows/cells, preserving 60fps scrolling at 3,000 rows and 4K).
  - **Switchable to Standard (`ui.theme = "standard"`)**: Traders can switch instantly back to the classic flat dark theme anytime; choice and intensity persist in `config.json` and synchronize live across both `web/index.html` and detached `web/tape.html` via shared `App.applyTheme(ui)` in `web/js/util.js`.
  - **Compact Topbar Percentage Trigger (`#btn-glass-theme`, `#glass-level-text`) & Hover Popover (`#glass-popover`)**: Displays only a minimal glass icon + percentage level (`65%` in Glass mode, `Std` in Standard mode) to conserve topbar width. Hovering, wheel-scrolling over it, focusing, or clicking opens the fixed floating `#glass-popover` containing the `iOS Glass` / `Standard` segmented switch and a `0%`–`100%` **Glass Intensity** bar (`ui.glass_intensity`, default `65`) enforcing a strict readability floor (surface opacity ≥ `0.60`, never full transparency).

## 6. Screener
### 6.1 Screens (presets)
- Multiple named screens (tabs); each has its own filters, sort, session, columns and alert settings.
- Shipped default: **"2-10 small floats"** = Float 300K–25M, Price 1–20, Chg% > 10, Vol > 50K
  (session-aware).
- **Direct Inline Tab Management (Zero Right-Click Required)**:
  - **`+` Add New Tab (`#tab-add`)**: Creates a fresh screener tab with default starter filters, unique auto-incremented name (`Screener 2`, `Screener 3`, …), and scrolls it smoothly into view.
  - **`⧉` Inline Duplicate (`.tab-dup`)**: Clones any tab (filters, sort, session, alert flag) right next to the source tab with deduplicated naming (`<name> copy`, `<name> copy 2`, …).
  - **`×` Inline Close / Delete (`.tab-close`)**: Placed on the right side of each screener tab when more than one tab exists so traders can close/delete tabs directly without right-clicking. Closing an inactive tab preserves the active screener's live table; closing the active tab switches smoothly to an adjacent tab.
  - **Loading, Empty & Error States**: Switching tabs or editing filters immediately updates the pane title (`<name> · <session> · Loading…`), centers empty/loading table cells (`.grid td.empty`), and renders a clear error card with a `↻ Retry now` button if a scan fails while loading so the table never appears silently stuck.
- **Context Menu & Inline Rename**: Double-clicking a tab renames it inline; right-clicking still opens the full menu (Rename, Duplicate, Toggle Alerts, Delete). Backend `ScreenerWorker.tick()` automatically prunes cached state for deleted tabs.

### 6.2 Filters (all editable)
Each filter is a chip; click to edit min/max, × to remove, "+" to add.

| Filter | Type | Session-aware |
|---|---|---|
| Price | range | ✓ |
| Chg % | range | ✓ |
| Volume | range | ✓ |
| Chg from open % | range | ✓ |
| Gap % | range | ✓ |
| Float | range | |
| Market cap | range | |
| Rel vol | range (always visible, quick edit) | |
| Rel vol at time | range | |
| Sector | multi-select | |
| Exchange | multi-select (NASDAQ/NYSE/AMEX), OTC excluded by default | |

Values accept suffixes `K`, `M`, `B` (e.g. `300K`, `25M`).

### 6.3 Columns (default order)
Symbol · Name · Price · Chg % · *Session* price · *Session* chg % · Float · *Session* vol · Vol ·
Rel vol at time · Rel vol · Mkt cap · Sector · 📰 (recent-news flag) · First seen.

- **Inline Ticker News Flame (`.sym-news-flame`)**: In the Screener's `Symbol` column (Screener only — intentionally excluded from Running Tape rows to prevent visual overload), a glowing `🔥` indicator renders directly beside the ticker name whenever cached headlines match both the active `news.recency_hours` timeframe and `news.benzinga_only` filter (`r.news > 0`). Clicking the flame selects the ticker and focuses the Wire News view. Toggling `Benzinga only`, changing `recency_hours`, completing background `NewsPrefetcher` fetches, or clicking a symbol triggers `ScreenerWorker.reproject_news()` to re-evaluate `last_rows` immediately without an extra TradingView scanner POST.
- **Session-Aware Volume ≥ 1M Highlighting (`.vol-hi`, `.vol-hi-pre`, `.vol-hi-regular`, `.vol-hi-post`)**: Screener volume cells highlight automatically when volume reaches `≥ 1,000,000` (`VOL_HIGHLIGHT_MIN = 1e6`) strictly scoped to the active market session (`Screener.volHighlightClass`):
  - **Pre-market (`pre`)**: Highlights `Pre-mkt vol` (`sv`) `≥ 1M` in warm amber (`.vol-hi-pre`); the regular `Vol` (`volume`) column is **not** highlighted.
  - **Regular hours (`regular`)**: Highlights `Vol` (`volume`) `≥ 1M` in electric cyan (`.vol-hi-regular`).
  - **Post-market (`post`)**: Highlights `Post-mkt vol` (`sv`) `≥ 1M` in violet (`.vol-hi-post`); the regular `Vol` (`volume`) column is **not** highlighted.
  - Applies identically across explicit session tabs and `Auto` session resolution, with explanatory hover tooltips and zero per-cell `backdrop-filter`.

In Regular session the "Session" columns are hidden (they duplicate Price/Chg/Vol).
Click header to sort; sort persisted per screen. Positive values green, negative red.

### 6.4 New-symbol alert (the bell)
- Each poll diffs the symbol set against the previous poll.
- **New symbol** = not in table in the last *N* minutes (re-entry window, default 15 min).
- On new symbol: play selected sound, row flashes (yellow pulse 3 s), "NEW" badge for 60 s,
  window title shows count, entry added to an alert log.
- First load of a screen (or after filter edits) does **not** alert (seeds silently).
- Per-screen 🔔 toggle; global mute; quiet when the window is focused (optional).
- Background fetch of headlines for new symbols → 📰 flag if news within recency window.
  Optional separate sound for "new symbol has fresh news".

### 6.5 Click → news
Clicking a row selects it and loads news in the right pane (§7).

## 7. News & Catalyst Intelligence Pane
The right-hand pane combines real-time catalyst PR headlines with deep SEC EDGAR regulatory filing intelligence:

### 7.1 Header & Action Controls
- **Symbol Overview**: Displays selected ticker, company name, real-time price & % change, borrow locate status (`ETB` / `HTB` / `NO BORROW`), short description, float, bid/ask spread, and session VWAP.
- **TradingView Cloud Watchlist Bar (`#watchlist-bar`)**: Docked directly above the News pane with active list selector dropdown, on-demand sync button (`🔄`), and status.
- **1-Click Chart Launching (`#news-chart`)**: Dedicated chart icon button opens the live interactive TradingView chart for the symbol in the default browser.
- **1-Click BamSEC Directory Hub (`#news-bamsec-btn`)**: Dedicated button (`[📑 BamSEC ↗]`) opens the company's full filing and financial statement directory on `bamsec.com`.
- **Custom Symbol Search & Watchlist**:
  - Sticky institutional search bar supporting any US common equity ticker (e.g. `SMCI`, `AAPL`, `NVDA`, `NASDAQ:SMCI`).
  - Strict US market scoping (AMEX, NASDAQ, NYSE common stocks).
  - Pinned quick-access chips (`[ SMCI × ] [ NVDA × ] [ AAPL × ]`) for rapid watchlist switching and removal.

### 7.2 Zero-Lag Catalyst Wire News
- **Real-Time Headlines & Live Wire Status**: Streaming headlines within the selected recency window (1h, 12h, 24h, 7d), paired with a live `#news-status-pill` (`Online` / `Syncing…` / `Offline` / `Ready`) directly on the `#news-tools` (`Benzinga only · last …`) bar backed by real per-provider fetch telemetry (`NewsService.status()`, exposed via `/api/state`, `/api/news`, and `status` bus events). Hovering shows active sources and last sync time (ET) or concise error details.
- **Provider Badges**: Benzinga wire PRs highlighted in institutional orange (`BENZINGA`), with TradingView, Seeking Alpha, and GlobeNewswire badges.
- **Inline Story Expansion**: Clicking any headline expands story text inline; "Open article ↗" opens the original source URL in the browser. Fetched stories are cached in a bounded client-side LRU (`News.storyCache`, max 50 entries) so reopening or syncing never flashes `"Loading story…"`, and async `News.expand()` aborts safely if the article was collapsed or detached while loading.
- **Auto-Refresh & Reading Scroll & DOM Stability (`#218`)**: Background refresh runs every `poll.news_sec` (default 30s) while a ticker is selected; new headlines trigger a subtle border pulse (+ optional audio bell). During any background sync or manual `↻ Refresh`, `News.render()` MUST reconcile existing `.news-item[data-id]` DOM nodes in place (updating relative `.age` timestamps and `.fresh`/`.open` classes without detaching mounted `.story-wrap` bodies or clearing text selection) and preserve the reader's exact viewport scroll position via anchor compensation (`captureWireScrollAnchor` / `restoreWireScrollAnchor`):
  - When resting at the top (`scrollTop <= 2`), `#news-list` stays at `0` so breaking headlines surface immediately.
  - When scrolled down reading an article (`scrollTop > 2`), the top visible `.news-item[data-id]` viewport offset is anchored before DOM reconciliation and compensated afterward so the paragraph under the user's eyes stays pixel-locked (`0px` drift) even when new headlines prepend above it.
  - Sibling News sub-views refreshed on background syncs (`BamSEC` drawer `.bamsec-filing-list`, `BamSEC` full tab `#bamsec-full-view` including active `.bamsec-search-input` focus/caret, `Earnings` `#earnings-view`, `Stock Info` `#stock-info-view`, `AI News`, and `Radar`) MUST likewise preserve their scroll offsets across syncs, resetting scroll to `0` only on explicit ticker switches (`News.select()`).
- **Empty State**: Hero graphic with immediate guidance to select a symbol from the Screener or Tape, or enter a custom US symbol.

### 7.2.1 Stock Info & Company Origin Tab (`#subtab-info`, `#stock-info-view`) & Optional Resizable Split View
- **Always Reachable Sub-Tab**: Whenever a symbol is selected in the right-hand pane, `#news-subtabs` remains visible with **`🏢 Stock Info`** directly beside **`📰 Wire News`** (in BamSEC `drawer`, `tabs`, and `disabled` modes, while still honoring full BamSEC DOM/network opt-out). Clicking the header metadata subtitle also jumps directly to Stock Info.
- **Optional Wire News + Stock Info Resizable Split View (`#btn-news-split-toggle`, `#news-split-host`, `#news-info-split-bar`)**:
  - Toggle button (`◫ Split`) inside `#news-subtabs` shows **Wire News** (top) and **Stock Info** (bottom) simultaneously without switching tabs, auto-loading Stock Info on every symbol switch.
  - Interactive horizontal splitter (`#news-info-split-bar`) lets traders drag to resize the relative pane split (`20%`–`80%`, double-click resets `50/50`), persisted atomically in `config.json` under `news.stock_info_split` (bool, default `false`) and `news.stock_info_split_pct` (int `20`–`80`, default `55`).
  - Works seamlessly alongside BamSEC Drawer, Tabs, and Disabled modes across both iOS Frosted Glass and Standard themes.
- **Origin & Exchange Listing Card**: Displays exchange listing (`NASDAQ` / `NYSE` / `AMEX` + full exchange name), **Country / Origin** (`app/profile.py` from TradingView scanner), highlighted amber **Foreign Issuer** badge (`.origin-foreign`) for non-US countries or non-US ISIN incorporation prefixes (e.g. Hong Kong, China, Cayman Islands `KY`), headquarters location, security type (`Common Stock` / `ADR`), founded year, listing date, and ISIN/CUSIP.
- **Trading & Float Snapshot Card**: Market Cap, Float & Float % of Shares Outstanding, Shares Outstanding, 52W Range, 10d/30d Avg Volume, live Bid/Ask + Size, VWAP, Beta, Borrow Status (`ETB`/`HTB`/`NO BORROW`), and Marginable flag.
- **Company Overview Card**: Full company name, Sector & Industry, Employees, CEO, strictly `http://`/`https://`-validated Website button (`POST /api/open_url`), and concise plain-text business overview.
- **Backend (`app/profile.py`, `GET /api/stock_info`)**: Bounded thread-safe LRU TTL cache (15 min / 200 entries; never caches transient failures) combining TradingView scanner metadata, graceful-fallback symbol profile enrichment, and Alpaca snapshot/borrow data.

### 7.3 BamSEC Real-Time SEC Filings & Dilution Radar
- **Architecture & Scraper (`app/bamsec.py`)**:
  - `BamSECService` executes high-speed retrieval of company SEC filings directly from BamSEC (`https://www.bamsec.com/search?q={ticker}`).
  - Built using standard library regex HTML extraction (`re`, `html.unescape`) with zero heavy third-party parsing overhead.
  - Multi-threaded, thread-safe bounded LRU TTL cache (120s) preventing redundant external requests across rapid tab/symbol switching while **never** caching transient HTTP 429/5xx error responses.
- **Backend API Contract (`GET /api/bamsec?ticker={ticker}&force={0|1}`)**:
  - Reads opt-out state from `self._app.cfg.get()["news"]["bamsec_enabled"]` (returning `"disabled": true` and halting external requests when disabled).
  - Returns structured JSON payload:
    ```json
    {
      "ticker": "EVRL",
      "company": "Everli Global Holdings",
      "bamsec_url": "https://www.bamsec.com/companies/...",
      "categories": {
        "news": [...],
        "offerings": [...],
        "ownership": [...],
        "financials": [...],
        "other": [...]
      },
      "all_filings": [
        {
          "category": "News",
          "form": "8-K",
          "group": "news",
          "title": "Entry into a Material Definitive Agreement, Unregistered Sales of Equity Securities, Financial Statements and Exhibits",
          "date": "12/03/26",
          "url": "https://www.bamsec.com/filing/141169026000062?cik=1411690",
          "accession": "0001411690-26-000062",
          "offering_related": true,
          "offering_reason": "Item 3.02 · Unregistered Equity"
        }
      ],
      "total": 35
    }
    ```
- **Category Classification, 8-K/6-K Offering Detection & Institutional Form Badges**:
  - **News (`8-K`, `8-K/A`, `6-K`, `6-K/A`)**: Material announcements, press releases, dividend notices (Mint / Green badge).
  - **Offerings & Dilution (`S-1`, `S-3`, `F-1`, `F-3`, `424B*`, `DRS`, `RW`, `POS AM/EX`, `20FR12B` + Offering-Related `8-K`/`6-K`)**: Secondary offerings, warrants, shelf registrations, and dilution alerts (Rose / Red badge).
  - **Zero-Key Local 8-K/6-K Offering Detection (`classify_offering_news`, `extract_accession`)**:
    - Every parsed filing normalizes its BamSEC numeric path into a canonical 18-digit SEC accession (`extract_accession`, zero-padding omitted leading zeroes).
    - `8-K`, `8-K/A`, `6-K`, and `6-K/A` filings **keep `group: "news"` intact** (staying in **News 8-K/6-K** and appearing **once** under **All**), while `classify_offering_news()` sets `offering_related: true` + `offering_reason` when the title unambiguously discloses an offering/financing (SEC Item 3.02 / `Unregistered Sales of Equity Securities`, private placement/PIPE, registered direct, ATM/equity line, public/equity offering, underwriting/securities purchase agreement, warrant inducement/pre-funded warrants). Generic Item 1.01-only titles and earnings-only 8-Ks do **not** false-positive.
    - A single shared predicate (`News.matchesBamsecFilter(filing, filter)`) and shared row renderer (`News.renderBamsecRow`) in `web/js/news.js` drive both counts (`Offerings & Dilution (N)`, `Dilution: N`) and list filtering in Drawer and Sub-Tabs views, displaying a compact rose **`OFFERING`** sub-pill (`.tag-form-sub.offering`) beside the green `8-K`/`6-K` badge (and matching `offering_reason` in Sub-Tabs search without losing focus).
  - **Ownership & Insiders (`Form 3`, `Form 4`, `Form 5`, `SC 13D`, `SC 13G`, `144`)**: Major insider trades, activist stakes, 10%+ owners (Purple badge).
  - **Financials (`10-K`, `10-Q`, `20-F`, `40-F`)**: Annual and quarterly earnings reports (Electric Blue badge).
  - **Proxies & Other (`DEF 14A`, etc.)**: Shareholder meetings and general SEC filings (Slate badge).
- **Dual Display Modes (Configurable in Settings &rarr; General)**:
  1. **Collapsible Accordion Drawer (`drawer`)**: Docked at the top of the Wire News view with quick filing summary counts (`News`, `Dilution`, `Insiders`) and expand/collapse toggle. State saved in `news.bamsec_drawer_open`.
  2. **Dedicated Sub-Tabs View (`tabs`)**: Full-height tabbed navigation switching between `📰 Wire News` and `📑 BamSEC Filings` with real-time text search (scoped re-rendering inside `.bamsec-results-body` so typing never loses input focus) and category filter pills.
- **Navigation & Focus Rule**:
  - Selecting any ticker from the Screener or Tape automatically resets active sub-tab view back to `📰 Wire News` (or keeps drawer open if in drawer mode), ensuring traders never miss immediate catalyst news.
- **On-The-Fly Layout Toggle**:
  - Interactive header button (`⊞ Tabs View` / `⊟ Drawer View`) dynamically toggles between display modes on the fly.
- **Optional Opt-In / Complete Opt-Out Capability (`news.bamsec_enabled`)**:
  - **Default Opt-In**: Enabled by default (`news.bamsec_enabled: true`).
  - **Complete Opt-Out Removal**: When unchecked in **Settings &rarr; General** (`news.bamsec_enabled: false`):
    - **Header Directory Button**: The `[📑 BamSEC ↗]` button is completely omitted from the news pane header.
    - **Filing Count Badge**: The `📑 N SEC` count badge next to borrow locates is completely omitted from the news pane header.
    - **Drawer & Sub-Tabs**: Both the `#bamsec-drawer` accordion and `#news-subtabs` navigation bars are completely hidden.
    - **Layout Toggle**: The layout switcher button is omitted.
    - **Network & Resource Suppression**: Background calls to `/api/bamsec` are completely halted on symbol selection, manual refresh, and timer polling, saving network requests and client memory.
    - **Immediate Reactive Toggle**: Saving Settings dynamically updates the active News pane in real time without requiring application restart.

## 8. Tape (running momentum events)
### 8.1 Universe & engine
- Separate scanner query (every 2 s): US-listed stocks, default `price 1–500`, `session chg% > 1`, `session vol > 20K`, `limit 400` by chg%. (All editable in Settings → Tape Strategies.)
- Engine keeps a rolling in-memory history per symbol: `(ts, price, volume, high)` for 30 min.
- **Event** = a symbol matching ≥1 enabled strategy AND one of:
  - makes a **new high of day** (session-aware high) vs the previous poll, or
  - triggers a squeeze condition (§8.2), with per-symbol/per-strategy cooldown (default 30 s). **Monotonic Window Progression**: During an active time window (e.g. 5 min / 10 min), subsequent triggers for the same symbol & strategy require strictly higher prices (`price > last_alert_price`). Server-side `change|5` velocity checks are isolated to regular trading hours. If the price falls or is flat vs the previous trigger, alerts are suppressed; once the time window resets (`now - last_alert_time >= window_min * 60`), a new squeeze cycle can begin.
- **Persistent Storage & Off-Hours Review**: Tape alerts are automatically saved to `<APP_DIR>/tape_history.json` via debounced atomic writes and respect user-configured `retention_days` (default 4 days, minimum 1 day) and `max_events` (default 5,000, minimum 100). On startup or session transition, the first poll silently seeds initial universe state before emitting live alerts. When the app restarts, reloads, or opens during off-hours / weekends, all historical alerts are immediately loaded into the tape for retrospective review.
- **Timestamp Formatting**: Displays `H:MM:SS am/pm` for alerts triggered today, and `MMM DD H:MM am/pm` for older alerts, with full ET date/time and relative age tooltips.
- Newest events on top; bounded by `max_events` (default 5,000); ⏸ pause freezes scrolling and shows `New Events ↑` (`#tape-new-events`); 🗑️ clear button removes history (`POST /api/clear_tape`).
- **Floating Back-to-Top Pill (`#tape-scroll-top`)**: Whenever the user scrolls down past `24px` in the Running Tape (in either the embedded pane or detached `web/tape.html`), a dark-glass `↑ Back to Top` pill appears automatically inside `.tape-float-bar` (bottom-centered at `bottom: 18px`) alongside `#tape-new-events` without overlap. Clicking `#tape-scroll-top` immediately jumps back to `scrollTop = 0` (avoiding mid-flight cancellation during live tape cascades) while preserving manual pause state (`Tape.paused`); returning to top automatically hides `#tape-scroll-top` and clears unpaused `scrolledNew` state.

### 8.2 Predefined strategies (toggle list like the Warrior screenshot)

| Strategy | Rule (defaults, all editable in Settings) |
|---|---|
| Low Float – Former Momo Stock | float < 20M, 52w high ≥ 2× price, rel vol ≥ 1.5 |
| Low Float – High Rel Vol | float < 20M, rel vol ≥ 5 |
| Low Float – High Rel Vol – Price $20+ | float < 20M, rel vol ≥ 5, price ≥ 20 |
| Low Float – Med Rel Vol | float < 20M, 2 ≤ rel vol < 5 |
| Medium Float – High Rel Vol – Price $20+ | 20M ≤ float < 100M, rel vol ≥ 5, price ≥ 20 |
| Medium Float – High Rel Vol – Price under $20 | 20M ≤ float < 100M, rel vol ≥ 5, price < 20 |
| Medium Float – Med Rel Vol – Price $20+ | 20M ≤ float < 100M, 2 ≤ rel vol < 5, price ≥ 20 |
| Large Cap / High Float – Momentum Squeeze | float ≥ 100M, price ≥ 1.05 × lowest in 5 min near crest or regular-session change\|5 ≥ 5% (monitors SMCI, NVDA, TSLA) |
| Large Cap / High Float – High Rel Vol – Price $20+ | float ≥ 100M, rel vol ≥ 2, price ≥ 20 |
| Squeeze Alert – 52wk Breakout | price ≥ 52w high (fires on cross) |
| Squeeze Alert – Up 10% in 5min | price ≥ 1.10 × lowest in 5 min near crest or regular-session change\|5 ≥ 10% (strictly upward trajectory) |
| Squeeze Alert – Up 10% in 10min | price ≥ 1.10 × lowest price in last 10 min (up-only near crest within active 10m window) |
| Squeeze Alert – Up 5% in 5min | price ≥ 1.05 × lowest price in last 5 min (up-only near crest within active 5m window) |

### 8.2.1 Tape Header Quick-Filter Popout
The tape header features an interactive `[🔔 Strategies N/M]` popout button allowing traders to filter active strategy streams directly from the running tape:
- **Floating Dropdown**: Opens right from the tape view without interrupting active screeners or charts.
- **Master Toggle**: `Select / Unselect All` checkbox enables or disables all strategies with a single click.
- **Color-Coded Bullet Indicators**: Color markers match tape print highlight families (mint = Low Float, sand = Med Float, violet = Large Cap, cyan = Squeeze).
- **Instant Reactive Filter**: Toggling any strategy immediately hides/shows matching historical rows and halts audio/Telegram alerts for disabled rules.

### 8.2.2 Interactive Strategy Builder (Settings)
Inside Settings → **Tape Strategies**, traders have access to the full Strategy Builder:
- **Add Custom Strategy (`+ Add Strategy`)**: Define custom Float bounds, RelVol thresholds, Price filters, and surge velocities.
- **Triggers**: Supports `New HOD`, `52w Breakout`, and `Up X% in N min`.
- **Family Badges**: Categorize rules into Low Float, Med Float, Large Cap, Squeeze, or Custom.
- **Deletions (`🗑️`)**: Deleted strategies are tracked in `deleted_strategies` in user configuration to prevent automatic resurrection.
- **Inline Import & Export**: Export presets (`💾 Export`) or import community strategies (`📂 Import`).

### 8.3 Tape columns
Time · Symbol (click → news) · Price · Volume · Float · Rel Vol (daily) · Rel Vol 5m % ·
Chg % · Gap % · Pos in 52w range % · Range today % · Strategy name.

### 8.4 Colors
Row background per strategy family (Low Float = mint, Medium Float = sand, Squeeze = cyan, Large Cap = violet/purple),
volume cell darker the larger the volume, float cell green when < 20M.
Optional tape sound (default off — the tape is noisy).

### 8.5 Telegram Push Alerts for Tape Momentum
- **Real-Time Push Notifications**: When momentum tickers print on the Tape (e.g. `EVRL` or `NCPL` popping up on HOD / low-float runner), an instant Telegram push alert is dispatched asynchronously via `TelegramService`.
- **Rich Message Format**: Includes Symbol, Strategy name, Session, Price, Change %, Volume, Float, Relative Volume (daily + 5m%), Short Borrow Status (`HTB` / `ETB` / `NO BORROW` / `N/A`), 52w range position, and an HTML-escaped / URL-encoded direct TradingView chart link.
- **Reliability & Queue Safeguards**: Re-checks `enabled`/`paused` under lock inside `_worker()` so queued alerts are dropped immediately when Telegram is paused; logs non-200 / `ok=False` responses and honors HTTP 429 `retry_after` backoff.
- **Per-Symbol Cooldown**: A per-ticker cooldown (default 60s, configurable in Settings) prevents rapid duplicate push notifications when a runner repeatedly prints new HODs in seconds.

## 9. Sounds & Dual Alert Controls Architecture
- **Cross-Platform System Sounds (`app/sounds.py`, `app/config.py`)**: Discovers native OS system sounds using `pathlib.Path` without hardcoded Windows separators:
  - **Windows**: `C:\Windows\Media\*.wav` via `winsound.PlaySound(..., SND_FILENAME | SND_ASYNC)` + WinMM `waveOutSetVolume` per-process volume scaling.
  - **macOS**: `/System/Library/Sounds/*.aiff` via `afplay -v <scale>`.
  - **Linux**: `/usr/share/sounds` (`.oga`/`.wav`) via `paplay --volume`, `aplay`, or `canberra-gtk-play`.
  - Windowed frozen fallback guards `sys.stdout` when `None`.
- **Separate Sound Pickers**: **New screener symbol**, **New news**, **Tape event**; ▶ test button each (`POST /api/play_sound`).
- **Async Throttled Playback**: Non-blocking async threads throttled to 1 per 1.5 s.
- **Alert Sound Volume Control**:
  - Interactive topbar widget featuring a speaker icon (high / low / mute), an interactive **visual rising triangle bar** filled from left to right with vibrant green (`#00e676`) representing current volume, and a percentage label (0% - 100%).
  - Clicking or dragging across the triangle updates volume via `POST /api/set_volume` (single atomic persist without redundant `/api/config` calls).
  - Clicking the speaker icon quickly toggles mute / restores prior volume level.
- **Dual Independent Alert Toggles**:
  - **In-App Audio Alerts Bell (`#btn-mute`)**:
    - Dedicated audio alert toggle button in the topbar.
    - Clicking toggles local workstation waveform audio chimes on or off (`alerts.mute`).
    - Visual feedback: Vibrant green bell (`#38efb0`) when active; red-tinted slashed bell (`#ff6b7e`) with pulsing glow (`pausePulse`) when muted.
    - Decoupled from Telegram: muting local audio does NOT silence mobile/desktop Telegram push notifications.
  - **Telegram Push Alerts Bell (`#btn-telegram`)**:
    - Dedicated Telegram alert toggle button in the topbar adjacent to the audio bell.
    - Custom icon featuring the iconic Telegram paper airplane combined with a bell badge.
    - Clicking toggles Telegram push notification dispatch on or off (`alerts.telegram_enabled`).
    - Visual feedback: Vibrant Telegram Blue (`#29b6f6`) when active; red-tinted slashed Telegram+bell (`#ff6b7e`) with pulsing glow (`pausePulse`) when paused.
    - Directly synchronized with Settings &rarr; Alerts &rarr; *Enable Telegram Alerts*.
    - Designed specifically for active desk workflows: traders sitting in front of the terminal can silence mobile Telegram notifications with 1 click while preserving local audio alert chimes.

## 10. Settings, Integrations & Local HTTP API
Settings modal (`#settings`, 9 tabs): **General & TV Login** · **Short Borrow** · **Sound Alerts** · **News** · **Tape Strategies** · **🚫 Banned Stocks** · **Hotkeys** · **Backup & Sync** · **About**.
- **Live In-Flight Credential Testing**: Both Alpaca (`POST /api/test_alpaca`) and Telegram (`POST /api/test_telegram`) support live testing directly with unsaved form values before saving Settings.
- **Reactive Topbar Sync**: Saving Settings, importing a Backup `.json`, or restoring Factory Defaults synchronously updates topbar Mute, Telegram, Volume, Prevent Lock, Glass Theme/Intensity, and Banned badge controls without restarting.
- **Storage Transparency & Direct Directory Access**: Settings → About and Settings → Backup & Sync display the active resolved OS directory (`APP_DIR`) on disk alongside a one-click `📂 Open App Data Folder` button (`POST /api/open_app_dir`, spawning Windows Explorer, macOS Finder, or Linux file manager) and `↺ Restore Factory Defaults` (`POST /api/reset_config`). Full Backup `.json` exports sanitize credentials by default unless explicitly opted in.
- **Local HTTP API Security & Concurrency**: Mutating `POST /api/*` routes enforce localhost `Origin`/`Referer` verification (`guard_local_csrf` in `app/server.py`, blocking cross-site CSRF with HTTP 403). All responses disable caching (`Cache-Control: no-cache, no-store, must-revalidate`).
- **Local HTTP API Routes (`app/server.py` ↔ `web/js/util.js`)**:
  - **GET**: `/api/state`, `/api/events?after=<id>`, `/api/version`, `/api/whats_new`, `/api/check_update?force=0|1`, `/api/tv_watchlists`, `/api/tv_link/windows`, `/api/tv_link/status`, `/api/news`, `/api/earnings?ticker=<SYM>&force=0|1`, `/api/earnings/alphai?ticker=<SYM>&force=0|1`, `/api/story`, `/api/quote`, `/api/bamsec`, `/api/bamsec/alphai`, `/api/bamsec/alphai_insider?ticker=<SYM>&force=0|1`, `/api/alphai/status`, `/api/alphai/news`, `/api/alphai/radar`, `/api/alphai/insider_trades?ticker=<SYM>&page_size=200&cursor=&force=0|1`, `/api/finnhub/status`, `/api/stock_info`.
  - **POST (CSRF-guarded)**: `/api/config`, `/api/reset_config`, `/api/open_app_dir`, `/api/set_power`, `/api/set_volume`, `/api/set_focused`, `/api/set_on_top`, `/api/play_sound`, `/api/play_alert`, `/api/open_url`, `/api/open_chart`, `/api/pop_tape`, `/api/refresh`, `/api/clear_tape`, `/api/select_symbol`, `/api/tv_watchlist/select`, `/api/tv_watchlist/add`, `/api/tv_link/push`, `/api/tv_link/bind`, `/api/tv_link/active`, `/api/ban_symbol`, `/api/unban_symbol`, `/api/toggle_filter_banned`, `/api/test_telegram`, `/api/test_alpaca`, `/api/alphai/key`, `/api/test_alphai`, `/api/finnhub/key`, `/api/test_finnhub`, `/api/mark_whats_new_seen`, `/api/skip_update_version`.
- **Keyboard Shortcuts & Modifier Combos**: Hotkeys support both single keys (`m`, `t`, `Space`, `s`, `r`, `Escape`, `Enter`, `1`–`5`) and modifier combinations (default `toggle_telegram: "Ctrl+Shift+T"`), honoring user remappings cleanly.
- **Credential Storage Architecture**: Credentials entered in the GUI are stored in `<APP_DIR>/config.json` with password masking and atomic writes. Alternatively, a standalone `<APP_DIR>/keys.toml` file can be used for separated secret management (which takes priority when present).
- **Broker Closing-Only & Banned Stock Filter**:
  - Interactive topbar toggle pill (`[🚫 Banned: ON / OFF]`) dynamically filters banned/closing-only symbols from both the Screener table and Running Tape stream without reloads.
  - Quick-action `🚫` ban buttons next to ticker symbols in Screener rows, Tape momentum cards, and News header.
  - Dedicated **Settings &rarr; 🚫 Banned Stocks** manager with chip list, one-click unban buttons, manual ticker entry (`+ Add Symbol`), and clear all action.
  - Suppresses audio chimes and Telegram alerts for blacklisted tickers when active. Persisted in `config.json` under `banned_symbols` (default `["YMAT"]`) and `filter_banned`.
- **BamSEC SEC Filings & Opt-In AlphAI 8-K Overlay / Radar Settings (`news`)**:
  - `bamsec_enabled` (bool, default `true`): Master opt-in toggle controlling BamSEC utilization across the terminal. When disabled, all BamSEC buttons, badges, drawers, and tabs are removed from the DOM, and all network calls to `/api/bamsec` are halted.
  - `bamsec_mode` (`"drawer"` | `"tabs"`, default `"drawer"`): Default layout mode when BamSEC is enabled.
  - `bamsec_drawer_open` (bool, default `true`): Drawer expansion state persistence.
  - `earnings_enabled` (bool, default `true`): Master toggle for the zero-key **`📊 Earnings`** News sub-tab (`#subtab-earnings`, `GET /api/earnings` → `app/earnings.py:EarningsService`). Fuses three zero-key sources out of the box—TradingView Scanner schedule/forecasts, sub-minute Wire News earnings-flash extraction (`parse_wire_earnings_flashes`), and direct SEC EDGAR `data.sec.gov` `8-K Item 2.02` / `6-K` acceptance timestamps + `EX-99.1` press release links (24h local disk CIK map `APP_DIR/sec_cik_cache.json`)—guards against stale prior-quarter TradingView actuals whenever a fresh `8-K 2.02` lands ahead of TV backfill, caches adaptively (`60s` intraday near earnings, `30m` otherwise; never caching transient errors), and drives the dynamic tab highlight dot/badge + header pill strictly against `news.recency_hours` (`BEAT` / `MISS` / `8-K 2.02` / `DUE BMO` / `DUE AMC` / `TODAY`). When disabled, zero earnings UI elements or SEC/TV earnings calls occur.
  - `alphai_enabled` (bool, default `false`): Strictly opt-in AlphAI SEC 8-K offering overlay (`api.alphai.io`) matched by canonical SEC `accession_number` to catch Item 1.01-only placements while strictly preserving all zero-key local PR #154 matches (`8-K/A`, `6-K`, Item 3.02). When disabled, zero calls are sent to `api.alphai.io`.
  - `alphai_mode` (`"manual"` | `"auto"`, default `"manual"`): Default `"manual"` renders a compact `✦ Enrich 8-K` button in BamSEC headers so browsing never silently burns Free-tier quota; `"auto"` triggers asynchronous enrichment on symbol select (backed by per-ticker cache).
  - `alphai_daily_cap` (int, default `0`): Local daily request cap (`0` = auto from calibrated tier: `80` soft cap on Free `100/day`, upstream limit on Basic `10,000/day` and Pro `100,000/day`), shared across 8-K and Radar.
  - `alphai_cache_hours` (int `1–24`, default `6`): Bounded LRU per-ticker cache TTL for 8-K enrichment (revisiting cached symbols spends `0` quota).
  - `alphai_radar_enabled` (bool, default `false`): Strictly opt-in AlphAI News-Activity Radar sub-tab (`#subtab-radar`, `GET /api/alphai/radar` → `GET https://api.alphai.io/api/signals/snapshot/`) with sticky non-scrolling top controls (`.radar-sticky-top` + `.radar-scroll-body`). Batches active Screener or Watchlist tickers into a single `scope=market&tickers=...` call (`BRK.B` → `BRK-B`), supports exact single-symbol `ticker=` lookups for any focused stock (cached locally per `(symbol, window)` in `News.radarTickerMap` until refreshed and backed by a `300s` backend cache; auto-fetched on Basic/Pro, click-to-fetch `📡 Radar` pill on Free), supports saved AlphAI watchlist (`scope=watchlist`, managed on `https://alphai.io/radar` via inline `Manage AlphAI List ↗` button) and US Market (`scope=market&market=us_equity`) scans, ranks by `news_z`, supports server-side `min_z` filtering (`Any` / `≥1.5` / `≥2.0` / `≥3.0` / `≥4.0`) and client-side custom calendar `From`/`To` date filtering (with `Today` quick buttons), computes accurate filtered `summary` counts while preserving market-wide counts on hover, derives tier delay from `access.delay_seconds` (`0s` → `Live` on Pro), compares `model_stories` vs. `stories_expected`, leaves tone blank whenever `sent.value` is `null`, validates `evidence[].url` to `http(s)`, caches list snapshots for `45s` (never caching `503`/`429`/errors), auto-recovers once on `409 Conflict` cursor expiry, and polls **strictly while the Radar tab is open and visible** (Free: manual `0s`, Basic: `300s`, Pro: `60s`).
  - `alphai_radar_source` (`"screener"` | `"watchlist"` | `"alphai_watchlist"` | `"market"`, default `"screener"`): Default Radar scan source.
  - `alphai_radar_window` (`"4h"` | `"24h"`, default `"4h"`): Default Radar lookback window ending at `as_of`.
  - `alphai_radar_min_z` (float `0.0–8.0`, default `0.0`): Default minimum `news_z` activity threshold passed to `/api/signals/snapshot/?min_z=...`.
  - `alphai_news_enabled` (bool, default `false`): Strictly opt-in AlphAI AI-Enriched News sub-tab (`#subtab-ai-news`, `GET /api/alphai/news` → `GET https://api.alphai.io/api/news/?min_relevance=5&page_size=20&sort=ingested`). Parses `enrichment.relevance_score` (`1–10`) and per-ticker `enrichment.ai_trading_insights.ticker_analysis[].impact_analysis.{summary,sentiment,confidence}`, deduplicates by `original.uid`, sanitizes external article URLs to `http(s)`, caches non-cursor queries for `60s` in bounded LRU `_news_cache`, shares `keys.toml` / `alphai_quota.json` rate-limit guards with 8-K & Radar, offers zero-quota local `5+`/`7+`/`8+`/`9+` & sentiment filtering, and uses cursor-backed `sort=ingested` live polling with empty-page exponential backoff strictly while visible (Free: manual on-demand; Basic: `5m`; Pro: `1m`).
  - `alphai_news_min_relevance` (int `1–10`, default `5`): Server query floor passed to `/api/news/?min_relevance=...`.
  - `alphai_news_local_cutoff` (int `1–10`, default `7`): Initial client-side local score cutoff (`7+ High` default) spending `0` extra quota when toggled.
  - `alphai_news_refresh` (`"tier"` | `"manual"`, default `"tier"`): Live cursor-polling cadence while `#subtab-ai-news` is visible.
  - `alphai_radar_refresh` (`"tier"` | `"manual"`, default `"tier"`): Tier-aligned visible-only auto-refresh vs. strict manual-only refresh.
  - `alphai_earnings_enabled` (bool, default `false`) & `alphai_earnings_mode` (`"manual"` | `"auto"`, default `"manual"`): Strictly opt-in AlphAI filing-read earnings analysis (`GET /api/earnings/alphai` → `AlphAIService.get_earnings_analysis` / `get_earnings_calendar`). Enforces exclusive `to_date`, handles `session: null` (`"Filed Xm ago"`) and HTTP `204` cleanly, matches `report_read.uid` ↔ `reports[].uid` before displaying analysis, keeps `analysis.verdict` & `analysis.vs_prior_guidance` visually separate from consensus Beat/Miss, and shows the verified badge strictly when `numbers_verified_from_document === true`.
  - `alphai_insider_enabled` (bool, default `false`), `alphai_insider_mode` (`"manual"` | `"auto"`, default `"manual"`), & `alphai_insider_cache_hours` (int `1–24`, default `6`): Strictly opt-in AlphAI SEC Form 4 Insider Trading Tracker (`GET /api/bamsec/alphai_insider` → `/api/news/insider/?symbol=<SYM>&min_relevance=1&page_size=20` and `GET /api/alphai/insider_trades` → `/api/symbols/<SYM>/insider-trades/?page_size=200`). Tolerates `filing: null`, extracts 18-digit dashless accession strings from `original.url` (`extract_accession_digits()`), groups matching rows 1-to-many by accession so multiple same-accession Form 4 events remain visible, classifies amended `3/A`/`4/A`/`5/A` filings in BamSEC Ownership while preserving all unmatched BamSEC Ownership rows, joins `news_uid` ↔ `original.uid` relevance scores at 0 extra quota spend in the Stock Info **🏛️ Insider Trading (Form 4)** card (with zero-quota `P`/`S`/`D`/`Scored` filters & cursor pagination), validates `<SYM>` before URL interpolation, and shares `keys.toml` / `alphai_quota.json` rate-limit guards.
  - `finnhub_enabled` (bool, default `false`), `finnhub_earnings_enabled` (bool, default `true`), & `finnhub_news_enabled` (bool, default `false`): Strictly opt-in Finnhub Free-tier BYOK integration (`app/finnhub.py:FinnhubService`, `app/news.py:FinnhubNews`, `GET /api/finnhub/status`, CSRF-guarded `POST /api/finnhub/key` & `POST /api/test_finnhub`). Authenticates exclusively via `X-Finnhub-Token` using `[finnhub].api_key` in `<APP_DIR>/keys.toml` (template in `keys.toml.example`), enforces client-side `60 req/min` pacing & `429 Retry-After` cooldowns, overlays real-time US earnings actuals + 4Q surprises onto `GET /api/earnings` when enabled, and merges deduplicated Finnhub company news (`/api/v1/company-news`, `http(s)` URL sanitized) into Wire News only when BOTH `finnhub_enabled` and `finnhub_news_enabled` are checked.
  - **Key, Quota & Local JSON Hardening**: `[alphai].api_key` and `[finnhub].api_key` are stored exclusively in `<APP_DIR>/keys.toml` (never in `config.json`, backups, URL query strings, or logs; masked in UI), and `api.alphai.io`, `finnhub.io`, and `mcp.alphai.io` are explicitly documented as disabled-by-default BYOK endpoints in `docs/CODE_SIGNING_POLICY.md`. Both `config.json` (`app/config.py:_merge`) and `<APP_DIR>/alphai_quota.json` (`app/alphai.py:_sanitize_quota_state`) whitelist enums and clamp numeric bounds on load so malformed local JSON cannot halt boot or weaken rate limits. Persisted UTC quota state is shared across 8-K (`#153`), AI News (`#168`), Radar (`#169`), Form 4 Insiders (`#170`), and AlphAI Earnings (`#186`) so daily exhaustion pauses survive restarts until `X-RateLimit-Reset` (`00:00 UTC`), while burst HTTP `429` honors `Retry-After` without spending daily quota.
- **Appearance & Theme Controls (`ui`)**:
  - Configurable in **Settings → General & TV Login** under *Window & Appearance* (with live preview and Cancel rollback) and from the topbar `#btn-glass-theme` hover popover (`#glass-popover`), persisted under `config.json -> ui`:
    - `ui.theme` (`"glass"` | `"standard"`, default `"glass"`): Enables the default **iOS Frosted Glass** theme (`body.theme-glass`) or classic **Standard** dark theme (`body.theme-standard`).
    - `ui.glass_intensity` (`0`–`100`, default `65`, clamped in both `app/config.py` and `web/js/util.js`): Controls frosted blur (`6px`–`20px`), saturation, specular border sheen, and translucency with a strict non-transparent readability floor (surface alpha `0.86` → `0.60`).
    - `ui.news_width` (`280`–`1200`, default `420`) & `ui.tape_height` (`140`–`1200`, default `300`): Persisted widths/heights for the full-height right News/Intelligence rail (`#news-pane`) and left-column Screener-width Running Tape (`#tape-host`), clamped in `app/config.py:_merge` and guarded against live `#main-grid` / `#left-col` dimensions in `web/js/app.js`.
    - `ui.last_seen_version` (string, default `""`): Tracks the last version dismissed in the **What's New** modal (`#whats-new-modal`).
- **Post-Upgrade "What's New" Modal, Startup Update Notifier & Settings → About Checker (`app/updates.py`, `updates`)**:
  - **Post-Upgrade & Fresh-Install "What's New" (`#whats-new-modal`)**: Opens automatically on launch whenever `ui.last_seen_version` is empty (fresh install) or strictly older than the running SemVer (`SemVer(current) > SemVer(last_seen_version)`). Reads offline bundled `docs/releases/vX.Y.Z.md` (included in `NewsAlerts.spec` `datas`), renders Markdown through an XSS-safe subset renderer (`render_release_notes_html`), persists `ui.last_seen_version` on dismiss (`POST /api/mark_whats_new_seen`), and can be re-opened anytime from **Settings → About → `✨ What's New`**.
  - **Startup Update Notifier (`#update-modal`)**: Non-blocking check against `https://api.github.com/repos/mlgitdev/NewsAlerts/releases/latest` (6s timeout, 15-minute TTL cache, silent offline degradation) governed by `updates.check_on_startup` (bool, default `true`) and `updates.skipped_version` (string, default `""`). Offers **`⬇ Download`** (opens the official GitHub Pages Download Hub `https://mlgitdev.github.io/NewsAlerts/download`), **`Skip This Version`** (`POST /api/skip_update_version`), and **`Remind Me Later`**. Strictly sequenced after `#whats-new-modal` so the two modals never stack.
  - **Settings → About Live Update Card (`#about-update-card`)**: Automatically queries `/api/check_update?force=0` when opened (with manual `↻ Check for Updates` forced refresh), displaying current status, a direct **`⬇ Download vX.Y.Z`** button whenever a newer release exists (even if skipped on startup), a **`✨ What's New`** button, and the **`Check for updates on startup`** toggle.
- **Power & Keep-Awake Controls (`power`)**:
  - Configurable in **Settings → General & TV Login** under *Power & Keep-Awake*, persisted under `config.json -> power`:
    - `prevent_lock` (bool, default `false`): Prevents automatic screen lock / screensaver while keeping system and displays awake. Also exposed directly as a 1-click **Prevent Screen Lock** toggle button (`#btn-prevent-lock`) in the topbar (`POST /api/set_power`), bidirectionally synchronized with General Settings.
    - `prevent_sleep` (bool, default `false`): Prevents the OS from entering system sleep / standby while NewsAlerts is running.
    - `prevent_display_off` (bool, default `false`): Prevents display monitors from powering off while NewsAlerts is running.
  - Cross-platform backend (`app/power.py`): Windows (`SetThreadExecutionState` on a dedicated thread + periodic zero-delta `SendInput` idle reset for `prevent_lock`), macOS (`caffeinate -i/-d/-u`), Linux (`systemd-inhibit` / `xdg-screensaver reset`), automatically released on application shutdown.
- **TradingView Desktop 9-Color Workspace Linking (`app/tv_link.py`, `tv_link`)**:
  - Configurable in **Settings → General & TV Login** under *TradingView Desktop Workspace Linking (9-Color Tab Sync)* and from the topbar workspace pill (`#btn-tv-link`), persisted under `config.json -> tv_link` and strictly whitelisted/clamped in `app/config.py:_merge()`:
    - `enabled` (bool, default `true`): Shows the compact colored workspace-link dot (`.btn-tv-link`) right next to `+` across Screener, Running Tape (both docked and pop-out `web/tape.html`), News header, and AlphAI Radar.
    - `active_color` (enum of exact 9 TradingView Tab Linking colors: `red` `#F23645`, `green` `#4CAF50`, `blue` `#2962FF`, `yellow` `#F2C94C`, `orange` `#FF9800`, `cyan` `#00BCD4`, `purple` `#9C27B0`, `pink` `#F48FB1`, `violet` `#651FFF`; default `"orange"`): Active target color for left-click dispatch. Right-clicking any `.btn-tv-link` opens the 9-color quick-picker popover.
    - `return_focus` (bool, default `true`): Restores foreground focus back to NewsAlerts right after TradingView commits the symbol.
    - `include_exchange` (bool, default `false`): Sends `EXCHANGE:SYMBOL` (e.g., `NASDAQ:NVDA`) instead of bare symbol (`NVDA`).
    - `slots` (dict keyed by valid color IDs): Each bound slot stores whitelisted `hwnd` (`0..0xFFFFFFFFFFFFFFFF`), `layout` (max 120 chars), `title_hint` (max 160 chars), `monitor` (`1..16`), and `tab` (`0` = Active tab, `1..9` = `Ctrl+1..9` / `Cmd+1..9`).
  - **MCP-Ready Service & Safety (`app/tv_link.py:TVLinkService`)**: Zero `webview`/`bottle` imports; validates symbols against `^[A-Z0-9][A-Z0-9.\-]{0,15}(?::[A-Z0-9][A-Z0-9.\-]{0,15})?$` (`len <= 24`); serializes dispatches under a lock; resolves targets via live `HWND` (Windows/Linux X11) → layout name → `title_hint` → unique monitor fallback (on macOS, layout/title precedes volatile z-order window index).
  - **Platform Support**:
    - **Windows x64 (Live-Verified)**: Private `ctypes.WinDLL("user32"/"kernel32")` handles (fixed-width fields, isolated from `app/power.py`), verifies `tradingview.exe` via `QueryFullProcessImageNameW`, checks `GetForegroundWindow() == target_hwnd` before every `SendInput` step, uses `KEYEVENTF_UNICODE` so Latin symbols work under non-English keyboard layouts, and requires zero TradingView debug flags or MSIX workarounds.
    - **macOS arm64 (Built-In / Experimental)**: Uses `osascript` (`System Events`, `on run argv`, `NSAppleEventsUsageDescription` in `NewsAlerts.spec`) requiring macOS Accessibility permission.
    - **Linux X11 (Built-In / Experimental)**: Uses `wmctrl` + `xdotool` (safe arg lists, `DISPLAY` required); cleanly degrades with an explicit message on Wayland (`XDG_SESSION_TYPE=wayland`) or when tools are absent.

## 11. Architecture
```
VERSION            – Single Source of Truth (SemVer 2.0.0)
run_app.py         – PyInstaller entry wrapper launching app.main
app/
  main.py          – starts pywebview windows (min_size 640×520), wires API, PowerManager & workers
  server.py        – local Bottle WSGI server (ThreadingWSGIServer), static assets & CSRF-guarded /api/* routes
  api.py           – thread-safe Bus event journal & Api service facade backing /api/*
  config.py        – cross-platform APP_DIR resolution, atomic config.json load/save, DEFAULT_CONFIG & keys.toml lookup
  version.py       – reads root VERSION dynamically (source + PyInstaller _MEIPASS), SemVer parser
  sessions.py      – ET clock, session detection (Pre/Regular/Post), TradingView field mapping
  tv_client.py     – thread-local requests.Session scanner, auth status, news & cloud watchlist client
  screener.py      – multi-tab screen poller, query builder, diff/new-symbol detection, stale-tab pruning, PriorityQueue NewsPrefetcher
  tape.py          – tape universe poller, silent startup seeding, rolling history, strategy engine, debounced disk persistence, telegram push
  news.py          – NewsProvider interface, TradingViewNews, AlpacaNews, opt-in FinnhubNews, CombinedNews, bounded LRU cache, safe AST→HTML
  bamsec.py        – BamSEC SEC EDGAR filings scraper, category parser (incl. amended 3/A, 4/A, 5/A Ownership), local 8-K/6-K offering detector & bounded LRU TTL cache
  earnings.py      – Pure-Python MCP-ready zero-key Earnings service: TV schedule/forecasts, Wire flash parser, SEC EDGAR 8-K Item 2.02 / 6-K + EX-99.1, composable Finnhub overlay & recency_hours window state machine
  finnhub.py       – Pure-Python MCP-ready opt-in Finnhub BYOK client: X-Finnhub-Token header auth, 60/min pacing, consensus earnings + 4Q surprises & company news
  alphai.py        – Pure-Python MCP-ready opt-in AlphAI service: SEC 8-K offering overlay, Form 4 Insider Trading Tracker (BamSEC 1-to-many overlay + Stock Info 200/page history with news_uid score join), AI-Scored News, News-Activity Radar & Filing-Read Earnings, tier auto-calibration & shared 429/UTC quota persistence
  profile.py       – StockProfileService: exchange listing, country/foreign-origin & ISIN jurisdiction, company profile & bounded LRU cache
  borrow.py        – short borrow locate service (Alpaca paper/live auto-routing + heuristic fallback)
  telegram.py      – async Telegram Bot API worker with queue lock checks, HTML escaping & 429 retry_after backoff
  sounds.py        – cross-platform sound discovery, volume scaling, throttled async playback
  power.py         – cross-platform keep-awake manager (prevent lock, sleep, monitors off) on a dedicated thread
  tv_link.py       – pure-Python MCP-ready TradingView Desktop 9-color workspace linker (Win32 private WinDLL SendInput / macOS osascript / Linux X11 wmctrl+xdotool)
  updates.py       – offline bundled What's New release-notes renderer & cached GitHub Releases update checker
web/
  index.html, tape.html
  css/app.css
  js/util.js, app.js, screener.js, news.js, tape.js, settings.js
scripts/
  verify-packages.py     – deterministic Package Verification Gate (PE/ELF/Mach-O headers, size, secret scan)
  sync_wiki.py           – GitHub Wiki synchronization & _Footer.md VERSION lockstep
  make_social_preview.py – deterministic hero pitch brochure generator (social_preview.png, hero.jpg)
  package_macos_dmg.sh   – macOS .app / DMG packager reading VERSION dynamically
  update_homebrew.py     – deterministic generator for Formula/newsalerts.rb & Casks/newsalerts.rb
  verify_homebrew_pr.py  – strict cryptographic & diff-scope verifier for chore/homebrew-vX.Y.Z auto-merge PRs
  verify_metrics_pr.py   – strict DOWNLOAD_ANALYTICS marker-only verifier for chore/readme-download-metrics auto-merge PRs
  automerge_pr.py        – retry-capable auto-merge helper (BEHIND branch update + CLEAN direct-merge fallback)
  worktree.ps1 / .sh     – isolated git worktree automation
Formula/newsalerts.rb    – same-repo Homebrew Formula (macOS arm64 & Linux x64/arm64, Apache-2.0)
Casks/newsalerts.rb      – same-repo Homebrew Cask (macOS arm64 standalone NewsAlerts.app DMG)
_config.yml              – root GitHub Pages Jekyll config (defaults: layout=default, excludes non-site code dirs)
_layouts/default.html    – dark-glass GitHub Wiki–style page shell (sticky header, 2-column content + sidebar, footer)
_includes/
  sidebar.html           – persistent Wiki-style right sidebar (Overview, Download Hub, Feature Roadmap, Community Polls, docs/ & docs/wiki/ guides)
  footer.html            – Wiki-parity institutional footer
  styles.html            – dark-glass institutional CSS & responsive mobile <details> navigation (< 980px)
docs/download.md         – GitHub Pages Download Hub (permalink: /download/, live latest-release resolver + static fallbacks)
docs/ROADMAP.md          – GitHub Pages Feature Roadmap SSOT (permalink: /roadmap/, unshipped tracks + Shipped Features)
docs/POLLS.md            – GitHub Pages Community Polls index (permalink: /polls/, active/closed GitHub Discussions polls & disclosures)
```
- Background workers (`ScreenerWorker`, `TapeWorker`, `NewsPrefetcher`, `TelegramService`, `PowerManager`) run as daemon threads and publish updates into `Bus` (`app/api.py`), which both the main window and pop-out tape window poll via `GET /api/events?after=<id>` (`350ms` interval) — eliminating COM/WebView cross-thread deadlocks.
- Frontend modules invoke backend actions over localhost HTTP via the shared `_api` client in `web/js/util.js` (`fetch("/api/...")`), protected by `guard_local_csrf` in `app/server.py`.

## 12. Dual Distribution Architecture, GitHub Pages Site & Release Packaging
NewsAlerts v2.9.0 introduces a **Dual Distribution Model** supporting both zero-install portable execution and high-performance per-user installation with near-instant startup, paired with the root-deployed **GitHub Pages Wiki-Style Documentation & Download Site** (`https://mlgitdev.github.io/NewsAlerts/`). PyInstaller bundles `web/`, `VERSION`, and `docs/releases/` (`NewsAlerts.spec`) so frozen binaries render What's New release notes offline.

### 12.0 Root-Deployed GitHub Pages Wiki-Style Site & Download Hub
- **Zero-Plugin Folder-Based Jekyll Architecture**: GitHub Pages builds directly from `main` (`/`) using standard Jekyll conventions with no custom plugins or extra CI workflows:
  - `_config.yml`: Sets `baseurl: /NewsAlerts`, Kramdown GFM rendering, `defaults` (`layout: default` applied to all rendered Markdown files), and `exclude` rules for Python/test/script/agent directories while keeping `assets/` and `docs/img/` published.
  - `_layouts/default.html` + `_includes/` (`sidebar.html`, `footer.html`, `styles.html`): Wraps `README.md`, `docs/download.md`, `docs/ROADMAP.md`, `docs/POLLS.md`, `docs/*.md`, `docs/releases/*.md`, and `docs/wiki/*.md` in NewsAlerts' dark-glass institutional theme (`#080c14` / `#22c993`) with a sticky top header (`Home`, `Wiki Guides`, `Spec`, `Releases`, `Roadmap`, `Polls`, `⬇️ Download` CTA), a persistent right-hand Wiki-style navigation sidebar (`272px` on desktop, zero-JS collapsible `<details>` menu under `980px`) with automatic active-route highlighting, and a Wiki-parity footer.
  - **Official Download Hub (`docs/download.md`, `permalink: /download/`)**: Served at `https://mlgitdev.github.io/NewsAlerts/download/` and linked from `README.md`, `docs/wiki/Home.md`, `#update-modal`, and **Settings → About**, providing OS-grouped Windows x64 (`Setup.exe` + Portable ZIP), macOS arm64 (`.dmg` + `.tar.gz`), and Linux x64 (`.tar.gz`) downloads with progressive-enhancement GitHub Releases resolution and static fallback URLs.
  - **Link & Contract Integrity (`tests/test_pages_layout.py`)**: Verifies `_config.yml` defaults/excludes, layout include wiring, and that every internal link in `_includes/sidebar.html` resolves to a real Markdown page in the repository.

### 12.1 Distribution Formats

| Format | Target Path | File Size | Cold Launch | Warm Launch | Best For |
|:---|:---|:---|:---|:---|:---|
| **Portable Executable** | Standalone `NewsAlerts.exe` | ~15.0 MB | ~1.8s – 2.4s | ~1.1s | Drop-in usage, USB drives, quick testing |
| **Unpacked App Directory** | `dist\NewsAlerts-App\` | ~29.6 MB | ~0.3s – 0.4s | **< 0.2s** | Active daily momentum trading, instant startup |
| **Windows Setup Installer** | `NewsAlerts-Setup-vX.Y.Z.exe` | ~13.5 MB | N/A (Installs App) | **< 0.2s** | Institutional desktop setup with shortcuts |

### 12.2 Performance Architecture & The Antivirus Tax
- **Portable Standalone (`--onefile`) Mechanism**:
  PyInstaller's bootloader extracts ~48 MB of loose runtime files (`python311.dll`, `.pyd` C-extensions, Win32/.NET assemblies, `web/` assets) into `%LOCALAPPDATA%\Temp\_MEIxxxxxx` on every launch. On Windows, writing new executable binaries into `%TEMP%` triggers real-time Windows Defender heuristic scans, adding 1.5–2.5 seconds of latency before the terminal window paints.
- **Unpacked Application Directory (`--onedir`) Mechanism**:
  Files reside permanently on disk in `_internal\`. Zero decompression occurs, Windows Defender already validated the files during install/download, and Windows OS File System Page Cache (`SysMain`) memory-maps the DLLs directly. Terminal startup drops to **sub-300ms**.

### 12.3 Windows Installation Standard (`%LOCALAPPDATA%\Programs\NewsAlerts`)
- **No Administrator / UAC Elevation**:
  Installs to `%LOCALAPPDATA%\Programs\NewsAlerts` (the modern per-user standard adopted by TradingView Desktop, VS Code, Discord, and Slack). Traders can install and update without requiring corporate IT or administrator credentials.
- **System Integration**:
  - Start Menu shortcut registered in `{autoprograms}\NewsAlerts`.
  - Optional Desktop shortcut (`{autodesktop}\NewsAlerts.lnk`).
  - Native uninstaller entry in Windows *Settings &rarr; Installed Apps*.
- **Data Isolation**:
  User configuration (`config.json`), rolling tape logs (`tape_history.json`), and WebView2 local caches remain isolated in `%APPDATA%\NewsAlerts\` and are preserved across software updates.

### 12.4 Inno Setup Packaging, Publisher Branding & Release Provenance (`installer\NewsAlerts.iss`, `.github/workflows/release.yml`)
- Ultra-compressed LZMA2 solid archive compiling `dist\NewsAlerts-App` into a standalone setup wizard (`NewsAlerts-Setup-vX.Y.Z.exe`) with `MyAppPublisher` set to **`The Forging Company`**.
- Automated parameter injection (`/DMyAppVersion=X.Y.Z`) governed by the root `VERSION` Single Source of Truth (SSOT).
- Fully supported in GitHub Actions CI/CD runners (`windows-latest`) via Chocolatey (`choco install innosetup --no-progress`).
- **Open-Source License & Code Signing Policy (`LICENSE`, `docs/CODE_SIGNING_POLICY.md`)**: Distributed under **Apache License 2.0** by **The Forging Company** (*Software built to endure*), with transparent flat-vector brand assets (`assets/the_forging_company_mark.png`, `assets/the_forging_company_logo.png`, mirrored under `web/img/`), public SignPath Foundation governance roles (`Authors` / `Reviewers` / `Approvers`), zero-telemetry Privacy Policy, GitHub Pages/Wiki footer branding, and **Settings → About** Publisher/License/Code Signing Policy links + studio lockup footer.
- **Release Checksums & Build Provenance**: `verify-and-publish` generates `SHA256SUMS.txt` over all release archives/executables (`*.exe`, `*.zip`, `*.dmg`, `*.tar.gz`) and publishes Sigstore-backed GitHub Artifact Attestations (`actions/attest-build-provenance@v2` with `id-token: write` & `attestations: write`) verifiable via `gh attestation verify <file> --owner mlgitdev`.

### 12.5 macOS Native Application Bundle, DMG Installer & Same-Repo Homebrew Distribution
- **Standalone PyInstaller macOS Application Bundle (`dist/NewsAlerts.app`)**:
  - Compiled on `macos-latest` in CI and release workflows via `pyinstaller NewsAlerts.spec --clean --noconfirm` (guarding Windows-only `pythonnet`/`winforms`/`edgechromium` imports behind `sys.platform == "win32"` and including `webview.platforms.cocoa` on macOS).
  - Embeds Python 3.11, `pywebview`, native Apple Silicon architecture, Apple standard `.icns` icon (`assets/icon.icns`), `VERSION`, `web/`, `docs/releases/`, and `Contents/Info.plist` — requiring zero local Python setup.
- **Apple Disk Image (`NewsAlerts-macOS-arm64.dmg`)**:
  - Packaged by `scripts/package_macos_dmg.sh` via `hdiutil create` using `dist/NewsAlerts.app`, providing drag-and-drop `/Applications` installation.
- **Same-Repo Homebrew Tap (`Formula/newsalerts.rb` & `Casks/newsalerts.rb`)**:
  - Hosted directly inside `mlgitdev/NewsAlerts` (excluded from GitHub Pages in `_config.yml`):
    - `brew tap mlgitdev/newsalerts https://github.com/mlgitdev/NewsAlerts`
    - **macOS Cask**: `brew install --cask mlgitdev/newsalerts/newsalerts` (installs standalone `NewsAlerts.app` from `NewsAlerts-macOS-arm64.dmg` with `livecheck`, `xattr -dr com.apple.quarantine` / MDM fallback `caveats`, and `zap` cleanup).
    - **Cross-Platform Formula (macOS `arm64` & Linux `x64`/`arm64`)**: `brew install --formula mlgitdev/newsalerts/newsalerts` (scopes `depends_on "python@3.11"` to `on_macos` for signed Homebrew Python on corporate/MDM Macs; on `on_linux`, builds `libexec/.venv` with OS `/usr/bin/python3 -m venv --system-site-packages` so distro-packaged `gi` / WebKit2GTK C-extensions match the exact system Python ABI across `x86_64` & `arm64`/`aarch64`, installs `NewsAlerts.desktop` with absolute `Exec=#{opt_bin}/newsalerts` & `Icon=#{opt_pkgshare}/newsalerts.png` in `pkgshare` & `share/applications`, and prints multi-distro prerequisites plus a 1-line application menu install command in `caveats`).
  - **Automated Release Sync & Strictly Scoped Bot Auto-Merge**: After publishing a GitHub Release, `.github/workflows/release.yml` runs `scripts/update_homebrew.py` against `dist-release/`, pushes branch `chore/homebrew-vX.Y.Z`, and opens a template-compliant Pull Request using `${{ secrets.HOMEBREW_BOT_TOKEN }}`. Only two strictly allowlisted bot workflows may auto-merge: (1) `.github/workflows/homebrew-automerge.yml`, which verifies via `scripts/verify_homebrew_pr.py` that the PR is non-fork, targets `main`, touches **only** `Formula/newsalerts.rb` & `Casks/newsalerts.rb`, matches `main`'s `VERSION`, matches the live published release's `SHA256SUMS.txt` + GitHub API digests byte-for-byte, and passes `ruby -c`; and (2) `.github/workflows/metrics-automerge.yml`, which verifies via `scripts/verify_metrics_pr.py` that a non-fork `chore/readme-download-metrics` PR targeting `main` modifies **only** `README.md` strictly between `<!-- DOWNLOAD_ANALYTICS:START -->` and `<!-- DOWNLOAD_ANALYTICS:END -->`. Both invoke `scripts/automerge_pr.py` (`--auto --squash --delete-branch` with retries, `BEHIND` branch update, and direct-merge fallback when required checks are already `CLEAN`).
  - **Upstream `formulae.brew.sh` / `Homebrew/homebrew-cask` Readiness (Parked)**: Both files adhere to Homebrew DSL (`license "Apache-2.0"`, `livecheck`, `sha256`, `test do`, `zap`), but upstream submission is parked until the repo meets Homebrew's self-submission notability threshold (`≥ 225 stars`, `≥ 90 forks`, or `≥ 90 watchers` — self-submitted repos with `<90 forks, <90 watchers and <225 stars` are rejected) plus macOS notarization for Cask. Once unparked, always follow [Homebrew/homebrew-cask CONTRIBUTING.md#adding-a-cask](https://github.com/Homebrew/homebrew-cask/blob/HEAD/CONTRIBUTING.md#adding-a-cask) and verify live conventions at [Homebrew/homebrew-cask/pulls](https://github.com/Homebrew/homebrew-cask/pulls).

### 12.6 Linux Desktop & Launcher Integration (`x64` & `arm64`, including Fedora ARM / Arch ARM / BredOS)
- `install.sh`, `run.sh`, and `Makefile` (`env` / `env-linux`) create `.venv` with `--system-site-packages` on Linux so distro-packaged `python3-gi` / `python3-gobject` / `python-gobject` WebKit2GTK bindings work out of the box across Ubuntu/Debian/Mint, Fedora (`webkit2gtk4.1`), CentOS Stream/RHEL/Rocky/Alma 9 (`webkit2gtk3`), Arch Linux / Arch ARM / **BredOS (`aarch64`)**, and openSUSE (`zypper`).
- `install.sh` and `run.sh` filter out build-only `pyinstaller` when installing runtime dependencies, avoiding unnecessary ARM64 bootloader compilation, and detect `pacman`/`dnf`/`zypper`/`apt` to show matching WebKit2GTK prerequisites.
- `install.sh` provisions `~/.local/share/applications/NewsAlerts.desktop` with **absolute** `Exec=$BIN_DIR/newsalerts` and `Icon=$ICON_DIR/newsalerts.png` paths (ensuring KDE/GNOME menu launch succeeds even when `~/.local/bin` is not in `$PATH`), refreshes `update-desktop-database` when available, and checks `$PATH` at completion to suggest the shell-specific export command (`~/.zshrc`, `~/.bashrc`, `fish_add_path`, or `~/.profile`).
- `app/main.py` (`format_linux_webview_hint`) catches `webview.errors.WebViewException` on Linux and prints a concise distro-matched WebKit2GTK install command (plus the Wayland `WEBKIT_DISABLE_DMABUF_RENDERER=1` tip) instead of an opaque traceback.

### 12.7 Build & Automation Tasks

| Tool | Command | Description |
|:---|:---|:---|
| **PowerShell** | `.\build.ps1 -Task env` | Prepares local Python virtual environment (`.venv`) and installs `requirements.txt` |
| | `.\build.ps1 -Task build` | Compiles both portable `.exe` and unpacked app directory in a single 25s pass |
| | `.\build.ps1 -Task run` | Launches standalone portable `dist\NewsAlerts.exe` |
| | `.\build.ps1 -Task run-app` | Launches unpacked app `dist\NewsAlerts-App\NewsAlerts.exe` |
| | `.\build.ps1 -Task install-local` | Installs app to `%LOCALAPPDATA%\Programs\NewsAlerts` and creates shortcuts |
| | `.\build.ps1 -Task installer` | Compiles Inno Setup installer `dist\NewsAlerts-Setup-vX.Y.Z.exe` |
| | `.\build.ps1 -Task verify-packages` | Validates package integrity, PE magic headers, and absence of secrets |
| **Makefile** | `make env` | Universal environment setup: auto-detects OS and prepares virtualenv & dependencies |
| | `make env-win` / `linux` / `mac` | Explicit OS-specific virtualenv preparation |
| | `make build` | Compiles standalone binary / distribution package (after `make env`) |
| | `make run` / `make run-app` | Launches portable or unpacked application |
| | `make install-local` | Performs local user directory installation |
| | `make installer` | Compiles Inno Setup installer (Windows) |
| | `make test` | Runs unit test suite (`tests/test_*.py`) |
| | `make verify` | Runs Deterministic Package Verification Gate |
| | `make check` | Audits staged files for credential or secret leaks |


## 13. Non-goals (v1)
Order entry, embedded interactive candlestick charts, historical backtests, non-US exchanges (OTC/foreign exchanges outside AMEX/NASDAQ/NYSE), Docker packaging for end-user execution.

## 14. Future & Feature Roadmap
- **Feature Roadmap SSOT**: [`docs/ROADMAP.md`](ROADMAP.md) (published live at [https://mlgitdev.github.io/NewsAlerts/roadmap](https://mlgitdev.github.io/NewsAlerts/roadmap)) tracks all planned, in-progress, and parked **features and enhancements** (bug fixes stay out of the roadmap), including SEC 8-K/6-K & opt-in AlphAI catalyst integrations, the opt-out Agentic AI Sidebar, the **MCP-Ready Service Contract** powering both **Phase 1 In-App NewsAlerts MCP Server** and **Phase 2 Headless / Standalone MCP Server Mode (`newsalerts --mcp`)**, External MCP Client & Skills ecosystem, scrollable Left-Nav + JSON Settings View, SignPath code signing, upstream Homebrew readiness, official Benzinga API provider, native OS toast notifications, mini chart on symbol click, and per-symbol trade notes.


