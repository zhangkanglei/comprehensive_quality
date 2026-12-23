# -*- coding: utf-8 -*-
"""三级评价指标：模板、指标树、应用范围、导入导出。"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request, UploadFile, File
from fastapi.responses import JSONResponse, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import ROLE_GRADE, ROLE_SCHOOL, ROLE_SUPER
from app.core.database import get_db
from app.core.permissions import PermissionError_, can_manage_indicator, managed_grade_ids
from app.core.web import flash, redirect, render
from app.models import ClassGroup, Grade, Indicator, Template, TemplateApply, User
from app.services import excel_service
from app.services.audit import log

router = APIRouter()


def _user(request: Request) -> User:
    u = getattr(request.state, "user", None)
    if not u:
        raise PermissionError_("请先登录")
    return u


def _can_edit(user: User, template: Template | None = None, db: Session | None = None) -> bool:
    if user.role in (ROLE_SUPER, ROLE_SCHOOL):
        return True
    if user.role == ROLE_GRADE and template is not None and db is not None:
        if template.scope == "grade" and template.grade_id in managed_grade_ids(db, user):
            return True
    return False


def resolve_template_for_class(db: Session, class_id: int) -> Template | None:
    """按 班级 > 年级 > 全校 > 默认模板 的顺序解析适用模板。"""
    cls = db.get(ClassGroup, class_id)
    if not cls:
        return None
    t = db.scalars(
        select(Template).join(TemplateApply, TemplateApply.template_id == Template.id)
        .where(TemplateApply.target_type == "class", TemplateApply.target_id == class_id,
               Template.status == 1)
        .order_by(Template.id.desc())).first()
    if t:
        return t
    t = db.scalars(
        select(Template).join(TemplateApply, TemplateApply.template_id == Template.id)
        .where(TemplateApply.target_type == "grade", TemplateApply.target_id == cls.grade_id,
               Template.status == 1)
        .order_by(Template.id.desc())).first()
    if t:
        return t
    t = db.scalars(
        select(Template).join(TemplateApply, TemplateApply.template_id == Template.id)
        .where(TemplateApply.target_type == "school", Template.status == 1)
        .order_by(Template.id.desc())).first()
    if t:
        return t
    return db.scalars(select(Template).where(Template.status == 1)
                      .order_by(Template.is_default.desc(), Template.id)).first()


def build_tree(db: Session, template_id: int, only_active: bool = True) -> list[dict]:
    stmt = select(Indicator).where(Indicator.template_id == template_id)
    if only_active:
        stmt = stmt.where(Indicator.status == 1)
    rows = db.scalars(stmt.order_by(Indicator.level, Indicator.sort_order, Indicator.id)).all()
    l1 = [r for r in rows if r.level == 1]
    l2 = [r for r in rows if r.level == 2]
    l3 = [r for r in rows if r.level == 3]
    tree = []
    for a in l1:
        node = {"id": a.id, "name": a.name, "level": 1, "status": a.status, "children": []}
        for b in [x for x in l2 if x.parent_id == a.id]:
            child = {"id": b.id, "name": b.name, "level": 2, "status": b.status, "children": []}
            for c in [x for x in l3 if x.parent_id == b.id]:
                child["children"].append({
                    "id": c.id, "name": c.name, "level": 3, "status": c.status,
                    "eval_type": c.eval_type or "praise",
                    "default_flowers": c.default_flowers or 0,
                    "description": c.description or "",
                })
            node["children"].append(child)
        tree.append(node)
    return tree


@router.get("/indicators")
def indicators_page(request: Request, template_id: str = "", db: Session = Depends(get_db)):
    user = _user(request)
    if not can_manage_indicator(user):
        raise PermissionError_("无权访问评价指标管理")
    templates = db.scalars(select(Template).order_by(Template.scope, Template.id)).all()
    if user.role == ROLE_GRADE:
        gids = managed_grade_ids(db, user)
        templates = [t for t in templates if t.scope != "grade" or t.grade_id in gids]
    current = None
    if template_id.isdigit():
        current = db.get(Template, int(template_id))
    if not current and templates:
        current = templates[0]
    tree = build_tree(db, current.id, only_active=False) if current else []

    applies = []
    if current:
        applies = db.execute(
            select(TemplateApply).where(TemplateApply.template_id == current.id)).scalars().all()
    grades = db.scalars(select(Grade).order_by(Grade.sort_order)).all()
    classes = db.execute(
        select(ClassGroup, Grade.name).join(Grade, Grade.id == ClassGroup.grade_id)
        .order_by(Grade.sort_order, ClassGroup.sort_order)).all()
    used = {}
    if current:
        for a in applies:
            if a.target_type == "school":
                used["school"] = True
            elif a.target_type == "grade":
                used.setdefault("grade", []).append(a.target_id)
            elif a.target_type == "class":
                used.setdefault("class", []).append(a.target_id)
    return render(request, "indicators.html", page_title="评价指标管理", templates=templates,
                  current=current, tree=tree, grades=grades, classes=classes, used=used,
                  can_edit=_can_edit(user, current, db))


@router.post("/indicators/template/create")
def template_create(request: Request, name: str = Form(...), scope: str = Form("school"),
                    grade_id: str = Form(""), remark: str = Form(""),
                    db: Session = Depends(get_db)):
    user = _user(request)
    if not can_manage_indicator(user):
        raise PermissionError_("无权新建模板")
    if user.role == ROLE_GRADE:
        scope = "grade"
        gids = managed_grade_ids(db, user)
        grade_id = str(gids[0]) if gids else ""
    t = Template(name=name.strip(), scope=scope, remark=remark.strip() or None,
                 grade_id=int(grade_id) if grade_id.isdigit() else None,
                 is_default=1 if scope == "school" and not db.scalars(
                     select(Template).where(Template.scope == "school")).first() else 0)
    db.add(t)
    db.flush()
    log(db, user, "template_create", "template", t.id, f"新建模板 {t.name} scope={scope}")
    db.commit()
    flash(request, f"已新建评价模板「{t.name}」，请继续添加指标", "success")
    return redirect(f"/indicators?template_id={t.id}")


@router.post("/indicators/template/{template_id}/apply")
def template_apply(template_id: int, request: Request, target_type: str = Form("school"),
                   grade_ids: list[int] = Form([]), class_ids: list[int] = Form([]),
                   db: Session = Depends(get_db)):
    user = _user(request)
    t = db.get(Template, template_id)
    if not t:
        flash(request, "模板不存在", "danger")
        return redirect("/indicators")
    if not _can_edit(user, t, db):
        raise PermissionError_("无权应用该模板")
    db.query(TemplateApply).filter(TemplateApply.template_id == template_id).delete()
    added = 0
    if target_type == "school":
        db.add(TemplateApply(template_id=template_id, target_type="school", target_id=0))
        added = 1
    elif target_type == "grade":
        for gid in grade_ids:
            db.add(TemplateApply(template_id=template_id, target_type="grade", target_id=gid))
            added += 1
    else:
        for cid in class_ids:
            db.add(TemplateApply(template_id=template_id, target_type="class", target_id=cid))
            added += 1
    log(db, user, "template_apply", "template", template_id,
        f"应用到 {target_type}，共 {added} 个范围")
    db.commit()
    flash(request, f"模板应用范围已更新（{added} 项）", "success")
    return redirect(f"/indicators?template_id={template_id}")


@router.post("/indicators/template/{template_id}/toggle")
def template_toggle(template_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    t = db.get(Template, template_id)
    if not t:
        return redirect("/indicators")
    if not _can_edit(user, t, db):
        raise PermissionError_("无权修改该模板")
    t.status = 0 if t.status == 1 else 1
    log(db, user, "template_toggle", "template", template_id, f"模板状态 -> {t.status}")
    db.commit()
    flash(request, "模板状态已更新", "success")
    return redirect(f"/indicators?template_id={template_id}")


@router.post("/indicators/create")
def indicator_create(request: Request, template_id: int = Form(...),
                     parent_id: str = Form(""), level: int = Form(...),
                     name: str = Form(...), eval_type: str = Form("praise"),
                     default_flowers: int = Form(1), description: str = Form(""),
                     sort_order: int = Form(0), color: str = Form(""),
                     db: Session = Depends(get_db)):
    user = _user(request)
    t = db.get(Template, template_id)
    if not t:
        flash(request, "模板不存在", "danger")
        return redirect("/indicators")
    if not _can_edit(user, t, db):
        raise PermissionError_("无权修改该模板")
    name = name.strip()
    if not name:
        flash(request, "指标名称不能为空", "danger")
        return redirect(f"/indicators?template_id={template_id}")
    if len(name) > 14 and level == 3:
        flash(request, "三级指标名称建议不超过 14 个汉字", "warning")
    pid = int(parent_id) if parent_id.isdigit() else None
    if level > 1 and not pid:
        flash(request, "请先选择上级指标", "danger")
        return redirect(f"/indicators?template_id={template_id}")
    dup = db.scalars(select(Indicator).where(
        Indicator.template_id == template_id, Indicator.parent_id == pid,
        Indicator.name == name)).first()
    if dup:
        flash(request, f"同级下已存在指标「{name}」", "danger")
        return redirect(f"/indicators?template_id={template_id}")
    if level == 3:
        if eval_type not in ("praise", "improve"):
            eval_type = "praise"
        flowers = max(0, min(10, default_flowers)) if eval_type == "praise" else 0
    else:
        eval_type, flowers = None, 0
    ind = Indicator(template_id=template_id, parent_id=pid, level=level, name=name,
                    eval_type=eval_type, default_flowers=flowers,
                    description=description.strip() or None, sort_order=sort_order,
                    color=color or None)
    db.add(ind)
    log(db, user, "indicator_create", "indicator", None,
        f"模板{t.name} 新增{level}级指标 {name}")
    db.commit()
    flash(request, f"已添加指标「{name}」", "success")
    return redirect(f"/indicators?template_id={template_id}")


@router.post("/indicators/{indicator_id}/edit")
def indicator_edit(indicator_id: int, request: Request, name: str = Form(...),
                   eval_type: str = Form("praise"), default_flowers: int = Form(1),
                   description: str = Form(""), sort_order: int = Form(0),
                   status: int = Form(1), db: Session = Depends(get_db)):
    user = _user(request)
    ind = db.get(Indicator, indicator_id)
    if not ind:
        flash(request, "指标不存在", "danger")
        return redirect("/indicators")
    t = db.get(Template, ind.template_id)
    if not _can_edit(user, t, db):
        raise PermissionError_("无权修改该指标")
    dup = db.scalars(select(Indicator).where(
        Indicator.template_id == ind.template_id, Indicator.parent_id == ind.parent_id,
        Indicator.name == name.strip(), Indicator.id != indicator_id)).first()
    if dup:
        flash(request, "同级下已存在同名指标", "danger")
        return redirect(f"/indicators?template_id={ind.template_id}")
    ind.name = name.strip()
    ind.description = description.strip() or None
    ind.sort_order = sort_order
    ind.status = status
    if ind.level == 3:
        ind.eval_type = eval_type if eval_type in ("praise", "improve") else "praise"
        ind.default_flowers = max(0, min(10, default_flowers)) if ind.eval_type == "praise" else 0
    log(db, user, "indicator_update", "indicator", indicator_id, f"修改指标 {ind.name}")
    db.commit()
    flash(request, "指标已更新（历史点评记录不受影响）", "success")
    return redirect(f"/indicators?template_id={ind.template_id}")


@router.post("/indicators/{indicator_id}/toggle")
def indicator_toggle(indicator_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    ind = db.get(Indicator, indicator_id)
    if not ind:
        return redirect("/indicators")
    t = db.get(Template, ind.template_id)
    if not _can_edit(user, t, db):
        raise PermissionError_("无权修改该指标")
    ind.status = 0 if ind.status == 1 else 1
    log(db, user, "indicator_toggle", "indicator", indicator_id, f"{ind.name} -> {ind.status}")
    db.commit()
    flash(request, f"已{'启用' if ind.status == 1 else '停用'}指标「{ind.name}」", "success")
    return redirect(f"/indicators?template_id={ind.template_id}")


@router.post("/indicators/{indicator_id}/delete")
def indicator_delete(indicator_id: int, request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    ind = db.get(Indicator, indicator_id)
    if not ind:
        return redirect("/indicators")
    t = db.get(Template, ind.template_id)
    if not _can_edit(user, t, db):
        raise PermissionError_("无权删除该指标")
    children = db.scalar(select(func.count(Indicator.id)).where(Indicator.parent_id == indicator_id)) or 0
    if children:
        flash(request, "该指标下仍有子指标，请先删除子指标", "danger")
        return redirect(f"/indicators?template_id={ind.template_id}")
    log(db, user, "indicator_delete", "indicator", indicator_id, f"删除指标 {ind.name}")
    db.delete(ind)
    db.commit()
    flash(request, "指标已删除（历史点评记录仍保留指标名称快照）", "success")
    return redirect(f"/indicators?template_id={ind.template_id}")


@router.get("/api/indicators")
def api_indicators(request: Request, class_id: str = "", db: Session = Depends(get_db)):
    user = _user(request)
    from app.core.permissions import can_evaluate_class
    if not class_id.isdigit():
        return JSONResponse({"ok": False, "message": "缺少班级参数"}, status_code=400)
    cid = int(class_id)
    if not can_evaluate_class(db, user, cid):
        raise PermissionError_("无权点评该班级")
    t = resolve_template_for_class(db, cid)
    if not t:
        return JSONResponse({"ok": True, "template": None, "tree": []})
    return JSONResponse({"ok": True, "template": {"id": t.id, "name": t.name},
                         "tree": build_tree(db, t.id, only_active=True)})


@router.get("/indicators/template.xlsx")
def indicator_template_download(request: Request):
    _user(request)
    buf = excel_service.indicator_template()
    return Response(buf.getvalue(),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": "attachment; filename=indicator_import_template.xlsx"})


@router.get("/indicators/export")
def indicator_export(request: Request, template_id: str = "", db: Session = Depends(get_db)):
    user = _user(request)
    if not template_id.isdigit():
        flash(request, "请选择模板", "danger")
        return redirect("/indicators")
    t = db.get(Template, int(template_id))
    if not t:
        return redirect("/indicators")
    rows = []
    for a in db.scalars(select(Indicator).where(Indicator.template_id == t.id, Indicator.level == 1)
                        .order_by(Indicator.sort_order)):
        for b in db.scalars(select(Indicator).where(Indicator.parent_id == a.id)
                            .order_by(Indicator.sort_order)):
            for c in db.scalars(select(Indicator).where(Indicator.parent_id == b.id)
                                .order_by(Indicator.sort_order)):
                rows.append([a.name, b.name, c.name,
                             "表扬" if c.eval_type == "praise" else "待改进",
                             c.default_flowers, c.description or "",
                             "启用" if c.status == 1 else "停用"])
    buf = excel_service.export_rows(
        ["一级指标", "二级指标", "三级指标", "点评类型", "默认红花数", "行为描述", "状态"],
        rows, t.name[:28])
    log(db, user, "indicator_export", "template", t.id, f"导出指标 {len(rows)} 条", commit=True)
    return Response(buf.getvalue(),
                    media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    headers={"Content-Disposition": f"attachment; filename=indicators_{t.id}.xlsx"})


@router.post("/indicators/import")
async def indicator_import(request: Request, template_id: int = Form(...),
                           file: UploadFile = File(...), db: Session = Depends(get_db)):
    user = _user(request)
    t = db.get(Template, template_id)
    if not t:
        flash(request, "模板不存在", "danger")
        return redirect("/indicators")
    if not _can_edit(user, t, db):
        raise PermissionError_("无权修改该模板")
    rows = excel_service.read_sheet(await file.read())
    ok, errors = 0, []
    for idx, row in enumerate(rows, start=2):
        row = (row + [""] * 6)[:6]
        l1n, l2n, l3n, etype, flowers, desc = row
        if not (l1n and l2n and l3n):
            errors.append(f"第{idx}行：三级指标名称不完整")
            continue
        l1 = db.scalars(select(Indicator).where(
            Indicator.template_id == t.id, Indicator.level == 1, Indicator.name == l1n)).first()
        if not l1:
            l1 = Indicator(template_id=t.id, level=1, name=l1n, sort_order=0)
            db.add(l1)
            db.flush()
        l2 = db.scalars(select(Indicator).where(
            Indicator.template_id == t.id, Indicator.level == 2,
            Indicator.parent_id == l1.id, Indicator.name == l2n)).first()
        if not l2:
            l2 = Indicator(template_id=t.id, level=2, parent_id=l1.id, name=l2n, sort_order=0)
            db.add(l2)
            db.flush()
        if db.scalars(select(Indicator).where(
                Indicator.template_id == t.id, Indicator.level == 3,
                Indicator.parent_id == l2.id, Indicator.name == l3n)).first():
            errors.append(f"第{idx}行：三级指标「{l3n}」重复")
            continue
        is_praise = etype.strip() != "待改进"
        try:
            fl = int(float(flowers)) if flowers else 1
        except ValueError:
            fl = 1
        db.add(Indicator(template_id=t.id, level=3, parent_id=l2.id, name=l3n,
                         eval_type="praise" if is_praise else "improve",
                         default_flowers=max(0, min(10, fl)) if is_praise else 0,
                         description=desc or None))
        ok += 1
    log(db, user, "indicator_import", "template", t.id, f"导入 {ok} 条，失败 {len(errors)} 条")
    db.commit()
    if errors:
        flash(request, f"成功导入 {ok} 条，{len(errors)} 条失败：" + "；".join(errors[:5]), "warning")
    else:
        flash(request, f"成功导入 {ok} 条三级指标", "success")
    return redirect(f"/indicators?template_id={template_id}")
