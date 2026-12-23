# -*- coding: utf-8 -*-
"""查看当前数据库中各表数据情况。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models import (
    ClassGroup, Evaluation, Grade, Indicator, Student, User,
)

db = SessionLocal()
for name, model in [("User", User), ("Grade", Grade), ("ClassGroup", ClassGroup),
                    ("Student", Student), ("Indicator", Indicator), ("Evaluation", Evaluation)]:
    try:
        n = db.scalar(select(func.count()).select_from(model))
        print(f"{name}: {n}")
    except Exception as e:
        print(f"{name}: ERROR {e}")

print("\n--- users ---")
for u in db.scalars(select(User).order_by(User.id)).all():
    print(u.id, u.username, u.real_name, u.role, u.status, u.department,
          getattr(u, "phone", None), getattr(u, "email", None))
db.close()
