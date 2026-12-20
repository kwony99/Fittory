# pie_success_fx_test.py - Play test of the success effects + speed lines (12/06, HANDOFF.md 37, plan Docs/AI_Handoff/plans/2026-12-06-success-fx-plan.md).
# L_MainStage, StartPIE (bSimulate false, PlayMode_InViewPort), then editor python:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_success_fx_test.py',encoding='utf-8').read(), {'RUN': 'ok'})
# RUN 'ok'   : BeginMainStage -> fake OSC /jelly/hipcircle x5 -> every card answered right (pie_mainstage_driver.py) -> to the end of the run
#     'fail' : the same but the FIRST stretch card and the FIRST jump squat card are not answered (auto lane move / auto leap)
#     'boss' : B-key jump to the boss, after the intro a /jelly/stretch +1 (side hop)
#     'tut'  : L_JellyRoom (StartPIE there): BeginTutorial -> /jelly/hipcircle x5 -> oblique practice (stretch each side every 2 s),
#              cards answered, squat zone (down / up every 0.8 s) -> the leap after the squat zone (a success leap: burst on);
#              other bunny jumps of the tutorial (one ~2 s into the run) are plain jumps: 'leap_plain' = burst off, trail on.
#              Ends 4 s after the squat-zone leap lands once every needed check happened (or when the run ends / 200 s)
# Checks (PASS / FAIL each time it happens; the run is green when every check that happened passed and the needed ones happened):
#   leap_ok  success leap: 0.1 s after the bunny starts jumping, FX_JumpBurst and FX_AirTrail are active
#   leap_fail auto leap after a missed jump squat card: FX_JumpBurst NOT active, FX_AirTrail active
#   land     0.15 s after the bunny lands: FX_LandDust on, BigLeap false; 0.8 s after: FX_AirTrail off (the first use of a system can start late)
#   slide    0.1 s after the bunny's slide starts (HitBox goes low): FX_SlideDust on; 1.8 s after: off
#   (12/07, HANDOFF.md 39: the planning team asked to drop the afterimages -> every lane move now expects NO BP_BunnyGhost)
#   ghost_off  success lane move ('ok' / 'tut'): no BP_BunnyGhost for 1.0 s
#   ghost_fail auto lane move of the missed stretch card ('fail'): no BP_BunnyGhost for 1.0 s
#   ghost_boss side hop in the boss fight ('boss', 2 hops): no BP_BunnyGhost for 1.0 s
#   (ghost_ok / frame / ghost_photo were the 12/06 checks for 3 ghosts; the code is kept for want > 0)
#   frame      average frame time while ghosts are out vs the 1 s before: at most 1.3 x
#   ghost_photo the first success lane move (and the first boss side hop) is photographed at 0.12 s instead of judged: 'shot showui'
#              stalls the game ~0.3 s and the next world tick's DeltaSeconds is bigger than the ghost Life (0.3), so the 3rd ghost
#              can be born and gone in one tick (12/06: max 2 on the tutorial's first card). Recorded only (no ghost / frame check)
#   end      1.0 s after the run ends (RunStarted false): the 4 bunny effects all off
#   speed_start  ('ok') 1 s after the run starts (SpeedAlpha < 0.1): BP_GameManager.SpeedLinesNow = 0
#   (12/09, HANDOFF.md 48: the speed lines show only when the speed steps up, 3 times on the way to the boss -> speed_mid /
#    speed_late (by run progress) became speed_burst / speed_quiet. The full step checks are in pie_run_timeline.py)
#   speed_burst  1.0 s after the first speed step (BP_GameManager.SpeedStep 0 -> 1): SpeedLinesNow > 0.8, the widget's Lines
#                material Strength = SpeedLinesNow
#   speed_quiet  3.5 s after the first speed step: SpeedLinesNow < 0.05 (gone again until the next step)
#   speed_end    0.6 s after the run ends: SpeedLinesNow = 0
#   speed_tut    ('tut') 1 s after the run starts: no SpeedLinesWidget, SpeedLinesNow 0 (speed lines are for the main stage only)
#   speed_z      at the run start: SpeedLinesWidget made, its ZOrder (SpeedLinesZ) below the HUD (WBP_Subtitle Add to Viewport in BP_Player)
#   ("off" = is_active() false: a Niagara component stays active after Deactivate until its last particles die, so the
#    off checks wait past the particle life - trail 0.3 s, slide dust 0.8 s)
# Log 'CLAUDE| SFT', result Saved/ClaudeSurvey/successfx/test_<RUN>.json. Shots ('shot showui') only when the editor window is up.
import unreal, traceback, time, socket, struct, json, os
try:
    RUN
