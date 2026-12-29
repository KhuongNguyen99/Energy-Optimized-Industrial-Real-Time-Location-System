@echo off
setlocal
cd /d "%~dp0"
title UWB Tracker
if not exist "tools\venv\Scripts\python.exe" (
    echo Python setup is missing. See prototype\v1\software\README.md
    pause
    exit /b 1
)
"tools\venv\Scripts\python.exe" -B -u "prototype\v1\software\app.py"
if errorlevel 1 pause
