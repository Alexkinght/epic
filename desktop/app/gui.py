"""Epic 免费游戏领取工具 v2.0 - 现代图形界面。

三大模块：
  1. 账号与领取：本周限免速览卡片 + 多账号管理 + 批量领取/预演 + 实时进度与日志
  2. 游戏库预览：实时搜索/排序/平台筛选 + 网格/列表双视图 + 单击查看游戏详情与简介
  3. 领取介绍与预览：历次领取记录、游戏详细介绍、封面与截图预览，一键打开 HTML/MD 报告
"""

from __future__ import annotations

import csv
import io
import os
import queue
import subprocess
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import __version__, applog, backup, claim, covers, library, preview, runner, store, theme, visual
from .store import AccountStore

# 主题色全局变量，切换皮肤时由 _reload_palette() 同步更新
BG = SURFACE = SURFACE2 = SURFACE3 = BORDER = BORDER_SOFT = ""
TEXT = TEXT_DIM = TEXT_MUTE = ACCENT = ACCENT_HOVER = ACCENT_PRESS = ""
ACCENT_SOFT = ACCENT_DARK = ON_ACCENT = SUCCESS = WARNING = DANGER = ""
BADGE_OK_BG = BADGE_OK_FG = BADGE_WARN_BG = BADGE_WARN_FG = ""
ROW_EVEN = ROW_ODD = ROW_HOVER = HERO_TOP = HERO_BOTTOM = HERO_TITLE = ""
COVER_PH = NAV_BG = NAV_ACTIVE = ""


def _reload_palette() -> None:
    globals().update(theme.tokens())


_reload_palette()

FONT_FAMILY = "Microsoft YaHei UI" if sys.platform.startswith("win") else ("PingFang SC" if sys.platform == "darwin" else "Noto Sans CJK SC")
FONT_CAPTION = (FONT_FAMILY, 9)
FONT_LOG = ("Consolas", 9)
FONT_BADGE = (FONT_FAMILY, 8, "bold")
FONT_BODY = (FONT_FAMILY, 10)
FONT_SUBTLE = (FONT_FAMILY, 10, "bold")
FONT_H2 = (FONT_FAMILY, 12, "bold")
FONT_H1 = (FONT_FAMILY, 16, "bold")
FONT_NAV = (FONT_FAMILY, 10, "bold")
FONT_CARD_LARGE = (FONT_FAMILY, 11, "bold")
FONT_BADGE_LARGE = (FONT_FAMILY, 9, "bold")

SP_XS, SP_SM, SP_MD, SP_LG = 4, 8, 12, 18


def _open_path_in_os(path: str | Path) -> None:
    p = str(Path(path).resolve())
    try:
        if sys.platform.startswith("win"):
            os.startfile(p)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", p])
        else:
            subprocess.Popen(["xdg-open", p])
    except Exception:
        webbrowser.open(Path(p).as_uri())


def setup_theme(root: tk.Tk) -> None:
    root.configure(bg=BG)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure(".", background=BG, foreground=TEXT, font=FONT_BODY)
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=SURFACE)
    style.configure("Surface2.TFrame", background=SURFACE2)
    style.configure("Nav.TFrame", background=NAV_BG)

    style.configure("TLabel", background=BG, foreground=TEXT, font=FONT_BODY)
    style.configure("Card.TLabel", background=SURFACE, foreground=TEXT, font=FONT_BODY)
    style.configure("CardDim.TLabel", background=SURFACE, foreground=TEXT_DIM, font=FONT_CAPTION)
    style.configure("CardH2.TLabel", background=SURFACE, foreground=TEXT, font=FONT_H2)
    style.configure("Caption.TLabel", background=BG, foreground=TEXT_DIM, font=FONT_CAPTION)
    style.configure("H2.TLabel", background=BG, foreground=TEXT, font=FONT_H2)

    style.configure("OkBadge.TLabel", background=BADGE_OK_BG, foreground=BADGE_OK_FG, font=FONT_BADGE, padding=(8, 3))
    style.configure("WarnBadge.TLabel", background=BADGE_WARN_BG, foreground=BADGE_WARN_FG, font=FONT_BADGE, padding=(8, 3))
    style.configure("AccentBadge.TLabel", background=ACCENT_SOFT, foreground=ACCENT, font=FONT_BADGE, padding=(8, 3))

    style.configure(
        "TButton",
        background=SURFACE2,
        foreground=TEXT,
        bordercolor=BORDER,
        lightcolor=SURFACE2,
        darkcolor=SURFACE2,
        padding=(10, 6),
        relief="flat",
        font=FONT_BODY,
    )
    style.map(
        "TButton",
        background=[("active", SURFACE3), ("disabled", SURFACE)],
        foreground=[("disabled", TEXT_MUTE)],
    )

    style.configure(
        "Ghost.TButton",
        background=BG,
        foreground=TEXT_DIM,
        borderwidth=0,
        padding=(8, 4),
        font=FONT_CAPTION,
    )
    style.map("Ghost.TButton", background=[("active", SURFACE2)], foreground=[("active", TEXT)])

    style.configure(
        "Segment.TButton",
        background=SURFACE2,
        foreground=TEXT_DIM,
        bordercolor=BORDER,
        padding=(9, 4),
        font=FONT_CAPTION,
    )
    style.map("Segment.TButton", background=[("active", SURFACE3)], foreground=[("active", TEXT)])

    style.configure(
        "SegmentOn.TButton",
        background=ACCENT_SOFT,
        foreground=ACCENT,
        bordercolor=ACCENT,
        padding=(9, 4),
        font=(FONT_FAMILY, 9, "bold"),
    )
    style.map("SegmentOn.TButton", background=[("active", ACCENT_SOFT)])

    style.configure(
        "TEntry",
        fieldbackground=SURFACE2,
        foreground=TEXT,
        insertcolor=TEXT,
        bordercolor=BORDER,
        padding=(8, 5),
    )
    style.configure(
        "TCombobox",
        fieldbackground=SURFACE2,
        background=SURFACE2,
        foreground=TEXT,
        arrowcolor=TEXT_DIM,
        bordercolor=BORDER,
        padding=(6, 4),
    )
    style.map("TCombobox", fieldbackground=[("readonly", SURFACE2)], foreground=[("readonly", TEXT)])

    style.configure(
        "Treeview",
        background=SURFACE,
        fieldbackground=SURFACE,
        foreground=TEXT,
        bordercolor=BORDER,
        rowheight=34,
        font=FONT_BODY,
    )
    style.configure(
        "Treeview.Heading",
        background=SURFACE2,
        foreground=TEXT_DIM,
        bordercolor=BORDER,
        relief="flat",
        font=(FONT_FAMILY, 9, "bold"),
        padding=(8, 6),
    )
    style.map(
        "Treeview",
        background=[("selected", ACCENT_SOFT)],
        foreground=[("selected", TEXT)],
    )

    style.configure(
        "Vertical.TScrollbar",
        background=SURFACE2,
        troughcolor=BG,
        bordercolor=BG,
        arrowcolor=TEXT_DIM,
    )
    style.configure(
        "Horizontal.TProgressbar",
        background=ACCENT,
        troughcolor=SURFACE2,
        bordercolor=BORDER,
        thickness=6,
    )


class GradientButton(tk.Button):
    """圆角渐变 / 主题贴图按钮，支持禁用态自动灰化。"""

    def __init__(
        self,
        master,
        text: str,
        command,
        width: int = 128,
        height: int = 34,
        variant: str = "primary",
        font=None,
    ):
        self._w = width
        self._h = height
        self._variant = variant
        self._cmd = command
        self._normal = visual.photo(self._image_bytes(width, height, variant))
        self._gray = visual.photo(self._gray_bytes(width, height, variant))
        fg = ON_ACCENT if variant == "primary" else (DANGER if variant == "danger" else TEXT)
        super().__init__(
            master,
            text=text,
            image=self._normal,
            compound="center",
            fg=fg,
            activeforeground=fg,
            bg=master.cget("bg") if isinstance(master, tk.Widget) and "bg" in master.keys() else BG,
            activebackground=BG,
            bd=0,
            highlightthickness=0,
            relief="flat",
            cursor="hand2",
            font=font or FONT_SUBTLE,
            command=self._invoke,
        )

    @staticmethod
    def _image_bytes(width: int, height: int, variant: str) -> bytes:
        if variant == "primary":
            return visual.button_image(width, height, pressed=False)
        if variant == "danger":
            return visual.round_button_image(width, height, SURFACE2, DANGER)
        return visual.round_button_image(width, height, SURFACE2, BORDER)

    @staticmethod
    def _gray_bytes(width: int, height: int, variant: str) -> bytes:
        from PIL import Image, ImageEnhance

        raw = GradientButton._image_bytes(width, height, variant)
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        im = ImageEnhance.Color(im).enhance(0.2)
        im = ImageEnhance.Brightness(im).enhance(0.6)
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        return buf.getvalue()

    def _invoke(self) -> None:
        if self._cmd:
            self._cmd()

    def set_enabled(self, enabled: bool) -> None:
        tk.Button.configure(
            self,
            state="normal" if enabled else "disabled",
            image=self._normal if enabled else self._gray,
            cursor="hand2" if enabled else "arrow",
        )


