"""Настройки для создания .dmg (macOS installer).

Использование:
    pip install dmgbuild
    dmgbuild -s build/dmg_settings.py "MyTranscribe" dist/MyTranscribe.dmg
"""

import os
from pathlib import Path

# dmgbuild выполняет этот файл через exec, __file__ недоступен
# Определяем ROOT относительно cwd (запуск из корня проекта)
ROOT = Path(os.getcwd())

# --- Основные ---
volume_name = "MyTranscribe"
format = "UDBZ"  # noqa: A001
size = None  # автоматически
files = [str(ROOT / "dist" / "MyTranscribe.app")]
symlinks = {"Applications": "/Applications"}

# --- Внешний вид ---
icon_size = 100
text_size = 14

# Размер окна
window_rect = ((200, 200), (640, 480))

# Позиции иконок
icon_locations = {
    "MyTranscribe.app": (160, 200),
    "Applications": (480, 200),
}

# Фон
background_color = "#1E1E1E"

# Иконка .dmg
_icns = ROOT / "build" / "icon.icns"
icon = str(_icns) if _icns.exists() else None
