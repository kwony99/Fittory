# pie_wind_test.py - Play test of the polished wind attack (12/06, HANDOFF 34). Changes nothing.
#   L_MainStage open, throttle off (pie_sound_test.py SNT='pre'), StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_wind_test.py',encoding='utf-8').read(), {'RUN': 'fail'})
#   RUN='fail': no squat -> the first wind fails (wind gauge -1).
#   RUN='win' : /jelly/squatdown as soon as the wind blows, held until it ends -> it succeeds; then it keeps watching through the
#               next attack (the laser, RotorBoost 1.5) - the rotor discs must stay off there.
# Every frame from Phase 1: wind on, drone location / rotation, the FOV the player sees, which wind FX are on (drone WindFx_*, arena
#   WindDust), the rotor discs' 'Blur', RotorBoost, wins / fails / wind gauge. Pictures (SceneCapture from the player's camera, 3D only,
#   the game paused for it) at CAPS seconds after StartWind starts (WindCount goes up). Then the checks (PASS / FAIL) of the plan's Task 1.
#   HUD_AT = seconds after the wind starts blowing for ONE real editor screenshot with the HUD ('shot showui' ->
#   Saved/Screenshots/WindowsEditor/), only when the editor window is on screen (never while minimized: HANDOFF 14-22).
#   Use it with CAPS=[] (no paused SceneCapture pictures in that run).
#   t = game seconds from Phase 1. 'start' = StartWind began, 'blow' = WindOn true (the drone arrived), 'end' = WindOn false.
# Result: Saved/ClaudeSurvey/wind/test/wind_<RUN>.json + w_<RUN>_<ms after start>.png, log 'CLAUDE| WNT'
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
try:
    WNT_OUT
except NameError:
    WNT_OUT = 'wind/test'
OUTD = ROOT + 'Saved/ClaudeSurvey/' + WNT_OUT
os.makedirs(OUTD, exist_ok=True)
try:
    RUN
except NameError:
    RUN = 'fail'
try:
    CAPS
except NameError:
    CAPS = [0.6, 1.5, 2.4, 3.7, 5.2]
try:
    HUD_AT
except NameError:
    HUD_AT = None
WANT = {'x': 51150.0, 'z': 760.0, 'pitch': -45.0, 'fov_wind': 71.0, 'fov_back': 79.0}
NEED_FX = ['WindDust', 'WindFx_BL', 'WindFx_BR', 'WindFx_FL', 'WindFx_FR']
NEED_BLUR = ['RotorBlur_BL', 'RotorBlur_BR', 'RotorBlur_FL', 'RotorBlur_FR']
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| WNT ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'g0': None, 'wc0': None, 'start': None, 'blow': None, 'end': None, 'laser': None, 'done': False, 'cap': None, 'rows': [],
     'events': [], 'err': None, 'caps': list(CAPS), 'squat': False, 'base': None, 'paused': 0}
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def prop(o, n, default=None):
    try:
        return o.get_editor_property(n)
    except Exception:
        return default
def fx_state(d, ar):
    out = {}
    for owner in (d, ar):
        for c in owner.get_components_by_class(unreal.NiagaraComponent):
            n = c.get_name()
            if n.startswith('WindFx') or n.startswith('WindDust'):
                out[n] = bool(c.is_active())
    return out
def blur_state(d):
    out = {}
    for c in d.get_components_by_class(unreal.StaticMeshComponent):
        if c.get_name().startswith('RotorBlur'):
            try:
                out[c.get_name()] = round(float(c.get_material(0).get_scalar_parameter_value('Blur')), 3)
            except Exception:
                out[c.get_name()] = None
    return out
def rows_in(a, b):
    return [r for r in S['rows'] if a <= r['t'] <= b]
