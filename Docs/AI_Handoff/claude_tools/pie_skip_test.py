# pie_skip_test.py - Play tests of the Ctrl+Space skip (2026-12-14, HANDOFF 62). Changes nothing (saves: SNT pre / post around it).
# The real Ctrl+Space cannot be pressed from here (CLAUDE.md: no PressKey into the editor): every test calls the SkipKey event the key
# runs (BP_GameManager / BP_HomeManager). build_skip.py 'verify' checks the key node -> SkipKey link.
#   py SNT='pre'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_sound_test.py',encoding='utf-8').read())
#   StartPIE (any map), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_skip_test.py',encoding='utf-8').read(), {'PST': ['flow']})
#   afterwards StopPIE and SNT='post'.
# Scenes (PST = a list, run one after another on fresh maps):
#   'flow'        L_JellyRoom: SkipKey on the title -> opening -> wake scene -> run starts (wind 5, "정말?! ...") -> 1.5 s -> SkipKey
#                 = tutorial end where the player is (stops, "이제 메인 스테이지로 ..." line (TU_14, 12/14), clear screen), a SkipKey on the clear screen does nothing
#   'tut_zone'    run -> squat zone -> 0.5 s (inside the 1.7 s "처음이구나" delay) -> SkipKey: no practice panel later, stays stopped
#   'tut_oblique' squats by OSC (2 practice + 5) -> leap -> oblique practice -> stretch +1 / -1 -> 0.3 s (inside EndObliquePractice's 1 s)
#                 -> SkipKey: nobody starts running again
#   'tut_card'    same, the oblique practice ends -> first card -> 1 s -> SkipKey: no damage, card and 3-2-1 gone
#   'main_warm'   L_MainStage: SkipKey on the start screen = start -> warm-up -> SkipKey = wind 5 + run + X 47500 -> end -> boss intro
#                 -> SkipKey x2 (queued) -> as soon as BossActive: DroneDown, HP 0 -> exit -> stage clear, no attack after the skip
#   'main_card'   natural warm-up (OSC hipcircle x5) -> first card -> 1 s -> SkipKey: card gone at once, X 47500, no damage
#   'main_jump'   running, Stumble (0.6 s) -> SkipKey 0.1 s later waits -> stumble over -> moves within 0.4 s
#   'boss_wind'   boss: wind -> 1 s -> SkipKey (no damage, no wind result lines, input stays off) -> stage clear
#   'boss_shadow' wind won by WindSuccess -> Shadow intro (vent camera) -> 1.2 s -> SkipKey: camera back to Cam_Boss, no more Shadow lines,
#                 no laser
#   'boss_laser'  wind won -> Shadow intro plays -> laser -> red warning -> 0.3 s -> SkipKey: warning / beams off, no shot, no damage
#   'boss_part'   laser x3 -> vent part -> pickup -> throw phase -> 0.5 s -> SkipKey: part / item hidden, no ThrowFail later
#   'boss_stun'   ... throw (OSC jumpsquat) -> stun -> attack turn -> 1 s -> SkipKey: stun mode stays 4, no "또 일어났어", no next attack
#   'nojump'      (12/14, HANDOFF 63) squat zone -> OSC /jelly/jump x2: the bunny and the player stay where they wait
#   'home'        L_Home: SkipKey on the home screen = nothing; training -> 3 s -> SkipKey = 훈련 완료 screen, one record saved
# Every check logs 'CLAUDE| PSK PASS|FAIL <name> <info>', each scene ends with 'CLAUDE| PSK SCENE <name> pass N fail M', the end
# 'CLAUDE| PSK RESULT pass N fail M'. Result: Saved/ClaudeSurvey/skip/pst_<scenes>.json (checks + traces)
import unreal, time, json, os, traceback, socket, struct

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/skip/'
os.makedirs(OUTD, exist_ok=True)
SCENES = globals().get('PST') or ['flow']
if isinstance(SCENES, str):
    SCENES = [SCENES]
GM_CLS = '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'
PL_CLS = '/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'
BU_CLS = '/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C'
BA_CLS = '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C'
HM_CLS = '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C'
R = {'scenes': SCENES, 'checks': [], 'traces': {}, 'marks': {}}
S = {'h': None, 'i': 0, 'plan': [], 'last': time.time(), 'deadline': None, 'scene': None, 'level': None, 'trace': [], 'k': {}, 'ts': 0.0}
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def _L(*a):
    unreal.log('CLAUDE| PSK ' + ' '.join(str(x) for x in a))


