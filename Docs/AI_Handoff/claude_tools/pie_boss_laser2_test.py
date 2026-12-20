# pie_boss_laser2_test.py - PIE auto test: the boss drone lasers come out of the two eyes (2026-11-22 night, HANDOFF 14-26)
# How: StartPIE on L_MainStage (throttle off: Default__EditorPerformanceSettings bThrottleCPUWhenNotForeground false), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss_laser2_test.py',encoding='utf-8').read())
#   It stops by itself; then StopPIE and throttle back to true.
# Flow (same as pie_boss_laser_test.py up to the laser): BeginMainStage -> warmup (hipcircle x5) -> run -> DebugJumpToBoss -> intro
#   -> wind 1 (squat 0.35 s and hold = success) -> NextAttack -> StartLaser, 3 shots:
#      shot 1: do nothing -> hit / shot 2: /jelly/stretch +1 0.5 s after the red floor -> miss / shot 3: /jelly/stretch -1 0.6 s after -> miss
#   -> LaserEnd -> StartBoxBurst (4-4: beams from the eyes onto the box) -> stop 1.2 s after the box beams go off.
# Measured every frame while a beam is visible (LaserBeam = left eye, LaserBeam2 = right eye):
#   beam start / end = component location -/+ up vector x (world scale Z x 50) (Cylinder 100 tall, pivot in the middle)
#   eye now = BP_Drone Body world transform x EyeL / EyeR of the arena -> 'start_err' (beam start to that eye now)
#   aim = LaserTarget (laser) or CurBox location + (0, 0, 110) (box) -> 'end_err'
#   'max_drift' = how far the eyes moved while the beams were on (the drone bobs); 'max_start_err' should stay small because
#   FollowLaserBeams (Event Tick) puts the beam starts back on the eyes every frame
#   Shot 2 gets its pictures late (0.36 s of 0.45 s) to see that the beams are still on the eyes at the end.
# Pictures: SceneCaptureComponent2D (new_object, not registered; 3D only, no UI, so no webcam picture) ->
#   Saved/ClaudeSurvey/laser2/caps/NN_name.png : '_pc' = player camera, '_face' = close to the drone face, '_wide' = 3/4 view of the V.
#   USE_SHOT = True also takes 'shot showui' (only when the editor window is on screen, not minimized; it has the UI).
# Result: Saved/ClaudeSurvey/laser2/laser2_test.json, log lines 'CLAUDE| LZT'. Read only: nothing is changed or saved.
import unreal, traceback, time, socket, struct, json, os


def _safe_shot(w, cmd='shot showui'):
    # UE 5.8 bug (HANDOFF 14-22): 'shot showui' while the editor window is minimized can crash the editor later. Only when on screen.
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
        unreal.SystemLibrary.execute_console_command(w, cmd)
    else:
        unreal.log('CLAUDE| SHOT skipped (editor window minimized or not found)')
    return ok


OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/laser2'
CAPD = OUTD + '/caps'
os.makedirs(CAPD, exist_ok=True)
OUTP = OUTD + '/laser2_test.json'
try:
    USE_SHOT
except NameError:
    USE_SHOT = False
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)


def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))


def _L(*a):
    unreal.log('CLAUDE| LZT ' + ' '.join(str(x) for x in a))


S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'done': False, 'plan': [], 'events': [], 'beams': [], 'frames': [], 'last': {}, 'wins': 0, 'laser_ended': False,
     'box_n': 0, 'cap': {}, 'cap_n': 0, 'caps': [], 'info': {}}


def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]


def r3(r):
    return [round(r.roll, 1), round(r.pitch, 1), round(r.yaw, 1)]


def dist(a, b):
    return round((a - b).length(), 2)


def plan(at, kind, name):
    S['plan'].append((at, kind, name))
    S['plan'].sort(key=lambda x: x[0])


def edge(key, val):
    old = S['last'].get(key)
    S['last'][key] = val
    return old, val


def cap_comp(w, ar, key):
    if key in S['cap']:
        return S['cap'][key]
    rt = unreal.RenderingLibrary.create_render_target2d(w, 1280, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8,
                                                        unreal.LinearColor(0, 0, 0, 1), False)
    c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=ar)
    c.set_editor_property('texture_target', rt)
    c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    c.set_editor_property('capture_every_frame', False)
    c.set_editor_property('capture_on_movement', False)
    c.set_editor_property('always_persist_rendering_state', True)
    S['cap'][key] = (c, rt)
    return S['cap'][key]


def cap_at(w, ar, name, loc, rot, fov):
    c, rt = cap_comp(w, ar, 'pc' if name.endswith('_pc') else 'near')
    c.set_world_location_and_rotation(loc, rot, False, True)
    c.set_editor_property('fov_angle', fov)
    c.capture_scene()
    S['cap_n'] += 1
    fn = '%02d_%s.png' % (S['cap_n'], name)
    unreal.RenderingLibrary.export_render_target(w, rt, CAPD, fn)
    S['caps'].append(fn)


