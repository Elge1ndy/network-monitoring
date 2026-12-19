@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Network Monitoring - Google Chrome Launcher

echo =====================================================================
echo    Network Monitoring - تشغيل لوحة التحكم في متصفح جوجل كروم (Google Chrome)
echo =====================================================================
echo.

:: 1. Check if server is already running
python -c "import socket; s = socket.socket(); sys_exit = s.connect_ex(('127.0.0.1', 8000)); s.close(); exit(0 if sys_exit == 0 else 1)" >nul 2>&1
if %errorlevel% equ 0 (
    echo [OK] خادم لوحة التحكم يعمل بالفعل على المنفذ 8000.
    echo [INFO] جاري فتح لوحة التحكم في متصفح جوجل كروم...
    if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
        start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" "http://127.0.0.1:8000"
    ) else if exist "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" (
        start "" "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" "http://127.0.0.1:8000"
    ) else (
        start "" "http://127.0.0.1:8000"
    )
    timeout /t 2 >nul
    exit /b 0
)

:: 2. Start browser in background waiting for port 8000
echo [INFO] جاري بدء تشغيل الخادم وتجهيز جوجل كروم...
start /B "" python -c "import time, socket, os, subprocess, webbrowser; [time.sleep(0.3) for _ in range(40) if not (lambda: socket.socket().connect_ex(('127.0.0.1', 8000)) == 0)()]; time.sleep(0.5); chrome_paths = [r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe', os.path.expandvars(r'%%LOCALAPPDATA%%\Google\Chrome\Application\chrome.exe')]; p = next((x for x in chrome_paths if os.path.exists(x)), None); subprocess.Popen([p, 'http://127.0.0.1:8000']) if p else webbrowser.open('http://127.0.0.1:8000')"

:: 3. Run FastAPI server
echo.
echo =====================================================================
echo   لوحة التحكم ستفتح تلقائياً في جوجل كروم فور جاهزية الخادم
echo   الرابط: http://127.0.0.1:8000
echo   اترك هذه الشاشة مفتوحة أثناء عمل النظام (لإيقاف الخادم اضغط Ctrl+C)
echo =====================================================================
echo.

python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000

pause
