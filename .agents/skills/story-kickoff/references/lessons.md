# Risk Questions for NewsAlerts Kickoffs

Read only the sections that match the kind of change your issue makes. Turn matching questions into checks before writing code.

*Adapted for NewsAlerts from [DocSpring/docspring-agent-playbook](https://github.com/DocSpring/docspring-agent-playbook) (MIT).*

## Config & Persistent Local State (`config.json`, `tape_history.json`)
- Does `_merge(DEFAULT_CONFIG, loaded)` preserve existing user settings and deletions (e.g. `deleted_strategies`) when new keys are added?
- Are new config keys safe when missing, `null`, or empty in an older user's `%APPDATA%\NewsAlerts\config.json`?
- Could an exported Full Backup `.json` accidentally leak credentials (`sessionid`, Alpaca keys, Telegram tokens)?

## Cross-Platform Parity (Windows x64, macOS arm64, Linux x64)
- Do file paths use `pathlib.Path` / `APP_DIR` without hardcoded Windows backslashes (`\`)?
- Do `ctypes` structures use fixed-width types (`c_int32`, `c_uint32`, `c_uint64`) instead of ABI-dependent `c_long` (4 bytes on Windows LLP64 vs 8 bytes on macOS/Linux LP64)?
- Are OS subprocess helpers (`afplay`, `paplay`, `caffeinate`, `systemd-inhibit`, `xdg-screensaver`) checked with `shutil.which`, reaped (no zombies), and cleaned up on exit?
- Does PyInstaller (`NewsAlerts.spec`, `build.ps1`, `scripts/package_macos_dmg.sh`) bundle any new data/module cleanly without leaking `keys.toml` / `.env`?

## Threading, Concurrency & Background Workers
- Does per-thread Win32 state (e.g. `SetThreadExecutionState`) live on a dedicated thread rather than an ephemeral Bottle WSGI request thread?
- Are shared caches (`NewsService`, `BamSECService`, `ScreenerWorker._states`, `TapeWorker`) bounded and pruned when items/tabs are deleted?
- Are concurrent `requests.Session` / `CookieJar` accesses thread-local or lock-protected?
- Can a stopping background thread race with a newly started thread or subprocess?

## Local HTTP API & Security (`app/server.py`, `web/js/`)
- Are mutating `POST /api/*` routes protected by `guard_local_csrf` (`Origin`/`Referer` localhost check)?
- Are external URLs validated to `http://` / `https://` before rendering or calling `webbrowser.open()`?
- Are dynamic ticker/title/company strings escaped (`U.esc` / `textContent`) rather than interpolated into `innerHTML`?

## Frontend UI & Sibling Entry Points (`web/index.html`, `web/tape.html`)
- If a control or helper affects both the main window and detached Tape (`web/tape.html`), is it shared in `web/js/util.js`?
- Does a `ResizeObserver` / overflow toggle avoid changing element padding or dimensions that cause resize-boundary oscillation?
- Do tab/list re-renders preserve live badges, input focus, and scroll positions, and use `document.getElementById` instead of fragile CSS selectors?
- Are cache-buster query versions (`?v=N`) kept consistent across `web/index.html` and `web/tape.html`?

## Tests & CI
- Does each new regression test fail on the parent commit before the fix?
- Does the test clean up temporary dirs, threads, and patched globals so parallel or repeated runs never flake?
- Does every PR CI workflow (`Windows`, `macOS`, `Linux`, `PR Validation Bot`, `Secret Scanning`) pass before merge, and do all post-merge `main` workflows (`Release Automation & Multi-OS Packaging`) finish before moving on?
