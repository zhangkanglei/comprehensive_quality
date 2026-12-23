import asyncio
from playwright.async_api import async_playwright
from app.services.pdf_service import _browser_path

PAGES = [
    ("dashboard", "/"),
    ("evaluate", "/evaluate?class_id=1"),
    ("records", "/records"),
    ("student_detail", "/students/1"),
    ("analysis", "/analysis"),
    ("statistics", "/statistics"),
    ("archives", "/archives"),
]


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path=_browser_path(), args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 1440, "height": 1000})
        p = await ctx.new_page()
        await p.goto("http://127.0.0.1:8000/login", wait_until="load")
        await p.fill('input[name="username"]', "admin")
        await p.fill('input[name="password"]', "Admin@2026")
        await p.click('button[type="submit"], input[type="submit"]')
        await p.wait_for_load_state("load")
        for name, url in PAGES:
            await p.goto("http://127.0.0.1:8000" + url, wait_until="load")
            await p.wait_for_timeout(1800)
            await p.screenshot(path=f"preview/ui_{name}.png", full_page=False)
            print("shot", name)
        await b.close()

asyncio.run(main())
