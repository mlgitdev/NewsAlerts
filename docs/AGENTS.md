# Documentation, Releases, Wiki & Showcase (`docs/`) Agent Guidelines

This directory holds NewsAlerts' Single Source of Truth specification (`docs/SPEC.md`), release index (`docs/RELEASES.md`), versioned release notes (`docs/releases/vX.Y.Z.md`), GitHub Wiki mirror (`docs/wiki/`), and terminal imagery (`docs/img/`). Follow [`.agents/principles.md`](../.agents/principles.md) when updating docs or media.

## Specification-First (`docs/SPEC.md` SSOT)
- **Verify contracts before coding.** Check `docs/SPEC.md` before changing routes, config defaults, feed filters, hotkeys, UI panels, or platform abstractions—never guess an existing contract.
- **Run [`spec-sync`](../.agents/skills/spec-sync/SKILL.md) on every feature and relevant bug fix.** Any change to observable behavior, defaults, endpoints, security, feed filtering, or modules in `app/` / `web/` / `scripts/` is incomplete until `docs/SPEC.md` (including Section 11 *Architecture*) is updated and stale claims are removed. Enforced by `tests/test_wait_for_ci.py`.

## Feature Roadmap (`docs/ROADMAP.md` SSOT — Published at `/roadmap/`)
- **Track features and enhancements only—never bug fixes (`fix:`).** Keep `docs/ROADMAP.md` focused strictly on product features, integrations, and distribution milestones; bug fixes and patches belong exclusively in GitHub Issues and `docs/releases/`.
- **Add every approved new feature to its matching active Track table.** Whenever a new feature is requested directly by `@mlgitdev` OR surfaced indirectly via a GitHub issue (including external community issues) and `@mlgitdev` directs including it in the features table / roadmap, add it to the appropriate Track table in `docs/ROADMAP.md` (`Planned (Issue pending)` if no issue yet, or `Tracked` with `#issue` if an issue exists). Never create new `feat(...)` GitHub issues for unapproved roadmap ideas unprompted—open them only when `@mlgitdev` directs you to.
- **Graduate shipped features into the bottom `✅ Shipped Features` table (Option A).** Keep active Tracks (1–4) strictly focused on unshipped work. When a `feat:` / `major:` PR releases, move its row out of the active Track table into the bottom `## ✅ Shipped Features` table (`Version | Track | Feature | Issue / PR | Release Notes`) and keep `docs/ROADMAP.md`, `README.md`, `docs/SPEC.md`, `docs/download.md`, and `docs/wiki/` synchronized in the same PR. Enforced by `tests/test_roadmap.py`.

## Versioning & Release Notes
- **Bump root `VERSION` only when the compiled binary/assets change.** Changes to `app/`, `web/`, `assets/`, `NewsAlerts.spec`, `build.ps1`, or `requirements.txt` require a SemVer bump in root `VERSION` (`PATCH` fixes/refactors, `MINOR` features/integrations, `MAJOR` breaking changes). Pure docs (`README.md`, `docs/`, `AGENTS.md`) or standalone CI/agent-tooling edits must leave `VERSION` unchanged so `release.yml` skips cutting a new release tag.
- **Correlate every release with closed issues and PRs.** When `VERSION` is bumped, author `docs/releases/vX.Y.Z.md` and add the entry to `docs/RELEASES.md`, cataloging every closed issue under `### 🎯 Closed Issues` with clickable links to both the Issue and resolving PR.

## GitHub Wiki Synchronization (`docs/wiki/`)
- **Update wiki pages alongside user-facing changes.** Keep `docs/wiki/Home.md`, `Configuration-&-Secrets-Guide.md`, `Real-Time-Momentum-Screener.md`, and `Keyboard-Shortcuts-&-Hotkeys.md` current when features, settings, or hotkeys change.
- **Keep `docs/wiki/_Footer.md` in exact lockstep with root `VERSION`.** The footer badge (`<b>NewsAlerts vX.Y.Z</b>`) must match root `VERSION`. Push remote wiki updates after merge with `.\build.ps1 -Task wiki-sync` (Windows) or `python3 scripts/sync_wiki.py` (macOS/Linux), which also verifies `_Footer.md`.

## Screenshots, Privacy & Hero Pitch Brochure
- **Bump `VERSION` before capturing screenshots.** The topbar version badge rendered in live captures must match the target release version.
- **Capture borderless native viewports (`F11` / full-screen) with zero OS chrome.** Keep captures crisp, high-resolution, and strictly dark-mode institutional (zero AI-slop).
- **Strictly mask or scramble all credentials and personal identities.** Never expose live `sessionid`, Alpaca keys, Telegram bot tokens, account IDs, or personal usernames in `docs/img/` or public showcase images (`••••••••` / synthetic values only).
- **Regenerate hero imagery from source—never hand-edit generated binaries.** Update source captures in `docs/img/` or layout code in `scripts/make_social_preview.py`, then run `.venv\Scripts\python.exe scripts/make_social_preview.py` to regenerate `assets/social_preview.png`, `assets/hero.jpg`, and `web/img/hero.jpg`. Visually inspect the output via `read_file` to verify zero text overlap and legible badges.
