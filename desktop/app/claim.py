"""用浏览器完成登录与领取，并拉取限免游戏的完整介绍、价格、封面与预览图。"""

from __future__ import annotations

import json
import os
import re
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING

from . import auth, store

if TYPE_CHECKING:
    from patchright.sync_api import Page

STORE = "https://store.epicgames.com"
FREE_API = (
    "https://store-site-backend-static-ipv4.ak.epicgames.com/"
    "freeGamesPromotions?locale=zh-CN&country=CN&allowCountries=CN"
)
CATALOG_PUBLIC = "https://catalog-public-service-prod06.ol.epicgames.com/catalog/api/shared"

_PLAT_ORDER = {
    "windows": ("Windows", 0),
    "win32": ("Windows", 0),
    "mac": ("Mac", 1),
    "macos": ("Mac", 1),
    "android": ("Android", 2),
    "ios": ("iOS", 3),
}

_anon_cache: dict[str, str] = {}


@dataclass
class FreeGame:
    title: str
    url: str
    game_id: str
    start: str = ""
    end: str = ""
    namespace: str = ""
    catalog_item_id: str = ""
    platforms: list[str] = field(default_factory=list)
    # v2.0 新增：游戏介绍与预览素材字段
    description: str = ""
    developer: str = ""
    original_price: str = ""
    cover_wide: str = ""
    cover_tall: str = ""
    screenshots: list[str] = field(default_factory=list)
    effective_date: str = ""
    is_upcoming: bool = False

    def platform_label(self) -> str:
        """给日志与界面用的平台标签，如「Windows/Mac」。"""
        plats = format_platforms(self.platforms)
        return "/".join(plats) if plats else "未知平台"

    def to_dict(self) -> dict:
        return asdict(self)


def format_platforms(plats: list[str] | set[str]) -> list[str]:
    """把平台集合整理成固定顺序的显示名。"""
    mapped: dict[str, int] = {}
    for p in plats or []:
        key = str(p).strip().lower()
        if not key:
            continue
        if key in _PLAT_ORDER:
            label, order = _PLAT_ORDER[key]
            mapped[label] = order
        else:
            mapped[str(p).strip()] = 99
    return [k for k, _ in sorted(mapped.items(), key=lambda x: (x[1], x[0].lower()))]


def _anon_token() -> str:
    """匿名 client_credentials token，进程内缓存复用。"""
    if _anon_cache.get("t"):
        return _anon_cache["t"]
    try:
        body = urllib.parse.urlencode(
            {"grant_type": "client_credentials", "token_type": "eg1"}
        ).encode("utf-8")
        resp = auth._request(
            auth.OAUTH + "/account/api/oauth/token",
            data=body,
            headers={
                "Authorization": auth._basic(auth.CLIENT_ID, auth.CLIENT_SECRET),
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": auth.UA,
            },
        )
        tok = resp.get("access_token", "")
        if tok:
            _anon_cache["t"] = tok
        return tok
    except Exception:
        return ""


