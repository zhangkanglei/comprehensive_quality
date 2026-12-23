# -*- coding: utf-8 -*-
from pathlib import Path

root = Path(__file__).resolve().parent.parent

# ---------- 1) 趋势补全缺失时间桶 ----------
p = root / "app" / "services" / "stats_service.py"
t = p.read_text(encoding="utf-8")
t = t.replace(
    "    trend = _aggregate_trend([(d, c, f) for d, c, f in daily_rows], span_days)",
    "    trend = _aggregate_trend([(d, c, f) for d, c, f in daily_rows], span_days, start, end)",
    1,
)

start_marker = "def _aggregate_trend("
idx = t.find(start_marker)
assert idx != -1
t = t[:idx] + '''def _aggregate_trend(rows, span_days: int, start=None, end=None) -> list[dict]:
    """把日粒度结果聚合成连续的日/周/月序列，缺失区间补 0。"""
    from collections import OrderedDict
    from datetime import date as _date, timedelta as _td

    data: dict[str, tuple[int, int]] = {}
    for d, c, f in rows:
        data[d] = (int(c), int(f or 0))

    def _sum(days: list[_date]) -> tuple[int, int]:
        c = f = 0
        for day in days:
            cc, ff = data.get(day.strftime("%Y-%m-%d"), (0, 0))
            c += cc
            f += ff
        return c, f

    if start is None or end is None:
        return [{"label": d[5:], "count": c, "flowers": f}
                for d, (c, f) in sorted(data.items())]

    first, last = start.date(), end.date()
    out: "OrderedDict[str, dict]" = OrderedDict()

    if span_days <= 45:
        cur = first
        while cur <= last:
            c, f = _sum([cur])
            out[cur.strftime("%m-%d")] = {"label": cur.strftime("%m-%d"), "count": c, "flowers": f}
            cur += _td(days=1)
    elif span_days <= 200:
        cur = first - _td(days=first.weekday())
        while cur <= last:
            c, f = _sum([cur + _td(days=i) for i in range(7)])
            out[cur.strftime("%m-%d")] = {"label": cur.strftime("%m-%d"), "count": c, "flowers": f}
            cur += _td(days=7)
    else:
        cur = first.replace(day=1)
        while cur <= last:
            if cur.month == 12:
                nxt = cur.replace(year=cur.year + 1, month=1)
            else:
                nxt = cur.replace(month=cur.month + 1)
            days = [cur + _td(days=i) for i in range((nxt - cur).days)]
            c, f = _sum(days)
            out[cur.strftime("%Y-%m")] = {"label": cur.strftime("%Y-%m"), "count": c, "flowers": f}
            cur = nxt
    return list(out.values())
'''
p.write_text(t, encoding="utf-8")

# ---------- 2) PDF 模板：压缩高度 + 用环形图替代饼图 ----------
p2 = root / "app" / "pdf_templates" / "archive.html"
t2 = p2.read_text(encoding="utf-8")

t2 = t2.replace('<div id="radarChart" style="width:100%;height:78mm"></div>',
                '<div id="radarChart" style="width:100%;height:66mm"></div>', 1)
t2 = t2.replace('<div id="l1Chart" style="width:100%;height:52mm"></div>',
                '<div id="l1Chart" style="width:100%;height:42mm"></div>', 1)

old_pie = '''      <div style="width:62mm">
        <div class="chart-title">评价类型占比</div>
        <div id="pieChart" style="width:100%;height:68mm"></div>
        <div style="margin-top:4mm;font-size:9pt;color:#64748b;line-height:1.9">
          <div>表扬行为：{{ stats.praise_count }} 次</div>
          <div>待改进行为：{{ stats.improve_count }} 次</div>
          <div>记录照片：{{ photo_count }} 张</div>
        </div>
      </div>'''
new_pie = '''      <div style="width:64mm">
        <div class="chart-title">评价类型占比</div>
        <div class="donut" style="--p:{{ stats.praise_ratio }}">
          <div class="donut-in"><b>{{ stats.praise_ratio }}%</b><span>表扬占比</span></div>
        </div>
        <div class="ratio-legend">
          <div><i style="background:#1d4ed8"></i>表扬行为 {{ stats.praise_count }} 次</div>
          <div><i style="background:#f59e0b"></i>待改进行为 {{ stats.improve_count }} 次</div>
          <div><i style="background:#cbd5e1"></i>记录照片 {{ photo_count }} 张</div>
        </div>
      </div>'''
assert old_pie in t2, "pie block not found"
t2 = t2.replace(old_pie, new_pie, 1)

# 移除 ECharts 饼图初始化
old_js = t2[t2.find("      var pieEl = document.getElementById('pieChart');"):]
end_idx = old_js.find("    } catch (e) {")
assert end_idx > 0
old_js = old_js[:end_idx]
t2 = t2.replace(old_js, "", 1)

# 补充环形图样式
css_anchor = "  .summary {"
assert css_anchor in t2
extra_css = '''  .donut {
    width: 44mm; height: 44mm; border-radius: 50%; margin: 3mm auto 4mm; position: relative;
    background: conic-gradient(#1d4ed8 calc(var(--p) * 1%), #f59e0b 0);
  }
  .donut-in {
    position: absolute; inset: 7mm; background: #fff; border-radius: 50%;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
  }
  .donut-in b { font-size: 15pt; color: #1d4ed8; line-height: 1.1; }
  .donut-in span { font-size: 7.5pt; color: #94a3b8; }
  .ratio-legend { font-size: 8.5pt; color: #475569; line-height: 2; }
  .ratio-legend i { display: inline-block; width: 2.4mm; height: 2.4mm; border-radius: 1px;
    margin-right: 2mm; vertical-align: middle; }

'''
t2 = t2.replace(css_anchor, extra_css + css_anchor, 1)

p2.write_text(t2, encoding="utf-8")
print("trend fill + donut patched")
