# Backend (`app/`) Agent Guidelines

This directory holds NewsAlerts' Python 3.11 backend: local HTTP server (`server.py`), API facade & event bus (`api.py`), config persistence (`config.py`), background pollers (`screener.py`, `tape.py`), external integrations (`tv_client.py`, `news.py`, `bamsec.py`, `borrow.py`, `telegram.py`), and native OS abstractions (`sounds.py`, `power.py`). Read `docs/SPEC.md` and [`.agents/principles.md`](../.agents/principles.md) before changing routes, config defaults, or feed contracts.

## Error Handling & Persistence
- **Fail fast in scripts/tooling; degrade safely in runtime without corrupting state.** Never write partial `config.json` or `tape_history.json` directly—always use atomic temp-file writes under lock (`threading.RLock`).
- **Never cache transient failures or empty payloads.** Do not permanently cache empty news stories or HTTP 429/5xx responses from BamSEC or TradingView (`#79`).

## Cross-Platform Parity (Windows x64 · macOS arm64 · Linux x64)
- **Use `pathlib.Path` and `APP_DIR`.** Never hardcode Windows backslashes (`\`) or OS-specific sound filenames (`#72`).
- **Keep audio playback throttled and non-blocking.** `app/sounds.py` uses Windows `winsound`/WinMM `waveOutSetVolume`, macOS `afplay -v`, and Linux `paplay`/`aplay`/`canberra-gtk-play` on async threads.
- **Use fixed-width `ctypes` integer fields.** Win32 `LONG` is 32-bit; use `ctypes.c_int32` / `c_uint32` / `c_uint64` instead of ABI-dependent `c_long` (which is 8 bytes on macOS/Linux LP64 and broke PR #86).
- **Keep subprocesses safe and reaped.** Always pass argument lists (never `shell=True`), verify binaries via `shutil.which`, use `subprocess.run(..., timeout=5)` for short pulses (`caffeinate -u`, `xdg-screensaver reset`), and terminate long-lived helpers under lock and on shutdown.

## Concurrency & Bounded State
- **Keep per-thread Win32 state off ephemeral WSGI threads.** `SetThreadExecutionState` in `app/power.py` runs on a dedicated daemon thread because Bottle request threads exit immediately.
- **Keep HTTP sessions thread-safe and caches bounded.** `TVClient` uses version-synced `threading.local()` sessions (`#73`); prune deleted screen IDs from `ScreenerWorker._states` (`#85`) and bound LRU caches in `news.py` / `bamsec.py`.

## Security & Untrusted External Input
- **Protect every mutating `/api/*` route.** All `POST /api/*` routes in `app/server.py` must remain covered by `guard_local_csrf` (`Origin`/`Referer` localhost check).
- **Validate external URLs and scraped HTML safely.** Restrict rendered links (`ast_to_html`) and `open_url()` to `http://` / `https://` (`#81`), keep TLS verification enabled, and avoid catastrophic-backtracking regex patterns over external HTML (`app/bamsec.py`).
- **Never log secrets or credentials.** Keep `sessionid`, Alpaca keys, and Telegram bot tokens out of logs, exception messages, and default backup exports.

## MCP-Ready Service Architecture
- **Design every new capability as a UI-independent service.** New backend modules and data providers (e.g., AlphAI, Official Benzinga, SEC/BamSEC overlays, Screener/Tape/Rules mutations) must expose clean pure-Python functions/methods returning JSON-serializable dicts/lists—never coupled to Bottle `request` globals, rendered HTML snippets, or GUI callbacks—so both `app/server.py` routes and the future NewsAlerts MCP Server call the exact same service layer.
- **Keep `pywebview` strictly isolated to `app/main.py` GUI startup.** Never import `webview` in backend service/worker modules so the full backend can run both in-process inside the desktop app (Phase 1 In-App MCP Server) and in headless standalone mode (`newsalerts --mcp`, Phase 2) with zero WebView/WebKit2GTK/WebView2 GUI dependencies.
