@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m jellygym.windows_check --output windows_check.json %*
if errorlevel 1 echo Runtime check failed. See windows_check.json.
pause
