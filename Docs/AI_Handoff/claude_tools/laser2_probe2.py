# laser2_probe2.py - read only: the events around the LaserBeam nodes of BP_BossArena (2026-11-22 night, HANDOFF 14-26)
# For every node named in L2P_NODES (default: the LaserBeam Set World Transform / Set Visibility nodes found by laser2_probe.py):
#   - the event it hangs off (walk the white exec wires backwards) and that event's whole exec chain (forward)
#   - the pure data nodes that feed it (recursively), with every link of each of them (to see what is shared)
# Result: Saved/ClaudeSurvey/laser2/bp_laser2.json, log 'CLAUDE| L2Q'. Nothing is changed.
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/laser2_probe2.py',encoding='utf-8').read())
import unreal, json, os, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = PROJ + 'Saved/ClaudeSurvey/laser2'
os.makedirs(OUT, exist_ok=True)
IN, OUTD = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT
WANT = globals().get('L2P_NODES') or ['K2Node_CallFunction_193', 'K2Node_CallFunction_289', 'K2Node_CallFunction_290',
                                      'K2Node_CallFunction_294', 'K2Node_CallFunction_199']


def L(*a):
    unreal.log('CLAUDE| L2Q ' + ' '.join(str(x) for x in a))


def is_exec(p):
    return 'exec' in str(p.get_pin_type_display_string()).lower()


def info(n):
    d = dict(name=n.get_name(), title=str(n.get_node_title()), cls=n.get_class().get_name(), ins=[], outs=[])
    try:
        pos = BT.get_node_position(n) if hasattr(BT, 'get_node_position') else None
        d['pos'] = [pos.x, pos.y] if pos is not None else None
    except Exception:
        d['pos'] = None
    for p in n.list_all_pins():
        links = [[c.get_owning_node().get_name(), str(c.get_owning_node().get_node_title()), str(c.get_pin_name())]
                 for c in p.list_connected_pins()]
        e = [str(p.get_pin_name()), str(p.get_pin_type_display_string()), str(p.get_pin_value())[:100], links]
        (d['ins'] if p.get_pin_direction() == IN else d['outs']).append(e)
    return d


try:
    bp = unreal.load_asset('/Game/_Jelly/Blueprints/BP_BossArena')
    g = BT.get_graph(bp, 'EventGraph')
    nodes = {n.get_name(): n for n in BT.find_nodes(g, '')}
    res = {}
    for want in WANT:
        n = nodes.get(want)
        if n is None:
            res[want] = 'missing'
            continue
        # event root: follow exec inputs backwards (first link each time)
        cur, path = n, []
        for _ in range(200):
            ins = [p for p in cur.list_all_pins() if p.get_pin_direction() == IN and is_exec(p) and p.list_connected_pins()]
            if not ins:
                break
            cur = ins[0].list_connected_pins()[0].get_owning_node()
            path.append(cur.get_name())
        root = cur
        chain, seen, stack = [], set(), [root]
        while stack and len(seen) < 120:
            c = stack.pop(0)
            if c.get_name() in seen:
                continue
            seen.add(c.get_name())
            chain.append(info(c))
            for p in c.list_all_pins():
                if p.get_pin_direction() == OUTD and is_exec(p):
                    for k in p.list_connected_pins():
                        stack.append(k.get_owning_node())
        # data feeders of the wanted node
        feed, fseen, fstack = [], set(), [n]
        while fstack and len(fseen) < 200:
            c = fstack.pop()
            for p in c.list_all_pins():
                if p.get_pin_direction() == IN and not is_exec(p):
                    for k in p.list_connected_pins():
                        s = k.get_owning_node()
                        if s.get_name() not in fseen:
                            fseen.add(s.get_name())
                            feed.append(info(s))
                            fstack.append(s)
        res[want] = dict(root=root.get_name(), root_title=str(root.get_node_title()), back=path, chain=chain, feeders=feed)
        L(want, '<-', root.get_name(), str(root.get_node_title()), 'chain', len(chain), 'feeders', len(feed))
    with open(OUT + '/bp_laser2.json', 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    L('done')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
