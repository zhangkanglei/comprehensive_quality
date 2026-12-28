@echo off
chcp 65001 >nul
cd /d E:\PycharmProjects\comprehensive_quality
if not exist .runtime mkdir .runtime
echo [%date% %time%] start server >> .runtime\server.log
venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 >> .runtime\server.log 2>&1
