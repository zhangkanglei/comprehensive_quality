# -*- coding: utf-8 -*-
"""系统设置：学校信息、品牌素材、学期、操作日志。"""
from __future__ import annotations

import io
import secrets
from datetime import date

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from PIL import Image, ImageOps
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.permissions import PermissionError_, can_manage_org, is_admin
from app.core.web import flash, redirect, render
from app.models import AuditLog, School, Semester, User
from app.services.audit import log

router = APIRouter()


def _user(request: Request) -> User:
    u = getattr(request.state, "user", None)
    if not u:
        raise PermissionError_("请先登录")
    return u


def _school(db: Session) -> School:
    s = db.scalars(select(School).order_by(School.id)).first()
    if not s:
        s = School(name="艾瑞德学校", motto="", message="", closing_text="")
        db.add(s)
        db.commit()
    return s


@router.get("/settings")
def settings_page(request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    if not can_manage_org(user):
        raise PermissionError_("仅学校管理员可访问系统设置")
    school = _school(db)
    semesters = db.scalars(select(Semester).order_by(Semester.start_date.desc())).all()
    return render(request, "settings.html", page_title="系统设置", school=school,
                  semesters=semesters)


@router.post("/settings/school")
def save_school(request: Request, name: str = Form(...), motto: str = Form(""),
                message: str = Form(""), message_sign: str = Form(""),
                closing_text: str = Form(""), primary_color: str = Form("#1f6feb"),
                db: Session = Depends(get_db)):
    user = _user(request)
    if not can_manage_org(user):
        raise PermissionError_("仅学校管理员可修改")
    s = _school(db)
    s.name = name.strip() or s.name
    s.motto = motto.strip() or None
    s.message = message.strip() or None
    s.message_sign = message_sign.strip() or None
    s.closing_text = closing_text.strip() or None
    s.primary_color = primary_color if primary_color.startswith("#") else "#1f6feb"
    log(db, user, "school_update", "school", s.id, "更新学校信息")
    db.commit()
    flash(request, "学校信息已保存", "success")
    return redirect("/settings")


@router.post("/settings/brand")
async def upload_brand(request: Request, kind: str = Form(...),
                       file: UploadFile = File(...), db: Session = Depends(get_db)):
    user = _user(request)
    if not can_manage_org(user):
        raise PermissionError_("仅学校管理员可修改")
    if kind not in ("logo", "cover_bg", "back_cover_bg", "message_bg"):
        flash(request, "未知的图片类型", "danger")
        return redirect("/settings")
    if file.content_type not in ("image/jpeg", "image/png", "image/webp"):
        flash(request, "仅支持 JPG / PNG / WEBP", "danger")
        return redirect("/settings")
    raw = await file.read()
    if len(raw) > settings.max_upload_mb * 1024 * 1024:
        flash(request, f"图片不能超过 {settings.max_upload_mb}MB", "danger")
        return redirect("/settings")
    name = f"{kind}_{secrets.token_hex(4)}.jpg"
    target = settings.upload_dir / "brand" / name
    try:
        img = Image.open(io.BytesIO(raw))
        img = ImageOps.exif_transpose(img).convert("RGB")
        if kind == "logo":
            img.thumbnail((600, 600), Image.LANCZOS)
        else:
            img.thumbnail((2000, 2000), Image.LANCZOS)
        img.save(target, "JPEG", quality=88, optimize=True)
    except Exception:  # noqa: BLE001
        flash(request, "图片无法识别", "danger")
        return redirect("/settings")
    s = _school(db)
    field = {"logo": "logo_path", "cover_bg": "cover_bg",
             "back_cover_bg": "back_cover_bg", "message_bg": "message_bg"}[kind]
    setattr(s, field, f"brand/{name}")
    log(db, user, "school_brand", "school", s.id, f"上传 {kind}")
    db.commit()
    flash(request, "图片已更新", "success")
    return redirect("/settings")


@router.post("/settings/semester/create")
def semester_create(request: Request, name: str = Form(...), start_date: str = Form(...),
                    end_date: str = Form(...), is_current: str = Form(""),
                    db: Session = Depends(get_db)):
    user = _user(request)
    if not can_manage_org(user):
        raise PermissionError_("仅学校管理员可修改")
    try:
        s = date.fromisoformat(start_date)
        e = date.fromisoformat(end_date)
    except ValueError:
        flash(request, "日期格式不正确", "danger")
        return redirect("/settings")
    if e < s:
        flash(request, "结束日期不能早于开始日期", "danger")
        return redirect("/settings")
    sem = Semester(name=name.strip(), start_date=s, end_date=e,
                   is_current=1 if is_current else 0)
    if sem.is_current:
        db.query(Semester).update({Semester.is_current: 0})
    db.add(sem)
    log(db, user, "semester_create", "semester", None, f"新增学期 {name}")
    db.commit()
    flash(request, "学期已创建", "success")
    return redirect("/settings")


@router.post("/settings/semester/{semester_id}/current")
def semester_set_current(semester_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    if not can_manage_org(user):
        raise PermissionError_("仅学校管理员可修改")
    sem = db.get(Semester, semester_id)
    if sem:
        db.query(Semester).update({Semester.is_current: 0})
        sem.is_current = 1
        log(db, user, "semester_current", "semester", semester_id, f"设为当前学期 {sem.name}")
        db.commit()
        flash(request, f"当前学期已设为「{sem.name}」", "success")
    return redirect("/settings")


@router.get("/logs")
def logs_page(request: Request, action: str = "", page: int = 1,
              db: Session = Depends(get_db)):
    user = _user(request)
    if not is_admin(user):
        raise PermissionError_("仅管理员可查看操作日志")
    stmt = select(AuditLog).order_by(AuditLog.id.desc())
    count_stmt = select(func.count(AuditLog.id))
    if action:
        stmt = stmt.where(AuditLog.action.like(f"%{action}%"))
        count_stmt = count_stmt.where(AuditLog.action.like(f"%{action}%"))
    total = db.scalar(count_stmt) or 0
    size = 30
    pages = max(1, (total + size - 1) // size)
    page = min(max(1, page), pages)
    logs = db.scalars(stmt.offset((page - 1) * size).limit(size)).all()
    return render(request, "logs.html", page_title="操作日志", logs=logs, action=action,
                  pager={"page": page, "pages": pages, "total": total})
