# op_probe.py - read only (12/15, HANDOFF 71): variables of BP_GameManager / BP_Player / WBP_WindGauge, WBP_WindGauge graphs,
# and the engine / project debug key bindings (which F keys the engine already uses in Play / Development builds).
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/op_probe.py',encoding='utf-8').read(), {})
#   -> Saved/ClaudeSurvey/probe/op_probe.txt, log 'CLAUDE| OPP'
import unreal, os
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/probe/op_probe.txt'
lines = []
def L(*a):
    s = ' '.join(str(x) for x in a)
    lines.append(s)
for path in ('/Game/_Jelly/Blueprints/BP_GameManager', '/Game/_Jelly/Blueprints/BP_Player', '/Game/_Jelly/UI/WBP_WindGauge'):
    bp = unreal.load_asset(path)
    try:
        vs = [str(getattr(v, 'name', v)) for v in BT.list_variables(bp, None)]
    except Exception as e:
        vs = ['ERR ' + str(e)[:100]]
    L('##', path, 'vars:', ', '.join(vs))
    try:
        fg = [g.get_name() for g in bp.get_editor_property('function_graphs')]
    except Exception as e:
        fg = ['ERR ' + str(e)[:100]]
    L('##', path, 'functions:', ', '.join(fg))
# WBP_WindGauge event graph + functions: node titles in order
bp = unreal.load_asset('/Game/_Jelly/UI/WBP_WindGauge')
for gname in ['EventGraph', 'UpdateCells', 'PlayDamage']:
    try:
        g = BT.get_graph(bp, gname)
        L('### WBP_WindGauge', gname, ' | '.join(str(n.get_node_title()).split('\n')[0] for n in BT.find_nodes(g, '')))
    except Exception as e:
        L('### WBP_WindGauge', gname, 'ERR', str(e)[:120])
# debug key bindings
for f in (unreal.Paths.engine_config_dir() + 'BaseInput.ini', ROOT + 'Config/DefaultInput.ini'):
    try:
        txt = open(unreal.Paths.convert_relative_path_to_full(f), encoding='utf-8', errors='replace').read().splitlines()
        hits = [t.strip() for t in txt if 'DebugExecBindings' in t or ('Key=F' in t and 'ActionMappings' not in t)]
        L('### ini', f, len(hits))
        for h in hits:
            L('   ', h)
    except Exception as e:
        L('### ini', f, 'ERR', str(e)[:120])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8').write('\n'.join(lines))
unreal.log('CLAUDE| OPP done %d lines' % len(lines))
