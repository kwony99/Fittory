@echo off
setlocal
cd /d "%~dp0"
".venv\Scripts\python.exe" -m jellygym.speech --test
if errorlevel 1 echo Install a Korean SAPI text-to-speech voice, then retry. See docs/WINDOWS_GAME_FLOW_TTS.md.
pause
