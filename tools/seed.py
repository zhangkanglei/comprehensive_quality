# -*- coding: utf-8 -*-
"""初始化基础数据 + 演示数据（艾瑞德学校）。

用法:
    python tools/seed.py          # 数据库为空时写入
    python tools/seed.py --force  # 已有学校数据时仍追加（谨慎）
"""
from __future__ import annotations

import random
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import Image, ImageDraw, ImageFont
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (
    ArchiveComment, ClassGroup, Evaluation, EvaluationItem, EvaluationPhoto, Grade, Indicator,
    School, Semester, Student, Teaching, Template, TemplateApply, User, UserGrade,
)

random.seed(20260901)
BASE = Path(__file__).resolve().parent.parent
UPLOADS = BASE / "app" / "uploads"
FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"

PALETTE = ["#1d4ed8", "#0ea5e9", "#14b8a6", "#f59e0b", "#ef4444", "#8b5cf6", "#ec4899", "#22c55e"]


# ---------------------------------------------------------------- 图片生成
def _font(size: int, bold: bool = False):
    path = FONT_BOLD if bold and Path(FONT_BOLD).exists() else FONT
    try:
        return ImageFont.truetype(path, size)
    except Exception:  # noqa: BLE001
        return ImageFont.load_default()


def make_avatar(name: str, color: str, out: Path) -> str:
    out.parent.mkdir(parents=True, exist_ok=True)
    size = 400
    img = Image.new("RGB", (size, size), color)
    draw = ImageDraw.Draw(img)
    # 柔和圆形
    draw.ellipse((size * 0.18, size * 0.18, size * 0.82, size * 0.82), fill="#ffffff")
    ch = name[0] if name else "生"
    f = _font(180, bold=True)
    bbox = draw.textbbox((0, 0), ch, font=f)
    draw.text(((size - (bbox[2] - bbox[0])) / 2 - bbox[0], (size - (bbox[3] - bbox[1])) / 2 - bbox[1]),
              ch, font=f, fill=color)
    img.save(out, "JPEG", quality=88)
    return str(out.relative_to(UPLOADS)).replace("\\", "/")


def make_photo(title: str, subtitle: str, color1: str, color2: str, out: Path) -> str:
    out.parent.mkdir(parents=True, exist_ok=True)
    w, h = 1200, 900
    img = Image.new("RGB", (w, h), color1)
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        r = int(int(color1[1:3], 16) * (1 - t) + int(color2[1:3], 16) * t)
        g = int(int(color1[3:5], 16) * (1 - t) + int(color2[3:5], 16) * t)
        b = int(int(color1[5:7], 16) * (1 - t) + int(color2[5:7], 16) * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    # 装饰圆
    for i in range(6):
        cx = random.randint(0, w)
        cy = random.randint(0, h)
        rr = random.randint(60, 220)
        draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(255, 255, 255, 60), width=3)
    f1 = _font(64, bold=True)
    f2 = _font(30)
    bbox = draw.textbbox((0, 0), title, font=f1)
    draw.text(((w - (bbox[2] - bbox[0])) / 2, h * 0.42), title, font=f1, fill="#ffffff")
    bbox2 = draw.textbbox((0, 0), subtitle, font=f2)
    draw.text(((w - (bbox2[2] - bbox2[0])) / 2, h * 0.42 + 100), subtitle, font=f2, fill="#f1f5f9")
    img.save(out, "JPEG", quality=85)
    return str(out.relative_to(UPLOADS)).replace("\\", "/")


def make_thumb(src_rel: str, out_rel: str) -> str:
    src = UPLOADS / src_rel
    dst = UPLOADS / out_rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(src)
    img.thumbnail((600, 600))
    img.convert("RGB").save(dst, "JPEG", quality=82)
    return out_rel


