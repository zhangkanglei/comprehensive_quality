import io

p = "app/services/pdf_service.py"
s = io.open(p, encoding="utf-8").read()
orig = s

old = '''    photos = []
    for ev in rows:
        for ph in photos_map.get(ev.id, []):
            names = "、".join(i.l3_name for i in items_map.get(ev.id, [])[:2])
            photos.append({
                "uri": img_uri(ph.thumb_path or ph.file_path),
                "date": ev.evaluated_at.strftime("%Y-%m-%d"),
                "caption": names or (ev.comment or "")[:18],
            })'''

new = '''    teacher_names = dict(db.execute(select(User.id, User.name)).all()) if rows else {}
    photos = []
    for ev in rows:
        items = items_map.get(ev.id, [])
        for ph in photos_map.get(ev.id, []):
            names = "、".join(i.l3_name for i in items[:2])
            photos.append({
                "uri": img_uri(ph.thumb_path or ph.file_path),
                "date": ev.evaluated_at.strftime("%Y-%m-%d"),
                "caption": names or (ev.comment or "")[:18],
                "names": names,
                "comment": ev.comment or "",
                "teacher": teacher_names.get(ev.teacher_id, ""),
            })'''

assert old in s, "photo block not found"
s = s.replace(old, new)

if "User," not in s and "User " not in s.split("from app.models")[1][:200]:
    pass

io.open(p, "w", encoding="utf-8").write(s)
print("changed:", s != orig)
print("has User import:", "User" in s.split("\n")[0:40].__str__())
