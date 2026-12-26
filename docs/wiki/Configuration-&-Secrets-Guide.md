# Configuration & Secrets Guide

NewsAlerts enforces institutional security, transparent credential storage, and clean environment separation across all supported operating systems.

---

## 🔒 Directory Isolation & Multi-OS Resolution Policy

Under no circumstances are live API keys, session cookies, or bot tokens committed to git repositories or bundled into compiled binaries.

All application data, user preferences, and secrets reside strictly in the operating system's standard user application storage (`APP_DIR`), automatically created and provisioned on first launch:

| Operating System | Central Application Directory (`APP_DIR`) | Fallback Location |
| :--- | :--- | :--- |
| **Windows** | `%APPDATA%\NewsAlerts\` (`C:\Users\<user>\AppData\Roaming\NewsAlerts\`) | `$HOME/.newsalerts\` |
| **macOS** | `~/Library/Application Support/NewsAlerts/` | `$HOME/.newsalerts/` |
| **Linux / BSD** | `$XDG_CONFIG_HOME/NewsAlerts/` (default `~/.config/NewsAlerts/`) | `$HOME/.newsalerts/` |

### Custom Location Override & Dotfolder Support:
- **Environment Variable**: Set `NEWSALERTS_DIR` or `NEWSALERTS_HOME` (e.g. `export NEWSALERTS_DIR=$HOME/.newsalerts`) to explicitly redirect all storage to any custom folder.
- **Dotfolder Detection**: If `$HOME/.newsalerts` exists on disk, NewsAlerts automatically prioritizes and uses it across all platforms.
- **Automated Provisioning**: Zero manual setup is required. The terminal automatically invokes `mkdir(parents=True, exist_ok=True)` and provisions initial configuration upon first launch.

---

## 🔍 In-App Storage Transparency & Direct Access

NewsAlerts provides 100% transparency into where your data and credentials reside directly within the user interface:

1. **Settings (`S`) &rarr; About**:
   - **Central App Directory**: Displays the exact resolved absolute path on your filesystem (e.g. `C:\Users\mikev\AppData\Roaming\NewsAlerts`).
   - **📂 Open Folder Button**: Click to immediately open Windows Explorer, macOS Finder, or your Linux desktop file manager focused on the active folder.
   - **Credential Storage Status**: Displays whether keys are actively managed via the unified `config.json` or overridden by an external `keys.toml`.
2. **Settings (`S`) &rarr; Backup & Sync**:
   - The top banner provides full filesystem manifest details, path inspection, and one-click directory launching.

---

## 🔑 Where Keys Are Saved & Schema Anatomy

### 1. Primary Unified Store: `<APP_DIR>/config.json`
When you enter credentials through the in-app Settings modal and click **Save Settings**, they are saved directly into `<APP_DIR>/config.json`. 

> [!NOTE]
> If you inspect your `%APPDATA%\NewsAlerts\` folder and do not see a `keys.toml` file, **this is expected behavior**. All settings, screener presets, and credentials entered via the GUI are unified inside `config.json`.

Inside `config.json`, credentials are structured as follows:

```json
{
  "tv": {
    "sessionid": "your_tradingview_sessionid_cookie",
    "sessionid_sign": "your_optional_sessionid_sign_cookie"
  },
  "borrow": {
    "alpaca_key_id": "PK...",
    "alpaca_secret_key": "your_alpaca_secret_key",
    "mode": "auto"
  },
  "alerts": {
    "telegram_bot_token": "123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ",
    "telegram_chat_id": "987654321",
    "telegram_enabled": true,
    "telegram_tape_enabled": true,
    "telegram_tape_cooldown_sec": 60
  }
}
```

- **`ui` Appearance & Theme (`v3.0.0+`)**:
  - `theme` (`"glass"` | `"standard"`, default `"glass"`): Sets the default **iOS Frosted Glass** theme with rounded geometry or switches back to the classic flat **Standard** dark look.
  - `glass_intensity` (`0`–`100`, default `65`): Controls frosted blur and surface translucency within a strict readability floor (never fully transparent). Adjustable via the compact topbar percentage hover popover or **Settings → General → Window & Appearance**.

- **`tv_link` TradingView Desktop 9-Color Workspace Linking (`v3.15.0+`)**:
  - Stored cleanly inside `config.json` (zero credentials — strictly local window/tab preferences, whitelisted & clamped on load by `app/config.py:_merge()`):
    ```json
    "tv_link": {
      "enabled": true,
      "active_color": "orange",
      "return_focus": true,
      "include_exchange": false,
      "slots": {
        "orange": { "hwnd": 0, "layout": "Daytrading", "title_hint": "COOT 1.04 0% / Daytrading", "monitor": 1, "tab": 0 },
        "yellow": { "hwnd": 0, "layout": "1Min-4-Stocha", "title_hint": "SMCI / 1Min-4-Stocha", "monitor": 2, "tab": 5 }
      }
    }
    ```
  - `enabled` (`true`): Show/hide the color-link dot button next to `+` across Screener, Tape (docked & pop-out), News header, and Radar.
  - `active_color` (`"orange"`): Active target color from all 9 TradingView Tab Linking colors (`red`, `green`, `blue`, `yellow`, `orange`, `cyan`, `purple`, `pink`, `violet`).
  - `return_focus` (`true`): Restore foreground focus back to NewsAlerts immediately after TradingView commits the symbol.
  - `include_exchange` (`false`): Send `EXCHANGE:SYMBOL` (e.g., `NASDAQ:NVDA`) instead of bare symbol (`NVDA`).
  - `slots`: Bound window targets keyed by color ID (`tab: 0` = Active tab, `1..9` = `Ctrl+1..9` / `Cmd+1..9`). See [[TradingView Integration & Charts|TradingView-Integration-&-Charts]] for multi-window setup tips.

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/glass_popover.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/glass_popover.png" alt="Topbar Glass Intensity Hover Popover" width="380" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Compact topbar <code>💧 70%</code> hover popover for instant Glass Intensity adjustment or switching to Standard mode.</em></small>
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/theme_standard.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/theme_standard.png" alt="Standard Classic Dark Theme" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Switching to classic <b>Standard</b> mode in one click — state is persisted in <code>config.json</code> and synced to pop-out Tape windows.</em></small>
</p>

### 2. Optional Standalone Secrets File: `<APP_DIR>/keys.toml`
For traders, institutions, or automated environments requiring strict file-level separation between general UI preferences and private keys (e.g., to share `config.json` without exposing keys):

You can create a standalone `keys.toml` inside `<APP_DIR>/keys.toml` (or next to the standalone executable). 

```toml
# NewsAlerts Credentials Template (keys.toml)

