# -*- coding: utf-8 -*-
"""统计服务：所有数字均来自真实点评记录，口径统一在此处定义。

统计口径：
- 被点评次数：有效点评记录（cq_evaluation）条数，一次点评可含多个行为指标。
- 表扬次数 / 待改进次数：按行为指标明细（cq_evaluation_item）计数。
- 小红花总数：明细 flowers 之和（待改进指标 flowers 恒为 0）。
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from sqlalchemy import distinct, func, select
from sqlalchemy.orm import Session

from app.models import (
    ClassGroup, Evaluation, EvaluationItem, EvaluationPhoto, Grade, Semester, Student,
)

PERIOD_LABELS = {"week": "本周", "month": "本月", "semester": "本学期", "custom": "自定义"}


def month_range(d: date) -> tuple[date, date]:
    start = d.replace(day=1)
    nxt = (start + timedelta(days=32)).replace(day=1)
    return start, nxt - timedelta(days=1)


def week_range(d: date) -> tuple[date, date]:
    start = d - timedelta(days=d.weekday())
    return start, start + timedelta(days=6)


def resolve_period(period: str, start: str | None = None, end: str | None = None,
                   semester: Semester | None = None) -> tuple[datetime, datetime, str]:
    today = date.today()
    if period == "semester" and semester:
        s, e = semester.start_date, semester.end_date
        label = f"{semester.name}（{s} ~ {e}）"
    elif period == "week":
        s, e = week_range(today)
        label = f"本周（{s} ~ {e}）"
    elif period == "custom" and start and end:
        s = date.fromisoformat(start)
        e = date.fromisoformat(end)
        label = f"{s} ~ {e}"
    else:
        s, e = month_range(today)
        label = f"本月（{s} ~ {e}）"
    return datetime.combine(s, time.min), datetime.combine(e, time.max), label


def current_semester(db: Session) -> Semester | None:
    return db.scalars(select(Semester).where(Semester.is_current == 1).limit(1)).first()


L1_ORDER = ["品德发展", "\u5b66\u4e1a\u53d1\u5c55", "\u8eab\u5fc3\u5065\u5eb7", "\u827a\u672f\u5ba1\u7f8e", "\u52b3\u52a8\u5b9e\u8df5"]


def _eval_ids_subquery(db: Session, start: datetime, end: datetime,
                       student_ids: list[int] | None = None,
                       class_ids: list[int] | None = None):
    stmt = select(Evaluation.id).where(
        Evaluation.status == 1,
        Evaluation.evaluated_at >= start,
        Evaluation.evaluated_at <= end,
    )
    if student_ids is not None:
        stmt = stmt.where(Evaluation.student_id.in_(student_ids or [-1]))
    if class_ids is not None:
        stmt = stmt.where(Evaluation.class_id.in_(class_ids or [-1]))
    return stmt


def student_stats(db: Session, student_id: int, start: datetime, end: datetime) -> dict:
    eval_ids = _eval_ids_subquery(db, start, end, student_ids=[student_id])

    base_eval = select(
        func.count(Evaluation.id),
        func.coalesce(func.sum(Evaluation.flowers), 0),
    ).where(
        Evaluation.student_id == student_id,
        Evaluation.status == 1,
        Evaluation.evaluated_at >= start,
        Evaluation.evaluated_at <= end,
    )
    eval_count, eval_flowers = db.execute(base_eval).one()

    base_item = (
        select(
            EvaluationItem.eval_type,
            func.count(EvaluationItem.id),
            func.coalesce(func.sum(EvaluationItem.flowers), 0),
        )
        .join(Evaluation, Evaluation.id == EvaluationItem.evaluation_id)
        .where(
            Evaluation.student_id == student_id,
            Evaluation.status == 1,
            Evaluation.evaluated_at >= start,
            Evaluation.evaluated_at <= end,
        )
        .group_by(EvaluationItem.eval_type)
    )
    praise = improve = 0
    flowers = 0
    for etype, cnt, fl in db.execute(base_item).all():
        if etype == "praise":
            praise += int(cnt)
        else:
            improve += int(cnt)
        flowers += int(fl or 0)
    if flowers == 0:
        flowers = int(eval_flowers or 0)

    item_total = praise + improve
    _l1_rows = {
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
        by_l1.append({"name": n, "count": c, "flowers": f})
    by_l2 = [
        {"name": n, "count": int(c), "flowers": int(f or 0)}
        for n, c, f in db.execute(
            select(EvaluationItem.l2_name, func.count(EvaluationItem.id),
                   func.coalesce(func.sum(EvaluationItem.flowers), 0))
            .join(Evaluation, Evaluation.id == EvaluationItem.evaluation_id)
            .where(Evaluation.student_id == student_id, Evaluation.status == 1,
                   Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
            .group_by(EvaluationItem.l2_name)
            .order_by(func.count(EvaluationItem.id).desc())
        ).all()
    ]
    by_l3 = [
        {"name": n, "count": int(c), "flowers": int(f or 0), "type": t}
        for n, c, f, t in db.execute(
            select(EvaluationItem.l3_name, func.count(EvaluationItem.id),
                   func.coalesce(func.sum(EvaluationItem.flowers), 0),
                   func.max(EvaluationItem.eval_type))
            .join(Evaluation, Evaluation.id == EvaluationItem.evaluation_id)
            .where(Evaluation.student_id == student_id, Evaluation.status == 1,
                   Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
            .group_by(EvaluationItem.l3_name)
            .order_by(func.count(EvaluationItem.id).desc())
        ).all()
    ]
    top_flower = max(by_l3, key=lambda x: (x["flowers"], x["count"]), default=None)
    top_count = by_l3[0] if by_l3 else None

    photo_count = db.scalar(
        select(func.count(EvaluationPhoto.id))
        .join(Evaluation, Evaluation.id == EvaluationPhoto.evaluation_id)
        .where(Evaluation.student_id == student_id, Evaluation.status == 1,
               Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
    ) or 0

    # 趋势：日粒度查询后在 Python 侧按时间跨度聚合（日/周/月）
    span_days = (end - start).days
    daily_rows = db.execute(
        select(func.date_format(Evaluation.evaluated_at, "%Y-%m-%d").label("d"),
               func.count(Evaluation.id),
               func.coalesce(func.sum(Evaluation.flowers), 0))
        .where(Evaluation.student_id == student_id, Evaluation.status == 1,
               Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
        .group_by("d").order_by("d")
    ).all()
    trend = _aggregate_trend([(d, c, f) for d, c, f in daily_rows], span_days, start, end)

    grade_avg = grade_average(db, student_id, start, end)

    return {
        "student_id": student_id,
        "evaluation_count": int(eval_count or 0),
        "total_evaluations": int(eval_count or 0),
        "total_flowers": flowers,
        "item_count": item_total,
        "praise_count": praise,
        "improve_count": improve,
        "flowers": flowers,
        "praise_ratio": round(praise * 100.0 / item_total, 1) if item_total else 0.0,
        "improve_ratio": round(improve * 100.0 / item_total, 1) if item_total else 0.0,
        "by_l1": by_l1,
        "by_l2": by_l2,
        "by_l3": by_l3,
        "top_flower": top_flower,
        "top_count": top_count,
        "top_l3": [x for x in by_l3[:5]],
        "photo_count": int(photo_count),
        "trend": trend,
        "trend_unit": "月" if span_days > 120 else "周",
        "grade_avg": grade_avg,
        "eval_ids": eval_ids,
    }


def grade_average(db: Session, student_id: int, start: datetime, end: datetime) -> dict:
    st = db.get(Student, student_id)
    if not st:
        return {"flowers": 0, "evaluations": 0, "praise": 0, "improve": 0, "students": 0}
    sids = list(db.scalars(select(Student.id).where(
        Student.grade_id == st.grade_id, Student.status == 1)))
    if not sids:
        return {"flowers": 0, "evaluations": 0, "praise": 0, "improve": 0, "students": 0}
    ev_count, fl = db.execute(
        select(func.count(Evaluation.id), func.coalesce(func.sum(Evaluation.flowers), 0))
        .where(Evaluation.student_id.in_(sids), Evaluation.status == 1,
               Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
    ).one()
    praise = db.scalar(
        select(func.count(EvaluationItem.id))
        .join(Evaluation, Evaluation.id == EvaluationItem.evaluation_id)
        .where(Evaluation.student_id.in_(sids), Evaluation.status == 1,
               EvaluationItem.eval_type == "praise",
               Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
    ) or 0
    improve = db.scalar(
        select(func.count(EvaluationItem.id))
        .join(Evaluation, Evaluation.id == EvaluationItem.evaluation_id)
        .where(Evaluation.student_id.in_(sids), Evaluation.status == 1,
               EvaluationItem.eval_type == "improve",
               Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
    ) or 0
    n = len(sids)
    return {
        "students": n,
        "flowers": round(float(fl or 0) / n, 1),
        "evaluations": round(float(ev_count or 0) / n, 1),
        "praise": round(praise / n, 1),
        "improve": round(improve / n, 1),
    }


def class_ranking(db: Session, class_ids: list[int], start: datetime, end: datetime) -> list[dict]:
    if not class_ids:
        return []
    rows = db.execute(
        select(
            Student.id, Student.name, Student.student_no, Student.avatar_path,
            func.count(distinct(Evaluation.id)),
            func.coalesce(func.sum(Evaluation.flowers), 0),
        )
        .join(Evaluation, Evaluation.student_id == Student.id)
        .where(Student.class_id.in_(class_ids), Student.status == 1,
               Evaluation.status == 1, Evaluation.evaluated_at >= start,
               Evaluation.evaluated_at <= end)
        .group_by(Student.id, Student.name, Student.student_no, Student.avatar_path)
        .order_by(func.coalesce(func.sum(Evaluation.flowers), 0).desc())
    ).all()
    return [
        {"id": r[0], "name": r[1], "student_no": r[2], "avatar": r[3],
         "evaluations": int(r[4]), "flowers": int(r[5] or 0)}
        for r in rows
    ]


def overview(db: Session, start: datetime, end: datetime,
             class_ids: list[int] | None = None) -> dict:
    stu_q = select(func.count(Student.id)).where(Student.status == 1)
    if class_ids is not None:
        stu_q = stu_q.where(Student.class_id.in_(class_ids or [-1]))
    student_count = db.scalar(stu_q) or 0

    ev_q = select(func.count(Evaluation.id), func.coalesce(func.sum(Evaluation.flowers), 0)).where(
        Evaluation.status == 1, Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)
    if class_ids is not None:
        ev_q = ev_q.where(Evaluation.class_id.in_(class_ids or [-1]))
    ev_count, flowers = db.execute(ev_q).one()

    item_q = (
        select(EvaluationItem.eval_type, func.count(EvaluationItem.id))
        .join(Evaluation, Evaluation.id == EvaluationItem.evaluation_id)
        .where(Evaluation.status == 1, Evaluation.evaluated_at >= start,
               Evaluation.evaluated_at <= end)
    )
    if class_ids is not None:
        item_q = item_q.where(Evaluation.class_id.in_(class_ids or [-1]))
    item_q = item_q.group_by(EvaluationItem.eval_type)
    praise = improve = 0
    for t, c in db.execute(item_q).all():
        if t == "praise":
            praise = int(c)
        else:
            improve = int(c)

    l1_q = (
        select(EvaluationItem.l1_name, func.count(EvaluationItem.id),
               func.coalesce(func.sum(EvaluationItem.flowers), 0))
        .join(Evaluation, Evaluation.id == EvaluationItem.evaluation_id)
        .where(Evaluation.status == 1, Evaluation.evaluated_at >= start,
               Evaluation.evaluated_at <= end)
    )
    if class_ids is not None:
        l1_q = l1_q.where(Evaluation.class_id.in_(class_ids or [-1]))
    l1_q = l1_q.group_by(EvaluationItem.l1_name).order_by(func.count(EvaluationItem.id).desc())
    by_l1 = [{"name": n, "count": int(c), "flowers": int(f or 0)}
             for n, c, f in db.execute(l1_q).all()]

    trend_q = select(
        func.date_format(Evaluation.evaluated_at, "%Y-%m-%d").label("d"),
        func.count(Evaluation.id),
        func.coalesce(func.sum(Evaluation.flowers), 0),
    ).where(Evaluation.status == 1, Evaluation.evaluated_at >= start,
            Evaluation.evaluated_at <= end)
    if class_ids is not None:
        trend_q = trend_q.where(Evaluation.class_id.in_(class_ids or [-1]))
    trend_q = trend_q.group_by("d").order_by("d")
    trend = [{"label": d, "count": int(c), "flowers": int(f or 0)}
             for d, c, f in db.execute(trend_q).all()]

    return {
        "student_count": int(student_count),
        "evaluation_count": int(ev_count or 0),
        "flowers": int(flowers or 0),
        "praise_count": praise,
        "improve_count": improve,
        "by_l1": by_l1,
        "trend": trend,
    }


def teacher_ranking(db: Session, start: datetime, end: datetime,
                    class_ids: list[int] | None = None, limit: int = 10) -> list[dict]:
    from app.models import User
    q = (
        select(User.id, User.real_name,
               func.count(Evaluation.id),
               func.coalesce(func.sum(Evaluation.flowers), 0))
        .join(Evaluation, Evaluation.teacher_id == User.id)
        .where(Evaluation.status == 1, Evaluation.evaluated_at >= start,
               Evaluation.evaluated_at <= end)
    )
    if class_ids is not None:
        q = q.where(Evaluation.class_id.in_(class_ids or [-1]))
    q = q.group_by(User.id, User.real_name).order_by(func.count(Evaluation.id).desc()).limit(limit)
    return [{"id": r[0], "name": r[1], "count": int(r[2]), "flowers": int(r[3] or 0)}
            for r in db.execute(q).all()]


def grade_summary(db: Session, grade_ids: list[int] | None, start: datetime, end: datetime) -> list[dict]:
    q = (
        select(Grade.id, Grade.name,
               func.count(distinct(Student.id)),
               func.count(Evaluation.id),
               func.coalesce(func.sum(Evaluation.flowers), 0))
        .select_from(Grade)
        .join(ClassGroup, ClassGroup.grade_id == Grade.id)
        .join(Student, Student.class_id == ClassGroup.id)
        .outerjoin(Evaluation, (Evaluation.student_id == Student.id)
                   & (Evaluation.status == 1)
                   & (Evaluation.evaluated_at >= start)
                   & (Evaluation.evaluated_at <= end))
        .where(Student.status == 1)
    )
    if grade_ids is not None:
        q = q.where(Grade.id.in_(grade_ids or [-1]))
    q = q.group_by(Grade.id, Grade.name).order_by(Grade.sort_order)
    return [{"id": r[0], "name": r[1], "students": int(r[2]), "evaluations": int(r[3]),
             "flowers": int(r[4] or 0)} for r in db.execute(q).all()]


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


def _aggregate_trend(rows, span_days: int, start=None, end=None) -> list[dict]:
    """把日粒度结果聚合成连续的日/周/月序列，缺失区间补 0。"""
    from collections import OrderedDict
    from datetime import date as _date, timedelta as _td

    data: dict[str, tuple[int, int]] = {}
    for d, c, f in rows:
        data[d] = (int(c), int(f or 0))

    def _sum(days: list[_date]) -> tuple[int, int]:
        c = f = 0
        for day in days:
            cc, ff = data.get(day.strftime("%Y-%m-%d"), (0, 0))
            c += cc
            f += ff
        return c, f

    if start is None or end is None:
        return [{"label": d[5:], "count": c, "flowers": f}
                for d, (c, f) in sorted(data.items())]

    first, last = start.date(), end.date()
    out: "OrderedDict[str, dict]" = OrderedDict()

    if span_days <= 45:
        cur = first
        while cur <= last:
            c, f = _sum([cur])
            out[cur.strftime("%m-%d")] = {"label": cur.strftime("%m-%d"), "count": c, "flowers": f}
            cur += _td(days=1)
    elif span_days <= 200:
        cur = first - _td(days=first.weekday())
        while cur <= last:
            c, f = _sum([cur + _td(days=i) for i in range(7)])
            out[cur.strftime("%m-%d")] = {"label": cur.strftime("%m-%d"), "count": c, "flowers": f}
            cur += _td(days=7)
    else:
        cur = first.replace(day=1)
        while cur <= last:
            if cur.month == 12:
                nxt = cur.replace(year=cur.year + 1, month=1)
            else:
                nxt = cur.replace(month=cur.month + 1)
            days = [cur + _td(days=i) for i in range((nxt - cur).days)]
            c, f = _sum(days)
            out[cur.strftime("%Y-%m")] = {"label": cur.strftime("%Y-%m"), "count": c, "flowers": f}
            cur = nxt
    return list(out.values())