def look(frm, to):
    return unreal.MathLibrary.find_look_at_rotation(frm, to)


def geo(w, ar, dr):
    # both beams + both eyes now
    body = dr.get_editor_property('Body')
    bx = body.get_world_transform()
    eyes = [bx.transform_location(ar.get_editor_property('EyeL')), bx.transform_location(ar.get_editor_property('EyeR'))]
    out = []
    for c, e in zip((ar.get_editor_property('LaserBeam'), ar.get_editor_property('LaserBeam2')), eyes):
        loc, up, sc = c.get_world_location(), c.get_up_vector(), c.get_world_scale()
        half = sc.z * 50.0
        out.append({'vis': bool(c.is_visible()), 'start': loc - up * half, 'end': loc + up * half, 'eye': e, 'scale': sc,
                    'rot': c.get_world_rotation(), 'loc': loc})
    return out, bx


def aim_now(ar, box):
    if box:
        cb = ar.get_editor_property('CurBox')
        return cb.get_actor_location() + unreal.Vector(0, 0, 110) if cb else None
    return ar.get_editor_property('LaserTarget')


def snap_set(w, ar, dr, tag, kinds):
    gs, bx = geo(w, ar, dr)
    m = (gs[0]['eye'] + gs[1]['eye']) * 0.5
    fwd, right, up = dr.get_actor_forward_vector(), dr.get_actor_right_vector(), unreal.Vector(0, 0, 1)
    aim = gs[0]['end']
    if 'pc' in kinds:
        pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
        cap_at(w, ar, tag + '_pc', pcm.get_camera_location(), pcm.get_camera_rotation(), pcm.get_fov_angle())
    if 'face' in kinds:
        frm = m + fwd * 650.0 + right * 300.0 - up * 60.0
        cap_at(w, ar, tag + '_face', frm, look(frm, m - up * 40.0), 45.0)
    if 'wide' in kinds:
        mid = (m + aim) * 0.5
        frm = mid + right * 1500.0 + up * 200.0
        cap_at(w, ar, tag + '_wide', frm, look(frm, mid), 60.0)
    if USE_SHOT:
        _safe_shot(w)


def _stop(msg):
    if S['done']:
        return
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    S['cap'] = {}
    for r in S['beams']:
        r.pop('first_start', None)
        r.pop('first_eye', None)
    res = {'msg': msg, 'info': S['info'], 'beams': S['beams'], 'events': S['events'], 'caps': S['caps'], 'frames': S['frames']}
    errs = [b for b in S['beams'] if b.get('max_start_err', 0) > 3.0 or max(b.get('end_err') or [0, 0]) > 3.0
            or not all(b.get('both_on', [False, False]))]
    res['summary'] = {'beam_events': len(S['beams']), 'bad': len(errs),
                      'max_start_err': max([b.get('max_start_err', 0) for b in S['beams']] or [0]),
                      'max_drift': max([b.get('max_drift', 0) for b in S['beams']] or [0])}
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False)
    _L('stop:', msg, 'summary', json.dumps(res['summary']), 'caps', len(S['caps']))


