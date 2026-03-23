"""Воркер транскрибации: запуск Whisper в отдельном потоке."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import time

import whisper
from PySide6.QtCore import QThread, Signal

from my_transcribe.ffmpeg import ensure_ffmpeg_in_path, get_ffmpeg_path, get_ffprobe_path, subprocess_kwargs


def get_media_duration(file_path: str) -> float | None:
    """Возвращает длительность медиафайла в секундах (через ffprobe)."""
    try:
        result = subprocess.run(
            [
                get_ffprobe_path(), "-v", "quiet",
                "-print_format", "json",
                "-show_format",
                file_path,
            ],
            capture_output=True,
            text=True,
            check=True,
            **subprocess_kwargs(),
        )
        data = json.loads(result.stdout)
        return float(data["format"]["duration"])
    except Exception:
        return None


def _format_time(seconds: float) -> str:
    """Форматирует секунды в HH:MM:SS."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def _extract_segment(
    file_path: str,
    start_sec: float,
    end_sec: float,
) -> str:
    """Извлекает отрезок медиафайла через ffmpeg. Возвращает путь к temp-файлу."""
    suffix = os.path.splitext(file_path)[1] or ".mp4"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp_path = tmp.name

    cmd = [
        get_ffmpeg_path(), "-y",
        "-i", file_path,
        "-ss", str(start_sec),
        "-to", str(end_sec),
        "-c", "copy",
        tmp_path,
    ]
    subprocess.run(cmd, check=True, capture_output=True, **subprocess_kwargs())
    return tmp_path


class TranscribeWorker(QThread):
    """Поток для транскрибации медиафайла."""

    progress = Signal(str)
    segment_ready = Signal(str)
    finished_ok = Signal(str)
    error = Signal(str)

    def __init__(
        self,
        file_path: str,
        model_name: str,
        language: str,
        save_dir: str | None = None,
        start_sec: float | None = None,
        end_sec: float | None = None,
    ) -> None:
        super().__init__()
        self._file_path = file_path
        self._model_name = model_name
        self._language = language
        self._save_dir = save_dir
        self._start_sec = start_sec
        self._end_sec = end_sec
        self._temp_file: str | None = None
        self._cancelled = False

    def cancel(self) -> None:
        """Запрашивает остановку транскрибации."""
        self._cancelled = True

    def run(self) -> None:
        try:
            if self._cancelled:
                return

            ensure_ffmpeg_in_path()

            self.progress.emit(f"Загрузка модели '{self._model_name}'...")
            # Подстраховка: stderr может быть None в GUI-приложении
            if sys.stderr is None:
                sys.stderr = io.StringIO()
            model = whisper.load_model(self._model_name)

            if self._cancelled:
                self.progress.emit("\nОстановлено.")
                return

            # Извлекаем отрезок, если указан
            input_path = self._file_path
            if self._start_sec is not None and self._end_sec is not None:
                self.progress.emit(
                    f"Извлечение отрезка {_format_time(self._start_sec)}"
                    f" - {_format_time(self._end_sec)}..."
                )
                self._temp_file = _extract_segment(
                    self._file_path, self._start_sec, self._end_sec
                )
                input_path = self._temp_file

            if self._cancelled:
                self.progress.emit("\nОстановлено.")
                return

            self.progress.emit(f"Транскрибация: {os.path.basename(self._file_path)}")
            self.progress.emit("Это может занять некоторое время...\n")

            transcribe_kwargs: dict[str, object] = {
                "verbose": False,
            }
            if self._language != "auto":
                transcribe_kwargs["language"] = self._language

            start = time.time()
            result: dict[str, object] = model.transcribe(
                input_path,
                **transcribe_kwargs,
            )
            elapsed = time.time() - start

            if self._cancelled:
                self.progress.emit("\nОстановлено.")
                return

            segments: list[dict[str, object]] = result.get("segments", [])  # type: ignore[assignment]
            full_text: str = result.get("text", "")  # type: ignore[assignment]

            # Корректируем таймкоды если был отрезок
            time_offset = self._start_sec if self._start_sec is not None else 0.0

            for seg in segments:
                if self._cancelled:
                    self.progress.emit("\nОстановлено.")
                    return
                seg_start = float(seg.get("start", 0)) + time_offset  # type: ignore[arg-type]
                seg_end = float(seg.get("end", 0)) + time_offset  # type: ignore[arg-type]
                text = str(seg.get("text", "")).strip()
                self.segment_ready.emit(
                    f"[{_format_time(seg_start)} - {_format_time(seg_end)}]  {text}"
                )

            output_path = self._save_result(segments, full_text, elapsed, time_offset)

            self.progress.emit(f"\nГотово! Время: {elapsed / 60:.1f} мин")
            self.finished_ok.emit(output_path)

        except Exception as exc:
            if not self._cancelled:
                self.error.emit(f"Ошибка транскрибации: {exc}")
        finally:
            if self._temp_file and os.path.exists(self._temp_file):
                os.unlink(self._temp_file)

    def _save_result(
        self,
        segments: list[dict[str, object]],
        full_text: str,
        elapsed: float,
        time_offset: float,
    ) -> str:
        """Сохраняет результат транскрибации в текстовый файл."""
        if self._save_dir:
            file_base = os.path.splitext(os.path.basename(self._file_path))[0]
            output_path = os.path.join(self._save_dir, file_base + "_transcription.txt")
        else:
            base_name = os.path.splitext(self._file_path)[0]
            output_path = base_name + "_transcription.txt"

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(f"Транскрибация: {os.path.basename(self._file_path)}\n")
            f.write(f"Модель: {self._model_name}\n")
            f.write(f"Язык: {self._language}\n")
            if self._start_sec is not None and self._end_sec is not None:
                f.write(
                    f"Отрезок: {_format_time(self._start_sec)}"
                    f" - {_format_time(self._end_sec)}\n"
                )
            f.write(f"Время обработки: {elapsed / 60:.1f} мин\n")
            f.write("=" * 60 + "\n\n")

            for seg in segments:
                seg_start = float(seg.get("start", 0)) + time_offset  # type: ignore[arg-type]
                seg_end = float(seg.get("end", 0)) + time_offset  # type: ignore[arg-type]
                text = str(seg.get("text", "")).strip()
                f.write(f"[{_format_time(seg_start)} - {_format_time(seg_end)}]  {text}\n")

            f.write("\n" + "=" * 60 + "\n")
            f.write("\nПОЛНЫЙ ТЕКСТ:\n\n")
            f.write(full_text)

        return output_path
