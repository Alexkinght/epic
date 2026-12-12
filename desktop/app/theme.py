"""皮肤主题：4 套高对比度配色 + 运行时切换 + 本地记忆。"""

from __future__ import annotations

import json
from pathlib import Path

from . import store

SKINS: dict[str, dict[str, str]] = {
    "abyss": {
        "bg": "#080c12",
        "surface": "#0f1520",
        "surface2": "#141c28",
        "surface3": "#1c2634",
        "border": "#263241",
        "border_soft": "#182230",
        "text": "#e6eef8",
        "text_dim": "#94a6ba",
        "text_mute": "#64768a",
        "accent": "#38bdf8",
        "accent_hover": "#6fd0ff",
        "accent_press": "#0ea5e9",
        "accent_soft": "#0c2a3d",
        "accent_dark": "#0369a1",
        "on_accent": "#04131c",
        "success": "#34d399",
        "warning": "#fbbf24",
        "danger": "#f87171",
        "badge_ok_bg": "#0f2e24",
        "badge_ok_fg": "#34d399",
        "badge_warn_bg": "#33260d",
        "badge_warn_fg": "#fbbf24",
        "row_even": "#0d131c",
        "row_odd": "#101722",
        "row_hover": "#172334",
        "hero_top": "#0b1a2e",
        "hero_bottom": "#080c12",
        "hero_title": "#f0f7ff",
        "btn_top": "#38bdf8",
        "btn_bottom": "#0284c7",
        "btn_press_top": "#0ea5e9",
        "btn_press_bottom": "#0369a1",
        "cover_ph": "#16202e",
        "nav_bg": "#0b1018",
        "nav_active": "#132338",
    },
    "amethyst": {
        "bg": "#0c0a14",
        "surface": "#141122",
        "surface2": "#1b172e",
        "surface3": "#241f3d",
        "border": "#322b52",
        "border_soft": "#201b36",
        "text": "#f0ecfa",
        "text_dim": "#a39bbf",
        "text_mute": "#716891",
        "accent": "#a78bfa",
        "accent_hover": "#c4b5fd",
        "accent_press": "#8b5cf6",
        "accent_soft": "#251c45",
        "accent_dark": "#5b21b6",
        "on_accent": "#130926",
        "success": "#34d399",
        "warning": "#fbbf24",
        "danger": "#fb7185",
        "badge_ok_bg": "#112e26",
        "badge_ok_fg": "#34d399",
        "badge_warn_bg": "#36270e",
        "badge_warn_fg": "#fbbf24",
        "row_even": "#110e1d",
        "row_odd": "#161226",
        "row_hover": "#211b38",
        "hero_top": "#1d1538",
        "hero_bottom": "#0c0a14",
        "hero_title": "#f7f4ff",
        "btn_top": "#a78bfa",
        "btn_bottom": "#7c3aed",
        "btn_press_top": "#8b5cf6",
        "btn_press_bottom": "#6d28d9",
        "cover_ph": "#1d1833",
        "nav_bg": "#100d1c",
        "nav_active": "#241d42",
    },
    "obsidian": {
        "bg": "#101014",
        "surface": "#18181c",
        "surface2": "#202026",
        "surface3": "#2a2a32",
        "border": "#34343e",
        "border_soft": "#24242b",
        "text": "#f3f4f6",
        "text_dim": "#a1a1aa",
        "text_mute": "#71717a",
        "accent": "#26bbff",
        "accent_hover": "#59cdff",
        "accent_press": "#009ee6",
        "accent_soft": "#102b3a",
        "accent_dark": "#006999",
        "on_accent": "#051218",
        "success": "#22c55e",
        "warning": "#f59e0b",
        "danger": "#ef4444",
        "badge_ok_bg": "#0f2c1b",
        "badge_ok_fg": "#4ade80",
        "badge_warn_bg": "#332309",
        "badge_warn_fg": "#fbbf24",
        "row_even": "#141418",
        "row_odd": "#19191f",
        "row_hover": "#25252e",
        "hero_top": "#1c1c24",
        "hero_bottom": "#101014",
        "hero_title": "#ffffff",
        "btn_top": "#26bbff",
        "btn_bottom": "#0074e4",
        "btn_press_top": "#009ee6",
        "btn_press_bottom": "#005bb5",
        "cover_ph": "#222229",
        "nav_bg": "#141418",
        "nav_active": "#1e2a36",
    },
    "daylight": {
        "bg": "#f4f6f9",
        "surface": "#ffffff",
        "surface2": "#eef2f6",
        "surface3": "#e2e8f0",
        "border": "#cbd5e1",
        "border_soft": "#e2e8f0",
        "text": "#0f172a",
        "text_dim": "#475569",
        "text_mute": "#64748b",
        "accent": "#0284c7",
        "accent_hover": "#0369a1",
        "accent_press": "#075985",
        "accent_soft": "#e0f2fe",
        "accent_dark": "#0369a1",
        "on_accent": "#ffffff",
        "success": "#059669",
        "warning": "#d97706",
        "danger": "#dc2626",
        "badge_ok_bg": "#d1fae5",
        "badge_ok_fg": "#065f46",
        "badge_warn_bg": "#fef3c7",
        "badge_warn_fg": "#92400e",
        "row_even": "#ffffff",
        "row_odd": "#f8fafc",
        "row_hover": "#e0f2fe",
        "hero_top": "#e0f2fe",
        "hero_bottom": "#f4f6f9",
        "hero_title": "#0f172a",
        "btn_top": "#0ea5e9",
        "btn_bottom": "#0284c7",
        "btn_press_top": "#0284c7",
        "btn_press_bottom": "#0369a1",
        "cover_ph": "#e2e8f0",
        "nav_bg": "#ffffff",
        "nav_active": "#e0f2fe",
    },
}

ORDER: list[str] = ["abyss", "amethyst", "obsidian", "daylight"]
LABELS: dict[str, str] = {
    "abyss": "深海蓝",
    "amethyst": "暗夜紫",
    "obsidian": "极曜黑",
    "daylight": "极简浅",
}
DEFAULT = "abyss"
_SETTINGS_NAME = "settings.json"


def _settings_path() -> Path:
    return store.DATA_DIR / _SETTINGS_NAME


def load_skin() -> str:
    try:
        data = json.loads(_settings_path().read_text(encoding="utf-8"))
        name = data.get("skin")
        if name in SKINS:
            return name
    except (OSError, ValueError, AttributeError):
        pass
    return DEFAULT


def save_skin(name: str) -> None:
    if name not in SKINS:
        return
    try:
        p = _settings_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        existing = {}
        if p.exists():
            try:
                existing = json.loads(p.read_text(encoding="utf-8"))
            except Exception:
                existing = {}
        existing["skin"] = name
        p.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


ACTIVE: str = load_skin()
C: dict[str, str] = dict(SKINS[ACTIVE])


def set_skin(name: str) -> None:
    global ACTIVE, C
    if name not in SKINS:
        return
    ACTIVE = name
    C = dict(SKINS[name])
    save_skin(name)


def tokens() -> dict[str, str]:
    """返回大写常量表：bg -> BG。"""
    return {k.upper(): v for k, v in C.items()}
