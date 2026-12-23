# -*- coding: utf-8 -*-
import io

p = "app/main.py"
s = io.open(p, encoding="utf-8").read()

block = '''

if __name__ == "__main__":
    # 便于在 PyCharm / VSCode 中直接点击运行
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.host if hasattr(settings, "host") else "127.0.0.1",
        port=8000,
        reload=False,
        log_level="info",
    )
'''

if '__name__ == "__main__"' not in s:
    s = s.rstrip() + "\n" + block
    io.open(p, "w", encoding="utf-8", newline="").write(s)
    print("added main block")
else:
    print("already has main block")
