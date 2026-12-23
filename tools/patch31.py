import io

p = "app/routers/org.py"
lines = io.open(p, encoding="utf-8", newline="").read().split("\n")
nl = "\r\n" if lines and lines[0].endswith("\r") else "\n"
lines = [l.rstrip("\r") for l in lines]

start = None
for i, l in enumerate(lines):
    if l.startswith('@router.get("/students/{student_id}")'):
        start = i
        break
assert start is not None, "route not found"
# 找到函数结束（下一个顶层 @router 或 def 之前）
end = start + 1
while end < len(lines) and not lines[end].startswith("@router."):
    end += 1
block = lines[start:end]
while block and block[-1].strip() == "":
    block.pop()
print("block lines:", len(block), "from", start + 1, "to", end)

rest = lines[:start] + lines[end:]
# 去掉遗留的连续空行
while rest and rest[-1].strip() == "":
    rest.pop()

out = rest + ["", ""] + block + [""]
io.open(p, "w", encoding="utf-8", newline="").write(nl.join(out))
print("moved")
