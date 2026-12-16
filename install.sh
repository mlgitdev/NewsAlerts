#!/usr/bin/env bash
# NewsAlerts Installation Script (Linux & macOS)
set -e

echo "======================================================="
echo " Installing NewsAlerts Terminal & Screener"
echo " OS: $(uname -s) | Architecture: $(uname -m)"
echo "======================================================="

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN_DIR="${HOME}/.local/bin"
APP_DIR="${HOME}/.local/share/newsalerts"
DESKTOP_DIR="${HOME}/.local/share/applications"
ICON_DIR="${HOME}/.local/share/icons/hicolor/256x256/apps"

mkdir -p "$BIN_DIR"

# 1. Detect Python
if command -v python3 &>/dev/null; then
    PYTHON_CMD="python3"
elif command -v python &>/dev/null; then
    PYTHON_CMD="python"
else
    echo "[-] Error: Python 3.10+ is required. Please install Python 3 and re-run." >&2
    exit 1
fi

PY_VER=$($PYTHON_CMD -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "[+] Detected Python $PY_VER ($PYTHON_CMD)"

# 2. Check OS-specific dependencies
OS_TYPE="$(uname -s)"
if [ "$OS_TYPE" = "Linux" ]; then
    echo "[+] Checking Linux graphical environment..."
    if ! "$PYTHON_CMD" -c "import gi; gi.require_version('WebKit2', '4.1')" 2>/dev/null && ! "$PYTHON_CMD" -c "import gi; gi.require_version('WebKit2', '4.0')" 2>/dev/null; then
        echo "[i] Note: pywebview on Linux requires GTK3 + WebKit2GTK + PyGObject (gi)."
        if command -v pacman &>/dev/null; then
            echo "    Arch / Arch ARM / BredOS:   sudo pacman -S python python-gobject webkit2gtk-4.1 gtk3"
        elif command -v dnf &>/dev/null; then
            echo "    Fedora:                     sudo dnf install python3 python3-pip python3-gobject webkit2gtk4.1 gtk3"
            echo "    CentOS/RHEL/Rocky/Alma 9:   sudo dnf install python3 python3-pip python3-gobject webkit2gtk3 gtk3"
        elif command -v zypper &>/dev/null; then
            echo "    openSUSE (Tumbleweed/Leap): sudo zypper install python3 python3-gobject typelib-1_0-Gtk-3_0 typelib-1_0-WebKit2-4_1"
        else
            echo "    Ubuntu / Debian / Mint:     sudo apt install python3-venv python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-webkit2-4.1"
        fi
    fi
elif [ "$OS_TYPE" = "Darwin" ]; then
    echo "[+] macOS detected. Using native WebKit & Cocoa."
fi

# 3. Create Virtualenv and install runtime requirements (skip build-only pyinstaller)
echo "[+] Setting up environment..."
if [ ! -d "$SCRIPT_DIR/.venv" ]; then
    if [ "$OS_TYPE" = "Linux" ]; then
        "$PYTHON_CMD" -m venv --system-site-packages "$SCRIPT_DIR/.venv"
    else
        "$PYTHON_CMD" -m venv "$SCRIPT_DIR/.venv"
    fi
fi

"$SCRIPT_DIR/.venv/bin/pip" install --upgrade pip
RUNTIME_REQS="$(mktemp)"
trap 'rm -f "$RUNTIME_REQS"' EXIT
grep -viE '^[[:space:]]*(pyinstaller|#|$)' "$SCRIPT_DIR/requirements.txt" > "$RUNTIME_REQS"
"$SCRIPT_DIR/.venv/bin/pip" install -r "$RUNTIME_REQS"

# 4. Create launcher in ~/.local/bin/newsalerts
cat << 'EOF' > "$BIN_DIR/newsalerts"
#!/usr/bin/env bash
TARGET_DIR="INSTALL_PATH_PLACEHOLDER"
cd "$TARGET_DIR"
exec "$TARGET_DIR/.venv/bin/python" "$TARGET_DIR/run_app.py" "$@"
EOF

sed -i.bak "s|INSTALL_PATH_PLACEHOLDER|$SCRIPT_DIR|g" "$BIN_DIR/newsalerts" 2>/dev/null || sed -i "" "s|INSTALL_PATH_PLACEHOLDER|$SCRIPT_DIR|g" "$BIN_DIR/newsalerts"
rm -f "$BIN_DIR/newsalerts.bak"
chmod +x "$BIN_DIR/newsalerts"
echo "[+] Created executable command at: $BIN_DIR/newsalerts"

# 5. OS Application & Desktop Integration
if [ "$OS_TYPE" = "Linux" ]; then
    mkdir -p "$DESKTOP_DIR" "$ICON_DIR"
    if [ -f "$SCRIPT_DIR/assets/app_icon_transparent.png" ]; then
        cp "$SCRIPT_DIR/assets/app_icon_transparent.png" "$ICON_DIR/newsalerts.png"
    fi

    if [ -f "$SCRIPT_DIR/assets/NewsAlerts.desktop" ]; then
        DESKTOP_FILE="$DESKTOP_DIR/NewsAlerts.desktop"
        cp "$SCRIPT_DIR/assets/NewsAlerts.desktop" "$DESKTOP_FILE"
        sed -i.bak "s|^Exec=.*|Exec=$BIN_DIR/newsalerts|" "$DESKTOP_FILE" 2>/dev/null || sed -i "" "s|^Exec=.*|Exec=$BIN_DIR/newsalerts|" "$DESKTOP_FILE"
        if [ -f "$ICON_DIR/newsalerts.png" ]; then
            sed -i.bak "s|^Icon=.*|Icon=$ICON_DIR/newsalerts.png|" "$DESKTOP_FILE" 2>/dev/null || sed -i "" "s|^Icon=.*|Icon=$ICON_DIR/newsalerts.png|" "$DESKTOP_FILE"
        fi
        rm -f "${DESKTOP_FILE}.bak"
        chmod +x "$DESKTOP_FILE"
        if command -v update-desktop-database &>/dev/null; then
            update-desktop-database "$DESKTOP_DIR" 2>/dev/null || true
        fi
        echo "[+] Installed desktop entry to: $DESKTOP_FILE (Exec=$BIN_DIR/newsalerts)"
    fi
elif [ "$OS_TYPE" = "Darwin" ]; then
    MAC_APP_DIR="${HOME}/Applications/NewsAlerts.app"
    mkdir -p "${HOME}/Applications"
    mkdir -p "${MAC_APP_DIR}/Contents/MacOS"
    mkdir -p "${MAC_APP_DIR}/Contents/Resources"

    if [ -f "$SCRIPT_DIR/assets/icon.icns" ]; then
        cp "$SCRIPT_DIR/assets/icon.icns" "${MAC_APP_DIR}/Contents/Resources/icon.icns"
    fi

    APP_VER="2.9.0"
    if [ -f "$SCRIPT_DIR/VERSION" ]; then
        APP_VER="$(cat "$SCRIPT_DIR/VERSION" | tr -d '[:space:]')"
    fi

    cat << EOF > "${MAC_APP_DIR}/Contents/Info.plist"
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key>
    <string>NewsAlerts</string>
    <key>CFBundleDisplayName</key>
    <string>NewsAlerts</string>
    <key>CFBundleIdentifier</key>
    <string>com.mlgitdev.newsalerts</string>
    <key>CFBundleVersion</key>
    <string>${APP_VER}</string>
    <key>CFBundleShortVersionString</key>
    <string>${APP_VER}</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleExecutable</key>
    <string>NewsAlerts</string>
    <key>CFBundleIconFile</key>
    <string>icon.icns</string>
    <key>NSHighResolutionCapable</key>
    <true/>
</dict>
</plist>
EOF

    cat << EOF > "${MAC_APP_DIR}/Contents/MacOS/NewsAlerts"
#!/usr/bin/env bash
cd "$SCRIPT_DIR"
exec "$SCRIPT_DIR/.venv/bin/python" "$SCRIPT_DIR/run_app.py" "\$@"
EOF
    chmod +x "${MAC_APP_DIR}/Contents/MacOS/NewsAlerts"
    echo "[+] Created native macOS Application bundle at: ${MAC_APP_DIR}"
    echo "    (Available in Spotlight, Launchpad, and Finder Applications)"
fi


echo ""
echo "======================================================="
echo "[OK] NewsAlerts installed successfully!"
case ":$PATH:" in
    *":$BIN_DIR:"*)
        echo "     Run command: newsalerts (or ./run.sh)"
        ;;
    *)
        echo "     Run command: $BIN_DIR/newsalerts (or ./run.sh)"
        echo ""
        echo "[!] Note: $BIN_DIR is not currently in your PATH."
        USER_SHELL="$(basename "${SHELL:-}")"
        case "$USER_SHELL" in
            zsh)
                echo "    Add it permanently to your zsh PATH:"
                echo "      echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.zshrc && source ~/.zshrc"
                ;;
            bash)
                echo "    Add it permanently to your bash PATH:"
                echo "      echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.bashrc && source ~/.bashrc"
                ;;
            fish)
                echo "    Add it permanently to your fish PATH:"
                echo "      fish_add_path ~/.local/bin"
                ;;
            *)
                echo "    Add it permanently to your shell profile (~/.profile):"
                echo "      echo 'export PATH=\"\$HOME/.local/bin:\$PATH\"' >> ~/.profile"
                ;;
        esac
        ;;
esac
echo "     Config location:"
if [ "$OS_TYPE" = "Darwin" ]; then
    echo "       ~/Library/Application Support/NewsAlerts/"
else
    echo "       ~/.config/NewsAlerts/"
fi
echo "======================================================="
