# -*- coding: utf-8 -*-
"""数据统计与学生成长分析页面。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import (
    PermissionError_, accessible_class_ids, accessible_grade_ids, can_manage_org,
)
from app.core.config import ROLE_TEACHER
from app.core.web import redirect, render
from app.models import ClassGroup, Evaluation, Grade, Student, User
from app.services import stats_service as st

router = APIRouter()


def _user(request: Request) -> User:
    u = getattr(request.state, "user", None)
    if not u:
        raise PermissionError_("请先登录")
    return u


def _period(request: Request, db: Session):
    period = request.query_params.get("period", "month")
    start = request.query_params.get("start", "")
    end = request.query_params.get("end", "")
    semester = st.current_semester(db)
    return st.resolve_period(period, start, end, semester), period, start, end, semester


@router.get("/statistics")
def statistics_page(request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    if user.role == ROLE_TEACHER:
        return redirect("/analysis")
    (sdt, edt, label), period, start, end, semester = _period(request, db)
    cids = accessible_class_ids(db, user)
    gids = accessible_grade_ids(db, user)
    data = st.overview(db, sdt, edt, cids)
    grades = st.grade_summary(db, gids, sdt, edt)
    ranking = st.teacher_ranking(db, sdt, edt, cids, limit=10)

    class_rows = []
    stmt = (select(ClassGroup, Grade.name,
                   select(func.count(Student.id)).where(
                       Student.class_id == ClassGroup.id, Student.status == 1).scalar_subquery())
            .join(Grade, Grade.id == ClassGroup.grade_id)
            .order_by(Grade.sort_order, ClassGroup.sort_order))
    if cids is not None:
        stmt = stmt.where(ClassGroup.id.in_(cids or [-1]))
    for c, gname, stu_count in db.execute(stmt).all():
        ev = db.scalar(select(func.count(Evaluation.id)).where(
            Evaluation.class_id == c.id, Evaluation.status == 1,
            Evaluation.evaluated_at >= sdt, Evaluation.evaluated_at <= edt)) or 0
        fl = db.scalar(select(func.coalesce(func.sum(Evaluation.flowers), 0)).where(
            Evaluation.class_id == c.id, Evaluation.status == 1,
            Evaluation.evaluated_at >= sdt, Evaluation.evaluated_at <= edt)) or 0
        class_rows.append({"id": c.id, "name": c.name, "grade": gname,
                           "students": int(stu_count or 0), "evaluations": int(ev),
                           "flowers": int(fl)})
    class_rows.sort(key=lambda x: x["flowers"], reverse=True)

    return render(request, "statistics.html", page_title="数据统计", data=data, grades=grades,
                  ranking=ranking, class_rows=class_rows, period=period, period_label=label,
                  start=start, end=end, semester=semester,
                  is_grade_admin=user.role == "grade_admin")


@router.get("/analysis")
def analysis_page(request: Request, class_id: str = "", db: Session = Depends(get_db)):
    user = _user(request)
    (sdt, edt, label), period, start, end, semester = _period(request, db)
    cids = accessible_class_ids(db, user)

    stmt = (select(ClassGroup, Grade.name)
            .join(Grade, Grade.id == ClassGroup.grade_id)
            .order_by(Grade.sort_order, ClassGroup.sort_order))
    if cids is not None:
        stmt = stmt.where(ClassGroup.id.in_(cids or [-1]))
    classes = db.execute(stmt).all()
    cid = int(class_id) if class_id.isdigit() else (classes[0][0].id if classes else None)
    if cid and cids is not None and cid not in cids:
        raise PermissionError_("无权查看该班级")

    cls = db.get(ClassGroup, cid) if cid else None
    grade = db.get(Grade, cls.grade_id) if cls else None
    ranking = st.class_ranking(db, [cid] if cid else [], sdt, edt)
    data = st.overview(db, sdt, edt, [cid] if cid else [])
    students = db.scalars(select(Student).where(
        Student.class_id == cid, Student.status == 1).order_by(Student.student_no)).all() if cid else []

    return render(request, "analysis.html", page_title="学生成长分析", classes=classes,
                  cls=cls, grade=grade, class_id=cid, ranking=ranking, data=data,
                  students=students, period=period, period_label=label,
                  start=start, end=end, semester=semester)


@router.get("/analysis/student/{student_id}")
def student_analysis(request: Request, student_id: int, db: Session = Depends(get_db)):
    user = _user(request)
    s = db.get(Student, student_id)
    if not s:
        raise PermissionError_("学生不存在")
    cids = accessible_class_ids(db, user)
    if cids is not None and s.class_id not in cids:
        raise PermissionError_("无权查看该学生")
    (sdt, edt, label), period, start, end, semester = _period(request, db)
    data = st.student_stats(db, student_id, sdt, edt)
    data.pop("eval_ids", None)
    cls = db.get(ClassGroup, s.class_id)
    grade = db.get(Grade, s.grade_id)
    records = db.execute(
        select(Evaluation, User.real_name)
        .join(User, User.id == Evaluation.teacher_id)
        .where(Evaluation.student_id == student_id, Evaluation.status == 1,
               Evaluation.evaluated_at >= sdt, Evaluation.evaluated_at <= edt)
        .order_by(Evaluation.evaluated_at.desc()).limit(30)
    ).all()
    from app.models import EvaluationItem
    items_map = {}
    if records:
        ids = [r[0].id for r in records]
        for it in db.scalars(select(EvaluationItem).where(EvaluationItem.evaluation_id.in_(ids))):
            items_map.setdefault(it.evaluation_id, []).append(it)
    return render(request, "student_analysis.html", page_title=f"{s.name} · 成长分析",
                  s=s, cls=cls, grade=grade, data=data, records=records, items_map=items_map,
                  period=period, period_label=label, start=start, end=end,
                  semester=semester, can_manage=can_manage_org(user))
