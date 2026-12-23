# -*- coding: utf-8 -*-
"""学生成长档案 PDF：上下文组装 + Playwright(Chromium) 渲染。"""
from __future__ import annotations

import asyncio
import base64
import os
import tempfile
from datetime import date, datetime
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import BASE_DIR, settings
from app.models import (
    ArchiveComment, ClassGroup, Evaluation, EvaluationItem, EvaluationPhoto, Grade, School,
    Semester, Student, User,
)
from app.services import stats_service as st

_env = Environment(
    loader=FileSystemLoader(str(BASE_DIR / "app" / "pdf_templates")),
    autoescape=select_autoescape(["html", "xml"]),
    trim_blocks=True, lstrip_blocks=True,
)

_IMAGE_CACHE: dict[str, str] = {}


def img_uri(rel_path: str | None) -> str:
    if not rel_path:
        return ""
    if rel_path in _IMAGE_CACHE:
        return _IMAGE_CACHE[rel_path]
    p = settings.upload_dir / rel_path
    if not p.is_file():
        return ""
    data = base64.b64encode(p.read_bytes()).decode()
    uri = f"data:image/jpeg;base64,{data}"
    _IMAGE_CACHE[rel_path] = uri
    return uri


def _summary_text(school, student, stats) -> list[str]:
    lines = []
    name = student.name
    if stats["total_evaluations"] == 0:
        return [f"{name}同学在本评价周期内暂无点评记录，期待老师在下阶段给予更多关注与记录。"]
    lines.append(
        f"本评价周期内，{name}同学共获得 {stats['total_evaluations']} 次点评，"
        f"累计收获 {stats['total_flowers']} 朵小红花。"
    )
    if stats["praise_count"]:
        tops = "、".join(x["name"] for x in stats["by_l1"][:2]) if stats["by_l1"] else "多项行为"
        lines.append(
            f"其中值得表扬的行为 {stats['praise_count']} 次，主要集中在{tops}方面，"
            f"占全部评价行为的 {stats['praise_ratio']}%。"
        )
    if stats["improve_count"]:
        lines.append(
            f"同时有 {stats['improve_count']} 次行为被记录为待改进，"
            f"说明在自我管理与习惯养成上仍有提升空间。"
        )
    if stats["top_l3"]:
        t = stats["top_l3"][0]
        lines.append(f"出现频率最高的具体行为是「{t['name']}」（{t['count']} 次）。")
    lines.append("希望同学们继续保持优点，在老师与家长的共同陪伴下稳步成长。")
    return lines


