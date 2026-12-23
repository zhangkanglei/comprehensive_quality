import io

# 1) l1 固定 5 个五育维度（缺失补 0）
p = "app/services/pdf_service.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
old = '''    labels = [n for n in order if n in m] + [x["name"] for x in by_l1 if x["name"] not in order]'''.replace("\n", nl)
new = '''    labels = order + [x["name"] for x in by_l1 if x["name"] not in order]'''.replace("\n", nl)
assert old in s, "l1 labels line not found"
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("l1 ok")

# 2) 雷达图 lineStyle/areaStyle 提到 series 级，保证连线与填充生效
p2 = "app/pdf_templates/archive.html"
t = io.open(p2, encoding="utf-8", newline="").read()
nl2 = "\r\n" if "\r\n" in t else "\n"
old2 = '''          series: [{
            type: 'radar',
            data: [{
              value: CHARTS.radar.values,
              name: '评价行为次数',
              areaStyle: { color: 'rgba(29,78,216,.18)' },
              lineStyle: { color: '#1d4ed8', width: 2 },
              itemStyle: { color: '#1d4ed8' }
            }]
          }]'''.replace("\n", nl2)
new2 = '''          series: [{
            type: 'radar',
            symbolSize: 5,
            lineStyle: { color: '#1d4ed8', width: 2 },
            itemStyle: { color: '#1d4ed8' },
            areaStyle: { color: 'rgba(29,78,216,.18)' },
            data: [{ value: CHARTS.radar.values, name: '评价行为次数' }]
          }]'''.replace("\n", nl2)
assert old2 in t, "radar series block not found"
t = t.replace(old2, new2, 1)
io.open(p2, "w", encoding="utf-8", newline="").write(t)
print("radar ok")
