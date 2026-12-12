"""游戏库：拉取账号已拥有的游戏，含中英文标题、开发商、简介、封面与预览图。"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field

from . import auth

LIB_URL = "https://library-service.live.use1a.on.epicgames.com/library/api/public/items?includeMetadata=true"
CATALOG = (
    "https://catalog-public-service-prod06.ol.epicgames.com/catalog/api/shared/"
    "namespace/{ns}/bulk/items?id={cid}&includeDLCDetails=true"
    "&includeMainGameDetails=true&country=CN&locale={loc}"
)


@dataclass
class LibraryItem:
    title: str = ""
    title_en: str = ""
    developer: str = ""
    cover: str = ""
    cover_wide: str = ""
    slug: str = ""
    app_name: str = ""
    namespace: str = ""
    catalog_item_id: str = ""
    acquired: str = ""
    platform: list[str] = field(default_factory=list)
    # v2.0 新增：游戏介绍与预览截图
    description: str = ""
    screenshots: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, d: dict) -> "LibraryItem":
        valid = {
            "title", "title_en", "developer", "cover", "cover_wide",
            "slug", "app_name", "namespace", "catalog_item_id",
            "acquired", "platform", "description", "screenshots",
        }
        filtered = {k: v for k, v in (d or {}).items() if k in valid}
        return cls(**filtered)

    def to_dict(self) -> dict:
        return asdict(self)

    def name(self, english: bool = False) -> str:
        """按当前语言取显示名，缺英文名时回退中文。"""
        if english:
            return self.title_en or self.title or self.app_name
        return self.title or self.title_en or self.app_name

    @property
    def plats(self) -> set[str]:
        """归一化后的平台集合（小写）。"""
        alias = {
            "win32": "windows",
            "windows": "windows",
            "mac": "mac",
            "macos": "mac",
            "android": "android",
            "ios": "ios",
        }
        out: set[str] = set()
        for p in self.platform or []:
            k = str(p).strip().lower()
            if k:
                out.add(alias.get(k, k))
        return out

    @property
    def is_mobile(self) -> bool:
        """只有 Android/iOS、没有桌面平台的算手游。"""
        ps = self.plats
        return bool(ps) and ps.issubset({"android", "ios"})

    def platform_badges(self) -> list[str]:
        """给界面用的平台短标签，按固定顺序，最多三个。"""
        order = [("windows", "Win"), ("mac", "Mac"), ("android", "And"), ("ios", "iOS")]
        ps = self.plats
        return [label for key, label in order if key in ps][:3]


def _get(url: str, token: str, timeout: int = 15) -> dict | None:
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"bearer {token}", "User-Agent": auth.UA},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(0.6 * (attempt + 1))
                continue
            return None
        except Exception:
            if attempt < 2:
                time.sleep(0.4)
                continue
            return None
    return None


def _pick_cover(images: list[dict]) -> tuple[str, str, list[str]]:
    """返回 (竖版海报, 横版封面, 截图列表)。"""
    def first_of(types: tuple[str, ...]) -> str:
        for t in types:
            for img in images or []:
                if img.get("type") == t and img.get("url"):
                    return img["url"]
        return ""

    tall = first_of(("DieselGameBoxTall", "OfferImageTall", "DieselStoreFrontTall"))
    wide = first_of(("DieselGameBox", "DieselGameBoxLogo", "OfferImageWide", "DieselStoreFrontWide"))
    shots: list[str] = []
    seen: set[str] = set()
    for img in images or []:
        u = img.get("url")
        if u and u not in seen:
            seen.add(u)
            shots.append(u)
    fallback = next((u for u in shots), "")
    return tall or fallback, wide or fallback, shots[:6]


def _fetch_meta(token: str, ns: str, cid: str, loc: str) -> dict:
    url = CATALOG.format(ns=ns, cid=cid, loc=loc)
    data = _get(url, token)
    if isinstance(data, dict):
        return data.get(cid) or {}
    return {}


def _clean_title(title: str, fallback: str) -> str:
    """去掉 Epic 中文名外面套的《》，若去括号后不含中文则保持原样。"""
    t = (title or "").strip()
    if t.startswith("《") and t.endswith("》"):
        inner = t[1:-1].strip()
        if any("\u4e00" <= ch <= "\u9fff" for ch in inner):
            return inner
        return fallback or inner
    return t or fallback


def fetch_library(access_token: str, with_meta: bool = True) -> list[LibraryItem]:
    """取账号游戏库。access_token 必须是启动器客户端换出的。"""
    data = _get(LIB_URL, access_token, timeout=25)
    if not isinstance(data, dict):
        return []

    records = data.get("records") or []
    grouped: dict[tuple[str, str], LibraryItem] = {}
    for rec in records:
        if not isinstance(rec, dict):
            continue
        ns = rec.get("namespace") or ""
        cid = rec.get("catalogItemId") or ""
        app_name = rec.get("appName") or ""
        if not ns or not cid:
            continue
        key = (ns, cid)
        plat = rec.get("platform") or []
        if isinstance(plat, str):
            plat = [plat]
        if key not in grouped:
            grouped[key] = LibraryItem(
                title=app_name,
                app_name=app_name,
                namespace=ns,
                catalog_item_id=cid,
                acquired=(rec.get("acquisitionDate") or "")[:10],
                platform=list(plat),
            )
        else:
            for p in plat:
                if p not in grouped[key].platform:
                    grouped[key].platform.append(p)

    if with_meta and grouped:
        def work(key: tuple[str, str]):
            ns, cid = key
            zh = _fetch_meta(access_token, ns, cid, "zh-CN")
            en = _fetch_meta(access_token, ns, cid, "en-US")
            return key, zh, en

        with ThreadPoolExecutor(max_workers=6) as pool:
            for key, zh, en in pool.map(work, list(grouped.keys())):
                it = grouped[key]
                title_en = (en.get("title") or "").strip()
                title_zh_raw = (zh.get("title") or "").strip()
                it.title_en = title_en
                it.title = _clean_title(title_zh_raw, title_en or it.app_name)
                it.developer = (zh.get("developer") or en.get("developer") or "").strip()
                it.description = (
                    zh.get("longDescription")
                    or zh.get("description")
                    or en.get("longDescription")
                    or en.get("description")
                    or ""
                ).strip()
                tall, wide, shots = _pick_cover(
                    (zh.get("keyImages") or []) + (en.get("keyImages") or [])
                )
                it.cover = tall
                it.cover_wide = wide
                it.screenshots = shots
                ns_map = (zh.get("catalogNs") or en.get("catalogNs") or {}).get("mappings") or []
                for m in ns_map:
                    if isinstance(m, dict) and m.get("pageSlug"):
                        it.slug = str(m["pageSlug"]).split("/")[0]
                        break

    items = list(grouped.values())
    items.sort(key=lambda x: (x.title or "").lower())
    return items


def fetch_library_for_account(account) -> list[LibraryItem]:
    """给 Account 对象直接取库（内部处理令牌升级）。"""
    base_tok = account.get_access_token()
    launcher_tok = auth.token_from_launcher_exchange(base_tok)["access_token"]
    return fetch_library(launcher_tok, with_meta=True)
