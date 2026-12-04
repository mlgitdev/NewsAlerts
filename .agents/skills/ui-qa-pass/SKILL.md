---
name: ui-qa-pass
description: Runs a worktree's NewsAlerts HTTP server in an isolated temp NEWSALERTS_DIR sandbox and verifies all changed screens live in the integrated browser across wide and narrow viewports, interactive states, reload persistence, and zero console errors. Use before opening a PR for any UI, CSS, layout, topbar, screener, tape, news, or settings change.
---

# UI QA Pass (NewsAlerts Integrated Browser)

Before asking `@mlgitdev` to test a portable build or review a UI PR, run the branch locally against an **isolated temp `NEWSALERTS_DIR`** and verify every changed screen live in the integrated browser.

*Adapted for NewsAlerts' zero-Node architecture from [DocSpring/docspring-agent-playbook](https://github.com/DocSpring/docspring-agent-playbook) (MIT).*

---

## Core Rules

- **Always isolate user data.** Start the test server with `NEWSALERTS_DIR` pointed at a disposable scratch directory—never mutate the user's real `%APPDATA%\NewsAlerts\config.json` or `tape_history.json`.
- **Zero Node/Playwright bloat.** Use NewsAlerts' built-in Bottle HTTP server (`app.server.start_server`) and the integrated `browser` subagent. Do not add `package.json` or Playwright to the repository.
- **No secrets in captures or reports.** Never use live API keys, TradingView session cookies, or private account identifiers during QA.
- **Zero console errors.** Any JS `console.error`, uncaught exception, or HTTP 500 during the pass is a finding to fix before opening the PR.
- **Verify layout mathematically and visually.** Check `getBoundingClientRect()` overlap, boundary disabled states, scroll offsets, and persistence across a full page reload (`F5`).
- **Shut down the test server cleanly** as soon as the browser pass finishes.

---

## Procedure

### 1. Plan the State Matrix
Read [references/state-matrix.md](references/state-matrix.md) and inspect `git diff --stat <base>...` to list every affected view (`web/index.html`, `web/tape.html`, Settings tabs, popovers, drawers). Choose the states and viewports the change can break (wide desktop `3840×2160` / `2560×1440` / `1920×1080` / `1600×900`, compact/narrow `1024×768` / `820×900` / `640×520`, empty/populated, boundary/limits, reload persistence).

### 2. Start an Isolated Local Server from the Worktree
Pick an unused local port (e.g. `49311`+) and disposable `NEWSALERTS_DIR`:
```powershell
$env:NEWSALERTS_DIR = "<artifact-or-scratch>\test_appdata_<branch>"
Remove-Item -Recurse -Force $env:NEWSALERTS_DIR -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path $env:NEWSALERTS_DIR -Force | Out-Null
Set-Location "<worktree-path>"
& "e:\AntigravityProjects\NewsAlerts\.venv\Scripts\python.exe" -c `
  "import time; from pathlib import Path; from app.main import App; from app.server import start_server; a = App(); a.http_server.shutdown(); url, srv = start_server(a.api, Path('web'), port=49311); print('READY', url, flush=True); time.sleep(600)"
```

### 3. Drive the Integrated Browser (`browser` Subagent)
Delegate a concrete numbered checklist to the `browser` subagent covering:
1. Initial render: HTTP 200, expected `VERSION` badge, `0` JS console errors.
2. Every interactive control added or modified (click, toggle, type, keyboard shortcut, modal/popover open & close).
3. Bidirectional sync (e.g. topbar toggle <-> Settings modal <-> `POST /api/*`).
4. Responsive widths (`1600×900` wide and `820×900` narrow) checking for zero element overlap and zero resize oscillation.
5. Full page reload persistence (`navigate` / `F5`) confirming saved state survives restart.
6. Edge/guard states (empty input, rapid clicks, last-item guard, error rollback).

### 4. Fix Findings, Re-Verify & Clean Up
1. Fix any defect discovered, re-run unit tests, and re-run the browser check on the updated server.
2. Kill the temporary HTTP server background task.
3. Summarize pass/fail per step, viewports tested, console error count, and anything intentionally not tested (e.g. live broker credentials) in the PR's `## Verification & Testing` section.
