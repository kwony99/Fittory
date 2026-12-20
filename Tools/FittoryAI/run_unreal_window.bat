@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Run setup_windows.bat first.
    pause
    exit /b 1
)
rem Same as run_unreal.bat but WITHOUT --headless: shows the AI's own camera
rem window (pose overlay + Korean coaching text) while still serving Unreal.
rem No --stream-preview: Unreal no longer shows the camera, so skip the JPEG stream.
".venv\Scripts\python.exe" -m jellygym.exercise_runtime --wait-scene %*
pause
