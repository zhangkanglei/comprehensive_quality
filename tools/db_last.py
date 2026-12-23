# -*- coding: utf-8 -*-
from sqlalchemy import text
from app.core.database import SessionLocal

db = SessionLocal()
print("eval 60-70:")
for r in db.execute(text("SELECT id, student_id, teacher_id, eval_type, status, evaluated_at FROM cq_evaluation WHERE id BETWEEN 60 AND 70 ORDER BY id")).all():
    print(" ", r)
print("items 65-68:")
for r in db.execute(text("SELECT id, evaluation_id, indicator_id, eval_type, flowers FROM cq_evaluation_item WHERE evaluation_id BETWEEN 65 AND 68 ORDER BY evaluation_id, id")).all():
    print(" ", r)
print("indicator sample:", db.execute(text("SELECT id, name, eval_type, default_flowers, level FROM cq_indicator WHERE id IN (1,2,78)")).all())