def fetch_catalog_detail(
    namespace: str,
    catalog_item_id: str,
    token: str = "",
    timeout: int = 10,
) -> dict:
    """查 catalog 元数据（平台、长介绍、额外截图）。失败返回空 dict。"""
    if not namespace or not catalog_item_id:
        return {}
    tok = token or _anon_token()
    if not tok:
        return {}
    url = (
        f"{CATALOG_PUBLIC}/namespace/{namespace}/bulk/items"
        f"?id={catalog_item_id}&country=CN&locale=zh-CN"
    )
    try:
        req = urllib.request.Request(
            url,
            headers={"Authorization": f"bearer {tok}", "User-Agent": auth.UA},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        if isinstance(data, dict):
            return data.get(catalog_item_id) or {}
    except Exception:
        pass
    return {}


def fetch_platforms(
    namespace: str,
    catalog_item_id: str,
    token: str = "",
    timeout: int = 10,
) -> list[str]:
    """查某款游戏支持的平台。失败返回空列表，不阻断领取流程。"""
    item = fetch_catalog_detail(namespace, catalog_item_id, token=token, timeout=timeout)
    plats: set[str] = set()
    for rel in item.get("releaseInfo") or []:
        for p in rel.get("platform") or []:
            plats.add(str(p))
    return format_platforms(plats)


def enrich_game_details(game: FreeGame, token: str = "") -> FreeGame:
    """通过 Catalog API 补充平台、详细简介与额外预览截图。"""
    item = fetch_catalog_detail(game.namespace, game.catalog_item_id, token=token)
    if not item:
        return game
    plats: set[str] = set(game.platforms)
    for rel in item.get("releaseInfo") or []:
        for p in rel.get("platform") or []:
            plats.add(str(p))
    if plats:
        game.platforms = format_platforms(plats)

    long_desc = (item.get("longDescription") or item.get("description") or "").strip()
    if len(long_desc) > len(game.description):
        game.description = long_desc

    if not game.developer:
        game.developer = (item.get("developer") or "").strip()

    extra_imgs = _extract_images(item.get("keyImages") or [])
    if not game.cover_wide and extra_imgs["wide"]:
        game.cover_wide = extra_imgs["wide"]
    if not game.cover_tall and extra_imgs["tall"]:
        game.cover_tall = extra_imgs["tall"]
    seen = set(game.screenshots)
    for u in extra_imgs["screenshots"]:
        if u not in seen:
            game.screenshots.append(u)
            seen.add(u)
    return game


def _slug_from_element(el: dict) -> str:
    """从促销数据里挑出正确的 URL slug，过滤 '[]' 等占位值。"""
    cands: list[str] = []
    ns = el.get("catalogNs") or {}
    for m in ns.get("mappings") or []:
        if isinstance(m, dict) and m.get("pageSlug"):
            cands.append(str(m["pageSlug"]))
    for key in ("productSlug", "urlSlug"):
        val = el.get(key)
        if isinstance(val, str) and val.strip():
            cands.append(val.strip())
    for raw in cands:
        s = raw.split("/")[0].strip()
        if s and s not in ("[]", "null", "none"):
            return s
    return ""


def _extract_images(key_images: list[dict]) -> dict:
    wide_types = (
        "OfferImageWide",
        "DieselStoreFrontWide",
        "FeaturedMedia",
        "Thumbnail",
    )
    tall_types = ("OfferImageTall", "DieselStoreFrontTall", "VaultClosed")
    wide = ""
    tall = ""
    shots: list[str] = []
    seen: set[str] = set()

    for t in wide_types:
        for img in key_images:
            if img.get("type") == t and img.get("url"):
                wide = img["url"]
                break
        if wide:
            break

    for t in tall_types:
        for img in key_images:
            if img.get("type") == t and img.get("url"):
                tall = img["url"]
                break
        if tall:
            break

    for img in key_images:
        u = img.get("url")
        if u and u not in seen:
            seen.add(u)
            shots.append(u)

    if not wide and shots:
        wide = shots[0]
    if not tall and shots:
        tall = shots[0]
    return {"wide": wide, "tall": tall, "screenshots": shots[:6]}


def fetch_free_games(page=None) -> list[FreeGame]:
    """当前正在免费的游戏。"""
    return _fetch_games(upcoming=False)


def fetch_upcoming_games() -> list[FreeGame]:
    """即将开始免费的游戏。"""
    return _fetch_games(upcoming=True)


def _fetch_games(upcoming: bool = False) -> list[FreeGame]:
    """免费游戏列表是公开接口，无需登录，直接 HTTP 请求。"""
    req = urllib.request.Request(
        FREE_API,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))

    elements = (
        data.get("data", {})
        .get("Catalog", {})
        .get("searchStore", {})
        .get("elements", [])
    )
    games: list[FreeGame] = []
    offer_key = "upcomingPromotionalOffers" if upcoming else "promotionalOffers"

    for el in elements:
        promos = el.get("promotions") or {}
        groups = promos.get(offer_key) or []
        matched_offer = None
        for g in groups:
            for off in g.get("promotionalOffers") or []:
                disc = (off.get("discountSetting") or {}).get("discountPercentage")
                if disc == 0:
                    matched_offer = off
                    break
            if matched_offer:
                break
        if not matched_offer:
            continue

        slug = _slug_from_element(el)
        url = f"{STORE}/zh-CN/p/{slug}" if slug else f"{STORE}/zh-CN/free-games"
        items = el.get("items") or []
        cid = items[0].get("id", "") if items else el.get("id", "")
        imgs = _extract_images(el.get("keyImages") or [])
        seller = (el.get("seller") or {}).get("name") or ""
        fmt_price = (
            (el.get("price") or {})
            .get("totalPrice", {})
            .get("fmtPrice", {})
            .get("originalPrice", "")
        )
        games.append(
            FreeGame(
                title=(el.get("title") or "").strip() or "未命名游戏",
                url=url,
                game_id=el.get("id") or cid or slug,
                start=(matched_offer.get("startDate") or "")[:16].replace("T", " "),
                end=(matched_offer.get("endDate") or "")[:16].replace("T", " "),
                namespace=el.get("namespace") or "",
                catalog_item_id=cid,
                description=(el.get("description") or "").strip(),
                developer=seller.strip(),
                original_price=fmt_price,
                cover_wide=imgs["wide"],
                cover_tall=imgs["tall"],
                screenshots=imgs["screenshots"],
                effective_date=(el.get("effectiveDate") or "")[:10],
                is_upcoming=upcoming,
            )
        )
    return games


