# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "services" / "pdf_service.py"
t = p.read_text(encoding="utf-8")

old = '''        "radar": {
            "labels": [x["name"] for x in stats["by_l1"][:6]],
            "values": [x["count"] for x in stats["by_l1"][:6]],
        },'''
new = '''        "radar": _radar_data(stats["by_l1"]),'''
assert old in t, "radar block not found"
t = t.replace(old, new, 1)

if "_FIVE_DIMENSIONS" not in t:
    anchor = "_ECHARTS_JS: str | None = None"
    assert anchor in t
    helper = '''_FIVE_DIMENSIONS = ["品德发展", "学业发展", "身心健康", "艺术审美", "劳动实践"]


def _radar_data(by_l1: list[dict]) -> dict:
    """五育维度固定，缺失补 0，保证雷达图始终为五边形。"""
    mapping = {x["name"]: x["count"] for x in by_l1}
    labels = list(_FIVE_DIMENSIONS) + [k for k in mapping if k not in _FIVE_DIMENSIONS]
    return {"labels": labels, "values": [mapping.get(k, 0) for k in labels]}


'''
    t = t.replace(anchor, helper + anchor, 1)

p.write_text(t, encoding="utf-8")
print("pdf radar patched")
