import io

p = "app/services/pdf_service.py"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"


def blk(text):
    return text.replace("\n", nl)


old = blk('''        "l1": {
            "labels": [x["name"] for x in stats["by_l1"]],
            "values": [x["count"] for x in stats["by_l1"]],
        },''')
new = blk('''        "l1": _l1_data(stats["by_l1"]),''')
assert old in s, "l1 block not found"
s = s.replace(old, new, 1)

anchor = "def _radar_data("
helper = blk('''def _l1_data(by_l1: list[dict]) -> dict:
    """五育维度固定顺序，缺失维度补 0，避免图表只显示部分维度。"""
    order = ["品德发展", "学业发展", "身心健康", "艺术审美", "劳动实践"]
    m = {x["name"]: x["count"] for x in by_l1}
    labels = [n for n in order if n in m] + [x["name"] for x in by_l1 if x["name"] not in order]
    return {"labels": labels, "values": [int(m.get(n, 0)) for n in labels]}


''')
assert anchor in s, "radar helper anchor not found"
s = s.replace(anchor, helper + anchor, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("ok")
