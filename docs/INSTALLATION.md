# Installation & Setup Guide

NewsAlerts is an institutional-grade financial momentum terminal. It can be run immediately via our **Universal `make` Developer CLI**, as a **pre-compiled portable executable** (Windows), or installed natively across macOS and Linux.

---

## 1. Universal Developer Workflow (`make`) &mdash; Recommended

NewsAlerts includes a unified, cross-platform `Makefile` providing identical developer commands across Windows, macOS, and Linux:

| Target | Description | Windows Execution | Unix Execution (macOS / Linux) |
|:---|:---|:---|:---|
| `make run` | Launch the desktop terminal application | `powershell -File ./build.ps1 -Task run` | `./run.sh` |
| `make build` | Build standalone binary or install deps | `powershell -File ./build.ps1 -Task build` | `python3 -m pip install -r requirements.txt` |
| `make test` | Run full automated unit test suite | `.venv\Scripts\python.exe -m unittest discover` | `python3 -m unittest discover` |
| `make verify` | Run Package Verification Gate | `powershell -File ./build.ps1 -Task verify-packages` | `python3 scripts/verify-packages.py` |
| `make check` | Scan local/staged files for leaked secrets | `powershell -File ./build.ps1 -Task check` | `git diff --staged` secret scan |
| `make clean` | Remove `build/`, `dist/`, `.venv/`, caches | `powershell -File ./build.ps1 -Task clean` | `rm -rf build/ dist/ .venv/` |
| `make worktree-list` | List active git worktrees | `powershell -File ./build.ps1 -Task worktree-list` | `./scripts/worktree.sh list` |
| `make worktree-new BRANCH=feat/<name>` | Create a new isolated git worktree | `powershell -File ./build.ps1 -Task worktree-new` | `./scripts/worktree.sh new` |
| `make help` | Display targets & detected platform | Formatted CLI help table | Formatted CLI help table |

### Windows Prerequisite for `make`:
Windows does not include GNU `make` by default. Install it in seconds using either package manager:

**Option A: Windows Package Manager (`winget`)**
```powershell
winget install ezwinports.make
```

**Option B: Chocolatey**
```powershell
choco install make -y
```

> **Tip**: If `make` is not recognized immediately after running `winget`, copy `make.exe` to your `PATH` (e.g. `copy "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\ezwinports.make*\bin\make.exe" "$HOME\bin\"`) or simply use the zero-install `.\make.bat <target>` wrapper included in the repository.

---

## 2. Windows x64 Step-by-Step

