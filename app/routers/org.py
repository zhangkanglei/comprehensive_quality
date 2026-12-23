# -*- coding: utf-8 -*-
"""组织架构：年级、班级、学生、教师、任教关系、Excel 导入导出。"""
from __future__ import annotations

import io
import secrets
import shutil
from datetime import date, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import Response
from PIL import Image, ImageOps
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import ROLE_GRADE, ROLE_LABELS, ROLE_SCHOOL, ROLE_SUPER, ROLE_TEACHER, settings
from app.core.database import get_db
from app.core.permissions import (
    PermissionError_, accessible_class_ids, accessible_grade_ids, can_manage_org,
    can_view_grade, managed_grade_ids,
)
from app.core.security import hash_password, new_temp_password
from app.core.web import flash, redirect, render
from app.models import (
    Semester, EvaluationItem,
    ClassGroup, Evaluation, Grade, Semester, Student, Teaching, User, UserGrade,
)
from app.services import excel_service
from app.services.audit import log

router = APIRouter()
PAGE_SIZE = 15


def _user(request: Request) -> User:
    user = getattr(request.state, "user", None)
    if not user:
        raise PermissionError_("请先登录")
    return user


def _int(value) -> int | None:
    """空字符串 / 非法值安全转 int。"""
    if value is None:
        return None
    s = str(value).strip()
    return int(s) if s.isdigit() else None


def _require_org(user: User) -> None:
    if not can_manage_org(user):
        raise PermissionError_("仅学校管理员可执行该操作")


