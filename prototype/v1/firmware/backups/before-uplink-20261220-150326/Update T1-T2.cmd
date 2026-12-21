@echo off
setlocal
cd /d "%~dp0"
title UWB stationary reports for T1 and T2
"..\tools\venv\Scripts\python.exe" update_anchors.py --tags --program
if errorlevel 1 echo Update failed. See the error above.
pause
