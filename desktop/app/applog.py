"""日志：同时写界面与文件，按天切分，保留最近 14 天。"""

from __future__ import annotations

import logging
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

from . import store

_LOGGER_NAME = "epicclaimer"
_initialized = False


def log_dir() -> Path:
    d = store.DATA_DIR / "logs"
    d.mkdir(parents=True, exist_ok=True)
    return d


def setup(backup_count: int = 14) -> logging.Logger:
    """初始化文件日志。重复调用无副作用。"""
    global _initialized
    logger = logging.getLogger(_LOGGER_NAME)
    if _initialized:
        return logger
    logger.setLevel(logging.INFO)
    logger.propagate = False
    try:
        handler = TimedRotatingFileHandler(
            log_dir() / "run.log",
            when="midnight",
            interval=1,
            backupCount=backup_count,
            encoding="utf-8",
        )
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s [%(levelname)s] %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        logger.addHandler(handler)
    except OSError:
        pass
    _initialized = True
    return logger


def info(msg: str) -> None:
    setup().info(msg)


def error(msg: str) -> None:
    setup().error(msg)


def recent_lines(limit: int = 500) -> str:
    """读最近若干行日志，供界面查看。"""
    p = log_dir() / "run.log"
    if not p.exists():
        return ""
    try:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[-limit:])
    except OSError:
        return ""


def list_log_files() -> list[Path]:
    return sorted(log_dir().glob("run.log*"), reverse=True)
