# -*- coding: utf-8 -*-
"""应用入口：中间件、静态资源、路由注册、统一异常处理。"""
from __future__ import annotations

import sys
from pathlib import Path

# 允许 `python app/main.py` 直接运行（PyCharm 点击运行也走这条路径）
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.permissions import PermissionError_
from app.core.web import render
from app.models import User
from app.routers import (
    api, archive, auth, dashboard, evaluation, indicators, media, org,
    settings as settings_router, stats,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("cq")

BASE_DIR = Path(__file__).resolve().parent


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("启动 %s，数据库 %s:%s/%s", settings.app_name, settings.mysql_host,
                settings.mysql_port, settings.mysql_database)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan, docs_url=None, redoc_url=None)

# 移动端 H5 可能部署在不同端口/域名，API 使用 Bearer Token 而非 Cookie，
# 因此放开跨域且不携带凭证，避免浏览器预检失败。
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.middleware("http")
async def load_current_user(request: Request, call_next):
    request.state.user = None
    session = getattr(request, "session", None)
    uid = session.get("uid") if session is not None else None
    if uid:
        db = SessionLocal()
        try:
            user = db.get(User, uid)
            if user and user.status == 1:
                db.expunge(user)
                request.state.user = user
        finally:
            db.close()
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    return response


app.add_middleware(
    SessionMiddleware,
    secret_key=settings.secret_key,
    session_cookie="cq_session",
    max_age=settings.session_max_age,
    same_site="lax",
    https_only=settings.env == "production",
)


@app.exception_handler(PermissionError_)
async def permission_handler(request: Request, exc: PermissionError_):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"ok": False, "message": str(exc)}, status_code=403)
    return render(request, "error.html", status_code=403, page_title="无权访问", code=403,
                  message=str(exc) or "您没有权限访问该页面")


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"ok": False, "message": str(exc.detail)}, status_code=exc.status_code)
    if exc.status_code == 401:
        return render(request, "error.html", status_code=401, page_title="请先登录", code=401,
                      message="登录状态已失效，请重新登录")
    return render(request, "error.html", status_code=exc.status_code, page_title="页面不存在", code=exc.status_code,
                  message=str(exc.detail) or "页面不存在或已被移除")


@app.exception_handler(Exception)
async def unhandled_handler(request: Request, exc: Exception):
    logger.exception("未处理异常: %s %s", request.method, request.url.path)
    if request.url.path.startswith("/api/"):
        return JSONResponse({"ok": False, "message": "服务器内部错误"}, status_code=500)
    return render(request, "error.html", status_code=500, page_title="系统错误", code=500,
                  message="系统处理出现异常，请稍后重试或联系管理员")


@app.get("/healthz")
def healthz():
    return {"ok": True, "app": settings.app_name}


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(org.router)
app.include_router(indicators.router)
app.include_router(evaluation.router)
app.include_router(stats.router)
app.include_router(archive.router)
app.include_router(settings_router.router)
app.include_router(media.router)
app.include_router(api.router)


if __name__ == "__main__":
    # 便于在 PyCharm / VSCode 中直接点击运行
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host if hasattr(settings, "host") else "127.0.0.1",
        port=8000,
        reload=False,
        log_level="info",
    )
