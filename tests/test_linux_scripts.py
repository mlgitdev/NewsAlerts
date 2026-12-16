"""Regression tests for Issue #137: Linux/BredOS/Arch ARM64 --system-site-packages & runtime-only deps."""
from __future__ import annotations

import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestLinuxAndBredOSScripts(unittest.TestCase):
    def test_install_sh_uses_system_site_packages_on_linux_and_skips_pyinstaller(self):
        text = (ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertIn("--system-site-packages", text)
        self.assertIn("pacman", text)
        self.assertIn("webkit2gtk-4.1", text)
        self.assertIn("pyinstaller", text.lower())
        self.assertNotIn('pip" install -r "$SCRIPT_DIR/requirements.txt"', text)

    def test_run_sh_uses_system_site_packages_on_linux_and_skips_pyinstaller(self):
        text = (ROOT / "run.sh").read_text(encoding="utf-8")
        self.assertIn("--system-site-packages", text)
        self.assertIn("pyinstaller", text.lower())
        self.assertNotIn('pip" install -r requirements.txt', text)

    def test_makefile_uses_system_site_packages_for_linux_venv(self):
        text = (ROOT / "Makefile").read_text(encoding="utf-8")
        self.assertIn("python3 -m venv --system-site-packages .venv", text)

    def test_shell_scripts_pass_bash_syntax_check(self):
        for script in ("install.sh", "run.sh"):
            first_line = (ROOT / script).read_text(encoding="utf-8").splitlines()[0]
            self.assertEqual(first_line, "#!/usr/bin/env bash")
        bash = shutil.which("bash")
        if not bash or "system32" in bash.lower():
            return
        for script in ("install.sh", "run.sh"):
            res = subprocess.run(
                [bash, "-n", str(ROOT / script)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, f"bash -n failed for {script}: {res.stderr}")

    def test_docs_and_spec_document_bredos_arch_arm64_and_wayland_note(self):
        for rel in ("docs/INSTALLATION.md", "docs/download.md", "docs/SPEC.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("BredOS", text, f"{rel} missing BredOS support note")
        inst = (ROOT / "docs" / "INSTALLATION.md").read_text(encoding="utf-8")
        self.assertIn("WEBKIT_DISABLE_DMABUF_RENDERER=1", inst)

    def test_install_sh_writes_absolute_desktop_paths_and_checks_path(self):
        text = (ROOT / "install.sh").read_text(encoding="utf-8")
        self.assertIn('Exec=$BIN_DIR/newsalerts', text)
        self.assertIn('Icon=$ICON_DIR/newsalerts.png', text)
        self.assertIn('update-desktop-database', text)
        self.assertIn('case ":$PATH:" in', text)
        self.assertIn(".zshrc", text)
        self.assertIn(".bashrc", text)
        self.assertIn("fish_add_path", text)

    def test_install_sh_covers_fedora_el9_arch_debian_and_opensuse(self):
        text = (ROOT / "install.sh").read_text(encoding="utf-8")
        for token in (
            "webkit2gtk4.1",
            "webkit2gtk3",
            "webkit2gtk-4.1",
            "gir1.2-webkit2-4.1",
            "zypper",
            "typelib-1_0-WebKit2-4_1",
        ):
            self.assertIn(token, text, f"install.sh missing distro prerequisite token: {token}")

    def test_docs_cover_all_major_linux_distros(self):
        for rel in ("docs/download.md", "docs/INSTALLATION.md"):
            text = (ROOT / rel).read_text(encoding="utf-8")
            for token in (
                "gir1.2-webkit2-4.1",
                "webkit2gtk4.1",
                "webkit2gtk3",
                "webkit2gtk-4.1",
                "zypper",
                "typelib-1_0-WebKit2-4_1",
            ):
                self.assertIn(token, text, f"{rel} missing Linux distro prerequisite token: {token}")

    def test_linux_webview_error_hint_helper(self):
        from app.main import format_linux_webview_hint

        self.assertIn("webkit2gtk4.1", format_linux_webview_hint('ID=fedora\nVERSION_ID=41\n'))
        self.assertIn("webkit2gtk3", format_linux_webview_hint('ID="centos"\nID_LIKE="rhel fedora"\n'))
        self.assertIn("webkit2gtk3", format_linux_webview_hint('ID="rocky"\nID_LIKE="rhel centos fedora"\n'))
        self.assertIn("webkit2gtk-4.1", format_linux_webview_hint('ID=bredos\nID_LIKE=arch\n'))
        self.assertIn("typelib-1_0-WebKit2-4_1", format_linux_webview_hint('ID="opensuse-tumbleweed"\n'))
        self.assertIn("gir1.2-webkit2-4.1", format_linux_webview_hint('ID=ubuntu\nID_LIKE=debian\n'))
        fallback = format_linux_webview_hint("")
        for token in ("gir1.2-webkit2-4.1", "webkit2gtk4.1", "webkit2gtk3", "webkit2gtk-4.1", "zypper"):
            self.assertIn(token, fallback)


if __name__ == "__main__":
    unittest.main()
