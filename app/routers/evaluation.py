# -*- coding: utf-8 -*-
"""教师点评：单/批量点评、多指标、照片上传、点评记录与撤销。"""
from __future__ import annotations

import io
import secrets
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse
from PIL import Image, ImageOps
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.config import ROLE_SCHOOL, ROLE_SUPER, ROLE_TEACHER, settings
from app.core.database import get_db
from app.core.permissions import (
    PermissionError_, accessible_class_ids, can_evaluate_class, can_manage_org,
)
from app.core.web import flash, redirect, render
from app.models import (
    ClassGroup, Evaluation, EvaluationItem, EvaluationPhoto, Grade, Indicator, Semester,
    Student, User,
)
from app.routers.indicators import build_tree, resolve_template_for_class
from app.services import stats_service as st
from app.services.audit import log

router = APIRouter()


def _user(request: Request) -> User:
    u = getattr(request.state, "user", None)
    if not u:
        raise PermissionError_("请先登录")
    return u


def _my_classes(db: Session, user: User):
    cids = accessible_class_ids(db, user)
    stmt = (select(ClassGroup, Grade.name)
            .join(Grade, Grade.id == ClassGroup.grade_id)
            .where(ClassGroup.status == 1)
            .order_by(Grade.sort_order, ClassGroup.sort_order))
    if cids is not None:
        stmt = stmt.where(ClassGroup.id.in_(cids or [-1]))
    return db.execute(stmt).all()


@router.get("/evaluate")
def evaluate_page(request: Request, class_id: str = "", student_id: str = "",
                  db: Session = Depends(get_db)):
    user = _user(request)
    classes = _my_classes(db, user)
    cid = int(class_id) if class_id.isdigit() else (classes[0][0].id if classes else None)
    if cid is None:
        return render(request, "evaluate.html", page_title="学生点评", classes=[],
                      students=[], tree=[], template=None, cls=None, grade=None,
                      recent=[], class_id=None)
    if not can_evaluate_class(db, user, cid):
        raise PermissionError_("您不是该班任课教师，无法点评")
    cls = db.get(ClassGroup, cid)
    grade = db.get(Grade, cls.grade_id)
    students = db.scalars(select(Student).where(
        Student.class_id == cid, Student.status == 1).order_by(Student.student_no)).all()
    template = resolve_template_for_class(db, cid)
    tree = build_tree(db, template.id) if template else []

    flowers_map = dict(db.execute(
        select(Evaluation.student_id, func.coalesce(func.sum(Evaluation.flowers), 0))
        .where(Evaluation.class_id == cid, Evaluation.status == 1)
        .group_by(Evaluation.student_id)).all())

    recent = db.execute(
        select(Evaluation, Student.name, User.real_name)
        .join(Student, Student.id == Evaluation.student_id)
        .join(User, User.id == Evaluation.teacher_id)
        .where(Evaluation.class_id == cid, Evaluation.status == 1)
        .order_by(Evaluation.evaluated_at.desc()).limit(10)
    ).all()
    return render(request, "evaluate.html", page_title="学生点评", classes=classes,
                  students=students, tree=tree, template=template, cls=cls, grade=grade,
                  recent=recent, class_id=cid, flowers_map=flowers_map,
                  preselect=int(student_id) if student_id.isdigit() else None)


def _save_photo(file: UploadFile, student_id: int) -> tuple[str, str, int]:
    if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
        raise ValueError(f"{file.filename}：仅支持 JPG / PNG / WEBP")
    raw = file.file.read()
    if not raw:
        raise ValueError(f"{file.filename}：空文件")
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        raise ValueError(f"{file.filename}：超过 {settings.max_upload_mb}MB")
    token = secrets.token_hex(6)
    name = f"e{student_id}_{datetime.now():%Y%m%d}_{token}.jpg"
    target = settings.upload_dir / "evaluation" / name
    thumb = settings.upload_dir / "thumbs" / name
    try:
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img).convert("RGB")
        big = img.copy()
        big.thumbnail((1600, 1600), Image.LANCZOS)
        big.save(target, "JPEG", quality=86, optimize=True)
        small = img.copy()
        small.thumbnail((480, 480), Image.LANCZOS)
        small.save(thumb, "JPEG", quality=80, optimize=True)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"{file.filename}：图片无法识别") from exc
    return f"evaluation/{name}", f"thumbs/{name}", len(raw)


