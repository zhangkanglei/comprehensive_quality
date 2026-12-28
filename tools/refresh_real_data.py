# -*- coding: utf-8 -*-
"""把用户/学生演示数据整理成真实感数据（账号密码保持不变）。

- 学生：保留姓氏，按性别重新分配不重复的名字，解决重名与性别错配
- 教师：解决与年级管理员重名（李思远 → 李思源）
- 管理员：补齐手机号
- 同步档案评语、审计日志中引用的学生姓名
"""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import ArchiveComment, AuditLog, Student, User

BASE = Path(__file__).resolve().parent.parent
BACKUP_DIR = BASE / "backups"

MALE_NAMES = [
    "子轩", "浩宇", "宇航", "俊熙", "梓豪", "博文", "一鸣", "天宇", "俊杰", "子墨", "嘉懿",
    "浩然", "晨阳", "泽楷", "文昊", "明轩", "思远", "俊宇", "子涵", "嘉树", "皓轩", "承泽",
]
FEMALE_NAMES = [
    "雨欣", "思彤", "梦琪", "欣怡", "梓萱", "静怡", "语彤", "婉清", "佳怡", "诗涵", "依诺",
    "可馨", "晓彤", "若曦", "芷若", "怡萱", "雨桐", "嘉怡", "语嫣", "舒涵", "雅琪", "欣然",
    "心怡", "艺昕", "诗琪", "雨萱", "语晨", "梦瑶", "佳琪", "佳宁", "思琪", "雨薇", "晓萱",
    "静雯", "梓涵", "思雨", "雨晴", "梦洁",
]

# 账号 -> 真实感资料（username / 密码不动）
USER_PATCH = {
    "admin": {"phone": "13805321886"},
    "principal": {"phone": "13805321995"},
    "grade1": {"real_name": "李思源", "phone": "13805321770"},
}


def main() -> None:
    db = SessionLocal()
    try:
        users = db.scalars(select(User).order_by(User.id)).all()
        students = db.scalars(select(Student).order_by(Student.id)).all()

        # ---------- 备份 ----------
        BACKUP_DIR.mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup = {
            "users": [
                {"id": u.id, "username": u.username, "real_name": u.real_name,
                 "phone": u.phone, "department": u.department, "role": u.role}
                for u in users
            ],
            "students": [
                {"id": s.id, "student_no": s.student_no, "name": s.name,
                 "gender": s.gender, "class_id": s.class_id}
                for s in students
            ],
            "archive_comments": [
                {"id": a.id, "student_id": a.student_id, "teacher_comment": a.teacher_comment}
                for a in db.scalars(select(ArchiveComment))
            ],
            "audit_logs": [
                {"id": lg.id, "detail": lg.detail}
                for lg in db.scalars(select(AuditLog))
            ],
        }
        bpath = BACKUP_DIR / f"names_backup_{stamp}.json"
        bpath.write_text(json.dumps(backup, ensure_ascii=False, indent=2), encoding="utf-8")
        print("backup ->", bpath)

        # ---------- 学生改名 ----------
        male_pool = list(MALE_NAMES)
        female_pool = list(FEMALE_NAMES)
        used = set()
        renames: dict[int, tuple[str, str]] = {}
        for s in students:
            pool = male_pool if s.gender == "男" else female_pool
            surname = s.name[0]
            new_name = None
            while pool:
                given = pool.pop(0)
                cand = surname + given
                if cand not in used:
                    new_name = cand
                    break
            if not new_name:
                new_name = s.name  # 池子用完兜底
            used.add(new_name)
            renames[s.id] = (s.name, new_name)

        changed = [(sid, old, new) for sid, (old, new) in renames.items() if old != new]
        print("students changed:", len(changed), "/", len(students))
        for sid, old, new in changed:
            s = db.get(Student, sid)
            s.name = new

        # ---------- 同步档案评语 ----------
        ac_changed = 0
        for a in db.scalars(select(ArchiveComment)):
            old, new = renames.get(a.student_id, (None, None))
            if not old or old == new:
                continue
            tc = a.teacher_comment or ""
            if old in tc:
                a.teacher_comment = tc.replace(old, new)
                ac_changed += 1
        print("archive comments synced:", ac_changed)

        # ---------- 同步审计日志 ----------
        log_changed = 0
        for lg in db.scalars(select(AuditLog)):
            d = lg.detail or ""
            if not d:
                continue
            for sid, (old, new) in renames.items():
                if old and old in d and old != new:
                    d = d.replace(old, new)
                    log_changed += 1
            lg.detail = d
        print("audit logs synced:", log_changed)

        # ---------- 用户资料 ----------
        for u in users:
            patch = USER_PATCH.get(u.username)
            if not patch:
                continue
            for k, v in patch.items():
                setattr(u, k, v)
                print("user patched:", u.username, k, "->", v)

        db.commit()

        # ---------- 结果校验 ----------
        db.expire_all()
        names = [s.name for s in db.scalars(select(Student))]
        print("student total:", len(names), "unique:", len(set(names)))
        assert len(names) == len(set(names)), "学生重名未清理干净"
        unames = [u.real_name for u in db.scalars(select(User))]
        assert len(unames) == len(set(unames)), "用户重名未清理干净"
        print("user names:", unames)
    finally:
        db.close()


if __name__ == "__main__":
    main()