except NameError:
    RUN = 'ok'
OUTP = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/successfx/test_%s.json' % RUN
os.makedirs(os.path.dirname(OUTP), exist_ok=True)
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
FX = ['FX_JumpBurst', 'FX_AirTrail', 'FX_LandDust', 'FX_SlideDust']
NEED = {'ok': ['leap_ok', 'land', 'slide', 'ghost_off', 'end', 'speed_start', 'speed_burst', 'speed_quiet', 'speed_end', 'speed_z'], 'fail': ['leap_fail', 'land', 'ghost_fail', 'end'],
        'boss': ['ghost_boss'], 'tut': ['leap_ok', 'land', 'slide', 'ghost_off', 'speed_tut']}
GHOST = '/Game/_Jelly/Blueprints/BP_BunnyGhost.BP_BunnyGhost_C'
try:
    STOP_AFTER
except NameError:
    STOP_AFTER = 999.0
SHOTS = {'leap_ok', 'land', 'slide'}
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| SFT ' + ' '.join(str(x) for x in a))
def _safe_shot(w, cmd='shot showui'):
    ok = False
    try:
        import ctypes, os as _os
        from ctypes import wintypes as _wt
        _u = ctypes.windll.user32; _pid, _hs = _os.getpid(), []
        def _cb(h, l):
            p = _wt.DWORD(); _u.GetWindowThreadProcessId(h, ctypes.byref(p))
            if p.value == _pid and _u.IsWindowVisible(h):
                n = _u.GetWindowTextLengthW(h); b = ctypes.create_unicode_buffer(n + 1); _u.GetWindowTextW(h, b, n + 1)
                if 'Unreal Editor' in b.value: _hs.append(h)
            return True
        _u.EnumWindows(ctypes.WINFUNCTYPE(_wt.BOOL, _wt.HWND, _wt.LPARAM)(_cb), 0)
        ok = bool(_hs) and not any(_u.IsIconic(h) for h in _hs)
    except Exception:
        ok = False
    if ok:
        unreal.SystemLibrary.execute_console_command(w, cmd)
    return ok
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips_sent': 0, 'next_hip': 0.0, 'run_t': None,
     'was_active': False, 'queue': [], 'events': [], 'cur': None, 'done': False, 'skipped': {'stretch': 0, 'jumpsquat': 0},
     'jumping': False, 'low': False, 'running': None, 'later': [], 'checks': [], 'last_leap_success': None, 'shots': [],
     'lane': None, 'dts': [], 'watch': None, 'boss_t': None, 'boss_sent': False, 'dodging': False, 'speed': set(),
     'obl': 0.0, 'obl_dir': 1, 'sq': 0.0, 'sq_down': False, 'land_t': None, 'sq_seen': False, 'leap_big': False}
def hud_z():
    # ZOrder of the HUD (WBP_Subtitle): the Add to Viewport in BP_Player whose Target is Get SubtitleWidget
    try:
        from editor_toolset.toolsets.blueprint import BlueprintTools as BT
        for g in BT.list_graphs(unreal.load_asset('/Game/_Jelly/Blueprints/BP_Player')):
            for n in BT.find_nodes(g, ''):
                if str(n.get_node_title()).split('\n')[0].replace(' ', '').lower() != 'addtoviewport':
                    continue
                ps = {str(q.get_pin_name()): q for q in n.list_all_pins()}
                if any('subtitlewidget' in str(c.get_owning_node().get_node_title()).replace(' ', '').lower() for c in ps['self'].list_connected_pins()):
                    return int(ps['ZOrder'].get_pin_value())
    except Exception as ex:
        _L('hud_z failed', ex)
    return None
HUD_Z = hud_z()
def speed_vals(gm):
    # raises when the variables are not there (RED before Task 5)
    return float(gm.get_editor_property('SpeedAlpha')), float(gm.get_editor_property('SpeedLinesNow'))
def lines_strength(gm):
    try:
        wd = gm.get_editor_property('SpeedLinesWidget')
        mid = wd.get_editor_property('Lines').get_dynamic_material()
        return round(mid.get_scalar_parameter_value('Strength'), 3)
    except Exception as ex:
        return 'err ' + str(ex)[:60]