def CHK(name, cond, info=''):
    R['checks'].append([S['scene'], name, bool(cond), str(info)[:400]])
    _L('PASS' if cond else 'FAIL', S['scene'], name, str(info)[:300])


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def actor_of(w, cls):
    a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, cls))
    return a[0] if a else None


def gp(o, k, d=None):
    if o is None:
        return d
    try:
        return o.get_editor_property(k)
    except Exception:
        return d


def rnd(v, n=1):
    return round(v, n) if isinstance(v, float) else v


def txt(o, k):
    x = gp(o, k)
    try:
        return str(x.get_text()) if x is not None else None
    except Exception:
        return None


def wvis(o, k):
    x = gp(o, k)
    try:
        return bool(x.is_visible()) if x is not None else None
    except Exception:
        return None


def cvis(c):
    try:
        return bool(c.is_visible())
    except Exception:
        return None


def inv(o):
    try:
        return bool(o) and o.is_in_viewport()
    except Exception:
        return False


def osc_send(addr, val=1):
    pad = lambda b: b + b'\x00' * ((4 - len(b) % 4) % 4)
    SOCK.sendto(pad(addr.encode() + b'\x00') + pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))


def gi_path(w):
    return unreal.GameplayStatics.get_game_instance(w).get_path_name()


def find_widget(w, cls_name):
    best = None
    gi = gi_path(w)
    for i in range(64):
        o = unreal.find_object(None, '%s.%s_C_%d' % (gi, cls_name, i))
        if o is not None and inv(o):
            best = o
    return best


# ---------------- state ----------------
def snap(w):
    gm = actor_of(w, GM_CLS)
    d = {'t': round(time.time() - S['ts'], 2)}
    if gm is not None:
        pl = actor_of(w, PL_CLS); bu = actor_of(w, BU_CLS); ar = actor_of(w, BA_CLS)
        hud = gp(pl, 'SubtitleWidget')
        for k in ('TitleOn', 'OpeningOn', 'WakeOn', 'WaitingStart', 'RunStarted', 'BossActive', 'GameOverShown', 'SkipQueued'):
            d[k] = gp(gm, k)
        d['tutclear'] = inv(gp(gm, 'TutClearWidget'))
        d['clear'] = inv(gp(gm, 'ClearWidget'))
        d['wakew'] = inv(gp(gm, 'WakeWidget'))
        for k in ('WindGauge', 'IsWarmingUp', 'ChallengeActive', 'IsPracticing', 'IsWaiting', 'ObliquePracticing', 'SkipLock', 'TutEndDone',
                  'IsJumping', 'IsStumbling', 'IsDead'):
            d[k] = gp(pl, k)
        d['pspeed'] = rnd(gp(pl, 'RunSpeed'))
        try:
            d['px'] = round(pl.get_actor_location().x, 1)
            d['bx'] = round(bu.get_actor_location().x, 1)
        except Exception:
            d['px'] = d['bx'] = None
        d['bspeed'] = rnd(gp(bu, 'RunSpeed'))
        d['sub'] = txt(hud, 'SubtitleText')
        d['card'] = wvis(hud, 'ActionCard')
        d['count3'] = wvis(hud, 'CountdownImage')
        d['expanel'] = wvis(hud, 'ExercisePanel')
        if ar is not None:
            for k in ('IntroStarted', 'Phase', 'InputOn', 'DroneDown', 'ExitOn', 'WindOn', 'LaserOn', 'PartMode', 'ThrowReady', 'AttackOn',
                      'StunMode', 'ShadowMet', 'LaserShot', 'AttackCount', 'ThrowFails', 'Squatting', 'Picking', 'Throwing'):
                d['a_' + k] = gp(ar, k)
            d['a_hp'] = rnd(gp(ar, 'DroneHP'))
            d['a_warn'] = cvis(gp(ar, 'LaserWarn'))
            d['a_beam'] = cvis(gp(ar, 'LaserBeam')) or cvis(gp(ar, 'LaserBeam2'))
            d['a_part'] = cvis(gp(ar, 'PartMesh'))
            d['a_item'] = None
            it = gp(ar, 'ItemWidget')
            if it is not None:
                try:
                    vv = it.get_visibility()
                    nm = vv.name if hasattr(vv, 'name') else str(vv)
                    d['a_item'] = inv(it) and not any(k in nm.upper() for k in ('COLLAPSED', 'HIDDEN'))
                    d['a_item_vis'] = nm
                except Exception:
                    d['a_item'] = None
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        try:
            vt = pc.get_view_target()
            d['view'] = vt.get_actor_label() if hasattr(vt, 'get_actor_label') else vt.get_name()
        except Exception:
            d['view'] = None
    hm = actor_of(w, HM_CLS)
    if hm is not None:
        for k in ('TrainOn', 'TrainPaused', 'CalibWait', 'SaveVer', 'LastSec'):
            d['h_' + k] = gp(hm, k)
        d['h_done'] = find_widget(w, 'WBP_TrainComplete') is not None
        d['h_hud'] = inv(gp(hm, 'TrainHud'))
    return d


