# NewsAlerts — Momentum Screener, Tape & News Terminal

<p align="center">
  <img src="assets/social_preview.png" alt="NewsAlerts Institutional Trading Terminal Banner" width="100%" style="border-radius:12px; border:1px solid #2a3347; box-shadow:0 12px 36px rgba(0,0,0,0.55);" />
</p>

<p align="center">
  <img src="assets/app_icon_transparent.png" alt="NewsAlerts Logo" width="76" height="76" style="vertical-align:middle;" />
  <span style="display:inline-block; vertical-align:middle; margin:0 16px; color:#334155; font-size:28px; font-weight:200;">|</span>
  <a href="https://app.theforgingcompany.lekars.com/" style="text-decoration:none;" title="The Forging Company — Software built to endure">
    <img src="assets/the_forging_company_logo.png" alt="The Forging Company — Software built to endure" height="48" style="vertical-align:middle;" />
  </a>
  <br><br>
  <b>Institutional-grade, real-time US small-cap momentum screener, high-of-day tape, and news intelligence terminal.</b>
  <br>
  <sub>Published by <b>The Forging Company</b> — <em>Software built to endure</em> · Open Source under <b>Apache License 2.0</b></sub>
</p>

<p align="center">
  <a href="https://github.com/mlgitdev/NewsAlerts/actions/workflows/ci.yml"><img src="https://github.com/mlgitdev/NewsAlerts/actions/workflows/ci.yml/badge.svg" alt="CI Status" /></a>
  <a href="https://github.com/mlgitdev/NewsAlerts/actions/workflows/secret-scan.yml"><img src="https://github.com/mlgitdev/NewsAlerts/actions/workflows/secret-scan.yml/badge.svg" alt="Secret Scanning" /></a>
  <a href="https://mlgitdev.github.io/NewsAlerts/download"><img src="https://img.shields.io/badge/Download-Hub%20(Win%20%7C%20macOS%20%7C%20Linux)-22c993?logo=githubpages" alt="Download NewsAlerts" /></a>
  <a href="https://mlgitdev.github.io/NewsAlerts/roadmap"><img src="https://img.shields.io/badge/Feature-Roadmap-6366f1?logo=githubpages" alt="NewsAlerts Feature Roadmap" /></a>
  <a href="https://mlgitdev.github.io/NewsAlerts/polls"><img src="https://img.shields.io/badge/Community-Polls-f59e0b?logo=github" alt="NewsAlerts Community Polls" /></a>
  <a href="https://github.com/mlgitdev/NewsAlerts/releases"><img src="https://img.shields.io/github/v/release/mlgitdev/NewsAlerts?color=10b981&label=SemVer%20Release&logo=semver" alt="Latest SemVer Release" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache%202.0-22c993" alt="Apache License 2.0" /></a>
  <a href="https://github.com/mlgitdev/NewsAlerts/wiki"><img src="https://img.shields.io/badge/GitHub-Wiki%20Docs-blue?logo=gitbook" alt="GitHub Wiki Documentation" /></a>
  <img src="https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64%20%7C%20Linux-blue" alt="Supported Platforms" />
  <img src="https://img.shields.io/badge/Package%20Gate-Verified-purple" alt="Package Verification Gate" />
</p>

---

## ⬇️ Download NewsAlerts

