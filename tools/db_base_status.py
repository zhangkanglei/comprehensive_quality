# -*- coding: utf-8 -*-
"""查看年级/班级/学生/任课关系等基础数据。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models import ClassGroup, Grade, Student, Teaching, User

db = SessionLocal()
print("--- grades ---")
for g in db.scalars(select(Grade).order_by(Grade.id)):
    print(g.id, g.name, g.code, g.sort_order, g.status)

print("\n--- classes ---")
for c in db.scalars(select(ClassGroup).order_by(ClassGroup.id)):
    print(c.id, c.grade_id, c.name, "head=", c.head_teacher_id, c.status)

print("\n--- teaching ---")
for t in db.scalars(select(Teaching).order_by(Teaching.id)):
    print(t.id, t.teacher_id, t.class_id, t.subject, t.is_head_teacher)

print("\n--- students (first 20) ---")
for s in db.scalars(select(Student).order_by(Student.id).limit(20)):
    print(s.id, s.student_no, s.name, s.gender, s.grade_id, s.class_id, s.status, s.enroll_date)
db.close()
