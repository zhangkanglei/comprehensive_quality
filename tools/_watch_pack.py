# -*- coding: utf-8 -*-
import time, re
log = r"E:\PycharmProjects\comprehensive_quality\.runtime\pack_android3.log"
pat = re.compile(rb"https://app\.liuyingyong\.cn/build/download/[0-9a-fA-F\-]+")
deadline = time.time() + 19 * 60
found = None
while time.time() < deadline:
    try:
        with open(log, "rb") as f:
            data = f.read().replace(b"\x00", b"")
        m = pat.search(data)
        if m:
            found = m.group().decode()
            break
    except Exception:
        pass
    time.sleep(30)
print("URL: " + found if found else "NO_URL_YET")
