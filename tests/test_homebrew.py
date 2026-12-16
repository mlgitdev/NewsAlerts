"""Regression tests for Issue #131: same-repo Homebrew Formula (macOS/Linux), Cask (macOS), and updater."""
from __future__ import annotations

import hashlib
import importlib.util
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UPDATER_PATH = ROOT / "scripts" / "update_homebrew.py"
FORMULA_PATH = ROOT / "Formula" / "newsalerts.rb"
CASK_PATH = ROOT / "Casks" / "newsalerts.rb"


def _load_updater():
    spec = importlib.util.spec_from_file_location("update_homebrew", UPDATER_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestHomebrewFilesAndContracts(unittest.TestCase):
    def test_formula_has_valid_cross_platform_metadata_and_sha256(self):
        self.assertTrue(FORMULA_PATH.is_file(), "Missing Formula/newsalerts.rb")
        text = FORMULA_PATH.read_text(encoding="utf-8")
        for token in (
            "class Newsalerts < Formula",
            'license "Apache-2.0"',
            'depends_on "python@3.11"',
            "on_macos do",
            "on_linux do",
            "NewsAlerts-macOS-arm64.tar.gz",
            "NewsAlerts-Linux-x64.tar.gz",
            "--system-site-packages",
            "livecheck do",
            "def caveats",
            "gir1.2-webkit2-4.1",
            "test do",
        ):
            self.assertIn(token, text, f"Formula missing required stanza/token: {token}")
        shas = re.findall(r'sha256\s+"([0-9a-f]{64})"', text)
        self.assertEqual(len(shas), 2, f"Expected 2 valid 64-hex SHA-256 digests (macOS + Linux), got {shas}")
        # Linux formula must remain architecture-independent (supports both x64 and arm64/aarch64)
        self.assertNotIn("Hardware::CPU.intel?", text)
        self.assertIn("arm64", text)

    def test_cask_has_valid_macos_metadata_and_sha256(self):
        self.assertTrue(CASK_PATH.is_file(), "Missing Casks/newsalerts.rb")
        text = CASK_PATH.read_text(encoding="utf-8")
        for token in (
            'cask "newsalerts" do',
            "NewsAlerts-macOS-arm64.dmg",
            'app "NewsAlerts.app"',
            "livecheck do",
            "zap trash:",
            "~/Library/Application Support/NewsAlerts",
        ):
            self.assertIn(token, text, f"Cask missing required stanza/token: {token}")
        shas = re.findall(r'sha256\s+"([0-9a-f]{64})"', text)
        self.assertEqual(len(shas), 1, f"Expected 1 valid 64-hex SHA-256 digest in Cask, got {shas}")

    def test_updater_generates_deterministic_formula_and_cask(self):
        self.assertTrue(UPDATER_PATH.is_file(), "Missing scripts/update_homebrew.py")
        mod = _load_updater()

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            art_dir = tmp_path / "dist-release"
            art_dir.mkdir()
            mac_tar = art_dir / "NewsAlerts-macOS-arm64.tar.gz"
            lin_tar = art_dir / "NewsAlerts-Linux-x64.tar.gz"
            mac_dmg = art_dir / "NewsAlerts-macOS-arm64.dmg"

            mac_tar.write_bytes(b"synthetic-macos-tar-payload")
            lin_tar.write_bytes(b"synthetic-linux-tar-payload")
            mac_dmg.write_bytes(b"synthetic-macos-dmg-payload")

            expected_mac_tar = hashlib.sha256(mac_tar.read_bytes()).hexdigest()
            expected_lin_tar = hashlib.sha256(lin_tar.read_bytes()).hexdigest()
            expected_mac_dmg = hashlib.sha256(mac_dmg.read_bytes()).hexdigest()

            out_root = tmp_path / "repo"
            result = mod.update_homebrew_files(
                version="v3.6.0",
                artifacts_dir=art_dir,
                repo_root=out_root,
            )

            self.assertEqual(result["version"], "3.6.0")
            formula = (out_root / "Formula" / "newsalerts.rb").read_text(encoding="utf-8")
            cask = (out_root / "Casks" / "newsalerts.rb").read_text(encoding="utf-8")

            self.assertIn('version "3.6.0"', formula)
            self.assertIn(f'sha256 "{expected_mac_tar}"', formula)
            self.assertIn(f'sha256 "{expected_lin_tar}"', formula)
            self.assertIn("releases/download/v3.6.0/NewsAlerts-macOS-arm64.tar.gz", formula)
            self.assertIn("releases/download/v3.6.0/NewsAlerts-Linux-x64.tar.gz", formula)

            self.assertIn('version "3.6.0"', cask)
            self.assertIn(f'sha256 "{expected_mac_dmg}"', cask)
            self.assertIn("releases/download/v#{version}/NewsAlerts-macOS-arm64.dmg", cask)

    def test_pages_config_excludes_formula_and_casks(self):
        cfg = (ROOT / "_config.yml").read_text(encoding="utf-8")
        self.assertIn("- Formula", cfg)
        self.assertIn("- Casks", cfg)

    def test_pyinstaller_spec_and_workflows_support_macos_bundle_and_homebrew(self):
        spec_text = (ROOT / "NewsAlerts.spec").read_text(encoding="utf-8")
        self.assertIn("webview.platforms.cocoa", spec_text)
        self.assertIn('sys.platform == "win32"', spec_text.replace("'", '"'))

        release_yml = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
        self.assertIn("pyinstaller NewsAlerts.spec", release_yml)
        self.assertIn("scripts/update_homebrew.py", release_yml)
        self.assertIn("pull-requests: write", release_yml)
        self.assertIn("gh pr create", release_yml)

        ci_yml = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("ruby -c Formula/newsalerts.rb Casks/newsalerts.rb", ci_yml)
        self.assertIn("package_macos_dmg.sh", ci_yml)
        self.assertIn("ubuntu-24.04-arm", ci_yml)

        dmg_sh = (ROOT / "scripts" / "package_macos_dmg.sh").read_text(encoding="utf-8")
        self.assertIn('mkdir -p "$STAGING_DIR"', dmg_sh)

    def test_upstream_homebrew_parked_notability_and_contributing_reference(self):
        for rel in (".github/AGENTS.md", "docs/SPEC.md", "docs/INSTALLATION.md", "Casks/newsalerts.rb"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("CONTRIBUTING.md#adding-a-cask", text, f"{rel} missing upstream CONTRIBUTING.md#adding-a-cask reference")
            self.assertIn("225", text, f"{rel} missing self-submission 225-star threshold")

    def test_docs_and_download_hub_document_homebrew(self):
        for rel in ("docs/download.md", "docs/INSTALLATION.md", "README.md", "docs/SPEC.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("brew tap mlgitdev/newsalerts", text, f"{rel} missing brew tap instructions")
            self.assertIn("brew install --formula", text, f"{rel} missing explicit --formula instructions")
            self.assertNotIn("--no-quarantine", text, f"{rel} references removed Homebrew --no-quarantine flag")
        for rel in ("Formula/newsalerts.rb", "Casks/newsalerts.rb"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("--no-quarantine", text, f"{rel} references removed Homebrew --no-quarantine flag")
        self.assertIn('xattr -dr com.apple.quarantine "#{appdir}/NewsAlerts.app"', CASK_PATH.read_text(encoding="utf-8"))

    def test_formula_uses_system_python_on_linux_and_ships_desktop_entry(self):
        text = FORMULA_PATH.read_text(encoding="utf-8")
        # python@3.11 must be scoped inside on_macos so Linux uses OS system Python for gi/WebKit2GTK ABI parity
        self.assertNotRegex(text, r'(?m)^  depends_on "python@3\.11"$')
        self.assertRegex(text, r'on_macos do[\s\S]*?depends_on "python@3\.11"[\s\S]*?end')
        self.assertIn("/usr/bin/python3", text)
        # Linux desktop entry with absolute Exec & Icon paths + 1-line caveats install command
        self.assertIn("NewsAlerts.desktop", text)
        self.assertIn("Exec=#{opt_bin}/newsalerts", text)
        self.assertIn("Icon=#{opt_pkgshare}/newsalerts.png", text)
        self.assertIn("~/.local/share/applications/", text)
        # Multi-distro WebKit2GTK caveats
        for token in ("webkit2gtk4.1", "webkit2gtk3", "webkit2gtk-4.1", "typelib-1_0-WebKit2-4_1"):
            self.assertIn(token, text, f"Formula caveats missing Linux distro token: {token}")


if __name__ == "__main__":
    unittest.main()
