# build_laser_result.py - boss laser: no success / fail picture at the end, bunny subtitles instead (12/11 dawn, HANDOFF.md 55)
#   User 12/11: "3번중 1번이라도 실패하면 레이저 공격 3번이 끝나고 실패라고 떠. 레이저에서는 성공 실패 말고 자막으로" -> "레이저 결과를 위의 추천대로 바꾸자"
#   - every dodged shot: the bunny says 피했다! (0.9 s) right when the laser hits the floor (LaserFire, not the bunny's lane)
#   - the end of the round (LaserEnd): no ShowResult picture any more; 0 hits = 휴~ 버텼다! + voice BS_02 (as before),
#     1 .. 2 hits = "<dodged>발 피했어! 다음엔 다 피하자!" (subtitle only), all hit = 앗, 따가워..! (as before)
#   - a hit stays as it was (태엽 -1, 으앗!, red flash)
# Editor Python, not during Play (L_MainStage may be open, it is never saved):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_laser_result.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Steps: 'check' (read only -> Saved/ClaudeSurvey/laser/result_check.json, state old / new), 'arena' (the change; runs again safely),
#        'tidy' (the Get SubtitleWidget left from the old ShowResult; arena now deletes it itself)
# Uses the helpers of build_voice.py (loaded with no steps). Log 'CLAUDE| BLR'
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
NS = {'P': {'steps': []}}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_voice.py', encoding='utf-8').read(), NS)
P = globals().get('P') or {'steps': ['check']}
STEPS = P.get('steps', ['check'])
OUTF = ROOT + 'Saved/ClaudeSurvey/laser/result_' + '_'.join(STEPS) + '.json'
RES = {'log': [], 'err': []}
BT, T, pin, pins, link, setv, node, IN, OUT = (NS[k] for k in ('BT', 'T', 'pin', 'pins', 'link', 'setv', 'node', 'IN', 'OUT'))
owned, by_title, line_val, G, find_any, opin, node_xy, is_exec, has_exec = (
    NS[k] for k in ('owned', 'by_title', 'line_val', 'G', 'find_any', 'opin', 'node_xy', 'is_exec', 'has_exec'))
AR = NS['AR_PATH']
DODGE = '피했다!'
DODGE_T = 0.9
PART_TAIL = '발 피했어! 다음엔 다 피하자!'
PART_T = 2.4
OK_LINE = '휴~ 버텼다!'
ALL_HIT = '앗, 따가워..!'
LESS = [('Less(<)', 'Utilities|Operators|Less(<)'), ('Less(<)', None), ('<', 'Operators')]


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| BLR ' + s)


def targets(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]


def src(n, pname):
    return [q.get_owning_node() for q in pin(n, pname).list_connected_pins()]


def parts(bp):
    g = BT.get_graph(bp, 'EventGraph')
    fire = owned(g, 'LaserFire')
    hit_br = [b for b in fire if T(b) == 'branch' and any(
        T(e).startswith('equal') and any(T(s) == 'getlaserlane' for s in src(e, 'B')) for e in src(b, 'Condition'))]
    if len(hit_br) != 1:
        raise RuntimeError('LaserFire lane Branch found %d times' % len(hit_br))
    end = owned(g, 'LaserEnd')
    ok_say = [n for n in end if T(n) == 'say' and line_val(n) == OK_LINE]
    if len(ok_say) != 1:
        raise RuntimeError('LaserEnd %s Say found %d times' % (OK_LINE, len(ok_say)))
    res_br = [b for b in end if T(b) == 'branch' and ok_say[0] in targets(pin(b, 'then', True))]
    if len(res_br) != 1:
        raise RuntimeError('LaserEnd result Branch found %d times' % len(res_br))
    return g, hit_br[0], end, res_br[0]


def state(bp):
    g, hb, end, rb = parts(bp)
    out = {}
    el = targets(pin(hb, 'else', True))
    out['dodge_else'] = [(T(n), line_val(n)) for n in el]
    out['showresult'] = len([n for n in end if T(n) == 'showresult'])
    re_ = targets(pin(rb, 'else', True))
    out['result_else'] = [T(n) for n in re_]
    if re_ and T(re_[0]) == 'branch':
        nb = re_[0]
        out['part_then'] = [(T(n), line_val(n)) for n in targets(pin(nb, 'then', True))]
        out['part_else'] = [(T(n), line_val(n)) for n in targets(pin(nb, 'else', True))]
        out['part_cond'] = [T(n) for n in src(nb, 'Condition')]
        st = [n for n in targets(pin(nb, 'then', True)) if T(n) == 'say']
        out['part_line_src'] = [T(n) for n in src(st[0], 'Line')] if st else []
        out['part_tail'] = [str(pin(n, 'B').get_pin_value()) for n in (src(st[0], 'Line') if st else []) if T(n).startswith('append')]
    new = (out['dodge_else'] and out['dodge_else'][0] == ('say', DODGE) and out['showresult'] == 0
           and any(k in out.get('part_cond', [''])[0] for k in ('less', '<')) and out.get('part_else') == [('say', ALL_HIT)]
           and out.get('part_tail') == [PART_TAIL])
    out['dangling'] = [[n.get_name(), T(n), list(node_xy(n))] for n in dangling(g)]
    out['state'] = 'new' if new else 'old'
    return out


