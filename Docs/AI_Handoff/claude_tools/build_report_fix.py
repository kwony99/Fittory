# build_report_fix.py - stage clear report fixes (12/11 dawn, HANDOFF.md 56)
#   User 12/11 01:41 (picture of a boss-only clear: squat 4% / oblique 38% / jump squat "—" / 9 kcal):
#   - jump squat "—" after a boss-only run: the rate counted only the main stage jump-squat cards (BP_Player JumpCards).
#     Now ShowStageClear adds the boss part throws: chances = ThrowHits + ThrowFails, made = ThrowHits.
#   - calories "always low": user chose "운동한 시간 기준" -> minutes from the start of the run (StartRun -> ResetModel) to the
#     clear screen x KcalPerMin 8.0 (7 MET vigorous calisthenics, 65 kg: 7 x 3.5 x 65 / 200; 5.7 = 5 MET until 12/11 02:30). PlaySec <= 0 (not given) -> the old
#     rep formula (squat 0.6 + stretch 0.3 + jump squat 1.0).
#   (the posture score scale is Python: Tools/vision/fittory_gate.py form_score)
# Editor Python, not during Play (L_MainStage may be open, it is never saved):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_report_fix.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Steps (each runs again safely): 'check' (read only, state old / new) . 'gm' (BP_GameManager RunStartSec) . 'widget'
#   (WBP_StageClear2 PlaySec / KcalPerMin + ApplyRecord kcal) . 'arena' (BP_BossArena ShowStageClear). Order: gm, widget, arena.
# Uses the helpers of build_voice.py (loaded with no steps). Result Saved/ClaudeSurvey/report56/fix_<steps>.json, log 'CLAUDE| BRF'
import unreal, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
NS = {'P': {'steps': []}}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_voice.py', encoding='utf-8').read(), NS)
from editor_toolset.toolsets.blueprint import _BlueprintCache
P = globals().get('P') or {'steps': ['check']}
STEPS = P.get('steps', ['check'])
OUTF = ROOT + 'Saved/ClaudeSurvey/report56/fix_' + '_'.join(STEPS) + '.json'
RES = {'log': [], 'err': []}
BT, T, pin, pins, link, setv, node, IN, OUT, G, find_any, opin, node_xy, is_exec, has_exec, owned, event = (NS[k] for k in (
    'BT', 'T', 'pin', 'pins', 'link', 'setv', 'node', 'IN', 'OUT', 'G', 'find_any', 'opin', 'node_xy', 'is_exec', 'has_exec', 'owned', 'event'))
GM = '/Game/_Jelly/Blueprints/BP_GameManager'
SC2 = '/Game/_Jelly/UI/WBP_StageClear2'
SC2_CLS = SC2 + '.WBP_StageClear2_C'
AR = '/Game/_Jelly/Blueprints/BP_BossArena'
KCAL_PER_MIN = 8.0     # 12/11 02:30 사용자 "칼로리만 조금 더 높여" -> 7 MET (활발한 맨몸 운동) x 3.5 x 65 kg / 200 = 7.96 (전 5.7 = 5 MET)
ADD = [('Add', 'Utilities|Operators|Add'), ('+', 'Operators')]
SUBT = [('Subtract', 'Utilities|Operators|Subtract'), ('-', 'Operators')]
MUL = [('Multiply', 'Utilities|Operators|Multiply'), ('*', 'Operators')]
DIV = [('Divide', 'Utilities|Operators|Divide'), ('/', 'Operators')]
LE = [('LessEqual(<=)', 'Utilities|Operators|LessEqual(<=)'), ('LessEqual(<=)', None), ('<=', 'Operators')]
SEL = [('SelectFloat', 'Math|Float|SelectFloat'), ('SelectFloat', None), ('Select Float', None)]
GTIME = [('GetGameTimeinSeconds', 'GameTime'), ('GetGameTimeInSeconds', 'GameTime'), ('Get Game Time in Seconds', 'GameTime')]


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| BRF ' + s)


