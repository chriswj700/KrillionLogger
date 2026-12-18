@echo off
cd /d "%~dp0"
".venv-win\Scripts\python.exe" app.py
if errorlevel 1 pause
