@echo off
chcp 65001 >nul
title EduFeedback AI v4.0 - Apple Liquid Glass Server
cd /d "%~dp0"

echo ====================================================================
echo   EDUFEEDBACK AI v4.0 - KHOI DONG UNG DUNG HOP NHAT (CONG 8000)
echo ====================================================================
echo.
echo [1/2] Dang mo trinh duyet tai http://127.0.0.1:8000 sau 3 giay...
start "" cmd /c "timeout /t 3 /nobreak >nul && start http://127.0.0.1:8000"

echo [2/2] Dang khoi chay FastAPI + Giao dien React Apple Liquid Glass...
python -m uvicorn api:app --host 127.0.0.1 --port 8000
pause
