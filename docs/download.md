---
layout: default
title: Download NewsAlerts
permalink: /download/
description: Official multi-OS downloads for NewsAlerts — Institutional US small-cap momentum screener, tape & news terminal.
---

# ⬇️ Download NewsAlerts

<p>
  <a href="https://app.theforgingcompany.lekars.com/" target="_blank" rel="noopener" title="The Forging Company — Software built to endure">
    <img src="../assets/the_forging_company_logo.png" alt="The Forging Company — Software built to endure" height="36" />
  </a>
</p>

**Institutional-grade, real-time US small-cap momentum screener, high-of-day tape, and news intelligence terminal by The Forging Company.**  
Native desktop binaries for **Windows x64**, **macOS arm64 (Apple Silicon)**, and **Linux (`x64` & `arm64`)** — open source under **Apache License 2.0**, with strictly zero Node.js or Electron overhead.

<p id="na-release-status" style="padding:10px 14px; border-radius:8px; border:1px solid #30363d; background:#161b22; color:#c9d1d9; font-size:14px;">
  📦 Latest Stable Release: <strong id="na-latest-tag">Latest on GitHub Releases</strong> ·
  <a id="na-release-notes-link" href="https://github.com/mlgitdev/NewsAlerts/releases/latest">View Full Release Notes ↗</a>
</p>

<p style="padding:10px 14px; border-radius:8px; border:1px solid rgba(251,191,36,0.35); background:rgba(251,191,36,0.08); color:#e6edf3; font-size:14px;">
  <strong>Using or enjoying NewsAlerts?</strong> A quick star helps other traders discover the project and brings us closer to community milestones like official Homebrew inclusion and Windows code signing — thank you!
  <a href="https://github.com/mlgitdev/NewsAlerts" target="_blank" rel="noopener" style="color:#fbbf24; font-weight:600; white-space:nowrap;">⭐ Star NewsAlerts on GitHub ↗</a>
</p>

---

## 🪟 Windows (x64)

| Package | Best For | Direct Download |
| :--- | :--- | :--- |
| **Windows Installer (`Setup.exe`)** | Sub-300ms launch (`%LOCALAPPDATA%\Programs\NewsAlerts`), Start Menu & Desktop shortcuts, clean uninstall | <a id="na-win-setup" href="https://github.com/mlgitdev/NewsAlerts/releases/latest"><strong>⬇️ Download Windows Installer</strong></a> |
| **Portable ZIP (`NewsAlerts-Windows-x64.zip`)** | Zero-install standalone executable (`NewsAlerts.exe`), ideal for USB / portable setups | <a id="na-win-zip" href="https://github.com/mlgitdev/NewsAlerts/releases/latest/download/NewsAlerts-Windows-x64.zip"><strong>⬇️ Download Windows Portable ZIP</strong></a> |

**Quick Start (Windows):**
1. Run `NewsAlerts-Setup-vX.Y.Z.exe` (recommended for instant startup) **or** extract `NewsAlerts-Windows-x64.zip` and double-click `NewsAlerts.exe`.
2. Open **Settings** (`S`) to connect your optional TradingView session cookies, Alpaca Short Borrow keys, and Telegram bot token.

---

## 🍎 macOS (Apple Silicon `arm64`)

| Package | Best For | Direct Download |
| :--- | :--- | :--- |
| **Homebrew Cask (`NewsAlerts.app`)** | 1-command install & upgrade directly into `/Applications` (standalone PyInstaller bundle, zero Python setup) | `brew tap mlgitdev/newsalerts https://github.com/mlgitdev/NewsAlerts && brew install --cask mlgitdev/newsalerts/newsalerts` |
| **Homebrew Formula (`newsalerts` CLI)** | Terminal launcher via Homebrew's signed Python 3.11 (recommended on corporate/MDM Macs) | `brew tap mlgitdev/newsalerts https://github.com/mlgitdev/NewsAlerts && brew install --formula mlgitdev/newsalerts/newsalerts` |
| **macOS Disk Image (`.dmg`)** | Manual drag-and-drop standalone `NewsAlerts.app` into `/Applications` | <a id="na-mac-dmg" href="https://github.com/mlgitdev/NewsAlerts/releases/latest/download/NewsAlerts-macOS-arm64.dmg"><strong>⬇️ Download macOS DMG</strong></a> |
| **macOS Archive (`.tar.gz`)** | Portable archive (`run.sh` / `install.sh`) | <a id="na-mac-tar" href="https://github.com/mlgitdev/NewsAlerts/releases/latest/download/NewsAlerts-macOS-arm64.tar.gz"><strong>⬇️ Download macOS tar.gz</strong></a> |

**Quick Start (macOS — Homebrew Recommended):**
```bash
brew tap mlgitdev/newsalerts https://github.com/mlgitdev/NewsAlerts

# Install standalone NewsAlerts.app (add --appdir=~/Applications for user-scope / no-admin installs)
brew install --cask mlgitdev/newsalerts/newsalerts

# If Gatekeeper blocks first launch (unsigned bundle), clear quarantine:
xattr -dr com.apple.quarantine /Applications/NewsAlerts.app
# (or ~/Applications/NewsAlerts.app if installed to your user Applications folder)

# Or on corporate/MDM Macs that block unsigned .app bundles, use the CLI Formula:
brew install --formula mlgitdev/newsalerts/newsalerts
newsalerts
```

*Or manually:* open `NewsAlerts-macOS-arm64.dmg`, drag `NewsAlerts.app` to **Applications**, and run `xattr -dr com.apple.quarantine /Applications/NewsAlerts.app` (or **System Settings → Privacy & Security → Open Anyway**).

