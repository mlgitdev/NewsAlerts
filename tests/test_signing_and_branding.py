"""Contract tests for The Forging Company branding, SignPath Foundation policy, and release attestations."""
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
        self.assertIn("The Forging Company", policy)
        self.assertNotIn("Forgering", policy)
        self.assertIn("theforgingcompany-info@lekars.com", policy)
        self.assertIn("https://app.theforgingcompany.lekars.com/NewsAlerts/", policy)
        self.assertNotIn("https://newsalerts.lekars.com", policy)
        self.assertNotIn("https://newsalerts.theforgingcompany.lekars.com", policy)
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
        self.assertIn("The Forging Company", readme)
        self.assertIn("Apache License 2.0", readme)
        self.assertIn("docs/CODE_SIGNING_POLICY.md", readme)
        self.assertIn(
            "Free code signing provided by SignPath.io, certificate by SignPath Foundation.",
            readme,
        )

    def test_installer_and_about_ui_branded_for_the_forging_company(self):
        iss = (ROOT / "installer" / "NewsAlerts.iss").read_text(encoding="utf-8")
        self.assertIn('#define MyAppPublisher "The Forging Company"', iss)

        settings_js = (ROOT / "web" / "js" / "settings.js").read_text(encoding="utf-8")
        self.assertIn("The Forging Company", settings_js)
        self.assertIn("Software built to endure", settings_js)
        self.assertIn("the_forging_company_mark.png", settings_js)
        self.assertIn("the_forging_company_logo.png", settings_js)
        self.assertIn("Apache License 2.0", settings_js)
        self.assertIn("CODE_SIGNING_POLICY", settings_js)

    def test_brand_logo_png_assets_exist_and_are_wired(self):
        for rel in (
            "assets/the_forging_company_mark.png",
            "assets/the_forging_company_logo.png",
            "web/img/the_forging_company_mark.png",
            "web/img/the_forging_company_logo.png",
        ):
            p = ROOT / rel
            self.assertTrue(p.is_file(), f"Missing brand asset: {rel}")
            data = p.read_bytes()
            self.assertTrue(data.startswith(b"\x89PNG\r\n\x1a\n"), f"{rel} is not a valid PNG")
            self.assertGreater(len(data), 1000, f"{rel} appears unexpectedly tiny")

        for rel in ("README.md", "_includes/footer.html", "docs/wiki/_Footer.md", "docs/CODE_SIGNING_POLICY.md", "docs/download.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("the_forging_company_logo.png", text, f"{rel} should embed the studio logo")
            self.assertNotIn("Forgering", text, f"{rel} should not contain the typo 'Forgering'")

        for rel in ("web/index.html", "_layouts/default.html"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("the_forging_company_mark.png", text, f"{rel} should display studio mark beside NewsAlerts logo")

    def test_security_and_code_of_conduct_files_exist_with_contact_method(self):
        sec_path = ROOT / "SECURITY.md"
        coc_path = ROOT / "CODE_OF_CONDUCT.md"
        self.assertTrue(sec_path.is_file(), "SECURITY.md must exist at repo root")
        self.assertTrue(coc_path.is_file(), "CODE_OF_CONDUCT.md must exist at repo root")

        sec = sec_path.read_text(encoding="utf-8")
        self.assertIn("# Security Policy", sec)
        self.assertIn("## Supported Versions", sec)
        self.assertIn("## Reporting a Vulnerability", sec)
        self.assertIn("3.5.x", sec)
        self.assertIn("theforgingcompany-info@lekars.com", sec)
        self.assertNotIn("5.1.x", sec)

        coc = coc_path.read_text(encoding="utf-8")
        self.assertTrue(coc.startswith("---\n"), "CODE_OF_CONDUCT.md must have Jekyll YAML front matter so GitHub Pages renders it (not 404)")
        self.assertIn("layout: default", coc)
        self.assertIn("Contributor Covenant Code of Conduct", coc)
        self.assertIn("theforgingcompany-info@lekars.com", coc)
        self.assertNotIn("[INSERT", coc)
        self.assertNotIn("at Contact method", coc)

    def test_signpath_secret_isolation_template_gitignore_and_agent_rules(self):
        tmpl_path = ROOT / "signpath.secrets.toml.example"
        self.assertTrue(tmpl_path.is_file(), "signpath.secrets.toml.example must exist")
        tmpl = tmpl_path.read_text(encoding="utf-8")
        for key in (
            "SIGNPATH_API_TOKEN",
            "SIGNPATH_ORGANIZATION_ID",
            "SIGNPATH_PROJECT_SLUG",
            "SIGNPATH_SIGNING_POLICY_SLUG",
            "SIGNPATH_ARTIFACT_CONFIGURATION_SLUG",
        ):
            self.assertIn(key, tmpl)

        script_path = ROOT / "scripts" / "sync_signpath_secrets.ps1"
        self.assertTrue(script_path.is_file(), "scripts/sync_signpath_secrets.ps1 must exist")
        script = script_path.read_text(encoding="utf-8")
        self.assertIn("gh secret set", script)
        self.assertIn("SIGNPATH_API_TOKEN", script)

        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("signpath.secrets.toml", gitignore)
        self.assertIn("*.secrets.toml", gitignore)

        secret_scan = (ROOT / ".github" / "workflows" / "secret-scan.yml").read_text(encoding="utf-8")
        self.assertIn("secrets\\.toml", secret_scan)

        cfg = (ROOT / "_config.yml").read_text(encoding="utf-8")
        self.assertIn("signpath.secrets.toml.example", cfg)

        agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("signpath.secrets.toml", agents)
        self.assertIn("SIGNPATH_API_TOKEN", agents)

        gh_agents = (ROOT / ".github" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("SIGNPATH_API_TOKEN", gh_agents)
        self.assertIn("SIGNPATH_ORGANIZATION_ID", gh_agents)
        self.assertIn("SIGNPATH_PROJECT_SLUG", gh_agents)
        self.assertIn("SIGNPATH_SIGNING_POLICY_SLUG", gh_agents)
        self.assertIn("SIGNPATH_ARTIFACT_CONFIGURATION_SLUG", gh_agents)

    def test_pages_sidebar_footer_and_download_hub_include_branding_and_policy(self):
        sidebar = (ROOT / "_includes" / "sidebar.html").read_text(encoding="utf-8")
        self.assertIn("/docs/CODE_SIGNING_POLICY", sidebar)

        footer = (ROOT / "_includes" / "footer.html").read_text(encoding="utf-8")
        self.assertIn("The Forging Company", footer)
        self.assertIn("https://freedns.afraid.org/", footer)
        self.assertIn(">Free DNS<", footer)

        download = (ROOT / "docs" / "download.md").read_text(encoding="utf-8")
        self.assertIn("The Forging Company", download)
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
        self.assertIn("The Forging Company", wiki_footer)

        spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        self.assertIn("The Forging Company", spec)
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
