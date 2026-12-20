@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" verify_bundle.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m jellygym.exercise_runtime --check --wait-scene --stream-preview
if errorlevel 1 goto failed
".venv\Scripts\python.exe" start_unreal_stgcnpp.py --check
if errorlevel 1 goto failed
pause
exit /b 0
:failed
echo Check failed. Run setup_windows.bat or inspect the error above.
pause
exit /b 1
