# -*- coding: utf-8 -*-
"""Generate synthetic, de-identified playlist screenshots for tests."""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

from PIL import Image, ImageDraw, ImageFont

FONTS_DIR = Path(r"C:\Windows\Fonts")
COVER_COLORS = [
    (36, 57, 112), (156, 66, 82), (44, 125, 129), (107, 77, 160),
    (206, 124, 58), (63, 116, 185), (141, 86, 63), (94, 132, 72),
]


def _font_for(text: str, size: int) -> ImageFont.FreeTypeFont:
    if any("\u3040" <= ch <= "\u30ff" or "\u31f0" <= ch <= "\u31ff" for ch in text):
        name = "YuGothM.ttc"
    elif any("\u4e00" <= ch <= "\u9fff" for ch in text):
        name = "msyh.ttc"
    else:
        name = "arial.ttf"
    return ImageFont.truetype(str(FONTS_DIR / name), size)


def make_list_image(
    path: Path | str,
    rows: Sequence[tuple[str, str]],
    *,
    width: int = 1080,
    pitch: int = 174,
    top: int = 40,
    title_size: int = 38,
    artist_size: int = 28,
    include_header: bool = False,
) -> Path:
    """Draw a simple QQ-music-like light list with a cover column, title line and gray artist line."""
    path = Path(path)
    height = top + pitch * len(rows) + 20
    img = Image.new("RGB", (width, height), "white")
    d = ImageDraw.Draw(img)
    x_cover = 44
    cover = 135
    x_text = 216
    if include_header:
        d.text((x_text, 4), "播放全部 %d" % len(rows), fill=(0, 0, 0), font=_font_for("播放全部", 34))
        top = 80
        height = top + pitch * len(rows) + 20
        img = Image.new("RGB", (width, height), "white")
        d = ImageDraw.Draw(img)
        d.text((x_text, 4), "播放全部 %d" % len(rows), fill=(0, 0, 0), font=_font_for("播放全部", 34))
    for i, (title, artist) in enumerate(rows):
        y = top + i * pitch
        color = COVER_COLORS[i % len(COVER_COLORS)]
        d.rounded_rectangle((x_cover, y, x_cover + cover, y + cover), radius=20, fill=color)
        # simple album-art-like shape (not text), keeps cover region visually like a cover
        d.ellipse((x_cover + 35, y + 35, x_cover + 100, y + 100), fill=tuple(min(255, c + 45) for c in color))
        d.text((x_text, y + 18), title, fill=(0, 0, 0), font=_font_for(title, title_size))
        if artist:
            d.text((x_text, y + 80), artist, fill=(128, 128, 128), font=_font_for(artist, artist_size))
    img.save(path, format="PNG")
    return path