# ---------------------------------------------------------------- 指标体系
INDICATORS = [
    ("品德发展", [
        ("文明礼仪", [("主动问好", 1), ("使用礼貌用语", 1), ("遵守公共秩序", 1), ("爱护公物", 1)]),
        ("责任担当", [("认真值日", 1), ("主动帮助同学", 2), ("完成班级任务", 1), ("勇于承认错误", 2)]),
        ("诚实守信", [("不说谎话", 2), ("信守约定", 1), ("拾金不昧", 2)]),
        ("待改进", [("打断他人说话", 0), ("与同学发生争执", 0), ("未按时完成任务", 0)]),
    ]),
    ("学业发展", [
        ("学习习惯", [("专注听讲", 1), ("按时完成作业", 1), ("主动预习复习", 2), ("整理学习资料", 1)]),
        ("思维能力", [("积极举手发言", 1), ("独立思考", 2), ("提出有价值的问题", 2), ("善于总结方法", 2)]),
        ("合作探究", [("小组合作积极", 1), ("倾听他人观点", 1), ("分享学习成果", 1)]),
        ("待改进", [("作业拖延", 0), ("课堂走神", 0), ("未带学习用品", 0)]),
    ]),
    ("身心健康", [
        ("运动习惯", [("坚持体育锻炼", 1), ("体育课积极参与", 1), ("掌握运动技能", 2)]),
        ("生活习惯", [("按时作息", 1), ("讲究个人卫生", 1), ("健康饮食不挑食", 1)]),
        ("情绪管理", [("情绪稳定", 1), ("积极乐观", 1), ("能自我调节", 2)]),
        ("待改进", [("课间追逐打闹", 0), ("挑食剩饭", 0), ("情绪失控", 0)]),
    ]),
    ("艺术审美", [
        ("艺术表现", [("积极参与艺术活动", 1), ("大胆展示才艺", 2), ("作品有创意", 2)]),
        ("审美情趣", [("欣赏美的事物", 1), ("爱护环境", 1), ("参与班级布置", 1)]),
        ("待改进", [("不参与艺术活动", 0)]),
    ]),
    ("劳动实践", [
        ("劳动习惯", [("主动承担劳动", 1), ("整理个人内务", 1), ("参与家务劳动", 1)]),
        ("实践参与", [("参加社团活动", 1), ("参与志愿服务", 2), ("认真完成研学实践", 2)]),
        ("待改进", [("逃避值日", 0), ("桌面杂乱", 0)]),
    ]),
]

GRADE_NAMES = ["一年级", "二年级", "三年级"]
CLASS_NAMES = ["一班", "二班"]
SURNAMES = "王李张刘陈杨黄赵吴周徐孙马朱胡郭何高林罗"
GIVEN = ["子涵", "一诺", "梓萱", "浩然", "雨欣", "思远", "欣怡", "宇轩", "梦琪", "俊杰",
         "诗涵", "嘉豪", "语彤", "天佑", "若曦", "泽宇", "沐辰", "安然", "书瑶", "明轩",
         "思彤", "家豪", "静怡", "博文", "晓彤", "子墨", "依诺", "皓轩", "芷若", "睿泽"]

TEACHERS = [
    ("wangyajing", "王雅静", "语文", "一年级", "一班", "Teach@2026"),
    ("lisiyuan", "李思远", "数学", "一年级", "二班", "Teach@2026"),
    ("chenhui", "陈慧", "语文", "二年级", "一班", "Teach@2026"),
    ("zhaoming", "赵明", "数学", "二年级", "二班", "Teach@2026"),
    ("liufang", "刘芳", "语文", "三年级", "一班", "Teach@2026"),
    ("sunhao", "孙浩", "数学", "三年级", "二班", "Teach@2026"),
]

