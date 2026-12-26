---
layout: default
title: Code Signing & Privacy Policy
description: Official open-source code signing, build provenance, and privacy policy for NewsAlerts by The Forging Company.
---

# 🔐 Code Signing & Privacy Policy

<p>
  <img src="../assets/the_forging_company_logo.png" alt="The Forging Company — Software built to endure" height="40" />
</p>

**Project:** NewsAlerts  
**Brand / Publisher:** **The Forging Company** — *Software built to endure* (`lekars.com`)  
**Repository:** [github.com/mlgitdev/NewsAlerts](https://github.com/mlgitdev/NewsAlerts)  
**License:** [Apache License 2.0](../LICENSE) *(OSI-approved open-source license; zero proprietary or dual-licensed components)*

---

## 1. Code Signing Attribution

> **Free code signing provided by SignPath.io, certificate by SignPath Foundation.**

Windows release binaries produced by our automated GitHub Actions release pipeline are prepared for Authenticode code signing through the **SignPath Foundation** open-source program. Every release also publishes cryptographic `SHA256SUMS.txt` digests and Sigstore-backed **GitHub Artifact Attestations** (`actions/attest-build-provenance`) across Windows, macOS, and Linux packages.

---

## 2. Team Roles & Governance

All changes to `main` flow exclusively through pull requests with automated Multi-OS CI validation, secret-leak scanning, and deterministic package verification (`scripts/verify-packages.py`). Multi-Factor Authentication (MFA) is enforced on maintainer GitHub accounts.

| Role | Responsibility | Members |
| :--- | :--- | :--- |
| **Authors** | Write and submit source code, documentation, and workflow pull requests | `@mlgitdev` (Mike Lekar — The Forging Company) & public GitHub contributors via PR |
| **Reviewers** | Review pull requests, verify test/QA evidence, and enforce security & spec parity | `@mlgitdev` (Mike Lekar — The Forging Company) |
| **Approvers** | Approve release merges into `main` and authorize official SignPath release signing requests | `@mlgitdev` (Mike Lekar — The Forging Company) |

---

## 3. Signing Scope & Build Integrity

- **Trusted Build Environment:** Official binaries are built exclusively by GitHub Actions ([`.github/workflows/release.yml`](https://github.com/mlgitdev/NewsAlerts/blob/main/.github/workflows/release.yml)) directly from public commits on `main` — never from local developer workstations.
- **Covered Windows Artifacts:**
  - `NewsAlerts-Setup-vX.Y.Z.exe` (Inno Setup per-user Windows x64 installer, publisher `The Forging Company`)
  - `NewsAlerts.exe` (PyInstaller standalone Windows x64 executable inside `NewsAlerts-Windows-x64.zip` and `NewsAlerts-App\`)
- **Automated Verification Gate:** Before publication, every release passes `scripts/verify-packages.py` (PE header validation, archive structure checks, and zero-secret auditing) plus `SHA256SUMS.txt` generation and GitHub Build Provenance Attestations.
- **How Users Can Verify Releases:**

```powershell
# Windows: verify SHA-256 checksum against SHA256SUMS.txt from the GitHub Release
Get-FileHash .\NewsAlerts-Setup-v3.5.1.exe -Algorithm SHA256

# Verify GitHub Build Provenance Attestation (requires GitHub CLI)
gh attestation verify .\NewsAlerts-Setup-v3.5.1.exe --owner mlgitdev
```

---

## 4. Privacy Policy

**NewsAlerts** is a local desktop application built with privacy and zero telemetry by design:

- **Zero Telemetry or Tracking:** NewsAlerts does **not** collect, log, sell, or transmit usage analytics, crash telemetry, personal information, or trading activity to The Forging Company or any third-party analytics service.
- **Local-Only Credential Storage:** Optional user credentials (TradingView session cookies, Alpaca API keys, Telegram bot tokens, and optional BYOK provider keys stored in `keys.toml`) are stored exclusively on the user's local machine inside the OS user configuration directory (`%APPDATA%\NewsAlerts\`, `~/Library/Application Support/NewsAlerts/`, or `~/.config/NewsAlerts/`) and are never transmitted anywhere except directly to the user-configured third-party provider APIs. Secrets in `keys.toml` are never written to `config.json`, settings exports, or crash logs.
- **Direct Outbound Connections:** Network requests initiated by the application go strictly to:
  1. Market data & news feeds configured by the user (TradingView, Benzinga/wire endpoints, BamSEC & public SEC EDGAR `data.sec.gov` / `sec.gov` filings, Alpaca Markets short-borrow API).
  2. Optional user-configured Telegram Bot API for outbound push alerts.
  3. **User-Configured BYOK Endpoints (100% Disabled by Default / Opt-In Only):** All Bring-Your-Own-Key (BYOK) integrations are strictly disabled out of the box—NewsAlerts makes **zero** outbound requests to these endpoints unless the user explicitly enables the feature in Settings **and** supplies their own API key in local `keys.toml` (or connects OAuth in the planned Agentic AI Sidebar):
     - `api.alphai.io` — optional AlphAI SEC Form 8-K Offering Overlay (`#153`), AlphAI AI-Scored News (`#168`), AlphAI News-Activity Radar (`#169`), AlphAI SEC Form 4 Insider Trading Tracker (`#170`), and AlphAI Filing-Read Earnings (`#186`).
     - `finnhub.io` — optional Finnhub Free-Tier Earnings Consensus / 4-Quarter Surprises and Company News (`#186`, authenticated via `X-Finnhub-Token` header using `[finnhub].api_key` in local `keys.toml`).
     - `mcp.alphai.io` — planned optional AlphAI MCP server connector for the opt-in Agentic AI Sidebar (`#149`).
  4. Optional startup/manual update check against the public GitHub Releases API (`https://api.github.com/repos/mlgitdev/NewsAlerts/releases/latest`), which sends no personal data and can be disabled in **Settings → About**.

---

## 5. Security & Contact

- **Homepage:** [app.theforgingcompany.lekars.com/NewsAlerts](https://app.theforgingcompany.lekars.com/NewsAlerts/) *(official studio app URL / [mlgitdev.github.io/NewsAlerts/](https://mlgitdev.github.io/NewsAlerts/))*
- **Security / Code Signing Inquiries:** Open a GitHub issue or email `theforgingcompany-info@lekars.com` (**The Forging Company**, `lekars.com`).
- **Source Code & Releases:** [github.com/mlgitdev/NewsAlerts](https://github.com/mlgitdev/NewsAlerts) · [Official Download Hub](../download/)
