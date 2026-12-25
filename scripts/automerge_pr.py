"""Resilient, SHA-pinned auto-merge helper with retry, BEHIND update, and clean-status fallback.

Used strictly by verified bot auto-merge workflows (`homebrew-automerge.yml` and
`metrics-automerge.yml`) AFTER their cryptographic/scope verifiers succeed.

Security & reliability guarantees:
- Pins `--expected-head-sha` / `--match-head-commit` on every merge call to eliminate TOCTOU races
  if another commit is pushed after verification.
- PR already merged -> exits 0 cleanly.
- PR is BEHIND `main` -> invokes `gh pr update-branch` and exits 0 cleanly so the newly triggered
  `pull_request: synchronize` workflow re-verifies the updated head SHA before merging.
- `gh pr merge --auto` rejected with "clean status" / "already mergeable" (common on fast
  docs-only PRs where required checks finish before `--auto` runs) -> falls back to direct
  `gh pr merge --squash --delete-branch --match-head-commit <sha>`.
- Transient GitHub API / mergeability-calculation lag (`UNKNOWN`, HTTP 5xx, 405) -> retries
  with backoff up to `--max-attempts`.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from typing import Callable, Sequence

SHA_RE = re.compile(r"^[0-9a-f]{40}$", re.IGNORECASE)
CLEAN_AUTO_MERGE_HINTS = (
    "clean status",
    "already mergeable",
    "pull request is in clean status",
)
BEHIND_HINTS = (
    "behind",
    "out-of-date",
    "base branch was modified",
    "update branch",
)


def _default_runner(cmd: Sequence[str]) -> tuple[int, str, str]:
    proc = subprocess.run(list(cmd), capture_output=True, text=True, timeout=60)
    return proc.returncode, proc.stdout or "", proc.stderr or ""


def _build_merge_cmd(pr_str: str, *, auto: bool, expected_head_sha: str) -> list[str]:
    cmd = ["gh", "pr", "merge", pr_str]
    if auto:
        cmd.append("--auto")
    cmd.extend(["--squash", "--delete-branch"])
    if expected_head_sha:
        cmd.extend(["--match-head-commit", expected_head_sha])
    return cmd


def automerge_pr(
    pr_number: int,
    *,
    expected_head_sha: str = "",
    max_attempts: int = 5,
    initial_delay: float = 5.0,
    runner: Callable[[Sequence[str]], tuple[int, str, str]] = _default_runner,
    sleeper: Callable[[float], None] = time.sleep,
) -> tuple[bool, str]:
    pr_int = int(pr_number)
    if pr_int <= 0:
        return False, f"Invalid PR number: {pr_number!r}"

    pinned_sha = str(expected_head_sha or "").strip().lower()
    if pinned_sha and not SHA_RE.fullmatch(pinned_sha):
        return False, f"Invalid expected_head_sha: {expected_head_sha!r}"

    attempts = max(1, int(max_attempts))
    delay = max(0.0, float(initial_delay))
    pr_str = str(pr_int)
    last_err = ""

    for attempt in range(1, attempts + 1):
        rc, out, err = runner(
            ["gh", "pr", "view", pr_str, "--json", "state,mergeStateStatus,autoMergeRequest,headRefOid"]
        )
        state = ""
        merge_state = ""
        auto_armed = False
        live_head_sha = ""
        if rc == 0 and out.strip():
            try:
                data = json.loads(out)
                state = str(data.get("state") or "").upper()
                merge_state = str(data.get("mergeStateStatus") or "").upper()
                auto_armed = bool(data.get("autoMergeRequest"))
                live_head_sha = str(data.get("headRefOid") or "").strip().lower()
            except json.JSONDecodeError:
                pass

        if state == "MERGED":
            return True, f"PR #{pr_str} is already merged"
        if state == "CLOSED":
            return False, f"PR #{pr_str} is closed"

        if pinned_sha and live_head_sha and live_head_sha != pinned_sha:
            return (
                False,
                f"PR #{pr_str} head SHA moved ({live_head_sha} != verified {pinned_sha}); aborting stale merge",
            )

        if merge_state == "BEHIND":
            upd_rc, _, upd_err = runner(["gh", "pr", "update-branch", pr_str])
            if upd_rc == 0:
                return (
                    True,
                    f"PR #{pr_str} was BEHIND main; updated branch to trigger fresh synchronize verification",
                )
            last_err = f"PR #{pr_str} was BEHIND main (update-branch rc={upd_rc}): {upd_err.strip()}"
            if attempt < attempts:
                sleeper(delay * attempt)
                continue

        if auto_armed and merge_state != "CLEAN":
            return True, f"PR #{pr_str} already has auto-merge enabled (mergeStateStatus={merge_state or 'UNKNOWN'})"

        # If all checks are already CLEAN, direct squash-merge avoids GitHub's
        # `enablePullRequestAutoMerge: Pull request is in clean status` error.
        if merge_state == "CLEAN":
            m_rc, m_out, m_err = runner(_build_merge_cmd(pr_str, auto=False, expected_head_sha=pinned_sha))
            if m_rc == 0:
                return True, f"PR #{pr_str} merged directly (CLEAN): {m_out.strip()}"
            combined = f"{m_out}\n{m_err}".lower()
            if "already merged" in combined:
                return True, f"PR #{pr_str} already merged"
            last_err = f"direct merge failed (attempt {attempt}/{attempts}): {m_err.strip() or m_out.strip()}"
            if any(h in combined for h in BEHIND_HINTS):
                upd_rc, _, _ = runner(["gh", "pr", "update-branch", pr_str])
                if upd_rc == 0:
                    return True, f"PR #{pr_str} updated branch after BEHIND merge error; awaiting synchronize re-verify"
            if attempt < attempts:
                sleeper(delay * attempt)
                continue

        # Standard path: arm GitHub auto-merge (squash & delete branch, SHA-pinned).
        a_rc, a_out, a_err = runner(_build_merge_cmd(pr_str, auto=True, expected_head_sha=pinned_sha))
        if a_rc == 0:
            return True, f"PR #{pr_str} auto-merge enabled: {a_out.strip()}"

        combined = f"{a_out}\n{a_err}".lower()
        if "already merged" in combined:
            return True, f"PR #{pr_str} already merged"

        # GitHub rejects --auto when all required checks already passed ("clean status").
        if any(h in combined for h in CLEAN_AUTO_MERGE_HINTS):
            d_rc, d_out, d_err = runner(_build_merge_cmd(pr_str, auto=False, expected_head_sha=pinned_sha))
            if d_rc == 0 or "already merged" in f"{d_out}\n{d_err}".lower():
                return True, f"PR #{pr_str} merged directly after clean-status --auto reply"
            last_err = f"clean-status fallback merge failed (attempt {attempt}/{attempts}): {d_err.strip() or d_out.strip()}"
        else:
            last_err = f"auto-merge failed (attempt {attempt}/{attempts}): {a_err.strip() or a_out.strip()}"
            if any(h in combined for h in BEHIND_HINTS):
                upd_rc, _, _ = runner(["gh", "pr", "update-branch", pr_str])
                if upd_rc == 0:
                    return True, f"PR #{pr_str} updated branch after BEHIND error; awaiting synchronize re-verify"

        if attempt < attempts:
            sleeper(delay * attempt)

    return False, last_err or f"Failed to auto-merge PR #{pr_str} after {attempts} attempts"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Enable SHA-pinned auto-merge (or merge directly when CLEAN) with retries")
    parser.add_argument("--pr", required=True, type=int, help="Pull Request number")
    parser.add_argument("--expected-head-sha", default="", help="Verified 40-hex commit SHA to pin via --match-head-commit")
    parser.add_argument("--max-attempts", type=int, default=5, help="Maximum retry attempts (default: 5)")
    parser.add_argument("--initial-delay", type=float, default=5.0, help="Base backoff seconds (default: 5.0)")
    args = parser.parse_args(argv)

    ok, msg = automerge_pr(
        args.pr,
        expected_head_sha=args.expected_head_sha,
        max_attempts=args.max_attempts,
        initial_delay=args.initial_delay,
    )
    if ok:
        print(f"[OK] {msg}")
        return 0
    print(f"::error::{msg}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