COMMENTS_PRAISE = [
    "课堂上专注投入，能主动帮助同伴，是老师的小帮手。",
    "今天的表现很棒，继续保持这份认真和热情。",
    "主动整理教室图书角，做事有条理，值得表扬。",
    "在小组合作中愿意倾听，也能清楚表达自己的想法。",
    "运动会上坚持跑完全程，这份毅力让老师很感动。",
    "作业书写工整，改错及时，学习习惯越来越好。",
]
COMMENTS_IMPROVE = [
    "课间追逐打闹容易受伤，请在走廊轻声慢行。",
    "作业有拖延，希望明天能按时完成。",
    "课堂上偶尔走神，请把注意力放回老师这里。",
    "和同学有争执时，先深呼吸，再用语言表达想法。",
    "午餐剩饭较多，尝试每样菜都吃一点。",
]
PHOTO_SCENES = [
    ("课堂瞬间", "专注的模样最动人", "#1d4ed8", "#38bdf8"),
    ("运动时刻", "奔跑吧，少年", "#0f766e", "#22c55e"),
    ("劳动实践", "用双手创造美好", "#b45309", "#f59e0b"),
    ("艺术展演", "舞台上的你闪闪发光", "#7c3aed", "#ec4899"),
    ("阅读时光", "在书里遇见更大的世界", "#0f2a5c", "#0ea5e9"),
    ("研学之旅", "走出课堂，走进生活", "#166534", "#84cc16"),
]


