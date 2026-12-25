"""Strict cryptographic & scope verifier for automated Homebrew sync PRs (chore/homebrew-vX.Y.Z).

Guarantees that ONLY genuine post-release Homebrew Formula/Cask checksum updates matching a
live published GitHub Release (and root VERSION on main) can ever be auto-merged.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any

ALLOWED_FILES = frozenset({"Formula/newsalerts.rb", "Casks/newsalerts.rb"})
BRANCH_RE = re.compile(r"^chore/homebrew-v(\d+\.\d+\.\d+)$")
SHA256_LINE_RE = re.compile(r"^([0-9a-f]{64})\s+\*?(.+?)\s*$", re.IGNORECASE)


class VerificationError(Exception):
    """Raised whenever a Homebrew PR fails any strict security or integrity gate."""


def _load_updater():
    updater_path = Path(__file__).resolve().parent / "update_homebrew.py"
    spec = importlib.util.spec_from_file_location("update_homebrew", updater_path)
    if not spec or not spec.loader:
        raise VerificationError(f"Could not load {updater_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def parse_sha256sums(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        m = SHA256_LINE_RE.match(line)
        if not m:
            continue
        digest, fname = m.group(1).lower(), Path(m.group(2).strip()).name
        out[fname] = digest
    return out


def _normalize_text(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _extract_release_digests(
    release_data: dict[str, Any],
    sha256sums_text: str,
    expected_tag: str,
    required_assets: tuple[str, str, str],
) -> dict[str, str]:
    if not isinstance(release_data, dict):
        raise VerificationError("GitHub Release payload is missing or invalid")
    if release_data.get("tag_name") != expected_tag:
        raise VerificationError(
            f"Release tag mismatch: expected {expected_tag!r}, got {release_data.get('tag_name')!r}"
        )
    if release_data.get("draft"):
        raise VerificationError(f"Release {expected_tag} is still a draft")
    if release_data.get("prerelease"):
        raise VerificationError(f"Release {expected_tag} is a prerelease")

    assets = release_data.get("assets") or []
    by_name = {a.get("name"): a for a in assets if isinstance(a, dict) and a.get("name")}
    sums = parse_sha256sums(sha256sums_text)

    digests: dict[str, str] = {}
    for asset_name in required_assets:
        asset = by_name.get(asset_name)
        if not asset:
            raise VerificationError(f"Published release {expected_tag} is missing required asset {asset_name!r}")

        sum_digest = sums.get(asset_name, "")
        if not re.fullmatch(r"[0-9a-f]{64}", sum_digest):
            raise VerificationError(f"SHA256SUMS.txt for {expected_tag} is missing valid digest for {asset_name!r}")

        raw_api_digest = str(asset.get("digest") or "").strip().lower()
        if raw_api_digest:
            api_digest = raw_api_digest.split(":", 1)[1].strip() if raw_api_digest.startswith("sha256:") else raw_api_digest
            if api_digest != sum_digest:
                raise VerificationError(
                    f"Digest mismatch for {asset_name}: SHA256SUMS.txt={sum_digest} vs GitHub API={api_digest}"
                )
        digests[asset_name] = sum_digest
    return digests


def verify_homebrew_pr(
    *,
    head_ref: str,
    base_ref: str,
    changed_files: list[str],
    repo_root: Path,
    base_version: str,
    release_data: dict[str, Any],
    sha256sums_text: str,
    same_repo: bool = True,
    is_draft: bool = False,
) -> dict[str, str]:
    if not same_repo:
        raise VerificationError("Fork PRs are never eligible for Homebrew auto-merge")
    if is_draft:
        raise VerificationError("Draft PRs are never eligible for Homebrew auto-merge")
    if base_ref != "main":
        raise VerificationError(f"Base branch must be 'main', got {base_ref!r}")

    m = BRANCH_RE.match(str(head_ref or "").strip())
    if not m:
        raise VerificationError(
            f"Branch {head_ref!r} does not match strict 'chore/homebrew-vX.Y.Z' pattern"
        )
    ver = m.group(1)
    tag = f"v{ver}"

    if not changed_files:
        raise VerificationError("PR changes no files")
    norm_files: list[str] = []
    for f in changed_files:
        if not isinstance(f, str) or not f:
            raise VerificationError(f"Invalid filename entry in PR diff: {f!r}")
        norm_files.append(f)
    disallowed = sorted(set(norm_files) - ALLOWED_FILES)
    if disallowed:
        raise VerificationError(
            f"PR touches files outside strict Homebrew allowlist ({sorted(ALLOWED_FILES)}): {disallowed}"
        )

    head_ver_path = Path(repo_root) / "VERSION"
    if not head_ver_path.is_file():
        raise VerificationError("Missing root VERSION file in PR checkout")
    head_ver = head_ver_path.read_text(encoding="utf-8").strip()
    base_ver = str(base_version or "").strip()
    if head_ver != ver or base_ver != ver:
        raise VerificationError(
            f"Version lockstep failed: branch={ver!r}, HEAD VERSION={head_ver!r}, main VERSION={base_ver!r}"
        )

    updater = _load_updater()
    required_assets = (updater.MACOS_TAR_NAME, updater.LINUX_TAR_NAME, updater.MACOS_DMG_NAME)
    digests = _extract_release_digests(release_data, sha256sums_text, tag, required_assets)

    expected_formula = _normalize_text(
        updater.render_formula(ver, digests[updater.MACOS_TAR_NAME], digests[updater.LINUX_TAR_NAME])
    )
    expected_cask = _normalize_text(
        updater.render_cask(ver, digests[updater.MACOS_DMG_NAME])
    )

    formula_path = Path(repo_root) / "Formula" / "newsalerts.rb"
    cask_path = Path(repo_root) / "Casks" / "newsalerts.rb"
    if not formula_path.is_file() or not cask_path.is_file():
        raise VerificationError("Missing Formula/newsalerts.rb or Casks/newsalerts.rb")

    actual_formula = _normalize_text(formula_path.read_text(encoding="utf-8"))
    actual_cask = _normalize_text(cask_path.read_text(encoding="utf-8"))

    if actual_formula != expected_formula:
        raise VerificationError(
            "Formula/newsalerts.rb does not match deterministic render_formula() output for live release digests"
        )
    if actual_cask != expected_cask:
        raise VerificationError(
            "Casks/newsalerts.rb does not match deterministic render_cask() output for live release digests"
        )

    return {
        "version": ver,
        "tag": tag,
        "macos_tar_sha": digests[updater.MACOS_TAR_NAME],
        "linux_tar_sha": digests[updater.LINUX_TAR_NAME],
        "macos_dmg_sha": digests[updater.MACOS_DMG_NAME],
    }


def _github_get_json(url: str, token: str = "") -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "NewsAlerts-Homebrew-Verifier",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _github_get_text(url: str, token: str = "") -> str:
    if not url.startswith("https://"):
        raise VerificationError(f"Refusing non-HTTPS asset URL: {url!r}")
    headers = {"User-Agent": "NewsAlerts-Homebrew-Verifier"}
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8")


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
    parser = argparse.ArgumentParser(description="Verify a chore/homebrew-vX.Y.Z PR against live GitHub Release digests")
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
        m = BRANCH_RE.match(args.head_ref.strip())
        if not m:
            raise VerificationError(
                f"Branch {args.head_ref!r} does not match strict 'chore/homebrew-vX.Y.Z' pattern"
            )
        tag = f"v{m.group(1)}"

        base_ver = subprocess.check_output(
            ["git", "show", f"origin/{args.base_ref}:VERSION"],
            cwd=str(args.repo_root),
            text=True,
        ).strip()
        changed_files = _list_pr_files(args.repo, args.pr, token)
        release_data = _github_get_json(
            f"https://api.github.com/repos/{args.repo}/releases/tags/{tag}",
            token,
        )
        sums_asset = next(
            (a for a in (release_data.get("assets") or []) if a.get("name") == "SHA256SUMS.txt"),
            None,
        )
        if not sums_asset or not sums_asset.get("browser_download_url"):
            raise VerificationError(f"Release {tag} is missing SHA256SUMS.txt asset")
        sha256sums_text = _github_get_text(sums_asset["browser_download_url"], token)

        res = verify_homebrew_pr(
            head_ref=args.head_ref,
            base_ref=args.base_ref,
            changed_files=changed_files,
            repo_root=args.repo_root,
            base_version=base_ver,
            release_data=release_data,
            sha256sums_text=sha256sums_text,
            same_repo=args.same_repo,
            is_draft=args.is_draft,
        )
        print(f"[OK] Homebrew PR #{args.pr} cryptographically verified for {res['tag']}")
        print(f"     macOS tar.gz: {res['macos_tar_sha']}")
        print(f"     Linux tar.gz: {res['linux_tar_sha']}")
        print(f"     macOS dmg:    {res['macos_dmg_sha']}")
        return 0
    except VerificationError as e:
        print(f"::error::Homebrew PR verification failed: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"::error::Unexpected error during Homebrew PR verification: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
