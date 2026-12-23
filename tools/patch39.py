# -*- coding: utf-8 -*-
import io

css_extra = """
/* ---- 软标签 ---- */
.badge-soft-primary { background: #eff6ff; color: #1d4ed8; }
.badge-soft-success { background: #ecfdf5; color: #059669; }
.badge-soft-danger { background: #fef2f2; color: #dc2626; }
.badge-soft-secondary { background: #f1f5f9; color: #64748b; }
.badge-soft-primary, .badge-soft-success, .badge-soft-danger, .badge-soft-secondary {
  padding: 1.5px 7px; border-radius: 6px; font-size: 11.5px; font-weight: 500;
}
"""

p = "app/static/css/app.css"
c = io.open(p, encoding="utf-8").read()
if "/* ---- 软标签 ---- */" not in c:
    io.open(p, "w", encoding="utf-8", newline="").write(c.rstrip() + "\n" + css_extra)
    print("appended")
else:
    print("already")