class GameDetailDialog(tk.Toplevel):
    """单款游戏详情与介绍预览弹窗（支持游戏库与本周限免）。"""

    def __init__(self, parent: "App", game_data: dict):
        super().__init__(parent)
        self._parent = parent
        self._game = game_data
        self._img_refs: list[tk.PhotoImage] = []

        title = game_data.get("title") or "游戏详情"
        self.title(f"{title} · 游戏介绍与预览")
        self.geometry("760x640")
        self.minsize(640, 520)
        self.configure(bg=BG)
        self.transient(parent)

        container = ttk.Frame(self, padding=SP_LG)
        container.pack(fill="both", expand=True)

        # 顶部封面图
        self._cover_label = tk.Label(
            container,
            bg=COVER_PH,
            fg=TEXT_DIM,
            text="正在加载游戏封面...",
            width=84,
            height=11,
            font=FONT_CAPTION,
        )
        self._cover_label.pack(fill="x", pady=(0, SP_MD))

        # 标题与标签
        head = ttk.Frame(container)
        head.pack(fill="x", pady=(0, SP_SM))
        ttk.Label(head, text=title, font=FONT_H1).pack(side="left", anchor="w")

        price = game_data.get("original_price") or ""
        if price:
            ttk.Label(head, text=f"原价 {price} → 免费", style="OkBadge.TLabel").pack(side="right")

        sub_parts = []
        if game_data.get("title_en") and game_data.get("title_en") != title:
            sub_parts.append(game_data["title_en"])
        if game_data.get("developer"):
            sub_parts.append(f"开发/发行：{game_data['developer']}")
        if game_data.get("acquired"):
            sub_parts.append(f"入库日期：{game_data['acquired']}")
        if game_data.get("start") or game_data.get("end"):
            sub_parts.append(f"限免窗口：{game_data.get('start', '')} ~ {game_data.get('end', '')}")
        plats = game_data.get("platforms") or game_data.get("platform") or []
        if plats:
            sub_parts.append("平台：" + " / ".join(str(p) for p in plats))

        if sub_parts:
            ttk.Label(
                container,
                text="  ·  ".join(sub_parts),
                style="Caption.TLabel",
                wraplength=700,
                justify="left",
            ).pack(fill="x", pady=(0, SP_MD))

        # 游戏介绍文本框
        ttk.Label(container, text="游戏介绍", style="H2.TLabel").pack(anchor="w", pady=(0, SP_XS))
        desc_box = tk.Text(
            container,
            height=8,
            wrap="word",
            bg=SURFACE,
            fg=TEXT,
            relief="flat",
            font=FONT_BODY,
            padx=12,
            pady=10,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        desc_text = (game_data.get("description") or "").strip() or "暂无官方简介，可点击下方按钮前往 Epic 商店查看完整信息。"
        desc_box.insert("1.0", desc_text)
        desc_box.configure(state="disabled")
        desc_box.pack(fill="both", expand=True, pady=(0, SP_MD))

        # 截图条
        shots = game_data.get("screenshots") or []
        if shots:
            ttk.Label(container, text=f"预览截图（{len(shots[:4])} 张）", style="Caption.TLabel").pack(anchor="w", pady=(0, SP_XS))
            self._shot_row = ttk.Frame(container)
            self._shot_row.pack(fill="x", pady=(0, SP_MD))
        else:
            self._shot_row = None

        # 底部按钮
        foot = ttk.Frame(container)
        foot.pack(fill="x")
        url = game_data.get("url") or ""
        if not url and game_data.get("slug"):
            url = f"https://store.epicgames.com/zh-CN/p/{game_data['slug']}"
        if url:
            ttk.Button(
                foot,
                text="前往 Epic 商店页面 ↗",
                command=lambda u=url: webbrowser.open(u),
            ).pack(side="left", padx=(0, SP_SM))

        ttk.Button(
            foot,
            text="生成独立 HTML / MD 预览文件",
            command=self._export_preview,
        ).pack(side="left", padx=(0, SP_SM))

        ttk.Button(foot, text="关闭", command=self.destroy).pack(side="right")

        # 异步加载封面与截图
        threading.Thread(target=self._load_media, daemon=True).start()

    def _load_media(self) -> None:
        cover_url = (
            self._game.get("cover_wide")
            or self._game.get("cover")
            or self._game.get("cover_url")
            or self._game.get("cover_tall")
            or ""
        )
        if cover_url:
            png = covers.thumbnail(cover_url, (700, 210), wide=True, radius=10)
            if png:
                self.after(0, lambda b=png: self._apply_cover(b))

        shots = (self._game.get("screenshots") or self._game.get("screenshots_url") or [])[:4]
        for idx, u in enumerate(shots):
            png = covers.thumbnail(u, (166, 94), wide=True, radius=6)
            if png:
                self.after(0, lambda b=png, i=idx: self._apply_shot(b, i))

    def _apply_cover(self, png: bytes) -> None:
        if not self.winfo_exists():
            return
        try:
            ph = tk.PhotoImage(data=png)
            self._img_refs.append(ph)
            self._cover_label.configure(image=ph, text="", width=700, height=210, bg=BG)
        except Exception:
            pass

    def _apply_shot(self, png: bytes, idx: int) -> None:
        if not self.winfo_exists() or self._shot_row is None:
            return
        try:
            ph = tk.PhotoImage(data=png)
            self._img_refs.append(ph)
            lbl = tk.Label(self._shot_row, image=ph, bg=BG)
            lbl.pack(side="left", padx=(0 if idx == 0 else 8, 0))
        except Exception:
            pass

    def _export_preview(self) -> None:
        try:
            rec = preview.generate_single_game_preview(self._game)
            self._parent._refresh_previews_list()
            if messagebox.askyesno(
                "预览文件已生成",
                f"已生成 HTML 与 Markdown 预览文件：\n{rec.folder}\n\n是否立即在浏览器中打开？",
                parent=self,
            ):
                _open_path_in_os(rec.html_path)
        except Exception as e:
            messagebox.showerror("生成失败", str(e), parent=self)


class App(tk.Tk):
    PLATFORM_CHIPS = [
        ("windows", "Windows"),
        ("mac", "Mac"),
        ("android", "Android"),
        ("ios", "iOS"),
    ]
    CATEGORY_PLATS = {
        "pc": {"windows", "mac"},
        "mobile": {"android", "ios"},
    }
    CARD_SIZES = {
        "small": {"w": 176, "h": 146, "pad": 12, "lab": 40, "max_chars": 16, "title_font": FONT_BODY, "badge_font": FONT_BADGE, "badge_h": 18},
        "medium": {"w": 224, "h": 176, "pad": 14, "lab": 44, "max_chars": 20, "title_font": FONT_SUBTLE, "badge_font": FONT_BADGE, "badge_h": 20},
        "large": {"w": 284, "h": 216, "pad": 16, "lab": 48, "max_chars": 24, "title_font": FONT_CARD_LARGE, "badge_font": FONT_BADGE_LARGE, "badge_h": 22},
    }
    ROW_H = 74
    ROW_COVER_W = 48
    ROW_COVER_H = 62

    def __init__(self):
        super().__init__()
        self.title(f"Epic 免费游戏领取 v{__version__}")
        self.geometry("1280x820")
        self.minsize(1020, 680)
        setup_theme(self)
        self._set_icon()

        self._q: queue.Queue[str] = queue.Queue()
        self._cover_q: queue.Queue[tuple[object, bytes | None]] = queue.Queue()
        self._thumb_targets: dict[object, tuple[int, tuple]] = {}
        self._alive = True
        self._worker: threading.Thread | None = None
        self._store = AccountStore()

        self._cover_refs: list[tk.PhotoImage] = []
        self._spotlight_refs: list[tk.PhotoImage] = []
        self._preview_refs: list[tk.PhotoImage] = []
        self._lib_items: list[library.LibraryItem] = []
        self._lib_account: str = ""
        self._grid_cols: int = 0
        self._render_batch: int = 0
        self._hovered_row: str = ""
        self._card_tip: tk.Toplevel | None = None
        self._active_page: str = "accounts"

        self._spotlight_games: list[claim.FreeGame] = []
        self._upcoming_games: list[claim.FreeGame] = []
        self._preview_records: list[preview.PreviewRecord] = []
        self._last_preview_html: str = ""

        applog.setup()
        self._build()
        self._refresh_accounts()
        self._refresh_previews_list()
        self._load_spotlight_async()

        self.after(100, self._drain_log)
        self.after(60, self._drain_covers)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _set_icon(self) -> None:
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
        ico = base / "assets" / "app.ico"
        if ico.exists():
            try:
                self.iconbitmap(str(ico))
            except tk.TclError:
                pass

    def _on_close(self) -> None:
        self._alive = False
        self.destroy()

    def _section_title(self, parent, text: str, right_text: str = "") -> ttk.Frame:
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(SP_SM, SP_XS))
        bar = tk.Canvas(row, width=4, height=18, bg=BG, highlightthickness=0)
        bar.create_rectangle(0, 1, 4, 17, fill=ACCENT, outline="")
        bar.pack(side="left", padx=(0, 8))
        ttk.Label(row, text=text, style="H2.TLabel").pack(side="left")
        if right_text:
            ttk.Label(row, text=right_text, style="Caption.TLabel").pack(side="right")
        return row

    def _draw_header(self, width: int) -> None:
        w = max(400, int(width))
        self._header.delete("all")
        try:
            self._header_img = visual.photo(visual.header_image(w, 64))
            self._header.create_image(0, 0, anchor="nw", image=self._header_img)
        except Exception:
            self._header.configure(bg=HERO_BOTTOM)

        x_off = 20
        icon_bytes = visual.icon_photo(34)
        if icon_bytes:
            self._header_icon = visual.photo(icon_bytes)
            self._header.create_image(x_off, 32, anchor="w", image=self._header_icon)
            x_off += 44

        self._header.create_text(
            x_off,
            24,
            anchor="w",
            text=f"Epic 免费游戏领取  v{__version__}",
            fill=HERO_TITLE,
            font=FONT_H1,
        )
        self._header.create_text(
            x_off,
            46,
            anchor="w",
            text="Device Auth 永久免登录 · 账户游戏库预览 · 每次领取自动生成介绍与预览报告",
            fill=TEXT_DIM,
            font=FONT_CAPTION,
        )

    def _build(self) -> None:
        self.option_add("*TCombobox*Listbox.background", SURFACE2)
        self.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.option_add("*TCombobox*Listbox.selectForeground", ON_ACCENT)

        # 顶部渐变标题带
        top_wrap = tk.Frame(self, bg=HERO_BOTTOM)
        top_wrap.pack(fill="x", side="top")
        self._header = tk.Canvas(top_wrap, height=64, bg=HERO_BOTTOM, highlightthickness=0)
        self._header.pack(fill="x")
        self._header.bind("<Configure>", lambda e: self._draw_header(e.width))

        # 皮肤切换悬浮在标题带右侧
        skin_bar = tk.Frame(top_wrap, bg=HERO_BOTTOM)
        skin_bar.place(relx=1.0, rely=0.5, anchor="e", x=-16)
        tk.Label(skin_bar, text="主题", bg=HERO_BOTTOM, fg=TEXT_DIM, font=FONT_CAPTION).pack(side="left", padx=(0, 6))
        for sk in theme.ORDER:
            st_name = "SegmentOn.TButton" if sk == theme.ACTIVE else "Segment.TButton"
            ttk.Button(
                skin_bar,
                text=theme.LABELS[sk],
                style=st_name,
                command=lambda n=sk: self._switch_skin(n),
            ).pack(side="left", padx=2)

        # 底部状态栏
        status_bar = tk.Frame(self, bg=SURFACE, height=34, highlightbackground=BORDER, highlightthickness=1)
        status_bar.pack(fill="x", side="bottom")
        status_bar.pack_propagate(False)

        self.status = tk.StringVar(value="就绪")
        self.result_summary = tk.StringVar(value="")
        self.global_stat = tk.StringVar(value="")

        tk.Label(status_bar, textvariable=self.status, bg=SURFACE, fg=TEXT_DIM, font=FONT_CAPTION).pack(
            side="left", padx=(14, 10)
        )
        self.progress = ttk.Progressbar(status_bar, mode="determinate", length=180)
        self.progress.pack(side="left", padx=(0, 12))

        self.result_label = ttk.Label(status_bar, textvariable=self.result_summary, style="Caption.TLabel")
        self.result_label.pack(side="left")
        self.result_summary.trace_add("write", lambda *_: self._style_summary())

        tk.Label(status_bar, textvariable=self.global_stat, bg=SURFACE, fg=TEXT_DIM, font=FONT_CAPTION).pack(
            side="right", padx=14
        )

        # 主体：左侧导航栏 + 右侧内容区
        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)

        self._nav_frame = tk.Frame(body, width=184, bg=NAV_BG, highlightbackground=BORDER, highlightthickness=1)
        self._nav_frame.pack(side="left", fill="y")
        self._nav_frame.pack_propagate(False)

        tk.Label(
            self._nav_frame,
            text="功能导航",
            bg=NAV_BG,
            fg=TEXT_MUTE,
            font=FONT_CAPTION,
            anchor="w",
        ).pack(fill="x", padx=16, pady=(16, 8))

        self._nav_buttons: dict[str, tk.Button] = {}
        nav_items = [
            ("accounts", "🎯  账号与领取"),
            ("library", "📚  游戏库预览"),
            ("previews", "🎁  领取介绍与预览"),
        ]
        for key, label in nav_items:
            btn = tk.Button(
                self._nav_frame,
                text=label,
                anchor="w",
                padx=16,
                pady=11,
                bd=0,
                highlightthickness=0,
                relief="flat",
                cursor="hand2",
                font=FONT_NAV,
                command=lambda k=key: self._select_page(k),
            )
            btn.pack(fill="x", padx=8, pady=3)
            self._nav_buttons[key] = btn

        # 左侧底部快捷入口
        nav_foot = tk.Frame(self._nav_frame, bg=NAV_BG)
        nav_foot.pack(side="bottom", fill="x", padx=10, pady=12)
        ttk.Button(
            nav_foot,
            text="📂 打开预览目录",
            command=lambda: _open_path_in_os(preview.previews_root()),
        ).pack(fill="x", pady=3)
        ttk.Button(nav_foot, text="📜 查看历史日志", command=self._on_view_logs).pack(fill="x", pady=3)

        # 右侧页面容器
        self._content = ttk.Frame(body)
        self._content.pack(side="left", fill="both", expand=True)

        self._pages: dict[str, ttk.Frame] = {
            "accounts": ttk.Frame(self._content, padding=(SP_LG, SP_MD)),
            "library": ttk.Frame(self._content, padding=(SP_LG, SP_MD)),
            "previews": ttk.Frame(self._content, padding=(SP_LG, SP_MD)),
        }

        self._build_accounts(self._pages["accounts"])
        self._build_library(self._pages["library"])
        self._build_previews(self._pages["previews"])
        self._select_page(self._active_page)

    def _style_summary(self) -> None:
        val = self.result_summary.get()
        if not val:
            self.result_label.configure(style="Caption.TLabel")
        elif "失败" in val or "错误" in val:
            self.result_label.configure(style="WarnBadge.TLabel")
        else:
            self.result_label.configure(style="OkBadge.TLabel")

    def _select_page(self, key: str) -> None:
        self._active_page = key
        self._hide_card_tip()
        for k, frame in self._pages.items():
            if k == key:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        for k, btn in self._nav_buttons.items():
            if k == key:
                btn.configure(bg=NAV_ACTIVE, fg=ACCENT, activebackground=NAV_ACTIVE)
            else:
                btn.configure(bg=NAV_BG, fg=TEXT_DIM, activebackground=SURFACE2)
        if key == "library":
            self.after_idle(self._ensure_library_loaded)
        elif key == "previews":
            self._refresh_previews_list()

    def _switch_skin(self, name: str) -> None:
        if name == theme.ACTIVE:
            return
        if self._worker and self._worker.is_alive():
            messagebox.showinfo("提示", "请等当前任务结束再切换主题")
            return
        theme.set_skin(name)
        _reload_palette()
        visual.clear_photo_cache()
        self._rebuild_ui()

    def _rebuild_ui(self) -> None:
        checked = self._checked_ids()
        cur_page = self._active_page
        st_txt = self.status.get()
        sum_txt = self.result_summary.get()
        self._hide_card_tip()
        self.unbind_all("<MouseWheel>")
        for w in self.winfo_children():
            w.destroy()
        self._seg_buttons = {}
        self._cover_refs.clear()
        self._thumb_targets.clear()
        self._hovered_row = ""

        setup_theme(self)
        self._build()
        self._refresh_accounts()
        for iid in self.tree.get_children():
            if iid in checked:
                self._set_checked(iid, True)
        self._update_sel_hint()
        self.status.set(st_txt)
        self.result_summary.set(sum_txt)
        self._render_spotlight()
        self._refresh_previews_list()
        self._select_page(cur_page)

    # =========================================================================
    # Page 1: 账号与领取 + 本周限免速览
    # =========================================================================
    def _build_accounts(self, root: ttk.Frame) -> None:
        # 1. 本周限免速览
        sp_head = self._section_title(root, "本周限免游戏速览", "点击卡片查看游戏介绍与预览")
        ttk.Button(
            sp_head,
            text="导出本周限免预览",
            style="Ghost.TButton",
            command=self._on_export_spotlight_preview,
        ).pack(side="right", padx=(6, 0))
        ttk.Button(
            sp_head,
            text="刷新限免",
            style="Ghost.TButton",
            command=self._load_spotlight_async,
        ).pack(side="right")

        self._spotlight_box = tk.Frame(
            root, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1, height=118
        )
        self._spotlight_box.pack(fill="x", pady=(0, SP_MD))
        self._spotlight_box.pack_propagate(False)
        tk.Label(
            self._spotlight_box,
            text="正在获取 Epic 本周限免游戏与预告...",
            bg=SURFACE,
            fg=TEXT_DIM,
            font=FONT_CAPTION,
        ).pack(expand=True)

        # 2. 操作栏
        bar = ttk.Frame(root)
        bar.pack(fill="x", pady=(0, SP_SM))

        self.btn_claim = GradientButton(
            bar, "领取免费游戏", lambda: self._on_claim(False), width=136, height=34, variant="primary"
        )
        self.btn_claim.pack(side="left", padx=(0, SP_SM))

        self.btn_preview = GradientButton(
            bar, "预演检查", lambda: self._on_claim(True), width=96, height=34, variant="secondary"
        )
        self.btn_preview.pack(side="left", padx=(0, SP_MD))

        ttk.Button(bar, text="+ 添加账号", command=self._on_add).pack(side="left", padx=3)
        ttk.Button(bar, text="📚 预览游戏库", command=self._on_jump_to_library).pack(side="left", padx=3)
        ttk.Button(bar, text="改备注", command=self._on_rename).pack(side="left", padx=3)
        ttk.Button(bar, text="备份", command=self._on_export).pack(side="left", padx=3)
        ttk.Button(bar, text="导入", command=self._on_import).pack(side="left", padx=3)
        ttk.Button(bar, text="刷新", command=self._refresh_accounts).pack(side="left", padx=3)

        self.btn_delete = GradientButton(
            bar, "删除账号", self._on_delete, width=92, height=32, variant="danger"
        )
        self.btn_delete.pack(side="right")

        # 3. 账号列表
        acc_head = self._section_title(root, "已登录账号列表")
        self.sel_hint = tk.StringVar(value="已选 0 / 0")
        ttk.Label(acc_head, textvariable=self.sel_hint, style="Caption.TLabel").pack(side="right", padx=(8, 0))
        ttk.Button(acc_head, text="反选", style="Ghost.TButton", command=self._invert_checked).pack(side="right")
        ttk.Button(acc_head, text="全不选", style="Ghost.TButton", command=lambda: self._set_all_checked(False)).pack(side="right")
        ttk.Button(acc_head, text="全选", style="Ghost.TButton", command=lambda: self._set_all_checked(True)).pack(side="right")

        tree_wrap = ttk.Frame(root)
        tree_wrap.pack(fill="both", expand=True, pady=(0, SP_SM))

        cols = ("chk", "alias", "display", "auth", "games", "last_claim", "result")
        self.tree = ttk.Treeview(tree_wrap, columns=cols, show="headings", selectmode="browse", height=7)
        headers = [
            ("chk", "选", 44, "center"),
            ("alias", "账号备注 / 邮箱", 190, "w"),
            ("display", "Epic 显示名", 140, "w"),
            ("auth", "凭据状态", 92, "center"),
            ("games", "库内游戏", 82, "center"),
            ("last_claim", "上次领取时间", 148, "center"),
            ("result", "上次结果", 220, "w"),
        ]
        for cid, htext, w, anch in headers:
            self.tree.heading(cid, text=htext, anchor=anch)
            self.tree.column(cid, width=w, anchor=anch, stretch=(cid in ("alias", "result")))

        vsb = ttk.Scrollbar(tree_wrap, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        self.tree.bind("<Button-1>", self._on_tree_click)
        self.tree.bind("<Double-1>", lambda e: self._on_jump_to_library())
        self.tree.bind("<Motion>", self._on_tree_hover)
        self.tree.bind("<Leave>", lambda e: self._clear_tree_hover())

        # 4. 运行日志
        log_head = self._section_title(root, "运行日志")
        self.btn_open_latest = ttk.Button(
            log_head,
            text="🌐 打开最新领取预览报告",
            style="Ghost.TButton",
            command=self._on_open_latest_preview,
        )
        self.btn_open_latest.pack(side="right")

        log_wrap = ttk.Frame(root)
        log_wrap.pack(fill="both", expand=False)
        self.txt = tk.Text(
            log_wrap,
            height=7,
            wrap="word",
            bg=SURFACE2,
            fg=TEXT,
            font=FONT_LOG,
            relief="flat",
            state="disabled",
            padx=10,
            pady=8,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        log_vsb = ttk.Scrollbar(log_wrap, orient="vertical", command=self.txt.yview)
        self.txt.configure(yscrollcommand=log_vsb.set)
        self.txt.pack(side="left", fill="both", expand=True)
        log_vsb.pack(side="right", fill="y")

    def _load_spotlight_async(self) -> None:
        def work():
            try:
                free = claim.fetch_free_games()
                for g in free:
                    try:
                        claim.enrich_game_details(g)
                    except Exception:
                        pass
                up = claim.fetch_upcoming_games()
                self._spotlight_games = free
                self._upcoming_games = up
                self.after(0, self._render_spotlight)
            except Exception as e:
                self.after(0, lambda err=str(e): self._render_spotlight(err))

        threading.Thread(target=work, daemon=True).start()

    def _render_spotlight(self, error_msg: str = "") -> None:
        if not hasattr(self, "_spotlight_box") or not self._spotlight_box.winfo_exists():
            return
        for w in self._spotlight_box.winfo_children():
            w.destroy()
        self._spotlight_refs.clear()

        if error_msg:
            tk.Label(
                self._spotlight_box,
                text=f"获取限免信息失败（不影响本地使用）：{error_msg}",
                bg=SURFACE,
                fg=TEXT_DIM,
                font=FONT_CAPTION,
            ).pack(expand=True)
            return

        all_games = list(self._spotlight_games) + list(self._upcoming_games[:2])
        if not all_games:
            tk.Label(
                self._spotlight_box,
                text="当前暂未获取到限免游戏，可点击右上角「刷新限免」重试。",
                bg=SURFACE,
                fg=TEXT_DIM,
                font=FONT_CAPTION,
            ).pack(expand=True)
            return

        row = tk.Frame(self._spotlight_box, bg=SURFACE)
        row.pack(fill="both", expand=True, padx=10, pady=8)

        for g in all_games[:4]:
            card = tk.Frame(
                row,
                bg=SURFACE2,
                highlightbackground=BORDER,
                highlightthickness=1,
                cursor="hand2",
            )
            card.pack(side="left", fill="both", expand=True, padx=5)

            img_lbl = tk.Label(card, bg=COVER_PH, width=16, height=4, text="加载中", fg=TEXT_MUTE, font=FONT_BADGE)
            img_lbl.pack(side="left", padx=8, pady=8)

            info = tk.Frame(card, bg=SURFACE2)
            info.pack(side="left", fill="both", expand=True, padx=(2, 8), pady=8)

            tag_txt = "即将免费" if g.is_upcoming else "本周免费"
            tag_fg = WARNING if g.is_upcoming else SUCCESS
            top_line = tk.Frame(info, bg=SURFACE2)
            top_line.pack(fill="x")
            tk.Label(
                top_line,
                text=self._ellipsis(g.title, 18),
                bg=SURFACE2,
                fg=TEXT,
                font=FONT_SUBTLE,
                anchor="w",
            ).pack(side="left")
            tk.Label(top_line, text=tag_txt, bg=SURFACE2, fg=tag_fg, font=FONT_BADGE).pack(side="right")

            meta = []
            if g.original_price:
                meta.append(f"原价 {g.original_price}")
            if g.platforms:
                meta.append(g.platform_label())
            if g.end and not g.is_upcoming:
                meta.append(f"截止 {g.end[:10]}")
            elif g.start and g.is_upcoming:
                meta.append(f"{g.start[:10]} 起")
            tk.Label(
                info,
                text=" · ".join(meta) or "点击查看详细介绍",
                bg=SURFACE2,
                fg=TEXT_DIM,
                font=FONT_CAPTION,
                anchor="w",
            ).pack(fill="x", pady=(2, 2))

            desc_short = (g.description or "点击查看游戏简介与预览图").replace("\n", " ")
            tk.Label(
                info,
                text=self._ellipsis(desc_short, 32),
                bg=SURFACE2,
                fg=TEXT_MUTE,
                font=FONT_CAPTION,
                anchor="w",
            ).pack(fill="x")

            def _bind_open(widget, game_obj=g):
                widget.bind("<Button-1>", lambda e, go=game_obj: GameDetailDialog(self, go.to_dict()))
                for ch in widget.winfo_children():
                    _bind_open(ch, game_obj)

            _bind_open(card)

            cover_url = g.cover_wide or g.cover_tall
            if cover_url:
                def _load_thumb(u=cover_url, lbl=img_lbl):
                    png = covers.thumbnail(u, (124, 72), wide=True, radius=6)
                    if png:
                        self.after(0, lambda b=png, target=lbl: self._set_spotlight_img(target, b))

                threading.Thread(target=_load_thumb, daemon=True).start()

    def _set_spotlight_img(self, lbl: tk.Label, png: bytes) -> None:
        if not lbl.winfo_exists():
            return
        try:
            ph = tk.PhotoImage(data=png)
            self._spotlight_refs.append(ph)
            lbl.configure(image=ph, text="", width=124, height=72, bg=SURFACE2)
        except Exception:
            pass

    def _on_export_spotlight_preview(self) -> None:
        games = list(self._spotlight_games) + list(self._upcoming_games)
        if not games:
            messagebox.showinfo("提示", "尚未获取到限免游戏，请先点击「刷新限免」")
            return
        try:
            rec = preview.generate_claim_preview(games=games, results=[], mode="spotlight")
            self._last_preview_html = rec.html_path
            self._refresh_previews_list()
            if messagebox.askyesno(
                "预览文件已生成",
                f"已生成本周限免游戏介绍与预览报告：\n{rec.folder}\n\n是否立即在浏览器打开？",
            ):
                _open_path_in_os(rec.html_path)
        except Exception as e:
            messagebox.showerror("生成失败", str(e))

    def _on_open_latest_preview(self) -> None:
        if self._last_preview_html and Path(self._last_preview_html).exists():
            _open_path_in_os(self._last_preview_html)
            return
        recs = preview.list_preview_records(limit=1)
        if recs and Path(recs[0].html_path).exists():
            _open_path_in_os(recs[0].html_path)
        else:
            messagebox.showinfo("提示", "暂无领取预览报告，执行一次领取或点击「导出本周限免预览」即可生成。")

    def _on_jump_to_library(self) -> None:
        aid = self._selected_account()
        if aid:
            accs = self._store.accounts
            for idx, a in enumerate(accs):
                if a.account_id == aid:
                    self.lib_acc.current(idx)
                    self._load_library()
                    break
        self._select_page("library")

    # =========================================================================
    # Page 2: 账户游戏库预览
    # =========================================================================
    def _build_library(self, root: ttk.Frame) -> None:
        # 第一行：账号选择 + 同步 + 导出
        r1 = ttk.Frame(root)
        r1.pack(fill="x", pady=(0, SP_SM))
        ttk.Label(r1, text="当前账号：", style="Caption.TLabel").pack(side="left")
        self.lib_acc = ttk.Combobox(r1, state="readonly", width=28)
        self.lib_acc.pack(side="left", padx=(4, SP_SM))
        self.lib_acc.bind("<<ComboboxSelected>>", lambda e: self._load_library())

        self.btn_sync = GradientButton(r1, "同步游戏库", self._on_sync_library, width=108, height=30, variant="primary")
        self.btn_sync.pack(side="left", padx=(0, 6))
        self.btn_sync_all = GradientButton(r1, "一键同步全部", self._on_sync_all, width=116, height=30, variant="secondary")
        self.btn_sync_all.pack(side="left", padx=(0, SP_MD))

        ttk.Button(r1, text="导出 CSV", command=self._on_export_csv).pack(side="right", padx=(4, 0))
        ttk.Button(r1, text="清空封面缓存", command=self._on_clear_covers).pack(side="right")

        self.stat_text = tk.StringVar(value="")
        ttk.Label(r1, textvariable=self.stat_text, style="Caption.TLabel").pack(side="right", padx=(0, SP_MD))

        # 第二行：搜索 + 排序 + 视图/语言/分类/封面档位
        r2 = ttk.Frame(root)
        r2.pack(fill="x", pady=(0, SP_SM))

        ttk.Label(r2, text="🔍", style="Caption.TLabel").pack(side="left", padx=(0, 4))
        self.search_var = tk.StringVar(value="")
        self.search_var.trace_add("write", lambda *_: self._render_library())
        search_entry = ttk.Entry(r2, textvariable=self.search_var, width=26)
        search_entry.pack(side="left", padx=(0, SP_SM))

        ttk.Label(r2, text="排序：", style="Caption.TLabel").pack(side="left")
        self.sort_var = tk.StringVar(value="按名称 A-Z")
        sort_cb = ttk.Combobox(
            r2,
            textvariable=self.sort_var,
            state="readonly",
            width=14,
            values=("按名称 A-Z", "按入库时间最新", "按开发商"),
        )
        sort_cb.pack(side="left", padx=(2, SP_MD))
        sort_cb.bind("<<ComboboxSelected>>", lambda e: self._render_library())

        self._seg_buttons: dict[tk.Variable, list[tuple[str, ttk.Button]]] = {}
        self.view_mode = tk.StringVar(value="grid")
        self.lang = tk.StringVar(value="zh")
        self.platform = tk.StringVar(value="all")
        self.cover_size = tk.StringVar(value="medium")

        self._segment(r2, "视图", self.view_mode, [("grid", "网格"), ("list", "列表")])
        self._segment(r2, "名称", self.lang, [("zh", "中"), ("en", "英")])
        self._segment(r2, "分类", self.platform, [("all", "全部"), ("pc", "电脑"), ("mobile", "手游")])
        self._segment(r2, "封面", self.cover_size, [("small", "小"), ("medium", "中"), ("large", "大")], last=True)

        # 第三行：平台筛选芯片 + 提示
        r3 = ttk.Frame(root)
        r3.pack(fill="x", pady=(0, SP_SM))
        ttk.Label(r3, text="平台：", style="Caption.TLabel").pack(side="left", padx=(0, 6))
        self.plat_filters: set[str] = set()
        self._plat_buttons: dict[str, ttk.Button] = {}
        for key, label in self.PLATFORM_CHIPS:
            b = ttk.Button(r3, text=label, style="Segment.TButton", command=lambda k=key: self._on_plat_chip(k))
            b.pack(side="left", padx=2)
            self._plat_buttons[key] = b

        self.lib_hint = tk.StringVar(value="选择账号后点击「同步游戏库」；单击任意游戏查看介绍与详情")
        ttk.Label(r3, textvariable=self.lib_hint, style="Caption.TLabel").pack(side="right")

        # 游戏库画布
        canvas_wrap = ttk.Frame(root)
        canvas_wrap.pack(fill="both", expand=True)
        self.lib_canvas = tk.Canvas(canvas_wrap, bg=BG, highlightthickness=0)
        vsb = ttk.Scrollbar(canvas_wrap, orient="vertical", command=self.lib_canvas.yview)
        self.lib_canvas.configure(yscrollcommand=vsb.set)
        self.lib_canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.lib_canvas.bind("<Configure>", self._on_canvas_resize)
        self.bind_all("<MouseWheel>", self._on_wheel)
        self.bind_all("<Button-4>", lambda e: self._on_wheel_linux(-1))
        self.bind_all("<Button-5>", lambda e: self._on_wheel_linux(1))

    def _segment(self, parent, label: str, var: tk.StringVar, options: list[tuple[str, str]], last: bool = False) -> None:
        ttk.Label(parent, text=label, style="Caption.TLabel").pack(side="left", padx=(0, 4))
        btns: list[tuple[str, ttk.Button]] = []
        for val, text in options:
            st = "SegmentOn.TButton" if var.get() == val else "Segment.TButton"
            b = ttk.Button(parent, text=text, style=st, command=lambda v=val, vr=var: self._on_segment(vr, v))
            b.pack(side="left", padx=1)
            btns.append((val, b))
        self._seg_buttons[var] = btns
        if not last:
            ttk.Frame(parent, width=10).pack(side="left")

    def _on_segment(self, var: tk.StringVar, val: str) -> None:
        var.set(val)
        for v, b in self._seg_buttons.get(var, []):
            b.configure(style="SegmentOn.TButton" if v == val else "Segment.TButton")
        if var is self.platform:
            self.plat_filters.clear()
            self._refresh_plat_styles()
        self._render_library()

    # =========================================================================
    # Page 3: 领取介绍与预览文件中心
    # =========================================================================
    def _build_previews(self, root: ttk.Frame) -> None:
        head = self._section_title(root, "每次领取的游戏介绍与预览文件", "自动保存在 data/claim_previews/")
        ttk.Button(head, text="生成当前限免预览", command=self._on_export_spotlight_preview).pack(side="right", padx=(6, 0))
        ttk.Button(head, text="刷新列表", command=self._refresh_previews_list).pack(side="right")

        split = ttk.Frame(root)
        split.pack(fill="both", expand=True, pady=(SP_XS, 0))

        # 左侧历史批次列表
        left = tk.Frame(split, width=290, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
        left.pack(side="left", fill="y", padx=(0, SP_MD))
        left.pack_propagate(False)

        tk.Label(left, text="历史领取 / 预览批次", bg=SURFACE2, fg=TEXT_DIM, font=FONT_SUBTLE, anchor="w", padx=12, pady=8).pack(fill="x")
        self._prev_listbox = tk.Listbox(
            left,
            bg=SURFACE,
            fg=TEXT,
            selectbackground=ACCENT_SOFT,
            selectforeground=ACCENT,
            activestyle="none",
            borderwidth=0,
            highlightthickness=0,
            font=FONT_BODY,
        )
        self._prev_listbox.pack(fill="both", expand=True, padx=6, pady=6)
        self._prev_listbox.bind("<<ListboxSelect>>", self._on_preview_select)

        # 右侧预览内容区
        right = tk.Frame(split, bg=SURFACE, highlightbackground=BORDER, highlightthickness=1)
        right.pack(side="left", fill="both", expand=True)

        action_bar = tk.Frame(right, bg=SURFACE2, pady=8, padx=12)
        action_bar.pack(fill="x")
        self._prev_title_var = tk.StringVar(value="请选择左侧的一次领取记录")
        tk.Label(action_bar, textvariable=self._prev_title_var, bg=SURFACE2, fg=TEXT, font=FONT_H2).pack(side="left")

        ttk.Button(action_bar, text="📂 打开文件夹", command=self._on_open_selected_folder).pack(side="right", padx=(4, 0))
        ttk.Button(action_bar, text="📄 打开 Markdown", command=self._on_open_selected_md).pack(side="right", padx=(4, 0))
        ttk.Button(action_bar, text="🌐 浏览器打开 HTML 报告", command=self._on_open_selected_html).pack(side="right", padx=(4, 0))

        # 可滚动详情画布
        cwrap = tk.Frame(right, bg=SURFACE)
        cwrap.pack(fill="both", expand=True)
        self._prev_canvas = tk.Canvas(cwrap, bg=SURFACE, highlightthickness=0)
        pvsb = ttk.Scrollbar(cwrap, orient="vertical", command=self._prev_canvas.yview)
        self._prev_inner = tk.Frame(self._prev_canvas, bg=SURFACE)
        self._prev_inner.bind(
            "<Configure>",
            lambda e: self._prev_canvas.configure(scrollregion=self._prev_canvas.bbox("all")),
        )
        self._prev_win = self._prev_canvas.create_window((0, 0), window=self._prev_inner, anchor="nw")
        self._prev_canvas.bind(
            "<Configure>",
            lambda e: self._prev_canvas.itemconfigure(self._prev_win, width=e.width),
        )
        self._prev_canvas.configure(yscrollcommand=pvsb.set)
        self._prev_canvas.pack(side="left", fill="both", expand=True)
        pvsb.pack(side="right", fill="y")

    def _refresh_previews_list(self) -> None:
        if not hasattr(self, "_prev_listbox") or not self._prev_listbox.winfo_exists():
            return
        self._preview_records = preview.list_preview_records(limit=60)
        self._prev_listbox.delete(0, "end")
        mode_map = {"claim": "领取", "dryrun": "预演", "spotlight": "限免", "single": "单款"}
        for rec in self._preview_records:
            tag = mode_map.get(rec.mode, rec.mode)
            dt = rec.created_at[5:16] if len(rec.created_at) >= 16 else rec.created_at
            self._prev_listbox.insert("end", f"[{tag}] {dt} · {len(rec.games)}款")
        if self._preview_records:
            self._prev_listbox.selection_set(0)
            self._render_preview_record(self._preview_records[0])
        else:
            self._render_preview_record(None)

    def _selected_preview_record(self) -> preview.PreviewRecord | None:
        sel = self._prev_listbox.curselection()
        if not sel:
            return None
        idx = sel[0]
        if 0 <= idx < len(self._preview_records):
            return self._preview_records[idx]
        return None

    def _on_preview_select(self, event=None) -> None:
        rec = self._selected_preview_record()
        if rec:
            self._render_preview_record(rec)

    def _render_preview_record(self, rec: preview.PreviewRecord | None) -> None:
        for w in self._prev_inner.winfo_children():
            w.destroy()
        self._preview_refs.clear()

        if rec is None:
            self._prev_title_var.set("暂无领取预览记录")
            tk.Label(
                self._prev_inner,
                text="每次执行「领取免费游戏」或点击「生成当前限免预览」后，\n这里会自动展示每款游戏的封面、介绍、平台、截图以及本地 HTML/Markdown 预览文件。",
                bg=SURFACE,
                fg=TEXT_DIM,
                font=FONT_BODY,
                justify="center",
                pady=60,
            ).pack(fill="x")
            return

        self._prev_title_var.set(f"{rec.title}  ({rec.created_at})")

        # 账号领取结果摘要
        if rec.results:
            res_box = tk.Frame(self._prev_inner, bg=SURFACE2, highlightbackground=BORDER, highlightthickness=1)
            res_box.pack(fill="x", padx=14, pady=(12, 6))
            tk.Label(res_box, text="本次账号领取结果", bg=SURFACE2, fg=ACCENT, font=FONT_SUBTLE, anchor="w").pack(
                fill="x", padx=12, pady=(8, 4)
            )
            for r in rec.results:
                ok = r.get("ok")
                line = f"{'✔' if ok else '✖'} {r.get('alias', '')}：{r.get('detail', '')}"
                if r.get("claimed"):
                    line += f"  |  新入库：{'、'.join(r['claimed'])}"
                tk.Label(
                    res_box,
                    text=line,
                    bg=SURFACE2,
                    fg=SUCCESS if ok else DANGER,
                    font=FONT_CAPTION,
                    anchor="w",
                    wraplength=680,
                    justify="left",
                ).pack(fill="x", padx=12, pady=2)
            tk.Frame(res_box, height=6, bg=SURFACE2).pack()

        # 每款游戏介绍卡片
        folder = Path(rec.folder)
        for g in rec.games:
            card = tk.Frame(self._prev_inner, bg=SURFACE2, highlightbackground=BORDER, highlightthickness=1)
            card.pack(fill="x", padx=14, pady=8)

            top = tk.Frame(card, bg=SURFACE2)
            top.pack(fill="x", padx=12, pady=12)

            # 封面
            img_lbl = tk.Label(top, bg=COVER_PH, width=28, height=7, text="无封面", fg=TEXT_MUTE, font=FONT_CAPTION)
            img_lbl.pack(side="left", padx=(0, 14), anchor="n")
            local_rel = g.get("cover_local") or ""
            if local_rel and (folder / local_rel).exists():
                try:
                    from PIL import Image, ImageOps

                    im = Image.open(folder / local_rel).convert("RGB")
                    im = ImageOps.fit(im, (220, 124), method=Image.LANCZOS)
                    buf = io.BytesIO()
                    im.save(buf, format="PNG")
                    ph = tk.PhotoImage(data=buf.getvalue())
                    self._preview_refs.append(ph)
                    img_lbl.configure(image=ph, text="", width=220, height=124, bg=SURFACE2)
                except Exception:
                    pass

            # 文字介绍
            info = tk.Frame(top, bg=SURFACE2)
            info.pack(side="left", fill="both", expand=True)

            tk.Label(info, text=g.get("title", ""), bg=SURFACE2, fg=TEXT, font=FONT_H2, anchor="w").pack(fill="x")
            meta = []
            if g.get("developer"):
                meta.append(f"开发/发行：{g['developer']}")
            if g.get("original_price"):
                meta.append(f"原价 {g['original_price']} → 免费")
            if g.get("platforms"):
                meta.append("平台：" + " / ".join(g["platforms"]))
            if g.get("start") or g.get("end"):
                meta.append(f"限免：{g.get('start', '')} ~ {g.get('end', '')}")
            if meta:
                tk.Label(
                    info,
                    text="  ·  ".join(meta),
                    bg=SURFACE2,
                    fg=TEXT_DIM,
                    font=FONT_CAPTION,
                    anchor="w",
                    wraplength=520,
                    justify="left",
                ).pack(fill="x", pady=(3, 6))

            tk.Label(
                info,
                text=g.get("description", ""),
                bg=SURFACE2,
                fg=TEXT,
                font=FONT_BODY,
                anchor="w",
                justify="left",
                wraplength=520,
            ).pack(fill="x", pady=(0, 8))

            btn_row = tk.Frame(info, bg=SURFACE2)
            btn_row.pack(fill="x")
            if g.get("url"):
                ttk.Button(
                    btn_row,
                    text="前往商店 ↗",
                    command=lambda u=g["url"]: webbrowser.open(u),
                ).pack(side="left", padx=(0, 6))
            ttk.Button(
                btn_row,
                text="大图与完整介绍",
                command=lambda gd=g: GameDetailDialog(self, gd),
            ).pack(side="left")

    def _on_open_selected_html(self) -> None:
        rec = self._selected_preview_record()
        if rec and Path(rec.html_path).exists():
            _open_path_in_os(rec.html_path)

    def _on_open_selected_md(self) -> None:
        rec = self._selected_preview_record()
        if rec and Path(rec.md_path).exists():
            _open_path_in_os(rec.md_path)

    def _on_open_selected_folder(self) -> None:
        rec = self._selected_preview_record()
        if rec and Path(rec.folder).exists():
            _open_path_in_os(rec.folder)

    # =========================================================================
    # 账号列表与异步领取逻辑
    # =========================================================================
    def _refresh_accounts(self) -> None:
        checked = self._checked_ids()
        self._hovered_row = ""
        self._store = AccountStore()
        for iid in self.tree.get_children():
            self.tree.delete(iid)

        self.tree.tag_configure("odd", background=ROW_ODD)
        self.tree.tag_configure("even", background=ROW_EVEN)
        self.tree.tag_configure("hover", background=ROW_HOVER)

        total_games = 0
        acc_labels = []
        for idx, acc in enumerate(self._store.accounts):
            tag = "odd" if idx % 2 else "even"
            auth_str = "● 已授权" if acc.has_device_auth else "● 缺失"
            chk = "☑" if (acc.account_id in checked or not checked) else "☐"
            total_games += acc.library_count
            self.tree.insert(
                "",
                "end",
                iid=acc.account_id,
                values=(
                    chk,
                    acc.alias,
                    acc.display_name,
                    auth_str,
                    f"{acc.library_count} 款" if acc.library_count else "-",
                    acc.last_claim or "-",
                    acc.last_result or "-",
                ),
                tags=(tag,),
            )
            acc_labels.append(f"{acc.alias}（{acc.library_count}）")

        self._update_sel_hint()
        self.global_stat.set(f"账号 {len(self._store.accounts)}  ·  已缓存游戏 {total_games}")

        prev_sel = self.lib_acc.get()
        self.lib_acc["values"] = acc_labels
        if acc_labels:
            if prev_sel in acc_labels:
                self.lib_acc.set(prev_sel)
            else:
                self.lib_acc.current(0)

    def _checked_ids(self) -> set[str]:
        out = set()
        for iid in self.tree.get_children():
            vals = self.tree.item(iid, "values")
            if vals and str(vals[0]) == "☑":
                out.add(iid)
        return out

    def _set_checked(self, iid: str, on: bool) -> None:
        vals = list(self.tree.item(iid, "values"))
        if vals:
            vals[0] = "☑" if on else "☐"
            self.tree.item(iid, values=vals)

    def _on_tree_hover(self, event) -> None:
        row = self.tree.identify_row(event.y)
        if row == self._hovered_row:
            return
        self._clear_tree_hover()
        if row:
            try:
                self.tree.item(row, tags=("hover",))
                self._hovered_row = row
            except tk.TclError:
                pass

    def _clear_tree_hover(self) -> None:
        if not self._hovered_row:
            return
        try:
            children = list(self.tree.get_children())
            idx = children.index(self._hovered_row)
            self.tree.item(self._hovered_row, tags=("odd" if idx % 2 else "even",))
        except (tk.TclError, ValueError):
            pass
        self._hovered_row = ""

    def _on_tree_click(self, event) -> str | None:
        region = self.tree.identify_region(event.x, event.y)
        col = self.tree.identify_column(event.x)
        row = self.tree.identify_row(event.y)
        if region == "cell" and col == "#1" and row:
            vals = self.tree.item(row, "values")
            self._set_checked(row, str(vals[0]) != "☑")
            self._update_sel_hint()
            return "break"
        return None

    def _set_all_checked(self, on: bool) -> None:
        for iid in self.tree.get_children():
            self._set_checked(iid, on)
        self._update_sel_hint()

    def _invert_checked(self) -> None:
        for iid in self.tree.get_children():
            vals = self.tree.item(iid, "values")
            self._set_checked(iid, str(vals[0]) != "☑")
        self._update_sel_hint()

    def _update_sel_hint(self) -> None:
        total = len(self.tree.get_children())
        sel = len(self._checked_ids())
        self.sel_hint.set(f"已选 {sel} / {total}")

    def _selected_account(self) -> str | None:
        sel = self.tree.selection()
        return sel[0] if sel else None

    def _log(self, msg: str) -> None:
        self._q.put(msg)
        applog.info(msg)

    def _drain_log(self) -> None:
        try:
            while True:
                line = self._q.get_nowait()
                if line == "__DONE__":
                    continue
                self.txt.configure(state="normal")
                self.txt.insert("end", line + "\n")
                self.txt.see("end")
                self.txt.configure(state="disabled")
        except queue.Empty:
            pass
        if self._alive:
            self.after(100, self._drain_log)

    def _busy(self, on: bool, what: str = "") -> None:
        self.btn_claim.set_enabled(not on)
        self.btn_preview.set_enabled(not on)
        self.btn_sync.set_enabled(not on)
        self.btn_sync_all.set_enabled(not on)
        if on:
            self.status.set(f"{what}…")
            self.result_summary.set("")
            self.progress.configure(value=0, maximum=100)
        else:
            self.status.set("就绪")
            self.progress.configure(value=0)

    def _run_async(self, work, done=None) -> None:
        if self._worker and self._worker.is_alive():
            messagebox.showinfo("提示", "请等当前任务结束")
            return

        def wrap():
            try:
                work()
            except Exception as e:
                self._log(f"[错误] {type(e).__name__}: {e}")
                applog.error(f"{type(e).__name__}: {e}")
            finally:
                self._q.put("__DONE__")

        self._worker = threading.Thread(target=wrap, daemon=True)
        self._worker.start()

        def wait():
            if self._worker and self._worker.is_alive():
                self.after(150, wait)
                return
            self._busy(False)
            self._refresh_accounts()
            self._refresh_previews_list()
            if done:
                done()

        self.after(150, wait)

    def _on_claim(self, dry_run: bool = False) -> None:
        if not self._store.accounts:
            messagebox.showinfo("提示", "还没有账号，请先点击「+ 添加账号」")
            return
        ids = self._checked_ids()
        if not ids:
            messagebox.showinfo("提示", "请先勾选要处理的账号（点第一列复选框）")
            return

        action = "预演检查" if dry_run else "领取免费游戏"
        self._busy(True, action)
        self._log(f"\n===== {action}（{len(ids)} 个账号）=====")

        def prog(cur: int, total: int, msg: str):
            pct = int(cur / max(1, total) * 100)
            self.after(0, lambda p=pct, m=msg: (self.progress.configure(value=p), self.status.set(m)))

        def work():
            results, rec = runner.run_claims(
                dry_run=dry_run,
                log=self._log,
                selected=ids,
                generate_preview=True,
                progress_cb=prog,
            )
            if rec:
                self._last_preview_html = rec.html_path
            self._log("\n===== 汇总 =====")
            for r in results:
                self._log(f"  {r.alias}: {r.detail}")
                if r.claimed:
                    self._log(f"    已领：{'、'.join(r.claimed)}")
            ok_cnt = sum(1 for r in results if r.ok)
            fail_cnt = len(results) - ok_cnt
            self.after(
                0,
                lambda: self.result_summary.set(f"成功 {ok_cnt}  ·  失败 {fail_cnt}"),
            )

        self._run_async(work)

    def _on_add(self) -> None:
        self._busy(True, "等待浏览器登录")

        def work():
            self._log("\n===== 添加账号 =====")
            with claim.Browser(headless=False) as br:
                acc = runner.authorize_new_account(br, log=self._log)
                self._log(f"完成：{acc.display_name}")

        self._run_async(work)

    def _on_rename(self) -> None:
        aid = self._selected_account()
        if not aid:
            messagebox.showinfo("提示", "请先选中一个账号")
            return
        acc = self._store.get(aid)
        if not acc:
            return
        dlg = tk.Toplevel(self)
        dlg.title("修改备注")
        dlg.geometry("400x140")
        dlg.configure(bg=BG)
        dlg.transient(self)
        dlg.grab_set()

        ttk.Label(dlg, text=f"账号：{acc.display_name}").pack(anchor="w", padx=16, pady=(14, 6))
        var = tk.StringVar(value=acc.alias)
        ent = ttk.Entry(dlg, textvariable=var)
        ent.pack(fill="x", padx=16)
        ent.focus_set()
        ent.select_range(0, "end")

        def ok(event=None):
            acc.alias = var.get()
            self._store.save()
            self._refresh_accounts()
            dlg.destroy()

        row = ttk.Frame(dlg)
        row.pack(fill="x", padx=16, pady=12)
        ttk.Button(row, text="确定", command=ok).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="取消", command=dlg.destroy).pack(side="left")
        dlg.bind("<Return>", ok)
        dlg.bind("<Escape>", lambda e: dlg.destroy())

    def _on_delete(self) -> None:
        ids = self._checked_ids()
        if not ids:
            messagebox.showinfo("提示", "请先勾选要删除的账号")
            return
        names = [self._store.get(i).alias for i in ids if self._store.get(i)]
        preview_txt = "\n".join(names[:6]) + ("\n…" if len(names) > 6 else "")
        if not messagebox.askyesno(
            "确认删除",
            f"删除 {len(ids)} 个账号？\n\n{preview_txt}\n\n永久凭据与游戏库缓存会一并删除，下次需要重新授权。",
        ):
            return
        for i in ids:
            self._store.remove(i)
        self._store.save()
        self._log(f"已删除 {len(ids)} 个账号")
        self._refresh_accounts()

    def _on_export(self) -> None:
        if not self._store.accounts:
            messagebox.showinfo("提示", "没有账号可备份")
            return
        ids = list(self._checked_ids())
        path = filedialog.asksaveasfilename(
            title="备份账号",
            defaultextension=".json",
            initialfile="epic-accounts-backup.json",
            filetypes=[("JSON 备份", "*.json")],
        )
        if not path:
            return
        try:
            n = backup.export_accounts(self._store, Path(path), ids or None)
            self._log(f"已备份 {n} 个账号到 {path}")
            messagebox.showinfo("完成", f"已备份 {n} 个账号\n\n{path}")
        except Exception as e:
            messagebox.showerror("备份失败", str(e))

    def _on_import(self) -> None:
        path = filedialog.askopenfilename(
            title="导入账号备份",
            filetypes=[("JSON 备份", "*.json")],
        )
        if not path:
            return
        added, updated, errs = backup.import_accounts(self._store, Path(path))
        msg = f"新增 {added} 个，更新 {updated} 个"
        if errs:
            msg += "\n\n" + "\n".join(errs)
        self._log(f"导入完成：{msg.replace(chr(10), ' ')}")
        self._refresh_accounts()
        messagebox.showinfo("导入完成", msg)

    # =========================================================================
    # 游戏库同步、筛选与渲染
    # =========================================================================
    def _lib_selected_account(self):
        idx = self.lib_acc.current()
        accs = self._store.accounts
        if 0 <= idx < len(accs):
            return accs[idx]
        return None

    def _sync_one(self, acc: store.Account) -> int:
        self._log(f"\n===== 同步游戏库：{acc.alias} =====")
        if not acc.email:
            try:
                tok = acc.get_access_token()
                em = runner._get_account_email(tok, acc.account_id)
                if em:
                    acc.set_email(em)
                    self._log(f"已记录注册邮箱：{em}")
            except Exception as e:
                self._log(f"取邮箱失败（不影响同步）：{e}")
        items = library.fetch_library_for_account(acc)
        acc.set_library([it.to_dict() for it in items])
        mob = sum(1 for it in items if it.is_mobile)
        self._log(f"取得 {len(items)} 个游戏（手游 {mob}）")
        return len(items)

    def _on_sync_library(self) -> None:
        acc = self._lib_selected_account()
        if not acc:
            messagebox.showinfo("提示", "请先选择一个账号")
            return
        self._busy(True, "同步游戏库")
        self.lib_hint.set(f"正在同步 {acc.alias} 的游戏库...")

        def work():
            self._sync_one(acc)
            self._store.save()
            self._log("已保存到本地")

        def done():
            self._load_library()
            self.lib_hint.set(f"{acc.alias}：{len(self._lib_items)} 个游戏（刚同步）")

        self._run_async(work, done=done)

    def _on_sync_all(self) -> None:
        accs = self._store.accounts
        if not accs:
            messagebox.showinfo("提示", "还没有账号")
            return
        self._busy(True, "一键同步")
        self.lib_hint.set(f"正在同步全部 {len(accs)} 个账号...")

        def work():
            self._log(f"\n===== 一键同步（{len(accs)} 个账号）=====")
            ok, fail = 0, 0
            for i, acc in enumerate(accs, 1):
                pct = int((i - 1) / len(accs) * 100)
                self.after(0, lambda p=pct, n=i, t=len(accs): (self.progress.configure(value=p), self.status.set(f"正在同步 {n}/{t}")))
                try:
                    cnt = self._sync_one(acc)
                    self._store.save()
                    self._log(f"[{i}/{len(accs)}] {acc.alias} 完成，{cnt} 个游戏")
                    ok += 1
                except Exception as e:
                    self._log(f"[{i}/{len(accs)}] {acc.alias} 失败：{type(e).__name__}: {e}")
                    fail += 1
            self._log(f"\n同步结束：成功 {ok} 个，失败 {fail} 个")
            self.after(0, lambda: self.result_summary.set(f"同步成功 {ok}  ·  失败 {fail}"))

        def done():
            self._load_library()
            self.lib_hint.set(f"全部同步完成（{len(accs)} 个账号）")

        self._run_async(work, done=done)

    def _ensure_library_loaded(self) -> None:
        self.update_idletasks()
        acc = self._lib_selected_account()
        if acc is None:
            self._lib_items = []
            self._render_library()
            return
        if self._lib_account != acc.account_id or not self._lib_items:
            self._load_library()
        else:
            self._render_library()

    def _load_library(self) -> None:
        acc = self._lib_selected_account()
        if acc is None:
            self._lib_items = []
            self._lib_account = ""
            self._render_library()
            return
        self._lib_account = acc.account_id
        self._lib_items = [library.LibraryItem.from_dict(d) for d in acc.library]
        sync_txt = f"（同步于 {acc.library_synced}）" if acc.library_synced else ""
        self.lib_hint.set(f"{acc.alias}：{len(self._lib_items)} 个游戏{sync_txt} · 单击查看详情")
        self.update_idletasks()
        self._render_library()

    def _visible_items(self) -> list[library.LibraryItem]:
        items = list(self._lib_items)
        if self.plat_filters:
            items = [it for it in items if it.plats & self.plat_filters]
        else:
            cat = self.platform.get()
            if cat == "pc":
                items = [it for it in items if not it.is_mobile]
            elif cat == "mobile":
                items = [it for it in items if it.is_mobile]

        kw = self.search_var.get().strip().lower() if hasattr(self, "search_var") else ""
        if kw:
            items = [
                it
                for it in items
                if kw in (it.title or "").lower()
                or kw in (it.title_en or "").lower()
                or kw in (it.developer or "").lower()
            ]

        sort_key = self.sort_var.get() if hasattr(self, "sort_var") else "按名称 A-Z"
        if sort_key == "按入库时间最新":
            items.sort(key=lambda x: x.acquired or "", reverse=True)
        elif sort_key == "按开发商":
            items.sort(key=lambda x: ((x.developer or "zzz").lower(), (x.title or "").lower()))
        else:
            en = self.lang.get() == "en"
            items.sort(key=lambda x: (x.name(en) or "").lower())
        return items

    def _on_plat_chip(self, key: str) -> None:
        if key in self.plat_filters:
            self.plat_filters.discard(key)
        else:
            self.plat_filters.add(key)
        self.platform.set("all")
        for v, b in self._seg_buttons.get(self.platform, []):
            b.configure(style="SegmentOn.TButton" if v == "all" else "Segment.TButton")
        self._refresh_plat_styles()
        self._render_library()

    def _plat_counts(self) -> dict[str, int]:
        counts = {k: 0 for k, _ in self.PLATFORM_CHIPS}
        for it in self._lib_items:
            ps = it.plats
            for k in counts:
                if k in ps:
                    counts[k] += 1
        return counts

    def _refresh_plat_styles(self) -> None:
        counts = self._plat_counts()
        labels = dict(self.PLATFORM_CHIPS)
        for k, b in self._plat_buttons.items():
            b.configure(
                text=f"{labels[k]} {counts[k]}",
                style="SegmentOn.TButton" if k in self.plat_filters else "Segment.TButton",
            )

    def _update_platform_hint(self) -> None:
        total = len(self._lib_items)
        mob = sum(1 for it in self._lib_items if it.is_mobile)
        pc = total - mob
        self._refresh_plat_styles()
        self.stat_text.set(f"电脑 {pc}  ·  手游 {mob}  ·  共 {total}")

    def _card_geo(self) -> dict:
        return self.CARD_SIZES.get(self.cover_size.get(), self.CARD_SIZES["medium"])

    def _on_canvas_resize(self, event) -> None:
        if not self._lib_items or self.view_mode.get() != "grid":
            return
        geo = self._card_geo()
        cols = max(1, (event.width - geo["pad"]) // (geo["w"] + geo["pad"]))
        if cols != self._grid_cols:
            self.after_idle(self._render_library)

    def _on_wheel_linux(self, direction: int) -> None:
        if self._active_page == "library":
            self.lib_canvas.yview_scroll(direction * 3, "units")
        elif self._active_page == "previews":
            self._prev_canvas.yview_scroll(direction * 3, "units")

    def _on_wheel(self, event) -> None:
        if self._active_page == "library":
            self.lib_canvas.yview_scroll(int(-event.delta / 120), "units")
        elif self._active_page == "previews":
            self._prev_canvas.yview_scroll(int(-event.delta / 120), "units")

    def _render_library(self) -> None:
        self._hide_card_tip()
        self._render_batch += 1
        self.lib_canvas.delete("all")
        self._cover_refs.clear()
        self._thumb_targets.clear()
        self._update_platform_hint()

        if not self._lib_items:
            self.lib_canvas.create_text(
                24, 28, anchor="w", text="还没有游戏库数据，点击上方「同步游戏库」即可拉取并预览。", fill=TEXT_DIM, font=FONT_BODY
            )
            self.lib_canvas.configure(scrollregion=(0, 0, 100, 100))
            return

        shown = self._visible_items()
        if not shown:
            self.lib_canvas.create_text(
                24, 28, anchor="w", text="没有符合当前搜索或筛选条件的游戏。", fill=TEXT_DIM, font=FONT_BODY
            )
            self.lib_canvas.configure(scrollregion=(0, 0, 100, 100))
            return

        if self.view_mode.get() == "grid":
            self._render_grid(shown)
        else:
            self._render_list(shown)

    def _round_rect(self, x1, y1, x2, y2, r=10, **kw):
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.lib_canvas.create_polygon(pts, smooth=True, **kw)

    def _render_grid(self, items: list[library.LibraryItem]) -> None:
        w_avail = max(400, self.lib_canvas.winfo_width())
        geo = self._card_geo()
        cw, ch, pad, lab = geo["w"], geo["h"], geo["pad"], geo["lab"]
        img_h = ch - lab
        cols = max(1, (w_avail - pad) // (cw + pad))
        self._grid_cols = cols
        en = self.lang.get() == "en"

        for idx, it in enumerate(items):
            r, c = divmod(idx, cols)
            x = pad + c * (cw + pad)
            y = pad + r * (ch + pad)
            tag = f"card_{idx}"

            bg_id = self._round_rect(x, y, x + cw, y + ch, r=10, fill=SURFACE, outline=BORDER, width=1, tags=(tag,))
            ph_id = self.lib_canvas.create_rectangle(
                x + 6, y + 6, x + cw - 6, y + img_h, fill=COVER_PH, outline="", tags=(tag,)
            )
            title_txt = self._ellipsis(it.name(en), geo["max_chars"])
            self.lib_canvas.create_text(
                x + 10,
                y + img_h + 13,
                anchor="w",
                text=title_txt,
                fill=TEXT,
                font=geo["title_font"],
                tags=(tag,),
            )
            sub_txt = self._ellipsis(it.developer or it.acquired or "点击查看简介", geo["max_chars"] + 4)
            self.lib_canvas.create_text(
                x + 10,
                y + img_h + 30,
                anchor="w",
                text=sub_txt,
                fill=TEXT_DIM,
                font=FONT_CAPTION,
                tags=(tag,),
            )

            # 平台角标
            bx = x + cw - 10
            for badge in reversed(it.platform_badges()):
                bw = len(badge) * 7 + 12
                self.lib_canvas.create_rectangle(
                    bx - bw, y + 10, bx, y + 10 + geo["badge_h"],
                    fill=ACCENT_DARK, outline="", tags=(tag, "badge"),
                )
                self.lib_canvas.create_text(
                    bx - bw / 2, y + 10 + geo["badge_h"] / 2,
                    text=badge, fill="#ffffff", font=geo["badge_font"], tags=(tag, "badge"),
                )
                bx -= bw + 4

            self.lib_canvas.tag_bind(tag, "<Button-1>", lambda e, g=it: GameDetailDialog(self, g.to_dict()))
            self.lib_canvas.tag_bind(tag, "<Double-Button-1>", lambda e, g=it: self._open_game(g))
            self.lib_canvas.tag_bind(
                tag,
                "<Enter>",
                lambda e, g=it, xx=x, yy=y, bid=bg_id: (
                    self.lib_canvas.itemconfigure(bid, outline=ACCENT),
                    self._show_card_tip(g, xx, yy),
                ),
            )
            self.lib_canvas.tag_bind(
                tag,
                "<Leave>",
                lambda e, bid=bg_id: (
                    self.lib_canvas.itemconfigure(bid, outline=BORDER),
                    self._hide_card_tip(),
                ),
            )

            url = it.cover_wide or it.cover
            if url:
                self._attach_thumb_canvas(ph_id, url, (cw - 12, img_h - 6), wide=True, pos=(x + 6, y + 6))

        rows = (len(items) + cols - 1) // cols
        total_h = pad + rows * (ch + pad) + 20
        self.lib_canvas.configure(scrollregion=(0, 0, w_avail, total_h))

    def _render_list(self, items: list[library.LibraryItem]) -> None:
        w_avail = max(500, self.lib_canvas.winfo_width())
        en = self.lang.get() == "en"
        rh = self.ROW_H

        for idx, it in enumerate(items):
            y = idx * rh
            tag = f"row_{idx}"
            fill = ROW_ODD if idx % 2 else ROW_EVEN
            bg_id = self.lib_canvas.create_rectangle(0, y, w_avail, y + rh, fill=fill, outline="", tags=(tag,))
            self.lib_canvas.create_line(0, y + rh - 1, w_avail, y + rh - 1, fill=BORDER_SOFT, tags=(tag,))
            ph_id = self.lib_canvas.create_rectangle(
                14, y + 6, 14 + self.ROW_COVER_W, y + 6 + self.ROW_COVER_H, fill=COVER_PH, outline="", tags=(tag,)
            )

            self.lib_canvas.create_text(
                76, y + 22, anchor="w", text=self._ellipsis(it.name(en), 56), fill=TEXT, font=FONT_SUBTLE, tags=(tag,)
            )
            meta = []
            if it.platform_badges():
                meta.append("/".join(it.platform_badges()))
            if it.developer:
                meta.append(it.developer)
            if it.acquired:
                meta.append(f"入库 {it.acquired}")
            if it.description:
                meta.append(self._ellipsis(it.description.replace("\n", " "), 36))
            self.lib_canvas.create_text(
                76, y + 48, anchor="w", text=" · ".join(meta), fill=TEXT_DIM, font=FONT_CAPTION, tags=(tag,)
            )

            self.lib_canvas.tag_bind(tag, "<Button-1>", lambda e, g=it: GameDetailDialog(self, g.to_dict()))
            self.lib_canvas.tag_bind(tag, "<Double-Button-1>", lambda e, g=it: self._open_game(g))
            self.lib_canvas.tag_bind(tag, "<Enter>", lambda e, bid=bg_id: self.lib_canvas.itemconfigure(bid, fill=ROW_HOVER))
            self.lib_canvas.tag_bind(tag, "<Leave>", lambda e, bid=bg_id, f=fill: self.lib_canvas.itemconfigure(bid, fill=f))

            url = it.cover or it.cover_wide
            if url:
                self._attach_thumb_canvas(ph_id, url, (self.ROW_COVER_W, self.ROW_COVER_H), wide=False, pos=(14, y + 6))

        self.lib_canvas.configure(scrollregion=(0, 0, w_avail, len(items) * rh + 20))

    def _attach_thumb_canvas(self, placeholder: int, url: str, size: tuple[int, int], wide: bool, pos: tuple[int, int]) -> None:
        batch = self._render_batch
        token = object()
        self._thumb_targets[token] = (batch, (placeholder, pos))

        def work():
            data = covers.thumbnail(url, size, wide=wide, radius=6)
            self._cover_q.put((token, data))

        threading.Thread(target=work, daemon=True).start()

    def _drain_covers(self) -> None:
        try:
            for _ in range(12):
                token, data = self._cover_q.get_nowait()
                entry = self._thumb_targets.pop(token, None)
                if entry is None or data is None:
                    continue
                batch, target = entry
                if batch != self._render_batch:
                    continue
                self._set_canvas_thumb(target, data)
        except queue.Empty:
            pass
        if self._alive:
            self.after(50, self._drain_covers)

    def _set_canvas_thumb(self, target: tuple, data: bytes) -> None:
        ph_id, (x, y) = target
        try:
            photo = tk.PhotoImage(data=data)
            self._cover_refs.append(photo)
            self.lib_canvas.delete(ph_id)
            self.lib_canvas.create_image(x, y, anchor="nw", image=photo)
            self.lib_canvas.tag_raise("badge")
        except Exception:
            pass

    def _show_card_tip(self, it: library.LibraryItem, x: int, y: int) -> None:
        self._hide_card_tip()
        lines = [it.name(self.lang.get() == "en")]
        alt = it.name(self.lang.get() != "en")
        if alt and alt != lines[0]:
            lines.append(alt)
        if it.developer:
            lines.append(it.developer)
        tip = tk.Toplevel(self)
        tip.wm_overrideredirect(True)
        tip.configure(bg=BORDER)
        frm = tk.Frame(tip, bg=SURFACE2, padx=8, pady=5)
        frm.pack(padx=1, pady=1)
        tk.Label(frm, text="\n".join(lines), bg=SURFACE2, fg=TEXT, font=FONT_CAPTION, justify="left").pack()
        tip.update_idletasks()
        rx = self.lib_canvas.winfo_rootx() + min(x, max(0, self.lib_canvas.winfo_width() - 220))
        ry = self.lib_canvas.winfo_rooty() + y - int(self.lib_canvas.yview()[0] * max(1, self.lib_canvas.winfo_height())) + self._card_geo()["h"] + 4
        tip.wm_geometry(f"+{rx}+{ry}")
        self._card_tip = tip

    def _hide_card_tip(self) -> None:
        if self._card_tip is not None:
            try:
                self._card_tip.destroy()
            except tk.TclError:
                pass
            self._card_tip = None

    @staticmethod
    def _ellipsis(text: str, n: int) -> str:
        t = (text or "").strip()
        return t if len(t) <= n else t[: max(1, n - 1)] + "…"

    def _open_game(self, it: library.LibraryItem) -> None:
        if it.slug:
            webbrowser.open(f"https://store.epicgames.com/zh-CN/p/{it.slug}")

    def _on_export_csv(self) -> None:
        if not self._lib_items:
            messagebox.showinfo("提示", "当前没有可导出的数据")
            return
        acc = self._lib_selected_account()
        name = (acc.alias if acc else "library").replace("/", "_").replace("\\", "_")
        path = filedialog.asksaveasfilename(
            title="导出游戏库",
            defaultextension=".csv",
            initialfile=f"{name}-游戏库.csv",
            filetypes=[("CSV 表格", "*.csv")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow(["中文名", "英文名", "开发商", "平台", "入库日期", "简介", "AppName", "封面URL"])
                for it in self._lib_items:
                    w.writerow([
                        it.title,
                        it.title_en,
                        it.developer,
                        "/".join(it.platform_badges()),
                        it.acquired,
                        it.description,
                        it.app_name,
                        it.cover,
                    ])
            self._log(f"已导出 {len(self._lib_items)} 条到 {path}")
            messagebox.showinfo("完成", f"已导出 {len(self._lib_items)} 条\n\n{path}")
        except Exception as e:
            messagebox.showerror("导出失败", str(e))

    def _on_clear_covers(self) -> None:
        mb = covers.cache_size_mb()
        if not messagebox.askyesno("确认", f"清空封面缓存？\n\n当前占用 {mb} MB，清空后需重新下载。"):
            return
        n = covers.clear_cache()
        self._log(f"已清空封面缓存 {n} 个文件（{mb} MB）")
        messagebox.showinfo("完成", f"已删除 {n} 个封面文件")

    def _on_view_logs(self) -> None:
        dlg = tk.Toplevel(self)
        dlg.title("历史日志")
        dlg.geometry("900x600")
        dlg.configure(bg=BG)
        txt = tk.Text(dlg, bg=SURFACE2, fg=TEXT, font=FONT_LOG, wrap="none", relief="flat", padx=10, pady=8)
        vsb = ttk.Scrollbar(dlg, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=vsb.set)
        txt.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        txt.insert("end", applog.recent_lines(800) or "（暂无日志）")
        txt.configure(state="disabled")


def main() -> None:
    from . import boot

    app = App()
    boot.boot_mark("app built")
    app.mainloop()
