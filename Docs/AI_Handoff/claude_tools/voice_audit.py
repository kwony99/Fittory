# voice_audit.py - read only: every dialogue line in the game's blueprints and whether a voice plays with it (12/11, HANDOFF.md 57)
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/voice_audit.py',encoding='utf-8').read(), {})
#   {'P': {'levels': ['/Game/_Jelly/Maps/L_JellyRoom', '/Game/_Jelly/Maps/L_MainStage']}} also reads the trigger / squat zone lines
#   placed in those maps (loads each map, never saves, then opens the map that was open). Not in Play, nothing unsaved.
# A "line" = a call node with an input pin named Line (Say / Talk / ShadowSay / ShowLine / ShowLineAs / SayChallengeLine ...; not
# the game manager's VoiceForLine(Line), 12/14, which is a voice) or a
# SetText whose widget is a subtitle / bubble / talk text. Its voice = a Voice* / Vo_* call or a Play Sound with a /VOICE/ sound reached
# from it on exec links (8 nodes, not past another line), or the node right before it (one exec hop, not a rep-count voice), or anywhere in the same function graph
# when the line sits in a Vo_* / Voice* helper. Lines fed by an array (Get (a copy)) list the array's values from the class defaults.
# Lines whose text comes from a function input (the Say / ShowLineAs wrappers themselves) are marked 'wrapper'.
# Result: Saved/ClaudeSurvey/voice/voice_audit.json + .csv, log 'CLAUDE| VAU'
import unreal, json, os, re, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/voice/'
IN, OUT = unreal.EdGraphPinDirection.EGPD_INPUT, unreal.EdGraphPinDirection.EGPD_OUTPUT
TEXT_W = re.compile(r'(subtitle|line|talk|bubble|speech|say)', re.I)
KO = re.compile(r'[\uac00-\ud7a3]')
SKIP_BP = ('WBP_StageClear', 'WBP_StageClear2', 'WBP_SpeechBubble', 'WBP_DroneTalk')   # result-screen advice / unused bubbles: not spoken


def L(*a):
    unreal.log('CLAUDE| VAU ' + ' '.join(str(x) for x in a))


def T(n):
    return re.sub(r'[\s_]', '', str(n.get_node_title()).split('\n')[0]).lower()


def pins(n, d):
    return [p for p in n.list_all_pins() if p.get_pin_direction() == d]


def pin(n, name, out=False):
    for p in pins(n, OUT if out else IN):
        if str(p.get_pin_name()) == name:
            return p
    return None


def is_exec(p):
    try:
        return str(p.get_pin_type_display_string()).lower() == 'exec'
    except Exception:
        return False


def val(p):
    try:
        v = str(p.get_pin_value())
    except Exception:
        return ''
    m = re.match(r'NSLOCTEXT\("[^"]*",\s*"[^"]*",\s*"(.*)"\)$', v, re.S)
    return m.group(1) if m else v


def is_line(n):
    if not isinstance(n, unreal.K2Node_CallFunction):
        return False
    if T(n).startswith('voice'):                 # (12/14) VoiceForLine(Line) is the voice of a line, not a line
        return False
    p = pin(n, 'Line')
    if p is not None and not is_exec(p):
        return True
    if T(n).startswith('settext'):
        tg = pin(n, 'self')
        srcs = [q.get_owning_node() for q in tg.list_connected_pins()] if tg else []
        return any(TEXT_W.search(str(s.get_node_title())) for s in srcs)
    return False


def voice_of(n):
    t = T(n)
    if t.startswith('voice') or t.startswith('vo'):
        p = pin(n, 'Voice')
        return (val(p).split('.')[-1] if p is not None and val(p) else t)
    if 'sound' in t and ('play' in t or 'spawn' in t):
        for p in pins(n, IN):
            v = val(p)
            if '/VOICE/' in v:
                return v.split('.')[-1]
    return None


def exec_next(n):
    out = []
    for p in pins(n, OUT):
        if is_exec(p):
            out += [q.get_owning_node() for q in p.list_connected_pins()]
    return out


