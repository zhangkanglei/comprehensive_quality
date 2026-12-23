# -*- coding: utf-8 -*-
from pathlib import Path

root = Path(__file__).resolve().parent.parent

# ---------- 1) stats_service: 趋势改为日粒度查询 + Python 聚合 ----------
p = root / "app" / "services" / "stats_service.py"
t = p.read_text(encoding="utf-8")

old = '''    # 趋势：跨度超过 120 天按月，否则按周
    span_days = (end - start).days
    if span_days > 120:
        fmt = "%Y-%m"
    else:
        fmt = "%x-W%v"
    trend_rows = db.execute(
        select(func.date_format(Evaluation.evaluated_at, fmt).label("bucket"),
               func.count(Evaluation.id),
               func.coalesce(func.sum(Evaluation.flowers), 0))
        .where(Evaluation.student_id == student_id, Evaluation.status == 1,
               Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
        .group_by("bucket").order_by("bucket")
    ).all()
    trend = [{"label": b, "count": int(c), "flowers": int(f or 0)} for b, c, f in trend_rows]'''

new = '''    # 趋势：日粒度查询后在 Python 侧按时间跨度聚合（日/周/月）
    span_days = (end - start).days
    daily_rows = db.execute(
        select(func.date_format(Evaluation.evaluated_at, "%Y-%m-%d").label("d"),
               func.count(Evaluation.id),
               func.coalesce(func.sum(Evaluation.flowers), 0))
        .where(Evaluation.student_id == student_id, Evaluation.status == 1,
               Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
        .group_by("d").order_by("d")
    ).all()
    trend = _aggregate_trend([(d, c, f) for d, c, f in daily_rows], span_days)'''

assert old in t, "trend block not found"
t = t.replace(old, new, 1)

# 追加聚合函数
if "def _aggregate_trend(" not in t:
    t = t.rstrip() + '''


def _aggregate_trend(rows, span_days: int) -> list[dict]:
    """把日粒度结果按跨度聚合成日/周/月序列。"""
    from collections import OrderedDict
    from datetime import date as _date

    if span_days <= 45:
        return [{"label": d[5:], "count": int(c), "flowers": int(f or 0)}
                for d, c, f in rows]

    buckets: OrderedDict[str, dict] = OrderedDict()
    for d, c, f in rows:
        try:
            dt = _date.fromisoformat(d)
        except ValueError:
            continue
        if span_days <= 200:
            key_dt = dt - timedelta(days=dt.weekday())
            label = key_dt.strftime("%m-%d")
        else:
            label = dt.strftime("%Y-%m")
        cur = buckets.setdefault(label, {"label": label, "count": 0, "flowers": 0})
        cur["count"] += int(c)
        cur["flowers"] += int(f or 0)
    return list(buckets.values())
'''
p.write_text(t, encoding="utf-8")

# ---------- 2) pdf_service: 雷达固定五育维度 ----------
p2 = root / "app" / "services" / "pdf_service.py"
t2 = p2.read_text(encoding="utf-8")
old2 = '''        "radar": {
            "labels": [x["name"] for x in stats["by_l1"]],
            "values": [x["count"] for x in stats["by_l1"]],
        },'''
new2 = '''        "radar": _radar_data(stats["by_l1"]),'''
assert old2 in t2, "radar block not found"
t2 = t2.replace(old2, new2, 1)

if "_FIVE_DIMENSIONS" not in t2:
    t2 = t2.replace(
        "PDF_ENV",
        '''_FIVE_DIMENSIONS = ["品德发展", "学业发展", "身心健康", "艺术审美", "劳动实践"]


def _radar_data(by_l1: list[dict]) -> dict:
    """五育维度固定，缺失补 0，保证雷达图始终为五边形。"""
    mapping = {x["name"]: x["count"] for x in by_l1}
    labels = list(_FIVE_DIMENSIONS) + [k for k in mapping if k not in _FIVE_DIMENSIONS]
    return {"labels": labels, "values": [mapping.get(k, 0) for k in labels]}


PDF_ENV''',
        1,
    )
p2.write_text(t2, encoding="utf-8")

print("patched stats trend + radar")
