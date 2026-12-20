# home2_prep.py - before WBP_Home gets the new play panel (2026-11-24, HANDOFF 18-3). Run once, not in Play, L_Home open:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/home2_prep.py',encoding='utf-8').read())
#  1) logs WBP_Home's event graph (node titles) and clears it (build_home2_logic.py makes the new one)
#  2) removes the old PlayPanel widget with everything in it (build_home_ui.py makes the new PlayPanel from spec_v2)
# Compiles + saves WBP_Home. Log 'CLAUDE| HP2'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def L(*a):
    unreal.log('CLAUDE| HP2 ' + ' '.join(str(x) for x in a))
UIP = '/Game/_Jelly/Home/UI'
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
    w = unreal.load_asset(UIP + '/WBP_Home')
    g = BT.get_graph(w, 'EventGraph')
    nodes = list(BT.find_nodes(g, ''))
    L('event graph before', len(nodes), [str(n.get_node_title()).replace('\n', ' ') for n in nodes])
    for n in nodes:
        BT.delete_node(n)
    L('event graph after', len(list(BT.find_nodes(g, ''))))
    W = widgets(w)
    L('widgets before', len(W))
    if 'PlayPanel' in W:
        L('remove PlayPanel', UMG.call_method('RemoveWidget', (w, W['PlayPanel'])))
    W2 = widgets(w)
    left = [k for k in ('Btn_Continue', 'Btn_TabStory', 'Btn_TabBattle', 'Btn_TabTraining', 'ChapterImage', 'PlayPanelBg', 'Btn_ChapterSelect') if k in W2]
    for k in left:
        UMG.call_method('RemoveWidget', (w, W2[k]))
    W3 = widgets(w)
    L('widgets after', len(W3), sorted(W3.keys()))
    BT.compile_blueprint(w)
    unreal.EditorAssetLibrary.save_asset(UIP + '/WBP_Home', only_if_is_dirty=False)
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
