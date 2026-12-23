# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "pdf_templates" / "archive.html"
t = p.read_text(encoding="utf-8")

# 1) 照片少时单列大图
old = '<div class="photos">'
assert old in t
t = t.replace(old, '<div class="photos{% if page|length <= 2 %} single{% endif %}">', 1)

# 2) 评语页底部插入成长关键词（letters 之后）
anchor = '''    <div style="position:absolute;left:18mm;right:18mm;bottom:20mm;border-top:1px dashed #e2e8f0;padding-top:4mm;font-size:8.5pt;color:#94a3b8">'''
assert anchor in t
keywords = '''    <div class="keywords">
      <div class="kw-title">本学期成长关键词</div>
      <div class="kw-list">
        {% for k in keywords %}<span>{{ k }}</span>{% endfor %}
        {% if not keywords %}<span>暂无记录</span>{% endif %}
      </div>
    </div>

'''
t = t.replace(anchor, keywords + anchor, 1)

# 3) 样式
css_anchor = "  .donut {"
assert css_anchor in t
extra = '''  .photos.single { grid-template-columns: 1fr; }
  .photos.single .photo { height: 104mm; }
  .keywords { margin-top: 10mm; }
  .kw-title { font-size: 9.5pt; color: #64748b; margin-bottom: 4mm; letter-spacing: .5px; }
  .kw-list { display: flex; flex-wrap: wrap; gap: 2.5mm; }
  .kw-list span {
    display: inline-block; padding: 1.8mm 4mm; border-radius: 20px;
    background: #eef4ff; color: #1d4ed8; font-size: 9pt;
  }
'''
t = t.replace(css_anchor, extra + css_anchor, 1)

p.write_text(t, encoding="utf-8")
print("template patched: photos single + keywords")
