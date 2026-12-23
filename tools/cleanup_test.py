# -*- coding: utf-8 -*-
"""清理自动化测试产生的点评记录（484/485/486），保留 seed 数据"""
from sqlalchemy import text
from app.core.database import SessionLocal

IDS = (484, 485, 486)
db = SessionLocal()

rows = db.execute(text(
    "SELECT id, student_id, comment, status FROM cq_evaluation WHERE id IN :ids"
).bindparams(ids=IDS)).all()
print("to delete:", rows)

# 仅删除确认属于测试的记录
targets = [r[0] for r in rows if r[2] and ("E2E" in r[2] or "课堂表现积极，主动帮助同学" in r[2])]
print("confirmed test ids:", targets)

for eid in targets:
    db.execute(text("DELETE FROM cq_evaluation_item WHERE evaluation_id=:i"), {"i": eid})
    db.execute(text("DELETE FROM cq_evaluation_photo WHERE evaluation_id=:i"), {"i": eid})
    db.execute(text("DELETE FROM cq_evaluation WHERE id=:i"), {"i": eid})
db.commit()

left = db.execute(text("SELECT COUNT(*) FROM cq_evaluation")).scalar()
print("remaining evaluations:", left)
