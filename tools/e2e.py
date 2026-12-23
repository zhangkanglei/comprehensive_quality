# -*- coding: utf-8 -*-
"""端到端回归：教师点评 -> 记录 -> 撤销 -> 管理员批量导出"""
import re
import sys
import subprocess

BASE = "http://127.0.0.1:8000"
CURL = "curl.exe"


def curl(args, cookie=None, out=None):
    cmd = [CURL, "-s", "-w", "\n__CODE__%{http_code}"]
    if cookie:
        cmd += ["-b", cookie, "-c", cookie]
    if out:
        cmd += ["-o", out]
    cmd += args
    r = subprocess.run(cmd, capture_output=True)
    body = r.stdout.decode("utf-8", "ignore")
    m = re.search(r"__CODE__(\d+)$", body)
    code = int(m.group(1)) if m else 0
    return code, body[:m.start()] if m else body


def login(user, pwd, jar):
    return curl(["-X", "POST", f"{BASE}/login", "-d", f"username={user}&password={pwd}"], cookie=jar)[0]


def main():
    ok = True
    code = login("wangyajing", "Teach@2026", "e2e_teacher.txt")
    print("teacher login", code)

    code, body = curl([f"{BASE}/api/students/1"], cookie="e2e_teacher.txt")
    print("api students", code, body[:60])

    data = ["-F", "class_id=1", "-F", "student_ids=1", "-F", "indicator_ids=1",
            "-F", "indicator_ids=78", "-F", "comment=E2E_AUTO_TEST"]
    code, _ = curl(["-X", "POST", f"{BASE}/evaluate"] + data, cookie="e2e_teacher.txt")
    print("submit evaluation", code)
    ok = ok and code in (200, 303)

    code, body = curl([f"{BASE}/records?class_id=1"], cookie="e2e_teacher.txt")
    found = "E2E_AUTO_TEST" in body
    print("records page", code, "contains new record:", found)
    ok = ok and code == 200 and found

    ids = re.findall(r"/records/(\d+)/revoke", body)
    if ids:
        eid = ids[0]
        code, _ = curl(["-X", "POST", f"{BASE}/records/{eid}/revoke", "-F", "reason=e2e cleanup"],
                       cookie="e2e_teacher.txt")
        print("revoke", eid, code)
        ok = ok and code in (200, 303)
    else:
        print("revoke: no id parsed")
        ok = False

    code, _ = curl([f"{BASE}/students/30"], cookie="e2e_teacher.txt", out="NUL")
    print("teacher -> other class student:", code, "(expect 403)")

    code = login("admin", "Admin@2026", "e2e_admin.txt")
    print("admin login", code)
    code, _ = curl(["-X", "POST", f"{BASE}/archives/batch", "-F", "class_id=1", "-F", "mode=zip"],
                   cookie="e2e_admin.txt", out="e2e_batch.zip")
    print("batch zip", code)
    ok = ok and code == 200

    print("RESULT", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
