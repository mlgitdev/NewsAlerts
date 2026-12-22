"""Unit tests for .agents/skills/fix-ci/scripts/wait_for_ci.py and NewsAlerts skill integrity."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WAITER_PATH = ROOT / ".agents" / "skills" / "fix-ci" / "scripts" / "wait_for_ci.py"


def _load_waiter():
    spec = importlib.util.spec_from_file_location("wait_for_ci", WAITER_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


class _FakeClock:
    def __init__(self) -> None:
        self.t = 0.0

    def now(self) -> float:
        return self.t

    def sleep(self, sec: float) -> None:
        self.t += max(0.0, sec)


class TestWaitForCI(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = _load_waiter()

    def test_succeeds_after_settle_when_all_required_workflows_pass(self):
        clock = _FakeClock()
        polls = [
            [{"databaseId": 1, "workflowName": "Multi-OS CI & Execution Validation", "status": "in_progress", "conclusion": None, "attempt": 1}],
            [
                {"databaseId": 1, "workflowName": "Multi-OS CI & Execution Validation", "status": "completed", "conclusion": "success", "attempt": 1},
                {"databaseId": 2, "workflowName": "Release Automation & Multi-OS Packaging", "status": "in_progress", "conclusion": None, "attempt": 1},
            ],
            [
                {"databaseId": 1, "workflowName": "Multi-OS CI & Execution Validation", "status": "completed", "conclusion": "success", "attempt": 1},
                {"databaseId": 2, "workflowName": "Release Automation & Multi-OS Packaging", "status": "completed", "conclusion": "success", "attempt": 1},
            ],
        ]
        idx = {"i": 0}

        def fake_list(sha, left):
            out = polls[min(idx["i"], len(polls) - 1)]
            idx["i"] += 1
            return out

        rc = self.mod.wait_for_commit(
            sha="abc1234",
            required_workflows=["Multi-OS CI & Execution Validation", "Release Automation & Multi-OS Packaging"],
            timeout=300,
            interval=10,
            settle=30,
            list_fn=fake_list,
            monotonic_fn=clock.now,
            sleep_fn=clock.sleep,
            log_fn=lambda _: None,
        )
        self.assertEqual(rc, 0)
        # Must wait at least the settle duration after last completion
        self.assertGreaterEqual(clock.now(), 50.0)

    def test_returns_1_on_failed_workflow_after_required_workflows_finish(self):
        clock = _FakeClock()
        runs = [
            {"databaseId": 1, "workflowName": "Multi-OS CI & Execution Validation", "status": "completed", "conclusion": "failure", "attempt": 1, "url": "https://example/1"},
            {"databaseId": 2, "workflowName": "Secret Scanning & Leak Detection", "status": "completed", "conclusion": "success", "attempt": 1},
        ]
        rc = self.mod.wait_for_commit(
            sha="abc1234",
            required_workflows=["Multi-OS CI & Execution Validation", "Secret Scanning & Leak Detection"],
            timeout=200,
            interval=10,
            settle=20,
            list_fn=lambda sha, left: runs,
            monotonic_fn=clock.now,
            sleep_fn=clock.sleep,
            log_fn=lambda _: None,
        )
        self.assertEqual(rc, 1)

    def test_returns_2_after_three_consecutive_api_errors(self):
        clock = _FakeClock()
        calls = {"n": 0}

        def boom(sha, left):
            calls["n"] += 1
            raise RuntimeError("gh api unavailable")

        rc = self.mod.wait_for_commit(
            sha="abc1234",
            timeout=200,
            interval=5,
            settle=10,
            list_fn=boom,
            monotonic_fn=clock.now,
            sleep_fn=clock.sleep,
            log_fn=lambda _: None,
        )
        self.assertEqual(rc, 2)
        self.assertEqual(calls["n"], 3)

    def test_returns_3_when_no_runs_register_within_grace(self):
        clock = _FakeClock()
        rc = self.mod.wait_for_commit(
            sha="abc1234",
            timeout=200,
            interval=10,
            settle=10,
            no_run_grace=30,
            list_fn=lambda sha, left: [],
            monotonic_fn=clock.now,
            sleep_fn=clock.sleep,
            log_fn=lambda _: None,
        )
        self.assertEqual(rc, 3)

    def test_returns_124_when_required_workflow_never_appears_before_timeout(self):
        clock = _FakeClock()
        runs = [
            {"databaseId": 1, "workflowName": "Multi-OS CI & Execution Validation", "status": "completed", "conclusion": "success", "attempt": 1},
        ]
        rc = self.mod.wait_for_commit(
            sha="abc1234",
            required_workflows=["Multi-OS CI & Execution Validation", "Release Automation & Multi-OS Packaging"],
            timeout=60,
            interval=10,
            settle=20,
            list_fn=lambda sha, left: runs,
            monotonic_fn=clock.now,
            sleep_fn=clock.sleep,
            log_fn=lambda _: None,
        )
        self.assertEqual(rc, 124)

    def test_resolve_sha_accepts_full_hex_without_git(self):
        full = "A" * 40
        self.assertEqual(self.mod.resolve_sha(full), "a" * 40)

    def test_resolve_sha_expands_short_ref_to_40_chars(self):
        resolved = self.mod.resolve_sha("HEAD")
        self.assertEqual(len(resolved), 40)
        self.assertTrue(all(c in "0123456789abcdef" for c in resolved))


class TestAgentSkillsCatalog(unittest.TestCase):
    def test_all_workspace_skills_have_valid_frontmatter(self):
        skills_dir = ROOT / ".agents" / "skills"
        expected = {"issue", "fix-ci", "story-kickoff", "ui-qa-pass", "spec-sync"}
        found = {p.parent.name for p in skills_dir.glob("*/SKILL.md")}
        self.assertTrue(expected.issubset(found), f"Missing skills: {expected - found}")

        for name in expected:
            text = (skills_dir / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---"), f"{name}/SKILL.md missing YAML frontmatter")
            self.assertIn(f"name: {name}", text)
            self.assertIn("description:", text)

    def test_agents_md_enforces_post_merge_release_gate_and_settings(self):
        agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("Mandatory Post-Merge CI & Release Completion Gate", agents_md)
        self.assertIn("Release Automation & Multi-OS Packaging", agents_md)
        self.assertIn("## Agent workflow settings", agents_md)
        self.assertIn("wait_for_ci.py", agents_md)
        self.assertIn("spec-sync", agents_md)
        self.assertIn("Copilot", agents_md)
        self.assertIn("gh pr checks", agents_md)

    def test_spec_md_matches_live_architecture_and_has_no_stale_contracts(self):
        spec_md = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        for required in ("server.py", "power.py", "version.py", "/api/set_power", "bamsec_url", "all_filings"):
            self.assertIn(required, spec_md)
        for stale in ('country = "United States"', "window.pywebview.api"):
            self.assertNotIn(stale, spec_md)

    def test_nested_agents_guides_exist_and_are_indexed_in_root_agents_md(self):
        agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for rel in (
            "app/AGENTS.md",
            "web/AGENTS.md",
            "tests/AGENTS.md",
            "docs/AGENTS.md",
            ".github/AGENTS.md",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"Missing nested guide: {rel}")
            self.assertIn(rel, agents_md, f"Root AGENTS.md does not index {rel}")

    def test_principles_and_authoring_guide_exist_and_root_agents_stays_lean(self):
        agents_md = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for rel in (
            ".agents/principles.md",
            ".agents/guides/authoring-agents-and-skills.md",
        ):
            self.assertTrue((ROOT / rel).is_file(), f"Missing agent reference: {rel}")
            self.assertIn(rel, agents_md, f"Root AGENTS.md does not link {rel}")
        line_count = len(agents_md.splitlines())
        self.assertLess(
            line_count,
            200,
            f"Root AGENTS.md grew to {line_count} lines; keep it lean (<200 lines) via progressive disclosure",
        )


if __name__ == "__main__":
    unittest.main()
