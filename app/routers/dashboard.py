# -*- coding: utf-8 -*-
"""工作台：管理员 / 年级管理员 / 教师三种视图。"""
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import ROLE_GRADE, ROLE_TEACHER
from app.core.database import get_db
from app.core.permissions import accessible_class_ids, accessible_grade_ids, is_admin
from app.core.web import redirect, render
from app.models import ClassGroup, Evaluation, Grade, Student, Teaching, User
from app.services import stats_service as st

router = APIRouter()


@router.get("/")
def home(request: Request, db: Session = Depends(get_db)):
    user = getattr(request.state, "user", None)
    if not user:
        return redirect("/login")

    semester = st.current_semester(db)
    start, end, label = st.resolve_period("month", semester=semester)
    class_ids = accessible_class_ids(db, user)
    grade_ids = accessible_grade_ids(db, user)

    if is_admin(user) or user.role == ROLE_GRADE:
        data = st.overview(db, start, end, class_ids)
        ranking = st.teacher_ranking(db, start, end, class_ids)
        grades = st.grade_summary(db, grade_ids, start, end)
        teacher_count = db.scalar(select(func.count(User.id)).where(User.status == 1)) or 0
        grade_count = db.scalar(select(func.count(Grade.id))) or 0
        class_count = db.scalar(select(func.count(ClassGroup.id))) or 0
        if class_ids is not None:
            teacher_count = db.scalar(
                select(func.count(func.distinct(Teaching.teacher_id)))
                .where(Teaching.class_id.in_(class_ids or [-1]))) or 0
            class_count = len(class_ids)
            grade_count = len(grade_ids or [])
        recent = db.execute(
            select(Evaluation, Student.name, User.real_name)
            .join(Student, Student.id == Evaluation.student_id)
            .join(User, User.id == Evaluation.teacher_id)
            .where(Evaluation.status == 1)
            .order_by(Evaluation.evaluated_at.desc()).limit(8)
        ).all()
        return render(
            request, "dashboard_admin.html", page_title="工作台",
            period_label=label, data=data, ranking=ranking, grades=grades,
            teacher_count=teacher_count, grade_count=grade_count,
            class_count=class_count, recent=recent, semester=semester,
            is_grade_admin=user.role == ROLE_GRADE,
        )

    # 教师工作台
    classes = db.execute(
        select(ClassGroup, Grade.name, Teaching.is_head_teacher,
               select(func.count(Student.id)).where(
                   Student.class_id == ClassGroup.id, Student.status == 1).scalar_subquery())
        .join(Grade, Grade.id == ClassGroup.grade_id)
        .join(Teaching, Teaching.class_id == ClassGroup.id)
        .where(Teaching.teacher_id == user.id, ClassGroup.status == 1)
        .order_by(Grade.sort_order, ClassGroup.sort_order)
    ).all()

    my_class_ids = [c[0].id for c in classes]
    my_students = db.scalars(
        select(Student).where(Student.class_id.in_(my_class_ids or [-1]),
                              Student.status == 1).order_by(Student.student_no)
    ).all() if my_class_ids else []

    month_ev = db.scalar(
        select(func.count(Evaluation.id)).where(
            Evaluation.teacher_id == user.id, Evaluation.status == 1,
            Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)) or 0
    class_flowers = db.scalar(
        select(func.coalesce(func.sum(Evaluation.flowers), 0)).where(
            Evaluation.class_id.in_(my_class_ids or [-1]), Evaluation.status == 1,
            Evaluation.evaluated_at >= start, Evaluation.evaluated_at <= end)) or 0
    recent = db.execute(
        select(Evaluation, Student.name, Student.avatar_path)
        .join(Student, Student.id == Evaluation.student_id)
        .where(Evaluation.teacher_id == user.id, Evaluation.status == 1)
        .order_by(Evaluation.evaluated_at.desc()).limit(10)
    ).all()

    return render(
        request, "dashboard_teacher.html", page_title="工作台",
        classes=classes, students=my_students, month_evaluations=month_ev,
        class_flowers=int(class_flowers), recent=recent, period_label=label,
        semester=semester,
    )
