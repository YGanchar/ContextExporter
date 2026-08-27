# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller build recipe for ContextExporter.

Produces a single self-contained executable with no console window:

    pyinstaller --noconfirm ContextExporter.spec

The result lands in `dist/`. On Windows that is `dist/ContextExporter.exe`.

`config/config_manager.py` resolves `config.ini` next to `sys.executable` when
`sys.frozen` is set, so a one-file build keeps its settings beside the binary
instead of losing them in the temporary extraction directory.
"""

import sys
from pathlib import Path

# Qt submodules that a widgets-only application never touches. Excluding them
# keeps the bundle from dragging in QML, WebEngine, multimedia and the other
# large optional Qt stacks.
EXCLUDED_QT = [
    "PySide6.Qt3DAnimation",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DExtras",
    "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic",
    "PySide6.Qt3DRender",
    "PySide6.QtBluetooth",
    "PySide6.QtCharts",
    "PySide6.QtDataVisualization",
    "PySide6.QtDesigner",
    "PySide6.QtHelp",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtNfc",
    "PySide6.QtPdf",
    "PySide6.QtPdfWidgets",
    "PySide6.QtPositioning",
    "PySide6.QtQml",
    "PySide6.QtQuick",
    "PySide6.QtQuick3D",
    "PySide6.QtQuickControls2",
    "PySide6.QtQuickWidgets",
    "PySide6.QtRemoteObjects",
    "PySide6.QtScxml",
    "PySide6.QtSensors",
    "PySide6.QtSerialBus",
    "PySide6.QtSerialPort",
    "PySide6.QtSpatialAudio",
    "PySide6.QtSql",
    "PySide6.QtStateMachine",
    "PySide6.QtTest",
    "PySide6.QtTextToSpeech",
    "PySide6.QtWebChannel",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineQuick",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebSockets",
]

# Stdlib and tooling packages that are not part of the runtime path.
EXCLUDED_STDLIB = [
    "tkinter",
    "unittest",
    "pydoc_data",
    "lib2to3",
    "sqlite3",
    "numpy",
    "PIL",
]

# The Windows version resource is only meaningful on Windows; other platforms
# would just warn about an ignored resource file.
_version_file = Path("packaging") / "file_version_info.txt"
version_resource = str(_version_file) if sys.platform == "win32" and _version_file.exists() else None

# An .ico is optional — drop one at packaging/icon.ico and it is picked up.
_icon_file = Path("packaging") / "icon.ico"
icon_resource = str(_icon_file) if _icon_file.exists() else None

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDED_QT + EXCLUDED_STDLIB,
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="ContextExporter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=icon_resource,
    version=version_resource,
)
