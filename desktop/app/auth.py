"""Epic 账号认证：device auth 永久凭据 + 令牌续期。

首次授权用浏览器登录拿 authorization code，换出 token 后创建 device auth。
之后每次只用 device auth 换 token，再生成 exchange code 喂给浏览器登录。
"""

from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request

OAUTH = "https://account-public-service-prod03.ol.epicgames.com"
LAUNCHER_ID = "34a02cf8f4414e29b15921876da36f9a"
LAUNCHER_SECRET = "daafbccc737745039dffe53d94fc76cf"
CLIENT_ID = "3f69e56c7649492c8cc29f1af08a8a12"
CLIENT_SECRET = "b51ee9cb12234f50a69efa67ef53812e"
UA = "UELauncher/11.0.1-14907503+++Portal+Release-Live Windows/10.0.19041.1.256.64bit"


class EpicAuthError(Exception):
    pass


def _basic(cid: str, secret: str) -> str:
    raw = f"{cid}:{secret}".encode("utf-8")
    return "basic " + base64.b64encode(raw).decode("ascii")


def _request(
    url: str,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 20,
) -> dict:
    method = "POST" if data is not None else "GET"
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        raise EpicAuthError(f"HTTP {e.code}: {body}") from e
    except urllib.error.URLError as e:
        raise EpicAuthError(f"网络错误: {e.reason}") from e


def _token_request(client: str = "device", **params: str) -> dict:
    """client='device' 用 android 客户端，'launcher' 用启动器客户端。"""
    params.setdefault("token_type", "eg1")
    if client == "launcher":
        auth_hdr = _basic(LAUNCHER_ID, LAUNCHER_SECRET)
    else:
        auth_hdr = _basic(CLIENT_ID, CLIENT_SECRET)
    body = urllib.parse.urlencode(params).encode("utf-8")
    return _request(
        OAUTH + "/account/api/oauth/token",
        data=body,
        headers={
            "Authorization": auth_hdr,
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": UA,
        },
    )


def token_from_authorization_code(code: str) -> dict:
    """浏览器登录后拿到的 authorizationCode 换 token（含 refresh_token）。"""
    return _token_request(client="launcher", grant_type="authorization_code", code=code)


def token_from_refresh(refresh_token: str) -> dict:
    """刷新令牌。refresh_token 由启动器客户端签发，必须用它刷新。"""
    return _token_request(client="launcher", grant_type="refresh_token", refresh_token=refresh_token)


def token_from_exchange(exchange_code: str) -> dict:
    """用一次性兑换码换 token（带 deviceAuth 创建权限）。"""
    return _token_request(client="device", grant_type="exchange_code", exchange_code=exchange_code)


def token_from_device(account_id: str, device_id: str, secret: str) -> dict:
    """永久凭据换 token。不会过期，除非用户改密码或主动注销。"""
    return _token_request(
        client="device",
        grant_type="device_auth",
        account_id=account_id,
        device_id=device_id,
        secret=secret,
    )


def create_device_auth(access_token: str, account_id: str) -> dict:
    """创建永久凭据，返回 {accountId, deviceId, secret}。"""
    return _request(
        f"{OAUTH}/account/api/public/account/{account_id}/deviceAuth",
        data=b"{}",
        headers={
            "Authorization": f"bearer {access_token}",
            "Content-Type": "application/json",
            "User-Agent": UA,
        },
    )


def make_exchange_code(access_token: str) -> str:
    """生成一次性兑换码，供浏览器免密码登录。约 30 秒内有效。"""
    resp = _request(
        f"{OAUTH}/account/api/oauth/exchange",
        headers={
            "Authorization": f"bearer {access_token}",
            "User-Agent": UA,
        },
    )
    return resp["code"]


def token_from_launcher_exchange(access_token: str) -> dict:
    """换一个启动器客户端 token，用于查询游戏库 (library:public:items)。"""
    code = make_exchange_code(access_token)
    return _token_request(client="launcher", grant_type="exchange_code", exchange_code=code)


def browser_login_url(code: str) -> str:
    return f"https://www.epicgames.com/id/exchange?exchangeCode={code}"


# --- Windows DPAPI 加密 / 解密 ---
if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    class _BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    def _make_blob(data: bytes) -> _BLOB:
        buf = ctypes.create_string_buffer(data, len(data))
        return _BLOB(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))

    def dpapi_encrypt(data: bytes) -> bytes:
        in_blob = _make_blob(data)
        out_blob = _BLOB()
        ok = ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)
        )
        if not ok:
            raise OSError("CryptProtectData 失败")
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(out_blob.pbData)

    def dpapi_decrypt(data: bytes) -> bytes:
        in_blob = _make_blob(data)
        out_blob = _BLOB()
        ok = ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(in_blob), None, None, None, None, 0, ctypes.byref(out_blob)
        )
        if not ok:
            raise OSError("CryptUnprotectData 失败")
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(out_blob.pbData)
else:
    # 非 Windows 环境下的回退（供开发与测试）
    def dpapi_encrypt(data: bytes) -> bytes:
        return base64.b64encode(data)

    def dpapi_decrypt(data: bytes) -> bytes:
        return base64.b64decode(data)
