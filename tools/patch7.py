# -*- coding: utf-8 -*-
from pathlib import Path

p = Path(__file__).resolve().parent.parent / "app" / "services" / "pdf_service.py"
t = p.read_text(encoding="utf-8")

old = '''async def html_to_pdf(html: str) -> bytes:
    from playwright.async_api import async_playwright

    tmp = Path(tempfile.gettempdir()) / f"cq_archive_{datetime.now():%Y%m%d%H%M%S%f}.html"
    tmp.write_text(html, encoding="utf-8")
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])'''

new = '''def _browser_path() -> str | None:
    """优先使用本机已安装的 Chrome / Edge，免去下载 Chromium。"""
    candidates = [
        os.environ.get("CQ_BROWSER_PATH", ""),
        r"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
        r"C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
        r"C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
        r"C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


async def html_to_pdf(html: str) -> bytes:
    from playwright.async_api import async_playwright

    tmp = Path(tempfile.gettempdir()) / f"cq_archive_{datetime.now():%Y%m%d%H%M%S%f}.html"
    tmp.write_text(html, encoding="utf-8")
    try:
        async with async_playwright() as p:
            launch_kwargs = {"args": ["--no-sandbox", "--font-render-hinting=none"]}
            bp = _browser_path()
            if bp:
                launch_kwargs["executable_path"] = bp
            browser = await p.chromium.launch(**launch_kwargs)'''

assert old in t
t = t.replace(old, new, 1)
t = t.replace("import base64\nimport tempfile", "import base64\nimport os\nimport tempfile", 1)
p.write_text(t, encoding="utf-8")
print("browser fallback patched")
