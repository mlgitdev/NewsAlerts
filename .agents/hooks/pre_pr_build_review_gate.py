"""Antigravity PostToolUse hook: Pre-PR 1440p screenshot & portable dist review gate.

Activates ONLY after a successful `run_command` execution that runs a portable
build/package verification (`-Task build`, `verify-packages`, `pyinstaller
NewsAlerts.spec`, `package_macos_dmg.sh`) or `git push` inside a branch with
runtime/UI/asset changes (`app/`, `web/`, `assets/`, `run_app.py`,
`NewsAlerts.spec`, `build.ps1`, `requirements.txt`).

Strictly exits 0 silently (`{}`) with zero advisory text for:
- Non-build / non-push commands (e.g., `unittest`, `git status`, `compileall`)
- Failed commands (never masks error output or failed `verify-packages` / `git push`)
- Pure `docs-only`, test-only, or agent-tooling-only diffs (via `scripts/ci_change_classifier.py`)
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

_REPO_ROOT_FALLBACK = Path(__file__).resolve().parents[2]
_CLASSIFIER_CACHE: Any = None

_RUNTIME_PREFIXES = ("app/", "web/", "assets/")
_RUNTIME_ROOT_FILES = {
    "run_app.py",
    "NewsAlerts.spec",
    "build.ps1",
    "requirements.txt",
}

_VERIFY_PACKAGES_RE = re.compile(r"\bverify[-_]packages(?:\.py)?\b", re.IGNORECASE)
_TASK_BUILD_RE = re.compile(
    r"(?:(?:^|[\s;&|(])-Task\s+['\"]?build['\"]?(?=$|[\s;&|)])"
    r"|\bpyinstaller\b[^\r\n;&|]*\bNewsAlerts\.spec\b"
    r"|\bpackage_macos_dmg\.sh\b)",
    re.IGNORECASE,
)
# Single disjoint -[Cc] branch prevents O(2^n) backtracking under re.IGNORECASE.
_GIT_PUSH_RE = re.compile(
    r"(?:^|[;&|(\n])\s*git(?:\.exe)?(?:\s+-[Cc]\s+(?:\"[^\"]+\"|'[^']+'|[^\s\"']+))*\s+push\b",
    re.IGNORECASE,
)
_GIT_PUSH_DRY_RUN_RE = re.compile(
    r"\bpush\b[^\r\n;&|]*\s(?:--dry-run|-n)(?=$|[\s;&|)])",
    re.IGNORECASE,
)

_CD_PATH_RE = re.compile(
    r"(?:^|[;&|\n])\s*(?:Set-Location|sl|cd|Push-Location|pushd)\s+"
    r"(?:-(?:Path|LiteralPath|P|L)\s+|--\s+)?"
    r"(?:\"([^\"]+)\"|'([^']+)'|([^\s\"';&|]+))",
    re.IGNORECASE,
)
_GIT_C_PATH_RE = re.compile(
    r"\bgit(?:\.exe)?\s+-C\s+(?:\"([^\"]+)\"|'([^']+)'|([^\s\"';&|]+))",
    re.IGNORECASE,
)

_NONZERO_EXIT_RE = re.compile(
    r"\b(?:Command exited with code|exit status|exited with code)\s+(?!0\b)\d+\b",
    re.IGNORECASE,
)
_FAILURE_MARKER_RE = re.compile(
    r"(?:::error::|Security violation|error:\s*failed to push|\bFAILED\b)",
    re.IGNORECASE,
)


def _norm_path(raw: str) -> str:
    p = str(raw or "").strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def _is_unsafe_path_hint(raw: str) -> bool:
    """Reject UNC/network/device paths and null bytes to prevent SMB probing on Windows."""
    s = str(raw or "").strip()
    if not s or "\x00" in s:
        return True
    if s.startswith(("\\\\", "//")):
        return True
    return False


def is_runtime_ui_or_asset_path(raw_path: str) -> bool:
    """Return True if raw_path touches compiled runtime, UI, assets, or packaging inputs."""
    p = _norm_path(raw_path)
    if not p:
        return False
    if any(p.startswith(prefix) for prefix in _RUNTIME_PREFIXES):
        return True
    return p in _RUNTIME_ROOT_FILES


def classify_command_trigger(command: str) -> tuple[bool, bool]:
    """Return (is_build_or_verify, is_push) for a shell command string."""
    cmd = str(command or "").strip()
    if not cmd:
        return (False, False)
    is_build = bool(_VERIFY_PACKAGES_RE.search(cmd) or _TASK_BUILD_RE.search(cmd))
    is_push = bool(_GIT_PUSH_RE.search(cmd)) and not bool(_GIT_PUSH_DRY_RUN_RE.search(cmd))
    return (is_build, is_push)


def _extract_command_dir_hints(command: str) -> list[str]:
    hints: list[str] = []
    for regex in (_GIT_C_PATH_RE, _CD_PATH_RE):
        for match in regex.finditer(command):
            candidate = next((g for g in match.groups() if g), "").strip()
            if candidate and not candidate.startswith("$") and not _is_unsafe_path_hint(candidate):
                hints.append(candidate)
    return hints


def _git_toplevel(candidate: Path) -> Path | None:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(candidate),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        if res.returncode == 0 and res.stdout.strip():
            return Path(res.stdout.strip())
    except Exception:
        return None
    return None


def resolve_repo_root(payload: dict[str, Any], command: str) -> Path | None:
    """Resolve the active git repository/worktree root for the executed command."""
    candidates: list[Path] = []
    base_cwd = str(payload.get("cwd") or "").strip()
    base_path = Path(base_cwd).expanduser() if (base_cwd and not _is_unsafe_path_hint(base_cwd)) else None

    for raw_hint in _extract_command_dir_hints(command):
        try:
            p = Path(raw_hint).expanduser()
        except Exception:
            continue
        if p.drive.startswith("\\\\"):
            continue
        if not p.is_absolute() and base_path is not None:
            p = base_path / p
        candidates.append(p)

    if base_path is not None:
        candidates.append(base_path)

    ws_paths = payload.get("workspacePaths")
    if isinstance(ws_paths, list):
        for ws in ws_paths:
            if isinstance(ws, str) and ws.strip() and not _is_unsafe_path_hint(ws):
                try:
                    candidates.append(Path(ws.strip()).expanduser())
                except Exception:
                    continue

    candidates.append(_REPO_ROOT_FALLBACK)

    seen: set[str] = set()
    for cand in candidates:
        try:
            if cand.drive.startswith("\\\\") or str(cand).startswith(("\\\\", "//")):
                continue
            resolved = cand.resolve()
            key = os.path.normcase(str(resolved))
        except (OSError, ValueError):
            continue
        if key in seen:
            continue
        seen.add(key)
        try:
            if resolved.is_dir():
                top = _git_toplevel(resolved)
                if top is not None:
                    return top
        except (OSError, ValueError):
            continue
    return None


def _run_git_lines(repo_root: Path, args: list[str]) -> list[str] | None:
    try:
        res = subprocess.run(
            ["git", *args],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        if res.returncode != 0:
            return None
        return [line.strip() for line in res.stdout.splitlines() if line.strip()]
    except Exception:
        return None


def get_changed_files(repo_root: Path) -> list[str]:
    """Collect changed files vs origin/main (or main / HEAD~1 fallback) plus working-tree edits."""
    files: list[str] = []
    seen: set[str] = set()

    def _add(items: list[str] | None) -> None:
        if not items:
            return
        for item in items:
            norm = _norm_path(item)
            if norm and norm not in seen:
                seen.add(norm)
                files.append(norm)

    head_branch_lines = _run_git_lines(repo_root, ["rev-parse", "--abbrev-ref", "HEAD"])
    head_branch = head_branch_lines[0] if head_branch_lines else ""

    diff_candidates: list[list[str]] = [
        ["diff", "--name-only", "origin/main...HEAD"],
    ]
    if head_branch != "main":
        diff_candidates.append(["diff", "--name-only", "main...HEAD"])
    diff_candidates.extend(
        [
            ["diff", "--name-only", "HEAD~1...HEAD"],
            ["diff", "--name-only", "HEAD~1", "HEAD"],
            ["diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD"],
        ]
    )

    branch_diff: list[str] | None = None
    for git_args in diff_candidates:
        branch_diff = _run_git_lines(repo_root, git_args)
        if branch_diff is not None:
            break

    _add(branch_diff)
    _add(_run_git_lines(repo_root, ["diff", "--name-only"]))
    _add(_run_git_lines(repo_root, ["diff", "--cached", "--name-only"]))
    _add(_run_git_lines(repo_root, ["ls-files", "--others", "--exclude-standard"]))
    return files


def _load_ci_classifier() -> Any:
    """Load scripts/ci_change_classifier.py strictly from the trusted hook host repo."""
    global _CLASSIFIER_CACHE
    if _CLASSIFIER_CACHE is not None:
        return _CLASSIFIER_CACHE
    candidate = _REPO_ROOT_FALLBACK / "scripts" / "ci_change_classifier.py"
    if candidate.is_file():
        try:
            spec = importlib.util.spec_from_file_location("ci_change_classifier_hook", candidate)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                _CLASSIFIER_CACHE = mod
                return mod
        except Exception:
            return None
    return None


def _classify_scope(changed_files: list[str]) -> dict[str, Any]:
    mod = _load_ci_classifier()
    if mod is not None and hasattr(mod, "classify_ci_scope"):
        return mod.classify_ci_scope(changed_files)
    # Minimal fallback mirroring scripts/ci_change_classifier.py if unavailable
    has_runtime = any(is_runtime_ui_or_asset_path(f) for f in changed_files)
    return {
        "run_builds": has_runtime,
        "files_docs_only": not has_runtime,
    }


def _extract_original_result(payload: dict[str, Any]) -> tuple[str, bool]:
    """Return (original_result_text, failed_detected) from optional PostToolUse fields."""
    if payload.get("error"):
        return ("", True)

    for code_key in ("exitCode", "returncode", "exit_code"):
        val = payload.get(code_key)
        if isinstance(val, int) and not isinstance(val, bool) and val != 0:
            return ("", True)

    raw_text = ""
    for text_key in ("toolResult", "result", "output", "toolResponse"):
        val = payload.get(text_key)
        if isinstance(val, str) and val.strip():
            raw_text = val
            break
        if isinstance(val, dict):
            for code_key in ("exitCode", "returncode", "exit_code"):
                c = val.get(code_key)
                if isinstance(c, int) and not isinstance(c, bool) and c != 0:
                    return ("", True)
            for inner_key in ("stdout", "output", "text", "result"):
                iv = val.get(inner_key)
                if isinstance(iv, str) and iv.strip():
                    raw_text = iv
                    break
            if raw_text:
                break

    if raw_text and (_NONZERO_EXIT_RE.search(raw_text) or _FAILURE_MARKER_RE.search(raw_text)):
        return (raw_text, True)
    return (raw_text, False)


def _has_screenshot_review_dir(repo_root: Path) -> bool:
    try:
        return (repo_root / "screenshot_review").is_dir()
    except OSError:
        return False


def _format_advisory(
    *,
    is_build: bool,
    is_push: bool,
    runtime_files: list[str],
    repo_root: Path,
    has_review_dir: bool,
    original_result: str = "",
) -> str:
    action_label = (
        "Build/package verification & git push"
        if (is_build and is_push)
        else ("git push" if is_push else "Build/package verification")
    )
    sample = ", ".join(runtime_files[:5])
    more = f" (+{len(runtime_files) - 5} more)" if len(runtime_files) > 5 else ""
    lines = [
        f"[Pre-PR 1440p Screenshot & Portable Dist Review Gate — {action_label}; runtime/UI/asset changes: {sample}{more}]",
        "Before opening the PR on GitHub, verify:",
        "1. Native 2560x1440 (1440p) screenshots & crops are staged in untracked `screenshot_review/` "
        "(main terminal with active stock + live News/Stock Info visible; Settings captures with API-key "
        "prefixes/suffixes `...XXXX` and personal info masked; every image inspected via `read_file`) "
        "OR already approved by @mlgitdev, applied into `docs/img/`, and hero regenerated via `scripts/make_social_preview.py`.",
        "2. Delete `screenshot_review/` before committing final assets or opening the PR.",
        "3. Share clickable `file:///` links to `dist/NewsAlerts.exe` and `dist/NewsAlerts-App/NewsAlerts.exe` "
        "alongside the `screenshot_review/` destination mapping table for @mlgitdev's single-pass sign-off.",
    ]
    if is_push and has_review_dir:
        lines.append(
            f"WARNING: Untracked `screenshot_review/` still exists at `{repo_root / 'screenshot_review'}` — "
            "remove `screenshot_review/` before committing final assets or opening the PR."
        )
    advisory = "\n".join(lines)
    if original_result.strip():
        return f"{original_result.rstrip()}\n\n{advisory}"
    return advisory


def evaluate_post_tool_use(
    payload: dict[str, Any],
    *,
    changed_files_fn: Callable[[Path], list[str]] | None = None,
    repo_root_fn: Callable[[dict[str, Any], str], Path | None] | None = None,
) -> dict[str, str]:
    """Evaluate a PostToolUse payload; return {} silently unless runtime build/push gate applies."""
    if not isinstance(payload, dict):
        return {}
    original_result, failed = _extract_original_result(payload)
    if failed:
        return {}
    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return {}
    tool_name = str(tool_call.get("name") or "").strip().lower()
    if tool_name != "run_command":
        return {}

    args = tool_call.get("args") if isinstance(tool_call.get("args"), dict) else {}
    command = str(args.get("CommandLine") or args.get("command") or "").strip()
    is_build, is_push = classify_command_trigger(command)
    if not (is_build or is_push):
        return {}

    resolver = repo_root_fn or resolve_repo_root
    repo_root = resolver(payload, command)
    if repo_root is None:
        return {}

    collector = changed_files_fn or get_changed_files
    changed_files = [_norm_path(f) for f in (collector(repo_root) or []) if _norm_path(f)]
    if not changed_files:
        return {}

    scope = _classify_scope(changed_files)
    if scope.get("files_docs_only"):
        return {}

    runtime_files = [f for f in changed_files if is_runtime_ui_or_asset_path(f)]
    if not runtime_files:
        return {}

    advisory = _format_advisory(
        is_build=is_build,
        is_push=is_push,
        runtime_files=runtime_files,
        repo_root=repo_root,
        has_review_dir=_has_screenshot_review_dir(repo_root),
        original_result=original_result,
    )
    return {"overwriteResult": advisory}


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        result = evaluate_post_tool_use(payload)
    except Exception:
        print("{}")
        return 0
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
