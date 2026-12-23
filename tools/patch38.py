# -*- coding: utf-8 -*-
import io

css_extra = """
/* ---- 筛选栏 ---- */
.filter-bar { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; padding-bottom: 14px; }
.filter-bar .form-select, .filter-bar .form-control {
  width: auto; min-width: 132px; height: 36px; font-size: 13px; border-radius: 9px;
  border-color: var(--cq-line); padding-top: 0; padding-bottom: 0;
}
.filter-bar .form-control { min-width: 190px; }
.filter-bar .btn { height: 36px; display: inline-flex; align-items: center; }

/* ---- 班级学生迷你卡 ---- */
.student-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(196px, 1fr)); gap: 10px; }
.student-mini {
  display: flex; align-items: center; gap: 10px; padding: 10px 12px; border: 1px solid var(--cq-line);
  border-radius: 11px; background: #fff; color: inherit; text-decoration: none; transition: .15s;
}
.student-mini:hover { border-color: #bfdbfe; background: #f8fbff; }
.student-mini .min-w-0 { min-width: 0; }
.flowers-sm { font-size: 12.5px; font-weight: 600; color: #ef4444; white-space: nowrap; }
.badge-soft-primary { background: #eff6ff; color: #1d4ed8; padding: 1px 7px; border-radius: 6px; font-size: 11.5px; }
"""

p = "app/static/css/app.css"
c = io.open(p, encoding="utf-8").read()
if "/* ---- 筛选栏 ---- */" not in c:
    io.open(p, "w", encoding="utf-8", newline="").write(c.rstrip() + "\n" + css_extra)
    print("appended")
else:
    print("already")