def create_evaluations(db: Session, user: User, class_id: int, student_ids: list[int],
                       indicator_ids: list[int], comment: str,
                       saved_photos: list[tuple[str, str, int]]) -> tuple[int, str]:
    """创建点评，网页端与移动端 API 共用同一套校验与写入逻辑。

    saved_photos 为已落盘的照片 (相对路径, 缩略图相对路径, 字节数)。
    校验不通过抛 ValueError，无权限抛 PermissionError_；成功返回 (创建条数, 行为名串)。
    """
    if not can_evaluate_class(db, user, class_id):
        raise PermissionError_("您不是该班任课教师，无法点评")
    if not student_ids:
        raise ValueError("请至少选择一名学生")
    if not indicator_ids:
        raise ValueError("请至少选择一个评价行为")

    cls = db.get(ClassGroup, class_id)
    if not cls:
        raise ValueError("班级不存在")
    template = resolve_template_for_class(db, class_id)
    if not template:
        raise ValueError("该班级尚未配置评价指标，请联系管理员")

    inds = db.scalars(select(Indicator).where(
        Indicator.id.in_(indicator_ids), Indicator.template_id == template.id,
        Indicator.level == 3, Indicator.status == 1)).all()
    if not inds:
        raise ValueError("所选评价行为无效或已停用")

    valid_students = db.scalars(select(Student).where(
        Student.id.in_(student_ids), Student.class_id == class_id,
        Student.status == 1)).all()
    if not valid_students:
        raise ValueError("所选学生不属于该班级")

    # 点评时间统一取提交时刻，前端不再提供录入入口
    when = datetime.now()
    semester = db.scalars(select(Semester).where(
        Semester.start_date <= when.date(), Semester.end_date >= when.date())).first()
    if not semester:
        semester = st.current_semester(db)

    praise_flowers = sum((i.default_flowers or 0) for i in inds if i.eval_type == "praise")
    types = {i.eval_type for i in inds}
    eval_type = "mixed" if len(types) > 1 else ("improve" if "improve" in types else "praise")

    created = 0
    for s in valid_students:
        ev = Evaluation(student_id=s.id, teacher_id=user.id, grade_id=cls.grade_id,
                        class_id=class_id, semester_id=semester.id if semester else None,
                        eval_type=eval_type, flowers=praise_flowers,
                        comment=comment.strip() or None, evaluated_at=when)
        db.add(ev)
        db.flush()
        for ind in inds:
            l2 = db.get(Indicator, ind.parent_id) if ind.parent_id else None
            l1 = db.get(Indicator, l2.parent_id) if l2 and l2.parent_id else None
            db.add(EvaluationItem(
                evaluation_id=ev.id, indicator_id=ind.id,
                l1_name=l1.name if l1 else "未分类",
                l2_name=l2.name if l2 else "未分类",
                l3_name=ind.name,
                eval_type=ind.eval_type or "praise",
                flowers=ind.default_flowers if ind.eval_type == "praise" else 0,
            ))
        for rel, thumb, size in saved_photos:
            db.add(EvaluationPhoto(evaluation_id=ev.id, student_id=s.id,
                                   file_path=rel, thumb_path=thumb, file_size=size))
        created += 1

    log(db, user, "evaluation_create", "evaluation", None,
        f"点评 {created} 名学生，行为：{'、'.join(i.name for i in inds)}，"
        f"照片 {len(saved_photos)} 张")
    db.commit()
    return created, "、".join(i.name for i in inds)