> **Official Multi-OS Download Hub:** **[https://mlgitdev.github.io/NewsAlerts/download](https://mlgitdev.github.io/NewsAlerts/download)**  
> Always up to date with the latest verified binaries for **Windows x64** (Instant-Launch Installer & Portable ZIP), **macOS arm64** (`.dmg` & `.tar.gz`), and **Linux x64** (`.tar.gz`).

- 🌐 **[Open the NewsAlerts Download Hub ↗](https://mlgitdev.github.io/NewsAlerts/download)** *(Recommended — auto-resolves latest installer & portable links)*
- 📦 **[Browse All GitHub Releases & Release Notes ↗](https://github.com/mlgitdev/NewsAlerts/releases)**

> ⭐ **Using or enjoying NewsAlerts?** A quick [**Star on GitHub**](https://github.com/mlgitdev/NewsAlerts) helps other traders discover the project and brings us closer to community milestones like official Homebrew inclusion and Windows code signing — thank you!

### 📊 Download Analytics

<!-- DOWNLOAD_ANALYTICS:START -->

| Metric | Lifetime Total | Recent / Change |
|---|---:|---:|
| **Release Asset Downloads** | **311** | +42 vs prior snapshot |
| **Binary & Installer Downloads** *(excl. `.md`)* | **269** | +37 vs prior snapshot |
| Published Releases | 46 | SemVer multi-OS bundles |
| Stars / Forks | 6 / 0 | Live GitHub repo count |
| Cumulative Page Views *(since 2026-11-30, 25d)* | 116 | 14d: 85 (59 unique) |
| Cumulative Git Clones *(since 2026-11-30, 25d)* | 2,447 | 14d: 1,906 (499 unique) |

<details>
<summary>📦 Breakdown by Platform & Asset Type</summary>

<table>
  <thead>
    <tr><th align="left">Asset Category</th><th align="right">Cumulative Downloads</th></tr>
  </thead>
  <tbody>
    <tr><td>Windows Setup (.exe)</td><td align="right">54</td></tr>
    <tr><td>Windows Portable (.zip)</td><td align="right">52</td></tr>
    <tr><td>macOS Installer (.dmg)</td><td align="right">36</td></tr>
    <tr><td>macOS Archive (.tar.gz)</td><td align="right">49</td></tr>
    <tr><td>Linux Archive (.tar.gz)</td><td align="right">55</td></tr>
    <tr><td>Release Notes (.md)</td><td align="right">42</td></tr>
    <tr><td>Other Assets</td><td align="right">23</td></tr>
  </tbody>
</table>

</details>

<sub>Snapshot updated: `2026-12-26` (UTC) · Full daily CSV time-series & per-release history on the [`metrics` branch](https://github.com/mlgitdev/NewsAlerts/tree/metrics). GitHub does not count `Code > Download ZIP` or auto-generated source archives.</sub>

<!-- DOWNLOAD_ANALYTICS:END -->

---

## 🎯 The Problem & Why NewsAlerts

Active momentum day trading requires spotting low-float runners the split second volume arrives. Existing platforms make this harder than it should be:

- **Interactive Brokers (TWS & IBKR Desktop)**: Notoriously bloated, complex, and cumbersome to configure for fast intraday momentum screening.
- **TradingView**: While offering powerful charts, its news feeds often lag anywhere from several to 15 minutes behind the tape—rendering headlines completely stale and useless for active intraday decision making—and it completely lacks native inbound audio bells and immediate alert dispatching when tickers enter criteria.

**NewsAlerts bridges this gap with a focused, zero-bloat institutional trading terminal designed for pure execution speed:**

- ✨ **iOS Frosted Glass Theme (Default in v3.0.0) & Hover Intensity Popover**: Modern institutional frosted dark-glass interface with unified rounded panes, capsules, and circular icons, a compact topbar percentage trigger (`💧 70%`) that pops up a `0%`–`100%` Glass Intensity bar on hover/scroll/click (with strict non-transparent readability floor), and instant 1-click switching back to classic **Standard** dark mode.
- ⚡ **Zero-Latency Inbound Alerts & Dual Topbar Toggles**: Instant audio chimes (with interactive volume control & dedicated in-app audio bell) alongside independent Telegram push notifications with a dedicated 1-click topbar toggle (Telegram paper plane + bell) to silence mobile phone alerts when operating directly at your desk.
- 🌊 **Full-Height Intelligence Rail & Screener-Width Running Momentum Tape (`v3.14.0`)**: 2-column institutional workspace where the right News/Intelligence rail (Wire News, Stock Info + Split View, Earnings, BamSEC, AI News, Radar, Form 4 Insiders) runs full top-to-bottom height while Warrior-Trading style High of Day (HOD) and Squeeze Breakout prints dock cleanly beneath the Screener at matching width with 4-day local disk persistence, pop-out expansion (`web/tape.html`), and an automatic bottom-centered **`↑ Back to Top`** pill alongside `New Events ↑`.
- 🎯 **Interactive Strategy Builder & Tape Quick-Filter**: Construct customized momentum rules (`+ Add Strategy`) with trigger selectors, float ranges, and surge velocities in Settings, with instant one-click toggles right from the tape header (`Strategies 11/13`).
- 📋 **TradingView Cloud Watchlist Sync (`+`) & 9-Color Workspace Linking (`v3.15.0`)**: Real-time cloud watchlist selector bar paired with 1-click `+` quick-add buttons AND a **TradingView 9-Color Workspace Link dot** right next to `+` across Screener, Tape (docked & pop-out), News header, and Radar. Supports all 9 TradingView Desktop Tab Linking colors (`Red`, `Green`, `Blue`, `Yellow`, `Orange`, `Cyan`, `Purple`, `Pink`, `Violet`) with zero debug flags — bind each color to any open TradingView window (+ optional `Tab 1–9`), left-click to switch your active color workspace & cascade across all linked charts and broker panels (with automatic focus return), or right-click to pick any of the 9 colors on the fly *(live-verified on Windows x64; macOS & Linux X11 built-in)*.
- 📰 **Zero-Lag Catalyst Confirmation (Beat the 15-Min Delay)**: Unlike retail charting platforms where news lags by 5 to 15 minutes, NewsAlerts pulls fresh headlines the second they cross the wire (Benzinga, GlobeNewswire, PR Newswire), enabling immediate verification of whether a runner is moving on real PR or sym-play noise.
- 📊 **Zero-Key Earnings Pane + Optional Finnhub & AlphAI BYOK Enrichments (`v3.12.0`)**: Dedicated `📊 Earnings` sub-tab out of the box (TradingView schedule/forecasts + sub-minute Wire earnings flashes + SEC EDGAR `8-K Item 2.02` / `6-K` & `EX-99.1` press releases, zero API keys required), plus optional disabled-by-default **[Finnhub](https://finnhub.io/docs/api)** (consensus actuals, 4-quarter surprises & optional Finnhub Company News merged into Wire via `[finnhub]` in `keys.toml`) and **AlphAI Filing-Read Earnings** (UID-matched `8-K`/`6-K` verdicts, guidance comparisons & verified-from-filing badges).
- 📑 **BamSEC Real-Time SEC Filings & Dilution Radar**: Directly integrated EDGAR intelligence surfacing critical SEC filings the moment they drop. Spot shelf registrations (`F-3`, `S-3`), toxic dilution offerings (`424B`), `8-K`/`6-K` placements, and insider stakes (`Form 4`) before entering a runner. Features dual drawer and sub-tab modes with 1-click external BamSEC hub launching.
- <a href="https://alphai.io/developers"><img src="assets/alphai/alphai-logo-white.png" alt="AlphAI" height="16" style="vertical-align:middle;" /></a> **[AlphAI](https://alphai.io/developers) (Optional 8-K Offerings, Form 4 Insiders, AI-Scored News, Radar & Filing-Read Earnings)**: Opt-in BYOK suite sharing one `keys.toml` key and Free/Basic/Pro quota guard: SEC Form 8-K offering checks, **SEC Form 4 Insider Trading Tracker (`v3.13.0`)** (1-to-many accession-grouped `P`/`S`/`D` badges in BamSEC Ownership + 200/page Stock Info insider history with joined relevance scores), **`AI News`** (`1–10` relevance scoring + per-ticker impact summaries with zero-quota local `7+`/`8+`/`9+` filters), **News-Activity Radar** (`news_z`, tone, driving headlines), and **Filing-Read Earnings** (`verdict`, `vs_prior_guidance`, `numbers_verified_from_document`).
- 🔍 **Custom US Equity Search & Watchlist Chips**: Inspect real-time quotes, float, borrow locates, and Benzinga headlines for any US equity ticker on demand, pinned as interactive quick-access chips.
- 💾 **Configuration Backup & Strategy Sync**: Full disaster recovery export/import (`.json`) for screeners, sound configs, and strategies, with independent strategy preset sharing and safe factory reset.
- 📈 **One-Click TradingView Chart Launching**: Dedicated chart icon button docked directly in the news headline banner header (`#news-chart`). Clicking it instantly opens the live interactive TradingView chart for the active ticker in your default browser—eliminating manual symbol typing during high-velocity breakouts.
- 🩳 **Real-Time Borrow Locates**: Live `HTB` (Hard to Borrow), `ETB` (Easy to Borrow), and `NO BORROW` badges right on the tape and screener to identify short squeeze potential instantly.
- 📑 **Multi-Tab Screener Management (`+`, `⧉`, `×`)**: Spin up multiple concurrent scan presets directly from the topbar—add fresh tabs (`+`), duplicate any tab inline (`⧉`), rename via double-click, and close tabs directly with the right-side `×` button (no right-click required, with last-tab protection).
- 🔋 **Power & Keep-Awake Controls**: Prevent system sleep, screen locking, and monitors turning off in **Settings -> General**, paired with a 1-click **Prevent Screen Lock** toggle icon right in the topbar so active trading desks stay awake uninterrupted across Windows, macOS, and Linux.
- ↔️ **Responsive Scrollable Topbar**: Dock NewsAlerts side-by-side with broker or charting windows down to `640×520`; when the topbar overflows, crisp left (`‹`) and right (`›`) scroll arrow buttons automatically appear on both edges of the screen alongside smooth horizontal mouse-wheel scrolling.
- 🪶 **Dual Distribution & Sub-300ms Instant Startup**: Native Edge WebView2 execution with both a standalone portable binary (`dist/NewsAlerts.exe`) and a pre-extracted application installer targeting `%LOCALAPPDATA%\Programs\NewsAlerts` delivering sub-300ms instant terminal launch with zero Electron/Node.js overhead.


---

## 🖥️ Terminal Features Showcase

<p align="center">
  <a href="docs/img/terminal.png">
    <img src="docs/img/terminal.png" alt="NewsAlerts Real-Time Momentum Terminal" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Live institutional terminal capture (v3.15.0 — 2-Column Full-Height Intelligence Rail, TradingView 9-Color Workspace Linking &amp; iOS Frosted Glass Theme): Rounded frosted glass surfaces &amp; circular icon buttons, compact topbar <code>💧 80%</code> glass hover slider &amp; 9-color TradingView workspace link pill, multi-tab real-time screener (<code>+</code> / <code>⧉</code> / <code>×</code>) with live <code>🔥</code> fresh-news flames, <code>+</code> watchlist add &amp; colored workspace-link dots above a matching Screener-width Running Momentum Tape, paired with a full-height right intelligence rail hosting resizable <b>Wire News + Stock Info Split View</b> (<code>◫ Split</code>) with Company Origin &amp; Form 4 Insider History, zero-key <b>📊 Earnings</b> sub-tab, BamSEC SEC filings &amp; Form 4 overlay, opt-in <b>AI News</b> &amp; <b>AlphAI Radar</b> sub-tabs, TradingView cloud watchlist sync, 1-click Prevent Screen Lock toggle, and interactive 🚫 Banned filter.</em></small>
</p>

<table width="100%">
  <thead>
    <tr>
      <th width="32%" align="left">Terminal Capability &amp; Strategic Edge</th>
      <th width="68%" align="center">Live Institutional Interface Capture (Native Resolution)</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td width="32%" valign="top">
        <h3>🎨 TradingView Desktop 9-Color Workspace Linking (v3.15)</h3>
        <p><b>1-click symbol sync into any TradingView Tab Linking color group — zero debug flags</b></p>
        <ul>
          <li><b>All 9 Exact TradingView Colors</b>: <code>Red</code>, <code>Green</code>, <code>Blue</code>, <code>Yellow</code>, <code>Orange</code>, <code>Cyan</code>, <code>Purple</code>, <code>Pink</code>, and <code>Violet</code> right next to <code>+</code> across Screener, Running Tape (docked &amp; pop-out), News header, and AlphAI Radar.</li>
          <li><b>Left-Click &amp; Right-Click Flow</b>: Left-click switches your active color workspace (and returns focus to NewsAlerts); right-click opens all 9 colors to dispatch on the fly.</li>
          <li><b>Multi-Window &amp; Multi-Tab Aware</b>: Live topbar <code>↻ Scan</code> detects open TradingView windows by monitor + layout name (e.g., <code>/ Daytrading</code>) plus optional <code>Tab 1–9</code> (<code>Ctrl+1..9</code> / <code>Cmd+1..9</code>) — live-verified on Windows x64 with macOS &amp; Linux X11 backends built in.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="docs/img/tv_link_popover.png" target="_blank">
          <img src="docs/img/tv_link_popover.png" alt="TradingView Desktop 9-Color Workspace Link Topbar Popover" height="310" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.45); margin-right:8px; margin-bottom:10px;" />
        </a>
        <a href="docs/img/tv_link_quick_picker.png" target="_blank">
          <img src="docs/img/tv_link_quick_picker.png" alt="Right-Click 9-Color Quick-Send Workspace Picker" height="310" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.45); margin-bottom:10px;" />
        </a>
        <br>
        <a href="docs/img/tv_link_settings.png" target="_blank">
          <img src="docs/img/tv_link_settings.png" alt="Settings — TradingView Desktop Workspace Linking" width="65%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
        <br>
        <small><em>Top-left: Topbar <code>● Orange · Daytrading</code> 9-color binder popover. Top-right: Right-clicking the colored dot next to <code>+</code> opens the 9-color Quick-Send picker. Bottom: Settings &rarr; General &amp; TV Login workspace controls.</em></small>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>✨ iOS Frosted Glass Theme &amp; Hover Slider (v3.0)</h3>
        <p><b>Default frosted glass look with compact topbar hover control &amp; classic Standard toggle</b></p>
        <ul>
          <li><b>Zero Topbar Bloat</b>: Compact <code>💧 70%</code> percentage pill expands on hover, mouse-wheel scroll (±5%), or click into a floating frosted <b>Appearance</b> popover.</li>
          <li><b>Bar-Level Intensity (<code>0%–100%</code>)</b>: Smoothly adjusts blur and frosted translucency with a strict readability floor—never full transparency.</li>
          <li><b>Switch to Standard Anytime</b>: Flip instantly back to classic flat dark mode (shown below) with state persisted across restarts and pop-out Tape windows.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="docs/img/glass_popover.png" target="_blank">
          <img src="docs/img/glass_popover.png" alt="Topbar Glass Intensity Hover Popover" width="380" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.45); margin-bottom:10px;" />
        </a>
        <br>
        <a href="docs/img/theme_standard.png" target="_blank">
          <img src="docs/img/theme_standard.png" alt="Standard Dark Theme Switch with New Events and Back to Top Pills" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
        <br>
        <small><em>Top: Hovering the topbar <code>💧 70%</code> pill reveals the Glass Intensity bar. Bottom: Switching to classic <b>Standard</b> mode (also showcasing side-by-side <code>New Events ↑</code> and <code>↑ Back to Top</code> tape pills).</em></small>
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
        <a href="docs/img/screener.png" target="_blank">
          <img src="docs/img/screener.png" alt="Real-Time Momentum Screener" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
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
        <a href="docs/img/tape.png" target="_blank">
          <img src="docs/img/tape.png" alt="Running Momentum Tape" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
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
        <a href="docs/img/tape_strategies_menu.png" target="_blank">
          <img src="docs/img/tape_strategies_menu.png" alt="Tape Strategies Quick-Filter Menu" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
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
        <a href="docs/img/banned_stocks.png" target="_blank">
          <img src="docs/img/banned_stocks.png" alt="Banned Stocks Filter Settings" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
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
        <a href="docs/img/strategy_builder.png" target="_blank">
          <img src="docs/img/strategy_builder.png" alt="Interactive Strategy Builder" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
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
        <a href="docs/img/backup_sync.png" target="_blank">
          <img src="docs/img/backup_sync.png" alt="Configuration Backup and Sync" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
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
        <a href="docs/img/news.png" target="_blank">
          <img src="docs/img/news.png" alt="Catalyst News Wire" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>📊 Zero-Key Earnings Pane &amp; Window Highlight (v3.10.0)</h3>
        <p><b>Out-of-the-box EPS/revenue actuals, forecasts &amp; SEC 8-K Item 2.02 releases — zero API keys</b></p>
        <ul>
          <li><b>Three Free Sources Fused</b>: Combines <b>TradingView</b> schedule &amp; consensus forecasts, sub-minute <b>Wire</b> earnings-flash parsing, and direct <b>SEC EDGAR</b> <code>8-K Item 2.02</code> / <code>6-K</code> + <code>EX-99.1</code> press release links.</li>
          <li><b>Window-Synced Highlight Icon</b>: Lights up the <code>📊 Earnings</code> tab and header pill (<code>DUE BMO</code> / <code>DUE AMC</code> / <code>BEAT</code> / <code>MISS</code> / <code>8-K 2.02</code>) strictly when earnings are due or just released inside your News recency window.</li>
          <li><b>Stale-Actuals Guard &amp; Opt-Out</b>: Prevents showing prior-quarter TradingView numbers when a brand-new <code>8-K Item 2.02</code> lands first; toggleable in <b>Settings &rarr; News</b> (<code>news.earnings_enabled</code>).</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="docs/img/earnings_pane.png" target="_blank">
          <img src="docs/img/earnings_pane.png" alt="NewsAlerts v3.10.0 Zero-Key Earnings Pane with EPS/Revenue Surprises and SEC 8-K Item 2.02 Releases" width="54%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35); vertical-align:top;" />
        </a>
        <a href="docs/img/news_settings.png" target="_blank">
          <img src="docs/img/news_settings.png" alt="Settings -> News with Enable Earnings Pane and Opt-In AlphAI Controls" width="44%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35); vertical-align:top;" />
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
        <a href="docs/img/bamsec_8k_offerings.png" target="_blank">
          <img src="docs/img/bamsec_8k_offerings.png" alt="BamSEC Real-Time SEC Filings with 8-K Offering Detection" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3><a href="https://alphai.io/developers" target="_blank">AlphAI</a> Form 4 Insiders, AI-Scored News (<code>1–10</code>), Radar &amp; 8-K Offerings (Opt-In)</h3>
        <p><b>Scored SEC Form 4 insider trading (<code>P</code>/<code>S</code>/<code>D</code>), AI-enriched headlines (<code>1–10</code>), abnormal news volume (<code>news_z</code>), and 8-K offerings sharing one quota guard</b></p>
        <ul>
          <li><b>SEC Form 4 Insider Trading Tracker (<code>v3.13.0</code>)</b>: Opt-in BamSEC Ownership enrichment (<code>/api/news/insider/?min_relevance=1</code>, 1-to-many 18-digit accession grouping preserving every unmatched row &amp; amended <code>3/A</code>/<code>4/A</code>/<code>5/A</code> forms) paired with a Stock Info <b>🏛️ Insider Trading (Form 4)</b> history card (<code>200</code>/page on all plans, zero-quota <code>P</code>/<code>S</code>/<code>D</code>/<code>Scored</code> filters &amp; <code>news_uid</code> score join).</li>
          <li><b>Dedicated <code>AI News</code> Sub-Tab (<code>v3.11.0</code>)</b>: Fetches <code>/api/news/?min_relevance=5&amp;sort=ingested</code> (60s LRU cache) with zero-quota local cutoff toggles (<code>All (5+)</code> / <code>7+</code> / <code>8+</code> / <code>9+</code>), sentiment pills, per-ticker <b>AI Impact</b> callouts (<code>impact_analysis</code>), clickable mentioned-ticker chips, header <code>✦ N/10</code> badge, and <code>All Market</code> cross-ticker mode.</li>
          <li><b>Dedicated Sticky-Header <code>Radar</code> Sub-Tab</b>: Scan <b>Screener</b> or <b>Watchlist</b> tickers in 1 batched call (<code>scope=market&amp;tickers=...</code>), your saved <b>AlphAI List</b> (managed on <a href="https://alphai.io/radar" target="_blank">alphai.io/radar</a>), or the full <b>US Market</b> across <code>4h</code>/<code>24h</code> windows with <code>Min z</code> and calendar <code>From</code>/<code>To</code> filters.</li>
          <li><b>Shared Free/Basic/Pro Quota Protection</b>: Strictly opt-in (disabled by default), sharing one isolated <code>keys.toml</code> key and <code>alphai_quota.json</code> guard across 8-K, Form 4 Insiders, AI News, Radar, and Earnings. Free tier stays strictly manual; Basic/Pro use live cursor polling with empty-page backoff strictly while visible.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="docs/img/alphai_form4_terminal.png" target="_blank">
          <img src="docs/img/alphai_form4_terminal.png" alt="NewsAlerts v3.13.0 Full 1440p Terminal with AlphAI Form 4 Insider Overlay Active" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35); margin-bottom:10px;" />
        </a>
        <br>
        <a href="docs/img/alphai_form4_bamsec.png" target="_blank">
          <img src="docs/img/alphai_form4_bamsec.png" alt="BamSEC Ownership Multi-Event Form 4 Badges and Findings Strip" width="32%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 12px rgba(0,0,0,0.35);" />
        </a>
        <a href="docs/img/alphai_form4_stock_info.png" target="_blank">
          <img src="docs/img/alphai_form4_stock_info.png" alt="Stock Info Insider Trading (Form 4) History Card with Joined Relevance Scores" width="32%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 12px rgba(0,0,0,0.35);" />
        </a>
        <a href="docs/img/alphai_news_pane.png" target="_blank">
          <img src="docs/img/alphai_news_pane.png" alt="AlphAI AI News Sub-Tab at Default 7+ Relevance Cutoff with Per-Ticker AI Impact Cards" width="32%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 12px rgba(0,0,0,0.35);" />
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
        <a href="docs/img/borrow.png" target="_blank">
          <img src="docs/img/borrow.png" alt="Short Borrow Settings" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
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
        <a href="docs/img/telegram_alerts.png" target="_blank">
          <img src="docs/img/telegram_alerts.png" alt="Telegram Push Notifications" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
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
        <a href="docs/img/watchlist_sync.png" target="_blank">
          <img src="docs/img/watchlist_sync.png" alt="TradingView Watchlist Sync" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
    <tr>
      <td width="32%" valign="top">
        <h3>🔋 Appearance, Power &amp; Keep-Awake Settings</h3>
        <p><b>Unified General Settings for iOS Glass intensity, keep-awake locks, and BamSEC layout</b></p>
        <ul>
          <li><b>Window &amp; Appearance</b>: Switch between <code>✦ iOS Glass (Default)</code> and <code>Standard</code> and fine-tune <code>Glass intensity</code> with live preview and Cancel rollback.</li>
          <li><b>Prevent Screen Lock</b>: Keeps OS sessions unlocked, awake, and displays powered on during active trading sessions.</li>
          <li><b>1-Click Topbar Lock Toggle</b>: Dedicated padlock toggle icon on the topbar synchronized live with <b>Settings &rarr; General</b>.</li>
          <li><b>Prevent Sleep &amp; Monitors Off</b>: Independent checkboxes to block system standby or display sleep across Windows, macOS, and Linux.</li>
          <li><b>Automatic Cleanup</b>: Cleanly releases all OS keep-awake assertions the moment NewsAlerts exits.</li>
        </ul>
      </td>
      <td width="68%" align="center" valign="middle">
        <a href="docs/img/power_settings.png" target="_blank">
          <img src="docs/img/power_settings.png" alt="Power & Keep-Awake General Settings" width="100%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 4px 16px rgba(0,0,0,0.35);" />
        </a>
      </td>
    </tr>
  </tbody>
</table>

---

## ⚡ Quick Start & Universal Makefile Workflow

NewsAlerts includes a **Universal Cross-Platform `Makefile`** providing identical developer and build commands across **Windows, macOS, and Linux**:

```bash
make env                             # Auto-detect OS & prepare virtualenv (.venv) with dependencies
# Platform-specific env targets:     # make env-win | make env-linux | make env-mac
make run                             # Launch desktop application
make build                           # Compile standalone executable / distribution package
make test                            # Run full automated unit test suite
make verify                          # Run Deterministic Package Verification Gate
make check                           # Audit for credential leaks
make clean                           # Remove build artifacts and caches
make worktree-list                   # List active git worktrees
make worktree-new BRANCH=feat/<name> # Create new isolated git worktree
make issue-list                      # List open issues (Issue-First Protocol)
make issue-view ISSUE=<number>       # Inspect specific issue details
make help                            # Display usage guide and detected platform
```


### Windows Prerequisite for `make`:
Windows does not include GNU `make` by default. Install it in seconds:
```powershell
winget install ezwinports.make
# Or via Chocolatey: choco install make -y
```
> *Zero-install alternative: You can also run `.\make.bat <target>` or `.\build.ps1 -Task <target>` in Windows PowerShell / CMD without installing any extra software.*

---

## 📖 Operational Procedures & Documentation Index

All technical procedures are documented in detail within the [`docs/`](docs/) directory. Below is an executive summary of each procedure with direct links:

### 🚀 1. Installation & Launch Procedure &mdash; [docs/INSTALLATION.md](docs/INSTALLATION.md)
*Universal `make` workflow, Homebrew tap, standalone binaries, and OS-specific setup:*
- **Homebrew (macOS & Linux)**: Same-repo tap (`brew tap mlgitdev/newsalerts https://github.com/mlgitdev/NewsAlerts`) supporting `brew install --cask mlgitdev/newsalerts/newsalerts` (standalone macOS `.app`) and `brew install --formula mlgitdev/newsalerts/newsalerts` (macOS & Linux `x64`/`arm64` CLI Formula).
- **Universal Developer CLI (`make`)**: Primary cross-platform interface for building, testing, verifying, and running NewsAlerts.
- **Windows x64**: Zero-install portable standalone executable (`dist\NewsAlerts.exe`) with bundled custom icon, Inno Setup installer, or source launch via `make run` / `.\build.ps1 -Task run`.
- **macOS (Apple Silicon arm64)**: Standalone PyInstaller `NewsAlerts.app` inside `NewsAlerts-macOS-arm64.dmg`, Homebrew Cask/Formula, or source launch via `make run` / `./run.sh`.
- **Linux (`x64` & `arm64` / `aarch64`)**: Architecture-independent Homebrew Formula (works natively on `x64` and `arm64`, including Linux VMs on Apple Silicon Macs), WebKit2GTK runtime setup, automated `./install.sh`, and desktop application launcher (`assets/NewsAlerts.desktop`).
&rarr; *Read the complete [Installation Guide](docs/INSTALLATION.md)*

### ⚙️ 2. Configuration & Credentials Procedure &mdash; [docs/CONFIGURATION.md](docs/CONFIGURATION.md)
*Configuration guidelines for live market data feeds, borrow locates, and alert notifications:*
- **In-App Settings UI**: Configure feeds, audio volume, and Telegram directly within the UI via the topbar gear icon.
- **TradingView Real-Time Data**: Enter session cookies (`sessionid`, `sessionid_sign`) for sub-second unthrottled screener updates.
- **Alpaca Short Borrow Locates**: Connect Alpaca API keys (`key_id`, `secret_key`) for live `HTB`, `ETB`, and `NO BORROW` badges.
- **Telegram Bot Notifications**: Dispatch instant push alerts for newly discovered breakout symbols.
- **Isolated `keys.toml` Storage**: Optional manual credential management strictly preserved in user `APP_DIR` (never in git).
&rarr; *Read the complete [Configuration Guide](docs/CONFIGURATION.md)*

### 📂 3. Directory Layouts & Persistence Procedure &mdash; [docs/DIRECTORIES.md](docs/DIRECTORIES.md)
*Cross-platform directory specifications, rolling tape persistence, and worktree layouts:*
- **User Application Roots (`APP_DIR`)**: Windows (`%APPDATA%\NewsAlerts\`), macOS (`~/Library/Application Support/NewsAlerts/`), Linux (`~/.config/NewsAlerts/`).
- **4-Day Rolling Tape Persistence**: `tape_history.json` retains up to 5,000 historical momentum prints for off-hours and weekend analysis.
- **Task-Isolated Git Worktrees (`.worktrees/`)**: Dedicated ignored directory hosting parallel feature branches without touching `main`.
&rarr; *Read the complete [Directory Layout Specification](docs/DIRECTORIES.md)*

### 📦 4. Release Governance & Versioning Procedure &mdash; [docs/RELEASES.md](docs/RELEASES.md)
*Release engineering policy, SemVer 2.0.0 compliance, and multi-OS artifact bundles:*
- **Semantic Versioning 2.0.0**: Strict `MAJOR.MINOR.PATCH` progression governed by `app/version.py`.
- **Multi-OS Release Bundles**: Automated generation of `NewsAlerts-Windows-x64.zip`, `NewsAlerts-macOS-arm64.tar.gz`, and `NewsAlerts-Linux-x64.tar.gz`.
- **Release Changelog Catalog**: Archived release documentation cataloged under `docs/releases/`.
&rarr; *Read the complete [Release Governance Guide](docs/RELEASES.md)*

### 🤝 5. Development & Git Worktree Workflow &mdash; [CONTRIBUTING.md](CONTRIBUTING.md)
*Guidelines for human developers and open source contributions:*
- **Isolated Worktree Model**: Never dirty `main`. Spawn dedicated feature worktrees via `make worktree-new BRANCH=feat/<name>`.
- **Conventional Commits**: Enforced commit structure: `type(scope): description`.
- **Pull Request & Code Ownership**: Mandatory PR template with automated bot validation and explicit code ownership via [`.github/CODEOWNERS`](.github/CODEOWNERS).
&rarr; *Read the complete [Contributing Guide](CONTRIBUTING.md)*

### 🤖 6. AI Agent Operating Protocol &mdash; [AGENTS.md](AGENTS.md)
*Authoritative rules of engagement for automated AI coding agents (Antigravity, Claude, Copilot):*
- **Absolute Security**: Strict zero-leak rule for keys, secrets, tokens, or credentials.
- **Git Worktree Mandatory Rule**: Root checkout on `main` is immutable; all modifications must occur in `.worktrees/`.
- **Local Verification Gate**: Mandatory Python syntax compilation, unit tests, and build check before submitting PRs.
&rarr; *Read the complete [AI Agent Operating Guidelines](AGENTS.md)*

### 📚 7. Interactive GitHub Wiki & Documentation &mdash; [GitHub Wiki](https://github.com/mlgitdev/NewsAlerts/wiki)
*Official deep-dive manuals, strategy guides, and system architecture:*
- **Terminal Manual & Navigation**: Screener filtering, running tape persistence, and one-click TradingView chart popout.
- **Multi-Strategy Rules Engine**: Strategy parameters for Low Float Momo, Squeeze 52wk Breakout, and 5%/10% surges.
- **Short Locates & Broker Integration**: Real-time Alpaca API locate mappings and short squeeze analytics.
&rarr; *Explore the complete [NewsAlerts GitHub Wiki](https://github.com/mlgitdev/NewsAlerts/wiki)*

### 🗺️ 8. Public Feature Roadmap &mdash; [docs/ROADMAP.md](docs/ROADMAP.md) ([GitHub Pages ↗](https://mlgitdev.github.io/NewsAlerts/roadmap))
*Features & enhancements only (bug fixes stay out) — synchronized across GitHub Pages, Wiki, `docs/SPEC.md`, and GitHub Issues:*
- **SEC & Catalyst Intelligence**: Zero-key local 8-K/6-K offering detection (`#149`), opt-in AlphAI 8-K overlay (`#153`), and modular catalyst integrations.
- **Agentic AI Workspace & MCP**: Opt-out Left/Right chat sidebar, scrollable Left-Nav + JSON Settings tab, multi-provider LLM keys, local sessions, Internal MCP, Skills, and out-of-the-box AlphAI MCP.
- **Terminal & Distribution Milestones**: Native OS toasts, mini chart, per-symbol notes, SignPath code signing, and upstream Homebrew readiness.
&rarr; *Explore the live [Feature Roadmap](https://mlgitdev.github.io/NewsAlerts/roadmap)*

### 🗳️ 9. Community Polls & Feature Voting &mdash; [docs/POLLS.md](docs/POLLS.md) ([GitHub Pages ↗](https://mlgitdev.github.io/NewsAlerts/polls) · [GitHub Discussions ↗](https://github.com/mlgitdev/NewsAlerts/discussions/categories/polls))
*Vote on product direction and optional third-party integrations with full disclosure on trial/paid tiers:*
- **[Poll #178 — Optional Paid-Only / Trial-Only BYOK Data Feeds (e.g., Intrinio)](https://github.com/mlgitdev/NewsAlerts/discussions/178)** *(Open · Tracking: [Issue #208](https://github.com/mlgitdev/NewsAlerts/issues/208), origin: [#173](https://github.com/mlgitdev/NewsAlerts/issues/173))*: Asks whether NewsAlerts should accept optional third-party BYOK providers that offer only a **free trial followed by a paid license** (full disclosure: Intrinio offers a 14-day self-serve free trial then $150/month with no permanent free tier), restrict BYOK integrations to providers with a permanent free tier (e.g., Finnhub, AlphAI free tier), or stick strictly to zero-key/free-first sources.
&rarr; *View full poll descriptions and cast your vote on the [Community Polls Page](https://mlgitdev.github.io/NewsAlerts/polls) or [GitHub Discussions Polls ↗](https://github.com/mlgitdev/NewsAlerts/discussions/categories/polls)*

---

## 🛡️ Package Verification & Fail-Safe Rollback Policy

NewsAlerts enforces a **deterministic Package Verification Gate** to ensure that broken, unverified, or incomplete binaries are never merged or distributed:

```
[ Build Artifacts ] ──> [ scripts/verify-packages.py ] 
                               │
            ┌──────────────────┴──────────────────┐
            ▼                                     ▼
     [ PASS (Code 0) ]                    [ FAIL (Code 1) ]
            │                                     │
    • PR Check Green                       • PR Aborted & Blocked
    • Publish GitHub Release               • DO NOT Publish Release
    • Distribute Multi-OS Bundles          • Delete Remote Git Tag
                                           • Revert 'main' to Last Good Commit
                                           • Auto-Open Critical GitHub Issue
```

### 1. In-PR Verification Gate & Docs-Only Fast Path
- Every Pull Request touching runtime, web, assets, scripts, workflows, or `VERSION` triggers full multi-OS builds across Windows, macOS, and Linux (`x64` & `arm64`).
- Pure `README.md` / `docs/` updates (verified by **both** changed file types and title/marker checks such as `docs(...):`, `chore(metrics):`, `[docs-only]`, or `[skip-build]` via `scripts/ci_change_classifier.py`) automatically skip heavy multi-OS binary builds on both PRs and `main` while still running `PR Validation Bot`, `Secret Scanning & Leak Detection`, and Wiki sync.
- The package verifier audits archive structure, PE headers, executable sizes (>5MB), required launch scripts, and scans for secret file leakage.
- If any check fails, the PR check turns red and **merging is blocked**.

### 2. Post-Merge / Release Fail-Safe Rollback
If package verification fails during a release run on `main`:
1. **Release Blocked**: The package is **not published** to GitHub Releases or package registries.
2. **Git Tag Deleted**: The remote tag (e.g. `v2.4.1`) is deleted via `git push --delete origin <tag>`.
3. **Automated Branch Rollback**: The `main` branch is automatically reverted to the last known good commit (`git revert HEAD`).
4. **Critical Incident Issue**: An automated GitHub issue is opened with full logs, commit SHA, and assigned to `@mlgitdev`.

---

## 🔐 Code Signing & Release Verification

> **Free code signing provided by SignPath.io, certificate by SignPath Foundation.**

- **Full Policy & Privacy Statement:** Read [docs/CODE_SIGNING_POLICY.md](docs/CODE_SIGNING_POLICY.md) (also published at [mlgitdev.github.io/NewsAlerts/docs/CODE_SIGNING_POLICY](https://mlgitdev.github.io/NewsAlerts/docs/CODE_SIGNING_POLICY)) covering project governance (**Authors**, **Reviewers**, **Approvers**), GitHub Actions-only builds, and our zero-telemetry Privacy Policy.
- **Checksums & Build Provenance:** Every official GitHub Release includes `SHA256SUMS.txt` and Sigstore-backed **GitHub Artifact Attestations** (`gh attestation verify <artifact> --owner mlgitdev`) so users can verify binary integrity end-to-end.

---

## 📄 License

NewsAlerts is developed by **The Forging Company** (*Software built to endure*, maintained by [@mlgitdev](https://github.com/mlgitdev)) and licensed under the **[Apache License 2.0](LICENSE)**.

<p align="center">
  <a href="https://app.theforgingcompany.lekars.com/" title="The Forging Company — Software built to endure">
    <img src="assets/the_forging_company_logo.png" alt="The Forging Company — Software built to endure" height="44" />
  </a>
  <br>
  <sub>DNS powered by <a href="https://freedns.afraid.org/">Free DNS</a></sub>
</p>
