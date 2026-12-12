# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller onedir build: fast startup and fewer AV false positives than onefile."""
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_submodules, copy_metadata

ROOT = Path(SPECPATH).resolve().parent

datas = [(str(ROOT / "alex" / "assets"), "assets")]
binaries = []
hiddenimports = [
    "win32timezone",
    "win32gui",
    "win32crypt",
    "pythoncom",
    "pywintypes",
    "pyttsx3.drivers.sapi5",
]

for package in ("customtkinter", "speech_recognition", "pycaw"):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(package)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden
hiddenimports += collect_submodules("pyttsx3.drivers")
hiddenimports += collect_submodules("comtypes.gen")
for distribution in ("openai", "PyAudio", "pyttsx3", "psutil", "pywin32", "comtypes"):
    datas += copy_metadata(distribution)

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[str(ROOT / "packaging" / "runtime_hook.py")],
    excludes=[
        "matplotlib", "pandas", "numpy", "scipy", "PyQt5", "PyQt6",
        "PySide2", "PySide6", "IPython", "jupyter", "pytest", "tkinter.test",
    ],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AlexAI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "alex" / "assets" / "alex.ico"),
    version=str(ROOT / "packaging" / "version_info.txt"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="AlexAI",
)
