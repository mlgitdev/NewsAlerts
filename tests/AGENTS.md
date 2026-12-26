# Test Suite (`tests/`) Agent Guidelines

This directory holds NewsAlerts' Python `unittest` suite. Follow [`.agents/principles.md`](../.agents/principles.md). Run one file with `.venv\Scripts\python.exe -m unittest tests.<module>` and the full suite with `.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"`.

## Proving Fixes & Assertions
- **Every regression test must fail first.** For any bug fix or behavior change, confirm the new test fails on the parent commit for the expected reason before implementing the fix.
- **Test behavior, not brittle incidental wording or counts.** Assert concrete contracts (exit codes, API payloads, state transitions, absence of forbidden values) rather than fragile copy or list lengths unless exact count is the requirement.
- **When a contract or spec test fails, fix the gap.** Never skip, delete, or loosen an assertion (or weaken CSRF/secret/spec-parity tests) to turn CI green.

## Isolation, Synthetic Data & Cross-Platform Safety
- **Use synthetic, Gitleaks-safe fixtures only.** Never put real TradingView cookies, Alpaca keys, Telegram tokens, or personal account data in fixtures or tests, and avoid high-entropy or live-prefix fake literals (such as `ak_` + `live_...`) that trip Gitleaks `generic-api-key` — construct obvious low-entropy fixtures (e.g. `_SYNTH_KEY = "test-key-" + "0000" + "-7777"`). Enforced locally before pushing by `tests/test_secret_leak_guard.py`.
- **Isolate filesystem, ports, and threads.** Redirect `NEWSALERTS_DIR` / `APP_DIR` to `tempfile.TemporaryDirectory()`, never touch `%APPDATA%\NewsAlerts`, clean up every thread/subprocess/HTTP server started by a test, and pass fresh WSGI `environ` dicts per request (Bottle mutates `environ` in place).
- **Avoid OS-specific traps.** Do market-session date comparisons in `America/New_York`, avoid assuming Windows path separators (`\`) or `ctypes.c_long` 32-bit width on macOS/Linux CI runners, and verify cross-platform `PowerManager` / audio code via platform-parameterized tests.
