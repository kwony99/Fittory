# locker2_prep.py - before WBP_Locker gets the new look (2026-11-24, HANDOFF 18-4). Not in Play:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/locker2_prep.py',encoding='utf-8').read())
#  WBP_Locker keeps its asset (WBP_Home / WBP_TrainingSetup make it with Create Widget) but loses everything else:
#  1) the event graph and the functions Refresh / SelectCard (build_locker2_logic.py makes new ones)
#  2) the old array variables CardSels / CardBadges / CardLocks / Details
#  3) every widget under Root (build_home_ui.py makes the new tree from Docs/UI_Source/Locker/spec_v2/)
# Compiles + saves WBP_Locker. Log 'CLAUDE| LP2'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def L(*a):
    unreal.log('CLAUDE| LP2 ' + ' '.join(str(x) for x in a))
UIP = '/Game/_Jelly/Home/UI'
PATH = UIP + '/WBP_Locker'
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
    L('event graph before', len(nodes))
    for n in nodes:
        BT.delete_node(n)
    for fn in ('Refresh', 'SelectCard'):
        try:
            BT.remove_function_graph(w, fn); L('removed function', fn)
        except Exception as ex:
            L('remove function', fn, 'failed', ex)
    vars_ = [str(getattr(v, 'name', v)) for v in BT.list_variables(w, None)]
    for nm in ('CardSels', 'CardBadges', 'CardLocks', 'Details'):
        if nm in vars_:
            BT.remove_variable(w, nm); L('removed variable', nm)
    W = widgets(w)
    L('widgets before', len(W))
    root = W.get('Root')
    if root is None:
        raise RuntimeError('no Root canvas')
    kids = list(root.get_all_children())
    for k in kids:
        UMG.call_method('RemoveWidget', (w, k))
    W2 = widgets(w)
    L('widgets after', len(W2), sorted(W2.keys()))
    BT.compile_blueprint(w)
    unreal.EditorAssetLibrary.save_asset(PATH, only_if_is_dirty=False)
    L('variables now', [str(getattr(v, 'name', v)) for v in BT.list_variables(w, None)])
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
