"""Contract tests for The Forgering Company branding, SignPath Foundation policy, and release attestations."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestSigningAndBranding(unittest.TestCase):
    def test_code_signing_policy_satisfies_signpath_requirements(self):
        policy_path = ROOT / "docs" / "CODE_SIGNING_POLICY.md"
        self.assertTrue(policy_path.is_file(), "docs/CODE_SIGNING_POLICY.md must exist")
        policy = policy_path.read_text(encoding="utf-8")
        self.assertIn("The Forgering Company", policy)
        self.assertIn(
            "Free code signing provided by SignPath.io, certificate by SignPath Foundation.",
            policy,
        )
        for role in ("Authors", "Reviewers", "Approvers"):
            self.assertIn(role, policy, f"Missing SignPath team role: {role}")
        self.assertIn("Privacy Policy", policy)
        self.assertIn("Apache License 2.0", policy)
        self.assertIn("GitHub Actions", policy)

    def test_readme_branded_apache_and_no_proprietary_claim(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("project is proprietary", readme.lower())
        self.assertIn("The Forgering Company", readme)
        self.assertIn("Apache License 2.0", readme)
        self.assertIn("docs/CODE_SIGNING_POLICY.md", readme)
        self.assertIn(
            "Free code signing provided by SignPath.io, certificate by SignPath Foundation.",
            readme,
        )

    def test_installer_and_about_ui_branded_for_the_forgering_company(self):
        iss = (ROOT / "installer" / "NewsAlerts.iss").read_text(encoding="utf-8")
        self.assertIn('#define MyAppPublisher "The Forgering Company"', iss)

        settings_js = (ROOT / "web" / "js" / "settings.js").read_text(encoding="utf-8")
        self.assertIn("The Forgering Company", settings_js)
        self.assertIn("Apache License 2.0", settings_js)
        self.assertIn("CODE_SIGNING_POLICY", settings_js)

    def test_pages_sidebar_footer_and_download_hub_include_branding_and_policy(self):
        sidebar = (ROOT / "_includes" / "sidebar.html").read_text(encoding="utf-8")
        self.assertIn("/docs/CODE_SIGNING_POLICY", sidebar)

        footer = (ROOT / "_includes" / "footer.html").read_text(encoding="utf-8")
        self.assertIn("The Forgering Company", footer)

        download = (ROOT / "docs" / "download.md").read_text(encoding="utf-8")
        self.assertIn("The Forgering Company", download)
        self.assertIn("SHA256SUMS.txt", download)
        self.assertIn("CODE_SIGNING_POLICY", download)

    def test_release_workflow_generates_checksums_and_attestations(self):
        workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertIn("id-token: write", workflow)
        self.assertIn("attestations: write", workflow)
        self.assertIn("SHA256SUMS.txt", workflow)
        self.assertIn("actions/attest-build-provenance@v2", workflow)

    def test_version_and_footer_lockstep_for_v3_5_1(self):
        ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        parts = tuple(int(x) for x in ver.split("."))
        self.assertGreaterEqual(parts, (3, 5, 1), f"Expected VERSION >= 3.5.1, got {ver}")

        wiki_footer = (ROOT / "docs" / "wiki" / "_Footer.md").read_text(encoding="utf-8")
        self.assertIn(f"NewsAlerts v{ver}", wiki_footer)
        self.assertIn("The Forgering Company", wiki_footer)

        spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        self.assertIn("The Forgering Company", spec)
        self.assertIn("CODE_SIGNING_POLICY.md", spec)
        self.assertIn("SHA256SUMS.txt", spec)
        self.assertIn("attest-build-provenance", spec)

        # Verify cache-buster query string parity across web/index.html and web/tape.html
        idx = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
        tape = (ROOT / "web" / "tape.html").read_text(encoding="utf-8")
        idx_vers = set(re.findall(r"\?v=(\d+)", idx))
        tape_vers = set(re.findall(r"\?v=(\d+)", tape))
        self.assertEqual(len(idx_vers), 1, f"Mixed cache-buster versions in index.html: {idx_vers}")
        self.assertEqual(idx_vers, tape_vers, f"Cache-buster mismatch: index={idx_vers} tape={tape_vers}")
        self.assertGreaterEqual(int(next(iter(idx_vers))), 20)


if __name__ == "__main__":
    unittest.main()
