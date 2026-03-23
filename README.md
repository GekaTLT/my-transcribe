# MyTranscribe

Десктопное приложение для транскрибации видео и аудио файлов с помощью OpenAI Whisper.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![License](https://img.shields.io/badge/license-Apache%202.0-blue)
![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Windows-lightgrey)

## Возможности

- Транскрибация видео и аудио файлов (MP4, AVI, MKV, MOV, WebM, MP3, WAV, FLAC, M4A, OGG)
- Выбор модели Whisper (tiny, base, small, medium, large)
- Автоопределение языка или ручной выбор (русский, английский, немецкий, французский и др.)
- Транскрибация выбранного фрагмента с помощью ползунка диапазона
- Управление моделями: скачивание и удаление прямо из приложения
- Адаптивная тема оформления (светлая / тёмная) в зависимости от системных настроек
- Сборка в нативные установщики для macOS (.dmg) и Windows (.exe)

## Требования

- Python 3.10+
- ffmpeg и ffprobe

### Установка ffmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Windows:**
```bash
choco install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt install ffmpeg
```

## Установка

```bash
pip install -e ".[dev]"
```

## Запуск

```bash
python -m my_transcribe
```

Или через Makefile:

```bash
make run
```

## Сборка

```bash
make build       # Собрать приложение через PyInstaller
make installer   # Создать установщик (.dmg на macOS, .exe на Windows)
```

## Разработка

```bash
make lint        # Проверка кода (ruff + mypy)
make fix         # Автоисправление линтера
make clean       # Очистка артефактов сборки
```

## Структура проекта

```
src/my_transcribe/
├── __main__.py       # Точка входа, проверка зависимостей
├── app.py            # Главное окно приложения (PySide6)
├── transcriber.py    # Воркер транскрибации в отдельном потоке
├── model_manager.py  # Скачивание и удаление моделей Whisper
├── constants.py      # Модели, языки, форматы
├── range_slider.py   # Кастомный виджет выбора диапазона
└── style.py          # Стили и адаптация темы

build/
├── transcribe.spec       # Конфигурация PyInstaller
├── dmg_settings.py       # Настройки .dmg (macOS)
└── windows_installer.iss # Inno Setup скрипт (Windows)
```

## Технологии

- [OpenAI Whisper](https://github.com/openai/whisper) — распознавание речи
- [PySide6](https://doc.qt.io/qtforpython-6/) — GUI
- [PyInstaller](https://pyinstaller.org/) — сборка исполняемых файлов
- [Ruff](https://docs.astral.sh/ruff/) — линтер
- [mypy](https://mypy-lang.org/) — статическая типизация

## Лицензия

[Apache License 2.0](LICENSE)
