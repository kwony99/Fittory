# popup_prep.py - before a home popup gets a new look from a new spec (phase 6, 2026-11-24, HANDOFF 18-7: WBP_RecordPopup n09,
# WBP_RewardPopup n10). Same as hud2_prep.py (phase 5) for any widget blueprint. Not in Play:
#   py POPUP='WBP_RecordPopup'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/popup_prep.py',encoding='utf-8').read())
#   look only (changes nothing): py POPUP='WBP_RecordPopup'; HUD2_DRY=True; exec(...)
#  The widget blueprint keeps its asset (the training HUD / setup make it with Create Widget: their class pins stay good) but loses:
#  1) the event graph (old: Btn_X / Btn_Close -> Remove from Parent) - build_train_record.py 'record' / 'reward' makes a new one
#  2) every widget under Root (build_home_ui.py makes the new tree from Docs/UI_Source/Training/spec/spec_<name>.json)
# Logs the old node titles first. Compiles + saves. Log 'CLAUDE| HP2'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def L(*a):
    unreal.log('CLAUDE| HP2 ' + POPUP + ' ' + ' '.join(str(x) for x in a))
try:
    HUD2_DRY
except NameError:
    HUD2_DRY = False
try:
    POPUP
except NameError:
    POPUP = 'WBP_RecordPopup'
PATH = '/Game/_Jelly/Home/UI/' + POPUP
UMG = unreal.get_default_object(unreal.UMGToolSet)
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
def widgets(wbp):
    out = {}
    for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            out[w.get_name()] = w
    return out
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    w = unreal.load_asset(PATH)
    g = BT.get_graph(w, 'EventGraph')
    nodes = list(BT.find_nodes(g, ''))
    L('event graph before', len(nodes), [str(n.get_node_title()).replace('\n', ' ')[:40] for n in nodes])
    L('variables before', [str(getattr(v, 'name', v)) for v in BT.list_variables(w, None)])
    W = widgets(w)
    L('widgets before', len(W), sorted(W.keys())[:80])
    if not HUD2_DRY:
        for n in nodes:
            BT.delete_node(n)
        L('event graph after', len(list(BT.find_nodes(g, ''))))
        root = W.get('Root')
        if root is None:
            raise RuntimeError('no Root canvas')
        for k in list(root.get_all_children()):
            UMG.call_method('RemoveWidget', (w, k))
        W2 = widgets(w)
        L('widgets after', len(W2), sorted(W2.keys()))
        BT.compile_blueprint(w)
        unreal.EditorAssetLibrary.save_asset(PATH, only_if_is_dirty=False)
        L('variables now', [str(getattr(v, 'name', v)) for v in BT.list_variables(w, None)])
    L('DONE', 'dry' if HUD2_DRY else '')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
