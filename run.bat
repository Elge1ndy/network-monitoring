@echo off
title Network Fault Detection System - NOC Dashboard
color 0A

echo =====================================================================
echo           NETWORK FAULT DETECTION SYSTEM - NOC DASHBOARD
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

:: 3. Launch the web dashboard in browser
echo [INFO] Starting Network Fault Detection System at http://127.0.0.1:8000
echo [INFO] Opening dashboard in your default browser...
start "" "http://127.0.0.1:8000"

:: 4. Start the FastAPI server using Uvicorn
echo.
echo =====================================================================
echo   SERVER RUNNING AT: http://127.0.0.1:8000
echo   Press CTRL+C to stop the server at any time.
echo =====================================================================
echo.

python -m uvicorn main:app --app-dir backend --host 127.0.0.1 --port 8000

pause