[tradingview]
sessionid = "your_tradingview_sessionid_cookie"
sessionid_sign = "your_optional_sessionid_sign_cookie"

[alpaca]
key_id = "PK..."
secret_key = "your_alpaca_secret_key"
mode = "auto" # "auto", "alpaca", or "heuristic"

[telegram]
bot_token = "123456789:ABCdefGhIJKlmNoPQRsTUVwxyZ"
admin_chat_id = "987654321"
```

### 3. Credential Resolution & Precedence Order
NewsAlerts evaluates credentials using the following precedence hierarchy:
1. **`keys.toml`** in `APP_DIR` (or adjacent to executable): Highest priority. If present, keys defined here override any values in `config.json`.
2. **`config.json`** in `APP_DIR`: Standard user configuration saved by the terminal UI.
3. **Internal Defaults**: Safe unauthenticated fallbacks (e.g., 15-minute delayed TradingView data, float-based borrow heuristics).

---

## ⚙️ How Keys Are Managed by the Application

NewsAlerts handles credentials with institutional rigor:

1. **Password Masking**:
   - All sensitive fields (`sessionid`, `alpaca_secret_key`, `telegram_bot_token`) are masked (`type="password"`) with bullets in the Settings UI to prevent accidental exposure during livestreams, video recordings, or screen shares.
2. **Atomic File Writes**:
   - Settings are never written directly to the active `config.json`. NewsAlerts writes to `config.json.tmp` first and then executes an atomic filesystem replace protected by thread re-entrant locks (`threading.RLock`). This prevents file corruption in the event of an abrupt power outage or system crash.
3. **Live In-Flight Verification**:
   - **TradingView**: Dynamic session verification validates cookies against TradingView endpoints and displays real-time connection badges (`Connected`, username, Pro plan tier, or expiration warnings).
   - **Alpaca Locates**: The **▶ Test Alpaca Connection** button makes a live authenticated query to the Alpaca Account API, confirming buying power and account status before saving.
   - **Telegram Push Alerts**: The **✈️ Send Test Message** button sends an immediate probe notification to your Telegram chat to verify bot delivery.
4. **Disaster Recovery & Factory Reset Protection**:
   - Performing a **Factory Reset** in Settings &rarr; Backup & Sync restores all screener presets, sound chimes, hotkeys, and tape strategies to original factory defaults, but **never deletes or modifies `keys.toml`**.

---

## 🔋 Power & Keep-Awake Controls

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/power_settings.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/power_settings.png" alt="Power & Keep-Awake General Settings" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Settings → General &amp; TV Login: Power &amp; Keep-Awake controls alongside TradingView login, polling intervals, window preferences, and BamSEC display layout.</em></small>
</p>

Keep active trading desks awake without modifying OS power plans:
- **General Settings (`Settings → General & TV Login → Power & Keep-Awake`)**:
  - **Prevent screen lock** (`power.prevent_lock`): Keeps the OS session unlocked, awake, and displays powered on.
  - **Prevent system sleep** (`power.prevent_sleep`): Prevents OS sleep/standby while NewsAlerts is open.
  - **Prevent monitors turning off** (`power.prevent_display_off`): Keeps displays awake while NewsAlerts is running.
- **Topbar Quick Toggle (`#btn-prevent-lock`)**: Click the lock icon in the topbar to toggle screen-lock prevention immediately; synchronized live with General Settings and automatically released when NewsAlerts exits.

