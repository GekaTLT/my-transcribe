"""Менеджер моделей Whisper: проверка, скачивание и удаление."""

from __future__ import annotations

import hashlib
import os
import urllib.request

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
    download_progress = Signal(int, int)  # (downloaded_bytes, total_bytes)
    finished_ok = Signal()
    error = Signal(str)

    def __init__(self, model_name: str) -> None:
        super().__init__()
        self._model_name = model_name
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        try:
            if is_model_cached(self._model_name):
                self.progress.emit(f"Модель '{self._model_name}' уже скачана.")
                self.finished_ok.emit()
                return

            self.progress.emit(f"Скачивание модели '{self._model_name}'...")
            self._download_model()
            if self._cancelled:
                return
            self.progress.emit("Модель успешно загружена.")
            self.finished_ok.emit()
        except Exception as exc:
            if not self._cancelled:
                self.error.emit(f"Ошибка загрузки модели: {exc}")

    def _download_model(self) -> None:
        # Получаем URL из whisper
        url = whisper._MODELS.get(self._model_name)
        if url is None:
            raise ValueError(f"Неизвестная модель: {self._model_name}")

        cache_dir = _get_cache_dir()
        os.makedirs(cache_dir, exist_ok=True)
        download_target = os.path.join(cache_dir, f"{self._model_name}.pt")
        tmp_file = download_target + ".tmp"

        expected_sha256 = url.split("/")[-2]

        try:
            with urllib.request.urlopen(url) as response:
                total = int(response.headers.get("Content-Length", 0))
                downloaded = 0
                sha256_hash = hashlib.sha256()
                chunk_size = 1024 * 1024  # 1 МБ

                with open(tmp_file, "wb") as f:
                    while True:
                        if self._cancelled:
                            return
                        chunk = response.read(chunk_size)
                        if not chunk:
                            break
                        f.write(chunk)
                        sha256_hash.update(chunk)
                        downloaded += len(chunk)
                        self.download_progress.emit(downloaded, total)

            if sha256_hash.hexdigest() != expected_sha256:
                raise RuntimeError(
                    "Контрольная сумма не совпадает. Файл повреждён, попробуйте снова."
                )

            os.replace(tmp_file, download_target)
        finally:
            if os.path.exists(tmp_file):
                os.remove(tmp_file)
