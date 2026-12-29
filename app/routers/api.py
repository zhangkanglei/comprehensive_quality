# -*- coding: utf-8 -*-
"""多端 JSON API（uni-app x 前端使用）。

与网页端共用同一套模型、权限与业务逻辑，区别只有两点：
1. 用无状态 Bearer Token 代替 Cookie Session，方便小程序 / App 调用；
2. 统一返回 {"ok": true, "data": ...} / {"ok": false, "message": ...}。

Token 由 SECRET_KEY 签名，不落库，服务端无需维护会话表；
改密码或停用账号后旧 token 会因 uid 校验失效。
"""
from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, File, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import ROLE_LABELS, settings
from app.core.database import get_db
from app.core.permissions import (
    PermissionError_, accessible_class_ids, can_evaluate_class, can_manage_org,
)
from app.core.security import hash_password, password_strength_ok, verify_password
from app.models import (
    ClassGroup, Evaluation, EvaluationItem, EvaluationPhoto, Grade, Indicator, LoginLog,
    Student, User,
)
from app.routers.evaluation import _my_classes, _save_photo, create_evaluations
from app.routers.indicators import build_tree, resolve_template_for_class

router = APIRouter(prefix="/api/v1", tags=["api-v1"])

TOKEN_SALT = "cq-api-token"
TOKEN_MAX_AGE = 60 * 60 * 24 * 365  # 一年内有效，前端长期免登录
MAX_FAILS = 5
LOCK_MINUTES = 15

_signer = URLSafeTimedSerializer(settings.secret_key, salt=TOKEN_SALT)


def ok(data=None) -> dict:
    return {"ok": True, "data": data}


def client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()[:60]
    return (request.client.host if request.client else "")[:60]


def issue_token(user: User) -> str:
    return _signer.dumps({"uid": user.id, "role": user.role})


def current_user(request: Request, authorization: str = Header(default=""),
                 db: Session = Depends(get_db)) -> User:
    """从 Authorization: Bearer xxx 或 ?token=xxx 解析当前用户。"""
    token = ""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if not token:
        token = (request.query_params.get("token") or "").strip()
    if not token:
        raise HTTPException(status_code=401, detail="请先登录")
    try:
        payload = _signer.loads(token, max_age=TOKEN_MAX_AGE)
    except SignatureExpired:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    except BadSignature:
        raise HTTPException(status_code=401, detail="登录凭证无效，请重新登录")
    user = db.get(User, payload.get("uid"))
    if not user or user.status != 1:
        raise HTTPException(status_code=401, detail="账号不存在或已停用")
    return user


def user_brief(u: User) -> dict:
    return {
        "id": u.id, "username": u.username, "name": u.real_name,
        "role": u.role, "role_label": ROLE_LABELS.get(u.role, u.role),
        "department": u.department or "", "phone": u.phone or "",
        "must_change_password": bool(u.must_change_password),
        "last_login_at": u.last_login_at.strftime("%Y-%m-%d %H:%M") if u.last_login_at else "",
    }


# ---------------------------------------------------------------- 认证

class LoginIn(BaseModel):
    username: str
    password: str


@router.post("/auth/login")
def api_login(payload: LoginIn, request: Request, db: Session = Depends(get_db)):
    username = (payload.username or "").strip()
    ip = client_ip(request)
    since = datetime.now() - timedelta(minutes=LOCK_MINUTES)
    fails = db.scalar(
        select(func.count(LoginLog.id)).where(
            LoginLog.username == username, LoginLog.success == 0,
            LoginLog.created_at >= since)
    ) or 0
    if fails >= MAX_FAILS:
        raise HTTPException(status_code=429,
                            detail=f"登录失败次数过多，请 {LOCK_MINUTES} 分钟后再试")

    user = db.scalars(select(User).where(User.username == username)).first()
    good = bool(user and user.status == 1 and verify_password(payload.password, user.password_hash))
    db.add(LoginLog(username=username, ip=ip, success=1 if good else 0,
                    user_agent=(request.headers.get("user-agent") or "")[:250]))
    db.commit()
    if not good:
        raise HTTPException(status_code=401, detail="账号或密码错误，或账号已停用")

    user.last_login_at = datetime.now()
    db.commit()
    return ok({"token": issue_token(user), "user": user_brief(user)})


@router.get("/auth/me")
def api_me(user: User = Depends(current_user)):
    return ok(user_brief(user))


class PasswordIn(BaseModel):
    old_password: str
    new_password: str


