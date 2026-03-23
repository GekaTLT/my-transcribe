"""Двойной слайдер для выбора отрезка видео."""

from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QSizePolicy, QWidget


class RangeSlider(QWidget):
    """Слайдер с двумя ручками для выбора диапазона."""

    range_changed = Signal(int, int)

    HANDLE_W = 14
    HANDLE_H = 22
    TRACK_H = 6
    LABEL_H = 18
    PADDING_TOP = LABEL_H + 4

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._min_val = 0
        self._max_val = 100
        self._low = 0
        self._high = 100
        self._dragging: str | None = None  # "low" | "high" | None

        self.setMinimumHeight(self.PADDING_TOP + self.HANDLE_H + 4)
        self.setMinimumWidth(200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)

        # Цвета (будут обновлены из стиля)
        self._color_track = QColor("#3A3A3A")
        self._color_range = QColor("#0A84FF")
        self._color_handle = QColor("#FFFFFF")
        self._color_label = QColor("#98989D")

    # --- Публичные ---

    def set_range(self, min_val: int, max_val: int) -> None:
        """Устанавливает диапазон слайдера (например, 0..длительность в секундах)."""
        self._min_val = min_val
        self._max_val = max(min_val + 1, max_val)
        self._low = min_val
        self._high = self._max_val
        self.update()
        self.range_changed.emit(self._low, self._high)

    def set_values(self, low: int, high: int) -> None:
        """Устанавливает текущие значения ручек."""
        self._low = max(self._min_val, min(low, self._max_val))
        self._high = max(self._low, min(high, self._max_val))
        self.update()
        self.range_changed.emit(self._low, self._high)

    def low(self) -> int:
        return self._low

    def high(self) -> int:
        return self._high

    def set_colors(
        self,
        track: str,
        active_range: str,
        handle: str,
        label: str,
    ) -> None:
        """Обновляет цвета слайдера."""
        self._color_track = QColor(track)
        self._color_range = QColor(active_range)
        self._color_handle = QColor(handle)
        self._color_label = QColor(label)
        self.update()

    # --- Внутренние ---

    def _val_to_x(self, val: int) -> int:
        """Переводит значение в координату X."""
        usable = self.width() - self.HANDLE_W
        if self._max_val == self._min_val:
            return self.HANDLE_W // 2
        ratio = (val - self._min_val) / (self._max_val - self._min_val)
        return int(self.HANDLE_W // 2 + ratio * usable)

    def _x_to_val(self, x: int) -> int:
        """Переводит координату X в значение."""
        usable = self.width() - self.HANDLE_W
        if usable <= 0:
            return self._min_val
        ratio = (x - self.HANDLE_W // 2) / usable
        ratio = max(0.0, min(1.0, ratio))
        return int(self._min_val + ratio * (self._max_val - self._min_val))

    def _handle_rect(self, val: int) -> QRect:
        cx = self._val_to_x(val)
        top = self.PADDING_TOP
        return QRect(
            cx - self.HANDLE_W // 2,
            top,
            self.HANDLE_W,
            self.HANDLE_H,
        )

    @staticmethod
    def _format_time(seconds: int) -> str:
        h = seconds // 3600
        m = (seconds % 3600) // 60
        s = seconds % 60
        if h > 0:
            return f"{h}:{m:02d}:{s:02d}"
        return f"{m}:{s:02d}"

    # --- События ---

    def paintEvent(self, event: QPaintEvent) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        track_y = self.PADDING_TOP + self.HANDLE_H // 2 - self.TRACK_H // 2
        low_x = self._val_to_x(self._low)
        high_x = self._val_to_x(self._high)

        # Фон трека
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._color_track)
        p.drawRoundedRect(
            self.HANDLE_W // 2,
            track_y,
            self.width() - self.HANDLE_W,
            self.TRACK_H,
            3, 3,
        )

        # Активный диапазон
        p.setBrush(self._color_range)
        p.drawRoundedRect(low_x, track_y, max(1, high_x - low_x), self.TRACK_H, 3, 3)

        # Ручки
        for val in (self._low, self._high):
            rect = self._handle_rect(val)
            p.setBrush(self._color_handle)
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRoundedRect(rect, 4, 4)

        # Подсказки времени
        font = p.font()
        font.setPointSize(10)
        p.setFont(font)
        p.setPen(self._color_label)

        low_text = self._format_time(self._low)
        high_text = self._format_time(self._high)

        low_tw = p.fontMetrics().horizontalAdvance(low_text)
        high_tw = p.fontMetrics().horizontalAdvance(high_text)

        low_lx = max(0, low_x - low_tw // 2)
        high_lx = min(self.width() - high_tw, high_x - high_tw // 2)

        # Не допускаем наезд меток друг на друга
        if low_lx + low_tw + 8 > high_lx:
            mid = (low_lx + low_tw + high_lx) // 2
            low_lx = mid - low_tw - 4
            high_lx = mid + 4
            low_lx = max(0, low_lx)
            high_lx = min(self.width() - high_tw, high_lx)

        p.drawText(low_lx, self.LABEL_H - 2, low_text)
        p.drawText(high_lx, self.LABEL_H - 2, high_text)

        p.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        pos = event.position()
        x = int(pos.x())

        low_rect = self._handle_rect(self._low).adjusted(-4, -4, 4, 4)
        high_rect = self._handle_rect(self._high).adjusted(-4, -4, 4, 4)

        if high_rect.contains(int(pos.x()), int(pos.y())):
            self._dragging = "high"
        elif low_rect.contains(int(pos.x()), int(pos.y())):
            self._dragging = "low"
        else:
            # Клик на трек: двигаем ближайшую ручку
            val = self._x_to_val(x)
            if abs(val - self._low) < abs(val - self._high):
                self._dragging = "low"
                self._low = val
            else:
                self._dragging = "high"
                self._high = val
            self.update()
            self.range_changed.emit(self._low, self._high)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._dragging is None:
            return
        val = self._x_to_val(int(event.position().x()))

        if self._dragging == "low":
            self._low = max(self._min_val, min(val, self._high))
        elif self._dragging == "high":
            self._high = min(self._max_val, max(val, self._low))

        self.update()
        self.range_changed.emit(self._low, self._high)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._dragging = None
