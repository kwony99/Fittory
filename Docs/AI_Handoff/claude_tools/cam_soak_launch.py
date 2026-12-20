# Start cam_soak.py from the Unreal editor without waiting (Claude). Arguments come from Saved/ClaudeSurvey/cam/soak_args.txt,
# e.g. "420 msmf:auto msmf:-5". Unreal Play must NOT be running. Log line 'CLAUDE| SOAK'.
import os
import subprocess
import unreal

ROOT = r'C:\UnrealProjects\Capstone1_Project'
PY = r'C:/Miniconda3/envs/jelly/python.exe'
CAM = ROOT + r'\Saved\ClaudeSurvey\cam'
os.makedirs(CAM, exist_ok=True)
_args = open(CAM + r'\soak_args.txt', encoding='utf-8').read().split()
_log = open(CAM + r'\soak.log', 'w')
_p = subprocess.Popen([PY, ROOT + r'\Docs\AI_Handoff\claude_tools\cam_soak.py', CAM + r'\soak.json'] + _args,
                      stdout=_log, stderr=subprocess.STDOUT, creationflags=0x08000000,
                      cwd=ROOT + r'\Tools\vision')
unreal.log('CLAUDE| SOAK %s pid %d' % (' '.join(_args), _p.pid))
