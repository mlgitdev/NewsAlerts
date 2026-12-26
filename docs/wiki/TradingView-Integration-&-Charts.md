# TradingView Integration & One-Click Charting

NewsAlerts integrates with **TradingView** to power both real-time streaming scanner updates and seamless one-click chart charting directly from the terminal.

---

## 📈 One-Click Chart Launching (News Pane Header)

When active momentum tickers trigger alerts or appear on the scanner, speed of execution is critical. Manually typing tickers into external chart windows wastes precious seconds.

NewsAlerts provides an **instant one-click chart launcher** docked directly within the **News Catalyst Banner / Pane Header**:

```
+------------------------------------------------------------------------------------+
| [LOGO] WORX $4.20 (+94.20%)  [HTB]  Float 1.2M · VWAP: $3.95     [CHART 📈] [REFRESH 🔄] |
+------------------------------------------------------------------------------------+
```

### How to Open a Chart in TradingView:
1. Click any row in the **Momentum Screener** or any print in the **Running Tape**. The ticker is immediately focused and its catalyst headlines load in the right-hand News pane.
2. In the top-right corner of the **News Pane Header**, locate the **Chart Icon** (`#news-chart`).
3. Click the **Chart Icon** (or press the chart shortcut).
4. The terminal automatically launches your default operating system browser and opens the live interactive chart for that exact ticker:
   ```
   https://www.tradingview.com/chart/?symbol=<TICKER>
   ```
5. Your customized TradingView indicators, moving averages, volume profile, and drawing templates are loaded immediately without any manual symbol entry.

---

## ⚡ Real-Time TradingView Session Authentication

By default, unauthenticated TradingView connections receive delayed data (~15-minute delay). Entering your TradingView session cookie enables sub-second real-time streaming:

