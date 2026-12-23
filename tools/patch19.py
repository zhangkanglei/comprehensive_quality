import io, re, sys

p = "app/pdf_templates/archive.html"
s = io.open(p, encoding="utf-8").read()
orig = s

# 1) 单列照片：改为控制图片容器高度，contain 不裁切
s = s.replace(
    ".photos.single { grid-template-columns: 1fr; }\n  .photos.single .photo { height: 104mm; }",
    ".photos.single { grid-template-columns: 1fr; }\n"
    "  .photos.single .photo .img { height: 128mm; background: #f8fafc; }\n"
    "  .photos.single .photo .img img { object-fit: contain; }\n"
    "  .photos.single.two .photo .img { height: 92mm; }",
)

# 2) 模板条件：1 张 single、2 张 single two
s = s.replace(
    '{% if page|length <= 2 %} single{% endif %}',
    '{% if page|length == 1 %} single{% elif page|length == 2 %} single two{% endif %}',
)

io.open(p, "w", encoding="utf-8").write(s)
print("changed:", s != orig)
print("single rule:", ".photos.single .photo .img" in s)
print("cond rule:", "single two{% endif %}" in s)
