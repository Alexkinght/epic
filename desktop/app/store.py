"""账号库：凭据加密落盘、令牌缓存与原子写回。

完全兼容 v1.1.0 的 accounts.json 格式。
凭据（device auth secret）在 Windows 下使用 DPAPI 加密，绑定当前用户。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from . import auth

_APP_FOLDER = "Epic免费游戏领取"


def _writable(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_test"
        probe.write_text("1", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def _candidates() -> list[Path]:
    cands: list[Path] = []
    if getattr(sys, "frozen", False):
        cands.append(Path(sys.executable).parent / "data")
    else:
        cands.append(Path(__file__).resolve().parent.parent / "data")
    for env_key in ("LOCALAPPDATA", "APPDATA"):
        val = os.environ.get(env_key)
        if val:
            cands.append(Path(val) / _APP_FOLDER)
    cands.append(Path.home() / f".{_APP_FOLDER}")
    cands.append(Path(tempfile.gettempdir()) / _APP_FOLDER)
    return cands


def _base_dir() -> Path:
    cands = _candidates()
    for p in cands:
        if _writable(p):
            return p
    return cands[-1]


DATA_DIR = _base_dir()
ACCOUNTS_FILE = DATA_DIR / "accounts.json"


def _ensure_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _atomic_write(path: Path, text: str) -> None:
    _ensure_dir()
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp_name, path)
    except BaseException:
        if os.path.exists(tmp_name):
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
        raise


class Account:
    """一个账号的持久化记录。"""

    def __init__(self, data: dict):
        self._d = data

    @property
    def account_id(self) -> str:
        return self._d["account_id"]

    @property
    def display_name(self) -> str:
        return self._d.get("display_name") or self.account_id

    @property
    def alias(self) -> str:
        """备注。没手动设过就用注册邮箱，再退回显示名。"""
        return self._d.get("alias") or self.email or self.display_name

    @alias.setter
    def alias(self, v: str) -> None:
        self._d["alias"] = (v or "").strip()

    @property
    def email(self) -> str:
        return self._d.get("email", "")

    def set_email(self, email: str) -> None:
        self._d["email"] = email

    @property
    def library_count(self) -> int:
        return int(self._d.get("library_count", len(self.library)))

    def set_library_count(self, n: int) -> None:
        self._d["library_count"] = int(n)

    @property
    def library(self) -> list[dict]:
        return self._d.get("library", [])

    def set_library(self, items: list[dict]) -> None:
        self._d["library"] = items
        self._d["library_count"] = len(items)
        self._d["library_synced"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @property
    def library_synced(self) -> str:
        return self._d.get("library_synced", "")

    @property
    def last_claim(self) -> str:
        return self._d.get("last_claim", "")

    @property
    def last_result(self) -> str:
        return self._d.get("last_result", "")

    def set_result(self, result: str) -> None:
        self._d["last_result"] = result
        self._d["last_claim"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @property
    def has_device_auth(self) -> bool:
        return bool(self._d.get("device_auth_enc"))

    def save_device_auth(self, device_auth: dict) -> None:
        payload = json.dumps(
            {
                "accountId": device_auth["accountId"],
                "deviceId": device_auth["deviceId"],
                "secret": device_auth["secret"],
            }
        ).encode("utf-8")
        self._d["device_auth_enc"] = auth.dpapi_encrypt(payload).hex()

    def load_device_auth(self) -> dict:
        raw = bytes.fromhex(self._d["device_auth_enc"])
        return json.loads(auth.dpapi_decrypt(raw).decode("utf-8"))

    def get_access_token(self) -> str:
        """优先用缓存；过期或缺失则用 device auth 换新。"""
        exp = self._d.get("token_expires_at")
        tok = self._d.get("access_token")
        if tok and exp:
            try:
                if datetime.fromisoformat(exp) > datetime.now() + timedelta(minutes=2):
                    return tok
            except ValueError:
                pass
        if not self.has_device_auth:
            raise auth.EpicAuthError(f"账号 {self.alias} 没有永久凭据，需要重新授权一次")
        da = self.load_device_auth()
        t = auth.token_from_device(da["accountId"], da["deviceId"], da["secret"])
        self._cache_token(t)
        return self._d["access_token"]

    def _cache_token(self, t: dict) -> None:
        self._d["access_token"] = t["access_token"]
        expires_in = int(t.get("expires_in", 3600))
        self._d["token_expires_at"] = (
            datetime.now() + timedelta(seconds=expires_in)
        ).isoformat()
        if t.get("displayName"):
            self._d["display_name"] = t["displayName"]

    def to_dict(self) -> dict:
        return self._d


class AccountStore:
    def __init__(self, path: Path | None = None):
        self.path = path or ACCOUNTS_FILE
        self._accounts: list[Account] = []
        self._load()

    def _load(self) -> None:
        self._accounts = []
        if not self.path.exists():
            return
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            self._accounts = [Account(x) for x in data.get("accounts", []) if isinstance(x, dict)]
        except (json.JSONDecodeError, OSError):
            self._accounts = []

    def save(self) -> None:
        payload = {"accounts": [a.to_dict() for a in self._accounts]}
        _atomic_write(self.path, json.dumps(payload, ensure_ascii=False, indent=2))

    @property
    def accounts(self) -> list[Account]:
        return list(self._accounts)

    def get(self, account_id: str) -> Account | None:
        return next((a for a in self._accounts if a.account_id == account_id), None)

    def add_or_update(self, account_id: str, token: dict) -> Account:
        acc = self.get(account_id)
        if acc is None:
            acc = Account({"account_id": account_id, "display_name": token.get("displayName", "")})
            self._accounts.append(acc)
        acc._cache_token(token)
        return acc

    def remove(self, account_id: str) -> bool:
        before = len(self._accounts)
        self._accounts = [a for a in self._accounts if a.account_id != account_id]
        return len(self._accounts) < before