def make_checks():
    ck = {}
    if S['blow'] is None:
        ck['blows'] = 'FAIL (the wind never blew)'
        return ck
    b0, end = S['blow'], S['end']
    if end is None:
        ck['end'] = 'FAIL (the wind did not end)'
        end = S['rows'][-1]['t']
    mid = rows_in(b0 + 0.2, end - 0.05)
    p = [r['pitch'] for r in mid]; x = [r['drone'][0] for r in mid]; z = [r['drone'][2] for r in mid]
    if p:
        ok = all(abs(v - WANT['pitch']) <= 3 for v in p) and all(abs(v - WANT['x']) <= 30 for v in x) and \
            all(abs(v - WANT['z']) <= 30 for v in z)
        ck['tilt'] = ('PASS' if ok else 'FAIL') + ' pitch %s..%s x %s..%s z %s..%s' % (min(p), max(p), min(x), max(x), min(z), max(z))
    else:
        ck['tilt'] = 'FAIL no rows while the wind blows'
    f1 = [r['fov'] for r in rows_in(b0 + 0.95, b0 + 1.25)]
    ck['fov_in'] = ('PASS' if f1 and max(f1) <= WANT['fov_wind'] else 'FAIL') + ' %s' % f1[:2]
    f2 = [r['fov'] for r in rows_in(end + 2.5, end + 2.8)]
    ck['fov_out'] = ('PASS' if f2 and min(f2) >= WANT['fov_back'] else 'FAIL') + ' %s' % f2[:2]
    on = [r['fx'] for r in mid]
    ck['fx_on'] = ('PASS' if on and all(all(fx.get(n) for n in NEED_FX) for fx in on) else 'FAIL') + ' %s' % (on[:1])
    off = [r['fx'] for r in rows_in(end + 1.5, end + 1.8)]
    ck['fx_off'] = ('PASS' if off and all(all(n in fx and not fx[n] for n in NEED_FX) for fx in off) else 'FAIL') + ' %s' % (off[:1])
    bl = [r['blur'] for r in mid]
    ck['blur_on'] = ('PASS' if bl and all(all((b.get(n) or 0) >= 0.9 for n in NEED_BLUR) for b in bl) else 'FAIL') + ' %s' % (bl[:1])
    home = [r['blur'] for r in rows_in(end + 3.0, end + 3.3)]
    ck['blur_off'] = ('PASS' if home and all(all(b.get(n) is not None and b[n] <= 0.05 for n in NEED_BLUR) for b in home) else 'FAIL') + \
        ' %s' % (home[:1])
    base, last = S['base'], S['rows'][-1]
    if RUN == 'fail':
        ok = last['fails'] == base['fails'] + 1 and last['gauge'] == base['gauge'] - 1 and last['wins'] == base['wins']
    else:
        ok = last['wins'] == base['wins'] + 1 and last['fails'] == base['fails'] and last['gauge'] == base['gauge']
    ck['rules'] = ('PASS' if ok else 'FAIL') + ' before %s after wins %s fails %s gauge %s' % (base, last['wins'], last['fails'], last['gauge'])
    if RUN == 'win':
        lz = [r['blur'] for r in S['rows'] if S['laser'] is not None and r['t'] >= S['laser']]
        ck['blur_laser'] = ('PASS' if lz and all(all(b.get(n) is not None and b[n] <= 0.05 for n in NEED_BLUR) for b in lz) else 'FAIL') + \
            ' rows %d' % len(lz)
    return ck
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    try:
        checks = make_checks()
    except Exception:
        checks = {'error': traceback.format_exc()}
    with open(OUTD + '/wind_%s.json' % RUN, 'w', encoding='utf-8') as f:
        json.dump({'run': RUN, 'msg': msg, 'err': S['err'], 'checks': checks, 'events': S['events'], 'base': S['base'],
                   'rows': S['rows']}, f, ensure_ascii=False, indent=1)
    _L('stop', RUN, msg, json.dumps(checks, ensure_ascii=False))
def cap(w, owner, name, loc, rot, fov):
    if S['cap'] is None:
        rt = unreal.RenderingLibrary.create_render_target2d(w, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8,
                                                            unreal.LinearColor(0, 0, 0, 1), False)
        c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=owner)
        c.set_editor_property('texture_target', rt)
        c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        c.set_editor_property('capture_every_frame', False)
        c.set_editor_property('capture_on_movement', False)
        c.set_editor_property('always_persist_rendering_state', True)
        S['cap'] = (c, rt)
    c, rt = S['cap']
    c.set_world_location_and_rotation(loc, rot, False, True)
    c.set_editor_property('fov_angle', fov)
    c.capture_scene()
    unreal.RenderingLibrary.export_render_target(w, rt, OUTD, name + '.png')
def _safe_shot(w, cmd='shot showui'):
    # same as pie_boss_exit_test.py: only when no Unreal Editor window of this process is minimized
    ok = False
    try:
        import ctypes
        from ctypes import wintypes as _wt
        _u = ctypes.windll.user32
        _pid, _hs = os.getpid(), []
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
        unreal.SystemLibrary.execute_console_command(w, cmd)
    else:
        unreal.log('CLAUDE| SHOT skipped (editor window minimized or not found)')
    return ok