def _profile_dir():
    d = store.DATA_DIR / "browser"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _redirect_temp() -> None:
    """把临时目录指到程序 data/tmp，避免系统 %TEMP% 不可写导致 Playwright 失败。"""
    tmp = store.DATA_DIR / "tmp"
    try:
        tmp.mkdir(parents=True, exist_ok=True)
        probe = tmp / ".wtest"
        probe.write_text("x", encoding="utf-8")
        probe.unlink(missing_ok=True)
        for k in ("TEMP", "TMP"):
            os.environ[k] = str(tmp)
    except OSError:
        pass


class Browser:
    """常驻浏览器会话，负责登录与领取。"""

    BUY_BTN = 'button[class*="sidebarBuyButton"]'
    LOADING_WORDS = ("正在载入", "载入中", "loading", "加载中")

    def __init__(self, headless: bool = False):
        from patchright.sync_api import sync_playwright

        _redirect_temp()
        self._pw = sync_playwright().start()
        channels = ["msedge", "chrome", None] if os.name == "nt" else ["chrome", "msedge", None]
        last_err = None
        self._ctx = None
        for ch in channels:
            try:
                kw = dict(
                    user_data_dir=str(_profile_dir()),
                    headless=headless,
                    locale="zh-CN",
                    args=["--disable-blink-features=AutomationControlled"],
                )
                if ch:
                    kw["channel"] = ch
                self._ctx = self._pw.chromium.launch_persistent_context(**kw)
                break
            except Exception as e:
                last_err = e
        if self._ctx is None:
            raise RuntimeError(f"无法启动浏览器（请安装 Edge 或 Chrome）: {last_err}")
        self.page = self._ctx.pages[0] if self._ctx.pages else self._ctx.new_page()

    def close(self) -> None:
        try:
            self._ctx.close()
        finally:
            self._pw.stop()

    def __enter__(self) -> "Browser":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def login_with_code(self, exchange_code: str) -> None:
        """兑换码登录，无需密码和验证码。"""
        self.page.goto(auth.browser_login_url(exchange_code), wait_until="domcontentloaded")
        self.page.wait_for_url(
            re.compile(r"store\.epicgames\.com|epicgames\.com/id"),
            timeout=30000,
        )

    def is_logged_in(self) -> bool:
        from patchright.sync_api import TimeoutError as PWTimeout

        try:
            self.page.goto(f"{STORE}/zh-CN/", wait_until="domcontentloaded")
            nav = self.page.locator("egs-navigation").first
            nav.wait_for(state="attached", timeout=15000)
            return str(nav.get_attribute("isloggedin") or "").lower() == "true"
        except PWTimeout:
            return False

    def display_name(self) -> str:
        from patchright.sync_api import TimeoutError as PWTimeout

        try:
            nav = self.page.locator("egs-navigation").first
            return nav.get_attribute("displayname") or ""
        except PWTimeout:
            return ""

    def find_buy_button(self, timeout_ms: int = 15000):
        selectors = [
            self.BUY_BTN,
            '[data-testid="purchase-cta-button"]',
            'button[class*="BuyButton"]',
        ]
        elapsed = 0
        step = 300
        while elapsed < timeout_ms:
            for sel in selectors:
                loc = self.page.locator(sel)
                if loc.count() > 0:
                    return loc.first
            self.page.wait_for_timeout(step)
            elapsed += step
        return None

    def wait_ready_label(self, btn, timeout_ms: int = 12000) -> str:
        elapsed = 0
        step = 300
        label = ""
        while elapsed < timeout_ms:
            try:
                label = (btn.inner_text() or "").strip()
            except Exception:
                label = ""
            if label and not any(w in label.lower() for w in self.LOADING_WORDS):
                return label
            self.page.wait_for_timeout(step)
            elapsed += step
        return label

    def claim(self, game: FreeGame, dry_run: bool = False) -> tuple[str, str]:
        """返回 (状态, 说明): claimed / owned / skipped / failed / dryrun。"""
        from patchright.sync_api import TimeoutError as PWTimeout

        self.page.goto(game.url, wait_until="domcontentloaded")
        self._dismiss_age_gate()
        btn = self.find_buy_button()
        if btn is None:
            return "failed", "未找到购买按钮"
        try:
            btn.wait_for(state="visible", timeout=10000)
        except PWTimeout:
            return "failed", "购买按钮不可见"

        label = self.wait_ready_label(btn)
        low = label.lower()
        if not label or any(w in low for w in self.LOADING_WORDS):
            return "failed", f"按钮一直停在加载态（{label}）"

        if any(w in low for w in ("在库中", "已在库", "in library", "owned")):
            return "owned", f"已在库（{label}）"

        if any(sym in label for sym in ("¥", "$", "€", "£")):
            return "skipped", f"当前非免费（{label}）"

        if dry_run:
            return "dryrun", f"预演：按钮={label}"

        if btn.get_attribute("disabled") is not None:
            return "skipped", f"按钮禁用（{label}）"

        btn.click()
        try:
            return self._finish_order()
        except PWTimeout as e:
            return "failed", f"下单超时: {e}"

    def _dismiss_age_gate(self) -> None:
        from patchright.sync_api import TimeoutError as PWTimeout

        for sel in (
            'button:has-text("继续")',
            'button:has-text("Continue")',
        ):
            try:
                loc = self.page.locator(sel)
                if loc.count() > 0:
                    loc.first.click(timeout=2000)
                    self.page.wait_for_timeout(500)
            except PWTimeout:
                pass

    def _finish_order(self) -> tuple[str, str]:
        from patchright.sync_api import TimeoutError as PWTimeout

        self.page.wait_for_selector("#webPurchaseContainer iframe", timeout=20000)
        frame = self.page.frame_locator("#webPurchaseContainer iframe")

        if frame.locator(':has-text("unavailable in your region")').count() > 0:
            return "skipped", "地区不可用"

        # EULA / 协议弹窗
        eula = frame.locator('button:has-text("我接受"), button:has-text("I Accept")')
        if eula.count() > 0:
            try:
                eula.first.click(timeout=3000)
                self.page.wait_for_timeout(400)
            except PWTimeout:
                pass

        order_btn = frame.locator('button:has-text("下订单"), button:has-text("Place Order")')
        order_btn.first.wait_for(state="visible", timeout=15000)
        order_btn.first.click()

        thanks = self.page.locator("text=感谢您的订单").or_(
            self.page.locator("text=Thanks for your order")
        )
        captcha = frame.locator("#h_captcha_challenge_checkout_free_prod iframe")
        try:
            thanks.first.wait_for(state="attached", timeout=25000)
            return "claimed", "已入库"
        except PWTimeout:
            if captcha.count() > 0:
                return "failed", "触发人机验证（hCaptcha），请手动完成"
            return "failed", "等待订单确认超时"
