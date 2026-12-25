"""Unit tests for Issue #188: strictly scoped metrics PR verifier & SHA-pinned retry auto-merge helper."""
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERIFY_METRICS_PATH = ROOT / "scripts" / "verify_metrics_pr.py"
AUTOMERGE_PATH = ROOT / "scripts" / "automerge_pr.py"
METRICS_WF_PATH = ROOT / ".github" / "workflows" / "metrics-automerge.yml"
HOMEBREW_WF_PATH = ROOT / ".github" / "workflows" / "homebrew-automerge.yml"
DOWNLOAD_WF_PATH = ROOT / ".github" / "workflows" / "download-metrics.yml"

SAMPLE_SHA = "a" * 40
MOVED_SHA = "b" * 40

SAMPLE_BASE_README = """# NewsAlerts

<!-- DOWNLOAD_ANALYTICS:START -->

| Metric | Lifetime Total | Recent / Change |
|---|---:|---:|
| **Release Asset Downloads** | **259** | +10 vs prior snapshot |

<details>
<summary>Breakdown</summary>
<table><tbody><tr><td>Windows Setup (.exe)</td><td align="right">45</td></tr></tbody></table>
</details>

<sub>Snapshot updated: `2026-12-24` (UTC) · Full daily CSV on [`metrics` branch](https://github.com/mlgitdev/NewsAlerts/tree/metrics).</sub>

<!-- DOWNLOAD_ANALYTICS:END -->

## Footer
"""

