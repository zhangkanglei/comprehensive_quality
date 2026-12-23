# -*- coding: utf-8 -*-
"""受保护的媒体文件访问：必须登录，且限制在 uploads 目录内。"""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from app.core.config import settings
from app.core.permissions import PermissionError_

router = APIRouter()

ALLOWED_DIRS = {"avatars", "evaluation", "thumbs", "brand"}


@router.get("/media/{path:path}")
def media(path: str, request: Request):
    if not getattr(request.state, "user", None):
        raise PermissionError_("请先登录后查看")
    base = settings.upload_dir.resolve()
    target = (base / path).resolve()
    try:
        target.relative_to(base)
    except ValueError:
        raise PermissionError_("非法路径")
    if len(target.parts) <= len(base.parts) or target.parts[len(base.parts)] not in ALLOWED_DIRS:
        raise PermissionError_("非法资源目录")
    if not target.is_file():
        raise PermissionError_("文件不存在")
    return FileResponse(str(target), headers={"Cache-Control": "private, max-age=600"})
