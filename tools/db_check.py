# -*- coding: utf-8 -*-
"""只读检查目标数据库现状，不做任何修改。"""
import sys
import pymysql

HOST = "8.130.162.244"
PORT = 3306
USER = "root"
PASSWORD = "Lylg@2026"
DB = "comprehensive_quality"

conn = pymysql.connect(
    host=HOST, port=PORT, user=USER, password=PASSWORD, database=DB,
    charset="utf8mb4", connect_timeout=10, read_timeout=20,
)
try:
    cur = conn.cursor()
    cur.execute("SELECT VERSION()")
    print("MySQL version:", cur.fetchone()[0])
    cur.execute("SELECT DATABASE()")
    print("current db:", cur.fetchone()[0])
    cur.execute("SHOW TABLES")
    tables = [r[0] for r in cur.fetchall()]
    print("table count:", len(tables))
    for t in tables:
        cur.execute("SELECT COUNT(*) FROM `%s`" % t)
        cnt = cur.fetchone()[0]
        cur.execute(
            "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_KEY "
            "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s "
            "ORDER BY ORDINAL_POSITION", (DB, t))
        cols = cur.fetchall()
        print("\n=== %s (rows=%s) ===" % (t, cnt))
        for c in cols:
            print("   %-24s %-22s null=%s key=%s" % c)
    cur.execute("SELECT @@character_set_database, @@collation_database")
    print("\ncharset:", cur.fetchone())
finally:
    conn.close()
