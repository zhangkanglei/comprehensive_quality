# -*- coding: utf-8 -*-
import re
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "routers" / "archive.py"
t = p.read_text(encoding="utf-8")

# 删除 assert_class 之后残留的多余 raise 行（原 if 块内部语句）
lines = t.split("\n")
out = []
for i, line in enumerate(lines):
    if line.strip().startswith('raise PermissionError_("无权') and out and out[-1].strip().startswith("assert_class("):
        continue
    out.append(line)
t = "\n".join(out)
p.write_text(t, encoding="utf-8")
print("cleaned")
