# -*- coding: utf-8 -*-
import io

p = "app/services/stats_service.py"
s = io.open(p, encoding="utf-8").read()

old = """    by_l1 = [
        {"name": n, "count": int(c), "flowers": int(f or 0)}
        for n, c, f in db.execute(
            select(EvaluationItem.l1_name, func.count(EvaluationItem.id),
                   func.coalesce(func.sum(EvaluationItem.flowers), 0))
            .join(Evaluation, Evaluation.id == EvaluationItem.evaluation_id)
            .where(Evaluation.student_id == student_id, Evaluation.status == 1,
                   Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
            .group_by(EvaluationItem.l1_name)
            .order_by(func.count(EvaluationItem.id).desc())
        ).all()
    ]"""
new = """    _l1_rows = {
        n: (int(c), int(f or 0))
        for n, c, f in db.execute(
            select(EvaluationItem.l1_name, func.count(EvaluationItem.id),
                   func.coalesce(func.sum(EvaluationItem.flowers), 0))
            .join(Evaluation, Evaluation.id == EvaluationItem.evaluation_id)
            .where(Evaluation.student_id == student_id, Evaluation.status == 1,
                   Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
            .group_by(EvaluationItem.l1_name)
        ).all()
    }
    by_l1 = []
    for n in L1_ORDER:
        c, f = _l1_rows.pop(n, (0, 0))
        by_l1.append({"name": n, "count": c, "flowers": f})
    for n, (c, f) in _l1_rows.items():
        by_l1.append({"name": n, "count": c, "flowers": f})"""
assert old in s
s = s.replace(old, new, 1)

# 确保 L1_ORDER 常量存在
if "L1_ORDER" not in s.split("def student_stats")[0]:
    anchor = 'def _eval_ids_subquery('
    assert anchor in s
    const = ('L1_ORDER = ["\\u5fb7\\u80b2\\u53d1\\u5c55", "\\u5b66\\u4e1a\\u53d1\\u5c55", '
             '"\\u8eab\\u5fc3\\u5065\\u5eb7", "\\u827a\\u672f\\u5ba1\\u7f8e", "\\u52b3\\u52a8\\u5b9e\\u8df5"]\n\n\n')
    s = s.replace(anchor, const + anchor, 1)
    print("const added")

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("student_stats by_l1 fixed")
