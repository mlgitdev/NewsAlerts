"""Strict scope & content verifier for automated download-metrics PRs (chore/readme-download-metrics).

Guarantees that ONLY genuine README Download Analytics updates strictly inside the
`<!-- DOWNLOAD_ANALYTICS:START -->` .. `<!-- DOWNLOAD_ANALYTICS:END -->` markers on a
non-fork, non-draft `chore/readme-download-metrics` PR targeting `main` can ever be auto-merged.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any

ALLOWED_BRANCH = "chore/readme-download-metrics"
ALLOWED_FILES = frozenset({"README.md"})
START_MARKER = "<!-- DOWNLOAD_ANALYTICS:START -->"
END_MARKER = "<!-- DOWNLOAD_ANALYTICS:END -->"

# Strict allowlist of HTML tags emitted by scripts/snapshot_downloads.py
ALLOWED_HTML_TAGS = frozenset({"details", "summary", "table", "thead", "tbody", "tr", "th", "td", "sub"})
HTML_TAG_RE = re.compile(r"<\s*/?\s*([a-zA-Z0-9:-]+)([^>]*)>", re.DOTALL)
EVENT_HANDLER_ATTR_RE = re.compile(r"\bon[a-z]+\s*=", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s)\"'<>]+", re.IGNORECASE)
DISALLOWED_PATTERNS = (
    re.compile(r"javascript:", re.IGNORECASE),
    re.compile(r"data:", re.IGNORECASE),
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"),
    re.compile(r"ak_live_[A-Za-z0-9_]{12,}"),
)


class VerificationError(Exception):
    """Raised whenever a download-metrics PR fails any strict security or scope gate."""


def _normalize(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _split_markers(text: str, label: str) -> tuple[str, str, str]:
    norm = _normalize(text)
    if norm.count(START_MARKER) != 1 or norm.count(END_MARKER) != 1:
        raise VerificationError(f"{label} must contain exactly one start and one end DOWNLOAD_ANALYTICS marker")
    start_idx = norm.index(START_MARKER)
    end_idx = norm.index(END_MARKER)
    if start_idx >= end_idx:
        raise VerificationError(f"{label} has inverted DOWNLOAD_ANALYTICS markers")
    before = norm[: start_idx + len(START_MARKER)]
    middle = norm[start_idx + len(START_MARKER) : end_idx]
    after = norm[end_idx:]
    return before, middle, after


def verify_metrics_pr(
    *,
    head_ref: str,
    base_ref: str,
    changed_files: list[str],
    base_readme: str,
    head_readme: str,
    repo: str = "mlgitdev/NewsAlerts",
    same_repo: bool = True,
    is_draft: bool = False,
) -> dict[str, Any]:
    if not same_repo:
        raise VerificationError("Fork PRs are never eligible for metrics auto-merge")
    if is_draft:
        raise VerificationError("Draft PRs are never eligible for metrics auto-merge")
    if base_ref != "main":
        raise VerificationError(f"Base branch must be 'main', got {base_ref!r}")
    if str(head_ref or "") != ALLOWED_BRANCH:
        raise VerificationError(
            f"Branch {head_ref!r} does not match strict {ALLOWED_BRANCH!r} allowlist"
        )

    if not changed_files:
        raise VerificationError("PR changes no files")
    raw_files: list[str] = []
    for f in changed_files:
        if not isinstance(f, str) or not f:
            raise VerificationError(f"Invalid filename entry in PR diff: {f!r}")
        raw_files.append(f)
    disallowed = sorted(set(raw_files) - ALLOWED_FILES)
    if disallowed:
        raise VerificationError(
            f"PR touches files outside strict metrics allowlist ({sorted(ALLOWED_FILES)}): {disallowed}"
        )

    base_before, base_mid, base_after = _split_markers(base_readme, "base README.md")
    head_before, head_mid, head_after = _split_markers(head_readme, "head README.md")

    if head_before != base_before:
        raise VerificationError("README.md was modified BEFORE <!-- DOWNLOAD_ANALYTICS:START -->")
    if head_after != base_after:
        raise VerificationError("README.md was modified AFTER <!-- DOWNLOAD_ANALYTICS:END -->")
    if head_mid == base_mid:
        raise VerificationError("No change inside DOWNLOAD_ANALYTICS markers")

    for pat in DISALLOWED_PATTERNS:
        if pat.search(head_mid):
            raise VerificationError(f"Disallowed pattern {pat.pattern!r} found inside DOWNLOAD_ANALYTICS block")

    # Enforce strict HTML tag & attribute allowlist inside analytics markers
    for m in HTML_TAG_RE.finditer(head_mid):
        tag = m.group(1).lower()
        attrs = m.group(2) or ""
        if tag not in ALLOWED_HTML_TAGS:
            raise VerificationError(f"Disallowed HTML tag <{tag}> inside DOWNLOAD_ANALYTICS block")
        if EVENT_HANDLER_ATTR_RE.search(attrs):
            raise VerificationError(f"Disallowed event handler attribute in <{tag}> inside DOWNLOAD_ANALYTICS block")
        if re.search(r"\b(?:href|src)\s*=", attrs, re.IGNORECASE):
            raise VerificationError(f"Disallowed href/src attribute in <{tag}> inside DOWNLOAD_ANALYTICS block")

    # Only allow the exact repository metrics-branch URL (if any URL is present)
    allowed_url = f"https://github.com/{repo}/tree/metrics"
    for url_match in URL_RE.finditer(head_mid):
        found_url = url_match.group(0).rstrip(".,;:")
        if found_url != allowed_url:
            raise VerificationError(
                f"Disallowed URL {found_url!r} inside DOWNLOAD_ANALYTICS block (expected only {allowed_url!r})"
            )

    if "| Metric |" not in head_mid or "Snapshot updated:" not in head_mid:
        raise VerificationError("DOWNLOAD_ANALYTICS block does not match expected snapshot table structure")

    return {
        "branch": ALLOWED_BRANCH,
        "changed_files": raw_files,
        "analytics_bytes": len(head_mid.encode("utf-8")),
    }


def _github_get_json(url: str, token: str = "") -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "NewsAlerts-Metrics-Verifier",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _list_pr_files(repo: str, pr_number: int, token: str) -> list[str]:
    files: list[str] = []
    page = 1
    while True:
        url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/files?per_page=100&page={page}"
        batch = _github_get_json(url, token)
        if not batch:
            break
        for item in batch:
            if isinstance(item, dict):
                if item.get("filename"):
                    files.append(item["filename"])
                if item.get("previous_filename"):
                    files.append(item["previous_filename"])
        if len(batch) < 100:
            break
        page += 1
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify a chore/readme-download-metrics PR modifies only README DOWNLOAD_ANALYTICS markers"
    )
    parser.add_argument("--repo", required=True, help="GitHub repository (owner/name)")
    parser.add_argument("--pr", required=True, type=int, help="Pull Request number")
    parser.add_argument("--head-ref", required=True, help="PR head branch name")
    parser.add_argument("--base-ref", default="main", help="PR base branch name")
    parser.add_argument("--same-repo", action="store_true", help="Assert PR head belongs to the same repository")
    parser.add_argument("--is-draft", action="store_true", help="Indicates whether the PR is a draft")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args(argv)

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    try:
        base_readme = subprocess.check_output(
            ["git", "show", f"origin/{args.base_ref}:README.md"],
            cwd=str(args.repo_root),
            text=True,
            encoding="utf-8",
        )
        head_readme_path = Path(args.repo_root) / "README.md"
        if head_readme_path.is_symlink() or not head_readme_path.is_file():
            raise VerificationError("Missing or symlinked README.md in PR checkout")
        head_readme = head_readme_path.read_text(encoding="utf-8")
        changed_files = _list_pr_files(args.repo, args.pr, token)

        res = verify_metrics_pr(
            head_ref=args.head_ref,
            base_ref=args.base_ref,
            changed_files=changed_files,
            base_readme=base_readme,
            head_readme=head_readme,
            repo=args.repo,
            same_repo=args.same_repo,
            is_draft=args.is_draft,
        )
        print(f"[OK] Metrics PR #{args.pr} verified (README.md DOWNLOAD_ANALYTICS only, {res['analytics_bytes']} bytes)")
        return 0
    except VerificationError as e:
        print(f"::error::Metrics PR verification failed: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"::error::Unexpected error during Metrics PR verification: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
