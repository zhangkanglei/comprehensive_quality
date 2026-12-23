import io

p = "app/pdf_templates/archive.html"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"

old = ("            { type: 'value', name: '次数', nameTextStyle: { color: '#94a3b8', fontSize: 9 }, minInterval: 1, splitLine: { lineStyle: { color: '#eef2f8' } }, axisLabel: { color: '#94a3b8', fontSize: 9 } }," + nl +
       "            { type: 'value', name: '红花', nameTextStyle: { color: '#94a3b8', fontSize: 9 }, minInterval: 1, splitLine: { show: false }, axisLabel: { color: '#f87171', fontSize: 9 } }")
new = ("            { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: '#eef2f8' } }, axisLabel: { color: '#60a5fa', fontSize: 9 } }," + nl +
       "            { type: 'value', minInterval: 1, splitLine: { show: false }, axisLabel: { color: '#f87171', fontSize: 9 } }")
assert old in s, "yAxis block not found"
s = s.replace(old, new, 1)
s = s.replace("grid: { left: 10, right: 14, top: 34, bottom: 10, containLabel: true }",
              "grid: { left: 10, right: 22, top: 30, bottom: 10, containLabel: true }", 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
