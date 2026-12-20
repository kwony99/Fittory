# pie_dronecam_preview.py - Play only, changes nothing: candidate cameras for the drone's entrance through the window (12/03, HANDOFF 28)
#   VT='pre' (pie_victory_test.py: throttle off), L_MainStage open, StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_dronecam_preview.py',encoding='utf-8').read(), {})
# Flow: BeginMainStage -> 5 x hipcircle -> run -> DebugJumpToBoss -> intro -> the drone shows up outside the window (SetActorHiddenInGame false)
#   -> the game is paused, the drone is put by hand on its path (the same ease-out as Move Component To, 0.9 s) at the times TAUS and
#   every window-shot candidate WC (start turn = looking at the window + bias) takes a picture with the turn a camera rig would have at that time (kept until the drone is inside,
#   Y >= IN_Y, then RInterpTo toward anchor + (drone - anchor) x mix) -> unpause -> the drone lands, eyes red (EyeGlowNow)
#   -> paused again -> every drone-shot candidate DC takes a picture at its start and end point (looking at the drone + LOOK_OFF)
#   -> unpause. SceneCapture pictures (3D only, no subtitles, LDR = dark), 1280 x 720.
# Result: Saved/ClaudeSurvey/dronecam/<w|d>_*.png + dronecam.json, log 'CLAUDE| DCV'
# 🆕 (12/06, HANDOFF 33) also D_START (where the drone starts outside), WIN_C (the window point the shots look at) and
#   DCV_OUT (folder under Saved/ClaudeSurvey) can be given: exec(..., {'D_START': (x, y, z), 'WIN_C': (...), 'DCV_OUT': 'window/after'})
import unreal, traceback, time, socket, struct, json, os, math
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
try:
    DCV_OUT
except NameError:
    DCV_OUT = 'dronecam'
OUTD = ROOT + 'Saved/ClaudeSurvey/' + DCV_OUT
os.makedirs(OUTD, exist_ok=True)
try:
    D_START
except NameError:
    D_START = (52594.1, -2600.0, 1318.9)      # 🆕 12/06 = the game's start (build_window_path.py); before (51514, -2600, 1300)
MOVE_T = 0.9
IN_Y = -1300.0
try:
    TAUS
except NameError:
    TAUS = [0.0, 0.15, 0.25, 0.35, 0.45, 0.6, 0.9, 1.3]
try:
    WC
except NameError:
    # name, camera location, start turn = looking at the window center + (dpitch, dyaw), fov, turn speed,
    # anchor point, mix: once the drone is inside (Y >= IN_Y) the rig turns (RInterpTo) toward anchor + (drone - anchor) x mix
    WC = [('F1', (51600.0, 180.0, 560.0), (-4.0, 10.0), 60.0, 6.0, (50650.0, 0.0, 418.5), 1.0),
          ('F2', (51700.0, 120.0, 600.0), (-4.0, 10.0), 62.0, 6.0, (50650.0, 0.0, 418.5), 1.0),
          ('F3', (51450.0, 300.0, 520.0), (-4.0, 8.0), 60.0, 5.0, (50650.0, 0.0, 418.5), 1.0),
          ('F4', (51520.0, 420.0, 470.0), (-3.0, 8.0), 64.0, 5.0, (50650.0, 0.0, 418.5), 1.0)]
try:
    DC
except NameError:
    # name, start, end, fov (start = the window shot's camera, end = pushed toward the drone)
    DC = [('F1', (51600.0, 180.0, 560.0), (51726.5, 149.6, 611.6), 60.0), ('F2', (51700.0, 120.0, 600.0), (51809.5, 99.8, 644.8), 62.0),
          ('F3', (51450.0, 300.0, 520.0), (51592.6, 252.5, 574.8), 60.0), ('F4', (51520.0, 420.0, 470.0), (51651.4, 353.5, 532.7), 64.0)]
try:
    LOOK_OFF
except NameError:
    LOOK_OFF = (0.0, 0.0, 15.0)
BUNNY_FACE = (50650.0, 0.0, 418.5)
try:
    WIN_C
except NameError:
    WIN_C = (51915.0, -1250.0, 1100.0)        # the closed niche's middle = what the F1 aim (WinCamRot) was made from
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| DCV ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'intro_t': None, 'spawn_t': None, 'unpause_t': None, 'stage': 'run', 'done': False, 'cap': None, 'rows': [], 'err': None, 'home': None}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTD + '/dronecam.json', 'w', encoding='utf-8') as f:
        json.dump({'rows': S['rows'], 'msg': msg, 'err': S['err'], 'home': S['home'], 'WC': WC, 'DC': DC, 'TAUS': TAUS,
                   'D_START': D_START, 'WIN_C': WIN_C}, f, ensure_ascii=False, indent=1)
    _L('stop', msg, len(S['rows']))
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
    c.set_world_location_and_rotation(unreal.Vector(*loc), rot, False, True)
    c.set_editor_property('fov_angle', fov)
    c.capture_scene()
    unreal.RenderingLibrary.export_render_target(w, rt, OUTD, name + '.png')
def hidden(a):
    for fn in (lambda: a.is_hidden(), lambda: a.get_editor_property('hidden'), lambda: a.get_editor_property('bHidden')):
        try:
            return bool(fn())
        except Exception:
            pass
    return None
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def look(c, a):
    d = [a[i] - c[i] for i in range(3)]
    return math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), math.degrees(math.atan2(d[1], d[0]))   # pitch, yaw