def ghosts(w):
    cls = unreal.load_class(None, GHOST)
    if cls is None:
        return -1, []
    a = unreal.GameplayStatics.get_all_actors_of_class(w, cls)
    return len(a), a
def ghost_mesh(g):
    try:
        c = g.get_component_by_class(unreal.PoseableMeshComponent)
        m = c.get_skinned_asset() if hasattr(c, 'get_skinned_asset') else c.get_editor_property('skinned_asset')
        return m.get_name() if m else None
    except Exception as ex:
        return 'err ' + str(ex)[:40]
def bunny_mesh(b):
    try:
        c = b.get_editor_property('SkeletalMesh')
        m = c.get_skinned_asset() if hasattr(c, 'get_skinned_asset') else c.get_editor_property('skeletal_mesh_asset')
        return m.get_name() if m else None
    except Exception as ex:
        return 'err ' + str(ex)[:40]
def _shot_free():
    # a photo stalls the game ~0.3 s: never while a judged ghost watch is running
    wt = S.get('watch')
    return (wt is None or wt['photo']) and _safe_shot(S['w'])
def start_watch(kind, want, now, photo=False):
    # watch the ghost count for 1.0 s: max count (and the meshes) + frame times; photo = this one is photographed, not judged
    S['watch'] = {'kind': kind, 'want': want, 't0': now, 'max': 0, 'meshes': set(), 'dt': [], 'base': list(S['dts'][-60:]),
                  'steps': [], 'last_n': None, 'photo': photo}
    if photo:
        later(0.12, lambda b2, p2, gm2: _safe_shot(S['w']) and S['shots'].append(kind))
def fx_on(b, name):
    c = b.get_editor_property(name)          # raises if the component is not there (RED before Task 3)
    return bool(c.is_active())
def check(name, ok, info):
    rec = {'check': name, 'pass': bool(ok), 'info': info, 't': round(time.time() - S['t0'], 2)}
    S['checks'].append(rec); _L('CHECK', name, 'PASS' if ok else 'FAIL', json.dumps(info, ensure_ascii=False))
def later(dt, fn):
    S['later'].append((time.time() + dt, fn))
def _save():
    names = sorted({c['check'] for c in S['checks']})
    summary = {n: [sum(1 for c in S['checks'] if c['check'] == n and c['pass']), sum(1 for c in S['checks'] if c['check'] == n)] for n in names}
    missing = [n for n in NEED.get(RUN, []) if n not in summary]
    green = not missing and all(v[0] == v[1] for v in summary.values())
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'run': RUN, 'green': green, 'summary': summary, 'missing': missing, 'checks': S['checks'], 'events': S['events'],
                   'shots': S['shots']}, f, ensure_ascii=False, indent=1)
    return green, summary, missing
