"""Deterministic CI change classifier for skipping heavy multi-OS builds on docs/README-only changes.

Evaluates BOTH:
1. Changed file paths & extensions (primary safety guard: runtime, web, asset, packaging,
   script, workflow, and VERSION changes ALWAYS force full 4-OS builds).
2. PR title / commit subject prefixes (`docs:`, `docs(...):`, `chore(metrics):`, `chore(docs):`)
   and explicit bracket markers (`[docs-only]`, `[skip-build]`, `[skip-builds]`, `[readme-only]`).
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
from pathlib import PurePosixPath
from typing import Any

# Extensions that are NEVER treated as docs-only regardless of directory.
_EXECUTABLE_SUFFIXES = {
    ".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".css", ".html", ".htm",
    ".rb", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd", ".iss", ".spec",
    ".c", ".h", ".cpp", ".exe", ".dll", ".so", ".dylib", ".ico", ".icns",
}

_PAGES_TEMPLATE_DIRS = ("_layouts/", "_includes/")
_PAGES_TEMPLATE_SUFFIXES = {".html", ".htm", ".css", ".md", ".xml", ".svg"}

_DOCS_ROOT_FILES = {
    "README.md",
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "SECURITY.md",
    "LICENSE",
    "AGENTS.md",
    "_config.yml",
    "CNAME",
    ".nojekyll",
    ".gitignore",
}

_TITLE_SKIP_RE = re.compile(
    r"(?:^(?:docs|chore\((?:metrics|docs)\))(?:\([^)]+\))?\s*:|\[(?:docs-only|skip-builds?|readme-only)\]\s*:?)",
    re.IGNORECASE,
)


def _norm_path(raw: str) -> str:
    p = str(raw or "").strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def has_docs_or_skip_title(title: str) -> bool:
    """Return True if PR title or commit subject declares a docs/metrics/skip-build intent."""
    return bool(_TITLE_SKIP_RE.search(str(title or "").strip()))


def is_docs_only_path(raw_path: str) -> bool:
    """Return True iff the file path is strictly documentation, metadata, or non-executable agent guides."""
    p = _norm_path(raw_path)
    if not p:
        return False

    pure = PurePosixPath(p)
    suffix = pure.suffix.lower()

    # Never classify workflows, runtime dirs, packaging, or executable files as docs-only
    if p.startswith(".github/workflows/"):
        return False
    # GitHub Pages Jekyll templates (_layouts/, _includes/) are static site docs,
    # never bundled into desktop runtime packages (safe static template suffixes only).
    if p.startswith(_PAGES_TEMPLATE_DIRS):
        return suffix in _PAGES_TEMPLATE_SUFFIXES
    if suffix in _EXECUTABLE_SUFFIXES:
        return False
    if p in _DOCS_ROOT_FILES:
        return True
    if pure.name == "AGENTS.md":
        return True
    if p.startswith("docs/"):
        return True
    if p.startswith(".agents/"):
        return True
    if p.startswith(".github/ISSUE_TEMPLATE/"):
        return True
    if p in (".github/pull_request_template.md", ".github/CODEOWNERS"):
        return True
    if p.endswith(".example"):
        return True
    return False


def is_test_only_path(raw_path: str) -> bool:
    """Return True iff the path is under tests/ (unit/contract tests only)."""
    p = _norm_path(raw_path)
    return p.startswith("tests/")


def classify_ci_scope(changed_files: list[str], title: str = "") -> dict[str, Any]:
    """Classify changed files + PR/commit title into CI execution gates.

    Returns dict with:
      - run_builds (bool): run all 4 OS build & package jobs (Win/macOS/Linux x64/arm64)
      - run_fast_tests (bool): run lightweight Ubuntu Python compileall + unittest only
      - files_docs_only (bool): all changed files are strictly docs/README/metadata
      - title_skip_intent (bool): title/commit has docs/metrics prefix or [skip-build]/[docs-only] tag
      - reason (str): human-readable explanation for CI logs & step summary
      - non_docs_files (list[str]): files that are not docs-only
    """
    cleaned = [_norm_path(f) for f in (changed_files or []) if _norm_path(f)]
    title_intent = has_docs_or_skip_title(title)

    # Fail-safe: empty diff always runs full builds
    if not cleaned:
        return {
            "run_builds": True,
            "run_fast_tests": False,
            "files_docs_only": False,
            "title_skip_intent": title_intent,
            "reason": "No changed files detected (fail-safe: running full multi-OS builds)",
            "non_docs_files": [],
        }

    non_docs = [p for p in cleaned if not is_docs_only_path(p)]
    if not non_docs:
        reason = (
            "Docs/README-only change confirmed by both file types and title/marker — skipping heavy multi-OS builds"
            if title_intent
            else "All changed files are docs/README/metadata — skipping heavy multi-OS builds"
        )
        return {
            "run_builds": False,
            "run_fast_tests": False,
            "files_docs_only": True,
            "title_skip_intent": title_intent,
            "reason": reason,
            "non_docs_files": [],
        }

    # Docs + unit tests only (no runtime/web/assets/scripts/workflows/packaging/VERSION):
    # run fast Ubuntu Python unit tests without heavy Windows/macOS PyInstaller builds.
    non_test_code = [p for p in non_docs if not is_test_only_path(p)]
    if not non_test_code:
        return {
            "run_builds": False,
            "run_fast_tests": True,
            "files_docs_only": False,
            "title_skip_intent": title_intent,
            "reason": "Docs + unit tests only (no runtime/packaging/workflow files) — running fast unit tests & skipping heavy OS builds",
            "non_docs_files": non_docs,
        }

    if title_intent:
        reason = (
            f"Title/marker indicated docs/skip-build, but non-docs files changed ({', '.join(non_test_code[:5])}) "
            "— enforcing full multi-OS builds"
        )
    else:
        reason = f"Runtime/code/packaging files changed ({', '.join(non_test_code[:5])}) — running full multi-OS builds"

    return {
        "run_builds": True,
        "run_fast_tests": False,
        "files_docs_only": False,
        "title_skip_intent": title_intent,
        "reason": reason,
        "non_docs_files": non_docs,
    }


def _git_changed_files(base_ref: str, head_ref: str) -> list[str]:
    if not base_ref or set(base_ref) == {"0"}:
        cmd = ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", head_ref]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    else:
        # Use three-dot merge-base diff so PRs slightly behind `main` only classify
        # files actually modified by the PR branch (not unrelated commits on `main`).
        res = subprocess.run(
            ["git", "diff", "--name-only", f"{base_ref}...{head_ref}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            res = subprocess.run(
                ["git", "diff", "--name-only", base_ref, head_ref],
                capture_output=True,
                text=True,
                check=False,
            )
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Classify CI build scope from changed files + PR/commit title")
    parser.add_argument("--base", default="", help="Base commit SHA")
    parser.add_argument("--head", default="HEAD", help="Head commit SHA")
    parser.add_argument("--title", default="", help="PR title or head commit subject")
    parser.add_argument("--files", nargs="*", default=None, help="Explicit list of changed files (overrides git diff)")
    parser.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT", ""), help="Path to GITHUB_OUTPUT")
    parser.add_argument("--summary-file", default=os.environ.get("GITHUB_STEP_SUMMARY", ""), help="Path to step summary")
    args = parser.parse_args(argv)

    files = args.files if args.files is not None else _git_changed_files(args.base, args.head)
    result = classify_ci_scope(files, args.title)

    print(f"[CI Scope] title={args.title!r}")
    print(f"[CI Scope] changed_files={len(files)}: {', '.join(files[:15])}")
    print(f"[CI Scope] run_builds={result['run_builds']} | run_fast_tests={result['run_fast_tests']} | files_docs_only={result['files_docs_only']} | title_skip_intent={result['title_skip_intent']}")
    print(f"[CI Scope] reason: {result['reason']}")

    if args.github_output:
        with open(args.github_output, "a", encoding="utf-8") as fh:
            fh.write(f"run_builds={'true' if result['run_builds'] else 'false'}\n")
            fh.write(f"run_fast_tests={'true' if result['run_fast_tests'] else 'false'}\n")
            fh.write(f"files_docs_only={'true' if result['files_docs_only'] else 'false'}\n")
            fh.write(f"title_skip_intent={'true' if result['title_skip_intent'] else 'false'}\n")

    if args.summary_file:
        mode = (
            "Full Multi-OS Builds"
            if result["run_builds"]
            else ("Fast Unit Tests (OS Builds Skipped)" if result["run_fast_tests"] else "Docs/README-Only (Heavy OS Builds Skipped)")
        )
        with open(args.summary_file, "a", encoding="utf-8") as fh:
            fh.write(f"### CI Change Classification: **{mode}**\n")
            fh.write(f"- **Title / Commit:** `{args.title}`\n")
            fh.write(f"- **Changed Files ({len(files)}):** {', '.join(f'`{f}`' for f in files[:20]) or 'none'}\n")
            fh.write(f"- **Decision:** {result['reason']}\n\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
