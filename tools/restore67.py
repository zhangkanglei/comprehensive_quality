# -*- coding: utf-8 -*-
"""恢复被误撤销的测试记录 id=67"""
from sqlalchemy import text
from app.core.database import SessionLocal

db = SessionLocal()
before = db.execute(text("SELECT id, status FROM cq_evaluation WHERE id=67")).all()
print("before:", before)
db.execute(text("UPDATE cq_evaluation SET status=1 WHERE id=67 AND status=2"))
db.commit()
after = db.execute(text("SELECT id, status FROM cq_evaluation WHERE id=67")).all()
print("after:", after)
