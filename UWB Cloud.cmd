@echo off
setlocal
cd /d "%~dp0"
title UWB Cloud
"tools\venv\Scripts\python.exe" -B -u "prototype\v1\software\cloud\gateway.py"
if errorlevel 1 pause
