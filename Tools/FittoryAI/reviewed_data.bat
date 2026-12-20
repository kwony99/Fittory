@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run setup_windows.bat first.
    pause
    exit /b 1
)
if "%~1"=="" (
    ".venv\Scripts\python.exe" start_reviewed_data.py --help
) else (
    ".venv\Scripts\python.exe" start_reviewed_data.py %*
)
pause