def _page(request: Request, total: int, page: int, size: int = PAGE_SIZE) -> dict:
    pages = max(1, (total + size - 1) // size)
    page = min(max(1, page), pages)
    return {
        "page": page, "pages": pages, "total": total, "size": size,
        "has_prev": page > 1, "has_next": page < pages,
        "prev_url": str(request.url.include_query_params(page=page - 1)) if page > 1 else "",
        "next_url": str(request.url.include_query_params(page=page + 1)) if page < pages else "",
    }


# ============================ 年级 ============================
@router.get("/grades")
def grades_page(request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    gids = accessible_grade_ids(db, user)
    stmt = select(Grade).order_by(Grade.sort_order, Grade.id)
    if gids is not None:
        stmt = stmt.where(Grade.id.in_(gids or [-1]))
    grades = db.scalars(stmt).all()
    rows = []
    for g in grades:
        class_count = db.scalar(select(func.count(ClassGroup.id)).where(ClassGroup.grade_id == g.id)) or 0
        student_count = db.scalar(select(func.count(Student.id)).where(
            Student.grade_id == g.id, Student.status == 1)) or 0
        teacher_count = db.scalar(
            select(func.count(func.distinct(Teaching.teacher_id)))
            .join(ClassGroup, ClassGroup.id == Teaching.class_id)
            .where(ClassGroup.grade_id == g.id)) or 0
        rows.append({"g": g, "classes": class_count, "students": student_count,
                     "teachers": teacher_count})
    return render(request, "grades.html", page_title="年级管理", rows=rows,
                  can_manage=can_manage_org(user))


@router.post("/grades/create")
def grade_create(request: Request, name: str = Form(...), code: str = Form(""),
                 sort_order: int = Form(0), db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    name = name.strip()
    if not name:
        flash(request, "年级名称不能为空", "danger")
        return redirect("/grades")
    if db.scalars(select(Grade).where(Grade.name == name)).first():
        flash(request, f"年级「{name}」已存在", "danger")
        return redirect("/grades")
    g = Grade(name=name, code=code.strip() or None, sort_order=sort_order)
    db.add(g)
    log(db, user, "grade_create", "grade", None, f"新增年级 {name}")
    db.commit()
    flash(request, f"已新增年级「{name}」", "success")
    return redirect("/grades")


@router.post("/grades/{grade_id}/edit")
def grade_edit(grade_id: int, request: Request, name: str = Form(...),
               code: str = Form(""), sort_order: int = Form(0),
               db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    g = db.get(Grade, grade_id)
    if not g:
        flash(request, "年级不存在", "danger")
        return redirect("/grades")
    dup = db.scalars(select(Grade).where(Grade.name == name.strip(), Grade.id != grade_id)).first()
    if dup:
        flash(request, "年级名称重复", "danger")
        return redirect("/grades")
    old = g.name
    g.name, g.code, g.sort_order = name.strip(), code.strip() or None, sort_order
    log(db, user, "grade_update", "grade", grade_id, f"{old} -> {g.name}")
    db.commit()
    flash(request, "年级已更新", "success")
    return redirect("/grades")


@router.post("/grades/{grade_id}/delete")
def grade_delete(grade_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    g = db.get(Grade, grade_id)
    if not g:
        return redirect("/grades")
    if db.scalar(select(func.count(ClassGroup.id)).where(ClassGroup.grade_id == grade_id)):
        flash(request, "该年级下仍有班级，不能删除。请先处理班级。", "danger")
        return redirect("/grades")
    log(db, user, "grade_delete", "grade", grade_id, f"删除年级 {g.name}")
    db.delete(g)
    db.commit()
    flash(request, "年级已删除", "success")
    return redirect("/grades")


# ============================ 班级 ============================
@router.get("/classes")
def classes_page(request: Request, grade_id: str = "",
                 db: Session = Depends(get_db)):
    user = _user(request)
    grade_id = _int(grade_id)
    gids = accessible_grade_ids(db, user)
    gstmt = select(Grade).order_by(Grade.sort_order, Grade.id)
    if gids is not None:
        gstmt = gstmt.where(Grade.id.in_(gids or [-1]))
    grades = db.scalars(gstmt).all()

    stmt = (
        select(ClassGroup, Grade.name, User.real_name)
        .join(Grade, Grade.id == ClassGroup.grade_id)
        .outerjoin(User, User.id == ClassGroup.head_teacher_id)
        .order_by(Grade.sort_order, ClassGroup.sort_order, ClassGroup.id)
    )
    if gids is not None:
        stmt = stmt.where(ClassGroup.grade_id.in_(gids or [-1]))
    if grade_id:
        stmt = stmt.where(ClassGroup.grade_id == grade_id)
    rows = db.execute(stmt).all()

    data = []
    for c, gname, hname in rows:
        sc = db.scalar(select(func.count(Student.id)).where(
            Student.class_id == c.id, Student.status == 1)) or 0
        tc = db.scalar(select(func.count(Teaching.id)).where(Teaching.class_id == c.id)) or 0
        data.append({"c": c, "grade_name": gname, "head_name": hname,
                     "students": sc, "teachers": tc})

    teachers = db.scalars(select(User).where(User.status == 1).order_by(User.real_name)).all()
    return render(request, "classes.html", page_title="班级管理", rows=data, grades=grades,
                  teachers=teachers, grade_id=grade_id, can_manage=can_manage_org(user))


@router.post("/classes/create")
def class_create(request: Request, grade_id: int = Form(...), name: str = Form(...),
                 head_teacher_id: str = Form(""), sort_order: int = Form(0),
                 db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    g = db.get(Grade, grade_id)
    if not g:
        flash(request, "年级不存在", "danger")
        return redirect("/classes")
    name = name.strip()
    if db.scalars(select(ClassGroup).where(ClassGroup.grade_id == grade_id,
                                           ClassGroup.name == name)).first():
        flash(request, "该年级下已存在同名班级", "danger")
        return redirect("/classes")
    c = ClassGroup(grade_id=grade_id, name=name, sort_order=sort_order,
                   head_teacher_id=int(head_teacher_id) if head_teacher_id else None)
    db.add(c)
    db.flush()
    if c.head_teacher_id:
        db.add(Teaching(teacher_id=c.head_teacher_id, class_id=c.id, is_head_teacher=1))
    log(db, user, "class_create", "class", c.id, f"新增班级 {g.name}/{name}")
    db.commit()
    flash(request, f"已新增班级「{name}」", "success")
    return redirect("/classes")


@router.post("/classes/{class_id}/edit")
def class_edit(class_id: int, request: Request, grade_id: int = Form(...),
               name: str = Form(...), head_teacher_id: str = Form(""),
               sort_order: int = Form(0), db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    c = db.get(ClassGroup, class_id)
    if not c:
        flash(request, "班级不存在", "danger")
        return redirect("/classes")
    c.grade_id, c.name, c.sort_order = grade_id, name.strip(), sort_order
    new_head = int(head_teacher_id) if head_teacher_id else None
    if c.head_teacher_id != new_head:
        if c.head_teacher_id:
            old = db.scalars(select(Teaching).where(
                Teaching.class_id == c.id, Teaching.teacher_id == c.head_teacher_id)).first()
            if old:
                old.is_head_teacher = 0
        if new_head:
            t = db.scalars(select(Teaching).where(
                Teaching.class_id == c.id, Teaching.teacher_id == new_head)).first()
            if t:
                t.is_head_teacher = 1
            else:
                db.add(Teaching(teacher_id=new_head, class_id=c.id, is_head_teacher=1))
        c.head_teacher_id = new_head
    # 同步学生的年级
    db.query(Student).filter(Student.class_id == c.id).update({Student.grade_id: grade_id})
    log(db, user, "class_update", "class", class_id, f"更新班级 {name}")
    db.commit()
    flash(request, "班级已更新", "success")
    return redirect("/classes")


@router.post("/classes/{class_id}/delete")
def class_delete(class_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    c = db.get(ClassGroup, class_id)
    if not c:
        return redirect("/classes")
    sc = db.scalar(select(func.count(Student.id)).where(Student.class_id == class_id)) or 0
    if sc:
        flash(request, f"班级下仍有 {sc} 名学生，不能删除", "danger")
        return redirect("/classes")
    log(db, user, "class_delete", "class", class_id, f"删除班级 {c.name}")
    db.query(Teaching).filter(Teaching.class_id == class_id).delete()
    db.delete(c)
    db.commit()
    flash(request, "班级已删除", "success")
    return redirect("/classes")


@router.get("/classes/{class_id}")
def class_detail(class_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    cids = accessible_class_ids(db, user)
    if cids is not None and class_id not in cids:
        raise PermissionError_("无权访问该班级")
    c = db.get(ClassGroup, class_id)
    if not c:
        flash(request, "班级不存在", "danger")
        return redirect("/classes")
    g = db.get(Grade, c.grade_id)
    students = db.scalars(select(Student).where(
        Student.class_id == class_id).order_by(Student.student_no)).all()
    teachings = db.execute(
        select(Teaching, User.real_name, User.phone)
        .join(User, User.id == Teaching.teacher_id)
        .where(Teaching.class_id == class_id)
    ).all()
    stats = []
    for s in students:
        ev = db.scalar(select(func.count(Evaluation.id)).where(
            Evaluation.student_id == s.id, Evaluation.status == 1)) or 0
        fl = db.scalar(select(func.coalesce(func.sum(Evaluation.flowers), 0)).where(
            Evaluation.student_id == s.id, Evaluation.status == 1)) or 0
        stats.append({"s": s, "ev": ev, "flowers": int(fl)})
    return render(request, "class_detail.html", page_title=f"{c.name}", cls=c, grade=g,
                  stats=stats, teachings=teachings)


# ============================ 学生 ============================
@router.get("/students")
def students_page(request: Request, grade_id: str = "", class_id: str = "",
                  keyword: str = "", status: str = "", page: int = 1,
                  db: Session = Depends(get_db)):
    user = _user(request)
    grade_id, class_id = _int(grade_id), _int(class_id)
    status_val = _int(status)
    cids = accessible_class_ids(db, user)
    gids = accessible_grade_ids(db, user)

    stmt = select(Student).order_by(Student.grade_id, Student.class_id, Student.student_no)
    count_stmt = select(func.count(Student.id))
    conds = []
    if cids is not None:
        conds.append(Student.class_id.in_(cids or [-1]))
    if grade_id:
        conds.append(Student.grade_id == grade_id)
    if class_id:
        conds.append(Student.class_id == class_id)
    if keyword:
        kw = f"%{keyword.strip()}%"
        conds.append(or_(Student.name.like(kw), Student.student_no.like(kw)))
    if status_val in (0, 1):
        conds.append(Student.status == status_val)
    for c in conds:
        stmt = stmt.where(c)
        count_stmt = count_stmt.where(c)

    total = db.scalar(count_stmt) or 0
    pager = _page(request, total, page)
    students = db.scalars(stmt.offset((pager["page"] - 1) * pager["size"]).limit(pager["size"])).all()

    grades = db.scalars(select(Grade).order_by(Grade.sort_order)).all()
    if gids is not None:
        grades = [g for g in grades if g.id in (gids or [])]
    classes = db.scalars(select(ClassGroup).order_by(ClassGroup.grade_id, ClassGroup.sort_order)).all()
    if cids is not None:
        classes = [c for c in classes if c.id in (cids or [])]
    gmap = {g.id: g.name for g in db.scalars(select(Grade)).all()}
    cmap = {c.id: c.name for c in db.scalars(select(ClassGroup)).all()}
    return render(request, "students.html", page_title="学生管理", students=students,
                  grades=grades, classes=classes, gmap=gmap, cmap=cmap,
                  grade_id=grade_id, class_id=class_id, keyword=keyword, status=status_val,
                  pager=pager, can_manage=can_manage_org(user))


@router.post("/students/create")
def student_create(request: Request, student_no: str = Form(...), name: str = Form(...),
                   gender: str = Form("男"), class_id: int = Form(...),
                   enroll_date: str = Form(""), remark: str = Form(""),
                   db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    c = db.get(ClassGroup, class_id)
    if not c:
        flash(request, "班级不存在", "danger")
        return redirect("/students")
    student_no = student_no.strip()
    if db.scalars(select(Student).where(Student.student_no == student_no)).first():
        flash(request, f"学号 {student_no} 已存在", "danger")
        return redirect("/students")
    s = Student(student_no=student_no, name=name.strip(), gender=gender,
                grade_id=c.grade_id, class_id=class_id, remark=remark.strip() or None,
                enroll_date=date.fromisoformat(enroll_date) if enroll_date else None)
    db.add(s)
    log(db, user, "student_create", "student", None, f"新增学生 {s.name}({student_no})")
    db.commit()
    flash(request, f"已新增学生「{s.name}」", "success")
    return redirect("/students")


@router.post("/students/{student_id}/edit")
def student_edit(student_id: int, request: Request, student_no: str = Form(...),
                 name: str = Form(...), gender: str = Form("男"), class_id: int = Form(...),
                 enroll_date: str = Form(""), remark: str = Form(""),
                 status: int = Form(1), db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    s = db.get(Student, student_id)
    if not s:
        flash(request, "学生不存在", "danger")
        return redirect("/students")
    c = db.get(ClassGroup, class_id)
    if not c:
        flash(request, "班级不存在", "danger")
        return redirect("/students")
    dup = db.scalars(select(Student).where(Student.student_no == student_no.strip(),
                                           Student.id != student_id)).first()
    if dup:
        flash(request, "学号已被其他学生使用", "danger")
        return redirect("/students")
    s.student_no, s.name, s.gender = student_no.strip(), name.strip(), gender
    s.class_id, s.grade_id, s.status = class_id, c.grade_id, status
    s.enroll_date = date.fromisoformat(enroll_date) if enroll_date else None
    s.remark = remark.strip() or None
    log(db, user, "student_update", "student", student_id, f"更新学生 {s.name}")
    db.commit()
    flash(request, "学生信息已更新", "success")
    return redirect(f"/students/{student_id}")


@router.post("/students/{student_id}/toggle")
def student_toggle(student_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    s = db.get(Student, student_id)
    if s:
        s.status = 0 if s.status == 1 else 1
        log(db, user, "student_toggle", "student", student_id,
            f"{'停用' if s.status == 0 else '启用'}学生 {s.name}")
        db.commit()
        flash(request, f"已{'停用' if s.status == 0 else '启用'}学生「{s.name}」", "success")
    return redirect(request.headers.get("referer") or "/students")


@router.post("/students/{student_id}/avatar")
async def student_avatar(student_id: int, request: Request, file: UploadFile = File(...),
                         db: Session = Depends(get_db)):
    user = _user(request)
    if not (can_manage_org(user) or user.role == ROLE_TEACHER):
        raise PermissionError_("无权修改学生头像")
    s = db.get(Student, student_id)
    if not s:
        flash(request, "学生不存在", "danger")
        return redirect("/students")
    cids = accessible_class_ids(db, user)
    if cids is not None and s.class_id not in cids:
        raise PermissionError_("无权修改该学生头像")
    try:
        rel = _save_avatar(file, student_id)
    except ValueError as e:
        flash(request, str(e), "danger")
        return redirect(f"/students/{student_id}")
    s.avatar_path = rel
    log(db, user, "student_avatar", "student", student_id, f"上传头像 {rel}")
    db.commit()
    flash(request, "头像已更新", "success")
    return redirect(f"/students/{student_id}")


def _save_avatar(file: UploadFile, student_id: int) -> str:
    if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise ValueError("仅支持 JPG / PNG / WEBP 图片")
    raw = file.file.read()
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise ValueError(f"图片不能超过 {settings.max_upload_mb}MB")
    name = f"s{student_id}_{secrets.token_hex(4)}.jpg"
    target = settings.upload_dir / "avatars" / name
    try:
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img).convert("RGB")
        img = ImageOps.fit(img, (400, 400), Image.LANCZOS)
        img.save(target, "JPEG", quality=88)
    except Exception as exc:
        raise ValueError("图片文件无法识别") from exc
    return f"avatars/{name}"


@router.get("/students/import/template")
def student_import_template(request: Request):
    _user(request)
    buf = excel_service.student_template()
    return Response(
        buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=student_import_template.xlsx"})


@router.post("/students/import")
async def students_import(request: Request, file: UploadFile = File(...),
                          db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    if not file.filename.lower().endswith((".xlsx", ".xlsm")):
        flash(request, "请上传 .xlsx 文件", "danger")
        return redirect("/students")
    rows = excel_service.read_sheet(await file.read())
    grades = {g.name: g for g in db.scalars(select(Grade))}
    classes = {(c.grade_id, c.name): c for c in db.scalars(select(ClassGroup))}
    existing = set(db.scalars(select(Student.student_no)))
    ok, errors = 0, []
    for idx, row in enumerate(rows, start=2):
        row = (row + [""] * 7)[:7]
        no, name, gender, gname, cname, enroll, remark = row
        if not no or not name:
            errors.append(f"第{idx}行：学号或姓名为空")
            continue
        if no in existing:
            errors.append(f"第{idx}行：学号 {no} 已存在")
            continue
        g = grades.get(gname)
        if not g:
            errors.append(f"第{idx}行：年级「{gname}」不存在")
            continue
        c = classes.get((g.id, cname))
        if not c:
            errors.append(f"第{idx}行：班级「{cname}」不存在")
            continue
        try:
            s = Student(student_no=no, name=name, gender=gender or "男",
                        grade_id=g.id, class_id=c.id, remark=remark or None,
                        enroll_date=date.fromisoformat(enroll) if enroll else None)
            db.add(s)
            existing.add(no)
            ok += 1
        except Exception as e:  # noqa: BLE001
            errors.append(f"第{idx}行：{e}")
    log(db, user, "student_import", "student", None,
        f"导入学生 {ok} 条，失败 {len(errors)} 条")
    db.commit()
    if errors:
        flash(request, f"成功导入 {ok} 条，{len(errors)} 条失败：" + "；".join(errors[:5]) +
              ("…" if len(errors) > 5 else ""), "warning")
    else:
        flash(request, f"成功导入 {ok} 名学生", "success")
    return redirect("/students")


@router.get("/students/export")
def students_export(request: Request, grade_id: str = "",
                    class_id: str = "", db: Session = Depends(get_db)):
    user = _user(request)
    grade_id, class_id = _int(grade_id), _int(class_id)
    cids = accessible_class_ids(db, user)
    stmt = select(Student).order_by(Student.grade_id, Student.class_id, Student.student_no)
    if cids is not None:
        stmt = stmt.where(Student.class_id.in_(cids or [-1]))
    if grade_id:
        stmt = stmt.where(Student.grade_id == grade_id)
    if class_id:
        stmt = stmt.where(Student.class_id == class_id)
    gmap = {g.id: g.name for g in db.scalars(select(Grade))}
    cmap = {c.id: c.name for c in db.scalars(select(ClassGroup))}
    rows = [[s.student_no, s.name, s.gender, gmap.get(s.grade_id, ""), cmap.get(s.class_id, ""),
             s.enroll_date.isoformat() if s.enroll_date else "",
             "在读" if s.status == 1 else "停用", s.remark or ""]
            for s in db.scalars(stmt)]
    buf = excel_service.export_rows(
        ["学号", "姓名", "性别", "年级", "班级", "入学日期", "状态", "备注"], rows, "学生名单")
    log(db, user, "student_export", "student", None, f"导出 {len(rows)} 名学生", commit=True)
    return Response(buf.getvalue(),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=students.xlsx"})


# ============================ 教师 ============================
@router.get("/teachers")
def teachers_page(request: Request, keyword: str = "", role: str = "",
                  page: int = 1, db: Session = Depends(get_db)):
    user = _user(request)
    stmt = select(User).order_by(User.role, User.real_name)
    count_stmt = select(func.count(User.id))
    if user.role == ROLE_GRADE:
        gids = managed_grade_ids(db, user)
        tids = select(Teaching.teacher_id).join(ClassGroup, ClassGroup.id == Teaching.class_id).where(
            ClassGroup.grade_id.in_(gids or [-1]))
        stmt = stmt.where(or_(User.id.in_(tids), User.id == user.id))
        count_stmt = count_stmt.where(or_(User.id.in_(tids), User.id == user.id))
    elif not can_manage_org(user):
        stmt = stmt.where(User.id == user.id)
        count_stmt = count_stmt.where(User.id == user.id)
    if keyword:
        kw = f"%{keyword.strip()}%"
        stmt = stmt.where(or_(User.real_name.like(kw), User.username.like(kw), User.phone.like(kw)))
        count_stmt = count_stmt.where(or_(User.real_name.like(kw), User.username.like(kw),
                                          User.phone.like(kw)))
    if role:
        stmt = stmt.where(User.role == role)
        count_stmt = count_stmt.where(User.role == role)
    total = db.scalar(count_stmt) or 0
    pager = _page(request, total, page)
    teachers = db.scalars(stmt.offset((pager["page"] - 1) * pager["size"]).limit(pager["size"])).all()

    rows = []
    for t in teachers:
        ts = db.execute(
            select(Teaching, ClassGroup.name, Grade.name)
            .join(ClassGroup, ClassGroup.id == Teaching.class_id)
            .join(Grade, Grade.id == ClassGroup.grade_id)
            .where(Teaching.teacher_id == t.id)
        ).all()
        rows.append({"t": t, "teachings": ts,
                     "is_grade_admin": db.scalars(select(UserGrade).where(
                         UserGrade.user_id == t.id)).first() is not None})
    grades = db.scalars(select(Grade).order_by(Grade.sort_order)).all()
    classes = db.execute(
        select(ClassGroup, Grade.name).join(Grade, Grade.id == ClassGroup.grade_id)
        .order_by(Grade.sort_order, ClassGroup.sort_order)).all()
    return render(request, "teachers.html", page_title="教师管理", rows=rows, grades=grades,
                  classes=classes, keyword=keyword, role=role, pager=pager,
                  can_manage=can_manage_org(user))


@router.post("/teachers/create")
def teacher_create(request: Request, username: str = Form(...), real_name: str = Form(...),
                   phone: str = Form(""), role: str = Form(ROLE_TEACHER),
                   department: str = Form(""), password: str = Form(""),
                   class_ids: list[int] = Form([]), head_class_id: str = Form(""),
                   grade_ids: list[int] = Form([]), db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    username = username.strip()
    if role not in ROLE_LABELS:
        flash(request, "角色不合法", "danger")
        return redirect("/teachers")
    if db.scalars(select(User).where(User.username == username)).first():
        flash(request, f"账号 {username} 已存在", "danger")
        return redirect("/teachers")
    pwd = password or "Cq@123456"
    if len(pwd) < 8:
        flash(request, "初始密码至少 8 位", "danger")
        return redirect("/teachers")
    t = User(username=username, real_name=real_name.strip(), phone=phone.strip() or None,
             role=role, department=department.strip() or None,
             password_hash=hash_password(pwd), must_change_password=1)
    db.add(t)
    db.flush()
    for cid in class_ids:
        if db.get(ClassGroup, cid):
            db.add(Teaching(teacher_id=t.id, class_id=cid,
                            is_head_teacher=1 if str(cid) == str(head_class_id) else 0))
    if head_class_id:
        c = db.get(ClassGroup, int(head_class_id))
        if c:
            c.head_teacher_id = t.id
    for gid in grade_ids:
        if db.get(Grade, gid):
            db.add(UserGrade(user_id=t.id, grade_id=gid))
    log(db, user, "teacher_create", "user", t.id, f"新增教师 {t.real_name}({username}) 角色={role}")
    db.commit()
    flash(request, f"已新增教师「{t.real_name}」，初始密码：{pwd}（首次登录需修改）", "success")
    return redirect("/teachers")


@router.post("/teachers/{teacher_id}/edit")
def teacher_edit(teacher_id: int, request: Request, real_name: str = Form(...),
                 phone: str = Form(""), role: str = Form(ROLE_TEACHER),
                 department: str = Form(""), status: int = Form(1),
                 class_ids: list[int] = Form([]), head_class_id: str = Form(""),
                 grade_ids: list[int] = Form([]), db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    t = db.get(User, teacher_id)
    if not t:
        flash(request, "教师不存在", "danger")
        return redirect("/teachers")
    if t.role == ROLE_SUPER and role != ROLE_SUPER:
        flash(request, "不能降级超级管理员", "danger")
        return redirect("/teachers")
    t.real_name, t.phone = real_name.strip(), phone.strip() or None
    t.role, t.department, t.status = role, department.strip() or None, status

    old = db.scalars(select(Teaching).where(Teaching.teacher_id == teacher_id)).all()
    for o in old:
        if o.is_head_teacher:
            c = db.get(ClassGroup, o.class_id)
            if c and c.head_teacher_id == teacher_id:
                c.head_teacher_id = None
    db.query(Teaching).filter(Teaching.teacher_id == teacher_id).delete()
    for cid in class_ids:
        c = db.get(ClassGroup, cid)
        if not c:
            continue
        is_head = 1 if str(cid) == str(head_class_id) else 0
        db.add(Teaching(teacher_id=teacher_id, class_id=cid, is_head_teacher=is_head))
        if is_head:
            c.head_teacher_id = teacher_id
    db.query(UserGrade).filter(UserGrade.user_id == teacher_id).delete()
    for gid in grade_ids:
        db.add(UserGrade(user_id=teacher_id, grade_id=gid))
    log(db, user, "teacher_update", "user", teacher_id, f"更新教师 {t.real_name} 角色={role}")
    db.commit()
    flash(request, "教师信息已更新", "success")
    return redirect("/teachers")


@router.post("/teachers/{teacher_id}/reset-password")
def teacher_reset_password(teacher_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    t = db.get(User, teacher_id)
    if not t:
        return redirect("/teachers")
    pwd = new_temp_password()
    t.password_hash = hash_password(pwd)
    t.must_change_password = 1
    log(db, user, "teacher_reset_password", "user", teacher_id, f"重置 {t.username} 密码")
    db.commit()
    flash(request, f"已重置「{t.real_name}」的密码为：{pwd}，请转告本人并提醒登录后修改", "warning")
    return redirect("/teachers")


@router.post("/teachers/{teacher_id}/toggle")
def teacher_toggle(teacher_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    t = db.get(User, teacher_id)
    if not t:
        return redirect("/teachers")
    if t.id == user.id:
        flash(request, "不能停用自己的账号", "danger")
        return redirect("/teachers")
    if t.role == ROLE_SUPER:
        flash(request, "超级管理员账号不能停用", "danger")
        return redirect("/teachers")
    t.status = 0 if t.status == 1 else 1
    log(db, user, "teacher_toggle", "user", teacher_id,
        f"{'停用' if t.status == 0 else '启用'} {t.username}")
    db.commit()
    flash(request, f"已{'停用' if t.status == 0 else '启用'}「{t.real_name}」", "success")
    return redirect("/teachers")


@router.get("/teachers/export")
def teachers_export(request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    _require_org(user)
    rows = []
    for t in db.scalars(select(User).order_by(User.role, User.real_name)):
        cls = db.execute(
            select(ClassGroup.name).join(Teaching, Teaching.class_id == ClassGroup.id)
            .where(Teaching.teacher_id == t.id)).scalars().all()
        rows.append([t.username, t.real_name, t.phone or "", ROLE_LABELS.get(t.role, t.role),
                     t.department or "", "、".join(cls), "启用" if t.status == 1 else "停用"])
    buf = excel_service.export_rows(
        ["登录账号", "姓名", "手机号", "角色", "部门", "任教班级", "状态"], rows, "教师名单")
    log(db, user, "teacher_export", "user", None, f"导出 {len(rows)} 名教师", commit=True)
    return Response(buf.getvalue(),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=teachers.xlsx"})


@router.get("/students/{student_id}")
def student_detail(student_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    s = db.get(Student, student_id)
    if not s:
        flash(request, "学生不存在", "danger")
        return redirect("/students")
    cids = accessible_class_ids(db, user)
    if cids is not None and s.class_id not in cids:
        raise PermissionError_("无权查看该学生")
    g = db.get(Grade, s.grade_id)
    c = db.get(ClassGroup, s.class_id)
    semester = db.scalars(select(Semester).where(Semester.is_current == 1)).first()
    from app.services import stats_service as st
    start, end, label = st.resolve_period("semester", semester=semester)
    stats = st.student_stats(db, student_id, start, end)
    ev_rows = db.execute(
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
                        "teacher_name": tname, "flowers": ev.flowers, "eval_type": ev.eval_type})
    return render(request, "student_detail.html", page_title=s.name, s=s, grade=g, cls=c,
                  stats=stats, records=records, period_label=label,
                  can_manage=can_manage_org(user))