def sample(w, force=False):
    if not force and time.time() - (S['trace'][-1]['_wt'] if S['trace'] else 0) < 0.08:
        return
    d = snap(w)
    d['_wt'] = time.time()
    S['trace'].append(d)


def since(tag):
    t0 = S['k'].get(tag)
    return [d for d in S['trace'] if t0 is not None and d['_wt'] >= t0]


def last():
    return S['trace'][-1] if S['trace'] else {}


def subs_after(tag, new_only=False):
    # subtitles seen from the skip on; new_only: leave out the one already on screen when the skip came
    out = []
    tr = since(tag)
    first = tr[0].get('sub') if tr else None
    for d in tr:
        s = d.get('sub')
        if s and (not out or out[-1] != s):
            out.append(s)
    if new_only and out and out[0] == first:
        out = out[1:]
    return out


# ---------------- steps (fn(w) -> True when done) ----------------
def open_map(name, opts=''):
    def f(w):
        S['level'] = name
        gm = actor_of(w, GM_CLS) or actor_of(w, HM_CLS)
        if gm is not None:
            gm.set_editor_property('tags', list(gm.get_editor_property('tags')) + ['PSK_OLD'])
        unreal.GameplayStatics.open_level(w, name, True, opts)
        _L('open', name, opts)
        return True
    f.__name__ = 'open ' + name
    return f


def wait_map(w):
    if unreal.GameplayStatics.get_current_level_name(w) != S['level']:
        return False
    a = actor_of(w, GM_CLS) or actor_of(w, HM_CLS)
    if a is None or 'PSK_OLD' in [str(t) for t in a.get_editor_property('tags')]:
        return False
    if actor_of(w, GM_CLS) is not None and gp(actor_of(w, PL_CLS), 'SubtitleWidget') is None:
        return False
    if actor_of(w, HM_CLS) is not None and gp(actor_of(w, HM_CLS), 'HomeWidget') is None:
        return False
    S['trace'] = []; S['ts'] = time.time()
    _L('map ready', S['level'])
    return True


def stop_rt(w):
    gi = gi_path(w)
    rt = [o for o in (unreal.find_object(None, gi + '.FittoryRuntimeSubsystem_%d' % i) for i in range(4)) if o]
    if rt:
        rt[0].stop_runtime()
    return True


def mark(tag):
    def f(w):
        S['k'][tag] = time.time()
        return True
    f.__name__ = 'mark ' + tag
    return f


def skip(tag):
    def f(w):
        mgr = actor_of(w, GM_CLS) or actor_of(w, HM_CLS)
        sample(w, True)
        S['k'][tag] = time.time()
        try:
            mgr.call_method('SkipKey')
        except Exception as ex:
            CHK('SkipKey exists on ' + mgr.get_class().get_name(), False, ex)
            S['abort'] = True
            return True
        _L('SkipKey', tag)
        return True
    f.__name__ = 'skip ' + tag
    return f


def until(label, cond):
    def f(w):
        try:
            ok = bool(cond(last()))
        except Exception:
            ok = False
        if ok:
            S['k'][label] = time.time()
            _L('reached', label, round(time.time() - S['ts'], 1))
        return ok
    f.__name__ = 'until ' + label
    return f


def osc(method, val=1):
    def f(w):
        osc_send('/jelly/' + method, val)
        return True
    f.__name__ = 'osc ' + method
    return f


def setp(cls, k, v):
    def f(w):
        actor_of(w, cls).set_editor_property(k, v)
        return True
    f.__name__ = 'set %s %s' % (k, v)
    return f


def acall(name):
    def f(w):
        actor_of(w, BA_CLS).call_method(name)
        _L('arena', name)
        return True
    f.__name__ = 'arena ' + name
    return f


def pcall(name):
    def f(w):
        actor_of(w, PL_CLS).call_method(name)
        _L('player', name)
        return True
    f.__name__ = 'player ' + name
    return f


def click(cls_name, btn):
    def f(w):
        wd = find_widget(w, cls_name)
        if wd is None:
            return False
        wd.get_editor_property(btn).on_clicked.broadcast()
        _L('click', cls_name, btn)
        return True
    f.__name__ = 'click %s %s' % (cls_name, btn)
    return f


