import asyncio, json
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
        out = await p.evaluate("""() => {
            const el = document.getElementById('radarChart');
            const hasE = typeof echarts !== 'undefined';
            const ins = hasE && el ? echarts.getInstanceByDom(el) : null;
            const opt = ins ? ins.getOption() : null;
            return {
                hasEcharts: hasE,
                charts: window.CHARTS ? window.CHARTS.radar : null,
                radar: opt ? opt.radar : null,
                series: opt ? opt.series : null,
                size: el ? [el.clientWidth, el.clientHeight] : null,
                ready: window.__chartsReady === true
            };
        }""")
        print(json.dumps(out, ensure_ascii=False, indent=1)[:4000])
        await b.close()

asyncio.run(main())
