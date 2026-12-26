# Catalyst News Wire & Benzinga Integration

The **Catalyst News Wire** delivers streaming news releases, earnings announcements, clinical trial results, and regulatory filings the second they cross wire services.

---

## ⚡ The 15-Minute Retail Delay Problem

Most retail charting platforms and free screening apps suffer from an inherent **5 to 15-minute delay** on news feeds.

For active momentum traders, this delay is fatal:
- By the time a headline surfaces on delayed charts, a $2.00 stock moving on FDA approval may have already spiked to $4.50.
- Traders relying on delayed news enter late at the top, suffering brutal slippage and immediate pullbacks.

NewsAlerts connects directly to low-latency institutional news wires—including **Benzinga, GlobeNewswire, PR Newswire, and Business Wire**—surfacing headlines with sub-second latency.

---

## 📰 Terminal News Features

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/terminal.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/terminal.png" alt="News Wire & Custom Symbol Inspection" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>News Wire in Action: On-demand SMCI inspection with real-time price, float, ETB borrow badge, and breaking catalyst wire.</em></small>
</p>

1. **Custom US Symbol Search & Watchlist Chips**:
   - Inspect news and catalyst wires for any US common equity on demand (e.g. `SMCI`, `NVDA`, `AAPL`).
   - **Market Scoping**: Queries are strictly resolved against primary US equities across NASDAQ, NYSE, and AMEX.
   - **Keyboard & Mouse**: Type any ticker into the search bar and press `Enter` (or click `Inspect`) to load full company metadata, live price, float, bid/ask spread, session VWAP, and wire headlines.
   - **Interactive Watchlist Chips**: Inspected symbols are saved as interactive quick-access chips (`[ SMCI × ] [ NVDA × ]`) for rapid one-click switching and deletion.
2. **Instant Story Viewer**:
   Click any ticker in the screener or tape to pull up its full press releases with source timestamp and publisher attribution.
3. **One-Click TradingView Chart Popout**:
   Click the **Chart Icon** (`#news-chart`) in the news pane header to immediately view the corresponding interactive chart on TradingView in your browser.
4. **Configurable Time Horizons & Live Feed Status**:
   Filter news stories using the one-click horizon selector (`1h` · `2h` · `4h` · `8h` · `12h` · `24h` · `3d` · `7d`) and verify live wire health via the inline **`Online` / `Syncing…` / `Offline`** status pill on the `Benzinga only` toolbar (hover for active providers and last ET sync timestamp).
5. **Market Catalyst Verification**:
   Instantly verify whether a runner is moving on legitimate corporate news (FDA clearance, defense contract, earnings beat) or sympathy / chatroom momentum.
6. **Zero-Key `📊 Earnings` Pane & Window Highlight Icon (`v3.10.0`)**:
   - Dedicated **`📊 Earnings`** sub-tab (`#subtab-earnings`) working 100% out of the box with zero accounts or API keys (`news.earnings_enabled = true`, opt-out in **Settings &rarr; News**).
   - Fuses **TradingView Scanner** (next/last earnings dates, `BMO`/`AMC`, EPS & revenue forecasts), **NewsAlerts' existing Wire News** (sub-minute Benzinga/PR Newswire/Business Wire earnings-flash extractor), and **SEC EDGAR `data.sec.gov`** (direct `8-K Item 2.02` / `6-K` acceptance timestamp + 1-click `EX-99.1` earnings press release link).
   - Lights up a live dot + badge on the **`📊 Earnings`** tab (and clickable header pill) strictly when earnings are due (`DUE BMO` / `DUE AMC` / `TODAY`) or just released (`BEAT` / `MISS` / `8-K 2.02`) inside your active `news.recency_hours` window.

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/earnings_pane.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/earnings_pane.png" alt="Zero-Key Earnings Pane in NewsAlerts v3.10.0" width="54%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4); vertical-align:top;" />
  </a>
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/news_settings.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/news_settings.png" alt="Settings -> News with Enable Earnings Pane Toggle" width="44%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4); vertical-align:top;" />
  </a>
  <br>
  <small><em>Zero-Key <b>📊 Earnings</b> Pane (v3.10.0): Latest EPS/Revenue surprises, upcoming schedule &amp; SEC EDGAR <code>8-K Item 2.02</code> timeline (left), and <b>Settings &rarr; News</b> toggle &amp; recency horizon (right).</em></small>
</p>

7. **BamSEC Real-Time SEC Filings, 8-K/6-K Offering Detection & Opt-Out Capability**:
   - Integrated SEC EDGAR filings explorer powered by BamSEC (by AlphaSense) directly beside wire news headlines.
   - Dual presentation modes: **⚡ Collapsible Accordion Drawer** at the top of the news panel or **📑 Sub-Tabs View** (`📰 Wire News` / `📑 BamSEC Filings`).
   - Categorized filings with color-coded badges: News (`6-K`/`8-K`), Dilution & Offerings (`S-1`/`S-3`/`F-3`/`424B*` **plus offering-related `8-K`/`6-K` placements** such as Item 3.02 / Unregistered Sales of Equity Securities, Registered Directs, PIPEs, and ATMs highlighted with a compact rose **`OFFERING`** pill while remaining in News and appearing once under All), Ownership (`Form 3`/`4`/`SC 13D`), and Financials (`10-K`/`10-Q`).
   - **Togglable Opt-Out in Settings**: Enabled by default (`news.bamsec_enabled = true`), but can be completely disabled in **Settings &rarr; General**. When opted out, all BamSEC header buttons, badges, drawers, sub-tabs, and background scraper network requests are completely suppressed.
