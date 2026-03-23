"""Главное окно приложения MyTranscribe."""

from __future__ import annotations

import os
import subprocess
import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from my_transcribe.constants import (
    APP_NAME,
    DEFAULT_LANGUAGE,
    DEFAULT_MODEL,
    FILE_FILTER,
    LANGUAGES,
    WHISPER_MODELS,
)
from my_transcribe.model_manager import (
    ModelDownloader,
    delete_model,
    get_cached_models,
)
from my_transcribe.range_slider import RangeSlider
from my_transcribe.style import get_stylesheet, is_dark_theme
from my_transcribe.transcriber import TranscribeWorker, get_media_duration


def _format_time_hms(seconds: int) -> str:
    """Форматирует секунды в HH:MM:SS."""
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def _format_size(size_bytes: int) -> str:
    """Форматирует размер в человекочитаемый вид."""
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.0f} КБ"
    if size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.0f} МБ"
    return f"{size_bytes / (1024 * 1024 * 1024):.1f} ГБ"



class ModelManagerDialog(QDialog):
    """Диалог управления моделями: скачивание и удаление."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Управление моделями")
        self.setMinimumWidth(500)
        self._downloader: ModelDownloader | None = None
        self._downloading_model: str | None = None
        self._card_widgets: dict[str, dict[str, QWidget]] = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel("Модели Whisper")
        title.setObjectName("title")
        layout.addWidget(title)

        self._models_container = QVBoxLayout()
        layout.addLayout(self._models_container)

        self._refresh()

        btn_close = QPushButton("Закрыть")
        btn_close.setObjectName("secondaryBtn")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)

    def _refresh(self) -> None:
        while self._models_container.count():
            item = self._models_container.takeAt(0)
            if item is not None:
                widget = item.widget()
                if widget:
                    widget.deleteLater()

        self._card_widgets.clear()
        cached = get_cached_models()
        cached_names = {name for name, _, _ in cached}

        total_size = sum(size for _, _, size in cached)

        for name, desc in WHISPER_MODELS.items():
            row = QFrame()
            row.setObjectName("card")
            row_layout = QVBoxLayout(row)
            row_layout.setContentsMargins(12, 8, 12, 8)

            top_row = QHBoxLayout()

            info = QVBoxLayout()
            info.setSpacing(2)
            name_lbl = QLabel(desc)
            name_lbl.setObjectName("fileName")
            info.addWidget(name_lbl)

            if name in cached_names:
                size = next(s for n, _, s in cached if n == name)
                status = QLabel(f"Скачана ({_format_size(size)})")
                status.setObjectName("successText")
            else:
                status = QLabel("Не скачана")
                status.setObjectName("filePath")
            info.addWidget(status)

            top_row.addLayout(info, stretch=1)

            if name in cached_names:
                btn = QPushButton("Удалить")
                btn.setObjectName("dangerBtn")
                btn.clicked.connect(self._make_delete_handler(name))
            else:
                btn = QPushButton("Скачать")
                btn.setObjectName("fileBtn")
                btn.clicked.connect(self._make_download_handler(name))

            cancel_btn = QPushButton("Отменить")
            cancel_btn.setObjectName("dangerBtn")
            cancel_btn.setVisible(False)
            cancel_btn.clicked.connect(self._cancel_download)

            top_row.addWidget(btn)
            top_row.addWidget(cancel_btn)
            row_layout.addLayout(top_row)

            progress_bar = QProgressBar()
            progress_bar.setRange(0, 100)
            progress_bar.setVisible(False)
            row_layout.addWidget(progress_bar)

            progress_lbl = QLabel("")
            progress_lbl.setObjectName("filePath")
            progress_lbl.setVisible(False)
            row_layout.addWidget(progress_lbl)

            self._card_widgets[name] = {
                "row": row,
                "btn": btn,
                "cancel_btn": cancel_btn,
                "status": status,
                "progress_bar": progress_bar,
                "progress_lbl": progress_lbl,
            }

            self._models_container.addWidget(row)

        if total_size > 0:
            total_lbl = QLabel(f"Занято на диске: {_format_size(total_size)}")
            total_lbl.setObjectName("subtitle")
            self._models_container.addWidget(total_lbl)

    def _make_download_handler(self, name: str):  # type: ignore[no-untyped-def]
        """Создаёт обработчик для кнопки скачивания."""
        def handler() -> None:
            self._download(name)
        return handler

    def _make_delete_handler(self, name: str):  # type: ignore[no-untyped-def]
        """Создаёт обработчик для кнопки удаления."""
        def handler() -> None:
            self._delete(name)
        return handler

    def _download(self, model_name: str) -> None:
        self._downloading_model = model_name
        self._set_buttons_enabled(False)

        widgets = self._card_widgets.get(model_name)
        if widgets:
            widgets["btn"].setVisible(False)
            widgets["cancel_btn"].setVisible(True)
            widgets["cancel_btn"].setEnabled(True)
            widgets["progress_bar"].setValue(0)
            widgets["progress_bar"].setVisible(True)
            widgets["progress_lbl"].setText("Подготовка...")
            widgets["progress_lbl"].setVisible(True)
            widgets["status"].setText("Скачивание...")

        self._downloader = ModelDownloader(model_name)
        self._downloader.progress.connect(self._on_progress)
        self._downloader.download_progress.connect(self._on_download_progress)
        self._downloader.finished_ok.connect(self._on_download_done)
        self._downloader.error.connect(self._on_download_error)
        self._downloader.start()

    def _cancel_download(self) -> None:
        if self._downloader:
            self._downloader.cancel()
            self._downloader.wait()
            self._downloader = None
        self._downloading_model = None
        self._set_buttons_enabled(True)
        self._refresh()

    def _on_progress(self, text: str) -> None:
        widgets = self._card_widgets.get(self._downloading_model or "")
        if widgets:
            widgets["progress_lbl"].setText(text)

    def _on_download_progress(self, downloaded: int, total: int) -> None:
        widgets = self._card_widgets.get(self._downloading_model or "")
        if widgets and total > 0:
            percent = int(downloaded * 100 / total)
            widgets["progress_bar"].setValue(percent)
            widgets["progress_lbl"].setText(
                f"Скачивание... {_format_size(downloaded)} / {_format_size(total)} ({percent}%)"
            )

    def _on_download_done(self) -> None:
        self._downloading_model = None
        self._set_buttons_enabled(True)
        self._refresh()

    def _on_download_error(self, msg: str) -> None:
        widgets = self._card_widgets.get(self._downloading_model or "")
        if widgets:
            widgets["progress_bar"].setVisible(False)
            widgets["progress_lbl"].setText(f"Ошибка: {msg}")
            widgets["btn"].setVisible(True)
            widgets["cancel_btn"].setVisible(False)
        self._downloading_model = None
        self._set_buttons_enabled(True)

    def _delete(self, model_name: str) -> None:
        reply = QMessageBox.question(
            self,
            "Удалить модель?",
            f"Удалить модель '{model_name}'? Её можно будет скачать заново.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            delete_model(model_name)
            self._refresh()

    def _set_buttons_enabled(self, enabled: bool) -> None:
        for i in range(self._models_container.count()):
            item = self._models_container.itemAt(i)
            if item is not None:
                widget = item.widget()
                if widget:
                    widget.setEnabled(enabled)


class MainWindow(QMainWindow):
    """Главное окно приложения транскрибации."""

    def __init__(self) -> None:
        super().__init__()
        self._file_path: str | None = None
        self._output_path: str | None = None
        self._save_dir: str | None = None
        self._worker: TranscribeWorker | None = None
        self._downloader: ModelDownloader | None = None

        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(720, 640)

        central = QWidget()
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setSpacing(16)
        root.setContentsMargins(24, 24, 24, 24)

        # --- Заголовок ---
        header = QVBoxLayout()
        header.setSpacing(2)

        title = QLabel(APP_NAME)
        title.setObjectName("title")
        header.addWidget(title)

        subtitle = QLabel("Транскрибация видео и аудио с помощью OpenAI Whisper")
        subtitle.setObjectName("subtitle")
        header.addWidget(subtitle)

        root.addLayout(header)

        # --- Файл + кнопка выбора ---
        file_card = QFrame()
        file_card.setObjectName("card")
        file_layout = QHBoxLayout(file_card)
        file_layout.setContentsMargins(16, 14, 16, 14)

        file_info = QVBoxLayout()
        file_info.setSpacing(2)
        self._lbl_file_name = QLabel("Файл не выбран")
        self._lbl_file_name.setObjectName("fileName")
        file_info.addWidget(self._lbl_file_name)

        self._lbl_file_path = QLabel("")
        self._lbl_file_path.setObjectName("filePath")
        self._lbl_file_path.setWordWrap(True)
        file_info.addWidget(self._lbl_file_path)
        file_layout.addLayout(file_info, stretch=1)

        self._btn_file = QPushButton("Выбрать файл")
        self._btn_file.setObjectName("fileBtn")
        self._btn_file.clicked.connect(self._on_select_file)
        file_layout.addWidget(self._btn_file)

        root.addWidget(file_card)

        # --- Настройки (QGridLayout) ---
        settings_card = QFrame()
        settings_card.setObjectName("card")
        grid = QGridLayout(settings_card)
        grid.setContentsMargins(20, 16, 20, 20)
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(6)

        # Row 0: заголовок
        settings_title = QLabel("НАСТРОЙКИ")
        settings_title.setObjectName("sectionLabel")
        grid.addWidget(settings_title, 0, 0, 1, 4)

        # Row 1: метки "Модель" и "Язык"
        model_lbl = QLabel("Модель")
        model_lbl.setObjectName("sectionLabel")
        grid.addWidget(model_lbl, 1, 0)

        lang_lbl = QLabel("Язык")
        lang_lbl.setObjectName("sectionLabel")
        grid.addWidget(lang_lbl, 1, 1)

        # Row 2: комбобоксы + кнопка управления
        self._combo_model = QComboBox()
        self._combo_model.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._refresh_model_combo()
        grid.addWidget(self._combo_model, 2, 0)

        self._combo_lang = QComboBox()
        self._combo_lang.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        for key, name in LANGUAGES.items():
            self._combo_lang.addItem(name, key)
        lang_keys = list(LANGUAGES.keys())
        if DEFAULT_LANGUAGE in lang_keys:
            self._combo_lang.setCurrentIndex(lang_keys.index(DEFAULT_LANGUAGE))
        grid.addWidget(self._combo_lang, 2, 1)

        self._btn_manage_models = QPushButton("Управление моделями")
        self._btn_manage_models.setObjectName("fileBtn")
        self._btn_manage_models.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self._btn_manage_models.clicked.connect(self._on_manage_models)
        grid.addWidget(self._btn_manage_models, 2, 2, 1, 2)

        # Row 3: разделитель
        grid.setRowMinimumHeight(3, 10)

        # Row 4: чекбокс отрезка + время
        seg_header = QHBoxLayout()
        self._chk_segment = QCheckBox("Транскрибировать отрезок")
        self._chk_segment.setObjectName("segmentCheck")
        self._chk_segment.toggled.connect(self._on_segment_toggled)
        seg_header.addWidget(self._chk_segment)

        self._lbl_segment_range = QLabel("")
        self._lbl_segment_range.setObjectName("filePath")
        seg_header.addWidget(self._lbl_segment_range)

        seg_header.addStretch()

        seg_header_widget = QWidget()
        seg_header_widget.setLayout(seg_header)
        grid.addWidget(seg_header_widget, 4, 0, 1, 4)

        # Row 5: range slider
        self._range_slider = RangeSlider()
        self._range_slider.setEnabled(False)
        self._range_slider.set_range(0, 100)
        self._range_slider.range_changed.connect(self._on_range_changed)
        self._apply_slider_colors()
        grid.addWidget(self._range_slider, 5, 0, 1, 4)

        # Row 6: разделитель
        grid.setRowMinimumHeight(6, 10)

        # Row 7: папка сохранения
        save_lbl = QLabel("Сохранять в:")
        save_lbl.setObjectName("sectionLabel")
        grid.addWidget(save_lbl, 7, 0)

        self._lbl_save_dir = QLabel("рядом с исходным файлом")
        self._lbl_save_dir.setObjectName("filePath")
        grid.addWidget(self._lbl_save_dir, 7, 1)

        self._btn_save_dir = QPushButton("Изменить")
        self._btn_save_dir.setObjectName("fileBtn")
        self._btn_save_dir.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self._btn_save_dir.clicked.connect(self._on_select_save_dir)
        grid.addWidget(self._btn_save_dir, 7, 2)

        self._btn_reset_save_dir = QPushButton("Сбросить")
        self._btn_reset_save_dir.setObjectName("fileBtn")
        self._btn_reset_save_dir.setSizePolicy(
            QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed
        )
        self._btn_reset_save_dir.setVisible(False)
        self._btn_reset_save_dir.clicked.connect(self._on_reset_save_dir)
        grid.addWidget(self._btn_reset_save_dir, 7, 3)

        # Пропорции колонок: модель и язык растягиваются, кнопки — нет
        grid.setColumnStretch(0, 2)
        grid.setColumnStretch(1, 2)
        grid.setColumnStretch(2, 0)
        grid.setColumnStretch(3, 0)

        root.addWidget(settings_card)

        # --- Кнопки запуска / остановки ---
        btns_row = QHBoxLayout()

        self._btn_start = QPushButton("Транскрибировать")
        self._btn_start.setObjectName("primaryBtn")
        self._btn_start.setEnabled(False)
        self._btn_start.clicked.connect(self._on_start)
        btns_row.addWidget(self._btn_start)

        self._btn_stop = QPushButton("Остановить")
        self._btn_stop.setObjectName("dangerBtn")
        self._btn_stop.setVisible(False)
        self._btn_stop.clicked.connect(self._on_stop)
        btns_row.addWidget(self._btn_stop)

        root.addLayout(btns_row)

        # --- Прогресс ---
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 0)
        self._progress_bar.setVisible(False)
        self._progress_bar.setTextVisible(False)
        root.addWidget(self._progress_bar)

        # --- Лог ---
        self._log = QTextEdit()
        self._log.setObjectName("logView")
        self._log.setReadOnly(True)
        self._log.setFont(QFont("SF Mono, Menlo, Consolas, monospace", 11))
        root.addWidget(self._log, stretch=1)

        # --- Карточка результата ---
        self._success_card = QFrame()
        self._success_card.setObjectName("successCard")
        self._success_card.setVisible(False)
        success_layout = QHBoxLayout(self._success_card)
        success_layout.setContentsMargins(12, 8, 12, 8)

        self._lbl_success = QLabel("")
        self._lbl_success.setObjectName("successText")
        success_layout.addWidget(self._lbl_success, stretch=1)

        self._btn_open = QPushButton("Открыть файл")
        self._btn_open.setObjectName("secondaryBtn")
        self._btn_open.clicked.connect(self._on_open_result)
        success_layout.addWidget(self._btn_open)

        root.addWidget(self._success_card)

    # --- Комбобокс моделей ---

    def _refresh_model_combo(self) -> None:
        """Обновляет список моделей — только скачанные."""
        prev = self._combo_model.currentData()
        self._combo_model.clear()

        cached = get_cached_models()
        if not cached:
            self._combo_model.addItem("Нет моделей — скачайте в настройках", "")
            if hasattr(self, "_btn_start"):
                self._btn_start.setEnabled(False)
            return

        for name, desc, _ in cached:
            self._combo_model.addItem(desc, name)

        # Восстановить предыдущий выбор
        for i in range(self._combo_model.count()):
            if self._combo_model.itemData(i) == prev:
                self._combo_model.setCurrentIndex(i)
                return

        # Или выбрать default
        for i in range(self._combo_model.count()):
            if self._combo_model.itemData(i) == DEFAULT_MODEL:
                self._combo_model.setCurrentIndex(i)
                return

    # --- Публичные ---

    def set_file(self, path: str) -> None:
        """Устанавливает выбранный файл."""
        self._file_path = path
        self._lbl_file_name.setText(os.path.basename(path))
        self._lbl_file_path.setText(os.path.dirname(path))
        self._btn_start.setEnabled(True)
        self._success_card.setVisible(False)
        self._log.clear()

        # Определяем длительность для слайдера
        duration = get_media_duration(path)
        if duration and duration > 0:
            self._range_slider.set_range(0, int(duration))
        else:
            self._range_slider.set_range(0, 100)

    # --- Обработчики ---

    def _on_select_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Выберите медиафайл", "", FILE_FILTER)
        if path:
            self.set_file(path)

    def _on_manage_models(self) -> None:
        dialog = ModelManagerDialog(self)
        dialog.exec()
        self._refresh_model_combo()

    def _on_segment_toggled(self, checked: bool) -> None:
        self._range_slider.setEnabled(checked)
        if not checked:
            self._lbl_segment_range.setText("")
        elif self._file_path:
            self._on_range_changed(self._range_slider.low(), self._range_slider.high())

    def _on_range_changed(self, low: int, high: int) -> None:
        self._lbl_segment_range.setText(
            f"{_format_time_hms(low)} \u2014 {_format_time_hms(high)}"
        )

    def _on_select_save_dir(self) -> None:
        directory = QFileDialog.getExistingDirectory(self, "Выберите папку для сохранения")
        if directory:
            self._save_dir = directory
            self._lbl_save_dir.setText(directory)
            self._btn_reset_save_dir.setVisible(True)

    def _on_reset_save_dir(self) -> None:
        self._save_dir = None
        self._lbl_save_dir.setText("рядом с исходным файлом")
        self._btn_reset_save_dir.setVisible(False)

    def _on_start(self) -> None:
        if not self._file_path:
            return

        model_name = self._combo_model.currentData()
        if not model_name:
            QMessageBox.warning(
                self,
                "Нет модели",
                "Сначала скачайте модель через 'Управление моделями'.",
            )
            return

        # Отрезок
        start_sec: float | None = None
        end_sec: float | None = None

        if self._chk_segment.isChecked():
            start_sec = float(self._range_slider.low())
            end_sec = float(self._range_slider.high())
            if start_sec >= end_sec:
                QMessageBox.warning(
                    self,
                    "Неверный отрезок",
                    "Время начала должно быть меньше времени конца.",
                )
                return

        self._set_running(True)
        self._log.clear()
        self._success_card.setVisible(False)
        self._output_path = None

        language = self._combo_lang.currentData()

        self._downloader = ModelDownloader(model_name)
        self._downloader.progress.connect(self._append_log)
        self._downloader.finished_ok.connect(
            lambda: self._start_transcription(model_name, language, start_sec, end_sec)
        )
        self._downloader.error.connect(self._on_error)
        self._downloader.start()

    def _start_transcription(
        self,
        model_name: str,
        language: str,
        start_sec: float | None,
        end_sec: float | None,
    ) -> None:
        assert self._file_path is not None
        self._worker = TranscribeWorker(
            self._file_path,
            model_name,
            language,
            save_dir=self._save_dir,
            start_sec=start_sec,
            end_sec=end_sec,
        )
        self._worker.progress.connect(self._append_log)
        self._worker.segment_ready.connect(self._append_log)
        self._worker.finished_ok.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.finished.connect(self._on_worker_done)
        self._worker.start()

    def _on_stop(self) -> None:
        if self._worker and self._worker.isRunning():
            self._worker.cancel()
            self._append_log("\nОстановка...")
            self._btn_stop.setEnabled(False)
        if self._downloader and self._downloader.isRunning():
            self._downloader.terminate()
            self._append_log("\nОстановлено.")
            self._set_running(False)

    def _on_worker_done(self) -> None:
        """Вызывается когда QThread завершился (в т.ч. после cancel)."""
        if self._worker and self._worker._cancelled:
            self._set_running(False)
            self._append_log("\nОстановлено.")

    def _on_finished(self, output_path: str) -> None:
        self._output_path = output_path
        self._set_running(False)
        self._append_log("\nГотово! Результат сохранён.")
        self._lbl_success.setText(f"Сохранено: {os.path.basename(output_path)}")
        self._success_card.setVisible(True)

    def _on_error(self, message: str) -> None:
        self._set_running(False)
        self._append_log(f"\nОшибка: {message}")
        QMessageBox.critical(self, "Ошибка", message)

    def _on_open_result(self) -> None:
        if not self._output_path or not os.path.exists(self._output_path):
            return
        if sys.platform == "darwin":
            subprocess.Popen(["open", self._output_path])
        elif sys.platform == "win32":
            os.startfile(self._output_path)  # type: ignore[attr-defined]
        else:
            subprocess.Popen(["xdg-open", self._output_path])

    # --- Утилиты ---

    def _append_log(self, text: str) -> None:
        self._log.append(text)
        scrollbar = self._log.verticalScrollBar()
        if scrollbar:
            scrollbar.setValue(scrollbar.maximum())

    def _apply_slider_colors(self) -> None:
        dark = is_dark_theme()
        if dark:
            self._range_slider.set_colors("#3A3A3A", "#0A84FF", "#FFFFFF", "#98989D")
        else:
            self._range_slider.set_colors("#D2D2D7", "#007AFF", "#FFFFFF", "#86868B")

    def _set_running(self, running: bool) -> None:
        self._btn_start.setVisible(not running)
        self._btn_stop.setVisible(running)
        self._btn_stop.setEnabled(running)
        self._btn_file.setEnabled(not running)
        self._combo_model.setEnabled(not running)
        self._combo_lang.setEnabled(not running)
        self._btn_save_dir.setEnabled(not running)
        self._chk_segment.setEnabled(not running)
        self._progress_bar.setVisible(running)


def run_app() -> None:
    """Запуск приложения."""
    instance = QApplication.instance()
    app = instance if isinstance(instance, QApplication) else QApplication(sys.argv)

    app.setApplicationName(APP_NAME)
    app.setStyleSheet(get_stylesheet())

    window = MainWindow()
    window.show()

    sys.exit(app.exec())
