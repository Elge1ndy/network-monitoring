@echo off
title Network Monitoring - NOC Dashboard
color 0A

echo =====================================================================
echo           NETWORK MONITORING - NOC DASHBOARD
echo        Computer Science Graduation Project - Networking Domain
echo =====================================================================
echo.

:: 1. Check Python installation
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not found in system PATH!
    echo Please install Python 3.10+ from https://www.python.org/
    echo Make sure to check the box "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

echo [OK] Python detected:
python --version
echo.

:: 2. Check and install dependencies if needed
echo [INFO] Checking dependencies from requirements.txt...
python -c "import fastapi, uvicorn, httpx, pydantic" >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Installing required Python packages...
    python -m pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
) else (
    echo [OK] All dependencies are already installed.
)
echo.

:: 3. Start browser launcher in background that waits until port 8000 is accepting connections
echo [INFO] Starting Network Monitoring at http://127.0.0.1:8000
start /B "" python -c "import time, socket, os, subprocess, webbrowser; [time.sleep(0.3) for _ in range(40) if not (lambda: socket.socket().connect_ex(('127.0.0.1', 8000)) == 0)()]; time.sleep(0.5); chrome_paths = [r'C:\Program Files\Google\Chrome\Application\chrome.exe', r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe', os.path.expandvars(r'%%LOCALAPPDATA%%\Google\Chrome\Application\chrome.exe')]; p = next((x for x in chrome_paths if os.path.exists(x)), None); subprocess.Popen([p, 'http://127.0.0.1:8000']) if p else webbrowser.open('http://127.0.0.1:8000')"

:: 4. Start the FastAPI server using Uvicorn
echo.
echo =====================================================================
echo   SERVER RUNNING AT: http://127.0.0.1:8000
echo   Opening dashboard in Google Chrome...
echo   Press CTRL+C to stop the server at any time.
echo =====================================================================
echo.

python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000

pause
