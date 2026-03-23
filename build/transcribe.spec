# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec для MyTranscribe.

Сборка:
    macOS:   pyinstaller build/transcribe.spec --distpath dist --workpath build/tmp
    Windows: pyinstaller build/transcribe.spec --distpath dist --workpath build/tmp
"""

import importlib.util
import shutil
import sys
from pathlib import Path

block_cipher = None

ROOT = Path(SPECPATH).parent
SRC = ROOT / "src"

# Иконка
if sys.platform == "darwin":
    icon_file = str(ROOT / "build" / "icon.icns") if (ROOT / "build" / "icon.icns").exists() else None
elif sys.platform == "win32":
    icon_file = str(ROOT / "build" / "icon.ico") if (ROOT / "build" / "icon.ico").exists() else None
else:
    icon_file = None

# --- ffmpeg / ffprobe ---------------------------------------------------
# Ищем в build/ffmpeg/, затем в PATH
_ffmpeg_binaries: list[tuple[str, str]] = []
_ffmpeg_dir = ROOT / "build" / "ffmpeg"

if sys.platform == "win32":
    _names = ["ffmpeg.exe", "ffprobe.exe"]
else:
    _names = ["ffmpeg", "ffprobe"]

for _name in _names:
    _candidate = _ffmpeg_dir / _name
    if _candidate.exists():
        _ffmpeg_binaries.append((str(_candidate), "ffmpeg"))
    else:
        _which = shutil.which(_name)
        if _which:
            _ffmpeg_binaries.append((_which, "ffmpeg"))

if not _ffmpeg_binaries:
    print("WARNING: ffmpeg/ffprobe не найдены — они НЕ будут включены в сборку!")
# -------------------------------------------------------------------------

# --- whisper assets (mel_filters.npz, gpt2 vocab и т.д.) ----------------
_datas: list[tuple[str, str]] = []
_whisper_spec = importlib.util.find_spec("whisper")
if _whisper_spec and _whisper_spec.origin:
    _whisper_assets = Path(_whisper_spec.origin).parent / "assets"
    if _whisper_assets.is_dir():
        _datas.append((str(_whisper_assets), "whisper/assets"))
# -------------------------------------------------------------------------

a = Analysis(
    [str(SRC / "my_transcribe" / "__main__.py")],
    pathex=[str(SRC)],
    binaries=_ffmpeg_binaries,
    datas=_datas,
    hiddenimports=[
        "whisper",
        "whisper.model",
        "whisper.audio",
        "whisper.decoding",
        "whisper.tokenizer",
        "whisper.utils",
        "tiktoken",
        "tiktoken_ext",
        "tiktoken_ext.openai_public",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[str(ROOT / "build" / "hook-numba-stub.py")],
    excludes=["numba", "coverage"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe_name = "MyTranscribe.exe" if sys.platform == "win32" else "MyTranscribe"

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=exe_name,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    icon=icon_file,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="MyTranscribe",
)

# macOS: .app bundle
if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="MyTranscribe.app",
        icon=icon_file,
        bundle_identifier="com.mytranscribe.app",
        info_plist={
            "CFBundleShortVersionString": "1.0.0",
            "CFBundleName": "MyTranscribe",
            "CFBundleDisplayName": "MyTranscribe",
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "11.0",
        },
    )
