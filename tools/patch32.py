# -*- coding: utf-8 -*-
import io

p = "app/templates/base.html"
s = io.open(p, encoding="utf-8").read()
old = '<div>{{ app_name }}<small>'
new = "<div class=\"brand-name\">{{ app_name|replace('综合素质评价系统', '') }}<small>"
assert old in s, "brand block not found"
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("base patched")

# CSS: brand-name + spark svg
p = "app/static/css/app.css"
c = io.open(p, encoding="utf-8").read()
c = c.replace(
    ".brand small { display: block; font-size: 11px; font-weight: 400; color: #94a3b8; margin-top: 2px; }",
    ".brand .brand-name { font-size: 14.5px; line-height: 1.3; }\n.brand small { display: block; font-size: 11px; font-weight: 400; color: #94a3b8; margin-top: 2px; letter-spacing: .04em; }",
)
c = c.replace(
    ".stat .spark { position: absolute; right: 14px; top: 16px; font-size: 22px; opacity: .16; }",
    ".stat .spark { position: absolute; right: 14px; top: 14px; width: 22px; height: 22px; color: #64748b; opacity: .28; }\n.stat .spark svg { width: 100%; height: 100%; display: block; }",
)
io.open(p, "w", encoding="utf-8", newline="").write(c)
print("css patched")

ICONS = {
    "users": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="8" r="3.2"/><path d="M3 19c0-3 2.7-5 6-5s6 2 6 5"/><path d="M16.5 8.4a2.8 2.8 0 0 1 0 5.2"/><path d="M18.4 19c0-2.1-.8-3.6-2.2-4.4"/></svg>',
    "chat": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20 5H4v11h11l5 4z"/><path d="M8 9.5h8M8 12.5h5"/></svg>',
    "award": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="9" r="4.6"/><path d="M9.4 13.4 8 21l4-2.2L16 21l-1.4-7.6"/></svg>',
    "alert": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8.4"/><path d="M12 7.8v4.8"/><circle cx="12" cy="16.2" r=".9" fill="currentColor" stroke="none"/></svg>',
}
order = ["users", "chat", "award", "alert"]

for f in ("app/templates/dashboard_admin.html", "app/templates/dashboard_teacher.html"):
    s = io.open(f, encoding="utf-8").read()
    n = s.count('<div class="spark">?</div>')
    if n == 0:
        n = s.count('<div class="spark">？</div>')
    print(f, "spark count", n)
    i = 0
    out = []
    pos = 0
    while True:
        j = s.find('<div class="spark">', pos)
        if j < 0:
            out.append(s[pos:])
            break
        k = s.find("</div>", j)
        out.append(s[pos:j])
        icon = ICONS[order[i % 4]]
        out.append('<div class="spark">' + icon + "</div>")
        pos = k + len("</div>")
        i += 1
    io.open(f, "w", encoding="utf-8", newline="").write("".join(out))
    print(f, "icons", i)
