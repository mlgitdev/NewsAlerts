#!/usr/bin/env python3
"""Watch all GitHub Actions workflow runs on one commit until settled, then report the result.

Adapted for NewsAlerts from DocSpring/docspring-agent-playbook (MIT).

Usage:
  python wait_for_ci.py [--sha SHA] [--require WORKFLOW]... [--timeout SECONDS]
                        [--interval SECONDS] [--settle SECONDS] [--no-run-grace SECONDS]

Exit codes:
  0    Every visible run finished as success/skipped/neutral and every --require workflow ran & passed.
  1    At least one run failed, was cancelled, timed out, or needs action (after all --require workflows ran).
  2    gh CLI or GitHub API failed three polls in a row.
  3    No workflow run registered for the commit within --no-run-grace seconds.
  124  Timed out before completion/settle (never treated as success).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from typing import Callable

GREEN = {"success", "skipped", "neutral"}
LIST_FIELDS = "databaseId,workflowName,status,conclusion,attempt,event,url"


def log(message: str) -> None:
    print(time.strftime("%H:%M:%S ") + message, flush=True)


def list_runs(sha: str, seconds_left: float) -> list[dict]:
    try:
        result = subprocess.run(
            ["gh", "run", "list", "--commit", sha, "--limit", "200", "--json", LIST_FIELDS],
            capture_output=True,
            text=True,
            timeout=max(1, seconds_left),
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError("gh run list ran past the deadline") from error
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"gh exited with status {result.returncode}")
    try:
        runs = json.loads(result.stdout or "[]")
    except json.JSONDecodeError as error:
        raise RuntimeError(f"gh printed invalid JSON: {error}") from error
    if not isinstance(runs, list):
        raise RuntimeError("gh returned an unexpected JSON shape")
    return runs


def describe(run: dict) -> str:
    state = run.get("conclusion") or run.get("status")
    return f"{run.get('workflowName')} #{run.get('databaseId')} attempt {run.get('attempt', 1)}: {state}"


def wait_for_commit(
    sha: str,
    required_workflows: list[str] | None = None,
    timeout: float = 1800,
    interval: float = 15,
    settle: float = 60,
    no_run_grace: float = 180,
    list_fn: Callable[[str, float], list[dict]] = list_runs,
    monotonic_fn: Callable[[], float] = time.monotonic,
    sleep_fn: Callable[[float], None] = time.sleep,
    log_fn: Callable[[str], None] = log,
) -> int:
    start = monotonic_fn()
    deadline = start + timeout
    api_failures = 0
    last_change = start
    last_key = None
    runs: list[dict] = []
    required = list(dict.fromkeys(required_workflows or []))
    last_missing: list[str] | None = None

    req_note = f" (required: {', '.join(required)})" if required else ""
    log_fn(f"Waiting for workflow runs on {sha}{req_note}")

    def timed_out() -> int:
        log_fn(f"Timed out after {timeout}s without a result.")
        for run in runs:
            if run.get("status") != "completed":
                log_fn("  still pending: " + describe(run))
        names = {r.get("workflowName") for r in runs}
        for name in required:
            if name not in names:
                log_fn(f"  required workflow never ran: {name}")
        for run in runs:
            if run.get("status") == "completed" and run.get("conclusion") not in GREEN:
                log_fn(f"  failed: {describe(run)} {run.get('url', '')}")
        if runs and all(r.get("status") == "completed" for r in runs):
            log_fn("  every visible run finished, but settle window or --require workflows were incomplete")
        return 124

    while True:
        now = monotonic_fn()
        if now >= deadline:
            return timed_out()
        try:
            runs = list_fn(sha, deadline - now)
            api_failures = 0
        except (RuntimeError, OSError) as error:
            api_failures += 1
            log_fn(f"gh failed ({api_failures}/3): {error}")
            if api_failures >= 3:
                return 2
            sleep_fn(max(0.0, min(interval, deadline - monotonic_fn())))
            continue
        now = monotonic_fn()

        key = sorted(
            (r.get("databaseId"), r.get("attempt", 1), r.get("status"), r.get("conclusion"))
            for r in runs
        )
        if key != last_key:
            last_change = now
            last_key = key
            for run in sorted(runs, key=lambda r: str(r.get("workflowName"))):
                log_fn("  " + describe(run))

        if not runs:
            if now - start >= no_run_grace:
                log_fn(f"No workflow run registered for {sha} after {no_run_grace}s")
                return 3
        else:
            pending = [r for r in runs if r.get("status") != "completed"]
            settled = not pending and (now - last_change >= settle)
            if settled:
                names = {r.get("workflowName") for r in runs}
                missing = [name for name in required if name not in names]
                failed = [r for r in runs if r.get("conclusion") not in GREEN]
                if missing:
                    if missing != last_missing:
                        log_fn(f"Waiting for required workflows that have not run yet: {', '.join(missing)}")
                        last_missing = missing
                elif failed:
                    log_fn("Not green:")
                    for run in failed:
                        log_fn(f"  {describe(run)} {run.get('url', '')}")
                    return 1
                else:
                    log_fn(f"All {len(runs)} visible runs passed")
                    return 0

        sleep_fn(max(0.0, min(interval, deadline - monotonic_fn())))


def resolve_sha(ref: str | None) -> str:
    """Resolve a git ref or short SHA to a full 40-character commit SHA."""
    target = (ref or "HEAD").strip()
    if len(target) == 40 and all(c in "0123456789abcdefABCDEF" for c in target):
        return target.lower()
    res = subprocess.run(
        ["git", "rev-parse", "--verify", f"{target}^{{commit}}"],
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--sha", help="Commit SHA or git ref to watch (default: HEAD)")
    parser.add_argument(
        "--require",
        action="append",
        default=[],
        metavar="WORKFLOW",
        help="Workflow name that must run and pass on this commit (repeatable)",
    )
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--interval", type=int, default=15)
    parser.add_argument(
        "--settle",
        type=int,
        default=60,
        help="Seconds with every run finished and no new run before deciding",
    )
    parser.add_argument(
        "--no-run-grace",
        type=int,
        default=180,
        help="Seconds to wait for the first workflow run to register",
    )
    args = parser.parse_args(argv)

    sha = resolve_sha(args.sha)
    return wait_for_commit(
        sha=sha,
        required_workflows=args.require,
        timeout=args.timeout,
        interval=args.interval,
        settle=args.settle,
        no_run_grace=args.no_run_grace,
    )


if __name__ == "__main__":
    sys.exit(main())