def _stop(msg):
    S['done'] = True
    green, summary, missing = _save()
    unreal.unregister_slate_post_tick_callback(S['h'])
    _L('stop:', msg, 'GREEN' if green else 'RED', json.dumps(summary), 'missing', missing)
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
        b = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        if p is None or b is None or gm is None:
            return
        S['w'] = w
        for item in list(S['later']):
            if now >= item[0]:
                S['later'].remove(item); item[1](b, p, gm)
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginTutorial' if RUN == 'tut' else 'BeginMainStage'); S['begun'] = True; _L('Begin', RUN)
            return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now; S['next_hip'] = now + 2.5
                if S['hips_sent'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle'); S['hips_sent'] += 1; S['next_hip'] = now + 0.8
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now; S['running'] = True
                try:
                    _L('run started; LandShakeScale', p.get_editor_property('LandShakeScale'))
                except Exception:
                    _L('run started')
            if now - S['t0'] > 40 and S['run_t'] is None:
                _stop('run did not start')
            return
        t = now - S['run_t']
        # ---- cards: answer (or skip the first stretch / jump squat in 'fail') ----
        active = p.get_editor_property('ChallengeActive')
        act = str(p.get_editor_property('ChallengeAction'))
        if active and not S['was_active']:
            ev = {'action': act, 't_fire': round(t, 2), 'answered': True}
            kind = 'jumpsquat' if act.startswith('jumpsquat') else ('stretch' if act.startswith('stretch') else 'squat')
            if RUN == 'fail' and kind in S['skipped'] and S['skipped'][kind] == 0:
                S['skipped'][kind] = 1; ev['answered'] = False
            elif act == 'squat':
                S['queue'] += [(now + 1.0, '/jelly/squatdown', 1), (now + 1.3, '/jelly/squatup', 1)]
            elif act.startswith('stretch'):
                S['queue'] += [(now + 1.0, '/jelly/stretch', 1 if act == 'stretch_right' else -1)]
            elif act.startswith('jumpsquat'):
                S['queue'] += [(now + 1.0, '/jelly/squatdown', 1), (now + 1.3, '/jelly/squatup', 1), (now + 1.45, '/jelly/jumpsquat', 1)]
            S['events'].append(ev); S['cur'] = ev
            _L('FIRE', act, 'answered' if ev['answered'] else 'SKIPPED', 't=%.2f' % t)
        if (not active) and S['was_active'] and S['cur'] is not None:
            S['cur']['success'] = bool(p.get_editor_property('ChallengeSuccess'))
        S['was_active'] = active
        for item in list(S['queue']):
            if now >= item[0]:
                S['queue'].remove(item); osc(item[1], item[2])
        # ---- frame times / ghost watch ----
        S['dts'].append(dt); S['dts'] = S['dts'][-120:]
        if S['watch'] is not None:
            wt = S['watch']; age = now - wt['t0']
            n, acts = ghosts(w)
            if n < 0:
                check(wt['kind'], False, 'BP_BunnyGhost not found'); S['watch'] = None
            else:
                wt['max'] = max(wt['max'], n); wt['dt'].append(dt)
                try:
                    gl = int(b.get_editor_property('GhostLeft'))
                except Exception:
                    gl = None
                if (n, gl) != wt['last_n']:
                    wt['last_n'] = (n, gl); wt['steps'].append([round(age, 3), n, gl])
                for a in acts:
                    wt['meshes'].add(ghost_mesh(a))
                if age >= 1.0:
                    info = {'max': wt['max'], 'now': n, 'meshes': sorted(str(m) for m in wt['meshes']), 'bunny': bunny_mesh(b),
                            'steps': wt['steps'], 'max_dt_ms': round(max(wt['dt'] or [0]) * 1000, 1)}
                    if wt['photo']:
                        check('ghost_photo', True, info)
                    elif wt['want'] == 0:
                        check(wt['kind'], wt['max'] == 0, info)
                    else:
                        check(wt['kind'], wt['max'] >= wt['want'] and n == 0 and info['meshes'] == [str(info['bunny'])], info)
                        base = sum(wt['base']) / max(1, len(wt['base'])); during = sum(wt['dt'][:30]) / max(1, len(wt['dt'][:30]))
                        check('frame', during <= base * 1.3 + 0.002, {'base_ms': round(base * 1000, 2), 'ghost_ms': round(during * 1000, 2)})
                    S['watch'] = None
                elif age >= 0.3 and wt['want'] == 0 and False:
                    pass
        lane = b.get_editor_property('CurrentLane')
        if S['lane'] is not None and lane != S['lane'] and S['watch'] is None and not b.get_editor_property('IsJumping'):
            last = S['events'][-1] if S['events'] else {}
            if last.get('action', '').startswith('stretch') and S['run_t'] is not None and RUN != 'boss':
                ok_move = bool(last.get('answered'))
                start_watch('ghost_off' if ok_move else 'ghost_fail', 0, now)
                if ok_move:
                    S['ghost_photo_done'] = True
        S['lane'] = lane
        # ---- boss: B-key jump to the boss, after the intro one side hop ----
        if RUN == 'boss':
            if S['boss_t'] is None and t > 2.0:
                gm.call_method('DebugJumpToBoss'); S['boss_t'] = now; _L('DebugJumpToBoss')
            arena = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
            if arena is not None and S['boss_t'] is not None:
                # two side hops (+1, then -1 back to the middle): both must leave no ghost
                free = arena.get_editor_property('InputOn') and not arena.get_editor_property('WindOn') and not arena.get_editor_property('Dodging')
                if not S['boss_sent'] and free and now - S['boss_t'] > 3:
                    osc('/jelly/stretch', 1); S['boss_sent'] = True; S['boss_sent_t'] = now; _L('boss stretch +1 sent')
                elif S['boss_sent'] and not S.get('boss_sent2') and free and S['watch'] is None and now - S['boss_sent_t'] > 1.5:
                    osc('/jelly/stretch', -1); S['boss_sent2'] = True; _L('boss stretch -1 sent')
                dod = bool(arena.get_editor_property('Dodging'))
                if dod and not S['dodging'] and S['watch'] is None:
                    start_watch('ghost_boss', 0, now)
                    S['boss_photo_done'] = True
                S['dodging'] = dod
                if S.get('boss_sent2') and S['watch'] is None and sum(1 for c in S['checks'] if c['check'] == 'ghost_boss') >= 2:
                    _stop('boss side hop done'); return
            if S['boss_t'] is not None and now - S['boss_t'] > 60:
                _stop('boss time limit'); return
            return
        # ---- speed lines ('ok'): start / burst after the first speed step / quiet again, ZOrder ----
        if RUN == 'ok':
            try:
                al, now_s = speed_vals(gm)
            except Exception as ex:
                for k in ('speed_start', 'speed_z'):
                    if k not in S['speed']:
                        S['speed'].add(k); check(k, False, 'not found (%s)' % str(ex)[:80])
                al = None
            if al is not None:
                if 'speed_z' not in S['speed']:
                    S['speed'].add('speed_z')
                    try:
                        wd = gm.get_editor_property('SpeedLinesWidget'); z = int(gm.get_editor_property('SpeedLinesZ'))
                    except Exception as ex:
                        wd, z = None, 'err ' + str(ex)[:60]
                    check('speed_z', wd is not None and HUD_Z is not None and isinstance(z, int) and z < HUD_Z,
                          {'widget': wd is not None, 'z': z, 'hud_z': HUD_Z})
                if 'speed_start' not in S['speed'] and t > 1.0 and al < 0.1:
                    S['speed'].add('speed_start'); check('speed_start', now_s <= 0.01, {'alpha': round(al, 3), 'now': round(now_s, 3)})
                try:
                    stp = int(gm.get_editor_property('SpeedStep'))
                except Exception as ex:
                    stp = None
                    if 'step_seen' not in S['speed']:
                        S['speed'].add('step_seen')
                        for k in ('speed_burst', 'speed_quiet'):
                            check(k, False, 'no SpeedStep (%s)' % str(ex)[:80])
                if stp is not None and stp > 0 and 'step_seen' not in S['speed']:
                    S['speed'].add('step_seen')
                    def burst(b2, p2, gm2):
                        al2, n2 = speed_vals(gm2); st = lines_strength(gm2)
                        check('speed_burst', n2 > 0.8 and isinstance(st, float) and abs(st - n2) < 0.05,
                              {'step': int(gm2.get_editor_property('SpeedStep')), 'now': round(n2, 3), 'strength': st})
                        if 'speed' not in S['shots'] and _shot_free(): S['shots'].append('speed')
                    def quiet(b2, p2, gm2):
                        al2, n2 = speed_vals(gm2)
                        check('speed_quiet', n2 < 0.05, {'step': int(gm2.get_editor_property('SpeedStep')), 'now': round(n2, 3)})
                    later(1.0, burst); later(3.5, quiet)
        # ---- tutorial: oblique practice / squat zone / no speed lines / stop after the leap ----
        if RUN == 'tut':
            if p.get_editor_property('ObliquePracticing') and now - S['obl'] > 2.0:
                osc('/jelly/stretch', S['obl_dir']); S['obl_dir'] = -S['obl_dir']; S['obl'] = now
            if p.get_editor_property('IsWaiting'):
                S['sq_seen'] = True
            if p.get_editor_property('IsWaiting') and now - S['sq'] > 0.8:
                osc('/jelly/squatup' if S['sq_down'] else '/jelly/squatdown'); S['sq_down'] = not S['sq_down']; S['sq'] = now
            if 'speed_tut' not in S['speed'] and t > 1.0:
                S['speed'].add('speed_tut')
                try:
                    wd = gm.get_editor_property('SpeedLinesWidget'); now_s = float(gm.get_editor_property('SpeedLinesNow'))
                    check('speed_tut', wd is None and now_s <= 0.01, {'widget': wd is not None, 'now': round(now_s, 3)})
                except Exception as ex:
                    check('speed_tut', False, 'not found (%s)' % str(ex)[:80])
            if S['land_t'] is not None and now - S['land_t'] > 4.0 and not [n for n in NEED['tut'] if n not in {c['check'] for c in S['checks']}]:
                _stop('tutorial leap done'); return
            if t > 200:
                _stop('tutorial time limit'); return
        if t > STOP_AFTER:
            _stop('STOP_AFTER'); return
        # ---- leap / land ----
        jumping = bool(b.get_editor_property('IsJumping'))
        if jumping and not S['jumping']:
            last = S['events'][-1] if S['events'] else {}
            if RUN == 'tut':     # the tutorial leap after the squat zone is a success leap; other tutorial jumps are plain jumps
                success_leap = S['sq_seen'] and not p.get_editor_property('IsWaiting')
            else:
                success_leap = last.get('action', '').startswith('jumpsquat') and last.get('answered', False)
            S['leap_big'] = success_leap
            def at_leap(b2, p2, gm2, success_leap=success_leap):
                try:
                    st = {n: fx_on(b2, n) for n in ('FX_JumpBurst', 'FX_AirTrail')}
                except Exception as ex:
                    check('leap_ok' if success_leap else 'leap_fail', False, 'FX_JumpBurst not found (%s)' % str(ex)[:80]); return
                if success_leap:
                    check('leap_ok', st['FX_JumpBurst'] and st['FX_AirTrail'], st)
                    if 'leap_ok' in SHOTS and 'leap_ok' not in S['shots'] and _shot_free(): S['shots'].append('leap_ok')
                else:
                    check('leap_plain' if RUN == 'tut' else 'leap_fail', (not st['FX_JumpBurst']) and st['FX_AirTrail'], st)
            later(0.1, at_leap)
        if (not jumping) and S['jumping']:
            def at_land(b2, p2, gm2):
                try:
                    st = {'FX_LandDust': fx_on(b2, 'FX_LandDust'), 'BigLeap': bool(b2.get_editor_property('BigLeap'))}
                except Exception as ex:
                    check('land', False, 'not found (%s)' % str(ex)[:80]); return
                check('land', st['FX_LandDust'] and not st['BigLeap'], st)
                if S['land_t'] is None and S['leap_big']: S['land_t'] = time.time()
                if 'land' not in S['shots'] and _shot_free(): S['shots'].append('land')
            def trail_off(b2, p2, gm2):
                try:
                    on = fx_on(b2, 'FX_AirTrail')
                except Exception:
                    return
                check('land', not on, {'at': '0.8s', 'FX_AirTrail': on})
            later(0.15, at_land); later(0.8, trail_off)
        S['jumping'] = jumping
        # ---- slide (HitBox goes down to 30 while sliding) ----
        low = b.get_editor_property('HitBox').get_unscaled_box_extent().z < 50
        if low and not S['low']:
            def slide_on(b2, p2, gm2):
                try:
                    on = fx_on(b2, 'FX_SlideDust')
                except Exception as ex:
                    check('slide', False, 'FX_SlideDust not found (%s)' % str(ex)[:80]); return
                check('slide', on, {'at': '0.1s', 'FX_SlideDust': on})
                if 'slide' not in S['shots'] and _shot_free(): S['shots'].append('slide')
            def slide_off(b2, p2, gm2):
                try:
                    on = fx_on(b2, 'FX_SlideDust')
                except Exception:
                    return
                check('slide', not on, {'at': '1.8s', 'FX_SlideDust': on})
            later(0.1, slide_on); later(1.8, slide_off)
        S['low'] = low
        # ---- end of the run ----
        if S['running'] and not gm.get_editor_property('RunStarted'):
            S['running'] = False
            def at_end(b2, p2, gm2):
                try:
                    st = {n: fx_on(b2, n) for n in FX}
                except Exception as ex:
                    check('end', False, 'not found (%s)' % str(ex)[:80])
                else:
                    check('end', not any(st.values()), st)
                _stop('run ended')
            def speed_end(b2, p2, gm2):
                try:
                    al, now_s = speed_vals(gm2)
                except Exception as ex:
                    check('speed_end', False, 'not found (%s)' % str(ex)[:80]); return
                check('speed_end', now_s <= 0.01, {'at': '0.6s', 'now': round(now_s, 3), 'strength': lines_strength(gm2)})
            if RUN == 'ok':
                later(0.6, speed_end)
            later(1.0, at_end)
        if t > 150:
            _stop('time limit')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered', RUN, 'hud_z', HUD_Z)
