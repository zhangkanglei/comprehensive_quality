# -*- coding: utf-8 -*-
from pathlib import Path

root = Path(__file__).resolve().parent.parent

# 1) pdf_service: 内联 echarts
p = root / "app" / "services" / "pdf_service.py"
t = p.read_text(encoding="utf-8")
old = '''def render_html(context: dict) -> str:
    context.setdefault(
        "echarts_uri",
        (BASE_DIR / "app" / "static" / "vendor" / "echarts.min.js").as_uri(),
    )
    return _env.get_template("archive.html").render(**context)'''
new = '''_ECHARTS_JS: str | None = None


def _echarts_inline() -> str:
    global _ECHARTS_JS
    if _ECHARTS_JS is None:
        _ECHARTS_JS = (BASE_DIR / "app" / "static" / "vendor" / "echarts.min.js").read_text(
            encoding="utf-8")
    return _ECHARTS_JS


def render_html(context: dict) -> str:
    context["echarts_inline"] = _echarts_inline()
    return _env.get_template("archive.html").render(**context)'''
assert old in t, "render_html block not found"
t = t.replace(old, new, 1)
p.write_text(t, encoding="utf-8")

# 2) 模板：内联脚本 + 屏幕预览样式
p2 = root / "app" / "pdf_templates" / "archive.html"
t2 = p2.read_text(encoding="utf-8")
old2 = '<script src="{{ echarts_uri }}"></script>'
new2 = '<script>{{ echarts_inline|safe }}</script>'
assert old2 in t2
t2 = t2.replace(old2, new2, 1)

old3 = '''  @page { size: A4; margin: 0; }'''
new3 = '''  @page { size: A4; margin: 0; }
  @media screen {
    body { background: #e8edf5; padding: 8mm 0; }
    .page { margin: 0 auto 8mm; box-shadow: 0 6px 24px rgba(15, 42, 92, .16); }
  }'''
assert old3 in t2
t2 = t2.replace(old3, new3, 1)
p2.write_text(t2, encoding="utf-8")

print("patched echarts inline + screen preview")
