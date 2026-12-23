import asyncio
from playwright.async_api import async_playwright
from app.services.pdf_service import _browser_path


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=_browser_path(), args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 1200, "height": 1600})
        p = await ctx.new_page()
        await p.goto("http://127.0.0.1:8000/login", wait_until="load")
        await p.fill('input[name="username"]', "admin")
        await p.fill('input[name="password"]', "Admin@2026")
        await p.click('button[type="submit"], input[type="submit"]')
        await p.wait_for_load_state("load")
        await p.goto("http://127.0.0.1:8000/archives/preview/1", wait_until="load")
        await p.wait_for_timeout(3000)
        el = await p.query_selector("#radarChart")
        await el.screenshot(path="preview/probe_radar_screen.png")
        # 再模拟 print 媒体后截图
        await p.emulate_media(media="print")
        await p.wait_for_timeout(1500)
        await el.screenshot(path="preview/probe_radar_print.png")
        await b.close()

asyncio.run(main())
