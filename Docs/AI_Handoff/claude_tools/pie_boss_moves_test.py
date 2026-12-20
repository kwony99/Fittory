# pie_boss_moves_test.py - Play test of the new boss moves (12/07, HANDOFF.md 40, build_boss_moves.py). Changes nothing.
#   pie_sound_test.py SNT='pre' first (throttle off), L_MainStage open, StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss_moves_test.py',encoding='utf-8').read(), {})
#   {'STOP_AFTER': 'attack1'} = stop after the first attack turn (about 2 min, used for the RED run before the change);
#   otherwise it runs to the door (about 4 min). Then StopPIE and SNT='post'.
# Drives the boss like pie_shadow_test.py: lane moves = /jelly/stretch (oblique, back from the side lunge 12/08 evening,
# HANDOFF.md 43, build_boss_oblique.py), punches = /jelly/crosscrunch.
# Checks (each PASS / FAIL in the result):
#   wind_ok         first wind: squatdown held -> WindWins +1 (unchanged rule)
#   cross_outside   crosscrunch during the first wind -> TotalHits / AttackHits / DroneHP unchanged
#   laser_card      first laser card = '오블리크로 피하기' + T_GH_Card_Oblique
#   laser_tip1      first laser: bunny line TIP_LASER (oblique)
#   sidelunge_ignored first laser shot: /jelly/sidelunge +1 -> lane unchanged 0.4 s later
#   stretch_moves   first laser shot: /jelly/stretch +1 -> lane +1
#   part_card       part landed while the bunny is in a side lane: card '가운데 줄로 이동' + T_GH_Card_Oblique
#   attack_card     first attack turn card = '크로스 크런치로 펀치' + T_GH_Card_CrossCrunch
#   attack_tip1     first attack turn: bunny line '무릎을 들고 반대쪽 팔꿈치로 콩! 크로스 크런치로 때리자!'
#   squat_ignored   squatdown / squatup during the attack turn -> AttackHits stays 0
#   cross_punch     crosscrunch x N during the first attack turn -> AttackHits = N, DroneHP lower
#   laser_tip2      second laser: the old line '레이저다! 옆으로 피해!', never the tip again
#   attack_tip2     second attack turn: no tip line
#   defeated        DroneDown, then the exit
# 🆕 (12/15 오후 3, HANDOFF 69) CAP_RUN=True: AttackMax 4 (user: 크로스 크런치 한 번 기절에 최대 4번 -> 부품 던지기 3번).
#   PUNCHES [6, 6, 6] 1.0 s apart (more than the cap); 'cross_punch' is replaced by
#   cap_turn1   end of the 1st attack turn: AttackHits 4, DroneHP 10 -> 6
#   stun_early1 that turn ends early (the 4th punch cuts the stun to 1 s): attack on -> off < 8 s
#   cap_turn2   end of the 2nd attack turn: AttackHits 4, DroneHP 2
#   three_turns the drone goes down in the 3rd attack turn
# Result: Saved/ClaudeSurvey/bossmoves/boss_test.json, log 'CLAUDE| BMT'. Pictures ('shot showui', only when the editor window is up).
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/bossmoves'
os.makedirs(OUTD, exist_ok=True)
try:
    PUNCHES
except NameError:
    PUNCHES = [4, 3, 3, 3, 3]
try:
    STOP_AFTER
except NameError:
    STOP_AFTER = ''
try:
    CAP_RUN
except NameError:
    CAP_RUN = False
if CAP_RUN:
    PUNCHES = [6, 6, 6]
GAP = 1.0 if CAP_RUN else 1.4
TIP_LASER = '레이저다! 무릎을 들고 같은 쪽 팔꿈치로 콩! 오블리크로 피해!'
TIP_LASER_LUNGE = '레이저다! 옆으로 크게 내딛어 앉아서 피해!'   # 12/07 line, must not come back
OLD_LASER = '레이저다! 옆으로 피해!'
TIP_ATTACK = '무릎을 들고 반대쪽 팔꿈치로 콩! 크로스 크런치로 때리자!'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| BMT ' + ' '.join(str(x) for x in a))
def _safe_shot(w, name):
    ok = False
    try:
        import ctypes, os as _os
        from ctypes import wintypes as _wt
        _u = ctypes.windll.user32
        _pid, _hs = _os.getpid(), []
        def _cb(h, l):
            p = _wt.DWORD()
            _u.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == _pid and _u.IsWindowVisible(h):
                n = _u.GetWindowTextLengthW(h)
                b = ctypes.create_unicode_buffer(n + 1)
                _u.GetWindowTextW(h, b, n + 1)
                if 'Unreal Editor' in b.value:
                    _hs.append(h)
            return True
        _u.EnumWindows(ctypes.WINFUNCTYPE(_wt.BOOL, _wt.HWND, _wt.LPARAM)(_cb), 0)
        ok = bool(_hs) and not any(_u.IsIconic(h) for h in _hs)
    except Exception:
        ok = False
    if ok:
        unreal.SystemLibrary.execute_console_command(w, 'shot showui')
        S['shots'].append([name, round(time.time() - S['t0'], 2)])
    return ok
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'events': [], 'last': {}, 'wins': 0, 'turn': 0, 'lasers': 0, 'shots': [], 'sub_names': None,
     'lines': [], 'res': {}}
