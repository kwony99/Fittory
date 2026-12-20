# bp_event_probe.py - read only: exec trees of named events / functions of any blueprint -> Saved/ClaudeSurvey/probe/<OUT>.txt (12/11)
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/bp_event_probe.py',encoding='utf-8').read(),
#           {'P': {'bp': '/Game/_Jelly/Blueprints/BP_BossArena', 'graph': 'EventGraph', 'events': ['StartThrowPhase'], 'out': 'throw'}})
#   'graph' can be a function graph name (then 'events' = [] dumps from its entry). Log 'CLAUDE| BEP'
import unreal, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
NS = {'P': {'steps': []}}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_voice.py', encoding='utf-8').read(), NS)
BT, T, pins, OUT, IN, is_exec, has_exec, event = NS['BT'], NS['T'], NS['pins'], NS['OUT'], NS['IN'], NS['is_exec'], NS['has_exec'], NS['event']
P = globals().get('P') or {}
OUTF = ROOT + 'Saved/ClaudeSurvey/probe/%s.txt' % P.get('out', 'flow')
EVENTS = P.get('events', [])
BPP = P.get('bp', NS['AR_PATH'])
GRAPH = P.get('graph', 'EventGraph')
VARS = P.get('vars', '')
lines = []


def L(*a):
    unreal.log('CLAUDE| BEP ' + ' '.join(str(x) for x in a))


def src_text(p, depth=0):
    out = []
    for q in p.list_connected_pins():
        o = q.get_owning_node()
        t = T(o)
        if has_exec(o) or depth >= 3:
            out.append('%s.%s' % (t, q.get_pin_name()))
        else:
            args = data_args(o, depth + 1)
            out.append('%s(%s).%s' % (t, args, q.get_pin_name()))
    return '/'.join(out)


def data_args(n, depth=0):
    a = []
    for p in pins(n, IN):
        if is_exec(p):
            continue
        nm = str(p.get_pin_name())
        if p.list_connected_pins():
            a.append('%s<-%s' % (nm, src_text(p, depth)))
        else:
            try:
                v = str(p.get_pin_value())
            except Exception:
                v = ''
            if v not in ('', 'None') and nm != 'self':
                a.append('%s=%s' % (nm, v[:80]))
    return ', '.join(a)


def walk(n, depth, seen):
    pad = '  ' * depth
    key = n.get_path_name()
    if key in seen:
        lines.append(pad + '(goto %s %s)' % (T(n), n.get_name()))
        return
    seen.add(key)
    lines.append(pad + '%s(%s)  [%s]' % (T(n), data_args(n), n.get_name()))
    outs = [p for p in pins(n, OUT) if is_exec(p) and p.list_connected_pins()]
    single = len(outs) == 1 and len(outs[0].list_connected_pins()) == 1
    for p in outs:
        for q in p.list_connected_pins():
            o = q.get_owning_node()
            if single:
                walk(o, depth, seen)
            else:
                lines.append(pad + '  %s >' % p.get_pin_name())
                walk(o, depth + 2, seen)


try:
    bp = unreal.load_asset(BPP)
    g = BT.get_graph(bp, GRAPH)
    if not EVENTS:
        ents = [n for n in BT.find_nodes(g, '') if isinstance(n, (unreal.K2Node_FunctionEntry, unreal.K2Node_Event, unreal.K2Node_CustomEvent))]
        for e in ents:
            lines.append('')
            lines.append('### ' + GRAPH + ' :: ' + T(e))
            walk(e, 0, set())
    for ev in EVENTS:
        lines.append('')
        lines.append('### ' + ev)
        try:
            walk(event(g, ev), 0, set())
        except Exception as ex:
            lines.append('ERR %s' % ex)
    if VARS:
        lines.append('')
        lines.append('vars: ' + ', '.join(sorted(v for v in NS['var_names'](bp) if any(k.lower() in v.lower() for k in VARS.split(',')))))
except Exception:
    lines.append(traceback.format_exc())
os.makedirs(os.path.dirname(OUTF), exist_ok=True)
open(OUTF, 'w', encoding='utf-8').write('\n'.join(lines))
L('done', len(lines))
