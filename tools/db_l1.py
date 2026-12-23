# -*- coding: utf-8 -*-
from app.core.database import SessionLocal
from sqlalchemy import text

db = SessionLocal()
rows = db.execute(text(
    "select l1_name, count(*) from cq_evaluation_item group by l1_name order by 2 desc"
)).all()
for r in rows:
    print(r[0], r[1])

print("--- indicator l1 ---")
rows = db.execute(text(
    "select l1_name, count(*) from cq_indicator where level=1 group by l1_name"
)).all()
for r in rows:
    print(r[0], r[1])

print("--- indicator all l1 ---")
rows = db.execute(text(
    "select distinct l1_name from cq_indicator order by l1_name"
)).all()
for r in rows:
    print(r[0])
db.close()
