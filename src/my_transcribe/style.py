"""Стили приложения: адаптация под системную тему (light/dark)."""

from __future__ import annotations

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication


def is_dark_theme() -> bool:
    """Определяет, используется ли тёмная тема системы."""
    app = QApplication.instance()
    if not isinstance(app, QApplication):
        return False
    palette = app.palette()
    bg = palette.color(QPalette.ColorRole.Window)
    return bg.lightnessF() < 0.5


def get_stylesheet() -> str:
    """Возвращает QSS-стили, адаптированные под текущую тему."""
    dark = is_dark_theme()

    if dark:
        accent = "#0A84FF"
        accent_hover = "#409CFF"
        accent_pressed = "#0071E3"
        surface = "#1E1E1E"
        surface_alt = "#2A2A2A"
        border = "#3A3A3A"
        text_primary = "#FFFFFF"
        text_secondary = "#98989D"
        text_on_accent = "#FFFFFF"
        drop_zone_bg = "#1A1A2E"
        drop_zone_border = "#0A84FF"
        log_bg = "#141414"
        success_bg = "#0D3320"
        success_border = "#30D158"
        success_text = "#30D158"
        danger = "#FF453A"
    else:
        accent = "#007AFF"
        accent_hover = "#0071E3"
        accent_pressed = "#0060C0"
        surface = "#FFFFFF"
        surface_alt = "#F5F5F7"
        border = "#D2D2D7"
        text_primary = "#1D1D1F"
        text_secondary = "#86868B"
        text_on_accent = "#FFFFFF"
        drop_zone_bg = "#F0F4FF"
        drop_zone_border = "#007AFF"
        log_bg = "#FAFAFA"
        success_bg = "#E8F8EE"
        success_border = "#34C759"
        success_text = "#248A3D"
        danger = "#FF3B30"

    return f"""
    /* === Глобальные === */
    QMainWindow {{
        background-color: {surface};
    }}

    QWidget#centralWidget {{
        background-color: {surface};
    }}

    /* === Карточки (группы) === */
    QFrame#card {{
        background-color: {surface_alt};
        border: 1px solid {border};
        border-radius: 12px;
        padding: 4px;
    }}

    /* === Метки === */
    QLabel {{
        color: {text_primary};
        font-size: 13px;
    }}

    QLabel#title {{
        font-size: 22px;
        font-weight: 700;
        color: {text_primary};
        padding: 0;
    }}

    QLabel#subtitle {{
        font-size: 13px;
        color: {text_secondary};
        padding: 0;
    }}

    QLabel#sectionLabel {{
        font-size: 12px;
        font-weight: 600;
        color: {text_secondary};
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }}

    QLabel#fileName {{
        font-size: 14px;
        font-weight: 500;
        color: {text_primary};
    }}

    QLabel#filePath {{
        font-size: 11px;
        color: {text_secondary};
    }}

    /* === Drop zone === */
    QFrame#dropZone {{
        background-color: {drop_zone_bg};
        border: 2px dashed {drop_zone_border};
        border-radius: 12px;
        min-height: 90px;
    }}

    QFrame#dropZone:hover {{
        border-style: solid;
        border-width: 2px;
    }}

    QLabel#dropIcon {{
        font-size: 28px;
        color: {accent};
    }}

    QLabel#dropText {{
        font-size: 13px;
        color: {text_secondary};
    }}

    /* === Кнопки === */
    QPushButton#primaryBtn {{
        background-color: {accent};
        color: {text_on_accent};
        border: none;
        border-radius: 8px;
        padding: 6px 20px;
        font-size: 13px;
        font-weight: 600;
        min-height: 32px;
    }}

    QPushButton#primaryBtn:hover {{
        background-color: {accent_hover};
    }}

    QPushButton#primaryBtn:pressed {{
        background-color: {accent_pressed};
    }}

    QPushButton#primaryBtn:disabled {{
        background-color: {border};
        color: {text_secondary};
    }}

    QPushButton#secondaryBtn {{
        background-color: {surface_alt};
        color: {accent};
        border: 1px solid {border};
        border-radius: 8px;
        padding: 6px 12px;
        font-size: 13px;
        font-weight: 500;
        min-height: 32px;
    }}

    QPushButton#secondaryBtn:hover {{
        background-color: {border};
    }}

    QPushButton#fileBtn {{
        background-color: {surface_alt};
        color: {text_primary};
        border: 1px solid {border};
        border-radius: 8px;
        padding: 6px 12px;
        font-size: 13px;
        font-weight: 500;
        min-height: 32px;
    }}

    QPushButton#fileBtn:hover {{
        background-color: {border};
    }}

    /* === Успешное завершение === */
    QFrame#successCard {{
        background-color: {success_bg};
        border: 1px solid {success_border};
        border-radius: 10px;
        padding: 12px 16px;
    }}

    QLabel#successText {{
        color: {success_text};
        font-size: 13px;
        font-weight: 500;
    }}

    /* === Комбобоксы === */
    QComboBox {{
        background-color: {surface_alt};
        color: {text_primary};
        border: 1px solid {border};
        border-radius: 8px;
        padding: 6px 12px;
        font-size: 13px;
        min-height: 32px;
        min-width: 160px;
    }}

    QComboBox:hover {{
        border-color: {accent};
    }}

    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}

    QComboBox QAbstractItemView {{
        background-color: {surface};
        color: {text_primary};
        border: 1px solid {border};
        border-radius: 8px;
        selection-background-color: {accent};
        selection-color: {text_on_accent};
        padding: 4px;
    }}

    /* === Лог === */
    QTextEdit#logView {{
        background-color: {log_bg};
        color: {text_primary};
        border: 1px solid {border};
        border-radius: 10px;
        padding: 12px;
        font-size: 12px;
        selection-background-color: {accent};
        selection-color: {text_on_accent};
    }}

    /* === Прогресс-бар === */
    QProgressBar {{
        background-color: {surface_alt};
        border: none;
        border-radius: 4px;
        min-height: 6px;
        max-height: 6px;
        text-align: center;
    }}

    QProgressBar::chunk {{
        background-color: {accent};
        border-radius: 4px;
    }}

    /* === Кнопка удаления === */
    QPushButton#dangerBtn {{
        background-color: transparent;
        color: {danger};
        border: 1px solid {danger};
        border-radius: 8px;
        padding: 6px 12px;
        font-size: 13px;
        font-weight: 500;
        min-height: 32px;
    }}

    QPushButton#dangerBtn:hover {{
        background-color: {danger};
        color: {text_on_accent};
    }}

    /* === Чекбокс === */
    QCheckBox {{
        color: {text_primary};
        font-size: 13px;
        spacing: 8px;
    }}

    QCheckBox::indicator {{
        width: 18px;
        height: 18px;
        border: 2px solid {border};
        border-radius: 4px;
        background-color: {surface};
    }}

    QCheckBox::indicator:checked {{
        background-color: {accent};
        border-color: {accent};
    }}

    /* === Поле ввода времени === */
    QLineEdit#timeInput {{
        background-color: {surface_alt};
        color: {text_primary};
        border: 1px solid {border};
        border-radius: 8px;
        padding: 6px 10px;
        font-size: 13px;
        font-family: "SF Mono", "Menlo", "Consolas", monospace;
        min-height: 32px;
    }}

    QLineEdit#timeInput:focus {{
        border-color: {accent};
    }}

    QLineEdit#timeInput:disabled {{
        color: {text_secondary};
        background-color: {surface};
    }}
    """
