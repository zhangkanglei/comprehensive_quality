# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "routers" / "org.py"
t = p.read_text(encoding="utf-8")
old = '''def students_page(request: Request, grade_id: int | None = None,
                  class_id: int | None = None, keyword: str = "",
                  status: int | None = None, page: int = 1,
                  db: Session = Depends(get_db)):
    user = _user(request)'''
new = '''def students_page(request: Request, grade_id: str = "", class_id: str = "",
                  keyword: str = "", status: str = "", page: int = 1,
                  db: Session = Depends(get_db)):
    user = _user(request)
    grade_id, class_id = _int(grade_id), _int(class_id)
    status_val = _int(status)'''
assert old in t, "students_page signature not found"
t = t.replace(old, new)
p.write_text(t, encoding="utf-8")

# 检查 _int 是否存在
assert "def _int(" in t, "_int helper missing"
print("org.py students_page patched")