### Option A: Portable Standalone Executable (For Traders & Non-Developers)
1. Download `NewsAlerts-Windows-x64.zip` from the latest [GitHub Release](https://github.com/mlgitdev/NewsAlerts/releases).
2. Extract the archive to any folder (e.g. `C:\Tools\NewsAlerts` or Desktop).
3. Double-click `NewsAlerts.exe` to run.
4. *No installation, Python runtime, or administrator rights required.*

### Option B: Run from Source
```powershell
# Clone the repository
git clone https://github.com/mlgitdev/NewsAlerts.git
cd NewsAlerts

# Run using the Universal Makefile
make run

# (Or using native PowerShell directly)
.\build.ps1 -Task run
```

### Option C: Recompile Standalone Executable
```powershell
make build
# (Or: .\build.ps1 -Task build)
```

---

## 3. macOS (Apple Silicon arm64) Step-by-Step

### Option A: Homebrew Cask or Formula (Recommended)
NewsAlerts hosts its own Homebrew tap directly in this repository (`Formula/newsalerts.rb` and `Casks/newsalerts.rb`), automatically updated on every GitHub Release:

```bash
# Add the NewsAlerts tap once
brew tap mlgitdev/newsalerts https://github.com/mlgitdev/NewsAlerts

# Install standalone NewsAlerts.app (zero Python setup; add --appdir=~/Applications for no-admin user installs)
brew install --cask mlgitdev/newsalerts/newsalerts

# If Gatekeeper blocks first launch (unsigned bundle), clear quarantine:
xattr -dr com.apple.quarantine /Applications/NewsAlerts.app
# (or ~/Applications/NewsAlerts.app when using --appdir=~/Applications)

# Or install the CLI Formula (runs under Homebrew's signed Python 3.11 — ideal for corporate/MDM Macs)
brew install --formula mlgitdev/newsalerts/newsalerts
newsalerts
```

**Upgrading & Uninstalling:**
```bash
brew upgrade --cask mlgitdev/newsalerts/newsalerts   # or: brew upgrade --formula mlgitdev/newsalerts/newsalerts
brew uninstall --cask --zap mlgitdev/newsalerts/newsalerts
```

> **Gatekeeper & Corporate MDM Note:** Because `NewsAlerts-macOS-arm64.dmg` is currently unsigned, clear quarantine via `xattr -dr com.apple.quarantine /Applications/NewsAlerts.app` (or **System Settings → Privacy & Security → Open Anyway**). On corporate/MDM-enrolled Macs that block unsigned `.app` bundles, use `brew install --formula mlgitdev/newsalerts/newsalerts` instead.

### Option B: Universal Makefile / Quick Launcher
```bash
git clone https://github.com/mlgitdev/NewsAlerts.git
cd NewsAlerts
make run
# (Or: ./run.sh)
```

### Option C: System-Wide Installer
```bash
chmod +x install.sh
./install.sh
```
This configures a dedicated virtual environment and installs a `newsalerts` command in `~/.local/bin/`.

---

## 4. Linux (`x64` & `arm64` — Ubuntu, Debian, Fedora, Arch, BredOS) Step-by-Step

Both the Homebrew Formula and the release tarball are architecture-independent and run natively on **Linux `x86_64` (`x64`)** as well as **Linux `arm64` (`aarch64`)** — including **BredOS**, **Arch Linux ARM**, and Linux ARM64 VMs running on Apple Silicon Macs.

### Prerequisites
NewsAlerts uses `pywebview`, which interfaces with the system's WebKit2GTK engine.

**Ubuntu / Debian / Mint:**
```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip python3-gi libgirepository1.0-dev libcairo2-dev gir1.2-webkit2-4.1 gir1.2-gtk-3.0
```

**Fedora / RHEL:**
```bash
sudo dnf install python3 python3-pip python3-gobject webkit2gtk4.1 gtk3
```

**Arch Linux / Arch Linux ARM / BredOS (`aarch64` & `x64`):**
```bash
sudo pacman -S python python-gobject webkit2gtk-4.1 gtk3
```

> **Arch / BredOS Recommended Install:** Because Arch & BredOS are rolling releases (system Python 3.12/3.13+), prefer the release `.tar.gz` or `git clone` with `./install.sh` / `./run.sh` — both automatically create `.venv` with `--system-site-packages` (so `python-gobject` works with zero compilation) and skip build-only `pyinstaller`.
>
> **Wayland / ARM64 GPU Note:** If WebKit2GTK renders a blank window under Wayland on an ARM64 SBC or VM, launch with:
> `WEBKIT_DISABLE_DMABUF_RENDERER=1 newsalerts`

### Option A: Homebrew on Linux (Recommended)
```bash
brew tap mlgitdev/newsalerts https://github.com/mlgitdev/NewsAlerts
brew install --formula mlgitdev/newsalerts/newsalerts
newsalerts
```
Upgrade anytime with `brew upgrade newsalerts`. The Formula creates a lightweight Homebrew Python 3.11 virtualenv with `--system-site-packages` so it uses your distro's native WebKit2GTK runtime cleanly.

### Option B: Running & Installation from Source
```bash
git clone https://github.com/mlgitdev/NewsAlerts.git
cd NewsAlerts

# Launch immediately
make run

# Or install system desktop launcher and application icon
./install.sh
```

> **Upstream `formulae.brew.sh` / `Homebrew/homebrew-cask` Roadmap (Parked):** Official listing on [formulae.brew.sh](https://formulae.brew.sh/) (`Homebrew/homebrew-core` & `Homebrew/homebrew-cask`) is parked until the repository passes Homebrew's **self-submission notability threshold** (self-submitted repos with `<90 forks, <90 watchers and <225 stars` are rejected — requires **≥ 225 stars**, **≥ 90 forks**, or **≥ 90 watchers**, plus Apple notarization for Cask). Both `Formula/newsalerts.rb` and `Casks/newsalerts.rb` already conform to Homebrew DSL (`license "Apache-2.0"`, `livecheck`, `sha256`, `test do`, `zap`). **Once unparked in the future, always follow [Homebrew/homebrew-cask CONTRIBUTING.md — Adding a Cask](https://github.com/Homebrew/homebrew-cask/blob/HEAD/CONTRIBUTING.md#adding-a-cask) and review current PR conventions at [Homebrew/homebrew-cask/pulls](https://github.com/Homebrew/homebrew-cask/pulls) before submitting.**

---

## 5. Verification & First Run

Once launched, verify your configuration:
1. Open **Settings** (gear icon in the top right).
2. Enter your TradingView `sessionid` cookie in **General & TV Login** for real-time data.
3. (Optional) In **Short Borrow**, enter your Alpaca API credentials.
4. (Optional) In **Sound Alerts**, configure Telegram Bot Token and Chat ID.
5. Click **Save Settings**.
