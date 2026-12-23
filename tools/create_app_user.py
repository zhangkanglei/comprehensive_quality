# -*- coding: utf-8 -*-
"""创建应用专用数据库账号（仅授权 comprehensive_quality 库），并写回 .env。

- 不使用 root 作为应用日常连接账号（符合项目安全要求）。
- 幂等：账号已存在时只重置密码与权限。
"""
from __future__ import annotations

import re
import secrets
import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pymysql  # noqa: E402

from app.core.config import BASE_DIR, settings  # noqa: E402

APP_USER = "cq_app"
APP_HOST = "%"


def gen_password() -> str:
    alphabet = string.ascii_letters + string.digits
    body = "".join(secrets.choice(alphabet) for _ in range(14))
    return "Cq" + body + "9"


def main() -> int:
    admin_user = settings.mysql_admin_user or settings.mysql_user
    admin_pwd = settings.mysql_admin_password or settings.mysql_password
    if not admin_user or not admin_pwd:
        print("缺少管理员账号配置（MYSQL_ADMIN_USER / MYSQL_ADMIN_PASSWORD）")
        return 2

    pwd = sys.argv[1] if len(sys.argv) > 1 else gen_password()
    conn = pymysql.connect(host=settings.mysql_host, port=settings.mysql_port,
                           user=admin_user, password=admin_pwd, charset="utf8mb4")
    try:
        cur = conn.cursor()
        cur.execute("SELECT user, host FROM mysql.user WHERE user=%s", (APP_USER,))
        exists = cur.fetchall()
        if exists:
            cur.execute("ALTER USER %s@%s IDENTIFIED BY %s", (APP_USER, APP_HOST, pwd))
            print("账号已存在，已重置密码:", exists)
        else:
            cur.execute("CREATE USER %s@%s IDENTIFIED BY %s", (APP_USER, APP_HOST, pwd))
            print("已创建账号:", APP_USER + "@" + APP_HOST)
        db = settings.mysql_database
        grant_sql = (
            "GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES "
            "ON `" + db + "`.* TO %s@%s"
        )
        cur.execute(grant_sql, (APP_USER, APP_HOST))
        cur.execute("FLUSH PRIVILEGES")
        conn.commit()
        print("已授权仅访问:", db)
    finally:
        conn.close()

    env_path = BASE_DIR / ".env"
    text = env_path.read_text(encoding="utf-8")
    text = re.sub(r"^MYSQL_USER=.*$", "MYSQL_USER=" + APP_USER, text, flags=re.M)
    text = re.sub(r"^MYSQL_PASSWORD=.*$", "MYSQL_PASSWORD=" + pwd, text, flags=re.M)
    env_path.write_text(text, encoding="utf-8")
    print("已更新 .env 的 MYSQL_USER / MYSQL_PASSWORD")

    test = pymysql.connect(host=settings.mysql_host, port=settings.mysql_port,
                           user=APP_USER, password=pwd, database=settings.mysql_database,
                           charset="utf8mb4", connect_timeout=8)
    try:
        with test.cursor() as c:
            c.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=%s",
                      (settings.mysql_database,))
            print("cq_app 连接成功，可见表数量:", c.fetchone()[0])
    finally:
        test.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
