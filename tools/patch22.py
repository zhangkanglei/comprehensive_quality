import io

p = "app/services/pdf_service.py"
s = io.open(p, encoding="utf-8", newline="").read()
old = "teacher_names = dict(db.execute(select(User.id, User.name)).all()) if rows else {}"
new = "teacher_names = dict(db.execute(select(User.id, User.real_name)).all()) if rows else {}"
assert old in s, "teacher_names line not found"
s = s.replace(old, new, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")

p2 = "app/pdf_templates/archive.html"
t = io.open(p2, encoding="utf-8", newline="").read()
o2 = "{% if page|length == 1 and (p.comment or p.teacher) %}"
n2 = "{% if page|length == 1 and (p.comment or p.teacher or p.names) %}"
assert o2 in t, "cond not found"
t = t.replace(o2, n2, 1)
io.open(p2, "w", encoding="utf-8", newline="").write(t)
print("ok2")