---

## 📄 Complete File Manifest in `APP_DIR`

When inspecting your central application directory, you will encounter the following files:

- **`config.json`**: Primary terminal settings, screener presets, audio selections, hotkey bindings, and GUI-managed credentials.
- **`keys.toml`** *(Optional)*: Standalone secret file for manual or headless credential configuration.
- **`tape_history.json`**: Rolling 4-day tape history cache (stores up to 5,000 momentum prints for instant cold-boot restoration).
- **`app.log`**: Rolling terminal diagnostics, network event traces, and connection logs.
- **`webview/`**: OS-native webview runtime cache and local storage (Edge WebView2 on Windows, WebKit on macOS/Linux).

---

## 💾 Backup & Sync Center

Use the **Backup & Sync** tab in Settings to safeguard your configuration, export setups, or reset state:

<p align="center">
  <a href="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/backup_sync.png">
    <img src="https://raw.githubusercontent.com/mlgitdev/NewsAlerts/main/docs/img/backup_sync.png" alt="Backup & Sync Center" width="100%" style="border-radius:10px; border:1px solid #2a3347; box-shadow:0 8px 24px rgba(0,0,0,0.45);" />
  </a>
  <br>
  <small><em>Settings → Backup & Sync: Central data directory inspection, full application backup, strategy definition sync, and factory reset.</em></small>
</p>

1. **Central Application Directory Card**:
   - Displays resolved disk path and one-click **📂 Open App Data Folder in Explorer / Finder** action.
2. **Full Application Backup (`Complete State`)**:
   - `💾 Export Full Backup (.json)`: Generates a complete portable JSON snapshot of all screeners, sound alert paths, volume settings, tape universe thresholds, hotkeys, and strategies.
   - `📂 Import Backup File`: Restores terminal state across machines or after reinstallation with immediate live-reload.
3. **Tape Strategies Only Sync (`N Active`)**:
   - `💾 Export Strategies (.json)`: Share your multi-strategy rules engine definitions (HOD, 52w breakouts, squeezes) with other traders.
   - `📂 Import Strategies`: Import custom setups directly into your active tape without altering your personal screener filters or API keys.
4. **Factory Reset Safeguard (`Destructive`)**:
   - `↺ Restore Factory Defaults`: Restores all presets back to original factory defaults while strictly preserving `keys.toml`.
