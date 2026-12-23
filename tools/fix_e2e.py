# -*- coding: utf-8 -*-
import io

p = "tools/e2e.py"
s = io.open(p, encoding="utf-8").read()
s = s.replace('"indicator_ids=79"', '"indicator_ids=78"')
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("patched", '"indicator_ids=78"' in s)
