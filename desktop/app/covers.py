"""封面与预览图缓存：下载到本地 covers/，避免重复请求。"""

from __future__ import annotations

import hashlib
import io
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

from . import store

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
THUMB_SIZE = (420, 560)
WIDE_SIZE = (640, 360)


def cover_dir() -> Path:
    d = store.DATA_DIR / "covers"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _key(url: str) -> str:
    return hashlib.sha1(url.encode("utf-8")).hexdigest()


def cached_path(url: str) -> Path:
    return cover_dir() / f"{_key(url)}.img"


def ensure_cover(url: str, wide: bool = False, timeout: int = 12) -> Path | None:
    """确保图片已在本地缓存，返回路径；失败返回 None。"""
    if not url:
        return None
    p = cached_path(url)
    try:
        if p.exists() and p.stat().st_size > 0:
            return p
    except OSError:
        pass

    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
        im = Image.open(io.BytesIO(raw)).convert("RGB")
        im.thumbnail(WIDE_SIZE if wide else THUMB_SIZE, Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=88)
        p.write_bytes(buf.getvalue())
        return p
    except Exception:
        return None


def _rounded(im: Image.Image, radius: int) -> Image.Image:
    if radius <= 0:
        return im.convert("RGBA")
    w, h = im.size
    r = max(1, min(radius, min(w, h) // 2))
    mask = Image.new("L", (w * 2, h * 2), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=r * 2, fill=255)
    mask = mask.resize((w, h), Image.LANCZOS)
    out = im.convert("RGBA")
    out.putalpha(mask)
    return out


def thumbnail(
    url: str,
    size: tuple[int, int],
    wide: bool = False,
    radius: int = 8,
    crop_fit: bool = True,
) -> bytes | None:
    """取封面并按尺寸缩放（默认等比裁切填满），返回带圆角的 PNG 字节。"""
    p = ensure_cover(url, wide=wide)
    if p is None:
        return None
    try:
        im = Image.open(p).convert("RGB")
        if crop_fit:
            im = ImageOps.fit(im, size, method=Image.LANCZOS)
        else:
            im.thumbnail(size, Image.LANCZOS)
        im = _rounded(im, radius)
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None


def cache_size_mb() -> float:
    total = sum(f.stat().st_size for f in cover_dir().glob("*.img") if f.is_file())
    return round(total / (1024 * 1024), 2)


def clear_cache() -> int:
    count = 0
    for f in cover_dir().glob("*.img"):
        try:
            f.unlink()
            count += 1
        except OSError:
            pass
    return count
