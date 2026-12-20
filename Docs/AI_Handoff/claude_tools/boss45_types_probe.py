# boss45_types_probe.py - read-only: node type ids for boss step 4-5 (2026-11-22, HANDOFF.md 14-23). Makes no nodes. Not during Play.
#   Lists BlueprintTools.find_node_types results for the filters below in BP_BossArena (EventGraph + BossStretch) and WBP_BossItem.
#   Out Saved/ClaudeSurvey/b45/types.json, log CLAUDE_B45TY
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss45_types_probe.py',encoding='utf-8').read())
import unreal, json, os, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/b45/'
os.makedirs(OUTD, exist_ok=True)
R = {'arena': {}, 'wbp': {}, 'stretch_nodes': [], 'err': []}
try:
    bp = unreal.load_asset('/Game/_Jelly/Blueprints/BP_BossArena')
    g = BT.get_graph(bp, 'EventGraph')
    for f in ['SetActorLocation', 'AddActorLocalRotation', 'Get (a copy)', 'Array|Get', 'Max(float)', 'SelectFloat', 'Select Float', '%', 'LessEqual',
              '<=', 'Greater', 'NotEqual', '!=', 'StepLane', 'StartDodge', 'TargetY', 'Dodging', 'ToFloat', 'Conv_IntToDouble', 'Integer to Float',
              'GetActorLocation', 'MoveComponentTo', 'PlayAnimation', 'Truncate', 'IntToFloat']:
        try:
            R['arena'][f] = [str(t) for t in BT.find_node_types(g, f, [])][:25]
        except Exception as ex:
            R['arena'][f] = ['ERR ' + str(ex)[:160]]
    gs = BT.get_graph(bp, 'BossStretch')
    for n in BT.find_nodes(gs, ''):
        R['stretch_nodes'].append([n.get_name(), str(n.get_node_title())])
    w = unreal.load_asset('/Game/_Jelly/UI/WBP_BossItem')
    gw = BT.get_graph(w, 'EventGraph')
    for f in ['SetPercent', 'SetRenderTranslation', 'SetRenderOpacity', 'MakeVector2D', 'Clamp(float)', 'SelectFloat', 'Sin(Radians)', 'Max(float)',
              'SetFillColorAndOpacity', 'Widget|SetVisibility', 'Greater', 'GreaterEqual', 'Less', 'Equal', 'Subtract', 'Multiply', 'Divide', 'Add']:
        try:
            R['wbp'][f] = [str(t) for t in BT.find_node_types(gw, f, [])][:25]
        except Exception as ex:
            R['wbp'][f] = ['ERR ' + str(ex)[:160]]
except Exception:
    R['err'].append(traceback.format_exc())
json.dump(R, open(OUTD + 'types.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
unreal.log('CLAUDE_B45TY done err %d' % len(R['err']))
