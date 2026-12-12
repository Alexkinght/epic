"""视觉素材生成：渐变标题带、渐变按钮、圆角卡片与图标缩放。"""

from __future__ import annotations

import io
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

from . import theme

_photo_cache: dict[int, object] = {}


def _rgba(color: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def _to_photo(data: bytes):
    import tkinter as tk

    key = hash(data)
    if key not in _photo_cache:
        _photo_cache[key] = tk.PhotoImage(data=data)
    return _photo_cache[key]


def clear_photo_cache() -> None:
    _photo_cache.clear()


def _png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@lru_cache(maxsize=64)
def gradient(width: int, height: int, top: str, bottom: str, radius: int = 0) -> bytes:
    """生成竖向渐变 PNG 字节。radius>0 时带圆角透明边。"""
    w = max(2, int(width))
    h = max(2, int(height))

    def rgb(c: str) -> tuple[int, int, int]:
        c = c.lstrip("#")
        return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))

    r1, g1, b1 = rgb(top)
    r2, g2, b2 = rgb(bottom)
    img = Image.new("RGB", (w, h))
    draw = ImageDraw.Draw(img)
    denom = max(1, h - 1)
    for y in range(h):
        t = y / denom
        col = (
            int(r1 + (r2 - r1) * t),
            int(g1 + (g2 - g1) * t),
            int(b1 + (b2 - b1) * t),
        )
        draw.line([(0, y), (w, y)], fill=col)

    if radius > 0:
        img = img.convert("RGBA")
        mask = Image.new("L", (w * 2, h * 2), 0)
        mdraw = ImageDraw.Draw(mask)
        mdraw.rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=radius * 2, fill=255)
        mask = mask.resize((w, h), Image.LANCZOS)
        img.putalpha(mask)
    return _png(img)


def header_image(width: int, height: int = 68) -> bytes:
    """顶部标题带渐变 + 底部主色细高光。"""
    w = max(10, int(width))
    h = max(10, int(height))
    base = gradient(w, h, theme.C["hero_top"], theme.C["hero_bottom"], 0)
    img = Image.open(io.BytesIO(base)).convert("RGBA")
    draw = ImageDraw.Draw(img)
    draw.line([(0, h - 1), (w, h - 1)], fill=_rgba(theme.C["accent"], 120), width=1)
    return _png(img)


def button_image(width: int, height: int, pressed: bool = False) -> bytes:
    """主按钮渐变 + 圆角 + 1px 亮边。"""
    w = max(10, int(width))
    h = max(10, int(height))
    top = theme.C["btn_press_top"] if pressed else theme.C["btn_top"]
    bot = theme.C["btn_press_bottom"] if pressed else theme.C["btn_bottom"]
    r = min(10, h // 3)
    base = gradient(w, h, top, bot, radius=r)
    img = Image.open(io.BytesIO(base)).convert("RGBA")
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [0, 0, w - 1, h - 1],
        radius=r,
        outline=_rgba(theme.C["accent_hover"], 150),
        width=1,
    )
    return _png(img)


def round_button_image(width: int, height: int, color: str, border: str) -> bytes:
    """次级 / 危险按钮的圆角纯色贴图。"""
    w = max(10, int(width))
    h = max(10, int(height))
    r = min(10, h // 3)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [0, 0, w - 1, h - 1],
        radius=r,
        fill=_rgba(color, 255),
        outline=_rgba(border, 255),
        width=1,
    )
    return _png(img)


def photo(data: bytes):
    return _to_photo(data)


def icon_photo(size: int = 34) -> bytes | None:
    """从 assets/icon.png 缩放出小图标字节。"""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    p = base / "assets" / "icon.png"
    if not p.exists():
        return None
    try:
        im = Image.open(p).convert("RGBA")
        im.thumbnail((size, size), Image.LANCZOS)
        return _png(im)
    except Exception:
        return None
