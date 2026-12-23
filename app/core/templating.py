# -*- coding: utf-8 -*-
"""Jinja2 模板环境与通用上下文。"""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from fastapi.templating import Jinja2Templates

from app.core.config import ROLE_LABELS, settings

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATE_DIR))


def _fmt_date(v, fmt: str = "%Y-%m-%d") -> str:
    if not v:
        return ""
    if isinstance(v, (datetime, date)):
        return v.strftime(fmt)
    return str(v)


def _fmt_datetime(v) -> str:
    if not v:
        return ""
    if isinstance(v, datetime):
        return v.strftime("%Y-%m-%d %H:%M")
    return str(v)


templates.env.filters["dt"] = _fmt_datetime
templates.env.filters["d"] = _fmt_date
templates.env.globals.update(
    app_name=settings.app_name,
    role_labels=ROLE_LABELS,
    today=date.today(),
)