def check(fn):
    def f(w):
        try:
            fn(S['trace'])
        except Exception:
            CHK('check ran', False, traceback.format_exc().replace('\n', ' / ')[-500:])
        return True
    f.__name__ = 'check ' + fn.__name__
    return f


def W(t):
    # wait t seconds (the next step's delay)
    return (t, lambda w: True, None)


def S_(fn, delay=0.0, timeout=None):
    return (delay, fn, timeout)


# ---------------- common check pieces ----------------
def first_after(tag, key, dt=None):
    tr = since(tag)
    if dt is not None:
        tr = [d for d in tr if d['_wt'] - S['k'][tag] >= dt]
    return tr[0].get(key) if tr else None


def window(tag, a, b):
    t0 = S['k'].get(tag, 0)
    return [d for d in S['trace'] if a <= d['_wt'] - t0 <= b]


def no_damage(tag):
    tr = since(tag)
    g = [d.get('WindGauge') for d in tr if d.get('WindGauge') is not None]
    CHK('no wind gauge loss after the skip', bool(g) and min(g) >= g[0], g[:1] + g[-1:])


def stays_still(tag, a, b, tol=40):
    tr = window(tag, a, b)
    xs = [d.get('px') for d in tr if d.get('px') is not None]
    bx = [d.get('bx') for d in tr if d.get('bx') is not None]
    CHK('player and bunny stay where they stopped (%.1f-%.1f s)' % (a, b), len(xs) > 3 and max(xs) - min(xs) < tol and max(bx) - min(bx) < tol,
        (xs[:1] + xs[-1:], bx[:1] + bx[-1:]))


def tut_end_checks(tag):
    tr = since(tag)
    d03 = window(tag, 0.2, 0.6)
    CHK('tutorial skip: run stops, TutEndDone', bool(d03) and d03[-1].get('RunStarted') is False and d03[-1].get('TutEndDone') is True,
        d03[-1] if d03 else None)
    CHK('tutorial skip: card, 3-2-1, exercise panel hidden', bool(d03) and not d03[-1].get('card') and not d03[-1].get('count3')
        and not d03[-1].get('expanel'), d03[-1] if d03 else None)
    CHK('tutorial skip: flags off', bool(d03) and not any(d03[-1].get(k) for k in ('ChallengeActive', 'IsPracticing', 'IsWaiting', 'ObliquePracticing')),
        d03[-1] if d03 else None)
    CHK('tutorial skip: "이제 메인 스테이지로" line', any('메인 스테이지로' in (s or '') for s in subs_after(tag)), subs_after(tag)[:6])   # TU_14 (12/14)
    CHK('tutorial skip: clear screen within 6 s', any(d.get('tutclear') for d in window(tag, 3.5, 6.5)), None)
    stays_still(tag, 1.0, 9.0)
    no_damage(tag)
    late = [s for s in subs_after(tag, True) if any(x in s for x in ('처음이구나', '진짜로 해 보자', '한 번 더', '실전'))]
    CHK('tutorial skip: no practice lines afterwards', not late, late)


def boss_skip_checks(tag, want_clear=True):
    d = window(tag, 0.0, 0.5)
    CHK('boss skip: DroneDown within 0.5 s, HP 0, input off', any(x.get('a_DroneDown') and x.get('a_hp') == 0.0 and x.get('a_InputOn') is False for x in d),
        d[-1] if d else None)
    tr = since(tag)
    tr2 = [x for x in tr if x['_wt'] - S['k'][tag] > 0.6]
    CHK('boss skip: wind / laser / part / attack stay off', bool(tr2) and not any(x.get('a_WindOn') or x.get('a_LaserOn') or x.get('a_warn')
        or x.get('a_beam') or x.get('a_ThrowReady') or x.get('a_AttackOn') for x in tr2),
        [k for k in ('a_WindOn', 'a_LaserOn', 'a_warn', 'a_beam', 'a_ThrowReady', 'a_AttackOn') if any(x.get(k) for x in tr2)])
    CHK('boss skip: input never comes back', not any(x.get('a_InputOn') for x in tr2), None)
    CHK('boss skip: stun mode not overwritten (4 after the skip)', all(x.get('a_StunMode') == 4 for x in tr2[5:]),
        sorted(set(x.get('a_StunMode') for x in tr2)))
    bad = [s for s in subs_after(tag, True) if any(k in s for k in ('바람 모드', '출력 상승', '출력 과부하', '버텼다', '날아간다', '피했다', '재부팅',
                                                             '또 일어났어', '부품을 줍자', '던지자', '그 드론', '기다려', '또 간다', '받아'))]
    CHK('boss skip: no attack / shadow lines after the skip', not bad, bad)
    no_damage(tag)
    CHK('boss skip: exit sequence starts', any(x.get('a_ExitOn') for x in tr), None)
    if want_clear:
        CHK('boss skip: stage clear screen', any(x.get('clear') for x in tr), None)


