"""Unit tests for Issue #157: docs/README-only CI build skipping (file types + title/[tag] checks)."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLASSIFIER_PATH = ROOT / "scripts" / "ci_change_classifier.py"
CI_YML_PATH = ROOT / ".github" / "workflows" / "ci.yml"


def _load_classifier():
    spec = importlib.util.spec_from_file_location("ci_change_classifier", CLASSIFIER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestCIChangeClassifier(unittest.TestCase):
    def test_readme_only_metrics_pr_skips_all_builds(self):
        self.assertTrue(CLASSIFIER_PATH.is_file(), "Missing scripts/ci_change_classifier.py")
        mod = _load_classifier()
        res = mod.classify_ci_scope(
            changed_files=["README.md"],
            title="chore(metrics): update README download analytics (2026-12-22)",
        )
        self.assertFalse(res["run_builds"])
        self.assertFalse(res["run_fast_tests"])
        self.assertTrue(res["title_skip_intent"])
        self.assertTrue(res["files_docs_only"])

    def test_docs_and_agents_only_with_bracket_marker_or_docs_prefix_skips_builds(self):
        mod = _load_classifier()
        files = [
            "README.md",
            "docs/ROADMAP.md",
            "docs/wiki/Home.md",
            "docs/img/bamsec_8k_offerings.png",
            "AGENTS.md",
            "docs/AGENTS.md",
            ".agents/skills/spec-sync/SKILL.md",
            ".github/ISSUE_TEMPLATE/task.md",
            "_config.yml",
        ]
        for title in (
            "docs(roadmap): update roadmap milestones",
            "[docs-only]: refresh docs and wiki links",
            "[skip-build] update README badge",
            "[readme-only]: fix markdown table",
            "chore(docs): tidy wiki footer",
            "task(docs): update guide wording",
        ):
            res = mod.classify_ci_scope(changed_files=files, title=title)
            self.assertFalse(res["run_builds"], f"Expected skip for {title}")
            self.assertFalse(res["run_fast_tests"], f"Expected no fast tests for docs-only {title}")

    def test_github_pages_templates_and_root_policy_docs_skip_all_builds(self):
        mod = _load_classifier()
        pages_files = [
            "_layouts/default.html",
            "_includes/sidebar.html",
            "_includes/footer.html",
            "_includes/styles.html",
            "_config.yml",
            "docs/ROADMAP.md",
            "SECURITY.md",
            "CODE_OF_CONDUCT.md",
        ]
        res = mod.classify_ci_scope(
            changed_files=pages_files,
            title="docs(pages): add Roadmap link next to Download in GitHub Pages navigation",
        )
        self.assertFalse(res["run_builds"], "GitHub Pages templates must NOT trigger heavy multi-OS builds")
        self.assertFalse(res["run_fast_tests"], "Pure Pages/docs changes without tests/ should skip fast unit tests too")
        self.assertTrue(res["files_docs_only"])
        self.assertTrue(res["title_skip_intent"])

    def test_github_pages_templates_plus_tests_runs_fast_tests_only(self):
        mod = _load_classifier()
        res = mod.classify_ci_scope(
            changed_files=[
                "_layouts/default.html",
                "_includes/sidebar.html",
                "_includes/footer.html",
                "docs/ROADMAP.md",
                "docs/SPEC.md",
                "tests/test_pages_layout.py",
                "tests/test_roadmap.py",
            ],
            title="docs(pages): add Roadmap link next to Download in GitHub Pages navigation",
        )
        self.assertFalse(res["run_builds"], "Pages templates + contract tests must skip heavy 4-OS builds")
        self.assertTrue(res["run_fast_tests"], "Pages templates + contract tests should run fast Ubuntu unit tests")

    def test_docs_plus_unit_tests_only_runs_fast_tests_without_heavy_os_builds(self):
        mod = _load_classifier()
        res = mod.classify_ci_scope(
            changed_files=["docs/ROADMAP.md", "AGENTS.md", "tests/test_roadmap.py"],
            title="docs(roadmap): add Feature Roadmap SSOT and tests",
        )
        self.assertFalse(res["run_builds"])
        self.assertTrue(res["run_fast_tests"])

    def test_runtime_code_or_workflow_files_always_force_full_builds_even_with_skip_title(self):
        mod = _load_classifier()
        must_build_paths = [
            "app/main.py",
            "web/js/news.js",
            "web/css/app.css",
            "web/index.html",
            "_includes/script.js",
            "_layouts/helper.py",
            "assets/icon.ico",
            "scripts/ci_change_classifier.py",
            ".agents/skills/fix-ci/scripts/wait_for_ci.py",
            ".github/workflows/ci.yml",
            "Formula/newsalerts.rb",
            "Casks/newsalerts.rb",
            "VERSION",
            "NewsAlerts.spec",
            "requirements.txt",
            "install.sh",
            "build.ps1",
            "Makefile",
        ]
        for path in must_build_paths:
            res = mod.classify_ci_scope(
                changed_files=["README.md", path],
                title="docs(readme): [skip-build] sneaky code change",
            )
            self.assertTrue(res["run_builds"], f"Path {path} MUST force full multi-OS builds")
            self.assertFalse(res["files_docs_only"], f"Path {path} must not be classified as docs-only")

    def test_empty_changed_files_fails_safe_to_full_builds(self):
        mod = _load_classifier()
        res = mod.classify_ci_scope(changed_files=[], title="docs: [skip-build] empty diff")
        self.assertTrue(res["run_builds"])

    def test_git_changed_files_uses_three_dot_merge_base_diff(self):
        src = CLASSIFIER_PATH.read_text(encoding="utf-8")
        self.assertIn('f"{base_ref}...{head_ref}"', src)

    def test_ci_yml_and_agent_docs_wire_skip_builds_on_pr_and_main(self):
        ci_text = CI_YML_PATH.read_text(encoding="utf-8")
        self.assertIn("detect-changes:", ci_text)
        self.assertIn("scripts/ci_change_classifier.py", ci_text)
        self.assertIn("needs: detect-changes", ci_text)
        self.assertIn("needs.detect-changes.outputs.run_builds == 'true'", ci_text)
        self.assertIn("needs.detect-changes.outputs.run_fast_tests == 'true'", ci_text)
        self.assertIn("unit-tests-fast:", ci_text)
        self.assertIn("sync-wiki:", ci_text)

        for rel in ("AGENTS.md", ".github/AGENTS.md", "README.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("skip-build", text.lower(), f"{rel} missing docs/README CI build-skip guidance")


if __name__ == "__main__":
    unittest.main()
