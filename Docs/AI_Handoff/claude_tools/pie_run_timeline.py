# pie_run_timeline.py - Play: the main run's timeline (subtitle lines, cards, speed, X) for placing things between cards (12/09)
# L_MainStage, StartPIE, then  py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_run_timeline.py',encoding='utf-8').read())
# Answers every card right (fake OSC like pie_mainstage_driver.py), samples every frame:
#   card fire / end (action, X, speed, success), subtitle text changes (speaker, line, X, speed, shown seconds = SubHideAt - now),
#   step marks (BP_GameManager SpeedStep when it exists) and RunSpeed every 0.5 s. Stops 2 s after the run ends (RunStarted false)
#   or after 260 s. Result Saved/ClaudeSurvey/speed/timeline.json, log 'CLAUDE| RTL'.
# CHECK (default True, plan Docs/AI_Handoff/plans/2026-12-09-speed-steps-plan.md Task 1): the speed steps (HANDOFF 48)
#   step_x_<i>     X when SpeedStep becomes i  - SpeedStepX[i-1] in 0 .. +150
#   step_line_<i>  within 0.3 s after step i: a bunny subtitle == SpeedStepLines[i-1]
#   speed_0 / step_speed_<i>  RunSpeed 300 +-3 (run 2..6 s) / SpeedStepSpeed[i] +-3 at the first not-jumping frame 1.5 s after step i
#   step_fov_<i>   CamBaseFOV == SpeedStepFOV[i] +-0.3 at 2.0 s after step i
#   burst_<i>      SpeedLinesNow > 0.8 at 1.0 s and < 0.05 at 3.0 s after step i;  quiet: < 0.05 from step+3 s to the next step (and before step 1)
#   rate_0 / rate_<i>  bunny mesh play rate 1.0 before step 1 / 1 + 0.1 i +-0.02 at the first bunny-not-jumping sample >= 2.5 s after step i
#   cards          all 20 cards succeeded;  run_end  SpeedLinesNow < 0.05 two seconds after the run ends
#   JUMP=True (plan Review Focus 1): 3 s into the run the player and the bunny are moved +X to X 40000 (a big frame skip) ->
#   jump_one: the step events are exactly [3];  jump_line: exactly one speed-up subtitle. Other checks are skipped. Stops 6 s later.
import unreal, traceback, time, socket, struct, json, os
try:
    CHECK
except NameError:
    CHECK = True
try:
    JUMP
except NameError:
    JUMP = False
OUTP = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/speed/timeline.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| RTL ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'was_active': False,
     'queue': [], 'ev': [], 'last_line': None, 'next_sample': 0.0, 'end_t': None, 'done': False, 'step': None, 'fr': [], 'cfg': None}
def _save(msg, checks=None):
    os.makedirs(os.path.dirname(OUTP), exist_ok=True)
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'checks': checks, 'cfg': S['cfg'], 'events': S['ev']}, f, ensure_ascii=False, indent=0)
def _first(after, pred):
    for f in S['fr']:
        if f['t'] >= after and pred(f):
            return f
    return None
