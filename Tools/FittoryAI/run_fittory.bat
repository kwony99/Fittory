@echo off
rem Fittory everyday launcher for L_JellyRoom.
rem Opens the AI's own camera window (squat/lunge coaching screen) next to Unreal.
rem No camera panel inside Unreal. Runner OSC keeps jump/duck working outside missions.
rem Extra arguments are appended, e.g.  run_fittory.bat --camera 1
call "%~dp0run_unreal_window.bat" --runner-osc %*
