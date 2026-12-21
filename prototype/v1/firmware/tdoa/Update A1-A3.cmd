@echo off
setlocal
cd /d "%~dp0"
title UWB uplink firmware for A1 through A3
set "mode=--program"
if "%*"=="" goto run
if /I "%*"=="--check" goto check
goto usage
:check
set "mode="
:run
"..\..\..\..\tools\venv\Scripts\python.exe" update_anchors.py %mode%
set "result=%errorlevel%"
if not "%result%"=="0" echo Update failed. See the error above.
if /I not "%~1"=="--check" pause
exit /b %result%
:usage
echo Usage: Update A1-A3.cmd [--check]
exit /b 2
