# Frontend (`web/`) Agent Guidelines

This directory holds NewsAlerts' zero-build Vanilla HTML5, CSS3, and ES6+ terminal UI (`index.html`, `tape.html`, `css/app.css`, `js/*.js`). Keep the interface dark-mode institutional (Bloomberg / TradingView Pro) with zero Node.js, React, Vue, or Angular dependencies, and follow [`.agents/principles.md`](../.agents/principles.md).

## Design System & Stable Controls
- **Use design tokens in `web/css/app.css`.** Reuse existing CSS custom properties (`--bg`, `--panel`, `--border`, `--text`, `--mint`, `--down`, `--amber`) instead of ad-hoc inline colors.
- **Nothing moves or flickers under the pointer.** Keep control dimensions invariant across state changes (disable boundary scroll arrows rather than hiding them; never alter container padding/width inside a `ResizeObserver` overflow toggle).
- **Design every state.** Cover empty, loading, active, disabled, boundary/guard (e.g., last screener tab), narrow overflow, and error rollback (revert optimistic UI toggles if a `POST /api/*` request fails).

## Sibling Entry Point Parity
- **Share cross-window helpers in `web/js/util.js`.** Any action used in both the main terminal (`web/index.html`) and the detached pop-out tape (`web/tape.html`)—such as `App.handleAddToWatchlist` (`#71`)—must live in `util.js`, with `?v=N` cache-buster query strings kept consistent across both HTML files.
- **Sync topbar controls on every config mutation.** Saving Settings, importing backups, resetting config, or receiving `config` bus events must refresh topbar Mute, Telegram, Volume, Prevent Lock, and Banned badges (`#76`).

## Safe DOM, Focus & QA
- **Escape untrusted text and avoid fragile selectors.** Use `textContent` or `U.esc(...)` for dynamic ticker/company/headline text; use `document.getElementById(...)` instead of unescaped `#id` CSS selectors; scope re-renders so active `<input>` fields never lose focus (`#70`); preserve `#tab-count-<id>` badges across tab rebuilds (`#85`).
- **Verify visually in the integrated browser.** Before opening a UI PR, run `.agents/skills/ui-qa-pass/SKILL.md` against an isolated `NEWSALERTS_DIR` server across the default delivery viewports (`3840x2160` 4K, `2560x1440` 1440p, `1920x1080` 1080p, and `1600x900` 900p) with `0` console errors—only add narrower viewports (`1024x768`, `820x900`, `640x520`) when specifically debugging compact or overflow bugs. For runtime/UI feature & enhancement PRs, stage native `2560x1440` (1440p) pre-PR review screenshots in untracked `screenshot_review/` per [`docs/AGENTS.md`](../docs/AGENTS.md) (never applicable to pure `docs-only` changes).