def anim_name(b):
    try:
        a = b.get_editor_property('SkeletalMesh').get_anim_instance().get_animation_asset()
        return a.get_name() if a else ''
    except Exception:
        return 'ERR'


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
            sw.get_editor_property('CameraPanel').get_editor_property('CameraView').set_render_opacity(0.0)
        except Exception:
            sw.get_editor_property('CameraPanel').set_render_opacity(0.0)
        t = round(now - S['t0'], 3)
        if not S['info']:
            S['info'] = {'EyeL': v3(ar.get_editor_property('EyeL')), 'EyeR': v3(ar.get_editor_property('EyeR')),
                         'LaserWidth': ar.get_editor_property('LaserWidth'),
                         'beam2': ar.get_editor_property('LaserBeam2').get_name() if ar.get_editor_property('LaserBeam2') else None}
            _L('info', json.dumps(S['info']))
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
        if now - S['tp_t'] > 200:
            _stop('timeout')
            return
        dr = ar.get_editor_property('Drone')
        if dr is None:
            return
        won = bool(ar.get_editor_property('WindOn'))
        wcount = ar.get_editor_property('WindCount')
        wins = ar.get_editor_property('WindWins')
        lon = bool(ar.get_editor_property('LaserOn'))
        shot = ar.get_editor_property('LaserShot')
        hits = ar.get_editor_property('LaserHits')
        blane = b.get_editor_property('CurrentLane')
        warn = ar.get_editor_property('LaserWarn')
        gs, bx = geo(w, ar, dr)
        vis = gs[0]['vis'] or gs[1]['vis']
        o, n = edge('won', won)
        if n and not o:
            S['events'].append([t, 'wind_on', wcount])
            if wcount == 1:
                plan(now + 0.35, 'osc', 'squatdown')
        if wins > S['wins']:
            S['wins'] = wins
            S['events'].append([t, 'wind_win', wcount])
            plan(now + 0.6, 'osc', 'squatup')
        o, n = edge('lon', lon)
        if n and not o:
            S['events'].append([t, 'laser_on', v3(dr.get_actor_location()), r3(dr.get_actor_rotation())])
        if o and not n:
            S['events'].append([t, 'laser_off', 'hits', hits])
            S['laser_ended'] = True
        o, n = edge('wvis', bool(warn.is_visible()))
        if n and not o:
            S['events'].append([t, 'warn_on', shot, v3(warn.get_world_location()), 'blane', blane])
            if shot == 2:
                plan(now + 0.5, 'stretch', '1')
            elif shot == 3:
                plan(now + 0.6, 'stretch', '-1')
        box = S['laser_ended'] and not lon
        tag = ('bx%d' % (S['box_n'] + 1)) if box else ('l%d' % shot)
        o, n = edge('vis', vis)
        if n and not o:
            aim = aim_now(ar, box)
            rec = {'t': t, 'tag': tag, 'box': box, 'shot': shot, 'blane': blane, 'hits': hits,
                   'drone': v3(dr.get_actor_location()), 'drone_rot': r3(dr.get_actor_rotation()), 'body_loc': v3(bx.translation),
                   'both_on': [gs[0]['vis'], gs[1]['vis']], 'aim': v3(aim) if aim else None,
                   'eyes': [v3(gs[0]['eye']), v3(gs[1]['eye'])], 'starts': [v3(gs[0]['start']), v3(gs[1]['start'])],
                   'ends': [v3(gs[0]['end']), v3(gs[1]['end'])], 'scale': [v3(gs[0]['scale']), v3(gs[1]['scale'])],
                   'start_err': [dist(gs[0]['start'], gs[0]['eye']), dist(gs[1]['start'], gs[1]['eye'])],
                   'end_err': [dist(gs[0]['end'], aim), dist(gs[1]['end'], aim)] if aim else None,
                   'eye_gap': dist(gs[0]['eye'], gs[1]['eye']), 'max_start_err': 0.0, 'max_drift': 0.0, 'frames': 0,
                   'first_start': [gs[0]['start'], gs[1]['start']], 'first_eye': [gs[0]['eye'], gs[1]['eye']]}
            try:
                rec['beams_on_var'] = bool(ar.get_editor_property('BeamsOn'))
                rec['beam_aim_var'] = v3(ar.get_editor_property('BeamAim'))
            except Exception:
                pass
            S['beams'].append(rec)
            _L('beam on', tag, 'start_err', rec['start_err'], 'end_err', rec['end_err'], 'both', rec['both_on'], 'eye_gap', rec['eye_gap'])
            if tag in ('l1', 'bx1'):
                plan(now + 0.04, 'snap', tag + '|pc,face,wide')
            elif tag == 'l2':
                plan(now + 0.36, 'snap', tag + 'late|face,pc')
            elif tag == 'l3':
                plan(now + 0.04, 'snap', tag + '|pc')
            if box:
                S['box_n'] += 1
        if o and not n:
            last = S['beams'][-1] if S['beams'] else {}
            S['events'].append([t, 'beams_off', last.get('tag'), 'hits', hits])
            if last.get('box'):
                plan(now + 1.2, 'end', '')
        if vis and S['beams']:
            rec = S['beams'][-1]
            se = [dist(gs[i]['start'], gs[i]['eye']) for i in (0, 1)]
            drift = [dist(gs[i]['eye'], rec['first_eye'][i]) for i in (0, 1)]
            rec['max_start_err'] = max(rec['max_start_err'], max(se))
            rec['max_drift'] = max(rec['max_drift'], max(drift))
            rec['frames'] += 1
            if gs[0]['vis'] != gs[1]['vis']:
                S['events'].append([t, 'MISMATCH', rec['tag'], gs[0]['vis'], gs[1]['vis']])
            S['frames'].append([t, rec['tag'], se, drift, v3(dr.get_actor_location()), round(r3(dr.get_actor_rotation())[2], 1)])
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name = item[1], item[2]
            if kind == 'snap':
                tg, kinds = name.split('|')
                snap_set(w, ar, dr, tg, kinds.split(','))
                _L('snap', tg, kinds, 'anim', anim_name(b), 'lane', blane)
            elif kind == 'osc':
                osc('/jelly/' + name, 1)
                S['events'].append([t, 'osc', name])
            elif kind == 'stretch':
                osc('/jelly/stretch', int(name))
                S['events'].append([t, 'osc_stretch', int(name), 'blane', blane])
            elif kind == 'end':
                _stop('done')
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')


S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
