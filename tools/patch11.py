# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "pdf_templates" / "archive.html"
t = p.read_text(encoding="utf-8")

pairs = [
    ('<div id="radarChart" style="width:100%;height:88mm"></div>',
     '<div id="radarChart" style="width:100%;height:78mm"></div>'),
    ('<div id="trendChart" style="width:100%;height:80mm"></div>',
     '<div id="trendChart" style="width:100%;height:100mm"></div>'),
    ('<div id="pieChart" style="width:100%;height:52mm"></div>',
     '<div id="pieChart" style="width:100%;height:68mm"></div>'),
    # 趋势 X 轴标签
    ("xAxis: { type: 'category', data: CHARTS.trend.labels, boundaryGap: false, axisLine: { lineStyle: { color: '#e2e8f0' } }, axisLabel: { color: '#94a3b8' } },",
     "xAxis: { type: 'category', data: CHARTS.trend.labels, boundaryGap: false, axisLine: { lineStyle: { color: '#e2e8f0' } }, axisLabel: { color: '#94a3b8', fontSize: 9, interval: 'auto', hideOverlap: true, margin: 8 } },"),
    # 饼图标签内嵌 + 图例置底
    ("""          tooltip: { trigger: 'item' },
          series: [{
            type: 'pie', radius: ['48%', '74%'], center: ['50%', '50%'],
            label: { fontSize: 9, color: '#64748b', formatter: '{b}\\n{d}%' },""",
     """          tooltip: { trigger: 'item' },
          legend: { bottom: 0, itemWidth: 9, itemHeight: 9, textStyle: { fontSize: 9, color: '#64748b' } },
          series: [{
            type: 'pie', radius: ['42%', '62%'], center: ['50%', '42%'],
            label: { position: 'inside', fontSize: 9, color: '#fff', formatter: '{d}%' },
            labelLine: { show: false },"""),
]

for old, new in pairs:
    assert old in t, f"not found: {old[:60]}"
    t = t.replace(old, new, 1)

p.write_text(t, encoding="utf-8")
print("pdf chart layout patched")
