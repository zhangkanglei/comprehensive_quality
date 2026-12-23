import re, subprocess, sys

BASE = "http://127.0.0.1:8000"
ADMIN = ["admin", "Admin@2026"]
TEACH = ["wangyajing", "Teach@2026"]

PAGES_ADMIN = [
    "/", "/evaluate", "/records", "/analysis", "/statistics", "/archives",
    "/students", "/teachers", "/grades", "/classes", "/class/1", "/student/1",
    "/settings", "/logs", "/indicators", "/archives/preview/1",
]
PAGES_TEACH = ["/", "/evaluate", "/records", "/analysis", "/statistics", "/archives", "/settings", "/students"]


def curl(args):
    return subprocess.run(["curl.exe", "-s", "-o", "NUL", "-w", "%{http_code}"] + args,
                          capture_output=True, text=True).stdout.strip()


def login(user, pwd, jar):

    return curl(["-c", jar, "-o", "NUL", "-X", "POST", BASE + "/login",
                 "-d", f"username={user}&password={pwd}"])


def check(pages, jar, label):
    print("==", label)
    for p in pages:
        code = curl(["-b", jar, "-o", "NUL", BASE + p])
        print(f"  {code}  {p}")


login(ADMIN[0], ADMIN[1], "t_admin.txt")
login(TEACH[0], TEACH[1], "t_teach.txt")
check(PAGES_ADMIN, "t_admin.txt", "admin")
check(PAGES_TEACH, "t_teach.txt", "teacher")
