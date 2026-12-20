# setup2_prep.py - before WBP_TrainingSetup gets the new look (mockups n04 / n05, 2026-11-24, HANDOFF 18-5). Not in Play:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/setup2_prep.py',encoding='utf-8').read())
#  WBP_TrainingSetup keeps its asset (WBP_Home makes it with Create Widget) but loses everything else:
#  1) the event graph (old: 돌아가기 / 훈련 시작 / 위 막대 플레이 · 라커룸) - build_setup2_logic.py makes a new one
#  2) every widget under Root (build_home_ui.py makes the new tree from Docs/UI_Source/Training/spec/)
# Logs the old node titles first. Compiles + saves WBP_TrainingSetup. Log 'CLAUDE| SP2'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def L(*a):
    unreal.log('CLAUDE| SP2 ' + ' '.join(str(x) for x in a))
PATH = '/Game/_Jelly/Home/UI/WBP_TrainingSetup'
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
    for n in nodes:
        BT.delete_node(n)
    L('event graph after', len(list(BT.find_nodes(g, ''))))
    W = widgets(w)
    L('widgets before', len(W))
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
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