def src_nodes(n, pname):
    return [q.get_owning_node() for q in pin(n, pname).list_connected_pins()]


def feeders(n, depth=4):
    # pure nodes (no exec pins) that feed n's data inputs
    out, front, seen = [], [n], set()
    for _ in range(depth):
        nxt = []
        for m in front:
            for p in pins(m, IN):
                if is_exec(p):
                    continue
                for q in p.list_connected_pins():
                    o = q.get_owning_node()
                    if o.get_path_name() in seen or has_exec(o):
                        continue
                    seen.add(o.get_path_name()); out.append(o); nxt.append(o)
        front = nxt
    return out


def no_play():
    if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is not None:
        raise RuntimeError('Play is running')


def game_time(g, x, y):
    n = node(g, find_any(g, GTIME), x, y)
    if 'gametime' not in T(n):
        raise RuntimeError('game time node is %s' % T(n))
    return opin(n, 'ReturnValue')


def node_errors(bp, graphs):
    errs, total = [], 0
    for gn in graphs:
        for n in BT.find_nodes(BT.get_graph(bp, gn), ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append([gn, n.get_name(), str(n.get_node_title()).split('\n')[0], em[:160]])
    return total, errs


def finish(bp, path, graphs):
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, graphs)
    st = str(bp.get_editor_property('status'))
    L(path.split('/')[-1], 'compiled', st, 'nodes', total, 'errors', errs)
    if errs or 'ERROR' in st.upper():
        raise RuntimeError('%s has errors - not saved' % path)
    L(path.split('/')[-1], 'saved', NS['EAL'].save_asset(path, only_if_is_dirty=False))


# ---------------- check ----------------
def state():
    out = {}
    gm = unreal.load_asset(GM)
    out['gm_var'] = 'RunStartSec' in NS['var_names'](gm)
    ev = event(BT.get_graph(gm, 'EventGraph'), 'ResetModel')
    nx = [q.get_owning_node() for q in pin(ev, 'then', True).list_connected_pins()]
    out['gm_reset_first'] = [T(n) for n in nx]
    w = unreal.load_asset(SC2)
    out['w_vars'] = [v for v in ('PlaySec', 'KcalPerMin') if v in NS['var_names'](w)]
    try:
        cdo = unreal.get_default_object(unreal.load_class(None, SC2_CLS))
        out['w_defaults'] = [round(float(cdo.get_editor_property(v)), 3) for v in out['w_vars']]
    except Exception as ex:
        out['w_defaults'] = 'err %s' % ex
    ga = BT.get_graph(w, 'ApplyRecord')
    fl = [n for n in BT.find_nodes(ga, '') if T(n) == 'floor']
    out['w_floor_src'] = [T(s) for f in fl for s in src_nodes(f, 'A')]
    ab = unreal.load_asset(AR)
    ns = owned(BT.get_graph(ab, 'EventGraph'), 'ShowStageClear')
    sj = [n for n in ns if T(n) == 'setjumpcards']
    sok = [n for n in ns if T(n) == 'setjumpcardsok']
    feed = lambda n: sorted(set(T(m) for m in feeders(n))) if n else []
    out['a_jumpcards_feed'] = feed(sj[0] if sj else None)
    out['a_jumpok_feed'] = feed(sok[0] if sok else None)
    ps = [n for n in ns if T(n) == 'setplaysec']
    out['a_playsec'] = len(ps)
    out['a_playsec_next'] = [T(q.get_owning_node()) for q in pin(ps[0], 'then', True).list_connected_pins()] if ps else []
    new = (out['gm_var'] and out['gm_reset_first'] == ['setrunstartsec'] and out['w_vars'] == ['PlaySec', 'KcalPerMin']
           and out['w_defaults'] == [-1.0, KCAL_PER_MIN] and out['w_floor_src'] == ['selectfloat']
           and {'getthrowhits', 'getthrowfails'} <= set(out['a_jumpcards_feed']) and 'getthrowhits' in out['a_jumpok_feed']
           and 'getthrowfails' not in out['a_jumpok_feed'] and out['a_playsec'] == 1 and out['a_playsec_next'] == ['applyrecord'])
    out['state'] = 'new' if new else 'old'
    return out


