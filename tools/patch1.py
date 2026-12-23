# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "routers" / "settings.py"
t = p.read_text(encoding="utf-8")
old = '''    s = _school(db)
    setattr(s, f"{kind}_path", f"brand/{name}")'''
new = '''    s = _school(db)
    field = {"logo": "logo_path", "cover_bg": "cover_bg",
             "back_cover_bg": "back_cover_bg", "message_bg": "message_bg"}[kind]
    setattr(s, field, f"brand/{name}")'''
assert old in t
p.write_text(t.replace(old, new), encoding="utf-8")

p2 = Path(__file__).resolve().parent.parent / "app" / "routers" / "media.py"
t2 = p2.read_text(encoding="utf-8")
old2 = "    if target.parts[len(base.parts)] not in ALLOWED_DIRS:"
new2 = ("    if len(target.parts) <= len(base.parts) or "
        "target.parts[len(base.parts)] not in ALLOWED_DIRS:")
assert old2 in t2
p2.write_text(t2.replace(old2, new2), encoding="utf-8")
print("patched ok")
