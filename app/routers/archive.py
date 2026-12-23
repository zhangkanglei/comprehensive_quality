# -*- coding: utf-8 -*-
"""成长档案：评语维护、在线预览、单份 PDF、批量导出。"""
from __future__ import annotations

import io
import zipfile
from datetime import date, datetime, time
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import (
    PermissionError_, accessible_class_ids, assert_class, can_evaluate_class, can_export_archive,
)
from app.core.web import flash, redirect, render
from app.models import ArchiveComment, ClassGroup, Grade, Semester, Student, User
from app.services import pdf_service, stats_service as st
from app.services.audit import log

router = APIRouter()


def _user(request: Request) -> User:
    u = getattr(request.state, "user", None)
    if not u:
        raise PermissionError_("请先登录")
    return u


def _range(start: str, end: str, semester: Semester | None):
    if start and end:
        try:
            return (datetime.combine(date.fromisoformat(start), time.min),
                    datetime.combine(date.fromisoformat(end), time.max))
        except ValueError:
            pass
    sdt, edt, _ = st.resolve_period("semester", semester=semester)
    return sdt, edt


def _classes(db: Session, user: User):
    cids = accessible_class_ids(db, user)
    stmt = (select(ClassGroup, Grade.name)
            .join(Grade, Grade.id == ClassGroup.grade_id)
            .order_by(Grade.sort_order, ClassGroup.sort_order))
    if cids is not None:
        stmt = stmt.where(ClassGroup.id.in_(cids or [-1]))
    return db.execute(stmt).all()


@router.get("/archives")
def archives_page(request: Request, class_id: str = "", semester_id: str = "",
                  start: str = "", end: str = "", db: Session = Depends(get_db)):
    user = _user(request)
    if not can_export_archive(user):
        raise PermissionError_("无权访问成长档案")
    classes = _classes(db, user)
    cid = int(class_id) if class_id.isdigit() else (classes[0][0].id if classes else None)
    if cid:
        assert_class(db, user, cid)

    semesters = db.scalars(select(Semester).order_by(Semester.start_date.desc())).all()
    sem = db.get(Semester, int(semester_id)) if semester_id.isdigit() else st.current_semester(db)
    sdt, edt = _range(start, end, sem)

    students = []
    comments = {}
    flowers = {}
    if cid:
        students = db.scalars(select(Student).where(
            Student.class_id == cid, Student.status == 1).order_by(Student.student_no)).all()
        if students:
            sids = [s.id for s in students]
            rows = db.scalars(select(ArchiveComment).where(
                ArchiveComment.student_id.in_(sids),
                ArchiveComment.semester_id == (sem.id if sem else -1))).all()
            comments = {c.student_id: c for c in rows}
            flowers = st.flowers_by_students(db, sids, sdt, edt)

    cls = db.get(ClassGroup, cid) if cid else None
    grade = db.get(Grade, cls.grade_id) if cls else None
    return render(request, "archives.html", page_title="成长档案", classes=classes, cls=cls,
                  grade=grade, class_id=cid, students=students, comments=comments,
                  flowers=flowers, semesters=semesters, semester=sem, start=start, end=end,
                  period=f"{sdt:%Y-%m-%d} ~ {edt:%Y-%m-%d}")


@router.post("/archives/comment")
def save_comment(request: Request, student_id: int = Form(...), semester_id: str = Form(""),
                 teacher_comment: str = Form(""), self_comment: str = Form(""),
                 parent_comment: str = Form(""), db: Session = Depends(get_db)):
    user = _user(request)
    s = db.get(Student, student_id)
    if not s:
        flash(request, "学生不存在", "danger")
        return redirect("/archives")
    assert_class(db, user, s.class_id)
    sem_id = int(semester_id) if semester_id.isdigit() else None
    c = db.scalars(select(ArchiveComment).where(
        ArchiveComment.student_id == student_id,
        ArchiveComment.semester_id == (sem_id or -1))).first()
    if not c:
        c = ArchiveComment(student_id=student_id, semester_id=sem_id)
        db.add(c)
    c.teacher_comment = teacher_comment.strip() or None
    c.self_comment = self_comment.strip() or None
    c.parent_comment = parent_comment.strip() or None
    c.teacher_name = user.real_name
    c.teacher_comment_at = datetime.now()
    log(db, user, "archive_comment", "student", student_id, "保存成长档案评语")
    db.commit()
    flash(request, f"已保存 {s.name} 的档案评语", "success")
    return redirect(request.headers.get("referer") or "/archives")


