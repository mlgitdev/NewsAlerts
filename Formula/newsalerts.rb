class Newsalerts < Formula
  desc "Institutional US small-cap momentum screener, tape, and news terminal"
  homepage "https://mlgitdev.github.io/NewsAlerts/"
  version "3.5.1"
  license "Apache-2.0"

  on_macos do
    url "https://github.com/mlgitdev/NewsAlerts/releases/download/v3.5.1/NewsAlerts-macOS-arm64.tar.gz"
    sha256 "eb0ae3d8d224dd5be8a9e10c4d8bfc2ebf27f46cb1a55bb522cf87b4026187d3"
  end

  # Architecture-independent Python + Web assets: supports both Linux x86_64 (x64) and Linux arm64 (aarch64)
  on_linux do
    url "https://github.com/mlgitdev/NewsAlerts/releases/download/v3.5.1/NewsAlerts-Linux-x64.tar.gz"
    sha256 "957ee54a69603fa90bb7d5fa1bf9f81dfa47c71b3927a7ea24b6ce52de16a8d8"
  end

  livecheck do
    url :stable
    strategy :github_latest
  end

  depends_on "python@3.11"

  def install
    libexec.install Dir["*"]

    python3 = Formula["python@3.11"].opt_bin/"python3.11"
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
      cd "#{libexec}"
      exec "#{venv}/bin/python" "#{libexec}/run_app.py" "$@"
    EOS
    chmod 0755, bin/"newsalerts"
  end

  def caveats
    <<~EOS
      Launch NewsAlerts from your terminal with:
        newsalerts

      On macOS, for a standalone /Applications/NewsAlerts.app bundle, install the Cask:
        brew install --cask mlgitdev/newsalerts/newsalerts

      On Linux, pywebview uses your system WebKit2GTK runtime. If the window fails to open, install:
        Ubuntu/Debian: sudo apt install python3-gi gir1.2-webkit2-4.1 gir1.2-gtk-3.0
        Fedora/RHEL:   sudo dnf install python3-gobject webkit2gtk4.1 gtk3
        Arch Linux:    sudo pacman -S python-gobject webkit2gtk-4.1 gtk3
    EOS
  end

  test do
    py = libexec/".venv/bin/python"
    cmd = "#{py} -c \"import sys; sys.path.insert(0, '#{libexec}'); import app.version; print(app.version.get_version())\""
    output = shell_output(cmd)
    assert_match(/\A\d+\.\d+\.\d+/, output.strip)
  end
end
