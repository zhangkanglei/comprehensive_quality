# -*- coding: utf-8 -*-
from pathlib import Path

root = Path(__file__).resolve().parent.parent

# ---------- pdf_service: 成长关键词 ----------
p = root / "app" / "services" / "pdf_service.py"
t = p.read_text(encoding="utf-8")
old = '        "charts": charts,'
new = '''        "keywords": [x["name"] for x in stats.get("top_l3", [])[:8]],
        "charts": charts,'''
assert old in t
t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8")

# ---------- 模板 ----------
p2 = root / "app" / "pdf_templates" / "archive.html"
t2 = p2.read_text(encoding="utf-8")

# 1) 照片少时单列大图
old_photos = '<div class="photos">'
new_photos = '<div class="photos{% if page|length <= 2 %} single{% endif %}">'
assert old_photos in t2
t2 = t2.replace(old_photos, new_photos, 1)

# 2) 评语页加成长关键词
old_sign = '''      <div class="sign-line">
        <span>教师签名：{{ comment.teacher_name if comment else "" }}</span>
        <span>{{ comment.teacher_comment_at.strftime("%Y-%m-%d") if comment and comment.teacher_comment_at else "" }}</span>
      </div>'''
new_sign = old_sign + '''
      <div class="keywords">
        <div class="kw-title">本学期成长关键词</div>
        <div class="kw-list">
          {% for k in keywords %}<span>{{ k }}</span>{% endfor %}
          {% if not keywords %}<span>暂无记录</span>{% endif %}
        </div>
      </div>'''
assert old_sign in t2
t2 = t2.replace(old_sign, new_sign, 1)

# 3) 样式
css_anchor = "  .donut {"
extra = '''  .photos.single { grid-template-columns: 1fr; }
  .photos.single .photo { height: 104mm; }
  .keywords { margin-top: 12mm; }
  .kw-title { font-size: 9.5pt; color: #64748b; margin-bottom: 4mm; letter-spacing: .5px; }
  .kw-list { display: flex; flex-wrap: wrap; gap: 2.5mm; }
  .kw-list span {
    display: inline-block; padding: 1.8mm 4mm; border-radius: 20px;
    background: #eef4ff; color: #1d4ed8; font-size: 9pt;
  }
'''
assert css_anchor in t2
t2 = t2.replace(css_anchor, extra + css_anchor, 1)

p2.write_text(t2, encoding="utf-8")
print("photo/keywords patched")