@router.post("/auth/password")
def api_change_password(payload: PasswordIn, user: User = Depends(current_user),
                        db: Session = Depends(get_db)):
    db_user = db.get(User, user.id)
    if not verify_password(payload.old_password, db_user.password_hash):
        raise HTTPException(status_code=400, detail="原密码不正确")
    passed, msg = password_strength_ok(payload.new_password)
    if not passed:
        raise HTTPException(status_code=400, detail=msg)
    db_user.password_hash = hash_password(payload.new_password)
    db_user.must_change_password = 0
    db.commit()
    return ok({"message": "密码已更新"})


# ---------------------------------------------------------------- 班级与学生

@router.get("/classes")
def api_classes(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = _my_classes(db, user)
    return ok([
        {"id": c.id, "name": c.name, "grade": gname,
         "can_evaluate": can_evaluate_class(db, user, c.id)}
        for c, gname in rows
    ])


@router.get("/classes/{class_id}/students")
def api_class_students(class_id: int, user: User = Depends(current_user),
                       db: Session = Depends(get_db)):
    if not can_evaluate_class(db, user, class_id):
        raise PermissionError_("您不是该班任课教师，无法点评")
    students = db.scalars(select(Student).where(
        Student.class_id == class_id, Student.status == 1)
        .order_by(Student.student_no)).all()
    flowers = dict(db.execute(
        select(Evaluation.student_id, func.coalesce(func.sum(Evaluation.flowers), 0))
        .where(Evaluation.class_id == class_id, Evaluation.status == 1)
        .group_by(Evaluation.student_id)).all())
    return ok([{
        "id": s.id, "name": s.name, "no": s.student_no, "gender": s.gender or "",
        "avatar": f"/api/v1/media/{s.avatar_path}" if s.avatar_path else "",
        "initial": (s.name or "?")[0],
        "flowers": int(flowers.get(s.id, 0)),
    } for s in students])


@router.get("/classes/{class_id}/indicators")
def api_class_indicators(class_id: int, user: User = Depends(current_user),
                         db: Session = Depends(get_db)):
    if not can_evaluate_class(db, user, class_id):
        raise PermissionError_("您不是该班任课教师，无法点评")
    template = resolve_template_for_class(db, class_id)
    if not template:
        return ok({"template": "", "tree": []})
    return ok({"template": template.name, "tree": build_tree(db, template.id)})


# ---------------------------------------------------------------- 照片

@router.post("/uploads/photo")
def api_upload_photo(file: UploadFile = File(...), user: User = Depends(current_user)):
    try:
        rel, thumb, size = _save_photo(file, 0)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return ok({"path": rel, "thumb": thumb, "size": size,
               "url": f"/api/v1/media/{rel}", "thumb_url": f"/api/v1/media/{thumb}"})


ALLOWED_DIRS = {"avatars", "evaluation", "thumbs", "brand"}


@router.get("/media/{path:path}")
def api_media(path: str, user: User = Depends(current_user)):
    """图片访问：小程序 / App 的 <image> 无法带请求头，因此同时支持 ?token=。"""
    base = settings.upload_dir.resolve()
    target = (base / path).resolve()
    try:
        target.relative_to(base)
    except ValueError:
        raise HTTPException(status_code=403, detail="非法路径")
    if len(target.parts) <= len(base.parts) or target.parts[len(base.parts)] not in ALLOWED_DIRS:
        raise HTTPException(status_code=403, detail="非法资源目录")
    if not target.is_file():
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(str(target), headers={"Cache-Control": "private, max-age=600"})


# ---------------------------------------------------------------- 点评

class EvaluationIn(BaseModel):
    class_id: int
    student_ids: list[int] = []
    indicator_ids: list[int] = []
    comment: str = ""
    photos: list[str] = []


@router.post("/evaluations")
def api_create_evaluation(payload: EvaluationIn, user: User = Depends(current_user),
                          db: Session = Depends(get_db)):
    # 只接受本系统已上传的照片路径，避免前端塞任意路径
    saved: list[tuple[str, str, int]] = []
    for rel in (payload.photos or [])[:6]:
        rel = (rel or "").strip()
        if not rel.startswith("evaluation/"):
            continue
        fname = rel.split("/", 1)[1]
        full = settings.upload_dir / "evaluation" / fname
        if not full.is_file():
            continue
        saved.append((rel, f"thumbs/{fname}", full.stat().st_size))

    try:
        created, names = create_evaluations(
            db, user, payload.class_id, payload.student_ids, payload.indicator_ids,
            payload.comment, saved)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return ok({"created": created, "names": names})


@router.get("/evaluations")
def api_list_evaluations(class_id: int = 0, student_id: int = 0, status: int = 1,
                         page: int = 1, size: int = 15,
                         user: User = Depends(current_user), db: Session = Depends(get_db)):
    cids = accessible_class_ids(db, user)
    conds = []
    if cids is not None:
        conds.append(Evaluation.class_id.in_(cids or [-1]))
    if class_id:
        conds.append(Evaluation.class_id == class_id)
    if student_id:
        conds.append(Evaluation.student_id == student_id)
    if status in (1, 2):
        conds.append(Evaluation.status == status)

    total = db.scalar(select(func.count(Evaluation.id)).where(*conds)) or 0
    size = min(max(1, size), 50)
    pages = max(1, (total + size - 1) // size)
    page = min(max(1, page), pages)

    rows = db.execute(
        select(Evaluation, Student.name, Student.student_no, User.real_name,
               ClassGroup.name, Grade.name)
        .join(Student, Student.id == Evaluation.student_id)
        .join(User, User.id == Evaluation.teacher_id)
        .join(ClassGroup, ClassGroup.id == Evaluation.class_id)
        .join(Grade, Grade.id == Evaluation.grade_id)
        .where(*conds)
        .order_by(Evaluation.evaluated_at.desc())
        .offset((page - 1) * size).limit(size)).all()

    ids = [r[0].id for r in rows]
    items_map: dict[int, list[EvaluationItem]] = {}
    photos_map: dict[int, list[EvaluationPhoto]] = {}
    if ids:
        for it in db.scalars(select(EvaluationItem).where(EvaluationItem.evaluation_id.in_(ids))):
            items_map.setdefault(it.evaluation_id, []).append(it)
        for ph in db.scalars(select(EvaluationPhoto).where(EvaluationPhoto.evaluation_id.in_(ids))):
            photos_map.setdefault(ph.evaluation_id, []).append(ph)

    data = []
    for ev, sname, sno, tname, cname, gname in rows:
        data.append({
            "id": ev.id, "student": sname, "student_no": sno, "teacher": tname,
            "class_name": cname, "grade_name": gname,
            "eval_type": ev.eval_type, "flowers": ev.flowers,
            "comment": ev.comment or "",
            "time": ev.evaluated_at.strftime("%Y-%m-%d %H:%M") if ev.evaluated_at else "",
            "status": ev.status,
            "can_revoke": ev.status == 1 and (can_manage_org(user) or ev.teacher_id == user.id),
            "items": [{"name": it.l3_name, "l1": it.l1_name, "l2": it.l2_name,
                       "eval_type": it.eval_type, "flowers": it.flowers}
                      for it in items_map.get(ev.id, [])],
            "photos": [{"url": f"/api/v1/media/{p.file_path}",
                        "thumb": f"/api/v1/media/{p.thumb_path or p.file_path}"}
                       for p in photos_map.get(ev.id, [])],
        })
    return ok({"items": data, "total": total, "page": page, "pages": pages})


@router.post("/evaluations/{evaluation_id}/revoke")
def api_revoke_evaluation(evaluation_id: int, user: User = Depends(current_user),
                          db: Session = Depends(get_db)):
    ev = db.get(Evaluation, evaluation_id)
    if not ev:
        raise HTTPException(status_code=404, detail="点评记录不存在")
    if ev.status == 2:
        raise HTTPException(status_code=400, detail="该记录已撤销")
    if not (can_manage_org(user) or ev.teacher_id == user.id):
        raise PermissionError_("只能撤销本人创建的点评记录")
    if not can_evaluate_class(db, user, ev.class_id):
        raise PermissionError_("无权操作该班级记录")
    ev.status = 2
    ev.revoked_by = user.id
    ev.revoked_at = datetime.now()
    db.commit()
    return ok({"message": "点评已撤销，统计将同步更新"})


# ---------------------------------------------------------------- 统计

@router.get("/stats/overview")
def api_stats_overview(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """教师工作台概览：今日 / 本周点评数、覆盖学生数、累计红花。"""
    cids = accessible_class_ids(db, user)
    base = [Evaluation.status == 1]
    if cids is not None:
        base.append(Evaluation.class_id.in_(cids or [-1]))

    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today - timedelta(days=today.weekday())

    def _count(*extra):
        return db.scalar(select(func.count(Evaluation.id)).where(*base, *extra)) or 0

    my_conds = [Evaluation.teacher_id == user.id]
    students_cond = [Evaluation.student_id.isnot(None)]
    return ok({
        "today": _count(Evaluation.evaluated_at >= today, *my_conds),
        "week": _count(Evaluation.evaluated_at >= week_start, *my_conds),
        "total": _count(*my_conds),
        "students": db.scalar(
            select(func.count(func.distinct(Evaluation.student_id)))
            .where(*base, *my_conds, *students_cond)) or 0,
        "flowers": db.scalar(
            select(func.coalesce(func.sum(Evaluation.flowers), 0))
            .where(*base, *my_conds)) or 0,
    })