def n180(a):
    while a > 180.0:
        a -= 360.0
    while a < -180.0:
        a += 360.0
    return a
def dpos(tau, home):
    a = 1.0 - (1.0 - min(max(tau / MOVE_T, 0.0), 1.0)) ** 2
    return tuple(D_START[i] + (home[i] - D_START[i]) * a for i in range(3)), a
def aim_of(cand):
    nm, c, bias, fov, spd, anc, mix = cand
    pw, yw = look(c, WIN_C)
    return pw + bias[0], yw + bias[1]
def rig_rot(cand, tau, home, dt=1.0 / 60.0):
    # the turn of the rig at time tau: kept while the drone is outside, then RInterpTo (per axis, like UE) toward
    # anchor + (drone + LOOK_OFF - anchor) x mix
    nm, c, aim, fov, spd, anc, mix = cand
    p, y = aim_of(cand)
    t = 0.0
    while t < tau - 1e-6:
        t += dt
        d, _ = dpos(t, home)
        if d[1] >= IN_Y:
            tg = tuple(anc[i] + (d[i] + LOOK_OFF[i] - anc[i]) * mix for i in range(3))
            tp, ty = look(c, tg)
            k = min(spd * dt, 1.0)
            p += (tp - p) * k
            y += n180(ty - y) * k
    return p, y
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('Play stopped'); return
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
        if S['intro_t'] is None:
            if ar.get_editor_property('IntroStarted'):
                S['intro_t'] = now; _L('intro started')
            elif now - S['tp_t'] > 40:
                _stop('intro never started')
            return
        if S['stage'] == 'run':
            if hidden(d) is False:
                unreal.GameplayStatics.set_game_paused(w, True)
                S['spawn_t'] = now - S['intro_t']
                hv = ar.get_editor_property('DroneHome')
                home = (hv.x, hv.y, hv.z)
                S['home'] = list(home)
                o, e = d.get_actor_bounds(False)
                S['rows'].append({'what': 'spawn', 't': round(S['spawn_t'], 2), 'drone_now': v3(d.get_actor_location()),
                                  'bounds_origin': v3(o), 'bounds_extent': v3(e), 'bunny': v3(b.get_actor_location()),
                                  'arena': v3(ar.get_actor_location()), 'arena_rot': str(ar.get_actor_rotation())})
                _L('drone shown at', round(S['spawn_t'], 2), 'paused; home', home)
                S['stage'] = 'wshots'
            elif now - S['intro_t'] > 30:
                _stop('drone never shown')
            return
        if S['stage'] == 'wshots':
            home = tuple(S['home'])
            for tau in TAUS:
                dp, a = dpos(tau, home)
                rot = unreal.Rotator(roll=-25.0 * (1.0 - a), pitch=0.0, yaw=180.0)
                d.set_actor_location_and_rotation(unreal.Vector(*dp), rot, False, True)
                for cand in WC:
                    pi, ya = rig_rot(cand, tau, home)
                    cap(w, ar, 'w_%s_%03d' % (cand[0], int(round(tau * 100))), cand[1], unreal.Rotator(roll=0.0, pitch=pi, yaw=ya), cand[3])
                    S['rows'].append({'what': 'w', 'cand': cand[0], 'tau': tau, 'drone': [round(v, 1) for v in dp], 'pitch': round(pi, 2), 'yaw': round(ya, 2)})
            _L('window shots done')
            unreal.GameplayStatics.set_game_paused(w, False)
            S['unpause_t'] = time.time()
            S['stage'] = 'wait_land'
            return
        if S['stage'] == 'wait_land':
            home = S['home']
            dl = d.get_actor_location()
            near = abs(dl.x - home[0]) + abs(dl.y - home[1]) + abs(dl.z - home[2]) < 30.0
            try:
                eyes = float(d.get_editor_property('EyeGlowNow'))
            except Exception:
                eyes = 1.0 if now - S['unpause_t'] > 1.8 else 0.0
            if near and eyes > 0.95:
                unreal.GameplayStatics.set_game_paused(w, True)
                for nm, st, en, fov in DC:
                    for tag, cpos in (('s', st), ('e', en)):
                        tgt = (dl.x + LOOK_OFF[0], dl.y + LOOK_OFF[1], dl.z + LOOK_OFF[2])
                        pi, ya = look(cpos, tgt)
                        cap(w, ar, 'd_%s_%s' % (nm, tag), cpos, unreal.Rotator(roll=0.0, pitch=pi, yaw=ya), fov)
                tl = ar.get_editor_property('TalkCamLoc'); tr = ar.get_editor_property('TalkCamRot')
                cap(w, ar, 'e_ref', (tl.x, tl.y, tl.z), tr, ar.get_editor_property('TalkCamFov'))
                o, e = d.get_actor_bounds(False)
                S['rows'].append({'what': 'landed', 't': round(now - S['intro_t'], 2), 'eyes': eyes, 'drone': v3(dl), 'bounds_origin': v3(o), 'bounds_extent': v3(e),
                                  'bunny': v3(b.get_actor_location())})
                unreal.GameplayStatics.set_game_paused(w, False)
                _stop('done')
            elif now - S['unpause_t'] > 8.0:
                _stop('drone did not land')
            return
    except Exception:
        S['err'] = traceback.format_exc()
        try:
            unreal.GameplayStatics.set_game_paused(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(), False)
        except Exception:
            pass
        _stop('error ' + S['err'].replace('\n', ' / '))
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', TAUS, [c[0] for c in WC], [c[0] for c in DC])
