# -*- coding: utf-8 -*-
"""移动端 H5（uni-app x 编译产物）端到端验证。

覆盖：登录 → 学生渲染 → 选学生 → 选行为 → 填备注 → 提交 → 记录页出现新记录。
测试产生的点评在脚本结束时通过 API 撤销，不留在库里。

用法：python tools/verify_mobile_web.py
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

from playwright.sync_api import sync_playwright

WEB = os.environ.get("CQ_WEB", "http://127.0.0.1:8080/")
API = os.environ.get("CQ_API", "http://127.0.0.1:8000")
SHOT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        ".runtime", "screenshots")
os.makedirs(SHOT_DIR, exist_ok=True)

USERNAME = "wangyajing"
PASSWORD = "Teach@2026"

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))
    print(("  OK   " if ok else "  FAIL ") + name + (("  " + detail) if detail else ""))


def api(path: str, method: str = "GET", data=None, token: str | None = None):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(API + path, data=body, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())


def main() -> int:
    token = api("/api/v1/auth/login", "POST",
                {"username": USERNAME, "password": PASSWORD})["data"]["token"]
    before = api("/api/v1/evaluations?size=1", token=token)["data"]["total"]

    created_id = None
    with sync_playwright() as p:
        # 本机已装 Chrome，直接复用，免下载 playwright 自带 chromium
        try:
            browser = p.chromium.launch(headless=True, channel="chrome")
        except Exception:
            browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 414, "height": 896}, device_scale_factor=2)
        page.goto(WEB, wait_until="networkidle")
        page.wait_for_timeout(1200)
        page.screenshot(path=os.path.join(SHOT_DIR, "m1_login.png"))

        inputs = page.query_selector_all("input")
        check("登录页输入框", len(inputs) >= 2, f"count={len(inputs)}")
        inputs[0].fill(USERNAME)
        inputs[1].fill(PASSWORD)
        page.click(".btn")
        page.wait_for_timeout(2500)
        check("登录后进入点评页", "evaluate" in page.url, page.url)

        try:
            page.wait_for_selector(".student-card", timeout=20000)
        except Exception:
            pass
        cards = page.query_selector_all(".student-card")
        check("学生卡片渲染", len(cards) == 10, f"count={len(cards)}")

        if cards:
            first_name = cards[0].inner_text().replace("\n", " ").strip()
            cards[0].click()
            page.wait_for_timeout(600)
            bottom = page.inner_text(".submit-bar")
            check("选中学生后底部计数", "1" in bottom, bottom.replace("\n", " ")[:60])
            check("学生卡片选中态", "student-card-on" in (cards[0].get_attribute("class") or ""),
                  cards[0].get_attribute("class") or "")

            chips = page.query_selector_all(".chip")
            check("评价行为渲染", len(chips) > 0, f"count={len(chips)}")
            if chips:
                chip_text = chips[0].inner_text().replace("\n", " ").strip()
                chips[0].click()
                page.wait_for_timeout(600)
                bottom = page.inner_text(".submit-bar")
                check("选中行为后底部计数", "1 项行为" in bottom, bottom.replace("\n", " "))
                check("行为 chip 选中态", "chip-on" in (chips[0].get_attribute("class") or ""),
                      chips[0].get_attribute("class") or "")

                ta = page.query_selector(".comment textarea") or page.query_selector("textarea")
                if ta:
                    ta.fill("移动端联调测试")
                page.screenshot(path=os.path.join(SHOT_DIR, "m2_evaluate_filled.png"))

                page.click(".submit-btn")
                try:
                    page.wait_for_selector("text=已记录", timeout=6000)
                    toast_ok = True
                except Exception:
                    toast_ok = False
                check("提交成功提示（toast）", toast_ok, "" if toast_ok else "未捕获到 toast")
                page.wait_for_timeout(1200)
                page.screenshot(path=os.path.join(SHOT_DIR, "m3_after_submit.png"))

                # 校验后端确实新增了一条
                after = api("/api/v1/evaluations?size=1", token=token)["data"]
                check("后端记录数 +1", after["total"] == before + 1,
                      f"{before} -> {after['total']}")
                if after["items"]:
                    created_id = after["items"][0]["id"]
                    check("新记录备注正确", after["items"][0]["comment"] == "移动端联调测试",
                          after["items"][0]["comment"])

                # 记录页
                page.click("text=记录")
                page.wait_for_timeout(2500)
                rec_text = page.inner_text("body")
                check("记录页显示新记录", "移动端联调测试" in rec_text, rec_text[:60].replace("\n", " "))
                page.screenshot(path=os.path.join(SHOT_DIR, "m4_records.png"))

                # 撤销：点第一条的撤销 → 弹窗确定
                revoke_btn = page.query_selector(".revoke")
                check("记录卡片有撤销按钮", revoke_btn is not None)
                if revoke_btn:
                    revoke_btn.click()
                    page.wait_for_timeout(900)
                    page.screenshot(path=os.path.join(SHOT_DIR, "m5_revoke_modal.png"))
                    try:
                        # uni.showModal 的确认按钮：H5 上 class 是 uni-modal-dialog__action-text--confirm
                        page.click(".uni-modal-dialog__action-text--confirm", timeout=5000)
                    except Exception:
                        page.get_by_text("确定", exact=True).click(force=True)
                    page.wait_for_timeout(2200)
                    page.screenshot(path=os.path.join(SHOT_DIR, "m6_revoked.png"))
                    after2 = api("/api/v1/evaluations?size=1", token=token)["data"]["total"]
                    ui_revoked = after2 == before
                    check("撤销生效（有效记录数回落）", ui_revoked, f"{before} -> {after2}")
                    if ui_revoked:
                        created_id = None  # 已在 UI 撤销，跳过兜底清理

        page.close()
        browser.close()

    # 兜底清理：若 UI 撤销没走通，用 API 撤销，避免留脏数据
    if created_id:
        try:
            api(f"/api/v1/evaluations/{created_id}/revoke", "POST", {}, token)
            after3 = api("/api/v1/evaluations?size=1", token=token)["data"]["total"]
            check("兜底 API 撤销", after3 == before, f"{before} -> {after3}")
        except Exception as e:
            check("兜底 API 撤销", False, str(e))

    failed = [r for r in results if not r[1]]
    print("")
    print(f"共 {len(results)} 项，通过 {len(results) - len(failed)} 项，失败 {len(failed)} 项")
    print(f"截图目录：{SHOT_DIR}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