def dangling(g):
    # pure nodes (no exec pins) whose outputs feed nothing
    out = []
    for n in BT.find_nodes(g, ''):
        if has_exec(n) or isinstance(n, (unreal.K2Node_Event, unreal.K2Node_CustomEvent)):
            continue
        outs = pins(n, OUT)
        if outs and not any(p.list_connected_pins() for p in outs):
            out.append(n)
    return out


def step_check():
    bp = unreal.load_asset(AR)
    RES['check'] = state(bp)
    L('check', json.dumps(RES['check'], ensure_ascii=False))


def feeders(n):
    # pure nodes (no exec pins) that feed n's data inputs, nearest first
    out, front, seen = [], [n], set()
    while front:
        nxt = []
        for m in front:
            for p in pins(m, IN):
                if is_exec(p):
                    continue
                for q in p.list_connected_pins():
                    o = q.get_owning_node()
                    k = o.get_path_name()
                    if k in seen or has_exec(o):
                        continue
                    seen.add(k); out.append(o); nxt.append(o)
        front = nxt
    return out


def say_on(g, x, y, line, dur):
    sy = node(g, 'Class|BPBunny|Say', x, y)
    link(G(g, 'Bunny', x - 220, y + 200), None, sy, 'self')
    if line is not None:
        setv(sy, 'Line', line)
    setv(sy, 'Duration', '%.2f' % dur)
    return sy


def step_arena():
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running')
    bp = unreal.load_asset(AR)
    g, hb, end, rb = parts(bp)
    # 1) LaserFire: lane Branch False (dodged) -> Say 피했다! -> what False ran before (Delay 0.45 -> next shot / LaserEnd)
    ep = pin(hb, 'else', True)
    nxt = targets(ep)
    if nxt and T(nxt[0]) == 'say' and line_val(nxt[0]) == DODGE:
        L('dodge line there')
    else:
        x, y = node_xy(hb)
        sy = say_on(g, x + 300, y + 420, DODGE, DODGE_T)
        olds = list(ep.list_connected_pins())
        for q in olds:
            ep.break_single_pin_link(q)
        link(ep, None, sy, 'execute')
        for q in olds:
            link(sy, 'then', q, None)
        L('LaserFire dodge Branch False -> Say', DODGE, '->', [T(q.get_owning_node()) for q in olds])
    # 2) LaserEnd: ShowResult out (what ran it -> what it ran), its pure feeders too when nothing else uses them
    srs = [n for n in end if T(n) == 'showresult']
    for sr in srs:
        prev = list(pin(sr, 'execute').list_connected_pins())
        after = list(pin(sr, 'then', True).list_connected_pins())
        feed = feeders(sr)
        for q in prev:
            for a in after:
                link(q, None, a, None)
        BT.delete_node(sr)
        gone = 0
        for _ in range(4):
            for f in list(feed):
                if not any(p.list_connected_pins() for p in pins(f, OUT)):
                    BT.delete_node(f); feed.remove(f); gone += 1
        L('LaserEnd ShowResult out:', [T(q.get_owning_node()) for q in prev], '->', [T(a.get_owning_node()) for a in after],
          'feeders deleted', gone)
    # 3) LaserEnd: result Branch False (hits > 0) -> Branch(LaserHits < LaserShots)
    #      True  -> Say(ToString(LaserShots - LaserHits) + 발 피했어! ..., 2.4) -> the old Say's next (Delay 2.4)
    #      False -> the old Say 앗, 따가워..! (all shots hit)
    rp = pin(rb, 'else', True)
    old = targets(rp)
    if old and T(old[0]) == 'branch':
        L('part branch there')
    else:
        if len(old) != 1 or T(old[0]) != 'say' or line_val(old[0]) != ALL_HIT:
            raise RuntimeError('result Branch False is not the %s Say: %s' % (ALL_HIT, [(T(n), line_val(n)) for n in old]))
        os_ = old[0]
        tail = list(pin(os_, 'then', True).list_connected_pins())
        x, y = node_xy(os_)
        less = NS['opx'](g, LESS, G(g, 'LaserHits', x - 300, y + 560), G(g, 'LaserShots', x - 300, y + 660), x - 60, y + 600)
        nb = node(g, NS['find_tid'](g, 'Branch', 'Utilities|FlowControl|Branch'), x - 20, y + 420)
        link(less, None, nb, 'Condition')
        for q in list(rp.list_connected_pins()):
            rp.break_single_pin_link(q)
        link(rp, None, nb, 'execute')
        link(nb, 'else', os_, 'execute')
        sy = say_on(g, x + 320, y + 420, None, PART_T)
        lp = pin(sy, 'Line')
        kind = str(lp.get_pin_type_display_string()).lower()
        dodged = NS['opx'](g, NS['SUB'], G(g, 'LaserShots', x - 100, y + 860), G(g, 'LaserHits', x - 100, y + 960), x + 120, y + 900)
        if 'text' in kind:
            ft = node(g, NS['find_tid'](g, 'FormatText', 'Utilities|Text|FormatText'), x + 300, y + 900)
            setv(ft, 'Format', '{0}' + PART_TAIL)
            link(dodged, None, ft, '0')
            link(ft, 'Result', sy, 'Line')
        else:
            ts = node(g, find_any(g, [('ToString(Integer)', 'Utilities|String|ToString(Integer)'), ('ToString(Integer)', None)]),
                      x + 300, y + 900)
            link(dodged, None, ts, 'InInt')
            ap = node(g, find_any(g, [('Append', 'Utilities|String|Append'), ('Append', 'String')]), x + 520, y + 900)
            link(ts, 'ReturnValue', ap, 'A')
            setv(ap, 'B', PART_TAIL)
            link(ap, 'ReturnValue', sy, 'Line')
        link(nb, 'then', sy, 'execute')
        for q in tail:
            link(sy, 'then', q, None)
        L('LaserEnd hits>0 -> Branch(LaserHits < LaserShots): True Say(N' + PART_TAIL + ') / False', ALL_HIT,
          'line pin', kind, '-> next', [T(q.get_owning_node()) for q in tail])
    BT.compile_blueprint(bp)
    total, errs = NS_node_errors(bp)
    st = str(bp.get_editor_property('status'))
    L('compiled', st, 'nodes', total, 'errors', errs)
    if errs or 'ERROR' in st.upper():
        raise RuntimeError('BP_BossArena has errors - not saved: %s %s' % (st, errs))
    L('saved', NS['EAL'].save_asset(AR, only_if_is_dirty=False))
    RES['after'] = state(bp)
    L('after', json.dumps(RES['after'], ensure_ascii=False))


