@echo off
setlocal
cd /d "%~dp0"
title Network Monitoring - Master Controller

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in system PATH!
    echo Please install Python 3.10+ from https://www.python.org/
    echo IMPORTANT: Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

python launcher.py %*
if %errorlevel% neq 0 (
    pause
)
