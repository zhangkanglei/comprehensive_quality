# -*- coding: utf-8 -*-
from pathlib import Path

root = Path(__file__).resolve().parent.parent

# ---------- archive.py: 统一用 assert_class 收敛班级范围 ----------
p = root / "app" / "routers" / "archive.py"
t = p.read_text(encoding="utf-8")
t = t.replace(
    "    PermissionError_, accessible_class_ids, can_evaluate_class, can_export_archive,",
    "    PermissionError_, accessible_class_ids, assert_class, can_evaluate_class, can_export_archive,",
    1,
)
t = t.replace(
    '''    if cid and not can_evaluate_class(db, user, cid) and not can_export_archive(user):
        raise PermissionError_("无权访问该班级档案")''',
    '''    if cid:
        assert_class(db, user, cid)''',
    1,
)
t = t.replace(
    "    if not can_evaluate_class(db, user, s.class_id) and not can_export_archive(user):",
    "    assert_class(db, user, s.class_id)",
)
t = t.replace(
    "    if not can_evaluate_class(db, user, class_id) and not can_export_archive(user):",
    "    assert_class(db, user, class_id)",
)
p.write_text(t, encoding="utf-8")

# ---------- stats.py: 教师不进入全校统计 ----------
p2 = root / "app" / "routers" / "stats.py"
t2 = p2.read_text(encoding="utf-8")
t2 = t2.replace(
    "from app.core.web import render",
    "from app.core.config import ROLE_TEACHER\nfrom app.core.web import redirect, render",
    1,
)
old = '''def statistics_page(request: Request, db: Session = Depends(get_db)):
    user = _user(request)'''
new = '''def statistics_page(request: Request, db: Session = Depends(get_db)):
    user = _user(request)
    if user.role == ROLE_TEACHER:
        return redirect("/analysis")'''
assert old in t2
t2 = t2.replace(old, new, 1)
p2.write_text(t2, encoding="utf-8")

print("archive/stats permission patched")
