# -*- coding: utf-8 -*-
import io

# 1) base.html 全局引入 echarts（放在 bootstrap 之前）
p = "app/templates/base.html"
s = io.open(p, encoding="utf-8").read()
if "/static/vendor/echarts.min.js" not in s:
    anchor = '<script src="/static/vendor/bootstrap.bundle.min.js"></script>'
    assert anchor in s
    s = s.replace(anchor, '<script src="/static/vendor/echarts.min.js"></script>\n' + anchor, 1)
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("base: echarts injected")
else:
    print("base: echarts already present")

# 2) 移除各页面重复引入
for f in ("app/templates/analysis.html", "app/templates/dashboard_admin.html",
          "app/templates/statistics.html", "app/templates/student_analysis.html"):
    s = io.open(f, encoding="utf-8").read()
    line = '<script src="/static/vendor/echarts.min.js"></script>'
    if line in s:
        s = s.replace(line + "\n", "").replace(line, "")
        io.open(f, "w", encoding="utf-8", newline="").write(s)
        print(f, "removed dup echarts")
    else:
        print(f, "no dup")

# 3) 补充缺失组件样式
css_extra = """
/* ---- 组件补充 ---- */
.fs-14 { font-size: 14px; }
.fs-16 { font-size: 16px; }
.fw-600 { font-weight: 600; }
.fw-700 { font-weight: 700; }
.text-danger { color: #dc2626 !important; }

.avatar.xl { width: 76px; height: 76px; font-size: 28px; }
.avatar.sm { width: 26px; height: 26px; font-size: 12px; }

.stat-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; margin-top: 6px; }
.stat-row > div { text-align: center; }
.stat-num { font-size: 21px; font-weight: 700; color: var(--cq-ink); line-height: 1.2; }
.stat-label { font-size: 11.5px; color: var(--cq-muted); margin-top: 2px; }

.progress-thin { height: 6px; border-radius: 999px; background: #eef2f7; overflow: hidden; }
.progress-thin > span { display: block; height: 100%; border-radius: 999px; background: var(--cq-primary); }
.progress-thin > span.warn { background: #f97316; }

.timeline-item { display: flex; gap: 10px; padding: 11px 0; border-bottom: 1px dashed #eef2f7; }
.timeline-item:last-child { border-bottom: 0; }
.timeline-dot { width: 8px; height: 8px; border-radius: 50%; background: #22c55e; margin-top: 7px; flex: 0 0 auto; }
.timeline-dot.warn { background: #f97316; }
.timeline-body { flex: 1; min-width: 0; }

.card-header {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  background: #fff; border-bottom: 1px solid var(--cq-line); padding: 13px 16px;
}
.card-header .card-title { font-size: 14.5px; font-weight: 600; color: var(--cq-ink); margin: 0; }

.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 18px; }
.page-head h1 { font-size: 22px; font-weight: 700; margin: 4px 0 4px; letter-spacing: -.01em; }
.page-sub { color: var(--cq-muted); font-size: 13px; margin: 0; }
.crumb { font-size: 12.5px; color: var(--cq-muted); }
.crumb a { color: var(--cq-primary); }

.chip-group { display: flex; flex-wrap: wrap; gap: 7px; }
.chip {
  display: inline-flex; align-items: center; gap: 6px; padding: 6px 11px; border-radius: 9px;
  border: 1px solid var(--cq-line); background: #fff; font-size: 12.5px; color: var(--cq-ink);
  cursor: pointer; transition: .15s; user-select: none;
}
.chip:hover { border-color: #bfdbfe; background: #f8fbff; }
.chip.on { border-color: var(--cq-primary); background: #eff6ff; color: var(--cq-primary-dark); font-weight: 600; }
.chip .plus { font-size: 11px; color: #16a34a; }
.chip.improve { border-color: #fed7aa; background: #fffbf5; }
.chip.improve:hover { border-color: #fdba74; }
.chip.improve.on { border-color: #f97316; background: #fff7ed; color: #c2410c; }
.chip.improve .plus { color: #ea580c; }
"""

p = "app/static/css/app.css"
c = io.open(p, encoding="utf-8").read()
if "/* ---- 组件补充 ---- */" not in c:
    io.open(p, "w", encoding="utf-8", newline="").write(c.rstrip() + "\n" + css_extra)
    print("css: extra appended")
else:
    print("css: already appended")
