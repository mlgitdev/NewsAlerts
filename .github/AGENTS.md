# CI & Release Workflows (`.github/`) Agent Guidelines

This directory holds GitHub Actions workflows (`ci.yml`, `release.yml`, `secret-scan.yml`, `pr-validator.yml`, `issue-validator.yml`, `stale-issues.yml`, `download-metrics.yml`) and PR/Issue templates. Follow [`.agents/principles.md`](../.agents/principles.md).

## Waiting & Verification Discipline
- **Watch the entire pipeline, not just initial PR checks.** `gh pr checks` only reflects jobs that have started; always use `.agents/skills/fix-ci/scripts/wait_for_ci.py` with explicit `--require` workflows and a `--settle` window so late-starting workflows are never missed.
- **Mandatory Post-Merge `main` Release Gate.** After merging any PR into `main`, wait for `Multi-OS CI & Execution Validation`, `Release Automation & Multi-OS Packaging`, and `Secret Scanning & Leak Detection` on the merged `main` SHA to complete with `success` before reporting the merge finished or proceeding to merge the next PR in a sequence.
- **Batch fixes into one push.** Read all failed job logs across Windows, macOS, and Linux (`gh run view <run-id> --log-failed`), fix every cause locally, and push once.

## Packaging, Versioning & Security
- **Never bypass the Package Verification Gate or Secret Scan.** `scripts/verify-packages.py` and `secret-scan.yml` protect every PR and release from broken executables and leaked credentials (`keys.toml`, `secrets.toml`, `signpath.secrets.toml`, `*.secrets.toml`, `secrets/*`, `.env`).
- **SignPath Actions Secrets & Zero-Exposure Rule.** Never read, `cat`, `grep`, or ask the user to paste SignPath tokens. The user stores local values only in gitignored `secrets/signpath.toml` or `signpath.secrets.toml` (template: `signpath.secrets.toml.example`) and syncs them directly via `.\scripts\sync_signpath_secrets.ps1` or GitHub Settings. Workflows reference only these canonical GitHub Actions names:
  - Secrets: `${{ secrets.SIGNPATH_API_TOKEN }}`, `${{ secrets.SIGNPATH_ORGANIZATION_ID }}`
  - Variables: `${{ vars.SIGNPATH_PROJECT_SLUG }}`, `${{ vars.SIGNPATH_SIGNING_POLICY_SLUG }}`, `${{ vars.SIGNPATH_ARTIFACT_CONFIGURATION_SLUG }}`
- **Keep `VERSION` untouched for pure docs/tooling PRs.** When no runtime binary files change (`app/`, `web/`, `assets/`, `NewsAlerts.spec`, `build.ps1`, `requirements.txt`), leave `VERSION` unchanged so `release.yml` cleanly skips cutting a new release tag on merge.
- **Keep executable icons cross-platform.** Windows requires Win32 DIB `assets/icon.ico` (sizes 16, 24, 32, 48, 64, 128, 256); macOS requires native `assets/icon.icns`; Linux requires transparent PNG `assets/app_icon_transparent.png` paired with `assets/NewsAlerts.desktop`.
- **Honor Issue & PR templates.** Every issue and PR must keep the required template headings so `issue-validator.yml` and `pr-validator.yml` pass cleanly.
