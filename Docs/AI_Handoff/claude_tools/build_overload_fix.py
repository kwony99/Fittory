# build_overload_fix.py - drone "출력 과부하." once per laser round (12/11 dawn, HANDOFF.md 58)
#   The drone said "출력 과부하." twice in one laser round: LaserEnd (voice VO_DRONE_10, put there 12/06, HANDOFF.md 32-2)
#   -> bunny result line -> about 4 s later StartBoxBurst said the same line again as a subtitle only (left from the 4-4 build).
#   User 12/11 02:55 chose "② 자막을 지우기": the StartBoxBurst Talk goes, the two Set BoxRightNext nodes that ran it now run
#   Set RotorBoost directly. LaserEnd (line + DRONE_10) stays as it is.
# Editor Python, not during Play (L_MainStage may be open, it is never saved):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_overload_fix.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Steps: 'check' (read only, state old / new) . 'fix' (runs again safely: nothing to do when the Talk is gone)
# Uses the helpers of build_voice.py (loaded with no steps). Result Saved/ClaudeSurvey/voice/overload_<steps>.json, log 'CLAUDE| BOF'
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
NS = {'P': {'steps': []}}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_voice.py', encoding='utf-8').read(), NS)
P = globals().get('P') or {'steps': ['check']}
STEPS = P.get('steps', ['check'])
OUTF = ROOT + 'Saved/ClaudeSurvey/voice/overload_' + '_'.join(STEPS) + '.json'
os.makedirs(os.path.dirname(OUTF), exist_ok=True)
RES = {'log': [], 'err': []}
BT, T, pin, pins, link, IN, OUT, owned, has_exec, lines_in = (NS[k] for k in (
    'BT', 'T', 'pin', 'pins', 'link', 'IN', 'OUT', 'owned', 'has_exec', 'lines_in'))
AR = '/Game/_Jelly/Blueprints/BP_BossArena'
LINE = '출력 과부하'
DRONE10 = 'VO_DRONE_10'


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| BOF ' + s)


def nexts(n, pname='then'):
    return [q.get_owning_node() for q in pin(n, pname, True).list_connected_pins()]


def prevs(n):
    return [q.get_owning_node() for q in pin(n, 'execute').list_connected_pins()]


def no_play():
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running')


def node_errors(bp, g):
    errs, total = [], 0
    for n in BT.find_nodes(g, ''):
        total += 1
        try:
            js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
            em = json.loads(js).get('ErrorMsg', '') if js else ''
        except Exception as ex:
            em = 'probe failed %s' % ex
        if em:
            errs.append([n.get_name(), str(n.get_node_title()).split('\n')[0], em[:160]])
    return total, errs


def voice_after_talk(talk, depth=4):
    # Talk ▷ Get Actor Of Class ▷ Is Valid ─valid▷ VoiceDrone(Voice=...) : the voice asset name, or ''
    front = [talk]
    for _ in range(depth):
        nxt = []
        for m in front:
            for p in pins(m, OUT):
                for q in p.list_connected_pins():
                    o = q.get_owning_node()
                    if T(o).startswith('voice'):
                        try:
                            return str(pin(o, 'Voice').get_pin_value()).split('.')[-1]
                        except RuntimeError:
                            return '?'
                    if has_exec(o):
                        nxt.append(o)
        front = nxt
    return ''


def state():
    out = {}
    bp = unreal.load_asset(AR)
    g = BT.get_graph(bp, 'EventGraph')
    le = lines_in(owned(g, 'LaserEnd'), [LINE])
    out['laserend_lines'] = len(le)
    out['laserend_voice'] = [voice_after_talk(n) for n in le]
    bb_nodes = owned(g, 'StartBoxBurst')
    bb = lines_in(bb_nodes, [LINE])
    out['boxburst_lines'] = len(bb)
    rb = [n for n in bb_nodes if T(n) == 'setrotorboost']
    sbr = [n for n in bb_nodes if T(n) == 'setboxrightnext']
    out['boxrightnext_next'] = sorted(T(m) for s in sbr for m in nexts(s))
    out['rotorboost_first_prev'] = sorted(T(m) for m in prevs(rb[0])) if rb else []
    new = (out['laserend_lines'] == 1 and out['laserend_voice'] == [DRONE10] and out['boxburst_lines'] == 0
           and out['boxrightnext_next'] == ['setrotorboost', 'setrotorboost'])
    out['state'] = 'new' if new else 'old'
    return out


def step_check():
    s = state()
    RES['check'] = s
    L('check', json.dumps(s, ensure_ascii=False))


def step_fix():
    no_play()
    bp = unreal.load_asset(AR)
    g = BT.get_graph(bp, 'EventGraph')
    bb_nodes = owned(g, 'StartBoxBurst')
    talks = lines_in(bb_nodes, [LINE])
    if not talks:
        L('fix: no 출력 과부하 Talk in StartBoxBurst - nothing to do')
        return
    if len(talks) != 1:
        raise RuntimeError('StartBoxBurst has %d 출력 과부하 lines' % len(talks))
    talk = talks[0]
    if voice_after_talk(talk):
        raise RuntimeError('the StartBoxBurst line has a voice after it - not the subtitle-only line')
    prev = list(pin(talk, 'execute').list_connected_pins())
    nxt = list(pin(talk, 'then', True).list_connected_pins())
    if sorted(T(q.get_owning_node()) for q in prev) != ['setboxrightnext', 'setboxrightnext'] or [T(q.get_owning_node()) for q in nxt] != ['setrotorboost']:
        raise RuntimeError('unexpected links: prev %s next %s' % ([T(q.get_owning_node()) for q in prev], [T(q.get_owning_node()) for q in nxt]))
    # pure nodes that only feed the Talk (Get Drone) go with it; a pure node others still use stays
    gone = {talk.get_path_name()}
    kill = [talk]
    for p in pins(talk, IN):
        for q in p.list_connected_pins():
            o = q.get_owning_node()
            if has_exec(o) or o.get_path_name() in gone:
                continue
            users = [r.get_owning_node().get_path_name() for op in pins(o, OUT) for r in op.list_connected_pins()]
            if all(u in gone for u in users):
                kill.append(o); gone.add(o.get_path_name())
            else:
                L('  keep', o.get_name(), T(o), '(used by', len(users), 'pins)')
    for q in prev:
        q.break_single_pin_link(pin(talk, 'execute'))
        for t_ in nxt:
            link(q, None, t_, None)
    for k in kill:
        L('  delete', k.get_name(), T(k))
        BT.delete_node(k)
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, g)
    st = str(bp.get_editor_property('status'))
    L('BP_BossArena compiled', st, 'nodes', total, 'errors', errs)
    if errs or 'ERROR' in st.upper():
        raise RuntimeError('BP_BossArena has errors - not saved')
    L('BP_BossArena saved', NS['EAL'].save_asset(AR, only_if_is_dirty=False))


try:
    for s in STEPS:
        L('step', s)
        {'check': step_check, 'fix': step_fix}[s]()
except Exception:
    RES['err'].append(traceback.format_exc())
    L('ERROR', traceback.format_exc().replace('\n', ' / ')[-600:])
with open(OUTF, 'w', encoding='utf-8') as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(RES['err']))