# ---------------- scenes ----------------
def start_jelly():
    return [S_(open_map('L_JellyRoom')), S_(wait_map, 0, 40), S_(stop_rt, 0.3)]


def to_run():
    # title -> opening -> wake scene -> run, all by SkipKey
    return start_jelly() + [S_(skip('title'), 1.0), S_(until('opening', lambda d: d.get('OpeningOn')), 0, 3),
                            S_(skip('opening'), 1.0), S_(until('wake', lambda d: d.get('WakeOn') and d.get('wakew')), 0, 5),
                            S_(skip('wake'), 2.5), S_(until('run', lambda d: d.get('RunStarted')), 0, 8)]


def ck_flow(tr):
    CHK('title -> opening by SkipKey', S['k'].get('opening') is not None, None)
    CHK('opening -> wake scene by SkipKey', S['k'].get('wake') is not None, None)
    d = window('wake', 0.0, 1.2)
    CHK('wake skip: scene closes within 1.2 s', any(x.get('WakeOn') is False and not x.get('wakew') for x in d), [(x.get('WakeOn'), x.get('wakew')) for x in d][-3:])
    CHK('wake skip: "정말?! ...좋아, 해 보자!"', any('정말' in s for s in subs_after('wake')), subs_after('wake')[:5])
    r = [x for x in since('run')][:3]
    CHK('wake skip: run starts within 5 s with wind 5', bool(r) and S['k']['run'] - S['k']['wake'] < 5.0 and r[0].get('WindGauge') == 5,
        (round(S['k']['run'] - S['k']['wake'], 2), r[0].get('WindGauge') if r else None))
    tut_end_checks('tut')
    CHK('SkipKey on the clear screen: still the clear screen', last().get('tutclear') and not last().get('RunStarted'), None)


def ck_zone(tr):
    tut_end_checks('tut')
    late = window('tut', 1.5, 8.0)
    CHK('zone skip: no practice panel after the 1.7 s line delay', not any(x.get('expanel') or x.get('IsPracticing') for x in late), None)


def ck_oblique(tr):
    tut_end_checks('tut')
    CHK('oblique skip: bunny does not start running', all((x.get('bspeed') or 0) == 0 for x in window('tut', 0.5, 6.0)),
        sorted(set(x.get('bspeed') for x in window('tut', 0.5, 6.0))))


def ck_card(tr):
    d0 = window('tut', -0.3, 0.0)
    CHK('card was up before the skip', any(x.get('ChallengeActive') for x in d0), None)
    tut_end_checks('tut')


def squats(n, gap=1.1):
    out = []
    for i in range(n):
        out += [S_(osc('squatdown'), gap * 0.5), S_(osc('squatup'), gap * 0.5)]
    return out


def to_oblique():
    return to_run() + [S_(until('zone', lambda d: d.get('IsWaiting')), 0, 12), S_(until('practice', lambda d: d.get('IsPracticing')), 0, 5)] + \
        squats(2) + [S_(until('real', lambda d: not d.get('IsPracticing')), 0, 6), W(1.5)] + squats(5) + \
        [S_(until('leap', lambda d: not d.get('IsWaiting')), 0, 8), S_(until('oblique', lambda d: d.get('ObliquePracticing')), 0, 20)]


def start_main():
    return [S_(open_map('L_MainStage')), S_(wait_map, 0, 60), S_(stop_rt, 0.3), S_(skip('start'), 1.0),
            S_(until('begun', lambda d: d.get('WaitingStart') is False), 0, 3), S_(until('warm', lambda d: d.get('IsWarmingUp')), 0, 8)]


def natural_run():
    return start_main() + [S_(osc('hipcircle'), 1.0), S_(osc('hipcircle'), 1.0), S_(osc('hipcircle'), 1.0), S_(osc('hipcircle'), 1.0),
                           S_(osc('hipcircle'), 1.0), S_(until('run', lambda d: d.get('RunStarted')), 0, 8)]


def to_boss():
    return start_main() + [S_(skip('warm'), 0.5), S_(until('tp', lambda d: (d.get('px') or 0) >= 47400), 0, 6),
                           S_(until('boss', lambda d: d.get('BossActive')), 0, 40)]


