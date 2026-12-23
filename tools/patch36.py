# -*- coding: utf-8 -*-
import io

p = "app/services/stats_service.py"
s = io.open(p, encoding="utf-8").read()
bad = 'L1_ORDER = ["\\u5fb7\\u80b2\\u53d1\\u5c55"'
good = 'L1_ORDER = ["\u54c1\u5fb7\u53d1\u5c55"'
assert bad in s, "pattern not found"
s = s.replace(bad, good, 1)
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("L1_ORDER fixed ->", good)
