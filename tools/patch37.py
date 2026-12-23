# -*- coding: utf-8 -*-
import io

css_extra = """
/* ---- 指标树 ---- */
.btn-xs { padding: 2px 8px; font-size: 11.5px; border-radius: 7px; line-height: 1.7; }
.ind-l1 { border-top: 1px solid var(--cq-line); padding: 14px 0 6px; }
.ind-l1:first-child { border-top: 0; padding-top: 2px; }
.ind-l2 { margin: 8px 0 6px 6px; padding: 8px 0 8px 14px; border-left: 2px solid #eef2f7; }
.ind-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.ind-title { font-weight: 600; font-size: 13.5px; color: var(--cq-ink); }
.ind-l2 .ind-title { font-weight: 500; font-size: 13px; color: #334155; }
.ind-actions { display: flex; align-items: center; gap: 6px; flex: 0 0 auto; }
.ind-l3-wrap { display: flex; flex-wrap: wrap; gap: 8px; margin: 10px 0 2px; }
.ind-chip {
  display: inline-flex; align-items: center; gap: 6px; padding: 5px 9px;
  border: 1px solid var(--cq-line); border-radius: 9px; background: #fff; font-size: 12.5px; color: var(--cq-ink);
}
.ind-chip.warn { border-color: #fed7aa; background: #fffbf5; color: #c2410c; }
.ind-chip.off { opacity: .48; }
.ind-chip .chip-ops { display: none; align-items: center; gap: 3px; }
.ind-chip:hover .chip-ops { display: inline-flex; }
.ind-chip .chip-ops button {
  border: 0; background: #f1f5f9; color: #475569; font-size: 11px; padding: 1px 5px;
  border-radius: 5px; cursor: pointer; line-height: 1.6;
}
.ind-chip .chip-ops button:hover { background: #e2e8f0; color: #1e293b; }
.ind-chip .chip-ops form { display: inline; }

.tag {
  display: inline-block; padding: 1px 7px; border-radius: 6px; background: #eff6ff;
  color: var(--cq-primary-dark); font-size: 11.5px; margin-right: 4px;
}
.badge-soft { display: inline-block; min-width: 20px; text-align: center; padding: 1px 6px; border-radius: 6px; font-size: 11.5px; font-weight: 600; }
.fs-11 { font-size: 11px; }
.opacity-75 { opacity: .75; }
.btn-outline-danger { color: #dc2626; border: 1px solid #fecaca; background: #fff; }
.btn-outline-danger:hover { background: #fef2f2; border-color: #fca5a5; color: #b91c1c; }
"""

p = "app/static/css/app.css"
c = io.open(p, encoding="utf-8").read()
if "/* ---- 指标树 ---- */" not in c:
    io.open(p, "w", encoding="utf-8", newline="").write(c.rstrip() + "\n" + css_extra)
    print("css appended")
else:
    print("already")