def ck_main_warm(tr):
    CHK('start screen -> start by SkipKey', S['k'].get('begun') is not None, None)
    d = window('warm', 0.0, 2.5)
    CHK('warm-up skip: wind 5 and running within 2.5 s', any(x.get('WindGauge') == 5 and x.get('RunStarted') for x in d), d[-1] if d else None)
    CHK('warm-up skip: X 47500 within 3.5 s', S['k'].get('tp') is not None and S['k']['tp'] - S['k']['warm'] < 3.5,
        round(S['k'].get('tp', 0) - S['k']['warm'], 2))
    CHK('intro skip is queued', any(x.get('SkipQueued') for x in window('intro2', 0.0, 1.0)), None)
    CHK('queued skip runs within 0.5 s of BossActive', S['k'].get('down') is not None and S['k']['down'] - S['k']['boss'] < 0.5,
        round(S['k'].get('down', 99) - S['k'].get('boss', 0), 2))
    S['k']['bossskip'] = S['k'].get('boss')
    boss_skip_checks('bossskip')


def ck_main_card(tr):
    d0 = window('card', -0.3, 0.0)
    CHK('card was up before the skip', any(x.get('ChallengeActive') for x in d0), None)
    d = window('card', 0.0, 0.4)
    CHK('card skip: card and timer gone at once', any(not x.get('card') and not x.get('ChallengeActive') for x in d), d[-1] if d else None)
    CHK('card skip: X 47500 within 2 s', S['k'].get('tp') is not None and S['k']['tp'] - S['k']['card'] < 2.0, round(S['k'].get('tp', 99) - S['k']['card'], 2))
    no_damage('card')


def ck_main_jump(tr):
    d = window('jump', 0.05, 0.4)
    CHK('stumbling: the skip waits (no teleport, SkipLock on)', bool(d) and all((x.get('px') or 0) < 40000 and x.get('IsStumbling') for x in d)
        and d[-1].get('SkipLock'), d[-1] if d else None)
    CHK('stumble over: teleport within 0.4 s', S['k'].get('tp') is not None and S['k']['tp'] - S['k']['land'] < 0.4,
        round(S['k'].get('tp', 99) - S['k'].get('land', 0), 2))
    CHK('SkipLock off after the teleport', last().get('SkipLock') is False, None)


def ck_boss_wind(tr):
    CHK('wind was on before the skip', any(x.get('a_WindOn') for x in window('bossskip', -0.3, 0.0)), None)
    boss_skip_checks('bossskip')


def ck_boss_shadow(tr):
    CHK('vent camera before the skip', any(x.get('view') and 'Cam_Boss' not in x['view'] for x in window('bossskip', -0.3, 0.0)),
        [x.get('view') for x in window('bossskip', -0.3, 0.0)])
    v = [x.get('view') for x in window('bossskip', 0.1, 0.6)]
    CHK('shadow skip: camera back to Cam_Boss', any(x and 'Cam_Boss' in x for x in v), v)
    boss_skip_checks('bossskip')


def ck_boss_laser(tr):
    CHK('warning was up before the skip', any(x.get('a_warn') for x in window('bossskip', -0.3, 0.0)), None)
    shots = [x.get('a_LaserShot') for x in since('bossskip')]
    CHK('laser skip: no more shots', bool(shots) and max(shots) == shots[0], (shots[:1], shots[-1:]))
    boss_skip_checks('bossskip')


def ck_boss_part(tr):
    CHK('throw phase before the skip', any(x.get('a_ThrowReady') for x in window('bossskip', -0.3, 0.0)), None)
    d = window('bossskip', 0.2, 12.0)
    CHK('part skip: part and item hidden', bool(d) and not any(x.get('a_part') or x.get('a_item') for x in d), None)
    f = [x.get('a_ThrowFails') for x in since('bossskip')]
    CHK('part skip: no ThrowFail later', bool(f) and max(f) == f[0], (f[:1], f[-1:]))
    boss_skip_checks('bossskip')


def ck_boss_stun(tr):
    CHK('attack turn before the skip', any(x.get('a_AttackOn') for x in window('bossskip', -0.3, 0.0)), None)
    boss_skip_checks('bossskip')


def ck_nojump(tr):
    d = window('jumps', 0.3, 3.5)
    bx = [x.get('bx') for x in d if x.get('bx') is not None]
    px = [x.get('px') for x in d if x.get('px') is not None]
    CHK('OSC jump in the squat zone: bunny and player stay put', len(bx) > 3 and max(bx) - min(bx) < 5 and max(px) - min(px) < 5,
        (bx[:1] + bx[-1:], px[:1] + px[-1:]))
    CHK('still waiting in the squat zone', bool(d) and d[-1].get('IsWaiting') is True, d[-1].get('IsWaiting') if d else None)


