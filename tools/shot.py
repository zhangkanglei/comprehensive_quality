# -*- coding: utf-8 -*-
"""页面截图检查（使用本机 Chrome）。"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parent.parent / "preview"
OUT.mkdir(exist_ok=True)
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

PAGES = [
    ("dashboard", "/"),
    ("evaluate", "/evaluate?class_id=1"),
    ("records", "/records"),
    ("analysis", "/analysis?class_id=1"),
    ("student_analysis", "/analysis/student/1"),
    ("statistics", "/statistics"),
    ("archives", "/archives?class_id=1"),
    ("indicators", "/indicators?template_id=1"),
    ("students", "/students"),
    ("teachers", "/teachers"),
    ("settings", "/settings"),
]


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        ctx = browser.new_context(viewport={"width": 1500, "height": 1000},
                                  device_scale_factor=1)
        page = ctx.new_page()
        page.goto(BASE + "/login")
        page.fill("input[name=username]", "admin")
        page.fill("input[name=password]", "Admin@2026")
        page.click("button[type=submit]")
        page.wait_for_load_state("networkidle")
        for name, url in PAGES:
            page.goto(BASE + url)
            page.wait_for_timeout(1400)
            page.screenshot(path=str(OUT / f"{name}.png"))
            print("shot", name)
        page.goto(BASE + "/archives/preview/1")
        page.wait_for_timeout(2500)
        page.screenshot(path=str(OUT / "archive_preview.png"), full_page=True)
        print("shot archive_preview")
        browser.close()


if __name__ == "__main__":
    main()
