# -*- coding: utf-8 -*-
"""全部数据模型（统一 cq_ 前缀，避免与库中其他业务表冲突）。"""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    BigInteger, Boolean, Date, DateTime, ForeignKey, Index, Integer, SmallInteger,
    String, Text, UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class School(Base):
    __tablename__ = "cq_school"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, default="艾瑞德学校")
    logo_path: Mapped[str | None] = mapped_column(String(255))
    motto: Mapped[str | None] = mapped_column(String(200))
    cover_bg: Mapped[str | None] = mapped_column(String(255))
    back_cover_bg: Mapped[str | None] = mapped_column(String(255))
    inner_bg: Mapped[str | None] = mapped_column(String(255))
    message: Mapped[str | None] = mapped_column(Text)          # 校长寄语
    message_sign: Mapped[str | None] = mapped_column(String(120))  # 寄语落款
    message_bg: Mapped[str | None] = mapped_column(String(255))
    closing_text: Mapped[str | None] = mapped_column(Text)      # 封底结束语
    primary_color: Mapped[str] = mapped_column(String(20), default="#1f6feb")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class User(Base):
    __tablename__ = "cq_user"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    real_name: Mapped[str] = mapped_column(String(64), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32))
    role: Mapped[str] = mapped_column(String(32), nullable=False, default="teacher", index=True)
    department: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[int] = mapped_column(SmallInteger, default=1, nullable=False)  # 1启用 0停用
    must_change_password: Mapped[int] = mapped_column(SmallInteger, default=0)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    teachings: Mapped[list["Teaching"]] = relationship(back_populates="teacher", cascade="all, delete-orphan")
    grades: Mapped[list["UserGrade"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class UserGrade(Base):
    """年级管理员负责的年级范围。"""
    __tablename__ = "cq_user_grade"
    __table_args__ = (UniqueConstraint("user_id", "grade_id", name="uq_user_grade"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_user.id", ondelete="CASCADE"), index=True)
    grade_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_grade.id", ondelete="CASCADE"), index=True)

    user: Mapped[User] = relationship(back_populates="grades")


class Grade(Base):
    __tablename__ = "cq_grade"
    __table_args__ = (UniqueConstraint("name", name="uq_grade_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    code: Mapped[str | None] = mapped_column(String(32))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[int] = mapped_column(SmallInteger, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    classes: Mapped[list["ClassGroup"]] = relationship(back_populates="grade")


class ClassGroup(Base):
    __tablename__ = "cq_class"
    __table_args__ = (UniqueConstraint("grade_id", "name", name="uq_class_grade_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    grade_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_grade.id"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    head_teacher_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("cq_user.id"))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[int] = mapped_column(SmallInteger, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    grade: Mapped[Grade] = relationship(back_populates="classes")
    head_teacher: Mapped[User | None] = relationship(foreign_keys=[head_teacher_id])


class Student(Base):
    __tablename__ = "cq_student"
    __table_args__ = (
        UniqueConstraint("student_no", name="uq_student_no"),
        Index("ix_student_class_status", "class_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_no: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    gender: Mapped[str] = mapped_column(String(8), default="男")
    grade_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_grade.id"), nullable=False, index=True)
    class_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_class.id"), nullable=False, index=True)
    avatar_path: Mapped[str | None] = mapped_column(String(255))
    enroll_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[int] = mapped_column(SmallInteger, default=1)  # 1在读 0停用/离校
    remark: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    grade: Mapped[Grade] = relationship()
    class_group: Mapped[ClassGroup] = relationship()


class Teaching(Base):
    """教师任教关系。is_head_teacher=1 表示该班有效班主任。"""
    __tablename__ = "cq_teaching"
    __table_args__ = (UniqueConstraint("teacher_id", "class_id", name="uq_teaching"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    teacher_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_user.id", ondelete="CASCADE"), index=True)
    class_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_class.id", ondelete="CASCADE"), index=True)
    subject: Mapped[str | None] = mapped_column(String(64))
    is_head_teacher: Mapped[int] = mapped_column(SmallInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    teacher: Mapped[User] = relationship(back_populates="teachings")
    class_group: Mapped[ClassGroup] = relationship()


class Template(Base):
    """评价模板（指标体系容器）。"""
    __tablename__ = "cq_template"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    scope: Mapped[str] = mapped_column(String(16), default="school")  # school/grade/class
    grade_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("cq_grade.id"))
    is_default: Mapped[int] = mapped_column(SmallInteger, default=0)
    status: Mapped[int] = mapped_column(SmallInteger, default=1)
    remark: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    indicators: Mapped[list["Indicator"]] = relationship(back_populates="template")


class TemplateApply(Base):
    """模板应用范围：target_type=school 时 target_id=0。"""
    __tablename__ = "cq_template_apply"
    __table_args__ = (UniqueConstraint("template_id", "target_type", "target_id", name="uq_template_apply"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    template_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_template.id", ondelete="CASCADE"), index=True)
    target_type: Mapped[str] = mapped_column(String(16), nullable=False)
    target_id: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Indicator(Base):
    """三级指标：level=1/2/3，父子通过 parent_id 关联。"""
    __tablename__ = "cq_indicator"
    __table_args__ = (
        UniqueConstraint("template_id", "parent_id", "name", name="uq_indicator_name"),
        Index("ix_indicator_template_level", "template_id", "level", "sort_order"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    template_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_template.id", ondelete="CASCADE"), index=True)
    parent_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("cq_indicator.id", ondelete="CASCADE"))
    level: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255))
    eval_type: Mapped[str | None] = mapped_column(String(16))  # praise / improve，仅三级指标有效
    default_flowers: Mapped[int] = mapped_column(Integer, default=1)
    color: Mapped[str | None] = mapped_column(String(20))
    icon: Mapped[str | None] = mapped_column(String(32))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[int] = mapped_column(SmallInteger, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    template: Mapped[Template] = relationship(back_populates="indicators")


class Semester(Base):
    __tablename__ = "cq_semester"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_current: Mapped[int] = mapped_column(SmallInteger, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Evaluation(Base):
    """一次点评（可包含多个行为指标、多个学生各自一条）。"""
    __tablename__ = "cq_evaluation"
    __table_args__ = (
        Index("ix_eval_student_time", "student_id", "evaluated_at"),
        Index("ix_eval_class_time", "class_id", "evaluated_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_student.id"), nullable=False, index=True)
    teacher_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_user.id"), nullable=False, index=True)
    grade_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_grade.id"), nullable=False)
    class_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_class.id"), nullable=False)
    semester_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("cq_semester.id"))
    eval_type: Mapped[str] = mapped_column(String(16), default="praise")  # praise/improve/mixed
    flowers: Mapped[int] = mapped_column(Integer, default=0)
    comment: Mapped[str | None] = mapped_column(Text)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=datetime.now)
    status: Mapped[int] = mapped_column(SmallInteger, default=1)  # 1正常 2已撤销
    revoked_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("cq_user.id"))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    student: Mapped[Student] = relationship()
    teacher: Mapped[User] = relationship(foreign_keys=[teacher_id])
    items: Mapped[list["EvaluationItem"]] = relationship(back_populates="evaluation", cascade="all, delete-orphan")
    photos: Mapped[list["EvaluationPhoto"]] = relationship(back_populates="evaluation", cascade="all, delete-orphan")


class EvaluationItem(Base):
    """点评明细，保存指标名称快照，指标后续改名/停用不影响历史记录。"""
    __tablename__ = "cq_evaluation_item"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evaluation_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_evaluation.id", ondelete="CASCADE"), index=True)
    indicator_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("cq_indicator.id", ondelete="SET NULL"))
    l1_name: Mapped[str] = mapped_column(String(64), nullable=False)
    l2_name: Mapped[str] = mapped_column(String(64), nullable=False)
    l3_name: Mapped[str] = mapped_column(String(64), nullable=False)
    eval_type: Mapped[str] = mapped_column(String(16), nullable=False)
    flowers: Mapped[int] = mapped_column(Integer, default=0)

    evaluation: Mapped[Evaluation] = relationship(back_populates="items")


class EvaluationPhoto(Base):
    __tablename__ = "cq_evaluation_photo"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evaluation_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_evaluation.id", ondelete="CASCADE"), index=True)
    student_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_student.id"), index=True)
    file_path: Mapped[str] = mapped_column(String(255), nullable=False)
    thumb_path: Mapped[str | None] = mapped_column(String(255))
    file_size: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    evaluation: Mapped[Evaluation] = relationship(back_populates="photos")


class ArchiveComment(Base):
    """档案评语：老师对我说 / 我对自己说 / 父母对我说。"""
    __tablename__ = "cq_archive_comment"
    __table_args__ = (UniqueConstraint("student_id", "semester_id", name="uq_archive_comment"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    student_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_student.id", ondelete="CASCADE"), index=True)
    semester_id: Mapped[int] = mapped_column(Integer, ForeignKey("cq_semester.id", ondelete="CASCADE"))
    teacher_comment: Mapped[str | None] = mapped_column(Text)
    teacher_name: Mapped[str | None] = mapped_column(String(64))
    teacher_comment_at: Mapped[datetime | None] = mapped_column(DateTime)
    self_comment: Mapped[str | None] = mapped_column(Text)
    parent_comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class AuditLog(Base):
    __tablename__ = "cq_audit_log"
    __table_args__ = (Index("ix_audit_created", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(BigInteger)
    username: Mapped[str | None] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    target_type: Mapped[str | None] = mapped_column(String(32))
    target_id: Mapped[str | None] = mapped_column(String(64))
    detail: Mapped[str | None] = mapped_column(Text)
    result: Mapped[str] = mapped_column(String(16), default="success")
    ip: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class LoginLog(Base):
    __tablename__ = "cq_login_log"
    __table_args__ = (Index("ix_login_name_time", "username", "created_at"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), nullable=False)
    ip: Mapped[str | None] = mapped_column(String(64))
    success: Mapped[int] = mapped_column(SmallInteger, default=0)
    user_agent: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