def ck_home(tr):
    d = window('homeskip', 0.0, 1.5)
    CHK('home screen: SkipKey does nothing', bool(d) and not any(x.get('h_done') or x.get('h_TrainOn') for x in d), d[-1] if d else None)
    d = window('trainskip', 0.0, 2.0)
    CHK('training skip: 훈련 완료 screen within 2 s, training off, HUD gone', any(x.get('h_done') and x.get('h_TrainOn') is False
        and not x.get('h_hud') for x in d), d[-1] if d else None)
    sv = [x.get('h_SaveVer') for x in since('trainskip')]
    b0 = window('trainskip', -0.3, 0.0)
    CHK('training skip: one record saved (SaveVer +1)', bool(sv) and bool(b0) and max(sv) == (b0[-1].get('h_SaveVer') or 0) + 1,
        (b0[-1].get('h_SaveVer') if b0 else None, max(sv) if sv else None))


PLANS = {
    'flow': to_run() + [S_(skip('tut'), 1.5), W(9.5), S_(skip('again'), 0), W(1.5), S_(check(ck_flow))],
    'tut_zone': to_run() + [S_(until('zone', lambda d: d.get('IsWaiting')), 0, 12), S_(skip('tut'), 0.5), W(9.5), S_(check(ck_zone))],
    'tut_oblique': to_oblique() + [S_(osc('stretch', 1), 1.5), S_(osc('stretch', -1), 1.2), S_(skip('tut'), 0.3), W(9.5), S_(check(ck_oblique))],
    'tut_card': to_oblique() + [S_(osc('stretch', 1), 1.5), S_(osc('stretch', -1), 1.2), S_(until('card', lambda d: d.get('ChallengeActive')), 0, 15),
                                S_(skip('tut'), 1.0), W(9.5), S_(check(ck_card))],
    'main_warm': to_boss()[:-1] + [S_(until('intro', lambda d: d.get('a_IntroStarted')), 0, 15), S_(skip('intro1'), 2.0), S_(skip('intro2'), 0.3),
                                   S_(until('boss', lambda d: d.get('BossActive')), 0, 30), S_(until('down', lambda d: d.get('a_DroneDown')), 0, 3),
                                   S_(until('exit', lambda d: d.get('a_ExitOn')), 0, 25), S_(until('clear', lambda d: d.get('clear')), 0, 40), W(1.0),
                                   S_(check(ck_main_warm))],
    'main_card': natural_run() + [S_(until('cardup', lambda d: d.get('ChallengeActive')), 0, 30), S_(skip('card'), 1.0),
                                  S_(until('tp', lambda d: (d.get('px') or 0) >= 47400), 0, 4), W(4.0), S_(check(ck_main_card))],
    'main_jump': natural_run() + [S_(pcall('Stumble'), 1.0), S_(skip('jump'), 0.1), S_(until('land', lambda d: d.get('IsStumbling') is False), 0, 3),
                                  S_(until('tp', lambda d: (d.get('px') or 0) >= 47400), 0, 3), W(0.5), S_(check(ck_main_jump))],
    'boss_wind': to_boss() + [S_(until('wind', lambda d: d.get('a_WindOn')), 0, 8), S_(skip('bossskip'), 1.0),
                              S_(until('clear', lambda d: d.get('clear')), 0, 45), W(1.0), S_(check(ck_boss_wind))],
    'boss_shadow': to_boss() + [S_(until('wind', lambda d: d.get('a_WindOn')), 0, 8), S_(acall('WindSuccess'), 0.5),
                                S_(until('shadow', lambda d: d.get('a_ShadowMet')), 0, 8), S_(skip('bossskip'), 1.2),
                                S_(until('clear', lambda d: d.get('clear')), 0, 45), W(1.0), S_(check(ck_boss_shadow))],
    'boss_laser': to_boss() + [S_(until('wind', lambda d: d.get('a_WindOn')), 0, 8), S_(acall('WindSuccess'), 0.5), S_(until('laser', lambda d: d.get('a_LaserOn')), 0, 25),
                               S_(until('warn', lambda d: d.get('a_warn')), 0, 8), S_(skip('bossskip'), 0.3),
                               S_(until('clear', lambda d: d.get('clear')), 0, 45), W(1.0), S_(check(ck_boss_laser))],
    'boss_part': to_boss() + [S_(until('wind', lambda d: d.get('a_WindOn')), 0, 8), S_(acall('WindSuccess'), 0.5), S_(until('laser', lambda d: d.get('a_LaserOn')), 0, 25),
                              S_(until('throwready', lambda d: d.get('a_ThrowReady')), 0, 40), S_(skip('bossskip'), 0.5),
                              S_(until('clear', lambda d: d.get('clear')), 0, 45), W(1.0), S_(check(ck_boss_part))],
    'boss_stun': to_boss() + [S_(until('wind', lambda d: d.get('a_WindOn')), 0, 8), S_(acall('WindSuccess'), 0.5), S_(until('laser', lambda d: d.get('a_LaserOn')), 0, 25),
                              S_(until('throwready', lambda d: d.get('a_ThrowReady')), 0, 40), S_(osc('jumpsquat'), 0.8),
                              S_(until('attack', lambda d: d.get('a_AttackOn')), 0, 12), S_(skip('bossskip'), 1.0),
                              S_(until('clear', lambda d: d.get('clear')), 0, 45), W(1.0), S_(check(ck_boss_stun))],
    'nojump': to_run() + [S_(until('zone', lambda d: d.get('IsWaiting')), 0, 12), W(2.5), S_(mark('jumps'), 0), S_(osc('jump'), 0),
                          S_(osc('jump'), 0.8), W(3.5), S_(check(ck_nojump))],
    'home': [S_(open_map('L_Home')), S_(wait_map, 0, 40), S_(stop_rt, 0.3), S_(skip('homeskip'), 1.5), W(1.6),
             S_(click('WBP_Home', 'Btn_TabTraining'), 0.2, 5), S_(click('WBP_Home', 'Btn_TrainPlay'), 0.6, 5),
             S_(click('WBP_TrainingSetup', 'Btn_StartTraining'), 0.8, 5), S_(until('train', lambda d: d.get('h_TrainOn')), 0, 8),
             S_(skip('trainskip'), 3.0), W(2.5), S_(check(ck_home))],
}


