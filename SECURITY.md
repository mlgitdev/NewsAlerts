# Security Policy

## Supported Versions

Security updates and patches are actively provided for the latest minor release series of **NewsAlerts** (published by **The Forging Company**). Please upgrade to the latest release from our [Download Hub](https://mlgitdev.github.io/NewsAlerts/download/) or [GitHub Releases](https://github.com/mlgitdev/NewsAlerts/releases).

| Version | Supported |
| :--- | :--- |
| `3.6.x` (Latest) | :white_check_mark: |
| `3.0.x` – `3.5.x` | :x: *(Upgrade to `3.6.x`)* |
| `< 3.0` | :x: |

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues.**

To report a security issue privately, use either of the following channels:

1. **GitHub Private Vulnerability Reporting (Preferred):** [Submit a Security Advisory](https://github.com/mlgitdev/NewsAlerts/security/advisories/new) directly on this repository.
2. **Direct Email:** Send a report to **`theforgingcompany-info@lekars.com`** with the subject `[Security] NewsAlerts — <brief summary>`.

Please include:
- A clear description of the vulnerability and affected component(s) (e.g., localhost API/CSRF guard, web UI XSS, credential storage, packaging/installer).
- Steps to reproduce or a minimal proof-of-concept.
- The NewsAlerts version (`vX.Y.Z`) and operating system (Windows x64, macOS arm64, or Linux x64/arm64).

### What to Expect
- **Acknowledgment:** You will receive an initial response within **48 hours** confirming receipt.
- **Triage & Updates:** We will investigate and provide a status update within **5 business days**, including severity assessment and planned remediation timeline.
- **If Accepted:** We will develop and test a fix in a private branch, release a patched SemVer version (`vX.Y.Z`) with updated `SHA256SUMS.txt` and GitHub Artifact Attestations, and credit you in the release notes (unless you prefer to remain anonymous).
- **If Declined / Out of Scope:** We will provide a clear technical explanation of why the report does not constitute an actionable vulnerability in NewsAlerts.

### Related Policies
- [Code Signing & Privacy Policy](docs/CODE_SIGNING_POLICY.md) — build provenance, SignPath Foundation attribution, and local-only credential storage guarantees.
- [Code of Conduct](CODE_OF_CONDUCT.md)
