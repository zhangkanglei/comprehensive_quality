# -*- coding: utf-8 -*-
"""Web 层通用工具：模板渲染、flash 消息、跳转。"""
from __future__ import annotations

from urllib.parse import quote

from fastapi import Request
from fastapi.responses import RedirectResponse

from app.core.templating import templates


def flash(request: Request, message: str, category: str = "success") -> None:
    bucket = request.session.setdefault("_flashes", [])
    bucket.append([category, message])
    request.session["_flashes"] = bucket


def pop_flashes(request: Request) -> list[list[str]]:
    return request.session.pop("_flashes", []) or []


def render(request: Request, name: str, status_code: int = 200, **context):
    user = getattr(request.state, "user", None)
    context.setdefault("current_user", user)
    context["flashes"] = pop_flashes(request)
    context["request"] = request
    return templates.TemplateResponse(request, name, context, status_code=status_code)


def redirect(url: str, status_code: int = 303) -> RedirectResponse:
    return RedirectResponse(url=url, status_code=status_code)


def back(request: Request, fallback: str = "/") -> RedirectResponse:
    ref = request.headers.get("referer") or fallback
    return RedirectResponse(url=ref, status_code=303)


def safe_next(value: str | None, fallback: str = "/") -> str:
    if value and value.startswith("/") and not value.startswith("//"):
        return value
    return fallback


def q(value: str | None) -> str:
    return quote(value or "", safe="")
