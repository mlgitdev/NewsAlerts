class Newsalerts < Formula
  desc "Institutional US small-cap momentum screener, tape, and news terminal"
  homepage "https://mlgitdev.github.io/NewsAlerts/"
  version "3.11.0"
  license "Apache-2.0"

  on_macos do
    url "https://github.com/mlgitdev/NewsAlerts/releases/download/v3.11.0/NewsAlerts-macOS-arm64.tar.gz"
    sha256 "27134b63014ea5f2860e52f1d83f22331de260acf36a0b7cccc09abf8f6c7285"
    depends_on "python@3.11"
  end

  # Architecture-independent Python + Web assets: supports both Linux x86_64 (x64) and Linux arm64 (aarch64)
  on_linux do
    url "https://github.com/mlgitdev/NewsAlerts/releases/download/v3.11.0/NewsAlerts-Linux-x64.tar.gz"
    sha256 "9e44958d194484dd4e0f22a50fd8fe85fbb7eb15f6f43add774bc0ca84038b0f"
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
      cd "#{libexec}"
      exec "#{venv}/bin/python" "#{libexec}/run_app.py" "$@"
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
        Exec=#{opt_bin}/newsalerts
        Icon=#{opt_pkgshare}/newsalerts.png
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
        mkdir -p ~/.local/share/applications && cp "#{opt_pkgshare}/NewsAlerts.desktop" ~/.local/share/applications/
    EOS
  end

  test do
    py = libexec/".venv/bin/python"
    cmd = "#{py} -c \"import sys; sys.path.insert(0, '#{libexec}'); import app.version; print(app.version.get_version())\""
    output = shell_output(cmd)
    assert_match(/\A\d+\.\d+\.\d+/, output.strip)
  end
end