def step_check():
    RES['check'] = state()
    L('check', json.dumps(RES['check'], ensure_ascii=False))


# ---------------- gm: ResetModel (= main stage StartRun) -> Set RunStartSec (Get Game Time in Seconds) ----------------
def step_gm():
    no_play()
    gm = unreal.load_asset(GM)
    NS['ensure_var'](gm, 'RunStartSec', 'float')
    NS['refresh_types'](gm); _BlueprintCache.invalidate(gm)
    BT.compile_blueprint(gm)
    g = BT.get_graph(gm, 'EventGraph')
    ev = event(g, 'ResetModel')
    tp = pin(ev, 'then', True)
    nx = list(tp.list_connected_pins())
    if nx and T(nx[0].get_owning_node()) == 'setrunstartsec':
        L('gm: RunStartSec already set first in ResetModel')
    else:
        x, y = node_xy(ev)
        sv = NS['set_self'](g, 'RunStartSec', x + 260, y - 260)
        link(game_time(g, x + 40, y - 120), None, sv, 'RunStartSec')
        for q in nx:
            tp.break_single_pin_link(q)
        link(tp, None, sv, 'execute')
        for q in nx:
            link(sv, 'then', q, None)
        L('gm: ResetModel -> Set RunStartSec (Get Game Time in Seconds) ->', [T(q.get_owning_node()) for q in nx])
    finish(gm, GM, ['EventGraph'])


# ---------------- widget: PlaySec / KcalPerMin + ApplyRecord kcal ----------------
def step_widget():
    no_play()
    w = unreal.load_asset(SC2)
    for v in ('PlaySec', 'KcalPerMin'):
        NS['ensure_var'](w, v, 'float', editable=True)
    NS['refresh_types'](w); _BlueprintCache.invalidate(w)
    BT.compile_blueprint(w)
    cdo = unreal.get_default_object(unreal.load_class(None, SC2_CLS))
    cdo.set_editor_property('PlaySec', -1.0)
    cdo.set_editor_property('KcalPerMin', KCAL_PER_MIN)
    ga = BT.get_graph(w, 'ApplyRecord')
    fl = [n for n in BT.find_nodes(ga, '') if T(n) == 'floor']
    if len(fl) != 1:
        raise RuntimeError('ApplyRecord Floor nodes: %d' % len(fl))
    fa = pin(fl[0], 'A')
    old = list(fa.list_connected_pins())
    if old and T(old[0].get_owning_node()) == 'selectfloat':
        L('widget: kcal already picks time / reps')
    else:
        if len(old) != 1:
            raise RuntimeError('Floor A has %d links' % len(old))
        x, y = node_xy(fl[0])
        sel = node(ga, find_any(ga, SEL), x - 40, y + 260)
        fa.break_single_pin_link(old[0])
        link(old[0], None, sel, 'A')                                                     # A = the old rep formula
        mins = NS['opx'](ga, DIV, G(ga, 'PlaySec', x - 900, y + 420), None, x - 650, y + 420, '60.0')
        kc = NS['opx'](ga, MUL, mins, G(ga, 'KcalPerMin', x - 650, y + 560), x - 420, y + 470)
        link(kc, None, sel, 'B')                                                         # B = minutes x kcal per minute
        pick = NS['opx'](ga, LE, G(ga, 'PlaySec', x - 650, y + 680), None, x - 420, y + 680, '0.0')
        link(pick, None, sel, 'bPickA')                                                  # PlaySec <= 0 (not given) -> reps
        link(sel, 'ReturnValue', fa, None)
        L('widget: Floor <- Select Float (A old reps formula, B PlaySec / 60 x KcalPerMin, pick A when PlaySec <= 0)')
    finish(w, SC2, ['ApplyRecord'])


