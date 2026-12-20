# reload_from_disk.py - throw away unsaved in-memory changes of blueprints by reloading them from disk (12/15, HANDOFF 71).
# NOT during Play. Only for assets Claude changed by mistake and did not save.
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/reload_from_disk.py',encoding='utf-8').read(), {'P': {'assets': ['/Game/_Jelly/Blueprints/BP_Player']}})
# Logs the dirty packages before / after, and the node count of each asset's EventGraph. Log 'CLAUDE| RLD'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def L(*a):
    unreal.log('CLAUDE| RLD ' + ' '.join(str(x) for x in a))
P = globals().get('P') or {}
ASSETS = P.get('assets', [])
def dirty():
    return [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()] + \
           [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
def nodes(path):
    try:
        return len(BT.find_nodes(BT.get_graph(unreal.load_asset(path), 'EventGraph'), ''))
    except Exception as e:
        return 'ERR %s' % str(e)[:80]
try:
    L('dirty before', dirty())
    pk = []
    for a in ASSETS:
        L('nodes before', a, nodes(a))
        pk.append(unreal.load_asset(a).get_outermost())
    r = unreal.EditorLoadingAndSavingUtils.reload_packages(pk, unreal.ReloadPackagesInteractionMode.ASSUME_POSITIVE)
    L('reload result', r)
    for a in ASSETS:
        L('nodes after', a, nodes(a))
    L('dirty after', dirty())
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
