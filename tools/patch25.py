import io

p = "app/pdf_templates/archive.html"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"

old = "              return { name: n, max: Math.max.apply(null, CHARTS.radar.values.concat([3])) * 1.25 };"
new = "              return { name: n, max: _rmax };"
assert old in s, "radar max line not found"
s = s.replace(old, new, 1)

anchor = "      if (radarEl && CHARTS.radar.labels.length >= 3) {"
new_anchor = ("      var _rmax = Math.max(Math.max.apply(null, CHARTS.radar.values), 1) * 1.2;" + nl +
              anchor)
assert anchor in s
s = s.replace(anchor, new_anchor, 1)

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