# ---------------- arena: ShowStageClear ----------------
def step_arena():
    no_play()
    ab = unreal.load_asset(AR)
    NS['refresh_types'](ab); _BlueprintCache.invalidate(ab)
    g = BT.get_graph(ab, 'EventGraph')
    ns = owned(g, 'ShowStageClear')
    one = lambda t: [n for n in ns if T(n) == t]
    sj, sok, sf, ap = one('setjumpcards'), one('setjumpcardsok'), one('setformsquat'), one('applyrecord')
    if not (len(sj) == len(sok) == len(sf) == len(ap) == 1):
        raise RuntimeError('ShowStageClear nodes jump %d ok %d formsquat %d apply %d' % (len(sj), len(sok), len(sf), len(ap)))
    sj, sok, sf, ap = sj[0], sok[0], sf[0], ap[0]
    wref = list(pin(sj, 'self').list_connected_pins())[0]                # the clear widget (Set ClearWidget output)
    gfs = src_nodes(sf, 'FormSquat')[0]                                   # Get FormSquat (manager)
    mgr = list(pin(gfs, 'self').list_connected_pins())[0]                 # ManagerRef output
    # jump squat chances / made = main stage cards + boss part throws
    for sn, vn, extra in ((sj, 'JumpCards', ('ThrowHits', 'ThrowFails')), (sok, 'JumpCardsOk', ('ThrowHits',))):
        p = pin(sn, vn)
        src = list(p.list_connected_pins())
        if len(src) != 1:
            raise RuntimeError('%s input has %d links' % (vn, len(src)))
        if T(src[0].get_owning_node()) != 'get' + vn.lower():
            L('arena:', vn, 'already adds the throws')
            continue
        x, y = node_xy(sn)
        cur = src[0]
        p.break_single_pin_link(cur)
        for i, e in enumerate(extra):
            cur = NS['opx'](g, ADD, cur, G(g, e, x - 300 + 240 * i, y + 1300), x - 60 + 240 * i, y + 1200)
        link(cur, None, p, None)
        L('arena:', vn, '<- PlayerRef.' + vn, ' + '.join([''] + list(extra)))
    # play time -> the widget before ApplyRecord
    prev = [q.get_owning_node() for q in pin(ap, 'execute').list_connected_pins()]
    if prev and T(prev[0]) == 'setplaysec':
        L('arena: PlaySec already set before ApplyRecord')
    else:
        x, y = node_xy(ap)
        sp = BT.create_node(g, 'Class|WBPStageClear2|SetPlaySec', NS['IP'](x - 40, y + 300))
        if sp is None:
            raise RuntimeError('Class|WBPStageClear2|SetPlaySec could not be made')
        link(wref, None, sp, 'self')
        rs = BT.create_node(g, 'Class|BPGameManager|GetRunStartSec', NS['IP'](x - 420, y + 620))
        if rs is None:
            raise RuntimeError('Class|BPGameManager|GetRunStartSec could not be made')
        link(mgr, None, rs, 'self')
        d = NS['opx'](g, SUBT, game_time(g, x - 420, y + 480), opin(rs, 'RunStartSec'), x - 180, y + 540)
        link(d, None, sp, 'PlaySec')

        def b(prev_pins):
            for q in prev_pins:
                link(q, None, sp, 'execute')
            return [pin(sp, 'then', True)]
        NS['insert_before'](g, ap, b)
        L('arena: Set PlaySec (Get Game Time in Seconds - ManagerRef.RunStartSec) before ApplyRecord')
    finish(ab, AR, ['EventGraph'])


STEP_FN = {'check': step_check, 'gm': step_gm, 'widget': step_widget, 'arena': step_arena}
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
