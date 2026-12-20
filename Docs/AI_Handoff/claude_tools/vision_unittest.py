# vision_unittest.py - runs the Tools/vision unit tests with the game's own Python (jelly, 3.11) from the editor without waiting
#   (2026-12-15 밤, HANDOFF 75). Editor Python:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/vision_unittest.py',encoding='utf-8').read())
#   Starts `python -X utf8 -m unittest discover -s tests` in Tools/vision as its own process (no window) and returns at once.
#   Output: Saved/ClaudeSurvey/recog/ut_jelly.txt (or P['out']); done when it has the 'Ran N tests' line + 'OK' / 'FAILED (...)'
#   (about 40 s). No webcam is used, but run it outside Play anyway (Play starts the webcam Python with the same files).
#   Log 'CLAUDE| VUT'
import os
import subprocess
import traceback
import unreal

ROOT = r'C:\UnrealProjects\Capstone1_Project'
PY = r'C:/Miniconda3/envs/jelly/python.exe'
P = globals().get('P') or {}
OUT = os.path.join(ROOT, P.get('out', r'Saved\ClaudeSurvey\recog\ut_jelly.txt'))
try:
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    with open(OUT, 'w', encoding='utf-8') as log:
        p = subprocess.Popen([PY, '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'tests'], stdout=log, stderr=subprocess.STDOUT,
                             creationflags=0x08000000, cwd=ROOT + r'\Tools\vision', env=env)
    unreal.log('CLAUDE| VUT started pid %d -> %s' % (p.pid, OUT))
except Exception:
    unreal.log('CLAUDE| VUT ERROR ' + traceback.format_exc())
