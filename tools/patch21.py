import io

p = "app/pdf_templates/archive.html"
s = io.open(p, encoding="utf-8", newline="").read()
orig = s
nl = "\r\n" if "\r\n" in s else "\n"

old = (
    '        <div class="cap"><span>{{ p.caption }}</span><span class="t">{{ p.date }}</span></div>' + nl +
    '      </div>'
)
new = (
    '        <div class="cap"><span>{{ p.caption }}</span><span class="t">{{ p.date }}</span></div>' + nl +
    '        {% if page|length == 1 and (p.comment or p.teacher) %}' + nl +
    '        <div class="pnote">' + nl +
    '          {% if p.comment %}<p>{{ p.comment }}</p>{% endif %}' + nl +
    '          <div class="m">{% if p.teacher %}记录人：{{ p.teacher }}{% endif %}{% if p.names %}　观察点：{{ p.names }}{% endif %}</div>' + nl +
    '        </div>' + nl +
    '        {% endif %}' + nl +
    '      </div>'
)
assert old in s, "cap block not found"
s = s.replace(old, new, 1)

css_old = ".photo .cap .t { color: #94a3b8; flex: none; }"
css_new = (".photo .cap .t { color: #94a3b8; flex: none; }" + nl +
           "  .photo .pnote { padding: 3mm 4mm 4mm; border-top: 1px dashed #eef2f8; }" + nl +
           "  .photo .pnote p { margin: 0 0 2mm; font-size: 10pt; color: #334155; line-height: 1.75; }" + nl +
           "  .photo .pnote .m { font-size: 8.5pt; color: #94a3b8; }")
assert css_old in s, "css anchor not found"
s = s.replace(css_old, css_new, 1)

io.open(p, "w", encoding="utf-8", newline="").write(s)
print("changed:", s != orig)