@router.get("/archives/preview/{student_id}")
def preview(request: Request, student_id: int, semester_id: str = "",
            start: str = "", end: str = "", db: Session = Depends(get_db)):
    user = _user(request)
    s = db.get(Student, student_id)
    if not s:
        raise PermissionError_("学生不存在")
    assert_class(db, user, s.class_id)
    sem = db.get(Semester, int(semester_id)) if semester_id.isdigit() else st.current_semester(db)
    sdt, edt = _range(start, end, sem)
    ctx = pdf_service.build_context(db, s, sdt, edt, sem)
    return HTMLResponse(pdf_service.render_html(ctx))


@router.get("/archives/pdf/{student_id}")
async def download_pdf(request: Request, student_id: int, semester_id: str = "",
                       start: str = "", end: str = "", db: Session = Depends(get_db)):
    user = _user(request)
    s = db.get(Student, student_id)
    if not s:
        raise PermissionError_("学生不存在")
    assert_class(db, user, s.class_id)
    sem = db.get(Semester, int(semester_id)) if semester_id.isdigit() else st.current_semester(db)
    sdt, edt = _range(start, end, sem)
    pdf = await pdf_service.build_pdf(db, s, sdt, edt, sem)
    log(db, user, "archive_pdf", "student", student_id,
        f"导出成长档案 PDF（{sdt:%Y-%m-%d}~{edt:%Y-%m-%d}）", commit=True)
    fname = pdf_service.archive_filename(s)
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition":
                             f"attachment; filename=archive.pdf; filename*=UTF-8''{quote(fname)}"})


@router.post("/archives/batch")
async def batch_export(request: Request, class_id: int = Form(...), semester_id: str = Form(""),
                       start: str = Form(""), end: str = Form(""), mode: str = Form("zip"),
                       student_ids: list[int] = Form([]), db: Session = Depends(get_db)):
    user = _user(request)
    if not can_export_archive(user):
        raise PermissionError_("无权批量导出档案")
    assert_class(db, user, class_id)
    stmt = select(Student).where(Student.class_id == class_id, Student.status == 1)
    if student_ids:
        stmt = stmt.where(Student.id.in_(student_ids))
    students = db.scalars(stmt.order_by(Student.student_no)).all()
    if not students:
        flash(request, "该班级没有可导出的学生", "danger")
        return redirect(f"/archives?class_id={class_id}")
    sem = db.get(Semester, int(semester_id)) if semester_id.isdigit() else st.current_semester(db)
    sdt, edt = _range(start, end, sem)

    results = await pdf_service.build_many(db, students, sdt, edt, sem)
    cls = db.get(ClassGroup, class_id)
    label = f"{cls.name if cls else '班级'}_{sem.name if sem else ''}".replace(" ", "")

    if mode == "merge":
        try:
            from pypdf import PdfWriter
        except ImportError:
            flash(request, "服务器缺少 pypdf，无法合并 PDF，请改用 ZIP 导出", "danger")
            return redirect(f"/archives?class_id={class_id}")
        writer = PdfWriter()
        for _, data in results:
            writer.append(io.BytesIO(data))
        buf = io.BytesIO()
        writer.write(buf)
        payload, fname, mime = buf.getvalue(), f"{label}_成长档案合集.pdf", "application/pdf"
    else:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for s, data in results:
                zf.writestr(pdf_service.archive_filename(s), data)
        payload, fname, mime = buf.getvalue(), f"{label}_成长档案.zip", "application/zip"

    log(db, user, "archive_batch", "class", class_id,
        f"批量导出 {len(results)} 份档案，模式={mode}", commit=True)
    return Response(payload, media_type=mime,
                    headers={"Content-Disposition":
                             f"attachment; filename=archives; filename*=UTF-8''{quote(fname)}"})
