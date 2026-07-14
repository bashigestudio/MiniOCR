@echo off
cd /d "%~dp0"
venv\Scripts\python main.py
if errorlevel 1 (
    echo.
    echo Failed to start. Make sure dependencies are installed.
    pause
)
