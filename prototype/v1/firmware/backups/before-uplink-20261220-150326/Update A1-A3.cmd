@echo off
setlocal
cd /d "%~dp0"
title UWB motion firmware for A1, A2 and A3
"..\tools\venv\Scripts\python.exe" update_anchors.py --program
if errorlevel 1 echo Update failed. See the error above.
pause