def build_plan():
    pl = []
    for sc in SCENES:
        pl.append((0.0, ('scene', sc), None))
        pl += PLANS[sc]
        pl.append((0.0, ('end', sc), None))
    return pl


def scene_end(sc):
    cs = [c for c in R['checks'] if c[0] == sc]
    npass = sum(1 for c in cs if c[2])
    R['traces'][sc] = [{k: v for k, v in d.items() if k != '_wt'} for d in S['trace']][::2][:900]
    R['marks'][sc] = {k: round(v - S['ts'], 2) for k, v in S['k'].items()}
    _L('SCENE', sc, 'pass', npass, 'fail', len(cs) - npass)


def save():
    npass = sum(1 for c in R['checks'] if c[2]); nfail = len(R['checks']) - npass
    R['result'] = {'pass': npass, 'fail': nfail}
    open(OUTD + 'pst_%s.json' % '_'.join(SCENES)[:60], 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1, default=str))
    return npass, nfail


def stop(msg):
    S['i'] = 10 ** 6
    npass, nfail = save()
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    _L('RESULT', 'pass', npass, 'fail', nfail, '|', msg)


def _tick(dt):
    try:
        plan = S['plan']
        if S['i'] >= len(plan):
            if S['i'] < 10 ** 6:
                stop('done')
            return
        w = world()
        if w is None:
            stop('no game world'); return
        if S['scene'] is not None and S['ts']:
            sample(w)
        at, fn, tmo = plan[S['i']]
        if isinstance(fn, tuple):
            kind, sc = fn
            if kind == 'scene':
                S['scene'] = sc; S['k'] = {}; S['trace'] = []; S['ts'] = 0.0; S['abort'] = False
                _L('scene', sc)
            else:
                scene_end(sc)
            S['i'] += 1; S['last'] = time.time()
            return
        if S.get('abort'):
            while S['i'] < len(plan) and not (isinstance(plan[S['i']][1], tuple) and plan[S['i']][1][0] == 'end'):
                S['i'] += 1
            return
        if time.time() - S['last'] < at:
            return
        if tmo and S['deadline'] is None:
            S['deadline'] = time.time() + tmo
        done = fn(w)
        if not done:
            if S['deadline'] and time.time() > S['deadline']:
                CHK('step %d (%s) finished in time' % (S['i'], getattr(fn, '__name__', '?')), False, last())
                S['abort'] = True; S['deadline'] = None
            return
        S['deadline'] = None
        S['i'] += 1
        S['last'] = time.time()
    except Exception:
        CHK('no script error', False, traceback.format_exc().replace('\n', ' / ')[-700:])
        S['abort'] = True


S['plan'] = build_plan()
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', SCENES)
