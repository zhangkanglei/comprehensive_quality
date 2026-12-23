# -*- coding: utf-8 -*-
"""统一的权限判断与数据范围过滤。所有查询都必须经过这里收敛班级范围。"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import ROLE_GRADE, ROLE_SCHOOL, ROLE_SUPER, ROLE_TEACHER
from app.models import ClassGroup, Grade, Student, Teaching, User, UserGrade

ADMIN_ROLES = (ROLE_SUPER, ROLE_SCHOOL)


class PermissionError_(Exception):
    pass


def is_admin(user: User) -> bool:
    return user.role in ADMIN_ROLES


def is_super(user: User) -> bool:
    return user.role == ROLE_SUPER


def can_manage_org(user: User) -> bool:
    return user.role in (ROLE_SUPER, ROLE_SCHOOL)


def can_manage_indicator(user: User) -> bool:
    return user.role in (ROLE_SUPER, ROLE_SCHOOL, ROLE_GRADE)


def can_export_archive(user: User) -> bool:
    return user.role in (ROLE_SUPER, ROLE_SCHOOL, ROLE_GRADE, ROLE_TEACHER)


def managed_grade_ids(db: Session, user: User) -> list[int]:
    if user.role in (ROLE_SUPER, ROLE_SCHOOL):
        return [g.id for g in db.scalars(select(Grade).order_by(Grade.sort_order))]
    if user.role == ROLE_GRADE:
        return [r.grade_id for r in db.scalars(select(UserGrade).where(UserGrade.user_id == user.id))]
    return []


def taught_class_ids(db: Session, user: User) -> list[int]:
    rows = db.scalars(select(Teaching.class_id).where(Teaching.teacher_id == user.id))
    return list(dict.fromkeys(rows))


def accessible_class_ids(db: Session, user: User) -> list[int] | None:
    """返回可访问班级 id；None 表示全校不限。"""
    if user.role in (ROLE_SUPER, ROLE_SCHOOL):
        return None
    if user.role == ROLE_GRADE:
        gids = managed_grade_ids(db, user)
        if not gids:
            return []
        return list(db.scalars(select(ClassGroup.id).where(ClassGroup.grade_id.in_(gids))))
    if user.role == ROLE_TEACHER:
        return taught_class_ids(db, user)
    return []


def accessible_grade_ids(db: Session, user: User) -> list[int] | None:
    if user.role in (ROLE_SUPER, ROLE_SCHOOL):
        return None
    if user.role == ROLE_GRADE:
        return managed_grade_ids(db, user)
    if user.role == ROLE_TEACHER:
        cids = taught_class_ids(db, user)
        if not cids:
            return []
        return list(db.scalars(select(ClassGroup.grade_id).where(ClassGroup.id.in_(cids))))
    return []


def can_access_class(db: Session, user: User, class_id: int) -> bool:
    ids = accessible_class_ids(db, user)
    return ids is None or class_id in ids


def can_access_student(db: Session, user: User, student: Student) -> bool:
    return can_access_class(db, user, student.class_id)


def can_evaluate_class(db: Session, user: User, class_id: int) -> bool:
    """只有任教该班（或管理员）可以点评。"""
    if user.role in (ROLE_SUPER, ROLE_SCHOOL):
        return True
    if user.role == ROLE_GRADE:
        ids = accessible_class_ids(db, user)
        return ids is not None and class_id in ids
    return class_id in taught_class_ids(db, user)


def can_view_grade(db: Session, user: User, grade_id: int) -> bool:
    gids = accessible_grade_ids(db, user)
    return gids is None or grade_id in gids


def scope_students(db: Session, user: User, stmt):
    """给任意 Student 查询追加数据范围条件。"""
    cids = accessible_class_ids(db, user)
    if cids is not None:
        stmt = stmt.where(Student.class_id.in_(cids or [-1]))
    return stmt


def assert_class(db: Session, user: User, class_id: int) -> None:
    if not can_access_class(db, user, class_id):
        raise PermissionError_("无权访问该班级数据")


def assert_evaluate(db: Session, user: User, class_id: int) -> None:
    if not can_evaluate_class(db, user, class_id):
        raise PermissionError_("无权点评该班级学生")


def assert_manage_org(user: User) -> None:
    if not can_manage_org(user):
        raise PermissionError_("需要学校管理员权限")


def assert_super(user: User) -> None:
    if not is_super(user):
        raise PermissionError_("需要超级管理员权限")
