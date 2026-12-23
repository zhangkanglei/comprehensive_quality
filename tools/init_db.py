# -*- coding: utf-8 -*-
"""初始化数据库结构（幂等）：仅创建缺失的表，不删除、不覆盖任何已有数据。

用法：
    python tools/init_db.py --dry-run     # 只打印将要创建的表
    python tools/init_db.py --apply       # 实际建表
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import create_engine, inspect  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.database import Base  # noqa: E402
import app.models  # noqa: F401,E402  确保模型已注册


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    engine = create_engine(settings.admin_database_url, pool_pre_ping=True)
    existing = set(inspect(engine).get_table_names())
    planned = [t.name for t in Base.metadata.sorted_tables]
    to_create = [n for n in planned if n not in existing]

    print(f"目标库: {settings.mysql_host}:{settings.mysql_port}/{settings.mysql_database}")
    print(f"现有表: {len(existing)} 张 -> {sorted(existing) if existing else '（空库）'}")
    print(f"计划创建: {len(to_create)} 张")
    for n in to_create:
        print("  +", n)
    skipped = [n for n in planned if n in existing]
    if skipped:
        print("已存在，跳过（不改结构）:", skipped)

    if args.dry_run or not args.apply:
        print("\n[dry-run] 未执行任何修改。确认后加 --apply 执行。")
        return 0

    Base.metadata.create_all(bind=engine, checkfirst=True)
    after = set(inspect(engine).get_table_names())
    print(f"\n完成。当前表数量: {len(after)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
