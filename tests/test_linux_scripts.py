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


if __name__ == "__main__":
    unittest.main()
