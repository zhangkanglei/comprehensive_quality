# -*- coding: utf-8 -*-
"""应用配置：全部来自环境变量，代码中不出现账号密码。"""
from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


def _get(key: str, default: str = "") -> str:
    return os.getenv(key, default).strip()


class Settings:
    app_name: str = _get("APP_NAME", "综合素质评价系统")
    env: str = _get("APP_ENV", "dev")
    secret_key: str = _get("SECRET_KEY", "dev-only-insecure-key-change-me")
    # 登录态默认 10 年有效（315360000 秒）：不主动退出就一直保持登录，
    # 每次访问都会刷新 cookie 有效期，关闭浏览器、多设备同时登录均不受影响。
    session_max_age: int = int(_get("SESSION_MAX_AGE", "315360000") or 315360000)
    base_url: str = _get("BASE_URL", "http://127.0.0.1:8000")

    mysql_host: str = _get("MYSQL_HOST", "127.0.0.1")
    mysql_port: int = int(_get("MYSQL_PORT", "3306") or 3306)
    mysql_database: str = _get("MYSQL_DATABASE", "comprehensive_quality")
    mysql_user: str = _get("MYSQL_USER", "root")
    mysql_password: str = _get("MYSQL_PASSWORD", "")

    mysql_admin_user: str = _get("MYSQL_ADMIN_USER", "")
    mysql_admin_password: str = _get("MYSQL_ADMIN_PASSWORD", "")

    upload_dir: Path = BASE_DIR / _get("UPLOAD_DIR", "app/uploads")
    output_dir: Path = BASE_DIR / "app" / "output"
    max_upload_mb: int = int(_get("MAX_UPLOAD_MB", "8") or 8)
    timezone: str = _get("TIMEZONE", "Asia/Shanghai")

    @property
    def database_url(self) -> str:
        return (
            f"mysql+pymysql://{quote_plus(self.mysql_user)}:{quote_plus(self.mysql_password)}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}?charset=utf8mb4"
        )

    @property
    def admin_database_url(self) -> str:
        user = self.mysql_admin_user or self.mysql_user
        pwd = self.mysql_admin_password or self.mysql_password
        return (
            f"mysql+pymysql://{quote_plus(user)}:{quote_plus(pwd)}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}?charset=utf8mb4"
        )

    def ensure_dirs(self) -> None:
        for p in (
            self.upload_dir, self.upload_dir / "avatars", self.upload_dir / "evaluation",
            self.upload_dir / "thumbs", self.upload_dir / "brand", self.output_dir,
        ):
            p.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()

# 角色常量
ROLE_SUPER = "super_admin"
ROLE_SCHOOL = "school_admin"
ROLE_GRADE = "grade_admin"
ROLE_TEACHER = "teacher"
ROLE_LABELS = {
    ROLE_SUPER: "系统超级管理员",
    ROLE_SCHOOL: "学校管理员",
    ROLE_GRADE: "年级管理员",
    ROLE_TEACHER: "普通教师",
}
