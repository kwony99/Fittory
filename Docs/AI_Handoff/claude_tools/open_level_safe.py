# open_level_safe.py - open another map only when nothing is unsaved (2026-12-11, HANDOFF 60)
#   If any map or asset is "modified", it does NOT open (so no "save?" window and no chance of saving L_Art) and lists them.
#   Optional: 'throttle_off' True also turns off "use less CPU when in background" (Play tests need it).
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/open_level_safe.py',encoding='utf-8').read(), {'P': {'map': '/Game/_Jelly/Maps/L_Home', 'throttle_off': True}})
#   log 'CLAUDE| OLS'
import unreal, traceback
P = globals().get('P') or {}
def L(*a):
    unreal.log('CLAUDE| OLS ' + ' '.join(str(x) for x in a))
try:
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if les.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    dirty = ['MAP ' + p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    dirty += ['ASSET ' + p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    cur = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_path_name().split('.')[0]
    L('current', cur, 'dirty', dirty)
    if P.get('throttle_off'):
        try:
            cdo = unreal.get_default_object(unreal.EditorPerformanceSettings)
            cdo.set_editor_property('throttle_cpu_when_not_foreground', False)
            L('throttle off')
        except Exception as e:
            L('throttle not changed', e)
    if dirty:
        L('NOT opened - unsaved:', dirty)
    elif cur == P['map']:
        L('already open', cur)
    else:
        ok = les.load_level(P['map'])
        L('opened', P['map'], ok)
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
