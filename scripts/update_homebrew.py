"""Deterministic generator for same-repo Homebrew Formula (macOS/Linux) and Cask (macOS).

Computes SHA-256 checksums from release artifacts (or explicit CLI digests) and renders:
- Formula/newsalerts.rb
- Casks/newsalerts.rb
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

MACOS_TAR_NAME = "NewsAlerts-macOS-arm64.tar.gz"
LINUX_TAR_NAME = "NewsAlerts-Linux-x64.tar.gz"
MACOS_DMG_NAME = "NewsAlerts-macOS-arm64.dmg"


def normalize_version(raw: str) -> str:
    ver = str(raw or "").strip()
    if ver.startswith(("v", "V")):
        ver = ver[1:]
    if not SEMVER_RE.match(ver):
        raise ValueError(f"Invalid SemVer version: {raw!r}")
    return ver


def sha256_file(path: Path) -> str:
    if not path.is_file():
        raise FileNotFoundError(f"Required release artifact not found: {path}")
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _validate_sha(value: str, label: str) -> str:
    digest = str(value or "").strip().lower()
    if digest.startswith("sha256:"):
        digest = digest.split(":", 1)[1].strip()
    if not SHA256_RE.match(digest):
        raise ValueError(f"Invalid SHA-256 digest for {label}: {value!r}")
    return digest


def render_formula(version: str, macos_tar_sha: str, linux_tar_sha: str) -> str:
    ver = normalize_version(version)
    mac_sha = _validate_sha(macos_tar_sha, MACOS_TAR_NAME)
    lin_sha = _validate_sha(linux_tar_sha, LINUX_TAR_NAME)
    return f'''class Newsalerts < Formula
  desc "Institutional US small-cap momentum screener, tape, and news terminal"
  homepage "https://mlgitdev.github.io/NewsAlerts/"
  version "{ver}"
  license "Apache-2.0"

  on_macos do
    url "https://github.com/mlgitdev/NewsAlerts/releases/download/v{ver}/{MACOS_TAR_NAME}"
    sha256 "{mac_sha}"
    depends_on "python@3.11"
  end

  # Architecture-independent Python + Web assets: supports both Linux x86_64 (x64) and Linux arm64 (aarch64)
  on_linux do
    url "https://github.com/mlgitdev/NewsAlerts/releases/download/v{ver}/{LINUX_TAR_NAME}"
    sha256 "{lin_sha}"
  end

  livecheck do
    url :stable
    strategy :github_latest
  end

  def install
    libexec.install Dir["*"]

    # On macOS, use Homebrew's signed python@3.11.
    # On Linux, use the OS system python3 with --system-site-packages so distro-packaged
    # PyGObject (gi) & WebKit2GTK bindings match the exact Python ABI across x64 & arm64.
    python3 = if OS.mac?
      Formula["python@3.11"].opt_bin/"python3.11"
    elsif File.executable?("/usr/bin/python3")
      "/usr/bin/python3"
    else
      which("python3") || odie("System python3 is required on Linux")
    end

    venv = libexec/".venv"
    venv_args = ["-m", "venv"]
    venv_args << "--system-site-packages" if OS.linux?
    venv_args << venv
    system python3, *venv_args

    pip = venv/"bin/pip"
    system pip, "install", "--upgrade", "pip"
    system pip, "install", "pywebview>=5.0", "requests>=2.31", "tzdata>=2024.1", "bottle>=0.13"

    (bin/"newsalerts").write <<~EOS
      #!/usr/bin/env bash
      set -euo pipefail
      cd "#{{libexec}}"
      exec "#{{venv}}/bin/python" "#{{libexec}}/run_app.py" "$@"
    EOS
    chmod 0755, bin/"newsalerts"

    if OS.linux?
      pkgshare.mkpath
      (share/"applications").mkpath
      icon_src = libexec/"assets/app_icon_transparent.png"
      pkgshare.install icon_src => "newsalerts.png" if icon_src.exist?
      desktop_content = <<~EOS
        [Desktop Entry]
        Version=1.0
        Type=Application
        Name=NewsAlerts
        GenericName=Momentum Stock Screener
        Comment=Real-Time Small-Cap Momentum Stock Screener & Tape Terminal
        Exec=#{{opt_bin}}/newsalerts
        Icon=#{{opt_pkgshare}}/newsalerts.png
        Terminal=false
        Categories=Office;Finance;Network;
        Keywords=finance;stocks;momentum;screener;trading;tradingview;
        StartupNotify=true
      EOS
      (pkgshare/"NewsAlerts.desktop").write desktop_content
      (share/"applications/NewsAlerts.desktop").write desktop_content
    end
  end

  def caveats
    <<~EOS
      Launch NewsAlerts from your terminal with:
        newsalerts

      On macOS, for a standalone /Applications/NewsAlerts.app bundle, install the Cask:
        brew install --cask mlgitdev/newsalerts/newsalerts

      On Linux, pywebview uses your system Python + WebKit2GTK runtime. Install prerequisites if needed:
        Ubuntu/Debian/Mint:         sudo apt install python3-venv python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1
        Fedora:                     sudo dnf install python3 python3-pip python3-gobject webkit2gtk4.1 gtk3
        CentOS/RHEL/Rocky/Alma 9:   sudo dnf install python3 python3-pip python3-gobject webkit2gtk3 gtk3
        Arch / Arch ARM / BredOS:   sudo pacman -S python python-gobject webkit2gtk-4.1 gtk3
        openSUSE (Tumbleweed/Leap): sudo zypper install python3 python3-gobject typelib-1_0-Gtk-3_0 typelib-1_0-WebKit2-4_1

      To add NewsAlerts to your Linux application menu (KDE/GNOME):
        mkdir -p ~/.local/share/applications && cp "#{{opt_pkgshare}}/NewsAlerts.desktop" ~/.local/share/applications/
    EOS
  end

  test do
    py = libexec/".venv/bin/python"
    cmd = "#{{py}} -c \\"import sys; sys.path.insert(0, '#{{libexec}}'); import app.version; print(app.version.get_version())\\""
    output = shell_output(cmd)
    assert_match(/\\A\\d+\\.\\d+\\.\\d+/, output.strip)
  end
end
'''


def render_cask(version: str, macos_dmg_sha: str) -> str:
    ver = normalize_version(version)
    dmg_sha = _validate_sha(macos_dmg_sha, MACOS_DMG_NAME)
    return f'''# Same-repo Homebrew Cask (macOS Apple Silicon).
# Upstream Homebrew/homebrew-cask (formulae.brew.sh) submission is parked until
# self-submission notability is met (>=225 stars, >=90 forks, or >=90 watchers) + notarization.
# Once unparked, always follow: https://github.com/Homebrew/homebrew-cask/blob/HEAD/CONTRIBUTING.md#adding-a-cask
cask "newsalerts" do
  version "{ver}"
  sha256 "{dmg_sha}"

  url "https://github.com/mlgitdev/NewsAlerts/releases/download/v#{{version}}/{MACOS_DMG_NAME}",
      verified: "github.com/mlgitdev/NewsAlerts/"
  name "NewsAlerts"
  desc "Institutional US small-cap momentum screener, tape, and news terminal"
  homepage "https://mlgitdev.github.io/NewsAlerts/"

  livecheck do
    url :url
    strategy :github_latest
  end

  depends_on macos: ">= :monterey"
  depends_on arch: :arm64

  app "NewsAlerts.app"

  zap trash: [
    "~/Library/Application Support/NewsAlerts",
    "~/Library/Caches/com.mlgitdev.newsalerts",
    "~/Library/Preferences/com.mlgitdev.newsalerts.plist",
  ]

  caveats <<~EOS
    NewsAlerts is currently distributed as an unsigned macOS app bundle.
    If macOS Gatekeeper blocks first launch, clear the quarantine attribute:
      xattr -dr com.apple.quarantine "#{{appdir}}/NewsAlerts.app"
    or open System Settings -> Privacy & Security -> Open Anyway.

    On corporate/MDM-managed Macs that block unsigned .app bundles, install
    the CLI Formula instead (runs under Homebrew's signed Python 3.11):
      brew install --formula mlgitdev/newsalerts/newsalerts
  EOS
end
'''


def update_homebrew_files(
    version: str,
    artifacts_dir: Path | None = None,
    repo_root: Path | None = None,
    macos_tar_sha: str = "",
    linux_tar_sha: str = "",
    macos_dmg_sha: str = "",
) -> dict[str, str]:
    ver = normalize_version(version)
    root = Path(repo_root) if repo_root is not None else Path(__file__).resolve().parent.parent

    if artifacts_dir is not None:
        art = Path(artifacts_dir)
        macos_tar_sha = macos_tar_sha or sha256_file(art / MACOS_TAR_NAME)
        linux_tar_sha = linux_tar_sha or sha256_file(art / LINUX_TAR_NAME)
        macos_dmg_sha = macos_dmg_sha or sha256_file(art / MACOS_DMG_NAME)

    formula_text = render_formula(ver, macos_tar_sha, linux_tar_sha)
    cask_text = render_cask(ver, macos_dmg_sha)

    formula_path = root / "Formula" / "newsalerts.rb"
    cask_path = root / "Casks" / "newsalerts.rb"
    formula_path.parent.mkdir(parents=True, exist_ok=True)
    cask_path.parent.mkdir(parents=True, exist_ok=True)

    formula_path.write_text(formula_text, encoding="utf-8", newline="\n")
    cask_path.write_text(cask_text, encoding="utf-8", newline="\n")

    return {
        "version": ver,
        "macos_tar_sha": _validate_sha(macos_tar_sha, MACOS_TAR_NAME),
        "linux_tar_sha": _validate_sha(linux_tar_sha, LINUX_TAR_NAME),
        "macos_dmg_sha": _validate_sha(macos_dmg_sha, MACOS_DMG_NAME),
        "formula": str(formula_path),
        "cask": str(cask_path),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Update Formula/newsalerts.rb and Casks/newsalerts.rb")
    parser.add_argument("--version", required=True, help="Release SemVer version (e.g. 3.6.0 or v3.6.0)")
    parser.add_argument("--artifacts-dir", type=Path, default=None, help="Directory with release archives and DMG")
    parser.add_argument("--repo-root", type=Path, default=None, help="Repository root directory")
    parser.add_argument("--macos-tar-sha", default="", help="Explicit SHA-256 for NewsAlerts-macOS-arm64.tar.gz")
    parser.add_argument("--linux-tar-sha", default="", help="Explicit SHA-256 for NewsAlerts-Linux-x64.tar.gz")
    parser.add_argument("--macos-dmg-sha", default="", help="Explicit SHA-256 for NewsAlerts-macOS-arm64.dmg")
    args = parser.parse_args(argv)

    res = update_homebrew_files(
        version=args.version,
        artifacts_dir=args.artifacts_dir,
        repo_root=args.repo_root,
        macos_tar_sha=args.macos_tar_sha,
        linux_tar_sha=args.linux_tar_sha,
        macos_dmg_sha=args.macos_dmg_sha,
    )
    print(f"[OK] Updated Homebrew Formula & Cask for v{res['version']}")
    print(f"     macOS tar.gz: {res['macos_tar_sha']}")
    print(f"     Linux tar.gz: {res['linux_tar_sha']}")
    print(f"     macOS dmg:    {res['macos_dmg_sha']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
