import io

p = "app/services/pdf_service.py"
s = io.open(p, encoding="utf-8").read()
old = "    Semester, Student,\n)"
new = "    Semester, Student, User,\n)"
if old in s:
    s = s.replace(old, new)
    io.open(p, "w", encoding="utf-8").write(s)
    print("patched")
else:
    print("not found")
    i = s.find("from app.models import")
    print(repr(s[i:i + 260]))
