@echo off
setlocal
cd /d "%~dp0"
title UWB anchors - live tag tracking
"..\tools\venv\Scripts\python.exe" -u pc\receiver.py --live
if errorlevel 1 pause
