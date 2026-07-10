# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec — builds a macOS .app bundle for SaloneCepte Studio."""

block_cipher = None

a = Analysis(
    ['run.py'],
    pathex=[],
    binaries=[],
    datas=[('assets/logo.svg', 'assets')],
    hiddenimports=[
        'pynput.keyboard._darwin',
        'pynput.mouse._darwin',
        'PySide6.QtSvg',
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=['tkinter'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name='SaloneCepte Studio',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/icon.icns',
)
coll = COLLECT(
    exe, a.binaries, a.datas,
    strip=False, upx=False, name='SaloneCepte Studio',
)
app = BUNDLE(
    coll,
    name='SaloneCepte Studio.app',
    icon='assets/icon.icns',
    bundle_identifier='com.saloncepte.studio',
    info_plist={
        'CFBundleName': 'SaloneCepte Studio',
        'CFBundleDisplayName': 'SaloneCepte Studio',
        'CFBundleShortVersionString': '0.1.0',
        'NSHighResolutionCapable': True,
        # TCC prompts shown on first use of automation / recording:
        'NSAppleEventsUsageDescription':
            'Fare ve klavye hareketlerini otomatik oynatmak için gerekir.',
    },
)