8. **Optional Opt-In AlphAI SEC 8-K Offerings, AI-Scored News & News-Activity Radar (BYOK, v3.8.0–v3.11.0)**:
   - Disabled by default (`news.alphai_enabled = false`, `news.alphai_news_enabled = false`, `news.alphai_radar_enabled = false`) so NewsAlerts remains 100% free-first.
   - Configure in **Settings &rarr; News** using your single personal key stored strictly in `<APP_DIR>/keys.toml` (`[alphai] api_key`), with automatic Free/Basic/Pro tier calibration on **Test Key** and shared `429 Retry-After` + `00:00 UTC` daily-quota protection.
   - **AI-Scored News (`v3.11.0`, `#168`)**: Dedicated **`AI News`** sub-tab querying `GET /api/news/?min_relevance=5&page_size=20&sort=ingested` (60s LRU cache, `original.uid` dedupe) with zero-quota local `5+`/`7+`/`8+`/`9+` & sentiment filters, color-coded `1–10` relevance badges, per-ticker `ticker_analysis[].impact_analysis` summaries/confidence, clickable header `✦ N/10` pill, on-demand Free fetches, and cursor backoff polling while visible on Basic/Pro.
   - **SEC 8-K Offering Overlay (`v3.8.0`)**: On-Demand (`Enrich 8-K`) triggering by default (or optional Auto on ticker select backed by a 1–24h per-ticker cache), adding non-blocking accession-matched `OFFERING` + `ALPHAI` stage badges plus a collapsible **AlphAI 8-K Offering Findings** strip.
   - **News-Activity Radar (`v3.9.0`)**: Dedicated sticky-header `Radar` sub-tab scanning active Screener tickers, Watchlist/Custom Chips (1 batched `scope=market&tickers=...` call), saved AlphAI Watchlist (`scope=watchlist` with `Manage AlphAI List ↗` link to `https://alphai.io/radar`), or the US Market (`4h`/`24h`), ranking by `news_z`, filtering by `Min z` level (`Any` / `≥1.5` / `≥2.0` / `≥3.0` / `≥4.0`), tone (`All`/`Pos`/`Neg`/`Mixed`), and custom calendar `From`/`To` dates (with `Today` quick buttons), comparing `model_stories` vs. `stories_expected`, showing tone (blank when `sent.value` is `null`), `evidence[]` headlines, and a locally cached focused-stock `📡 z=X.X` header badge (`ticker=` lookup cached until refreshed), while auto-polling strictly while visible (Free: manual, Basic: 5m, Pro: 1m / Live).

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_radar_controls.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_radar_controls.png" alt="AlphAI Radar Sticky Controls, Min Z Filter & Calendar Dates" width="48%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4);" />
  </a>
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_radar_alphai_list.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_radar_alphai_list.png" alt="AlphAI Radar Saved AlphAI List with Live Pro Delay & Quiet Coverage" width="48%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4);" />
  </a>
  <br>
  <small><em>AlphAI News-Activity Radar (v3.9.0): Sticky controls with <code>Min z</code> &amp; custom calendar dates + focused-stock header badge (left), and saved <code>AlphAI List</code> mode with <code>Live</code> Pro badge &amp; <code>Quiet in 4h</code> coverage (right).</em></small>
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_radar_market.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_radar_market.png" alt="AlphAI Radar US Market Scan" width="48%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4);" />
  </a>
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_radar_watchlist.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_radar_watchlist.png" alt="AlphAI Radar Watchlist Mode" width="48%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4);" />
  </a>
  <br>
  <small><em>AlphAI News-Activity Radar (v3.9.0): US Market spike scan (left) and Watchlist mode with tone &amp; driving headlines (right).</em></small>
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_settings.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_settings.png" alt="Settings -> News: Unified Opt-In AlphAI SEC Form 8-K Offerings & News Radar" width="85%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Settings &rarr; News (v3.9.0): Unified Opt-in AlphAI SEC Form 8-K Offerings &amp; News Radar with isolated <code>keys.toml</code> storage, <code>Min z</code> default, <code>Manage AlphAI List ↗</code>, automatic tier calibration, and live daily/burst quota status.</em></small>
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_trigger_modes.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/alphai_trigger_modes.png" alt="AlphAI Trigger Mode Selector: On-Demand vs Auto" width="60%" style="border-radius:8px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4);" />
  </a>
  <br>
  <small><em>Trigger Mode options: On-Demand (recommended for Free tier) or Auto on ticker select (cached per ticker).</em></small>
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/bamsec_8k_offerings.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/bamsec_8k_offerings.png" alt="BamSEC SEC Filings — 8-K/6-K Placements in Offerings & Dilution" width="85%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>BamSEC Offerings &amp; Dilution Radar (v3.7.0): 8-K private placement &amp; registered direct disclosures appear automatically alongside S-3/424B5 filings with a rose <code>OFFERING</code> badge while staying intact in News 8-K/6-K and appearing once in All.</em></small>
</p>
