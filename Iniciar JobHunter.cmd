@echo off
cd /d "%~dp0"
".venv\Scripts\python.exe" scripts\windows_app.py start --open
if errorlevel 1 pause
