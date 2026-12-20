# var_setters_probe.py - read only: which events of a blueprint set / read given variables, and the values set (12/11, HANDOFF.md 58)
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/var_setters_probe.py',encoding='utf-8').read(), {'P': {'bp': '/Game/_Jelly/Blueprints/BP_BossArena', 'vars': ['ShadowOn']}})
# Log 'CLAUDE| VSP'
import unreal, json
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
NS = {'P': {'steps': []}}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_voice.py', encoding='utf-8').read(), NS)
BT, T, pin, owned = NS['BT'], NS['T'], NS['pin'], NS['owned']
P = globals().get('P') or {}
bp = unreal.load_asset(P.get('bp', '/Game/_Jelly/Blueprints/BP_BossArena'))
g = BT.get_graph(bp, P.get('graph', 'EventGraph'))
evs = [n for n in BT.find_nodes(g, '') if isinstance(n, (unreal.K2Node_Event, unreal.K2Node_CustomEvent))]
for v in P.get('vars', []):
    sk, gk = ('set' + v).lower(), ('get' + v).lower()
    out = {'set': [], 'get': []}
    for ev in evs:
        try:
            ns = owned(g, str(ev.get_node_title()).split('\n')[0])
        except Exception:
            continue
        et = T(ev)
        for n in ns:
            if T(n) == sk:
                try:
                    val = str(pin(n, v).get_pin_value())
                except Exception:
                    val = '?'
                out['set'].append([et, val])
        for n in ns:
            for p in NS['pins'](n, NS['IN']):
                for q in p.list_connected_pins():
                    if T(q.get_owning_node()) == gk:
                        out['get'].append([et, T(n)])
    unreal.log('CLAUDE| VSP ' + v + ' ' + json.dumps(out, ensure_ascii=False))
