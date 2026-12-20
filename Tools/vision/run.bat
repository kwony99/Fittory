@echo off
call C:\Miniconda3\Scripts\activate.bat jelly
cd /d "%~dp0"
python runner_pose.py
pause