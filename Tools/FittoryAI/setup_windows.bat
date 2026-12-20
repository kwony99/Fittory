@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.11 -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -e .
if errorlevel 1 goto failed
".venv\Scripts\python.exe" verify_bundle.py
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m jellygym.exercise_runtime --check --wait-scene --stream-preview
if errorlevel 1 goto failed
".venv\Scripts\python.exe" start_unreal_stgcnpp.py --check
if errorlevel 1 goto failed
echo Setup completed. Build the Unreal plugin, then press Play. AI starts automatically.
echo External ST-GCN++ candidate: run_unreal_stgcnpp.bat
pause
exit /b 0
:failed
echo Setup failed. Install Python 3.11 x64 and check the error above.
pause
exit /b 1