def edge(key, val):
    old = S['last'].get(key)
    S['last'][key] = val
    return old, val
def plan(at, kind, arg):
    S['plan'].append((at, kind, arg))
    S['plan'].sort(key=lambda x: x[0])
def res(name, ok, info):
    if name in S['res'] and S['res'][name][0] == 'FAIL':
        return                                  # a FAIL stays a FAIL
    S['res'][name] = ['PASS' if ok else 'FAIL', info]
    _L('check', name, 'PASS' if ok else 'FAIL', json.dumps(info, ensure_ascii=False, default=str))
def txt(wd, name):
    try:
        return str(wd.get_editor_property(name).get_text())
    except Exception:
        return None
def sub_now(sw):
    if S['sub_names'] is None:
        S['sub_names'] = [n for n in ('SpeakerText', 'NameText', 'SpeakerName', 'Speaker') if txt(sw, n) is not None]
    sp = txt(sw, S['sub_names'][0]) if S['sub_names'] else '?'
    return sp, txt(sw, 'SubtitleText')
def card(sw):
    try:
        ro = sw.get_editor_property('CardImage').get_editor_property('brush').get_editor_property('resource_object')
        return txt(sw, 'CardName'), (ro.get_name() if ro else None)
    except Exception as e:
        return 'err', str(e)[:80]
def lines_between(t0, t1):
    # the subtitle widget wraps long lines (a space becomes a line break): compare with the breaks back as spaces
    return [l.replace('\n', ' ') for (t, sp, l) in S['lines'] if t0 <= t <= t1]
EXPECT = ['wind_ok', 'cross_outside', 'laser_card', 'laser_tip1', 'sidelunge_ignored', 'stretch_moves', 'part_card',
          'attack_card', 'attack_tip1', 'squat_ignored', 'cross_punch', 'laser_tip2', 'attack_tip2', 'defeated']
if STOP_AFTER == 'attack1':
    EXPECT = EXPECT[:11]