### Step-by-Step Session Setup:
1. Open your browser and log into [tradingview.com](https://www.tradingview.com).
2. Press `F12` (or right-click &rarr; *Inspect*) to open Developer Tools.
3. Navigate to the **Application** tab (Chrome / Edge / Brave) or **Storage** tab (Firefox).
4. Under the **Cookies** section in the left sidebar, click `https://www.tradingview.com`.
5. Locate the cookie named `sessionid` and double-click to copy its value.
6. In **NewsAlerts**, click the top-right **Gear Icon (Settings)** or press `S`.
7. Paste the cookie into the **sessionid** input field (and optionally `sessionid_sign`). Input fields are password-masked.
8. Click **Save Settings**. The status indicator in the top header will transition to **TradingView — Connected (Real-Time)**.

### Credential Storage & Precedence:
- **GUI Saved (`config.json`)**: Stored under `"tv": { "sessionid": "...", "sessionid_sign": "..." }` in your central application directory (`%APPDATA%\NewsAlerts\` on Windows, `~/Library/Application Support/NewsAlerts/` on macOS, `~/.config/NewsAlerts/` on Linux).
- **Standalone Secrets (`keys.toml`)**: Alternatively, place cookies in `<APP_DIR>/keys.toml` under `[tradingview]` (`sessionid` and `sessionid_sign`).
- For complete details, see the [[Configuration & Secrets Guide|Configuration-&-Secrets-Guide]].

---

## 📋 Cloud Watchlist Synchronization & Quick-Add (`+`)

*(New in v2.8.0)*

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/watchlist_sync.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/watchlist_sync.png" alt="TradingView Cloud Watchlist Synchronization & Quick-Add" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Live Watchlist Synchronization (v2.8.0): Clicking the <code>+</code> button next to NCPL triggers a 3-second green flickering glow (<code>✓</code>) and instantly appends the symbol to the active TradingView cloud watchlist (shown live in TradingView Desktop on the right).</em></small>
</p>

```
+------------------------------------------------------------------------------------+
| 📋 WATCHLIST: [ MomentumTrading (3)  ▾ ]  [🔄]                       [TV CLOUD]   |
+------------------------------------------------------------------------------------+
```

### 1. Watchlist Selector Bar
- **Location**: Positioned directly above the News pane (`#news-pane`).
- **Dynamic Watchlist Dropdown**: Displays all custom watchlists registered to your authenticated TradingView account, along with their current symbol count.
- **On-Demand Cloud Sync (`🔄`)**: Click the refresh button to pull any newly added watchlists or external edits without restarting the application.
- **5-Minute Periodic Auto-Refresh**: In addition to manual on-demand syncing (`🔄`), NewsAlerts automatically synchronizes with TradingView every 5 minutes in the background, updating list counts whenever symbols are removed or added externally.
- **Connection Badge**: Shows `[TV Cloud]` when authenticated with TradingView, or `[Local]` when operating in offline/fallback mode.

### 2. 1-Click Quick-Add (`+`) Buttons
Every stock symbol throughout the terminal is equipped with a high-visibility `+` quick-add button:
- **Momentum Screener Table**: Beside each symbol badge in the main scanner view.
- **Running Momentum Tape**: Directly next to the symbol in each momentum print.
- **News Header**: Next to the active inspected ticker in the catalyst wire.

### 3. Visual Flickering Feedback
To maximize trader focus and prevent workflow interruption:
- **🟢 Silent Green Flickering (3 seconds)**: When a symbol is added (or if it is already present in the target watchlist), the `+` button pulses with a vibrant institutional green glow animation and turns into `✓` for 3 seconds. No disruptive modal popups or confirmation dialogs occur.
- **🔴 Red Flickering & Toast (3 seconds)**: If session credentials expire or a network error occurs, the button pulses red (`✕`) for 3 seconds and an alert toast displays the exact diagnostic failure.

---

## 🎨 TradingView Desktop 9-Color Workspace Linking

*(New in v3.15.0 · Issue [#209](https://github.com/mlgitdev/NewsAlerts/issues/209))*

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/tv_link_popover_terminal.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/tv_link_popover_terminal.png" alt="TradingView Desktop 9-Color Workspace Linking Popover" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Live 9-color TradingView Desktop Workspace Link popover (v3.15.0): click the topbar color pill (<code>● Orange · Daytrading</code>) to switch among all 9 TradingView Tab Linking colors, scan open TradingView Desktop windows, pick an optional Tab <code>1–9</code>, or test dispatch in one click.</em></small>
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/tv_link_popover.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/tv_link_popover.png" alt="9-Color Workspace Link Popover Close-Up" height="320" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4); margin-right:10px;" />
  </a>
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/tv_link_quick_picker.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/tv_link_quick_picker.png" alt="Right-Click 9-Color Quick-Send Picker" height="320" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 6px 18px rgba(0,0,0,0.4);" />
  </a>
  <br>
  <small><em>Left: Topbar 9-color window/tab binding popover. Right: Right-clicking the colored workspace dot next to <code>+</code> on any Screener, Tape, News, or Radar row opens the 9-color Quick-Send picker.</em></small>
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/tv_link_settings.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/tv_link_settings.png" alt="Settings — TradingView Desktop Workspace Linking" width="70%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Settings &rarr; General &amp; TV Login: configure default color, return-focus, exchange prefix, and bound workspace slots.</em></small>
</p>

Drive **TradingView Desktop's native 9-color Tab Linking** directly from NewsAlerts with **zero debug flags (`--remote-debugging-port`) and zero MSIX workarounds**. Clicking the colored workspace dot right next to `+` switches the symbol in your bound TradingView window/tab, letting TradingView's own Tab Linking cascade that ticker to every linked chart, monitor, and broker order ticket sharing that color.

### Supported TradingView Tab Linking Colors (All 9)
`Red (#F23645)` · `Green (#4CAF50)` · `Blue (#2962FF)` · `Yellow (#F2C94C)` · `Orange (#FF9800)` · `Cyan (#00BCD4)` · `Purple (#9C27B0)` · `Pink (#F48FB1)` · `Violet (#651FFF)`

### 1. One-Time Setup per Color (5 Seconds)
1. Open your **TradingView Desktop** windows and assign TradingView Tab Linking color tags to the tabs/windows you want synced (right-click any TradingView tab → **Tab Linking** → choose a color + toggle **Symbol** ON).
2. In **NewsAlerts**, click the **`● Link: Orange`** pill in the topbar (or open **Settings (`S`) → General & TV Login → Bind TradingView Windows…**).
3. Select any of the **9 color dots** in the popover strip.
4. Click **`↻ Scan`** and choose your target TradingView window (displayed by **Monitor + Layout Name**, e.g. `Monitor 1 — Daytrading [COOT]`).
   - **Single-tab windows (recommended)**: Leave **Target Tab** on `Active tab`. Because TradingView keeps the layout name (`/ Daytrading`) in the window title, NewsAlerts automatically re-matches it even after ticker changes and TradingView restarts.
   - **Multi-tab windows**: Select **`Tab 1`–`Tab 8`** (`Ctrl+1..8` / `Cmd+1..8`) or **`Tab 9 — Last`** (`Ctrl+9` / `Cmd+9`) to jump directly to a specific tab position before sending the ticker.
5. Click **`Bind <Color>`** (and optionally click **`Test <SYM>`** to verify immediately).

> [!TIP]
> If **any one visible single-tab window** belongs to a color group (e.g., Orange `/ Daytrading`), pushing a ticker to that window triggers TradingView Desktop's native Tab Linking across **every other Orange tab across all monitors — including background tabs inside multi-tab windows — and your connected broker order panel.**

### 2. Daily Click Flow
A compact colored dot button (`.btn-tv-link`) sits right next to `+` across **Screener**, **Running Tape** (docked & pop-out), **News header**, and **AlphAI Radar**:
- **Left-click**: Sends the ticker straight to your active color workspace (flashes green `✓` on success) and automatically restores focus back to NewsAlerts (`return_focus: true`). If the active color isn't bound yet, opens the live window binder right on the spot.
- **Right-click**: Opens a compact **9-color quick-picker popover** showing all 9 colors and bound layouts so you can send a ticker to any color workspace on the fly without changing your default.

### 3. Platform Compatibility Notes

| Platform | Status | Notes |
| :--- | :--- | :--- |
| **Windows x64** | **Live-Verified** | Works on unmodified Windows TradingView Desktop (including Microsoft Store MSIX). Uses Win32 `KEYEVENTF_UNICODE` so symbols type reliably even when the keyboard is set to a non-English layout (e.g., Hebrew). Ensure NewsAlerts and TradingView run at the same privilege level (normal user). |
| **macOS arm64** | **Built-In (Experimental)** | Uses `osascript` / `System Events` (`Cmd+1..9`, `NSAppleEventsUsageDescription` bundled). Grant **Accessibility** and **Automation** permissions to NewsAlerts in *System Settings → Privacy & Security*. |
| **Linux X11** | **Built-In (Experimental)** | Requires `wmctrl` and `xdotool` under an active X11 `DISPLAY`. Wayland sessions degrade gracefully with an explanatory message. |

---

## 🛡️ Security & Token Isolation

- Your session cookies are stored exclusively in your local user configuration directory (`%APPDATA%\NewsAlerts\config.json` on Windows or `~/Library/Application Support/NewsAlerts/` on macOS).
- Cookies are **strictly isolated** from git repositories and release packages.
- The terminal communicates directly with TradingView servers via encrypted HTTPS WebSockets.