def ev(name, t):
    S['events'].append([name, t]); _L('event', name, t)
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('Play stopped'); return
        if S['paused'] > 0:
            S['paused'] -= 1
            if S['paused'] == 0:
                unreal.GameplayStatics.set_game_paused(w, False)
            return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        b = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        d = one('/Game/_Jelly/Blueprints/BP_Drone.BP_Drone_C')
        if p is None or b is None or gm is None or ar is None or d is None:
            return
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage'); S['begun'] = True; return
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now; S['next_hip'] = now + 2.0
                if S['hips'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 1.2
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now
            if now - S['t0'] > 45 and S['run_t'] is None:
                _stop('run did not start')
            return
        if S['tp_t'] is None:
            if now - S['run_t'] > 1.0:
                gm.call_method('DebugJumpToBoss'); S['tp_t'] = now
            return
        g = unreal.GameplayStatics.get_time_seconds(w)
        if S['g0'] is None:
            if int(prop(ar, 'Phase', 0)) >= 1:
                S['g0'] = g; S['wc0'] = int(prop(ar, 'WindCount', 0))
                S['base'] = {'wins': int(prop(ar, 'WindWins', 0)), 'fails': int(prop(ar, 'WindFails', 0)), 'gauge': int(prop(p, 'WindGauge', 0))}
                ev('phase 1', 0.0)
            elif now - S['tp_t'] > 60:
                _stop('no phase 1')
            return
        t = round(g - S['g0'], 3)
        pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
        cl, cr, fov = pcm.get_camera_location(), pcm.get_camera_rotation(), pcm.get_fov_angle()
        wind = bool(prop(ar, 'WindOn', False))
        r = d.get_actor_rotation()
        row = {'t': t, 'wind': wind, 'drone': v3(d.get_actor_location()), 'pitch': round(r.pitch, 2), 'yaw': round(r.yaw, 1),
               'fov': round(fov, 2), 'fx': fx_state(d, ar), 'blur': blur_state(d), 'boost': round(float(prop(d, 'RotorBoost', 0)), 2),
               'wins': int(prop(ar, 'WindWins', 0)), 'fails': int(prop(ar, 'WindFails', 0)), 'gauge': int(prop(p, 'WindGauge', 0))}
        S['rows'].append(row)
        if S['start'] is None and int(prop(ar, 'WindCount', 0)) > S['wc0']:
            S['start'] = t; ev('StartWind', t)
        if S['blow'] is None and wind:
            S['blow'] = t; ev('wind blows', t)
            if RUN == 'win':
                osc('/jelly/squatdown'); S['squat'] = True; ev('squatdown', t)
        if S['blow'] is not None and S['end'] is None and not wind:
            S['end'] = t; ev('wind ends', t)
            if S['squat']:
                osc('/jelly/squatup'); S['squat'] = False; ev('squatup', t)
        if S['end'] is not None and S['laser'] is None and abs(row['boost'] - 1.5) < 0.01:
            S['laser'] = t; ev('laser (RotorBoost 1.5)', t)
        if HUD_AT is not None and S['blow'] is not None and not S.get('hud') and t - S['blow'] >= HUD_AT:
            S['hud'] = True
            ev('hud shot %s' % _safe_shot(w), t)
        if S['start'] is not None and S['caps'] and t - S['start'] >= S['caps'][0]:
            c = S['caps'].pop(0)
            unreal.GameplayStatics.set_game_paused(w, True)
            cap(w, ar, 'w_%s_%04d' % (RUN, int(round(c * 1000))), cl, cr, fov)
            ev('picture %.1f' % c, t); S['paused'] = 2
            return
        if S['end'] is not None:
            if RUN == 'fail' and t - S['end'] > 4.0:
                _stop('done')
            elif RUN == 'win' and ((S['laser'] is not None and t - S['laser'] > 3.0) or t - S['end'] > 30):
                _stop('done')
        elif t > 40:
            _stop('timeout')
    except Exception:
        S['err'] = traceback.format_exc()
        try:
            unreal.GameplayStatics.set_game_paused(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(), False)
        except Exception:
            pass
        _stop('error ' + S['err'].replace('\n', ' / '))
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', RUN, CAPS)
