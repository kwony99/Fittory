# dirty_check.py — 저장 안 된 맵·에셋 목록 (2026-11-17)
# 실행: Output Log Cmd 칸에  py exec(open(r'C:\UnrealProjects\Capstone1_Project\Docs\AI_Handoff\claude_tools\dirty_check.py',encoding='utf-8').read())
# 결과 로그: "CLAUDE| DIRTY …"
import unreal
names = []
try:
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    unreal.log('CLAUDE| DIRTY world ' + w.get_name())
except Exception as e:
    unreal.log('CLAUDE| DIRTY world err ' + str(e))
try:
    for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        names.append('MAP ' + p.get_name())
except Exception as e:
    unreal.log('CLAUDE| DIRTY map err ' + str(e))
try:
    for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages():
        names.append('ASSET ' + p.get_name())
except Exception as e:
    unreal.log('CLAUDE| DIRTY content err ' + str(e))
for n in names:
    unreal.log('CLAUDE| DIRTY ' + n)
unreal.log('CLAUDE| DIRTY done %d' % len(names))
