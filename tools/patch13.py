# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "main.py"
t = p.read_text(encoding="utf-8")
old = 'return render(request, "error.html", page_title='
n = t.count(old)
t = t.replace(old, 'return render(request, "error.html", status_code=exc.status_code, page_title=')
p.write_text(t, encoding="utf-8")
print("replaced", n)
