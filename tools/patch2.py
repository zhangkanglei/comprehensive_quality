# -*- coding: utf-8 -*-
from pathlib import Path

base = Path(__file__).resolve().parent.parent

p = base / "app" / "services" / "stats_service.py"
t = p.read_text(encoding="utf-8")
old = '''    return {
        "student_id": student_id,
        "evaluation_count": int(eval_count or 0),'''
new = '''    return {
        "student_id": student_id,
        "evaluation_count": int(eval_count or 0),
        "total_evaluations": int(eval_count or 0),
        "total_flowers": flowers,'''
assert old in t
t = t.replace(old, new)

old2 = '''        "top_flower": top_flower,
        "top_count": top_count,'''
new2 = '''        "top_flower": top_flower,
        "top_count": top_count,
        "top_l3": [x for x in by_l3[:5]],'''
assert old2 in t
t = t.replace(old2, new2)

# 追加按学生汇总红花的函数
t += '''

def flowers_by_students(db: Session, student_ids: list[int], start: datetime,
                        end: datetime) -> dict[int, int]:
    if not student_ids:
        return {}
    rows = db.execute(
        select(Evaluation.student_id, func.coalesce(func.sum(Evaluation.flowers), 0))
        .where(Evaluation.student_id.in_(student_ids), Evaluation.status == 1,
               Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
        .group_by(Evaluation.student_id)
    ).all()
    return {int(sid): int(fl or 0) for sid, fl in rows}
'''
p.write_text(t, encoding="utf-8")

p2 = base / "app" / "services" / "pdf_service.py"
t2 = p2.read_text(encoding="utf-8")
old3 = '''    stats = st.student_stats(db, student.id, start, end)
    eval_ids = stats.pop("eval_ids", [])

    rows = db.execute('''
new3 = '''    stats = st.student_stats(db, student.id, start, end)
    stats.pop("eval_ids", None)

    rows = db.execute('''
assert old3 in t2
t2 = t2.replace(old3, new3)

old4 = '''        .order_by(Evaluation.evaluated_at.desc())).scalars().all()
    items_map'''
new4 = '''        .order_by(Evaluation.evaluated_at.desc())).scalars().all()
    eval_ids = [ev.id for ev in rows]
    items_map'''
assert old4 in t2
t2 = t2.replace(old4, new4)
p2.write_text(t2, encoding="utf-8")
print("patched stats_service & pdf_service")
