"""Генерация иконки приложения MyTranscribe.

Создаёт icon_1024.png, icon.icns (macOS), icon.ico (Windows).

Требует: pip install Pillow
"""

from __future__ import annotations

import math
import struct
import subprocess
import sys
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Установите Pillow: pip install Pillow")
    sys.exit(1)


BUILD_DIR = Path(__file__).parent


def create_icon(size: int = 1024) -> Image.Image:
    """Создаёт иконку: скруглённый квадрат с микрофоном."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Фон: градиент от синего к фиолетовому
    for y in range(size):
        t = y / size
        r = int(10 + t * 40)
        g = int(100 + t * 30)
        b = int(255 - t * 50)
        draw.line([(0, y), (size, y)], fill=(r, g, b, 255))

    # Маска скруглённых углов
    radius = size // 5
    mask = Image.new("L", (size, size), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle(
        [0, 0, size - 1, size - 1], radius=radius, fill=255
    )
    img.putalpha(mask)

    # Микрофон (белый)
    cx, cy = size // 2, size // 2 - size // 20
    mic_w = size // 5
    mic_h = size // 3
    mic_r = mic_w // 2

    # Тело микрофона (капсюль)
    draw.rounded_rectangle(
        [cx - mic_r, cy - mic_h // 2, cx + mic_r, cy + mic_h // 2],
        radius=mic_r,
        fill=(255, 255, 255, 240),
    )

    # Дуга вокруг микрофона
    arc_pad = size // 12
    arc_top = cy - mic_h // 2 - arc_pad // 3
    arc_bottom = cy + mic_h // 2 + arc_pad // 3
    arc_left = cx - mic_r - arc_pad
    arc_right = cx + mic_r + arc_pad
    line_w = max(size // 50, 3)

    draw.arc(
        [arc_left, arc_top, arc_right, arc_bottom],
        start=0,
        end=180,
        fill=(255, 255, 255, 200),
        width=line_w,
    )

    # Ножка микрофона
    stem_top = cy + mic_h // 2 + arc_pad // 3
    stem_bottom = stem_top + size // 8
    draw.line(
        [(cx, stem_top), (cx, stem_bottom)],
        fill=(255, 255, 255, 200),
        width=line_w,
    )

    # Подставка
    base_w = size // 6
    draw.line(
        [(cx - base_w // 2, stem_bottom), (cx + base_w // 2, stem_bottom)],
        fill=(255, 255, 255, 200),
        width=line_w,
    )

    # Звуковые волны справа
    wave_cx = cx + mic_r + arc_pad + size // 10
    wave_cy = cy
    for i, r_mult in enumerate([0.6, 1.0, 1.4]):
        wave_r = int(size // 8 * r_mult)
        alpha = 200 - i * 50
        draw.arc(
            [wave_cx - wave_r, wave_cy - wave_r, wave_cx + wave_r, wave_cy + wave_r],
            start=-40,
            end=40,
            fill=(255, 255, 255, alpha),
            width=line_w,
        )

    return img


def save_png(img: Image.Image, path: Path) -> None:
    img.save(path, "PNG")
    print(f"Сохранено: {path}")


def create_ico(img: Image.Image, path: Path) -> None:
    """Создаёт .ico с несколькими размерами."""
    sizes = [16, 32, 48, 64, 128, 256]
    images = []
    for s in sizes:
        resized = img.resize((s, s), Image.Resampling.LANCZOS)
        images.append(resized)
    images[0].save(path, format="ICO", sizes=[(s, s) for s in sizes], append_images=images[1:])
    print(f"Сохранено: {path}")


def create_icns(png_path: Path, icns_path: Path) -> None:
    """Создаёт .icns из .png (только macOS)."""
    if sys.platform != "darwin":
        print("Пропуск .icns — не macOS")
        return

    iconset = png_path.parent / "icon.iconset"
    iconset.mkdir(exist_ok=True)

    sizes = [16, 32, 64, 128, 256, 512, 1024]
    for s in sizes:
        out = iconset / f"icon_{s}x{s}.png"
        subprocess.run(
            ["sips", "-z", str(s), str(s), str(png_path), "--out", str(out)],
            capture_output=True,
            check=True,
        )
        # @2x версии
        if s <= 512:
            out2x = iconset / f"icon_{s // 2}x{s // 2}@2x.png" if s >= 32 else None
            # Стандартные @2x пары

    # Переименования для iconutil
    pairs = [
        (16, "icon_16x16.png"),
        (32, "icon_16x16@2x.png"),
        (32, "icon_32x32.png"),
        (64, "icon_32x32@2x.png"),
        (128, "icon_128x128.png"),
        (256, "icon_128x128@2x.png"),
        (256, "icon_256x256.png"),
        (512, "icon_256x256@2x.png"),
        (512, "icon_512x512.png"),
        (1024, "icon_512x512@2x.png"),
    ]

    # Очистить и пересоздать
    for f in iconset.iterdir():
        f.unlink()

    img = Image.open(png_path)
    for s, name in pairs:
        resized = img.resize((s, s), Image.Resampling.LANCZOS)
        resized.save(iconset / name, "PNG")

    subprocess.run(
        ["iconutil", "-c", "icns", str(iconset), "-o", str(icns_path)],
        check=True,
    )

    # Очистка
    for f in iconset.iterdir():
        f.unlink()
    iconset.rmdir()

    print(f"Сохранено: {icns_path}")


if __name__ == "__main__":
    icon = create_icon(1024)

    png_path = BUILD_DIR / "icon_1024.png"
    save_png(icon, png_path)

    create_ico(icon, BUILD_DIR / "icon.ico")

    if sys.platform == "darwin":
        create_icns(png_path, BUILD_DIR / "icon.icns")
