"""领取编排：遍历账号，逐个登录并领取免费游戏，同时生成游戏介绍与预览文件。"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Callable

from . import auth, claim, preview, store
from .claim import Browser, FreeGame, enrich_game_details, fetch_free_games
from .store import Account, AccountStore

Logger = Callable[[str], None]


@dataclass
class AccountResult:
    alias: str
    ok: bool = False
    detail: str = ""
    claimed: list[str] = field(default_factory=list)
    owned: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


def authorize_new_account(browser: Browser, log: Logger = print) -> Account:
    """首次授权：浏览器登录一次，换出永久凭据。"""
    log("清除浏览器中已有的登录状态...")
    _clear_login(browser)
    log("请在打开的浏览器中登录 Epic 账号（只需这一次）...")
    browser.page.goto("https://www.epicgames.com/id/login", wait_until="domcontentloaded")

    # 等待 EPIC_SSO cookie 出现（最长 5 分钟）
    logged = False
    for _ in range(300):
        try:
            cookies = browser._ctx.cookies()
            if any(c.get("name") == "EPIC_SSO" for c in cookies):
                logged = True
                break
        except Exception:
            pass
        browser.page.wait_for_timeout(1000)
    if not logged:
        raise auth.EpicAuthError("登录超时，未检测到登录状态")

    try:
        browser.page.wait_for_function(
            "() => !location.pathname.includes('/login')",
            timeout=30000,
        )
        browser.page.wait_for_load_state("domcontentloaded", timeout=15000)
    except Exception:
        pass

    log("已登录，正在换取授权码...")
    code = _get_authorization_code(browser)
    tok = auth.token_from_authorization_code(code)
    aid = tok["account_id"]
    at = tok["access_token"]
    dname = tok.get("displayName", aid)
    email = _get_account_email(at, aid)

    log(f"账号 {dname}（{email or aid}），创建永久凭据...")
    ex_code = auth.make_exchange_code(at)
    dev_tok = auth.token_from_exchange(ex_code)
    da = auth.create_device_auth(dev_tok["access_token"], aid)

    st = AccountStore()
    acc = st.add_or_update(aid, tok)
    acc.save_device_auth(da)
    if email:
        acc.set_email(email)
    st.save()
    log(f"永久凭据已保存：{acc.alias}")
    return acc


def _clear_login(browser: Browser) -> None:
    """清掉 Epic 域下的登录 cookie，保证下一个账号是全新登录。"""
    try:
        browser._ctx.clear_cookies(domain="epicgames.com")
    except Exception:
        try:
            browser._ctx.clear_cookies()
        except Exception:
            pass
    try:
        browser.page.goto("about:blank")
    except Exception:
        pass


def _get_account_email(access_token: str, account_id: str) -> str:
    """取账号注册邮箱，失败返回空串。"""
    try:
        req = urllib.request.Request(
            f"{auth.OAUTH}/account/api/public/account/{account_id}",
            headers={"Authorization": f"bearer {access_token}", "User-Agent": auth.UA},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
        return data.get("email") or ""
    except (urllib.error.URLError, json.JSONDecodeError, OSError):
        return ""


def _get_authorization_code(browser: Browser, retries: int = 5) -> str:
    """从已登录的浏览器会话里取出 authorization code。"""
    url = (
        "https://www.epicgames.com/id/api/redirect"
        f"?clientId={auth.LAUNCHER_ID}&responseType=code"
    )
    last_err = ""
    for attempt in range(retries):
        try:
            resp = browser._ctx.request.get(url, timeout=15000)
            if resp.status != 200:
                last_err = f"HTTP {resp.status}"
            else:
                data = json.loads(resp.text())
                if data.get("authorizationCode"):
                    return data["authorizationCode"]
                last_err = f"未返回 authorizationCode: {resp.text()[:120]}"
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
        browser.page.wait_for_timeout(1200)
    raise auth.EpicAuthError(f"取授权码失败（已重试 {retries} 次）：{last_err}")


def run_claims(
    dry_run: bool = False,
    log: Logger = print,
    only: str | None = None,
    selected: list[str] | set[str] | None = None,
    generate_preview: bool = True,
    progress_cb: Callable[[int, int, str], None] | None = None,
) -> tuple[list[AccountResult], preview.PreviewRecord | None]:
    """对选中账号执行领取，并自动生成本次领取的游戏介绍与预览文件。"""
    st = AccountStore()
    accs = st.accounts
    if selected:
        sel = set(selected)
        accs = [a for a in accs if a.account_id in sel]
    elif only:
        accs = [a for a in accs if a.account_id == only or a.alias == only]

    if not accs:
        log("没有可处理的账号")
        return [], None

    games = fetch_free_games()
    if not games:
        log("当前没有免费游戏")
        try:
            upcoming = claim.fetch_upcoming_games()
            if upcoming:
                log(
                    "  即将免费："
                    + "、".join(f"{g.title}（{g.start} 起）" for g in upcoming)
                )
        except Exception:
            pass
        return [], None

    # 补充平台、详细简介与预览截图
    for g in games:
        try:
            enrich_game_details(g)
        except Exception:
            pass

    log(f"免费游戏 {len(games)} 个：" + "、".join(g.title for g in games))
    log("平台：" + "；".join(f"{g.title}（{g.platform_label()}）" for g in games))
    for g in games:
        if g.description:
            short = g.description.replace("\n", " ")[:90]
            log(f"  简介 [{g.title}]：{short}{'…' if len(g.description) > 90 else ''}")

    results: list[AccountResult] = []
    total = len(accs)

    with Browser(headless=False) as browser:
        for idx, acc in enumerate(accs, 1):
            if progress_cb:
                progress_cb(idx - 1, total, f"正在处理 {acc.alias} ({idx}/{total})")
            log(f"\n=== {acc.alias} ===")
            res = AccountResult(alias=acc.alias)
            if not acc.has_device_auth:
                res.detail = "缺少永久凭据，需重新授权"
                log(f"  {res.detail}")
                results.append(res)
                continue

            try:
                _clear_login(browser)
                tok = acc.get_access_token()
                code = auth.make_exchange_code(tok)
                browser.login_with_code(code)
                if not browser.is_logged_in():
                    res.detail = "登录失败"
                    log(f"  {res.detail}")
                    results.append(res)
                    continue
                log("  登录成功")

                for g in games:
                    status, msg = browser.claim(g, dry_run=dry_run)
                    log(f"  [{status}] {g.title}: {msg}")
                    if status == "claimed":
                        res.claimed.append(g.title)
                    elif status == "owned":
                        res.owned.append(g.title)
                    elif status in ("skipped", "dryrun"):
                        res.skipped.append(f"{g.title}({msg})")

                res.ok = True
                parts = []
                if res.claimed:
                    parts.append(f"入库 {len(res.claimed)} 个")
                if res.owned:
                    parts.append(f"已在库 {len(res.owned)} 个")
                if res.skipped:
                    parts.append(f"跳过 {len(res.skipped)} 个")
                res.detail = "，".join(parts) if parts else "无变化"
                acc.set_result(res.detail)
                st.save()
            except Exception as e:
                res.detail = f"异常: {e}"
                log(f"  {res.detail}")
            results.append(res)

    if progress_cb:
        progress_cb(total, total, "正在生成游戏介绍与预览文件...")

    rec: preview.PreviewRecord | None = None
    if generate_preview and games:
        try:
            rec = preview.generate_claim_preview(
                games=games,
                results=results,
                mode="dryrun" if dry_run else "claim",
            )
            log(f"\n[预览文件已生成] HTML 报告：{rec.html_path}")
            log(f"[预览文件已生成] Markdown 介绍：{rec.md_path}")
        except Exception as e:
            log(f"[预览文件生成失败] {e}")

    return results, rec
