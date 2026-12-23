# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "routers" / "org.py"
t = p.read_text(encoding="utf-8")

# 1) 正常导入 Semester / EvaluationItem
old_imp = "from app.models import ("
assert old_imp in t, "import block not found"
t = t.replace(old_imp, "from app.models import (\n    Semester, EvaluationItem,", 1)

# 2) 替换 __import__ 写法
old_sem = '''    semester = db.scalars(select(__import__("app.models", fromlist=["Semester"]).Semester)
                          .where(__import__("app.models", fromlist=["Semester"]).Semester.is_current == 1)).first()'''
new_sem = '''    semester = db.scalars(select(Semester).where(Semester.is_current == 1)).first()'''
assert old_sem in t, "semester lookup not found"
t = t.replace(old_sem, new_sem, 1)

# 3) 组装带 items 的记录
old_rec = '''    records = db.execute(
        select(Evaluation, User.real_name)
        .join(User, User.id == Evaluation.teacher_id)
        .where(Evaluation.student_id == student_id, Evaluation.status == 1)
        .order_by(Evaluation.evaluated_at.desc()).limit(20)
    ).all()'''
new_rec = '''    ev_rows = db.execute(
        select(Evaluation, User.real_name)
        .join(User, User.id == Evaluation.teacher_id)
        .where(Evaluation.student_id == student_id, Evaluation.status == 1)
        .order_by(Evaluation.evaluated_at.desc()).limit(20)
    ).all()
    records = []
    for ev, tname in ev_rows:
        items = db.scalars(select(EvaluationItem).where(
            EvaluationItem.evaluation_id == ev.id)).all()
        records.append({"items": items, "comment": ev.comment, "evaluated_at": ev.evaluated_at,
                        "teacher_name": tname, "flowers": ev.flowers, "eval_type": ev.eval_type})'''
assert old_rec in t, "records query not found"
t = t.replace(old_rec, new_rec, 1)

p.write_text(t, encoding="utf-8")
print("student_detail patched")
