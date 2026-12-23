# -*- coding: utf-8 -*-
"""登录、退出、修改密码。含登录失败锁定。"""
from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Form, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_password, password_strength_ok, verify_password
from app.core.web import flash, redirect, render, safe_next
from app.models import LoginLog, User
from app.services.audit import log

router = APIRouter()

MAX_FAILS = 5
LOCK_MINUTES = 15


def client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()[:60]
    return (request.client.host if request.client else "")[:60]


@router.get("/login")
def login_page(request: Request, next: str | None = None):
    if getattr(request.state, "user", None):
        return redirect("/")
    return render(request, "login.html", next_url=safe_next(next, "/"), page_title="登录")


@router.post("/login")
def login_submit(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    next: str = Form("/"),
    db: Session = Depends(get_db),
):
    username = (username or "").strip()
    ip = client_ip(request)
    since = datetime.now() - timedelta(minutes=LOCK_MINUTES)
    fails = db.scalar(
        select(func.count(LoginLog.id)).where(
            LoginLog.username == username, LoginLog.success == 0,
            LoginLog.created_at >= since)
    ) or 0
    if fails >= MAX_FAILS:
        flash(request, f"登录失败次数过多，请 {LOCK_MINUTES} 分钟后再试", "danger")
        return render(request, "login.html", next_url=safe_next(next), page_title="登录")

    user = db.scalars(select(User).where(User.username == username)).first()
    ok = bool(user and user.status == 1 and verify_password(password, user.password_hash))

    db.add(LoginLog(username=username, ip=ip, success=1 if ok else 0,
                    user_agent=(request.headers.get("user-agent") or "")[:250]))
    if not ok:
        db.commit()
        log(db, None, "login_failed", "user", username, f"账号或密码错误 ip={ip}", "fail", ip, commit=True)
        flash(request, "账号或密码错误，或账号已停用", "danger")
        return render(request, "login.html", next_url=safe_next(next), page_title="登录")

    user.last_login_at = datetime.now()
    db.commit()
    log(db, user, "login", "user", user.id, f"登录成功 ip={ip}", "success", ip, commit=True)

    request.session.clear()
    request.session["uid"] = user.id
    request.session["role"] = user.role
    request.session["name"] = user.real_name
    flash(request, f"欢迎回来，{user.real_name}老师", "success")
    if user.must_change_password:
        return redirect("/change-password")
    return redirect(safe_next(next, "/"))


@router.get("/logout")
def logout(request: Request, db: Session = Depends(get_db)):
    user = getattr(request.state, "user", None)
    if user:
        log(db, user, "logout", "user", user.id, "退出登录", "success",
            client_ip(request), commit=True)
    request.session.clear()
    return redirect("/login")


@router.get("/change-password")
def change_password_page(request: Request):
    if not getattr(request.state, "user", None):
        return redirect("/login")
    return render(request, "change_password.html", page_title="修改密码")


@router.post("/change-password")
def change_password_submit(
    request: Request,
    old_password: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = getattr(request.state, "user", None)
    if not user:
        return redirect("/login")
    db_user = db.get(User, user.id)
    if not verify_password(old_password, db_user.password_hash):
        flash(request, "原密码不正确", "danger")
        return redirect("/change-password")
    if new_password != confirm_password:
        flash(request, "两次输入的新密码不一致", "danger")
        return redirect("/change-password")
    ok, msg = password_strength_ok(new_password)
    if not ok:
        flash(request, msg, "danger")
        return redirect("/change-password")
    db_user.password_hash = hash_password(new_password)
    db_user.must_change_password = 0
    log(db, db_user, "change_password", "user", db_user.id, "修改本人密码")
    db.commit()
    flash(request, "密码已更新", "success")
    return redirect("/")
