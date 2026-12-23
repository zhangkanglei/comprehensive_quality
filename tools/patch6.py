# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "services" / "pdf_service.py"
t = p.read_text(encoding="utf-8")

old = '''        "l1": {
            "labels": [x["name"] for x in stats["by_l1"]],
            "values": [x["count"] for x in stats["by_l1"]],
        },
    }'''
new = '''        "l1": {
            "labels": [x["name"] for x in stats["by_l1"]],
            "values": [x["count"] for x in stats["by_l1"]],
        },
        "top": {
            "labels": [x["name"] for x in list(reversed(stats["top_l3"][:8]))],
            "values": [x["count"] for x in list(reversed(stats["top_l3"][:8]))],
        },
    }'''
assert old in t
t = t.replace(old, new, 1)

old2 = '''def render_html(context: dict) -> str:
    return _env.get_template("archive.html").render(**context)'''
new2 = '''def render_html(context: dict) -> str:
    context.setdefault(
        "echarts_uri",
        (BASE_DIR / "app" / "static" / "vendor" / "echarts.min.js").as_uri(),
    )
    return _env.get_template("archive.html").render(**context)'''
assert old2 in t
t = t.replace(old2, new2, 1)

p.write_text(t, encoding="utf-8")
print("pdf_service patched")
