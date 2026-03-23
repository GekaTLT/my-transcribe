"""Менеджер моделей Whisper: проверка, скачивание и удаление."""

from __future__ import annotations

import os

import whisper
from PySide6.QtCore import QThread, Signal

from my_transcribe.constants import WHISPER_MODELS


def _get_cache_dir() -> str:
    """Возвращает путь к кешу моделей Whisper."""
    return os.path.join(os.path.expanduser("~"), ".cache", "whisper")


def is_model_cached(model_name: str) -> bool:
    """Проверяет, скачана ли модель."""
    cache_dir = _get_cache_dir()
    model_file = os.path.join(cache_dir, f"{model_name}.pt")
    return os.path.exists(model_file)


def get_model_file_size(model_name: str) -> int:
    """Возвращает размер файла модели в байтах (0 если не скачана)."""
    cache_dir = _get_cache_dir()
    model_file = os.path.join(cache_dir, f"{model_name}.pt")
    if os.path.exists(model_file):
        return os.path.getsize(model_file)
    return 0


def delete_model(model_name: str) -> bool:
    """Удаляет скачанную модель. Возвращает True если удалена."""
    cache_dir = _get_cache_dir()
    model_file = os.path.join(cache_dir, f"{model_name}.pt")
    if os.path.exists(model_file):
        os.remove(model_file)
        return True
    return False


def get_cached_models() -> list[tuple[str, str, int]]:
    """Возвращает список скачанных моделей: [(name, description, size_bytes), ...]."""
    result: list[tuple[str, str, int]] = []
    for name, desc in WHISPER_MODELS.items():
        size = get_model_file_size(name)
        if size > 0:
            result.append((name, desc, size))
    return result


class ModelDownloader(QThread):
    """Поток для скачивания модели Whisper."""

    progress = Signal(str)
    finished_ok = Signal()
    error = Signal(str)

    def __init__(self, model_name: str) -> None:
        super().__init__()
        self._model_name = model_name

    def run(self) -> None:
        try:
            if is_model_cached(self._model_name):
                self.progress.emit(f"Модель '{self._model_name}' уже скачана.")
                self.finished_ok.emit()
                return

            self.progress.emit(
                f"Скачивание модели '{self._model_name}'... Это может занять несколько минут."
            )
            whisper.load_model(self._model_name)
            self.progress.emit("Модель успешно загружена.")
            self.finished_ok.emit()
        except Exception as exc:
            self.error.emit(f"Ошибка загрузки модели: {exc}")
