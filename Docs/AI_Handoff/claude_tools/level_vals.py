# level_vals.py - open L_Home or L_MainStage and compare the manager / arena instance values with the class defaults (12/03, HANDOFF 26)
#   py LV='home'; FIX=False; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/level_vals.py',encoding='utf-8').read())
#   FIX=True (home only): set the differing values on the L_Home instance and Save Current Level (L_Home only)
import unreal, json
try:
    LV
except NameError:
    LV = 'home'
try:
    FIX
except NameError:
    FIX = False
CFG = {'home': ('/Game/_Jelly/Maps/L_Home', '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C', ['ShowAnim', 'DoneLoop']),
       'main': ('/Game/_Jelly/Maps/L_MainStage', '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C', ['ClearAnim', 'VictoryAnim', 'ClearLoop', 'ClearLoopAnim'])}
def L(*a):
    unreal.log('CLAUDE| LVAL ' + ' '.join(str(x) for x in a))
def nm(v):
    return v.get_name() if hasattr(v, 'get_name') else v
mp, cls_path, props = CFG[LV]
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
if les.is_in_play_in_editor():
    L('Play is running - stop it first')
else:
    dm = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    if ues.get_editor_world().get_path_name().split('.')[0] != mp:
        if dm:
            L('dirty map open - not switching', dm)
            raise SystemExit
        L('load', mp, les.load_level(mp))
    w = ues.get_editor_world()
    cls = unreal.load_class(None, cls_path)
    cdo = unreal.get_default_object(cls)
    acts = unreal.GameplayStatics.get_all_actors_of_class(w, cls)
    out = {'world': w.get_name(), 'n': len(acts)}
    diff = []
    for a in acts:
        for p in props:
            iv, dv = a.get_editor_property(p), cdo.get_editor_property(p)
            out[a.get_actor_label() + '.' + p] = [nm(iv), nm(dv)]
            if iv != dv:
                diff.append(p)
                if FIX and LV == 'home':
                    a.set_editor_property(p, dv)
    out['diff'] = diff
    if FIX and LV == 'home' and diff:
        out['saved'] = les.save_current_level()
    out['dirty'] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()] + \
                   [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    L(LV, json.dumps(out, ensure_ascii=False))
