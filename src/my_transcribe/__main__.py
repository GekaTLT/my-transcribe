"""Точка входа: python -m my_transcribe."""

from __future__ import annotations

import shutil
import subprocess
import sys


def _check_dependencies() -> None:
    """Проверяет наличие необходимых библиотек и утилит, предлагает установить."""
    missing_pip: list[str] = []

    try:
        import PySide6  # noqa: F401
    except ImportError:
        missing_pip.append("PySide6")

    try:
        import whisper  # noqa: F401
    except ImportError:
        missing_pip.append("openai-whisper")

    missing_system = not shutil.which("ffmpeg") or not shutil.which("ffprobe")

    if not missing_pip and not missing_system:
        return

    print("Не найдены необходимые зависимости:\n")

    if missing_pip:
        for pkg in missing_pip:
            print(f"  • {pkg}")

    if missing_system:
        print("  • ffmpeg / ffprobe")

    print()

    if missing_pip:
        answer = input(
            f"Установить {', '.join(missing_pip)} через pip? [Y/n] "
        ).strip().lower()

        if answer in ("", "y", "yes", "д", "да"):
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", *missing_pip],
            )
            print()
        else:
            print(f"\nУстановите вручную: pip install {' '.join(missing_pip)}")
            sys.exit(1)

    if missing_system:
        if sys.platform == "darwin":
            hint = "brew install ffmpeg"
        elif sys.platform == "win32":
            hint = "https://ffmpeg.org/download.html"
        else:
            hint = "sudo apt install ffmpeg  или  https://ffmpeg.org/download.html"

        print(f"ffmpeg не найден. Установите: {hint}")
        sys.exit(1)


def _is_frozen() -> bool:
    """True если запущено из PyInstaller-сборки."""
    return getattr(sys, "frozen", False)


def _check_ffmpeg_frozen() -> None:
    """Проверяет доступность ffmpeg в frozen-сборке."""
    from my_transcribe.ffmpeg import get_ffmpeg_path, get_ffprobe_path

    ffmpeg = get_ffmpeg_path()
    ffprobe = get_ffprobe_path()

    if not shutil.which(ffmpeg) and ffmpeg in ("ffmpeg", "ffmpeg.exe"):
        from PySide6.QtWidgets import QApplication, QMessageBox

        app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(
            None,
            "Ошибка",
            "ffmpeg не найден.\n\n"
            "Установите ffmpeg и добавьте его в PATH,\n"
            "или поместите ffmpeg.exe / ffprobe.exe рядом с приложением.",
        )
        sys.exit(1)


def main() -> None:
    if _is_frozen():
        _check_ffmpeg_frozen()
    else:
        _check_dependencies()

    from my_transcribe.app import run_app

    run_app()


if __name__ == "__main__":
    main()
