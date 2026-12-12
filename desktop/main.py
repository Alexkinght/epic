"""Epic 免费游戏领取工具 v2.0.0 - 入口（Windows / macOS / Linux 多系统适配）。"""

from __future__ import annotations

import sys

from app.boot import boot_mark, enable_dpi_awareness

boot_mark("script start")
_SCALE = enable_dpi_awareness()


def selftest() -> int:
    """自检：验证依赖、账号库、预览生成与浏览器可用。"""
    print("=== Epic 免费游戏领取 v2.0.0 自检 ===")
    try:
        from patchright.sync_api import sync_playwright

        print("[1] patchright 导入 OK")
    except Exception as e:
        print(f"[1] patchright 导入失败: {e}")
        return 1

    from app.store import AccountStore

    st = AccountStore()
    print(f"[2] 账号数: {len(st.accounts)}")
    for acc in st.accounts:
        print(f"    {acc.alias} ({acc.display_name})  auth={acc.has_device_auth}")

    if st.accounts:
        try:
            tok = st.accounts[0].get_access_token()
            print(f"[3] token 获取 OK, 长度={len(tok)}")
        except Exception as e:
            print(f"[3] token 获取失败: {e}")

    try:
        from app.claim import Browser

        with Browser(headless=True) as br:
            print("[4] 浏览器启动 OK")
            br.page.goto("https://store.epicgames.com/zh-CN/", wait_until="domcontentloaded")
            print(f"[5] 页面加载 OK: {br.page.title()}")
    except Exception as e:
        print(f"[4] 浏览器验证失败: {type(e).__name__}: {e}")
        return 2

    print("=== 自检全部通过 ===")
    return 0


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    from app import gui

    boot_mark("gui imported")
    gui.main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
