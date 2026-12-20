# package_status.py - read only (12/15, HANDOFF 72): how far the exhibition build (package_build.py 'start') is.
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/package_status.py',encoding='utf-8').read(), {})
# Logs the build processes that are running (dotnet / UnrealBuildTool / UnrealEditor-Cmd / cl / link / ShaderCompileWorker), the size
# of uat.log, and copies the AutomationTool and UnrealBuildTool logs into Saved/ClaudeSurvey/build/ (uat_tool.log, ubt.log)
# so they can be read. Log 'CLAUDE| PKS'
import unreal, os, subprocess, shutil, glob, json
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/build/'
def L(*a):
    unreal.log('CLAUDE| PKS ' + ' '.join(str(x) for x in a))
out = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True, creationflags=0x08000000).stdout
names = {}
for l in out.splitlines():
    parts = l.strip('"').split('","')
    if len(parts) >= 5:
        n = parts[0]
        if any(k in n.lower() for k in ('dotnet', 'unrealbuildtool', 'unrealeditor-cmd', 'cl.exe', 'link.exe', 'shadercompileworker',
                                         'automationtool', 'cmd.exe', 'unrealpak', 'zen', 'capstone1')):
            names.setdefault(n, []).append(parts[1] + ':' + parts[4].replace('\xa0', ' '))
L('procs', json.dumps(names, ensure_ascii=False))
L('uat.log bytes', os.path.getsize(OUTD + 'uat.log') if os.path.exists(OUTD + 'uat.log') else None)
app = os.environ.get('APPDATA', '')
cands = glob.glob(app + '/Unreal Engine/AutomationTool/Logs/*/Log.txt')
cands.sort(key=os.path.getmtime)
if cands:
    shutil.copy2(cands[-1], OUTD + 'uat_tool.log')
    L('AutomationTool log', cands[-1], os.path.getsize(cands[-1]))
ubt = os.environ.get('LOCALAPPDATA', '') + '/UnrealBuildTool/Log.txt'
if os.path.exists(ubt):
    shutil.copy2(ubt, OUTD + 'ubt.log')
    L('UBT log', ubt, os.path.getsize(ubt))
cooklogs = glob.glob(app + '/Unreal Engine/AutomationTool/Logs/*/Cook-*.txt')
cooklogs.sort(key=os.path.getmtime)
if cooklogs:
    shutil.copy2(cooklogs[-1], OUTD + 'cook.log')
    L('cook log', cooklogs[-1], os.path.getsize(cooklogs[-1]))