if CAP_RUN:
    EXPECT = [e for e in EXPECT if e != 'cross_punch'] + ['cap_turn1', 'stun_early1', 'cap_turn2', 'three_turns']
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    for name in EXPECT:
        if name not in S['res']:
            S['res'][name] = ['FAIL', 'not reached']
    npass = sum(1 for v in S['res'].values() if v[0] == 'PASS')
    nfail = sum(1 for v in S['res'].values() if v[0] == 'FAIL')
    with open(OUTD + '/boss_test.json', 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'pass': npass, 'fail': nfail, 'results': S['res'], 'events': S['events'], 'lines': S['lines'],
                   'shots': S['shots']}, f, ensure_ascii=False, indent=1, default=str)
    _L('stop:', msg, 'pass', npass, 'fail', nfail, 'results', json.dumps({k: v[0] for k, v in S['res'].items()}))
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('no game world')
            return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        b = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        if p is None or b is None or gm is None or ar is None:
            return
        sw = p.get_editor_property('SubtitleWidget')
        if sw is None:
            return
        try:
            sw.get_editor_property('CameraPanel').set_render_opacity(0.0)      # the user's webcam stays out of the pictures
        except Exception:
            pass
        t = round(now - S['t0'], 2)
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage')
            S['begun'] = True
            return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now
                    S['next_hip'] = now + 2.0
                if S['hips'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle')
                    S['hips'] += 1
                    S['next_hip'] = now + 1.2
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now
            if now - S['t0'] > 45 and S['run_t'] is None:
                _stop('run did not start')
            return
        if S['tp_t'] is None:
            if now - S['run_t'] > 1.0:
                gm.call_method('DebugJumpToBoss')
                S['tp_t'] = now
            return
        if now - S['tp_t'] > 430:
            _stop('timeout')
            return
        won = bool(ar.get_editor_property('WindOn')); wins = ar.get_editor_property('WindWins')
        lon = bool(ar.get_editor_property('LaserOn')); shot = ar.get_editor_property('LaserShot')
        pm = ar.get_editor_property('PartMode'); ready = bool(ar.get_editor_property('ThrowReady'))
        att = bool(ar.get_editor_property('AttackOn'))
        hp = round(ar.get_editor_property('DroneHP'), 2); down = bool(ar.get_editor_property('DroneDown'))
        exit_on = bool(ar.get_editor_property('ExitOn'))
        blane = b.get_editor_property('CurrentLane')
        ahits = ar.get_editor_property('AttackHits'); thits = ar.get_editor_property('TotalHits')
        S['now_state'] = {'blane': blane, 'ahits': ahits, 'thits': thits, 'hp': hp, 'wins': wins}
        sp, line = sub_now(sw)
        o, n = edge('line', (sp, line))
        if o != n and line:
            S['lines'].append([t, sp, line])
            _L('line', sp, line)
        o, n = edge('won', won)
        if n and not o:
            S['events'].append([t, 'wind_on', 'hp', hp, 'thits', thits])
            if wins == 0:
                st0 = dict(S['now_state'])
                plan(now + 0.1, 'osc', ('crosscrunch', -1))
                plan(now + 0.6, 'fn', lambda c, st0=st0: res('cross_outside', c['thits'] == st0['thits'] and c['ahits'] == st0['ahits']
                                                              and c['hp'] == st0['hp'], {'before': st0, 'after': dict(c)}))
            plan(now + 0.35, 'osc', ('squatdown', 1))
        if wins > S['wins']:
            if S['wins'] == 0:
                res('wind_ok', True, {'t': t})
            S['wins'] = wins
            S['events'].append([t, 'wind_win'])
            plan(now + 0.6, 'osc', ('squatup', 1))
        o, n = edge('lon', lon)
        if n and not o:
            S['lasers'] += 1
            k = S['lasers']
            S['events'].append([t, 'laser_on', k, 'blane', blane])
            if k == 1:
                def chk_card(c):
                    nm, ic = card(sw)
                    res('laser_card', nm == '오블리크로 피하기' and ic == 'T_GH_Card_Oblique', {'name': nm, 'icon': ic})
                    _safe_shot(w, 'laser_card')
                plan(now + 0.4, 'fn', chk_card)
                plan(now + 3.0, 'fn', lambda c, t0=t: res('laser_tip1', TIP_LASER in lines_between(t0 - 0.2, t0 + 3.0)
                                                           and TIP_LASER_LUNGE not in lines_between(t0 - 0.2, t0 + 3.0),
                                                           {'lines': lines_between(t0 - 0.2, t0 + 3.0)}))
            if k == 2:
                plan(now + 3.0, 'fn', lambda c, t0=t: res('laser_tip2', OLD_LASER in lines_between(t0 - 0.2, t0 + 3.0)
                                                           and TIP_LASER not in lines_between(t0 - 0.2, t0 + 3.0),
                                                           {'lines': lines_between(t0 - 0.2, t0 + 3.0)}))
        if o and not n:
            S['events'].append([t, 'laser_off', 'hits', ar.get_editor_property('LaserHits'), 'gauge', p.get_editor_property('WindGauge')])
        o, n = edge('shot', shot)
        if o is not None and o != n and n > 0:
            S['events'].append([t, 'laser_shot', n, 'blane', blane])
            d = 1 if n in (1, 3) else -1
            if S['lasers'] == 1 and n == 1:
                plan(now + 0.5, 'osc', ('sidelunge', 1))
                plan(now + 0.5, 'mark', 'lane_before_side')
                plan(now + 0.95, 'fn', lambda c: res('sidelunge_ignored', c['blane'] == S['marks']['lane_before_side'],
                                                     {'before': S['marks']['lane_before_side'], 'after': c['blane']}))
                plan(now + 1.15, 'mark', 'lane_before_stretch')
                plan(now + 1.15, 'osc', ('stretch', d))
                plan(now + 1.5, 'fn', lambda c, d=d: res('stretch_moves', c['blane'] == S['marks']['lane_before_stretch'] + d,
                                                         {'before': S['marks']['lane_before_stretch'], 'after': c['blane'], 'dir': d}))
            else:
                plan(now + 1.15, 'osc', ('stretch', d))
        o, n = edge('pm', pm)
        if o is not None and o != n:
            S['events'].append([t, 'part_mode', o, n, 'blane', blane])
            if n == 2 and blane != 0:
                def chk_part(c):
                    nm, ic = card(sw)
                    res('part_card', nm == '가운데 줄로 이동' and ic == 'T_GH_Card_Oblique', {'name': nm, 'icon': ic})
                    _safe_shot(w, 'part_card')
                plan(now + 0.3, 'fn', chk_part)
                plan(now + 0.6, 'osc', ('stretch', -1 if blane > 0 else 1))
        o, n = edge('ready', ready)
        if n and not o:
            plan(now + 1.8, 'osc', ('jumpsquat', 1))
        o, n = edge('att', att)
        if n and not o:
            S['turn'] += 1
            k = S['turn']; npun = PUNCHES[min(k - 1, len(PUNCHES) - 1)]
            S['events'].append([t, 'attack_on', k, 'hp', hp, 'punches', npun])
            if k == 1:
                def chk_att(c):
                    nm, ic = card(sw)
                    res('attack_card', nm == '크로스 크런치로 펀치' and ic == 'T_GH_Card_CrossCrunch', {'name': nm, 'icon': ic})
                    _safe_shot(w, 'attack_card')
                plan(now + 0.4, 'fn', chk_att)
                plan(now + 2.0, 'fn', lambda c, t0=t: res('attack_tip1', TIP_ATTACK in lines_between(t0 - 0.2, t0 + 2.0),
                                                           {'lines': lines_between(t0 - 0.2, t0 + 2.0)}))
                plan(now + 0.6, 'osc', ('squatdown', 1))
                plan(now + 1.0, 'osc', ('squatup', 1))
                plan(now + 1.3, 'fn', lambda c: res('squat_ignored', c['ahits'] == 0, {'ahits': c['ahits']}))
                S['marks']['hp_turn1'] = hp
                start = now + 1.6
                if STOP_AFTER == 'attack1':
                    plan(now + 1.6 + npun * 1.4 + 2.0, 'end', 'attack1')
            else:
                start = now + 1.0
                if k == 2:
                    plan(now + 2.5, 'fn', lambda c, t0=t: res('attack_tip2', TIP_ATTACK not in lines_between(t0 - 0.2, t0 + 2.5),
                                                               {'lines': lines_between(t0 - 0.2, t0 + 2.5)}))
            S['marks']['att_on_%d' % k] = now
            for i in range(npun):
                plan(start + i * GAP, 'osc', ('crosscrunch', 1 if i % 2 == 0 else -1))
            if k == 1 and not CAP_RUN:
                plan(start + npun * 1.4, 'fn', lambda c, npun=npun: res('cross_punch', c['ahits'] == npun and c['hp'] < S['marks']['hp_turn1'],
                                                                        {'ahits': c['ahits'], 'want': npun, 'hp': c['hp'],
                                                                         'hp_before': S['marks']['hp_turn1']}))
        if o and not n:
            S['events'].append([t, 'attack_off', S['turn'], 'hp', hp, 'ahits', ahits])
            if CAP_RUN and S['turn'] == 1:
                res('cap_turn1', ahits == 4 and hp == 6, {'ahits': ahits, 'hp': hp})
                dt_on = now - S['marks'].get('att_on_1', now)
                res('stun_early1', dt_on < 8.0, {'on_to_off': round(dt_on, 2)})
            if CAP_RUN and S['turn'] == 2 and not down:
                res('cap_turn2', ahits == 4 and hp == 2, {'ahits': ahits, 'hp': hp})
        o, n = edge('down', down)
        if n and not o:
            S['events'].append([t, 'drone_down'])
            if CAP_RUN:
                res('three_turns', S['turn'] == 3, {'turn': S['turn'], 'hp': hp})
                if S['turn'] < 2:
                    res('cap_turn2', False, {'down in turn': S['turn']})
        o, n = edge('exit', exit_on)
        if n and not o:
            res('defeated', down, {'t': t})
            plan(now + 3.0, 'end', 'door')
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, arg = item[1], item[2]
            if kind == 'osc':
                osc('/jelly/' + arg[0], arg[1])
                S['events'].append([t, 'osc', arg[0], arg[1], 'blane', blane])
            elif kind == 'mark':
                S['marks'][arg] = blane
            elif kind == 'fn':
                arg(S['now_state'])
            elif kind == 'end':
                _stop('done ' + arg)
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['marks'] = {}
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered', PUNCHES, 'stop after', STOP_AFTER or '-', 'cap run', CAP_RUN)
