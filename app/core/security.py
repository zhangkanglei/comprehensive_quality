# -*- coding: utf-8 -*-
"""密码哈希与会话安全。使用 bcrypt（不依赖已从 Python 3.13 移除的 crypt 模块）。"""
from __future__ import annotations

import re
import secrets
from datetime import datetime, timedelta

import bcrypt

MAX_LOGIN_FAILS = 5
LOCK_MINUTES = 15


def hash_password(password: str) -> str:
    if not password or len(password) < 6:
        raise ValueError("密码长度至少 6 位")
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=12)).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    if not password or not hashed:
        return False
    try:
        return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def password_strength_ok(password: str) -> tuple[bool, str]:
    if len(password or "") < 8:
        return False, "密码至少 8 位"
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return False, "密码需同时包含字母和数字"
    return True, ""


def new_temp_password() -> str:
    return "Cq" + secrets.token_hex(4) + "8"


def now() -> datetime:
    return datetime.now()


def days_ago(n: int) -> datetime:
    return datetime.now() - timedelta(days=n)