def main(force: bool = False) -> None:
    db = SessionLocal()
    try:
        if db.scalars(select(School)).first() and not force:
            print("数据库已有学校数据，跳过初始化。如需追加请加 --force")
            return

        # 学校
        school = db.scalars(select(School)).first() or School()
        school.name = "艾瑞德学校"
        school.motto = "走自然生长教育之路"
        school.message = (
            "亲爱的孩子：\n"
            "在这所学校里，我们希望你被看见的不只是分数，还有你弯腰捡起纸屑的样子、"
            "在操场上奔跑的样子、为一道难题皱眉又舒展的样子。\n"
            "愿你保持好奇，学会与人为善，也学会照顾自己。成长不必着急，我们陪你慢慢来。"
        )
        school.message_sign = "校长 张康磊"
        school.closing_text = "愿每一个孩子，都能被看见、被理解、被成全。\n艾瑞德学校 · 学生综合素质评价中心"
        school.primary_color = "#1d4ed8"
        db.add(school)

        # 学期
        sem = db.scalars(select(Semester)).first()
        if not sem:
            sem = Semester(name="2026-2027学年第一学期", start_date=date(2026, 9, 1),
                           end_date=date(2027, 1, 20), is_current=1)
            db.add(sem)
            db.flush()

        # 账号
        def ensure_user(username, real_name, role, password, department=None):
            u = db.scalars(select(User).where(User.username == username)).first()
            if u:
                return u
            u = User(username=username, real_name=real_name, role=role,
                     password_hash=hash_password(password), department=department,
                     status=1, must_change_password=0)
            db.add(u)
            db.flush()
            return u

        admin = ensure_user("admin", "张康磊", "super_admin", "Admin@2026", "信息中心")
        ensure_user("principal", "周雪梅", "school_admin", "School@2026", "校长室")

        # 年级 / 班级
        grades: dict[str, Grade] = {}
        classes: dict[tuple[str, str], ClassGroup] = {}
        for i, gname in enumerate(GRADE_NAMES, start=1):
            g = db.scalars(select(Grade).where(Grade.name == gname)).first()
            if not g:
                g = Grade(name=gname, code=f"G{i}", sort_order=i, status=1)
                db.add(g)
                db.flush()
            grades[gname] = g
            for j, cname in enumerate(CLASS_NAMES, start=1):
                c = db.scalars(select(ClassGroup).where(
                    ClassGroup.grade_id == g.id, ClassGroup.name == cname)).first()
                if not c:
                    c = ClassGroup(grade_id=g.id, name=cname, sort_order=j, status=1)
                    db.add(c)
                    db.flush()
                classes[(gname, cname)] = c

        # 教师
        teacher_by_class: dict[int, User] = {}
        for username, real_name, subject, gname, cname, pwd in TEACHERS:
            u = ensure_user(username, real_name, "teacher", pwd, subject)
            u.phone = f"138{random.randint(10000000, 99999999)}"
            c = classes[(gname, cname)]
            t = db.scalars(select(Teaching).where(
                Teaching.teacher_id == u.id, Teaching.class_id == c.id)).first()
            if not t:
                db.add(Teaching(teacher_id=u.id, class_id=c.id, subject=subject, is_head_teacher=1))
            c.head_teacher_id = u.id
            teacher_by_class[c.id] = u
            db.flush()

        # 年级管理员
        ga = ensure_user("grade1", "李思远", "grade_admin", "Grade@2026", "一年级组")
        if not db.scalars(select(UserGrade).where(UserGrade.user_id == ga.id)).first():
            db.add(UserGrade(user_id=ga.id, grade_id=grades["一年级"].id))

        # 指标模板
        tpl = db.scalars(select(Template).where(Template.name == "艾瑞德学校综合素质评价指标")).first()
        if not tpl:
            tpl = Template(name="艾瑞德学校综合素质评价指标", scope="school", is_default=1,
                           status=1, remark="依据五育并举构建的三级行为指标体系")
            db.add(tpl)
            db.flush()
            for i, (l1_name, l2_list) in enumerate(INDICATORS, start=1):
                l1 = Indicator(template_id=tpl.id, parent_id=None, level=1, name=l1_name,
                               sort_order=i, status=1, eval_type="praise")
                db.add(l1)
                db.flush()
                for j, (l2_name, l3_list) in enumerate(l2_list, start=1):
                    is_improve = l2_name == "待改进"
                    l2 = Indicator(template_id=tpl.id, parent_id=l1.id, level=2, name=l2_name,
                                   sort_order=j, status=1,
                                   eval_type="improve" if is_improve else "praise")
                    db.add(l2)
                    db.flush()
                    for k, (l3_name, flowers) in enumerate(l3_list, start=1):
                        db.add(Indicator(
                            template_id=tpl.id, parent_id=l2.id, level=3, name=l3_name,
                            eval_type="improve" if flowers == 0 else "praise",
                            default_flowers=flowers, sort_order=k, status=1,
                            description=None,
                        ))
                    db.flush()
            db.add(TemplateApply(template_id=tpl.id, target_type="school", target_id=0))
            db.flush()

        # 学生
        students: list[Student] = []
        idx = 0
        for gname in GRADE_NAMES:
            for cname in CLASS_NAMES:
                c = classes[(gname, cname)]
                for n in range(1, 11):
                    idx += 1
                    sno = f"2026{idx:04d}"
                    s = db.scalars(select(Student).where(Student.student_no == sno)).first()
                    if not s:
                        name = f"{random.choice(SURNAMES)}{random.choice(GIVEN)}"
                        while db.scalars(select(Student).where(
                                Student.name == name, Student.class_id == c.id)).first():
                            name = f"{random.choice(SURNAMES)}{random.choice(GIVEN)}"
                        s = Student(student_no=sno, name=name,
                                    gender=random.choice(["男", "女"]),
                                    grade_id=c.grade_id, class_id=c.id,
                                    enroll_date=date(2026, 9, 1), status=1)
                        db.add(s)
                        db.flush()
                        color = PALETTE[idx % len(PALETTE)]
                        s.avatar_path = make_avatar(name, color,
                                                    UPLOADS / "avatars" / f"s{s.id}.jpg")
                    students.append(s)
        db.flush()

        # 指标池
        l3_rows = db.execute(
            select(Indicator, Indicator.parent_id).where(Indicator.level == 3,
                                                         Indicator.status == 1)).all()
        l3_map = {}
        for ind, pid in l3_rows:
            l2 = db.get(Indicator, pid)
            l1 = db.get(Indicator, l2.parent_id) if l2 else None
            l3_map[ind.id] = {"ind": ind, "l2": l2.name if l2 else "", "l1": l1.name if l1 else ""}
        praise_ids = [i for i, v in l3_map.items() if v["ind"].eval_type == "praise"]
        improve_ids = [i for i, v in l3_map.items() if v["ind"].eval_type == "improve"]

        # 照片素材
        photo_pool = []
        for i, (title, sub, c1, c2) in enumerate(PHOTO_SCENES):
            for k in range(1, 4):
                rel = make_photo(title, sub, c1, c2,
                                 UPLOADS / "evaluation" / f"scene_{i}_{k}.jpg")
                thumb = make_thumb(rel, f"thumbs/scene_{i}_{k}.jpg")
                photo_pool.append((rel, thumb))

        # 点评记录
        existing_ev = db.scalar(select(Evaluation.id).limit(1))
        if not existing_ev:
            now = datetime.now()
            for s in students:
                teacher = teacher_by_class.get(s.class_id)
                if not teacher:
                    continue
                n_eval = random.randint(4, 12)
                for _ in range(n_eval):
                    days_ago = random.randint(0, 70)
                    dt = now - timedelta(days=days_ago)
                    if dt.weekday() >= 5:
                        dt -= timedelta(days=2)
                    dt = dt.replace(hour=random.randint(8, 16), minute=random.randint(0, 59),
                                    second=0, microsecond=0)
                    if dt < datetime.combine(sem.start_date, time.min):
                        continue
                    is_improve = random.random() < 0.18
                    pool = improve_ids if is_improve else praise_ids
                    picked = random.sample(pool, k=random.randint(1, 2 if is_improve else 3))
                    items = [l3_map[i] for i in picked]
                    flowers = sum(x["ind"].default_flowers for x in items)
                    ev = Evaluation(
                        student_id=s.id, teacher_id=teacher.id, grade_id=s.grade_id,
                        class_id=s.class_id, semester_id=sem.id,
                        eval_type=("improve" if is_improve else
                                   ("mixed" if any(x["ind"].eval_type != items[0]["ind"].eval_type
                                                   for x in items) else "praise")),
                        flowers=flowers,
                        comment=random.choice(COMMENTS_IMPROVE if is_improve else COMMENTS_PRAISE),
                        evaluated_at=dt, status=1,
                    )
                    db.add(ev)
                    db.flush()
                    for x in items:
                        db.add(EvaluationItem(
                            evaluation_id=ev.id, indicator_id=x["ind"].id,
                            l1_name=x["l1"], l2_name=x["l2"], l3_name=x["ind"].name,
                            eval_type=x["ind"].eval_type, flowers=x["ind"].default_flowers))
                    if random.random() < 0.3:
                        rel, thumb = random.choice(photo_pool)
                        db.add(EvaluationPhoto(evaluation_id=ev.id, student_id=s.id,
                                               file_path=rel, thumb_path=thumb,
                                               file_size=(UPLOADS / rel).stat().st_size))
            db.flush()

        # 评语
        for s in students:
            if db.scalars(select(ArchiveComment).where(
                    ArchiveComment.student_id == s.id,
                    ArchiveComment.semester_id == sem.id)).first():
                continue
            teacher = teacher_by_class.get(s.class_id)
            db.add(ArchiveComment(
                student_id=s.id, semester_id=sem.id,
                teacher_comment=f"{s.name}同学本学期在课堂上专注、待人有礼，能主动参与班级事务。"
                                f"希望下一阶段在时间管理和表达上再大胆一些，老师相信你会越来越棒。",
                teacher_name=teacher.real_name if teacher else "",
                teacher_comment_at=datetime.now() - timedelta(days=3),
                self_comment="我这学期交到了新朋友，也学会了跳绳。下学期想更勇敢地举手发言。",
                parent_comment="感谢老师的耐心陪伴。孩子在家更愿意分享学校的事情了，我们会继续配合学校。",
            ))

        db.commit()
        print("初始化完成")
        print("学生数:", db.scalar(select(__import__("sqlalchemy").func.count(Student.id))))
        print("点评数:", db.scalar(select(__import__("sqlalchemy").func.count(Evaluation.id))))
        print("账号: admin/Admin@2026  principal/School@2026  grade1/Grade@2026  教师/Teach@2026")
    finally:
        db.close()


if __name__ == "__main__":
    main("--force" in sys.argv)
