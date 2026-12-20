# cam_probe_launch.py - start claude_tools/cam_probe.py in the background with the jelly env Python (2026-11-22, HANDOFF 14-26)
# Returns at once; the probe runs by itself (about 4 minutes per plan item) and writes Saved/ClaudeDiag/cam_probe.log.
# Do not press Play while it runs (one webcam, two programs). It stops by itself when Play starts.
# Stop it early: create the file Saved/ClaudeDiag/probe_stop.
# Plan: set CAM_PROBE_PLAN before exec, e.g. py CAM_PROBE_PLAN='msmf:240';exec(open(r'...cam_probe_launch.py',encoding='utf-8').read())
#   CAM_PROBE_MSMF_HW=0 -> MSMF without GPU conversion (OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS=0)
# Run in the Unreal Editor console (PIE must not be running):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/cam_probe_launch.py',encoding='utf-8').read())
import os, subprocess
import unreal

PROJ = r'C:/UnrealProjects/Capstone1_Project'
PY = r'C:/Miniconda3/envs/jelly/python.exe'
PROBE = PROJ + '/Docs/AI_Handoff/claude_tools/cam_probe.py'
DIAG = PROJ + '/Saved/ClaudeDiag'
os.makedirs(DIAG, exist_ok=True)
stop_file = DIAG + '/probe_stop'
if os.path.exists(stop_file):
    os.remove(stop_file)
plan = globals().get('CAM_PROBE_PLAN') or 'msmf_late:240,dshow:240'
extra = ['--msmf-hw', str(globals().get('CAM_PROBE_MSMF_HW'))] if globals().get('CAM_PROBE_MSMF_HW') is not None else []
env = dict(os.environ)
for k in ('PYTHONHOME', 'PYTHONPATH', 'PYTHONEXECUTABLE', 'PYTHONSTARTUP', '__PYVENV_LAUNCHER__'):
    env.pop(k, None)
proc = subprocess.Popen([PY, '-u', PROBE, '--log', DIAG + '/cam_probe.log', '--plan', plan, '--pose'] + extra,
                        cwd=PROJ + '/Tools/vision', env=env, creationflags=0x08000000,
                        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
unreal.log('CLAUDE| PROBE started pid ' + str(proc.pid) + ' plan ' + plan + ' ' + ' '.join(extra))
