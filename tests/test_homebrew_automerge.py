"""Regression and security tests for Issue #140: strictly scoped Homebrew PR verifier & auto-merge bot."""
from __future__ import annotations

import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERIFIER_PATH = ROOT / "scripts" / "verify_homebrew_pr.py"
UPDATER_PATH = ROOT / "scripts" / "update_homebrew.py"
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "homebrew-automerge.yml"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class TestHomebrewPRVerifierSecurity(unittest.TestCase):
    def _build_valid_fixture(self, tmp_path: Path, version: str = "3.6.1"):
        updater = _load_module("update_homebrew", UPDATER_PATH)
        mac_tar_sha = _sha(b"mac-tar-v361")
        lin_tar_sha = _sha(b"lin-tar-v361")
        mac_dmg_sha = _sha(b"mac-dmg-v361")

        (tmp_path / "VERSION").write_text(f"{version}\n", encoding="utf-8")
        updater.update_homebrew_files(
            version=version,
            repo_root=tmp_path,
            macos_tar_sha=mac_tar_sha,
            linux_tar_sha=lin_tar_sha,
            macos_dmg_sha=mac_dmg_sha,
        )
        sha256sums = "\n".join([
            f"{mac_tar_sha}  NewsAlerts-macOS-arm64.tar.gz",
            f"{lin_tar_sha}  NewsAlerts-Linux-x64.tar.gz",
            f"{mac_dmg_sha}  NewsAlerts-macOS-arm64.dmg",
        ]) + "\n"
        release_data = {
            "tag_name": f"v{version}",
            "draft": False,
            "prerelease": False,
            "assets": [
                {
                    "name": "NewsAlerts-macOS-arm64.tar.gz",
                    "digest": f"sha256:{mac_tar_sha}",
                    "browser_download_url": f"https://github.com/mlgitdev/NewsAlerts/releases/download/v{version}/NewsAlerts-macOS-arm64.tar.gz",
                },
                {
                    "name": "NewsAlerts-Linux-x64.tar.gz",
                    "digest": f"sha256:{lin_tar_sha}",
                    "browser_download_url": f"https://github.com/mlgitdev/NewsAlerts/releases/download/v{version}/NewsAlerts-Linux-x64.tar.gz",
                },
                {
                    "name": "NewsAlerts-macOS-arm64.dmg",
                    "digest": f"sha256:{mac_dmg_sha}",
                    "browser_download_url": f"https://github.com/mlgitdev/NewsAlerts/releases/download/v{version}/NewsAlerts-macOS-arm64.dmg",
                },
                {
                    "name": "SHA256SUMS.txt",
                    "browser_download_url": f"https://github.com/mlgitdev/NewsAlerts/releases/download/v{version}/SHA256SUMS.txt",
                },
            ],
        }
        return release_data, sha256sums

    def test_valid_homebrew_pr_passes_all_checks(self):
        self.assertTrue(VERIFIER_PATH.is_file(), "Missing scripts/verify_homebrew_pr.py")
        mod = _load_module("verify_homebrew_pr", VERIFIER_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release_data, sha256sums = self._build_valid_fixture(root, "3.6.1")
            res = mod.verify_homebrew_pr(
                head_ref="chore/homebrew-v3.6.1",
                base_ref="main",
                changed_files=["Formula/newsalerts.rb", "Casks/newsalerts.rb"],
                repo_root=root,
                base_version="3.6.1",
                release_data=release_data,
                sha256sums_text=sha256sums,
                same_repo=True,
                is_draft=False,
            )
            self.assertEqual(res["version"], "3.6.1")
            self.assertEqual(res["tag"], "v3.6.1")

    def test_rejects_non_homebrew_branch_and_forks(self):
        mod = _load_module("verify_homebrew_pr", VERIFIER_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release_data, sha256sums = self._build_valid_fixture(root, "3.6.1")
            for bad_branch in ("feat/anything-1", "fix/homebrew-v3.6.1", "chore/homebrew-main", "main"):
                with self.assertRaises(mod.VerificationError):
                    mod.verify_homebrew_pr(
                        head_ref=bad_branch,
                        base_ref="main",
                        changed_files=["Formula/newsalerts.rb", "Casks/newsalerts.rb"],
                        repo_root=root,
                        base_version="3.6.1",
                        release_data=release_data,
                        sha256sums_text=sha256sums,
                        same_repo=True,
                    )
            with self.assertRaises(mod.VerificationError):
                mod.verify_homebrew_pr(
                    head_ref="chore/homebrew-v3.6.1",
                    base_ref="main",
                    changed_files=["Formula/newsalerts.rb", "Casks/newsalerts.rb"],
                    repo_root=root,
                    base_version="3.6.1",
                    release_data=release_data,
                    sha256sums_text=sha256sums,
                    same_repo=False,
                )

    def test_rejects_any_file_outside_formula_and_cask_allowlist(self):
        mod = _load_module("verify_homebrew_pr", VERIFIER_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release_data, sha256sums = self._build_valid_fixture(root, "3.6.1")
            for extra in ("VERSION", "app/main.py", ".github/workflows/ci.yml", "README.md"):
                with self.assertRaises(mod.VerificationError):
                    mod.verify_homebrew_pr(
                        head_ref="chore/homebrew-v3.6.1",
                        base_ref="main",
                        changed_files=["Formula/newsalerts.rb", "Casks/newsalerts.rb", extra],
                        repo_root=root,
                        base_version="3.6.1",
                        release_data=release_data,
                        sha256sums_text=sha256sums,
                        same_repo=True,
                    )

    def test_rejects_tampered_formula_cask_hash_or_code_injection(self):
        mod = _load_module("verify_homebrew_pr", VERIFIER_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release_data, sha256sums = self._build_valid_fixture(root, "3.6.1")
            # Inject even a benign comment or command into Formula/newsalerts.rb -> must fail byte-for-byte check
            f_path = root / "Formula" / "newsalerts.rb"
            f_path.write_text(f_path.read_text(encoding="utf-8") + "# injected\n", encoding="utf-8")
            with self.assertRaises(mod.VerificationError):
                mod.verify_homebrew_pr(
                    head_ref="chore/homebrew-v3.6.1",
                    base_ref="main",
                    changed_files=["Formula/newsalerts.rb", "Casks/newsalerts.rb"],
                    repo_root=root,
                    base_version="3.6.1",
                    release_data=release_data,
                    sha256sums_text=sha256sums,
                    same_repo=True,
                )

    def test_rejects_draft_prerelease_or_digest_mismatch(self):
        mod = _load_module("verify_homebrew_pr", VERIFIER_PATH)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            release_data, sha256sums = self._build_valid_fixture(root, "3.6.1")

            draft_rel = dict(release_data, draft=True)
            with self.assertRaises(mod.VerificationError):
                mod.verify_homebrew_pr(
                    head_ref="chore/homebrew-v3.6.1",
                    base_ref="main",
                    changed_files=["Formula/newsalerts.rb", "Casks/newsalerts.rb"],
                    repo_root=root,
                    base_version="3.6.1",
                    release_data=draft_rel,
                    sha256sums_text=sha256sums,
                    same_repo=True,
                )

            bad_sums = sha256sums.replace(sha256sums[:8], "00000000", 1)
            with self.assertRaises(mod.VerificationError):
                mod.verify_homebrew_pr(
                    head_ref="chore/homebrew-v3.6.1",
                    base_ref="main",
                    changed_files=["Formula/newsalerts.rb", "Casks/newsalerts.rb"],
                    repo_root=root,
                    base_version="3.6.1",
                    release_data=release_data,
                    sha256sums_text=bad_sums,
                    same_repo=True,
                )

    def test_workflow_release_and_docs_enforce_strict_automerge_scope(self):
        self.assertTrue(WORKFLOW_PATH.is_file(), "Missing .github/workflows/homebrew-automerge.yml")
        wf = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("startsWith(github.event.pull_request.head.ref, 'chore/homebrew-v')", wf)
        self.assertIn("github.event.pull_request.head.repo.full_name == github.repository", wf)
        self.assertIn("scripts/verify_homebrew_pr.py", wf)
        self.assertIn("ruby -c Formula/newsalerts.rb Casks/newsalerts.rb", wf)
        self.assertIn("scripts/automerge_pr.py", wf)

        automerge_py = (ROOT / "scripts" / "automerge_pr.py").read_text(encoding="utf-8")
        self.assertIn("--auto", automerge_py)
        self.assertIn("--squash", automerge_py)
        self.assertIn("--delete-branch", automerge_py)

        release_yml = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertIn("secrets.HOMEBREW_BOT_TOKEN", release_yml)

        gh_agents = (ROOT / ".github" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("HOMEBREW_BOT_TOKEN", gh_agents)
        self.assertIn("homebrew-automerge.yml", gh_agents)

        spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        self.assertIn("verify_homebrew_pr.py", spec)
        self.assertIn("homebrew-automerge.yml", spec)


if __name__ == "__main__":
    unittest.main()
