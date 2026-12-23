# -*- coding: utf-8 -*-
import io

p = "app/main.py"
s = io.open(p, encoding="utf-8").read()

anchor = "import logging\n"
inject = """import sys
from pathlib import Path

# 允许 `python app/main.py` 直接运行（PyCharm 点击运行也走这条路径）
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import logging
"""

if "允许 `python app/main.py` 直接运行" not in s:
    s = s.replace(anchor, inject, 1)
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("injected path fix")
else:
    print("already")
