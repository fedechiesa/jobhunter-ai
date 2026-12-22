@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" scripts\windows_app.py status
pause
