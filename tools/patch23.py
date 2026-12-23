import io

p = "app/services/pdf_service.py"
s = io.open(p, encoding="utf-8", newline="").read()
old = '        "keywords": [x["name"] for x in stats.get("top_l3", [])[:8]],'
new = ('        "keywords": [x["name"] for x in stats.get("top_l3", [])\n'
       '                     if x.get("type") == "praise"][:8],')
assert old in s, "keywords line not found"
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
