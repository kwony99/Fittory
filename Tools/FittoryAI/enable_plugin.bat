@echo off
setlocal
cd /d "%~dp0"
py -3.11 enable_plugin.py
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo Plugin setup failed. See the error above.
pause
exit /b 1