def NS_node_errors(bp):
    errs, total = [], 0
    for n in BT.find_nodes(BT.get_graph(bp, 'EventGraph'), ''):
        total += 1
        try:
            js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
            em = json.loads(js).get('ErrorMsg', '') if js else ''
        except Exception as ex:
            em = 'probe failed %s' % ex
        if em:
            errs.append([n.get_name(), str(n.get_node_title()).split('\n')[0], em[:160]])
    return total, errs


def step_tidy():
    # the Get SubtitleWidget that fed the old ShowResult's Target (the first 'arena' run left it, 12/11) and the Get PlayerRef
    # behind it, when nothing else uses them. Other dangling nodes (an old Get (a copy)) are not this change's: left alone.
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running')
    bp = unreal.load_asset(AR)
    g = BT.get_graph(bp, 'EventGraph')
    before = set(n.get_name() for n in dangling(g))
    gone = []
    for n in dangling(g):
        if T(n) == 'getsubtitlewidget':
            gone.append(n.get_name()); BT.delete_node(n)
    for n in dangling(g):
        if T(n) == 'getplayerref' and n.get_name() not in before:
            gone.append(n.get_name()); BT.delete_node(n)
    L('tidy deleted', gone)
    if not gone:
        return
    BT.compile_blueprint(bp)
    total, errs = NS_node_errors(bp)
    st = str(bp.get_editor_property('status'))
    L('compiled', st, 'nodes', total, 'errors', errs)
    if errs or 'ERROR' in st.upper():
        raise RuntimeError('BP_BossArena has errors - not saved: %s %s' % (st, errs))
    L('saved', NS['EAL'].save_asset(AR, only_if_is_dirty=False))


STEP_FN = {'check': step_check, 'arena': step_arena, 'tidy': step_tidy}
for st in STEPS:
    try:
        L('step', st)
        STEP_FN[st]()
    except Exception as ex:
        RES['err'].append('%s: %s %s' % (st, ex, traceback.format_exc()[-900:]))
        L('ERROR in', st, ex)
        break
os.makedirs(os.path.dirname(OUTF), exist_ok=True)
json.dump(RES, open(OUTF, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(RES['err']))
