# -*- coding: utf-8 -*-
from pathlib import Path

root = Path(__file__).resolve().parent.parent

# 1) web.render 支持 status_code
p = root / "app" / "core" / "web.py"
t = p.read_text(encoding="utf-8")
old = '''def render(request: Request, name: str, **context):
    user = getattr(request.state, "user", None)
    context.setdefault("current_user", user)
    context["flashes"] = pop_flashes(request)
    context["request"] = request
    return templates.TemplateResponse(request, name, context)'''
new = '''def render(request: Request, name: str, status_code: int = 200, **context):
    user = getattr(request.state, "user", None)
    context.setdefault("current_user", user)
    context["flashes"] = pop_flashes(request)
    context["request"] = request
    return templates.TemplateResponse(request, name, context, status_code=status_code)'''
assert old in t
p.write_text(t.replace(old, new, 1), encoding="utf-8")

# 2) main.py 异常处理返回正确状态码
p2 = root / "app" / "main.py"
t2 = p2.read_text(encoding="utf-8")
reps = [
    ('''    return render(request, "error.html", page_title="无权访问", code=403,
                  message=str(exc) or "您没有权限访问该页面")''',
     '''    return render(request, "error.html", status_code=403, page_title="无权访问", code=403,
                  message=str(exc) or "您没有权限访问该页面")'''),
    ('''        return render(request, "error.html", page_title="请先登录", code=401,
                      message="登录状态已失效，请重新登录")''',
     '''        return render(request, "error.html", status_code=401, page_title="请先登录", code=401,
                      message="登录状态已失效，请重新登录")'''),
    ('''    return render(request, "error.html", page_title="页面不存在", code=exc.status_code,
                  message=exc.detail if isinstance(exc.detail, str) else "页面不存在")''',
     '''    return render(request, "error.html", status_code=exc.status_code,
                  page_title="页面不存在", code=exc.status_code,
                  message=exc.detail if isinstance(exc.detail, str) else "页面不存在")'''),
    ('''    return render(request, "error.html", page_title="系统错误", code=500,
                  message="系统处理出现异常，请稍后重试或联系管理员")''',
     '''    return render(request, "error.html", status_code=500, page_title="系统错误", code=500,
                  message="系统处理出现异常，请稍后重试或联系管理员")'''),
]
for old, new in reps:
    if old in t2:
        t2 = t2.replace(old, new, 1)
    else:
        print("skip (not found):", old.splitlines()[0][:60])
p2.write_text(t2, encoding="utf-8")

print("status code patched")