@router.post("/evaluate")
async def evaluate_submit(
    request: Request,
    class_id: int = Form(...),
    student_ids: list[int] = Form([]),
    indicator_ids: list[int] = Form([]),
    comment: str = Form(""),
    photos: list[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
):
    user = _user(request)
    if not can_evaluate_class(db, user, class_id):
        raise PermissionError_("您不是该班任课教师，无法点评")

    valid_photos = [p for p in (photos or []) if p and p.filename]
    saved: list[tuple[str, str, int]] = []
    try:
        for p in valid_photos[:6]:
            saved.append(_save_photo(p, student_ids[0] if student_ids else 0))
        created, names = create_evaluations(db, user, class_id, student_ids, indicator_ids,
                                            comment, saved)
    except ValueError as e:
        flash(request, str(e), "danger")
        return redirect(f"/evaluate?class_id={class_id}")
    flash(request, f"已为 {created} 名学生记录点评：{names}", "success")
    return redirect(f"/evaluate?class_id={class_id}")


@router.get("/records")
def records_page(request: Request, class_id: str = "", student_id: str = "",
                 indicator: str = "", start: str = "", end: str = "",
                 status: str = "1", page: int = 1, db: Session = Depends(get_db)):
    user = _user(request)
    cids = accessible_class_ids(db, user)
    classes = _my_classes(db, user)

    stmt = (select(Evaluation, Student.name, Student.student_no, User.real_name,
                   ClassGroup.name, Grade.name)
            .join(Student, Student.id == Evaluation.student_id)
            .join(User, User.id == Evaluation.teacher_id)
            .join(ClassGroup, ClassGroup.id == Evaluation.class_id)
            .join(Grade, Grade.id == Evaluation.grade_id)
            .order_by(Evaluation.evaluated_at.desc()))
    count_stmt = select(func.count(Evaluation.id)).join(Student, Student.id == Evaluation.student_id)

    conds = []
    if cids is not None:
        conds.append(Evaluation.class_id.in_(cids or [-1]))
    if class_id.isdigit():
        conds.append(Evaluation.class_id == int(class_id))
    if student_id.isdigit():
        conds.append(Evaluation.student_id == int(student_id))
    if status in ("1", "2"):
        conds.append(Evaluation.status == int(status))
    if start:
        try:
            conds.append(Evaluation.evaluated_at >= datetime.fromisoformat(start + " 00:00:00"))
        except ValueError:
            pass
    if end:
        try:
            conds.append(Evaluation.evaluated_at <= datetime.fromisoformat(end + " 23:59:59"))
        except ValueError:
            pass
    if indicator:
        sub = select(EvaluationItem.evaluation_id).where(
            or_(EvaluationItem.l3_name.like(f"%{indicator}%"),
                EvaluationItem.l1_name.like(f"%{indicator}%"),
                EvaluationItem.l2_name.like(f"%{indicator}%")))
        conds.append(Evaluation.id.in_(sub))
    for c in conds:
        stmt = stmt.where(c)
        count_stmt = count_stmt.where(c)

    total = db.scalar(count_stmt) or 0
    size = 15
    pages = max(1, (total + size - 1) // size)
    page = min(max(1, page), pages)
    rows = db.execute(stmt.offset((page - 1) * size).limit(size)).all()

    ids = [r[0].id for r in rows]
    items_map: dict[int, list[EvaluationItem]] = {}
    photos_map: dict[int, list[EvaluationPhoto]] = {}
    if ids:
        for it in db.scalars(select(EvaluationItem).where(EvaluationItem.evaluation_id.in_(ids))):
            items_map.setdefault(it.evaluation_id, []).append(it)
        for ph in db.scalars(select(EvaluationPhoto).where(EvaluationPhoto.evaluation_id.in_(ids))):
            photos_map.setdefault(ph.evaluation_id, []).append(ph)

    return render(request, "records.html", page_title="点评记录", rows=rows, classes=classes,
                  items_map=items_map, photos_map=photos_map,
                  class_id=class_id, student_id=student_id, indicator=indicator,
                  start=start, end=end, status=status,
                  pager={"page": page, "pages": pages, "total": total},
                  can_manage=can_manage_org(user))


@router.post("/records/{evaluation_id}/revoke")
def revoke(evaluation_id: int, request: Request, reason: str = Form(""),
           db: Session = Depends(get_db)):
    user = _user(request)
    ev = db.get(Evaluation, evaluation_id)
    if not ev:
        flash(request, "点评记录不存在", "danger")
        return redirect("/records")
    if ev.status == 2:
        flash(request, "该记录已撤销", "warning")
        return redirect(request.headers.get("referer") or "/records")
    if not (can_manage_org(user) or ev.teacher_id == user.id):
        raise PermissionError_("只能撤销本人创建的点评记录")
    if not can_evaluate_class(db, user, ev.class_id):
        raise PermissionError_("无权操作该班级记录")
    ev.status = 2
    ev.revoked_by = user.id
    ev.revoked_at = datetime.now()
    log(db, user, "evaluation_revoke", "evaluation", evaluation_id,
        f"撤销点评（原红花 {ev.flowers}）原因：{reason or '未填写'}")
    db.commit()
    flash(request, "点评已撤销，统计将同步更新", "success")
    return redirect(request.headers.get("referer") or "/records")


@router.get("/api/students/{class_id}")
def api_students(class_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    if not can_evaluate_class(db, user, class_id):
        raise PermissionError_("无权访问该班级")
    students = db.scalars(select(Student).where(
        Student.class_id == class_id, Student.status == 1).order_by(Student.student_no)).all()
    return JSONResponse({"ok": True, "students": [
        {"id": s.id, "name": s.name, "student_no": s.student_no,
         "avatar": f"/media/{s.avatar_path}" if s.avatar_path else ""} for s in students]})


@router.get("/api/stats/student/{student_id}")
def api_student_stats(student_id: int, request: Request, start: str = "", end: str = "",
                      db: Session = Depends(get_db)):
    user = _user(request)
    s = db.get(Student, student_id)
    if not s:
        return JSONResponse({"ok": False, "message": "学生不存在"}, status_code=404)
    cids = accessible_class_ids(db, user)
    if cids is not None and s.class_id not in cids:
        raise PermissionError_("无权查看该学生")
    semester = st.current_semester(db)
    if start and end:
        try:
            sdt = datetime.fromisoformat(start + " 00:00:00")
            edt = datetime.fromisoformat(end + " 23:59:59")
        except ValueError:
            sdt, edt, _ = st.resolve_period("semester", semester=semester)
    else:
        sdt, edt, _ = st.resolve_period("semester", semester=semester)
    data = st.student_stats(db, student_id, sdt, edt)
    data.pop("eval_ids", None)
    return JSONResponse({"ok": True, "data": data})
