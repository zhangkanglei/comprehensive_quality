# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "routers" / "org.py"
t = p.read_text(encoding="utf-8")
if "def _int(" not in t:
    old = '''def _require_org(user: User) -> None:'''
    new = '''def _int(value) -> int | None:
    """空字符串 / 非法值安全转 int。"""
    if value is None:
        return None
    s = str(value).strip()
    return int(s) if s.isdigit() else None


def _require_org(user: User) -> None:'''
    assert old in t
    t = t.replace(old, new, 1)
    p.write_text(t, encoding="utf-8")
    print("added _int")
else:
    print("_int already exists")
