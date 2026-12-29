# -*- coding: utf-8 -*-
"""API v1 冒烟测试：登录 → 班级 → 学生 → 指标 → 概览。"""
from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"


def call(method: str, path: str, body: dict | None = None, token: str = "") -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8") or "{}")


def main() -> int:
    fails = 0

    def check(name: str, cond: bool, extra: str = "") -> None:
        nonlocal fails
        print(("  OK   " if cond else "  FAIL ") + name + ("" if cond else f"  <- {extra}"))
        if not cond:
            fails += 1

    status, res = call("POST", "/api/v1/auth/login",
                       {"username": "wangyajing", "password": "Teach@2026"})
    check("登录返回 200", status == 200, str(res))
    token = (res.get("data") or {}).get("token", "")
    check("拿到 token", bool(token), str(res))
    if not token:
        return 1

    status, res = call("GET", "/api/v1/auth/me", token=token)
    check("me 返回用户名", status == 200 and res["data"]["username"] == "wangyajing", str(res))

    status, res = call("GET", "/api/v1/classes", token=token)
    classes = res.get("data") or []
    check("班级列表非空", status == 200 and len(classes) > 0, str(res))
    if not classes:
        return 1
    cid = classes[0]["id"]
    print(f"       班级示例：{classes[0]}")

    status, res = call("GET", f"/api/v1/classes/{cid}/students", token=token)
    students = res.get("data") or []
    check("学生列表非空", status == 200 and len(students) > 0, str(res))
    if students:
        print(f"       学生示例：{students[0]}")

    status, res = call("GET", f"/api/v1/classes/{cid}/indicators", token=token)
    tree = (res.get("data") or {}).get("tree") or []
    check("指标树非空", status == 200 and len(tree) > 0, str(res))
    if tree:
        l3 = tree[0]["children"][0]["children"]
        print(f"       L1={tree[0]['name']}  L3 数量={len(l3)}  示例={l3[0]['name'] if l3 else '-'}")

    status, res = call("GET", "/api/v1/stats/overview", token=token)
    check("概览可用", status == 200 and res["data"] is not None, str(res))
    if status == 200:
        print(f"       概览：{res['data']}")

    status, res = call("GET", "/api/v1/evaluations?size=3", token=token)
    check("记录列表可用", status == 200 and "items" in (res.get("data") or {}), str(res))
    if status == 200:
        print(f"       记录总数：{res['data']['total']}")

    status, res = call("GET", "/api/v1/classes", token="bad-token")
    check("无效 token 返回 401", status == 401, str(res))

    status, res = call("POST", "/api/v1/auth/login",
                       {"username": "wangyajing", "password": "wrong-pass"})
    check("错误密码返回 401", status == 401, str(res))

    print()
    print("全部通过" if fails == 0 else f"{fails} 项失败")
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
