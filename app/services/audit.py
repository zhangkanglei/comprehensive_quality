# -*- coding: utf-8 -*-
"""审计日志：所有关键写操作统一调用。"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import AuditLog, User


def log(db: Session, user: User | None, action: str, target_type: str = "",
        target_id: str | int | None = None, detail: str = "",
        result: str = "success", ip: str | None = None, commit: bool = False) -> None:
    row = AuditLog(
        user_id=user.id if user else None,
        username=user.username if user else "anonymous",
        action=action,
        target_type=target_type or None,
        target_id=str(target_id) if target_id is not None else None,
        detail=(detail or "")[:2000],
        result=result,
        ip=ip,
    )
    db.add(row)
    if commit:
        db.commit()
