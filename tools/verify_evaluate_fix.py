# -*- coding: utf-8 -*-
"""验证「学生点评」页面修复：可选行为、点评内容/照片非必填、无点评时间录入。"""
import asyncio
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from playwright.async_api import async_playwright

from app.services.pdf_service import _browser_path

BASE = os.environ.get("CQ_BASE", "http://127.0.0.1:8000")


async def main() -> int:
    results: list[tuple[str, bool]] = []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(executable_path=_browser_path(), args=["--no-sandbox"])
        ctx = await browser.new_context(viewport={"width": 1440, "height": 1000})
        page = await ctx.new_page()
        await page.goto(BASE + "/login", wait_until="load")
        await page.fill('input[name="username"]', "wangyajing")
        await page.fill('input[name="password"]', "Teach@2026")
        await page.click('button[type="submit"], input[type="submit"]')
        await page.wait_for_load_state("load")
        await page.goto(BASE + "/evaluate", wait_until="load")
        await page.wait_for_timeout(500)

        results.append(("no evaluated_at input", await page.locator('input[name="evaluated_at"]').count() == 0))
        results.append(("no 点评时间 label", await page.get_by_text("点评时间").count() == 0))
        results.append(("comment not required",
                        await page.locator('textarea[name="comment"]').get_attribute("required") is None))
        results.append(("photos not required",
                        await page.locator('input[name="photos"]').get_attribute("required") is None))

        # 选择学生
        card = page.locator(".student-card").first
        await card.click()
        await page.wait_for_timeout(150)
        stu_ok = await card.locator('input[name="student_ids"]').is_checked()
        cnt = (await page.locator("#stuCount").inner_text()).strip()
        results.append((f"student selectable (count={cnt})", stu_ok and cnt == "1"))

        # 选择评价行为
        chips = page.locator(".chip")
        total_chips = await chips.count()
        c1, c2 = chips.nth(0), chips.nth(1)
        cb1, cb2 = c1.locator("input"), c2.locator("input")
        await c1.click()
        await page.wait_for_timeout(120)
        results.append(("chip1 checked", await cb1.is_checked()))
        results.append(("chip1 has on class", "on" in (await c1.get_attribute("class") or "")))
        await c2.click()
        await page.wait_for_timeout(120)
        results.append(("chip2 checked", await cb2.is_checked()))
        results.append(("chip1 still checked", await cb1.is_checked()))
        tags = await page.locator("#selBox .sel-tag").count()
        results.append((f"selected box tags={tags}", tags == 2))
        # 再点一次取消
        await c1.click()
        await page.wait_for_timeout(120)
        results.append(("chip1 unchecked on second click", not await cb1.is_checked()))
        await c1.click()
        await page.wait_for_timeout(120)

        # 全选学生
        await page.click("#selectAll")
        await page.wait_for_timeout(150)
        cnt2 = (await page.locator("#stuCount").inner_text()).strip()
        results.append((f"select all works (count={cnt2})", cnt2 == str(await page.locator(".student-card").count())))
        await page.click("#clearAll")
        await page.wait_for_timeout(120)
        await card.click()
        await page.wait_for_timeout(120)

        results.append((f"total chips={total_chips}", total_chips > 0))

        # 不填点评内容/照片直接提交
        results.append(("submit enabled without comment/photos", not await page.locator("#submitBtn").is_disabled()))
        async with page.expect_navigation(wait_until="load"):
            await page.click("#submitBtn")
        await page.wait_for_timeout(600)
        html = await page.content()
        results.append(("flash success after submit", ("已为" in html and "记录点评" in html)))

        # 清理：撤销刚才的测试点评
        await page.goto(BASE + "/records", wait_until="load")
        records_html = await page.content()
        ids = re.findall(r"/records/(\d+)/revoke", records_html)
        if ids:
            resp = await ctx.request.post(BASE + f"/records/{ids[0]}/revoke",
                                          form={"reason": "verify cleanup"})
            results.append((f"revoke test record {ids[0]} (status={resp.status})", resp.status in (200, 303)))
        else:
            results.append(("revoke test record", False))

        await browser.close()

    ok = True
    for name, passed in results:
        print(("PASS  " if passed else "FAIL  ") + name)
        ok = ok and passed
    print("RESULT", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
