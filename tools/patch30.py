import io

p = "app/templates/student_detail.html"
s = io.open(p, encoding="utf-8", newline="").read()
old = "{{ r.items|map(attribute='l3_name')|join('、') if r.items else '综合点评' }}"
if old not in s:
    # 文件里的实际文本可能被 shell 编码影响，用正则兜底
    import re
    s2, n = re.subn(r"\{\{ r\.items\|map\(attribute='l3_name'\)\|join\('[^']*'\) if r\.items else '[^']*' \}\}",
                    "{{ r['items']|map(attribute='l3_name')|join('、') if r['items'] else '综合点评' }}", s)
    print("regex replaced:", n)
    s = s2
else:
    s = s.replace(old, "{{ r['items']|map(attribute='l3_name')|join('、') if r['items'] else '综合点评' }}")
    print("direct replaced")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("has getitem:", "r['items']" in s)