def _checks():
    C = {}
    def put(name, ok, val):
        C[name] = ['PASS' if ok else 'FAIL', val]; _L('check', name, 'PASS' if ok else 'FAIL', val)
    cfg = S['cfg']
    if not cfg:
        put('setup', False, 'no SpeedStepX / SpeedStep on BP_GameManager'); return C
    if JUMP:
        steps = [e['step'] for e in S['ev'] if e['k'] == 'step' and e['step']]
        put('jump_one', steps == [3], steps)
        sl = [e['line'] for e in S['ev'] if e['k'] == 'line' and e['line'] in [l.replace('\n', ' ') for l in cfg['lines']]]
        put('jump_line', len(sl) == 1, sl)
        return C
    X, SP, FOV, LN = cfg['x'], cfg['spd'], cfg['fov'], cfg['lines']
    steps = [e for e in S['ev'] if e['k'] == 'step' and e['step']]
    lines = [e for e in S['ev'] if e['k'] == 'line']
    f0 = [f for f in S['fr'] if 2.0 <= f['t'] <= 6.0 and not f['pj']]
    put('speed_0', bool(f0) and all(abs(f['spd'] - SP[0]) <= 3 for f in f0), sorted(set(round(f['spd']) for f in f0))[:6])
    pre = [f for f in S['fr'] if (not steps or f['t'] < steps[0]['t']) and not f['bj'] and f['rate'] is not None and f['t'] > 1.0]
    put('rate_0', bool(pre) and all(abs(f['rate'] - 1.0) <= 0.02 for f in pre), sorted(set(f['rate'] for f in pre))[:6])
    put('quiet_pre', all(f['lines'] < 0.05 for f in S['fr'] if (not steps or f['t'] < steps[0]['t'])), max([f['lines'] for f in S['fr'] if (not steps or f['t'] < steps[0]['t'])] or [0]))
    for i in (1, 2, 3):
        st = [e for e in steps if e['step'] == i]
        if not st:
            put('step_x_%d' % i, False, 'never'); continue
        e = st[0]; t = e['t']
        put('step_x_%d' % i, 0 <= e['x'] - X[i - 1] <= 150, e['x'] - X[i - 1])
        ln = [l for l in lines if t - 0.05 <= l['t'] <= t + 0.3 and l['who'] == '버니']
        put('step_line_%d' % i, any(l['line'] == LN[i - 1].replace('\n', ' ') for l in ln), [l['line'] for l in ln])
        f = _first(t + 1.5, lambda f: not f['pj'])
        put('step_speed_%d' % i, f is not None and abs(f['spd'] - SP[i]) <= 3, f and f['spd'])
        f = _first(t + 2.0, lambda f: True)
        put('step_fov_%d' % i, f is not None and abs(f['fov'] - FOV[i]) <= 0.3, f and f['fov'])
        f1 = _first(t + 1.0, lambda f: True); f3 = _first(t + 3.0, lambda f: True)
        put('burst_%d' % i, f1 is not None and f1['lines'] > 0.8 and f3 is not None and f3['lines'] < 0.05, [f1 and f1['lines'], f3 and f3['lines']])
        nxt = [s2['t'] for s2 in steps if s2['step'] == i + 1]
        end = nxt[0] if nxt else (S['run_end_t'] if S.get('run_end_t') else 1e9)
        q = [f['lines'] for f in S['fr'] if t + 3.0 <= f['t'] < end]
        put('quiet_%d' % i, all(v < 0.05 for v in q), max(q or [0]))
        f = _first(t + 2.5, lambda f: (not f['bj']) and f['rate'] is not None)
        put('rate_%d' % i, f is not None and abs(f['rate'] - (1.0 + 0.1 * i)) <= 0.02, f and f['rate'])
    put('step_events', len(steps) == 3 and [e['step'] for e in steps] == [1, 2, 3], [e['step'] for e in steps])
    cards = [e for e in S['ev'] if e['k'] == 'card_end']
    put('cards', len(cards) == 20 and all(e['ok'] for e in cards), '%d / %d ok' % (sum(1 for e in cards if e['ok']), len(cards)))
    if S.get('run_end_t') is not None:
        f = _first(S['run_end_t'] + 2.0, lambda f: True)
        put('run_end', f is not None and f['lines'] < 0.05, f and f['lines'])
    return C
