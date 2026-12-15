class Newsalerts < Formula
  desc "Institutional US small-cap momentum screener, tape, and news terminal"
  homepage "https://mlgitdev.github.io/NewsAlerts/"
  version "3.6.0"
  license "Apache-2.0"

  on_macos do
    url "https://github.com/mlgitdev/NewsAlerts/releases/download/v3.6.0/NewsAlerts-macOS-arm64.tar.gz"
    sha256 "c71fd903168869c9a1f0aedbed2cd2ef008bdcdc11cbf00c46596d3dbe957a10"
  end

  # Architecture-independent Python + Web assets: supports both Linux x86_64 (x64) and Linux arm64 (aarch64)
  on_linux do
    url "https://github.com/mlgitdev/NewsAlerts/releases/download/v3.6.0/NewsAlerts-Linux-x64.tar.gz"
    sha256 "1b5b3995d8f4b2457639e49f3ae5f3505de30aafe1d4cdc2f33a36744fa720d3"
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
