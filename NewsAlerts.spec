# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Read application version dynamically from root VERSION (SSOT)
_ver_file = Path('VERSION')
app_version = _ver_file.read_text(encoding='utf-8').strip() if _ver_file.is_file() else '2.12.1'

# Collect tzdata for zoneinfo on Windows
tzdata_datas = collect_data_files('tzdata')

# Collect bottle data/assets if any
bottle_datas = collect_data_files('bottle')

# Collect pywebview and pythonnet data/submodules
webview_datas = collect_data_files('webview')
webview_submodules = collect_submodules('webview')

datas = [
    ('web', 'web'),
    ('VERSION', '.'),
    ('docs/releases', 'docs/releases'),
] + tzdata_datas + bottle_datas + webview_datas

# Hidden imports that dynamic loaders or reflection might miss
hiddenimports = [
    'zoneinfo',
    'tzdata',
    'bottle',
    'webview',
] + webview_submodules

if sys.platform == 'win32':
    hiddenimports += [
        'clr_loader',
        'pythonnet',
        'webview.platforms.winforms',
        'webview.platforms.edgechromium',
    ]
elif sys.platform == 'darwin':
    hiddenimports += [
        'webview.platforms.cocoa',
    ]

a = Analysis(
    ['run_app.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['secrets'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

icon_file = 'assets/icon.icns' if sys.platform == 'darwin' else 'assets/icon.ico'
use_upx = sys.platform == 'win32'

if sys.platform != 'darwin':
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        [],
        name='NewsAlerts',
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=use_upx,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=icon_file,
    )

exe_dir = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='NewsAlerts',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=use_upx,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_file,
)

coll = COLLECT(
    exe_dir,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=use_upx,
    upx_exclude=[],
    name='NewsAlerts-App',
)

if sys.platform == 'darwin':
    app = BUNDLE(
        coll,
        name='NewsAlerts.app',
        icon='assets/icon.icns',
        bundle_identifier='com.mlgitdev.newsalerts',
        info_plist={
            'CFBundleName': 'NewsAlerts',
            'CFBundleDisplayName': 'NewsAlerts',
            'CFBundleIdentifier': 'com.mlgitdev.newsalerts',
            'CFBundleVersion': app_version,
            'CFBundleShortVersionString': app_version,
            'NSHighResolutionCapable': True,
            'LSMinimumSystemVersion': '12.0',
            'NSAppleEventsUsageDescription': 'NewsAlerts uses System Events to link ticker symbols to your chosen TradingView Desktop workspace color.',
        },
    )


