"""账号备份与导入。

备份文件是 DPAPI 加密的凭据 + 元信息，
在同一台机器的同一 Windows 用户下可直接还原。
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .store import Account, AccountStore, _atomic_write

FORMAT = "epic-free-claimer-backup"
VERSION = 1


def export_accounts(
    store: AccountStore,
    path: Path,
    account_ids: list[str] | set[str] | None = None,
) -> int:
    """导出账号到备份文件，返回导出数量。"""
    accs = store.accounts
    if account_ids:
        id_set = set(account_ids)
        accs = [a for a in accs if a.account_id in id_set]
    payload = {
        "format": FORMAT,
        "version": VERSION,
        "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "accounts": [a.to_dict() for a in accs],
    }
    _atomic_write(path, json.dumps(payload, ensure_ascii=False, indent=2))
    return len(accs)


def import_accounts(store: AccountStore, path: Path) -> tuple[int, int, list[str]]:
    """导入备份，返回 (新增, 更新, 错误列表)。"""
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        return 0, 0, [f"读取失败: {e}"]

    if not isinstance(data, dict) or data.get("format") != FORMAT:
        return 0, 0, ["不是本工具的备份文件"]

    added = 0
    updated = 0
    for rec in data.get("accounts", []):
        if not isinstance(rec, dict) or not rec.get("account_id"):
            errors.append("跳过一条无 account_id 的记录")
            continue
        aid = rec["account_id"]
        existing = store.get(aid)
        if existing is None:
            store._accounts.append(Account(dict(rec)))
            added += 1
        else:
            keep_alias = existing.to_dict().get("alias")
            existing._d.update(rec)
            if keep_alias and not rec.get("alias"):
                existing._d["alias"] = keep_alias
            updated += 1

    store.save()
    return added, updated, errors