SAMPLE_HEAD_README = """# NewsAlerts

<!-- DOWNLOAD_ANALYTICS:START -->

| Metric | Lifetime Total | Recent / Change |
|---|---:|---:|
| **Release Asset Downloads** | **269** | +10 vs prior snapshot |

<details>
<summary>Breakdown</summary>
<table><tbody><tr><td>Windows Setup (.exe)</td><td align="right">47</td></tr></tbody></table>
</details>

<sub>Snapshot updated: `2026-12-25` (UTC) · Full daily CSV on [`metrics` branch](https://github.com/mlgitdev/NewsAlerts/tree/metrics).</sub>

<!-- DOWNLOAD_ANALYTICS:END -->

## Footer
"""


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestVerifyMetricsPR(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = _load("verify_metrics_pr", VERIFY_METRICS_PATH)

    def test_valid_metrics_only_pr_passes(self):
        res = self.mod.verify_metrics_pr(
            head_ref="chore/readme-download-metrics",
            base_ref="main",
            changed_files=["README.md"],
            base_readme=SAMPLE_BASE_README,
            head_readme=SAMPLE_HEAD_README,
            repo="mlgitdev/NewsAlerts",
            same_repo=True,
            is_draft=False,
        )
        self.assertEqual(res["branch"], "chore/readme-download-metrics")
        self.assertEqual(res["changed_files"], ["README.md"])

    def test_rejects_forks_drafts_wrong_branch_extra_and_whitespace_files(self):
        for kwargs in (
            {"same_repo": False},
            {"is_draft": True},
            {"head_ref": "feat/sneaky-123"},
            {"changed_files": ["README.md", "app/main.py"]},
            {"changed_files": ["README.md", "README.md "]},
            {"changed_files": [" README.md"]},
        ):
            params = dict(
                head_ref="chore/readme-download-metrics",
                base_ref="main",
                changed_files=["README.md"],
                base_readme=SAMPLE_BASE_README,
                head_readme=SAMPLE_HEAD_README,
            )
            params.update(kwargs)
            with self.assertRaises(self.mod.VerificationError, msg=f"Should reject {kwargs}"):
                self.mod.verify_metrics_pr(**params)

    def test_rejects_edits_outside_download_analytics_markers(self):
        tampered_before = SAMPLE_HEAD_README.replace("# NewsAlerts", "# Tampered")
        with self.assertRaises(self.mod.VerificationError):
            self.mod.verify_metrics_pr(
                head_ref="chore/readme-download-metrics",
                base_ref="main",
                changed_files=["README.md"],
                base_readme=SAMPLE_BASE_README,
                head_readme=tampered_before,
            )

        tampered_after = SAMPLE_HEAD_README.replace("## Footer", "## Tampered")
        with self.assertRaises(self.mod.VerificationError):
            self.mod.verify_metrics_pr(
                head_ref="chore/readme-download-metrics",
                base_ref="main",
                changed_files=["README.md"],
                base_readme=SAMPLE_BASE_README,
                head_readme=tampered_after,
            )

    def test_rejects_noop_disallowed_html_event_handlers_and_external_urls(self):
        with self.assertRaises(self.mod.VerificationError):
            self.mod.verify_metrics_pr(
                head_ref="chore/readme-download-metrics",
                base_ref="main",
                changed_files=["README.md"],
                base_readme=SAMPLE_BASE_README,
                head_readme=SAMPLE_BASE_README,
            )
        for bad_snippet in (
            "<script>alert(1)</script>",
            '<img src="https://evil.example/x.png">',
            '<a href="https://evil.example/NewsAlerts.exe">Update</a>',
            '<td onclick="alert(1)">47</td>',
            "[Download](https://evil.example/NewsAlerts.exe)",
        ):
            injected = SAMPLE_HEAD_README.replace("269", bad_snippet)
            with self.assertRaises(self.mod.VerificationError, msg=f"Should reject {bad_snippet}"):
                self.mod.verify_metrics_pr(
                    head_ref="chore/readme-download-metrics",
                    base_ref="main",
                    changed_files=["README.md"],
                    base_readme=SAMPLE_BASE_README,
                    head_readme=injected,
                )


class TestAutomergeHelper(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = _load("automerge_pr", AUTOMERGE_PATH)

    def test_direct_merge_when_clean_pins_head_sha(self):
        calls = []

        def fake_runner(cmd):
            calls.append(list(cmd))
            if cmd[:3] == ["gh", "pr", "view"]:
                return 0, json.dumps({
                    "state": "OPEN",
                    "mergeStateStatus": "CLEAN",
                    "autoMergeRequest": None,
                    "headRefOid": SAMPLE_SHA,
                }), ""
            if cmd[:3] == ["gh", "pr", "merge"]:
                return 0, "Merged PR #183", ""
            return 1, "", "unexpected"

        ok, msg = self.mod.automerge_pr(
            183,
            expected_head_sha=SAMPLE_SHA,
            max_attempts=3,
            initial_delay=0,
            runner=fake_runner,
            sleeper=lambda _: None,
        )
        self.assertTrue(ok, msg)
        self.assertIn(
            ["gh", "pr", "merge", "183", "--squash", "--delete-branch", "--match-head-commit", SAMPLE_SHA],
            calls,
        )

    def test_aborts_immediately_if_head_sha_moved_after_verification(self):
        calls = []

        def fake_runner(cmd):
            calls.append(list(cmd))
            if cmd[:3] == ["gh", "pr", "view"]:
                return 0, json.dumps({
                    "state": "OPEN",
                    "mergeStateStatus": "CLEAN",
                    "autoMergeRequest": None,
                    "headRefOid": MOVED_SHA,
                }), ""
            return 1, "", "unexpected"

        ok, msg = self.mod.automerge_pr(
            183,
            expected_head_sha=SAMPLE_SHA,
            max_attempts=3,
            initial_delay=0,
            runner=fake_runner,
            sleeper=lambda _: None,
        )
        self.assertFalse(ok)
        self.assertIn("head sha moved", msg.lower())
        self.assertEqual(len(calls), 1)

    def test_clean_status_error_on_auto_falls_back_to_sha_pinned_direct_merge(self):
        calls = []

        def fake_runner(cmd):
            calls.append(list(cmd))
            if cmd[:3] == ["gh", "pr", "view"]:
                return 0, json.dumps({
                    "state": "OPEN",
                    "mergeStateStatus": "UNKNOWN",
                    "autoMergeRequest": None,
                    "headRefOid": SAMPLE_SHA,
                }), ""
            if "--auto" in cmd:
                return 1, "", "GraphQL: Pull request is in clean status (enablePullRequestAutoMerge)"
            if cmd[:3] == ["gh", "pr", "merge"]:
                return 0, "Squashed and merged", ""
            return 1, "", "unexpected"

        ok, msg = self.mod.automerge_pr(
            183,
            expected_head_sha=SAMPLE_SHA,
            max_attempts=3,
            initial_delay=0,
            runner=fake_runner,
            sleeper=lambda _: None,
        )
        self.assertTrue(ok, msg)
        self.assertIn(
            ["gh", "pr", "merge", "183", "--auto", "--squash", "--delete-branch", "--match-head-commit", SAMPLE_SHA],
            calls,
        )
        self.assertIn(
            ["gh", "pr", "merge", "183", "--squash", "--delete-branch", "--match-head-commit", SAMPLE_SHA],
            calls,
        )

    def test_behind_updates_branch_and_exits_cleanly_for_fresh_synchronize_verify(self):
        calls = []

        def fake_runner(cmd):
            calls.append(list(cmd))
            if cmd[:3] == ["gh", "pr", "view"]:
                return 0, json.dumps({
                    "state": "OPEN",
                    "mergeStateStatus": "BEHIND",
                    "autoMergeRequest": None,
                    "headRefOid": SAMPLE_SHA,
                }), ""
            if cmd[:3] == ["gh", "pr", "update-branch"]:
                return 0, "Updated branch", ""
            return 1, "", "unexpected"

        ok, msg = self.mod.automerge_pr(
            183,
            expected_head_sha=SAMPLE_SHA,
            max_attempts=4,
            initial_delay=2,
            runner=fake_runner,
            sleeper=lambda _: None,
        )
        self.assertTrue(ok, msg)
        self.assertIn(["gh", "pr", "update-branch", "183"], calls)
        self.assertFalse(any(c[:3] == ["gh", "pr", "merge"] for c in calls))

    def test_retries_transient_error_and_respects_already_merged(self):
        sleeps = []
        attempt = {"n": 0}

        def fake_runner(cmd):
            if cmd[:3] == ["gh", "pr", "view"]:
                attempt["n"] += 1
                if attempt["n"] == 1:
                    return 0, json.dumps({
                        "state": "OPEN",
                        "mergeStateStatus": "BLOCKED",
                        "autoMergeRequest": None,
                        "headRefOid": SAMPLE_SHA,
                    }), ""
                return 0, json.dumps({
                    "state": "MERGED",
                    "mergeStateStatus": "UNKNOWN",
                    "autoMergeRequest": None,
                    "headRefOid": SAMPLE_SHA,
                }), ""
            if "--auto" in cmd:
                return 1, "", "HTTP 502 Bad Gateway"
            return 1, "", "unexpected"

        ok, msg = self.mod.automerge_pr(
            182,
            expected_head_sha=SAMPLE_SHA,
            max_attempts=3,
            initial_delay=1,
            runner=fake_runner,
            sleeper=sleeps.append,
        )
        self.assertTrue(ok, msg)
        self.assertIn("already merged", msg.lower())
        self.assertEqual(sleeps, [1.0])

    def test_workflows_enforce_hardening_no_paths_bypass_env_isolation_and_disable_auto(self):
        for wf_path, verifier in (
            (METRICS_WF_PATH, "scripts/verify_metrics_pr.py"),
            (HOMEBREW_WF_PATH, "scripts/verify_homebrew_pr.py"),
        ):
            wf = wf_path.read_text(encoding="utf-8")
            non_comment_wf = "\n".join(
                line for line in wf.splitlines() if not line.lstrip().startswith("#")
            )
            self.assertNotIn("paths:", non_comment_wf, f"{wf_path.name} must not use paths: filter (prevents disarm bypass)")
            self.assertIn(verifier, wf)
            self.assertIn("scripts/automerge_pr.py", wf)
            self.assertIn("--expected-head-sha", wf)
            self.assertIn("--disable-auto", wf)
            self.assertIn("PR_HEAD_REF: ${{ github.event.pull_request.head.ref }}", wf)
            self.assertNotIn('--head-ref "${{', wf, f"{wf_path.name} must pass head.ref via env:, not shell interpolation")

        dwf = DOWNLOAD_WF_PATH.read_text(encoding="utf-8")
        self.assertIn("gh pr update-branch", dwf)
        self.assertIn("isCrossRepository == false", dwf)


if __name__ == "__main__":
    unittest.main()