def build_context(db: Session, student: Student, start: datetime, end: datetime,
                  semester: Semester | None = None) -> dict:
    school = db.scalars(select(School).order_by(School.id)).first()
    cls = db.get(ClassGroup, student.class_id)
    grade = db.get(Grade, student.grade_id)
    stats = st.student_stats(db, student.id, start, end)
    stats.pop("eval_ids", None)

    rows = db.execute(
        select(Evaluation).where(Evaluation.student_id == student.id, Evaluation.status == 1,
                                 Evaluation.evaluated_at >= start,
                                 Evaluation.evaluated_at <= end)
        .order_by(Evaluation.evaluated_at.desc())).scalars().all()
    eval_ids = [ev.id for ev in rows]
    items_map: dict[int, list[EvaluationItem]] = {}
    photos_map: dict[int, list[EvaluationPhoto]] = {}
    if eval_ids:
        for it in db.scalars(select(EvaluationItem).where(
                EvaluationItem.evaluation_id.in_(eval_ids))):
            items_map.setdefault(it.evaluation_id, []).append(it)
        for ph in db.scalars(select(EvaluationPhoto).where(
                EvaluationPhoto.evaluation_id.in_(eval_ids))):
            photos_map.setdefault(ph.evaluation_id, []).append(ph)

    records = []
    for ev in rows:
        items = items_map.get(ev.id, [])
        records.append({
            "date": ev.evaluated_at.strftime("%Y-%m-%d"),
            "time": ev.evaluated_at.strftime("%H:%M"),
            "type": ev.eval_type,
            "flowers": ev.flowers,
            "comment": ev.comment or "",
            "items": [{"name": i.l3_name, "l1": i.l1_name, "l2": i.l2_name,
                       "eval_type": i.eval_type, "flowers": i.flowers} for i in items],
        })

    teacher_names = dict(db.execute(select(User.id, User.real_name)).all()) if rows else {}
    photos = []
    for ev in rows:
        items = items_map.get(ev.id, [])
        for ph in photos_map.get(ev.id, []):
            names = "、".join(i.l3_name for i in items[:2])
            photos.append({
                "uri": img_uri(ph.thumb_path or ph.file_path),
                "date": ev.evaluated_at.strftime("%Y-%m-%d"),
                "caption": names or (ev.comment or "")[:18],
                "names": names,
                "comment": ev.comment or "",
                "teacher": teacher_names.get(ev.teacher_id, ""),
            })
    photo_pages = [photos[i:i + 6] for i in range(0, len(photos), 6)]

    comment = db.scalars(select(ArchiveComment).where(
        ArchiveComment.student_id == student.id,
        ArchiveComment.semester_id == (semester.id if semester else -1))).first()
    if not comment:
        comment = db.scalars(select(ArchiveComment).where(
            ArchiveComment.student_id == student.id)
            .order_by(ArchiveComment.id.desc())).first()

    charts = {
        "radar": _radar_data(stats["by_l1"]),
        "trend": {
            "labels": [x["label"] for x in stats["trend"]],
            "counts": [x["count"] for x in stats["trend"]],
            "flowers": [x["flowers"] for x in stats["trend"]],
        },
        "l1": _l1_data(stats["by_l1"]),
        "top": {
            "labels": [x["name"] for x in list(reversed(stats["top_l3"][:8]))],
            "values": [x["count"] for x in list(reversed(stats["top_l3"][:8]))],
        },
    }

    return {
        "school": {
            "name": school.name if school else "艾瑞德学校",
            "motto": (school.motto if school else "") or "",
            "logo": img_uri(school.logo_path) if school else "",
            "cover_bg": img_uri(school.cover_bg) if school else "",
            "back_cover_bg": img_uri(school.back_cover_bg) if school else "",
            "message": (school.message if school else "") or "",
            "message_sign": (school.message_sign if school else "") or "",
            "message_bg": img_uri(school.message_bg) if school else "",
            "closing": (school.closing_text if school else "") or "",
            "primary": (school.primary_color if school else "") or "#1f6feb",
        },
        "student": {
            "name": student.name, "student_no": student.student_no,
            "gender": student.gender or "", "avatar": img_uri(student.avatar_path),
            "enroll_date": student.enroll_date.strftime("%Y-%m-%d") if student.enroll_date else "",
        },
        "grade": grade.name if grade else "",
        "class": cls.name if cls else "",
        "semester": semester.name if semester else "",
        "period": f"{start:%Y-%m-%d} 至 {end:%Y-%m-%d}",
        "stats": stats,
        "records": records,
        "photo_pages": photo_pages,
        "photo_count": len(photos),
        "comment": {
            "teacher": (comment.teacher_comment if comment else "") or "",
            "teacher_name": (comment.teacher_name if comment else "") or "",
            "date": (comment.teacher_comment_at.strftime("%Y-%m-%d")
                     if comment and comment.teacher_comment_at else ""),
            "self": (comment.self_comment if comment else "") or "",
            "parent": (comment.parent_comment if comment else "") or "",
        },
        "summary": _summary_text(school, student, stats),
        "keywords": [x["name"] for x in stats.get("top_l3", [])
                     if x.get("type") == "praise"][:8],
        "charts": charts,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


_FIVE_DIMENSIONS = ["品德发展", "学业发展", "身心健康", "艺术审美", "劳动实践"]


def _l1_data(by_l1: list[dict]) -> dict:
    """五育维度固定顺序，缺失维度补 0，避免图表只显示部分维度。"""
    order = ["品德发展", "学业发展", "身心健康", "艺术审美", "劳动实践"]
    m = {x["name"]: x["count"] for x in by_l1}
    labels = order + [x["name"] for x in by_l1 if x["name"] not in order]
    return {"labels": labels, "values": [int(m.get(n, 0)) for n in labels]}


def _radar_data(by_l1: list[dict]) -> dict:
    """五育维度固定，缺失补 0，保证雷达图始终为五边形。"""
    mapping = {x["name"]: x["count"] for x in by_l1}
    labels = list(_FIVE_DIMENSIONS) + [k for k in mapping if k not in _FIVE_DIMENSIONS]
    return {"labels": labels, "values": [mapping.get(k, 0) for k in labels]}


_ECHARTS_JS: str | None = None


def _echarts_inline() -> str:
    global _ECHARTS_JS
    if _ECHARTS_JS is None:
        _ECHARTS_JS = (BASE_DIR / "app" / "static" / "vendor" / "echarts.min.js").read_text(
            encoding="utf-8")
    return _ECHARTS_JS


def render_html(context: dict) -> str:
    context["echarts_inline"] = _echarts_inline()
    return _env.get_template("archive.html").render(**context)


def _browser_path() -> str | None:
    """优先使用本机已安装的 Chrome / Edge，免去下载 Chromium。"""
    candidates = [
        os.environ.get("CQ_BROWSER_PATH", ""),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


async def html_to_pdf(html: str) -> bytes:
    from playwright.async_api import async_playwright

    tmp = Path(tempfile.gettempdir()) / f"cq_archive_{datetime.now():%Y%m%d%H%M%S%f}.html"
    tmp.write_text(html, encoding="utf-8")
    try:
        async with async_playwright() as p:
            launch_kwargs = {"args": ["--no-sandbox", "--font-render-hinting=none"]}
            bp = _browser_path()
            if bp:
                launch_kwargs["executable_path"] = bp
            browser = await p.chromium.launch(**launch_kwargs)
            try:
                page = await browser.new_page()
                await page.goto(tmp.as_uri(), wait_until="load", timeout=60000)
                try:
                    await page.wait_for_function("window.__chartsReady === true", timeout=15000)
                except Exception:  # noqa: BLE001
                    await page.wait_for_timeout(1500)
                await page.emulate_media(media="print")
                pdf = await page.pdf(format="A4", print_background=True,
                                     margin={"top": "0", "bottom": "0",
                                             "left": "0", "right": "0"},
                                     prefer_css_page_size=True)
            finally:
                await browser.close()
        return pdf
    finally:
        tmp.unlink(missing_ok=True)


async def build_pdf(db: Session, student: Student, start: datetime, end: datetime,
                    semester: Semester | None) -> bytes:
    ctx = build_context(db, student, start, end, semester)
    return await html_to_pdf(render_html(ctx))


def safe_filename(text: str) -> str:
    keep = []
    for ch in text:
        if ch.isalnum() or ch in "-_":
            keep.append(ch)
    return "".join(keep) or "student"


def archive_filename(student: Student, period: str = "") -> str:
    tail = f"_{period}" if period else ""
    return f"{student.student_no}_{safe_filename(student.name)}_成长档案{tail}.pdf"


async def build_many(db: Session, students: list[Student], start: datetime, end: datetime,
                     semester: Semester | None) -> list[tuple[Student, bytes]]:
    out = []
    for s in students:
        out.append((s, await build_pdf(db, s, start, end, semester)))
        await asyncio.sleep(0)
    return out