def exec_prev(n):
    out = []
    for p in pins(n, IN):
        if is_exec(p):
            out += [q.get_owning_node() for q in p.list_connected_pins()]
    return out


def find_voice(n, depth=8):
    seen, front = {n.get_path_name()}, [n]
    for _ in range(depth):
        nxt = []
        for m in front:
            for o in exec_next(m):
                k = o.get_path_name()
                if k in seen:
                    continue
                seen.add(k)
                v = voice_of(o)
                if v:
                    return v, 'after'
                if not is_line(o):
                    nxt.append(o)
        front = nxt
    for o in exec_prev(n):                                   # right before it (one hop), not a rep count
        v = voice_of(o)
        if v and 'count' not in T(o):
            return v, 'before'
    return None, None


def line_text(n, cdo):
    p = pin(n, 'Line') or pin(n, 'InText')
    if p is None:
        return '', 'none'
    srcs = [q for q in p.list_connected_pins()]
    if not srcs:
        return val(p), 'literal'
    s = srcs[0].get_owning_node()
    if isinstance(s, unreal.K2Node_FunctionEntry):
        return '(input %s)' % srcs[0].get_pin_name(), 'wrapper'
    if T(s).startswith('get(acopy)') or T(s) == 'get':
        arr = pin(s, 'Array') or pins(s, IN)[0]
        an = [q.get_owning_node() for q in arr.list_connected_pins()]
        name = str(an[0].get_node_title()).split('\n')[0] if an else '?'
        var = name.replace('Get ', '').replace(' ', '')
        vals = []
        try:
            vals = [str(x) for x in cdo.get_editor_property(var)]
        except Exception:
            try:
                vals = [str(x) for x in cdo.get_editor_property(name.replace('Get ', ''))]
            except Exception:
                pass
        return 'array %s: %s' % (var, ' / '.join(vals)), 'array'
    if T(s).startswith('formattext') or T(s).startswith('append'):
        parts = [val(q) for q in pins(s, IN) if val(q) and not q.list_connected_pins()]
        return '(%s) %s' % (T(s), ' + '.join(parts)), 'built'
    if T(s).startswith('select'):
        opts, front, seen = [], [s], set()
        while front:
            m = front.pop()
            if m.get_path_name() in seen:
                continue
            seen.add(m.get_path_name())
            for q in pins(m, IN):
                if q.list_connected_pins():
                    front += [c.get_owning_node() for c in q.list_connected_pins() if T(c.get_owning_node()).startswith('select')]
                elif KO.search(val(q)) and val(q) not in opts:
                    opts.append(val(q))
        return 'select: %s' % ' / '.join(opts), 'select'
    owner = ''
    sp = pin(s, 'self')
    if sp is not None and sp.list_connected_pins():
        owner = str(sp.list_connected_pins()[0].get_owning_node().get_node_title()).split('\n')[0]
    return '(var %s%s)' % (str(s.get_node_title()).split('\n')[0], (' of ' + owner) if owner else ''), 'other'


def event_of(n, depth=60):
    seen, front = set(), [n]
    for _ in range(depth):
        nxt = []
        for m in front:
            if isinstance(m, (unreal.K2Node_Event, unreal.K2Node_CustomEvent, unreal.K2Node_FunctionEntry, unreal.K2Node_ComponentBoundEvent, unreal.K2Node_InputKey)):
                return str(m.get_node_title()).split('\n')[0]
            for o in exec_prev(m):
                if o.get_path_name() not in seen:
                    seen.add(o.get_path_name()); nxt.append(o)
        if not nxt:
            break
        front = nxt
    return '?'


def speaker(n, bpname):
    t = T(n)
    if t == 'say':
        return '버니'
    if t == 'talk':
        return '경비 드론'
    if t == 'shadowsay':
        return '섀도우'
    sp = pin(n, 'Speaker')
    if sp is not None and val(sp):
        return val(sp)
    if t.startswith('saychallengeline'):
        return '버니'
    return '(%s)' % t


