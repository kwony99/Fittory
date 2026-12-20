# home_fix1.py - home quick fixes (2026-11-24, HANDOFF 18-1)
#  1) the home bunny stands calmly: BP_HomeManager IdleAnim (CDO + the L_Home instance) and Home_Bunny's own anim = Idle_V3
#     (was Boss_FightIdle_V3, the bouncy fight idle)
#  2) 착용하기 keeps the idle: the PlayShowAnim call at the end of the EquipSkin function is deleted
#     (the PlayShowAnim event itself stays in the event graph, nothing calls it)
#  3) the coin icon + "1,250" at the top right are removed from every home widget (widgets named Coin*)
# Run (editor, not in Play, L_Home open):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/home_fix1.py',encoding='utf-8').read())
# Saves BP_HomeManager, the widgets it changed and L_Home (Save Current Level = L_Home only). Log 'CLAUDE| HF1'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def L(*a):
    unreal.log('CLAUDE| HF1 ' + ' '.join(str(x) for x in a))
EAL = unreal.EditorAssetLibrary
UMG = unreal.get_default_object(unreal.UMGToolSet)
HB = '/Game/_Jelly/Home/Blueprints'
UIP = '/Game/_Jelly/Home/UI'
IDLE = '/Game/_SourceArt/bunny_v3/Anims/Idle_V3'
MGR = HB + '/BP_HomeManager'
WBPS = ['WBP_Home', 'WBP_TrainingSetup', 'WBP_TrainingHUD', 'WBP_RewardPopup', 'WBP_RecordPopup', 'WBP_Locker']
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
def widgets(wbp):
    out = {}
    res = UMG.call_method('GetWidgets', (wbp,))
    for info in res.get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            out[w.get_name()] = w
    return out
def titles(g):
    return [str(n.get_node_title()).replace('\n', ' ') for n in BT.find_nodes(g, '')]
try:
    LES = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if LES.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    L('world', world.get_path_name())
    if world.get_name() != 'L_Home':
        raise RuntimeError('open L_Home first (now %s)' % world.get_name())
    idle = unreal.load_asset(IDLE)
    if idle is None:
        raise RuntimeError('no ' + IDLE)
    # ---------------- 2) EquipSkin without PlayShowAnim ----------------
    bp = unreal.load_asset(MGR)
    g = BT.get_graph(bp, 'EquipSkin')
    L('EquipSkin before', titles(g))
    n_del = 0
    for n in list(BT.find_nodes(g, '')):
        t = str(n.get_node_title()).replace(' ', '').replace('\n', '')
        if t.startswith('PlayShowAnim'):
            BT.delete_node(n); n_del += 1
    L('EquipSkin deleted', n_del, 'after', titles(g))
    # ---------------- 1) IdleAnim = Idle_V3 (class default) ----------------
    BT.compile_blueprint(bp)
    cls = unreal.load_object(None, MGR + '.BP_HomeManager_C')
    cdo = unreal.get_default_object(cls)
    old = cdo.get_editor_property('IdleAnim')
    cdo.set_editor_property('IdleAnim', idle)
    BT.compile_blueprint(bp)
    EAL.save_asset(MGR, only_if_is_dirty=False)
    cdo = unreal.get_default_object(unreal.load_object(None, MGR + '.BP_HomeManager_C'))
    L('IdleAnim default', old.get_name() if old else None, '->', cdo.get_editor_property('IdleAnim').get_name())
    # ---------------- 1) the L_Home instance + Home_Bunny ----------------
    EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    mgrs = [a for a in EAS.get_all_level_actors() if a.get_class().get_name() == 'BP_HomeManager_C']
    L('managers in level', len(mgrs))
    for a in mgrs:
        a.set_editor_property('IdleAnim', idle)
        b = a.get_editor_property('Bunny')
        L('instance', a.get_actor_label(), 'IdleAnim', a.get_editor_property('IdleAnim').get_name(), 'Bunny', b.get_actor_label() if b else None)
        if b:
            smc = b.skeletal_mesh_component
            smc.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            ad = smc.get_editor_property('animation_data')
            ad.set_editor_property('anim_to_play', idle); ad.set_editor_property('saved_looping', True); ad.set_editor_property('saved_playing', True)
            smc.set_editor_property('animation_data', ad)
            try:
                smc.play_animation(idle, True)
            except Exception as e:
                L('play_animation', e)
            L('Home_Bunny anim', smc.get_editor_property('animation_data').get_editor_property('anim_to_play').get_name())
    # ---------------- 3) no coin icon / "1,250" ----------------
    for nm in WBPS:
        path = UIP + '/' + nm
        if not EAL.does_asset_exist(path):
            L(nm, 'missing'); continue
        wbp = unreal.load_asset(path)
        W = widgets(wbp)
        coin = sorted(k for k in W if k.startswith('Coin'))
        if not coin:
            L(nm, 'no coin widgets (of %d)' % len(W)); continue
        refs = [t for t in titles(BT.get_graph(wbp, 'EventGraph')) if 'Coin' in t.replace(' ', '')]
        if refs:
            L(nm, 'graph uses the coin - kept', refs); continue
        for k in coin:
            try:
                r = UMG.call_method('RemoveWidget', (wbp, W[k]))
            except Exception as ex:
                L(nm, 'RemoveWidget(obj) failed', k, ex)
                r = UMG.call_method('RemoveWidget', (wbp, k))
            L(nm, 'removed', k, r)
        left = sorted(k for k in widgets(wbp) if k.startswith('Coin'))
        r = BT.compile_blueprint(wbp)
        EAL.save_asset(path, only_if_is_dirty=False)
        L(nm, 'coin widgets left', left, 'widgets now', len(widgets(wbp)), 'compile', r)
    # ---------------- save L_Home ----------------
    L('save level', LES.save_current_level())
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