def _stop(msg):
    S['done'] = True
    C = None
    if CHECK and msg == 'done':
        try:
            C = _checks()
        except Exception:
            _L('check ERR', traceback.format_exc().replace('\n', ' / '))
    _save(msg, C)
    np_ = sum(1 for v in (C or {}).values() if v[0] == 'PASS'); nf = sum(1 for v in (C or {}).values() if v[0] == 'FAIL')
    _L('stop:', msg, 'events', len(S['ev']), 'pass', np_, 'fail', nf)
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('no game world'); return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        if p is None or gm is None:
            return
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage'); S['begun'] = True; _L('Begin'); return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now; S['next_hip'] = now + 2.5
                if S['hips'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 0.8
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now; _L('run started')
                try:
                    S['cfg'] = {'x': list(gm.get_editor_property('SpeedStepX')), 'spd': list(gm.get_editor_property('SpeedStepSpeed')),
                                'fov': list(gm.get_editor_property('SpeedStepFOV')), 'lines': [str(v) for v in gm.get_editor_property('SpeedStepLines')]}
                    _L('cfg', S['cfg'])
                except Exception as ex:
                    _L('no speed step vars', str(ex)[:80])
            if now - S['t0'] > 40 and S['run_t'] is None:
                _stop('run did not start')
            return
        t = round(now - S['run_t'], 2)
        if JUMP and t >= 3.0 and not S.get('jumped'):
            S['jumped'] = True
            bj = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
            dx = 40000.0 - p.get_actor_location().x
            for a in (p, bj):
                l = a.get_actor_location(); a.set_actor_location(unreal.Vector(l.x + dx, l.y, l.z), False, True)
            _L('jumped +', round(dx))
        if JUMP and S.get('jumped') and t >= 9.0:
            _stop('done'); return
        x = round(p.get_actor_location().x, 0)
        spd = round(p.get_editor_property('RunSpeed'), 0)
        active = p.get_editor_property('ChallengeActive')
        act = str(p.get_editor_property('ChallengeAction'))
        if active and not S['was_active']:
            S['ev'].append({'k': 'card', 't': t, 'x': x, 'spd': spd, 'act': act})
            if act == 'squat':
                S['queue'] += [(now + 1.0, '/jelly/squatdown', 1), (now + 1.3, '/jelly/squatup', 1)]
            elif act.startswith('stretch'):
                S['queue'] += [(now + 1.0, '/jelly/stretch', 1 if act == 'stretch_right' else -1)]
            elif act.startswith('jumpsquat'):
                S['queue'] += [(now + 1.0, '/jelly/squatdown', 1), (now + 1.3, '/jelly/squatup', 1), (now + 1.45, '/jelly/jumpsquat', 1)]
        if (not active) and S['was_active']:
            S['ev'].append({'k': 'card_end', 't': t, 'x': x, 'spd': spd, 'ok': bool(p.get_editor_property('ChallengeSuccess'))})
        S['was_active'] = active
        for item in list(S['queue']):
            if now >= item[0]:
                S['queue'].remove(item); osc(item[1], item[2])
        sub = p.get_editor_property('SubtitleWidget')
        if sub is not None:
            line = str(sub.get_editor_property('SubtitleText').get_text())
            spk = str(sub.get_editor_property('SpeakerText').get_text())
            hide = sub.get_editor_property('SubHideAt') - unreal.GameplayStatics.get_time_seconds(w)
            key = (spk, line, round(sub.get_editor_property('SubHideAt'), 2))
            if key != S['last_line'] and hide > 0:
                S['last_line'] = key
                S['ev'].append({'k': 'line', 't': t, 'x': x, 'spd': spd, 'who': spk, 'line': line.replace('\n', ' '), 'dur': round(hide, 2)})
        try:
            st = gm.get_editor_property('SpeedStep')
            if st != S['step']:
                S['step'] = st; S['ev'].append({'k': 'step', 't': t, 'x': x, 'spd': spd, 'step': st})
        except Exception:
            pass
        bn = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        try:
            rate = round(bn.get_component_by_class(unreal.SkeletalMeshComponent).get_play_rate(), 3)
        except Exception:
            rate = None
        S['fr'].append({'t': t, 'x': x, 'spd': spd, 'fov': round(p.get_editor_property('CamBaseFOV'), 2), 'lines': round(gm.get_editor_property('SpeedLinesNow'), 3),
                        'pj': bool(p.get_editor_property('IsJumping') or p.get_editor_property('IsStumbling')),
                        'bj': bool(bn.get_editor_property('IsJumping') or bn.get_editor_property('IsStumbling') or bn.get_editor_property('BigLeap')) if bn else True,
                        'rate': rate})
        if now >= S['next_sample']:
            S['next_sample'] = now + 0.5
            ev = {'k': 's', 't': t, 'x': x, 'spd': spd, 'fov': round(p.get_editor_property('CamBaseFOV'), 1),
                  'lines': round(gm.get_editor_property('SpeedLinesNow'), 2)}
            try:
                ev['rate'] = round(one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C').get_component_by_class(unreal.SkeletalMeshComponent).get_play_rate(), 2)
            except Exception:
                pass
            S['ev'].append(ev)
        if not gm.get_editor_property('RunStarted'):
            if S['end_t'] is None:
                S['end_t'] = now; S['run_end_t'] = t; S['ev'].append({'k': 'run_end', 't': t, 'x': x})
            elif now - S['end_t'] > 2.6:
                _stop('done')
        if now - S['t0'] > 260:
            _stop('timeout')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / ')); _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