def graph_list(bp):
    out = []
    try:
        gs = BT.list_graphs(bp)
    except Exception as ex:
        L('list_graphs failed', bp.get_name(), ex)
        gs = []
    for g in gs:
        if isinstance(g, str):
            try:
                g = BT.get_graph(bp, g)
            except Exception:
                continue
        out.append(g)
    return out


def scan():
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = ar.get_assets_by_path('/Game/_Jelly', recursive=True)
    bps = []
    for a in assets:
        cls = str(a.asset_class_path.asset_name) if hasattr(a, 'asset_class_path') else str(a.asset_class)
        if cls in ('Blueprint', 'WidgetBlueprint'):
            bps.append(str(a.package_name))
    rows, used = [], {}
    for path in sorted(bps):
        try:
            bp = unreal.load_asset(path)
            try:
                cdo = unreal.get_default_object(bp.generated_class())
            except Exception:
                cdo = None
            for g in graph_list(bp):
                gname = g.get_name()
                nodes = BT.find_nodes(g, '')
                helper_voice = None
                if gname.lower().startswith(('vo', 'voice')):
                    vs = [voice_of(n) for n in nodes if voice_of(n)]
                    helper_voice = vs[0] if vs else None
                for n in nodes:
                    v = voice_of(n)
                    if v:
                        used[v] = used.get(v, 0) + 1
                    if not is_line(n):
                        continue
                    text, kind = line_text(n, cdo)
                    if (kind == 'literal' and not KO.search(text)) or kind == 'wrapper' or path.split('/')[-1] in SKIP_BP:
                        continue
                    vo, where = find_voice(n)
                    if vo is None and helper_voice:
                        vo, where = helper_voice, 'helper'
                    rows.append(dict(bp=path.split('/')[-1], graph=gname, event=event_of(n), node=n.get_name(), who=speaker(n, path), kind=kind,
                                     line=text, voice=vo or '', where=where or ''))
        except Exception as ex:
            L('scan failed', path, ex, traceback.format_exc()[-300:])
    return rows, used


def assets_voice():
    ar = unreal.AssetRegistryHelpers.get_asset_registry()
    out = []
    for a in ar.get_assets_by_path('/Game/_Jelly/Sound/VOICE', recursive=True):
        out.append(str(a.asset_name))
    return sorted(out)


LEVELS = (globals().get('P') or {}).get('levels', [])
LV_CLASSES = {'BP_ObstacleTrigger': ('BunnyLine', 'RequiredAction'), 'BP_SquatZone': ('StartLine', 'MidLine', 'EndLine', 'DownLine', 'FailLine', 'LostLine')}


def level_lines():
    out = []
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    start = ues.get_editor_world().get_path_name().split('.')[0]
    for lv in LEVELS:
        les.load_level(lv)
        for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
            cn = a.get_class().get_name().replace('_C', '')
            if cn not in LV_CLASSES:
                continue
            row = {'level': lv.split('/')[-1], 'actor': a.get_actor_label(), 'class': cn}
            for pn in LV_CLASSES[cn]:
                try:
                    row[pn] = str(a.get_editor_property(pn))
                except Exception as ex:
                    row[pn] = 'err %s' % ex
            out.append(row)
    if LEVELS:
        les.load_level(start)
    return out


try:
    rows, used = scan()
    lvl = level_lines()
    vo_assets = assets_voice()
    os.makedirs(OUTD, exist_ok=True)
    json.dump({'rows': rows, 'level_lines': lvl, 'voices_used': used, 'voice_assets': vo_assets,
               'unused_voice_assets': [v for v in vo_assets if v not in used]},
              open(OUTD + 'voice_audit.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    import csv
    with open(OUTD + 'voice_audit.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['bp', 'graph', 'event', 'node', 'who', 'kind', 'line', 'voice', 'where'])
        for r in rows:
            w.writerow([r[k] for k in ('bp', 'graph', 'event', 'node', 'who', 'kind', 'line', 'voice', 'where')])
    L('done lines', len(rows), 'no voice', sum(1 for r in rows if not r['voice']), 'voice assets', len(vo_assets))
except Exception:
    L('ERROR', traceback.format_exc().replace('\n', ' / '))