---

## 🐧 Linux (`x64` & `arm64`)

| Package | Best For | Direct Download |
| :--- | :--- | :--- |
| **Homebrew Formula (`newsalerts` CLI)** | 1-command install & upgrade via Homebrew on Linux (`x64` & `arm64`, uses system Python + WebKit2GTK) | `brew tap mlgitdev/newsalerts https://github.com/mlgitdev/NewsAlerts && brew install --formula mlgitdev/newsalerts/newsalerts` |
| **Linux Bundle (`.tar.gz`)** | Architecture-independent Python + Web bundle (`x64` & `arm64`) + `.desktop` launcher + `install.sh` | <a id="na-linux-tar" href="https://github.com/mlgitdev/NewsAlerts/releases/latest/download/NewsAlerts-Linux-x64.tar.gz"><strong>⬇️ Download Linux tar.gz (x64 & arm64)</strong></a> |

**1. Install System WebKit2GTK Prerequisites (pick your distribution):**

| Distribution | Command |
| :--- | :--- |
| **Ubuntu / Debian / Mint / Pop!_OS** | `sudo apt install python3 python3-venv python3-pip python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1` |
| **Fedora (`x64` & `arm64`)** | `sudo dnf install python3 python3-pip python3-gobject webkit2gtk4.1 gtk3` |
| **CentOS Stream 9 / RHEL 9 / Rocky / Alma 9** | `sudo dnf install python3 python3-pip python3-gobject webkit2gtk3 gtk3` |
| **Arch / Arch ARM / BredOS / Manjaro** | `sudo pacman -S python python-gobject webkit2gtk-4.1 gtk3` |
| **openSUSE (Tumbleweed / Leap)** | `sudo zypper install python3 python3-gobject typelib-1_0-Gtk-3_0 typelib-1_0-WebKit2-4_1` |

**2a. Quick Start — Homebrew Formula:**
```bash
brew tap mlgitdev/newsalerts https://github.com/mlgitdev/NewsAlerts
brew install --formula mlgitdev/newsalerts/newsalerts
newsalerts

# Optional: register the KDE/GNOME application menu shortcut
mkdir -p ~/.local/share/applications && cp "$(brew --prefix newsalerts)/share/newsalerts/NewsAlerts.desktop" ~/.local/share/applications/
```

**2b. Quick Start — Release Tarball (`install.sh`, recommended for Arch ARM / BredOS / Fedora ARM):**
```bash
tar -xzf NewsAlerts-Linux-x64.tar.gz
cd NewsAlerts
./install.sh
# Launches via `newsalerts` (or `~/.local/bin/newsalerts` if ~/.local/bin is not yet in PATH)
# Wayland VM / ARM64 SBC blank-window workaround: WEBKIT_DISABLE_DMABUF_RENDERER=1 newsalerts
```

---

## 🛡️ Verification, Releases & Documentation

- **All Releases & Checksums (`SHA256SUMS.txt`)**: [github.com/mlgitdev/NewsAlerts/releases](https://github.com/mlgitdev/NewsAlerts/releases)
- **Feature Roadmap**: [NewsAlerts Feature Roadmap (Upcoming Features & MCP/AI Tracks)](../roadmap)
- **Code Signing & Privacy Policy**: [Code Signing Policy (The Forging Company / SignPath Foundation)](../docs/CODE_SIGNING_POLICY)
- **GitHub Repository**: [github.com/mlgitdev/NewsAlerts](https://github.com/mlgitdev/NewsAlerts)
- **Documentation Wiki**: [NewsAlerts Wiki](https://github.com/mlgitdev/NewsAlerts/wiki)
- **Package Verification & Provenance**: Every release passes deterministic multi-OS binary inspection (`scripts/verify-packages.py`), secret-leak auditing, `SHA256SUMS.txt` hashing, and Sigstore-backed **GitHub Artifact Attestations** (`gh attestation verify <file> --owner mlgitdev`).

<script>
(function () {
  var API_URL = "https://api.github.com/repos/mlgitdev/NewsAlerts/releases/latest";
  fetch(API_URL, { headers: { Accept: "application/vnd.github+json" } })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (rel) {
      if (!rel || !rel.tag_name) return;
      var tag = rel.tag_name;
      var date = rel.published_at ? " (" + rel.published_at.slice(0, 10) + ")" : "";
      var tagEl = document.getElementById("na-latest-tag");
      if (tagEl) tagEl.textContent = tag + date;
      var notesEl = document.getElementById("na-release-notes-link");
      if (notesEl && rel.html_url && /^https:\/\//.test(rel.html_url)) {
        notesEl.href = rel.html_url;
        notesEl.textContent = "Release Notes for " + tag + " ↗";
      }
      var assets = Array.isArray(rel.assets) ? rel.assets : [];
      function findAsset(pred) {
        for (var i = 0; i < assets.length; i++) {
          if (assets[i] && pred(assets[i].name || "") && /^https:\/\//.test(assets[i].browser_download_url || "")) {
            return assets[i];
          }
        }
        return null;
      }
      var setupAsset = findAsset(function (n) { return /^NewsAlerts-Setup-.*\.exe$/i.test(n); });
      var winSetupEl = document.getElementById("na-win-setup");
      if (winSetupEl && setupAsset) {
        winSetupEl.href = setupAsset.browser_download_url;
        winSetupEl.innerHTML = "<strong>⬇️ Download " + setupAsset.name + "</strong>";
      }
    })
    .catch(function () { /* Static fallback links remain active */ });
})();
</script>
