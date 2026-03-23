"""Определение пути к ffmpeg / ffprobe."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys


def _bundled_dir() -> str | None:
    """Возвращает каталог с бинарниками внутри PyInstaller-сборки."""
    if getattr(sys, "frozen", False):
        # PyInstaller onedir: бинарники лежат рядом с exe
        exe_dir = os.path.dirname(sys.executable)
        # PyInstaller _MEIPASS (onefile или внутренние данные)
        meipass = getattr(sys, "_MEIPASS", None)

        for base in (exe_dir, meipass):
            if base is None:
                continue
            ffmpeg_dir = os.path.join(base, "ffmpeg")
            if os.path.isdir(ffmpeg_dir):
                return ffmpeg_dir
        # Может лежать прямо рядом с exe
        if os.path.isdir(exe_dir):
            return exe_dir
    return None


def get_ffmpeg_path() -> str:
    """Возвращает полный путь к ffmpeg."""
    bundled = _bundled_dir()
    if bundled:
        ext = ".exe" if sys.platform == "win32" else ""
        candidate = os.path.join(bundled, f"ffmpeg{ext}")
        if os.path.isfile(candidate):
            return candidate
    return shutil.which("ffmpeg") or "ffmpeg"


def get_ffprobe_path() -> str:
    """Возвращает полный путь к ffprobe."""
    bundled = _bundled_dir()
    if bundled:
        ext = ".exe" if sys.platform == "win32" else ""
        candidate = os.path.join(bundled, f"ffprobe{ext}")
        if os.path.isfile(candidate):
            return candidate
    return shutil.which("ffprobe") or "ffprobe"


def ensure_ffmpeg_in_path() -> None:
    """Добавляет каталог с bundled ffmpeg в PATH (для whisper и др.)."""
    bundled = _bundled_dir()
    if bundled and bundled not in os.environ.get("PATH", ""):
        os.environ["PATH"] = bundled + os.pathsep + os.environ.get("PATH", "")


def subprocess_kwargs() -> dict[str, object]:
    """Доп. аргументы для subprocess.run при вызове ffmpeg на Windows.

    Скрывает консольное окно и направляет stdin в DEVNULL.
    """
    kwargs: dict[str, object] = {"stdin": subprocess.DEVNULL}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]
    return kwargs
