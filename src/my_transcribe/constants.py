"""Константы приложения: модели, языки, форматы."""

from __future__ import annotations

WHISPER_MODELS: dict[str, str] = {
    "tiny": "Tiny (~75 МБ, быстрая, низкое качество)",
    "base": "Base (~140 МБ)",
    "small": "Small (~460 МБ)",
    "medium": "Medium (~1.5 ГБ, рекомендуемая)",
    "large": "Large (~3 ГБ, лучшее качество)",
}

DEFAULT_MODEL = "medium"

LANGUAGES: dict[str, str] = {
    "auto": "Автоопределение",
    "ru": "Русский",
    "en": "English",
    "de": "Deutsch",
    "fr": "Français",
    "es": "Español",
    "it": "Italiano",
    "pt": "Português",
    "zh": "中文",
    "ja": "日本語",
    "ko": "한국어",
}

DEFAULT_LANGUAGE = "ru"

VIDEO_FORMATS = (
    "*.mp4",
    "*.avi",
    "*.mkv",
    "*.mov",
    "*.webm",
    "*.mp3",
    "*.wav",
    "*.flac",
    "*.m4a",
    "*.ogg",
    "*.MP4",
    "*.AVI",
    "*.MKV",
    "*.MOV",
)

FILE_FILTER = "Медиа файлы ({})".format(" ".join(VIDEO_FORMATS))

APP_NAME = "MyTranscribe"
