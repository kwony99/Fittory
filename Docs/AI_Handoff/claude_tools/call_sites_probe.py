# call_sites_probe.py - read only: where given functions / events are called in a blueprint, and from which event (12/11, HANDOFF.md 59)
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/call_sites_probe.py',encoding='utf-8').read(), {'P': {'bp': '/Game/_Jelly/Blueprints/BP_BossArena', 'calls': ['ShowResult']}})
#   'graphs': [...] to limit (default every graph). Log 'CLAUDE| CSP', file Saved/ClaudeSurvey/probe/calls_<bp>.json
import unreal, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
NS = {'P': {'steps': []}}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_voice.py', encoding='utf-8').read(), NS)
BT, T, owned = NS['BT'], NS['T'], NS['owned']
P = globals().get('P') or {}
path = P.get('bp', '/Game/_Jelly/Blueprints/BP_BossArena')
bp = unreal.load_asset(path)
want = [c.replace(' ', '').replace('_', '').lower() for c in P.get('calls', [])]
out = {}
graphs = P.get('graphs') or [str(g.get_name()) for g in BT.list_graphs(bp)] if hasattr(BT, 'list_graphs') else ['EventGraph']
for gn in graphs:
    try:
        g = BT.get_graph(bp, gn)
    except Exception:
        continue
    alln = list(BT.find_nodes(g, ''))
    evs = [n for n in alln if isinstance(n, (unreal.K2Node_Event, unreal.K2Node_CustomEvent, unreal.K2Node_FunctionEntry))]
    where = {}
    for ev in evs:
        try:
            ns = owned(g, str(ev.get_node_title()).split('\n')[0]) if not isinstance(ev, unreal.K2Node_FunctionEntry) else alln
        except Exception:
            continue
        for n in ns:
            where.setdefault(n.get_path_name(), T(ev) if not isinstance(ev, unreal.K2Node_FunctionEntry) else 'fn:' + gn)
    for n in alln:
        if T(n) in want:
            pv = {}
            for p in NS['pins'](n, NS['IN']):
                nm = str(p.get_pin_name())
                if nm in ('execute', 'self'):
                    continue
                try:
                    v = str(p.get_pin_value())
                except Exception:
                    v = ''
                if p.list_connected_pins():
                    v = '<-' + ','.join(T(q.get_owning_node()) for q in p.list_connected_pins())
                pv[nm] = v[:60]
            out.setdefault(T(n), []).append([gn, where.get(n.get_path_name(), '?'), n.get_name(), pv])
os.makedirs(ROOT + 'Saved/ClaudeSurvey/probe', exist_ok=True)
with open(ROOT + 'Saved/ClaudeSurvey/probe/calls_%s.json' % path.split('/')[-1], 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
for k, v in out.items():
    unreal.log('CLAUDE| CSP %s %s %d %s' % (path.split('/')[-1], k, len(v), json.dumps([[a, b, c] for a, b, c, d in v], ensure_ascii=False)))
unreal.log('CLAUDE| CSP done %s %s' % (path.split('/')[-1], sorted(out)))
