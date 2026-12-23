import io, re

p = "app/pdf_templates/archive.html"
s = io.open(p, encoding="utf-8", newline="").read()
nl = "\r\n" if "\r\n" in s else "\n"
before = s

# 所有 setOption({ 后立即关闭动画，避免 PDF 截到入场动画中间帧
s = re.sub(r"(setOption\(\{)", r"\1 animation: false,", s)
cnt = s.count("animation: false")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("setOption patched:", cnt, "changed:", s != before)
