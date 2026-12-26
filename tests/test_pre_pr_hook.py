"""Unit tests for .agents/hooks/pre_pr_build_review_gate.py and 1440p screenshot gate docs."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK_PATH = ROOT / ".agents" / "hooks" / "pre_pr_build_review_gate.py"
HOOKS_JSON_PATH = ROOT / ".agents" / "hooks.json"


def _load_hook():
    spec = importlib.util.spec_from_file_location("pre_pr_build_review_gate", HOOK_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )


class TestPrePrBuildReviewGateHook(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = _load_hook()

    def test_silent_on_non_build_and_non_push_commands(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            for cmd in (
                r".venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py'",
                "git status",
                "git diff --stat",
                r".venv\Scripts\python.exe -m compileall -q app run_app.py",
                r".\build.ps1 -Task worktree-new -Branch feat/x-1 -Base main",
                "git push --dry-run origin feat/x-1",
                "git push -n origin feat/x-1",
            ):
                res = self.mod.evaluate_post_tool_use(
                    {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}},
                    changed_files_fn=lambda _: ["app/main.py", "web/index.html"],
                    repo_root_fn=lambda _p, _c: repo,
                )
                self.assertEqual(res, {}, f"Expected silent empty dict for command: {cmd}")

    def test_silent_when_command_errored_failed_or_wrong_tool(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            for payload in (
                {
                    "toolCall": {"name": "run_command", "args": {"CommandLine": r".\build.ps1 -Task verify-packages"}},
                    "error": "exit status 1",
                },
                {
                    "toolCall": {"name": "run_command", "args": {"CommandLine": r".\build.ps1 -Task verify-packages"}},
                    "exitCode": 1,
                },
                {
                    "toolCall": {"name": "run_command", "args": {"CommandLine": r".\build.ps1 -Task verify-packages"}},
                    "toolResult": "Command exited with code 1.\n::error::Security violation: keys.toml detected",
                },
                {
                    "toolCall": {"name": "run_command", "args": {"CommandLine": "git push origin feat/x-1"}},
                    "toolResult": "error: failed to push some refs to 'origin'",
                },
                {"toolCall": {"name": "edit_file", "args": {"Path": "app/main.py"}}},
            ):
                res = self.mod.evaluate_post_tool_use(
                    payload,
                    changed_files_fn=lambda _: ["app/main.py"],
                    repo_root_fn=lambda _p, _c: repo,
                )
                self.assertEqual(res, {}, f"Expected silent no-op for failed/wrong payload: {payload}")

    def test_silent_on_docs_only_and_non_runtime_diffs(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "screenshot_review").mkdir()  # Even if dir exists, docs-only stays 100% silent
            for changed in (
                ["README.md", "docs/SPEC.md", "AGENTS.md", ".gitignore"],
                ["docs/AGENTS.md", ".agents/skills/ui-qa-pass/SKILL.md"],
                ["docs/ROADMAP.md", "tests/test_roadmap.py"],
                [".agents/hooks.json", ".agents/hooks/pre_pr_build_review_gate.py", "tests/test_pre_pr_hook.py"],
                [],
            ):
                for cmd in (
                    r".\build.ps1 -Task verify-packages",
                    r".\build.ps1 -Task build",
                    "python3 scripts/verify-packages.py",
                    "pyinstaller NewsAlerts.spec",
                    "git push -u origin docs/readme-only-193",
                ):
                    res = self.mod.evaluate_post_tool_use(
                        {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}},
                        changed_files_fn=lambda _r, files=changed: list(files),
                        repo_root_fn=lambda _p, _c: repo,
                    )
                    self.assertEqual(
                        res,
                        {},
                        f"Expected silent no-op for non-runtime diff {changed} on cmd {cmd}",
                    )

    def test_emits_1440p_and_dist_advisory_for_runtime_ui_asset_changes(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            for changed in (
                ["app/news.py"],
                ["web/js/news.js", "web/css/app.css"],
                ["assets/hero.jpg"],
                ["NewsAlerts.spec"],
            ):
                for cmd in (
                    r".\build.ps1 -Task verify-packages",
                    r".\build.ps1 -Task build",
                    "python3 scripts/verify-packages.py --dist dist",
                    "pyinstaller --clean NewsAlerts.spec",
                    "git push -u origin feat/fix-n-bug",  # -n inside branch name must NOT be treated as dry-run
                ):
                    res = self.mod.evaluate_post_tool_use(
                        {
                            "toolCall": {"name": "run_command", "args": {"CommandLine": cmd}},
                            "toolResult": "Command exited with code 0.\nAll checks passed.",
                        },
                        changed_files_fn=lambda _r, files=changed: list(files),
                        repo_root_fn=lambda _p, _c: repo,
                    )
                    self.assertEqual(list(res.keys()), ["overwriteResult"])
                    msg = res["overwriteResult"]
                    self.assertIn("All checks passed.", msg)
                    self.assertIn("2560x1440", msg)
                    self.assertIn("screenshot_review/", msg)
                    self.assertIn("docs/img/", msg)
                    self.assertIn("dist/NewsAlerts.exe", msg)
                    self.assertIn("dist/NewsAlerts-App/NewsAlerts.exe", msg)
                    self.assertIn("read_file", msg)
                    self.assertNotIn("WARNING:", msg)

    def test_warns_when_screenshot_review_exists_during_git_push(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            review_dir = repo / "screenshot_review"
            review_dir.mkdir()
            (review_dir / "01_hero_and_main_terminal_1440p.png").write_bytes(b"png")

            push_res = self.mod.evaluate_post_tool_use(
                {"toolCall": {"name": "run_command", "args": {"CommandLine": "git push -u origin feat/ui-168"}}},
                changed_files_fn=lambda _: ["web/js/news.js"],
                repo_root_fn=lambda _p, _c: repo,
            )
            self.assertIn("overwriteResult", push_res)
            self.assertIn("WARNING:", push_res["overwriteResult"])
            self.assertIn("screenshot_review/", push_res["overwriteResult"])

            # During build (pre-push), screenshot_review/ is expected to exist -> no push warning
            build_res = self.mod.evaluate_post_tool_use(
                {"toolCall": {"name": "run_command", "args": {"CommandLine": r".\build.ps1 -Task verify-packages"}}},
                changed_files_fn=lambda _: ["web/js/news.js"],
                repo_root_fn=lambda _p, _c: repo,
            )
            self.assertIn("overwriteResult", build_res)
            self.assertNotIn("WARNING:", build_res["overwriteResult"])

    def test_security_guards_redos_and_unc_path_rejection(self):
        # Verify disjoint _GIT_PUSH_RE does not backtrack exponentially
        adversarial_cmd = "git" + ' -C "a"' * 25 + " status"
        t0 = time.monotonic()
        self.assertEqual(self.mod.classify_command_trigger(adversarial_cmd), (False, False))
        self.assertLess(time.monotonic() - t0, 0.5)

        # Verify UNC / network paths are rejected before filesystem probing
        for bad_hint in (r"\\attacker\share\repo", "//attacker/share/repo", "bad\x00path"):
            self.assertTrue(self.mod._is_unsafe_path_hint(bad_hint))
        hints = self.mod._extract_command_dir_hints(r'git -C "\\attacker\share\repo" push origin main')
        self.assertEqual(hints, [])

    def test_end_to_end_cli_subprocess_with_real_git_repo_cross_os(self):
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            _git(repo, "init")
            _git(repo, "checkout", "-B", "main")
            _git(repo, "config", "user.email", "test@example.com")
            _git(repo, "config", "user.name", "Test User")
            _git(repo, "config", "commit.gpgsign", "false")
            (repo / "README.md").write_text("# NewsAlerts\n", encoding="utf-8")
            _git(repo, "add", "README.md")
            _git(repo, "commit", "-m", "initial")

            # Branch 1: docs-only off main -> CLI exits 0 with empty JSON {}
            _git(repo, "checkout", "-b", "docs/test", "main")
            (repo / "README.md").write_text("# NewsAlerts updated\n", encoding="utf-8")
            _git(repo, "add", "README.md")
            _git(repo, "commit", "-m", "docs: update readme")

            docs_payload = {
                "toolCall": {
                    "name": "run_command",
                    "args": {"CommandLine": f'git -C "{repo}" push origin docs/test'},
                },
                "cwd": str(repo),
            }
            proc = subprocess.run(
                [sys.executable, str(HOOK_PATH)],
                input=json.dumps(docs_payload),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=True,
            )
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(json.loads(proc.stdout), {})

            # Branch 2: runtime app/ change off main + untracked screenshot_review/
            _git(repo, "checkout", "-b", "feat/test", "main")
            (repo / "app").mkdir()
            (repo / "app" / "sample.py").write_text("X = 1\n", encoding="utf-8")
            _git(repo, "add", "app/sample.py")
            _git(repo, "commit", "-m", "feat(app): add sample")
            (repo / "screenshot_review").mkdir()

            # Verify BOTH PowerShell Set-Location and POSIX cd && command forms
            for cmd in (
                f'Set-Location "{repo}"; git push origin feat/test',
                f'cd -- "{repo}" && git push origin feat/test',
            ):
                runtime_payload = {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": cmd},
                    },
                    "cwd": str(ROOT),
                }
                proc2 = subprocess.run(
                    [sys.executable, str(HOOK_PATH)],
                    input=json.dumps(runtime_payload),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=True,
                )
                self.assertEqual(proc2.returncode, 0)
                out2 = json.loads(proc2.stdout)
                self.assertEqual(list(out2.keys()), ["overwriteResult"])
                self.assertIn("app/sample.py", out2["overwriteResult"])
                self.assertIn("WARNING:", out2["overwriteResult"])

            # Verify HEAD~1 fallback when committed directly on `main` without origin/main
            _git(repo, "checkout", "main")
            (repo / "web").mkdir()
            (repo / "web" / "index.html").write_text("<html></html>\n", encoding="utf-8")
            _git(repo, "add", "web/index.html")
            _git(repo, "commit", "-m", "feat(web): direct commit on main")
            main_changed = self.mod.get_changed_files(repo)
            self.assertIn("web/index.html", main_changed)

    def test_hooks_json_schema_cross_os_fallback_and_gitignore(self):
        hooks_cfg = json.loads(HOOKS_JSON_PATH.read_text(encoding="utf-8"))
        self.assertIn("pre-pr-build-review-gate", hooks_cfg)
        entry = hooks_cfg["pre-pr-build-review-gate"]
        self.assertIn("PostToolUse", entry)
        groups = entry["PostToolUse"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["matcher"], "run_command")
        cmd = groups[0]["hooks"][0]["command"]

        # Verify exact cross-OS fallback chain matches existing hooks
        compile_cmd = hooks_cfg["python-compile-check"]["PostToolUse"][0]["hooks"][0]["command"]
        expected_cmd = compile_cmd.replace("python_compile_check.py", "pre_pr_build_review_gate.py")
        self.assertEqual(cmd, expected_cmd)

        gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("screenshot_review/", gitignore)

    def test_docs_and_skills_codify_1440p_qa_and_screenshot_review_gate(self):
        for rel in (
            "AGENTS.md",
            "web/AGENTS.md",
            "docs/AGENTS.md",
            ".agents/skills/ui-qa-pass/SKILL.md",
            ".agents/skills/release-prep/SKILL.md",
        ):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("2560", text, f"{rel} missing 2560x1440 viewport/capture spec")
            self.assertIn("screenshot_review/", text, f"{rel} missing screenshot_review/ staging rule")
            self.assertIn("docs-only", text, f"{rel} missing docs-only exemption")


if __name__ == "__main__":
    unittest.main()
