# pie_boss_exit_test.py - PIE auto test for boss step 4-6: drone crash pose + ending (door, bunny run, camera shots, black fade, stage clear)
# (2026-11-22, HANDOFF.md 14-25)
# How: StartPIE on L_MainStage (throttle off: Default__EditorPerformanceSettings bThrottleCPUWhenNotForeground false), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss_exit_test.py',encoding='utf-8').read())
#   It stops by itself (about 70 s); then StopPIE and throttle back to true.
# Flow: BeginMainStage -> warmup (hipcircle x5) -> run -> DebugJumpToBoss -> intro -> 0.3 s after the HP bar is in (Phase 1):
#   drone put on StunPos facing the bunny -> DroneDefeated called directly (the punch itself is covered by pie_boss_attack_test.py)
#   -> crash (pop, fall, bounce, settle) -> victory -> ExitSequence -> stage clear. (StartWind 2 s after Phase 1 finds InputOn false.)
# Ending shots are told apart by where ExitCam stands (ShotBLoc = door shot, ShotALoc, ShotCLoc); pictures door_*, shotA_*, shotC_*.
# Checks: drone hull (Saved/ClaudeSurvey/b46/drone_verts.json -> HULL below, actor-local) lowest points vs floor traces at the rest pose,
#   bunny feet vs floor/stairs traces while running, camera/view target/fade/door/light/widget states every 0.05 s.
# Result: Saved/ClaudeSurvey/b46/exit_test.json, log lines 'CLAUDE| BEX'. The webcam picture is made transparent.
# Pictures: 'shot showui' -> Saved/Screenshots/WindowsEditor/ (only when the editor window is on screen, HANDOFF 14-22).
import unreal, traceback, time, socket, struct, json, os
HULL = [[-63.25,23.65,57.7],[84.8,7.05,13.0],[85.9,11.35,8.3],[84.8,-9.4,12.85],[4.5,18.6,82.25],[0.35,18.25,82.45],[63.65,-2.6,-82.7],[63.6,2.55,-82.65],[84.65,-7.25,13.45],[-64.75,20.9,-33.2],[-64.75,3.0,-33.25],[55.2,-25.8,63.4],[-5.15,15.35,80.85],[76.85,-36.8,-48.7],[-64.6,3.65,-33.4],[67.55,-4.55,-82.55],[86.2,0.6,7.95],[-64.8,-21.7,-33.25],[-64.6,-21.55,-33.45],[42.2,15.4,78.15],[42.45,-0.05,78.25],[42.1,-10.1,78.4],[42.3,16.35,77.85],[41.6,16.0,78.2],[87.0,-7.4,-13.4],[16.4,18.65,81.25],[19.35,17.7,81.15],[-61.65,24.3,-34.6],[-64.65,22.45,-33.3],[-64.4,22.0,-33.55],[-62.5,24.5,-34.05],[73.25,-5.3,-79.45],[73.2,-3.8,-80.35],[73.0,-3.95,-80.65],[72.7,-3.9,-80.85],[72.7,-2.35,-81.4],[72.5,-0.9,-81.75],[73.0,-1.35,-81.45],[72.85,0.3,-81.7],[72.95,3.15,-81.15],[73.15,2.5,-81.05],[73.1,5.25,-79.8],[72.55,4.1,-80.9],[10.85,22.25,-65.75],[20.85,15.35,81.05],[21.0,-15.4,81.05],[62.45,4.85,-82.6],[77.35,42.85,-43.8],[75.0,-12.75,45.2],[75.15,4.65,45.25],[75.0,14.3,44.9],[43.8,-15.55,77.4],[12.0,-18.6,81.7],[18.85,-17.9,81.25],[19.95,7.9,81.2],[0.05,2.95,82.45],[-64.8,22.2,-33.1],[-64.55,-22.05,-33.5],[-61.75,-23.85,-34.65],[86.1,-3.85,8.25],[86.2,-5.45,7.85],[-29.7,-13.95,-55.65],[10.9,-21.85,-65.8],[-58.95,7.4,59.8],[86.95,-7.4,-13.7],[87.0,7.25,-13.8],[87.0,7.25,-13.45],[-58.45,-5.65,59.9],[44.2,15.4,77.25],[51.85,-15.4,-78.25],[84.7,-0.55,13.5],[84.65,9.25,13.25],[85.95,-11.35,8.15],[-62.4,24.8,58.05],[-63.05,24.95,57.75],[-62.65,-24.95,57.9],[51.2,-4.5,-82.6],[67.35,4.55,-82.6],[52.25,15.65,-78.25],[-29.9,14.2,-55.55],[-29.6,14.4,-55.6],[0.4,-18.25,82.45],[63.8,-4.65,-82.6],[51.1,4.65,-82.65],[-5.25,-15.45,80.8],[-29.65,-10.65,-55.7],[62.45,-5.2,-82.4],[50.7,-4.25,-82.5],[85.95,11.3,7.85],[-29.8,-12.75,-55.6],[39.55,-16.15,78.5],[42.2,-15.5,78.15],[44.1,-15.45,77.25],[-29.7,13.3,-55.7],[11.05,-22.2,-65.75],[72.35,0.35,-81.85],[78.85,27.4,29.6],[-76.1,-152.1,27.65],[-77.3,-147.35,40.6],[-96.25,-116.15,16.3],[-97.65,-113.8,37.85],[-96.35,-112.35,16.2],[-72.55,-151.4,19.25],[-37.85,-149.35,41.6],[-47.25,-152.3,41.45],[-58.1,-153.1,41.2],[-53.3,-153.7,40.85],[-99.3,-114.65,21.55],[-73.25,-148.75,15.7],[-73.45,-146.9,13.0],[-81.9,-148.55,22.85],[-82.25,-148.15,36.55],[-86.45,-144.6,36.55],[-86.9,-144.15,22.4],[-89.85,-140.95,22.35],[-90.55,-139.95,36.35],[-91.8,-138.4,24.75],[-93.5,-135.55,21.9],[-94.95,-132.95,21.9],[-96.7,-129.0,36.1],[-92.8,-130.65,39.65],[-97.7,-125.8,21.8],[-97.35,-127.7,29.25],[-98.3,-124.05,36.05],[-99.25,-119.9,35.85],[-99.0,-119.8,21.55],[-99.7,-114.4,35.55],[-96.35,-114.75,16.25],[-93.15,-119.35,12.05],[-91.5,-125.6,12.15],[-86.5,-135.2,12.45],[-79.85,-142.4,12.7],[-69.4,-154.8,23.1],[-73.3,-153.4,23.05],[-72.5,-153.75,26.1],[-61.85,-156.3,37.15],[-62.05,-153.7,40.15],[-66.45,-155.35,37.2],[-69.9,-154.55,27.9],[-79.15,-150.05,37.0],[-79.55,-150.1,25.95],[-76.6,-151.8,23.05],[-93.1,-126.05,14.8],[-94.8,-114.2,13.95],[-63.35,-152.0,41.1],[-70.85,-150.35,40.8],[-70.55,-154.0,37.35],[-73.6,-153.05,37.05],[-78.15,-148.1,39.5],[-82.65,-145.45,39.05],[-78.05,-146.9,40.55],[-81.6,-144.25,40.4],[-87.35,-139.05,40.1],[-93.75,-135.25,36.2],[-90.15,-134.75,40.0],[-95.65,-120.7,39.55],[-94.4,-125.7,39.65],[-58.15,-154.0,40.4],[-58.0,-156.85,37.25],[-72.55,151.4,19.25],[-73.3,153.4,23.05],[-78.15,148.1,39.5],[-97.65,113.8,37.85],[-96.25,116.15,16.3],[-99.7,114.4,35.55],[-47.25,152.3,41.45],[-58.1,153.1,41.2],[-53.3,153.7,40.85],[-96.35,114.75,16.25],[-96.35,112.35,16.2],[-58.0,156.85,37.25],[-73.25,148.75,15.7],[-81.9,148.55,22.85],[-82.25,148.15,36.55],[-79.55,150.1,25.95],[-86.45,144.6,36.55],[-86.9,144.15,22.4],[-89.85,140.95,22.35],[-91.8,138.4,24.75],[-93.75,135.25,36.2],[-93.5,135.55,21.9],[-94.95,132.95,21.9],[-97.35,127.7,29.25],[-99.25,119.9,35.85],[-97.7,125.8,21.8],[-99.0,119.8,21.55],[-99.3,114.65,21.55],[-93.15,119.35,12.05],[-91.5,125.6,12.15],[-86.5,135.2,12.45],[-79.85,142.4,12.7],[-73.45,146.9,13.0],[-69.4,154.8,23.1],[-72.5,153.75,26.1],[-61.85,156.3,37.15],[-66.45,155.35,37.2],[-69.9,154.55,27.9],[-76.1,152.1,27.65],[-79.15,150.05,37.0],[-76.6,151.8,23.05],[-93.1,126.05,14.8],[-94.8,114.2,13.95],[-37.85,149.35,41.6],[-58.15,154.0,40.4],[-81.6,144.25,40.4],[-78.05,146.9,40.55],[-77.3,147.35,40.6],[-82.65,145.45,39.05],[-73.6,153.05,37.05],[-70.85,150.35,40.8],[-70.55,154.0,37.35],[-63.35,152.0,41.1],[-62.05,153.7,40.15],[-87.35,139.05,40.1],[-90.55,139.95,36.35],[-90.15,134.75,40.0],[-92.8,130.65,39.65],[-95.65,120.7,39.55],[-98.3,124.05,36.05],[-96.7,129.0,36.1],[-94.4,125.7,39.65],[65.7,-158.9,19.35],[69.2,-153.0,19.35],[65.35,-155.1,-10.55],[76.85,-139.2,15.0],[59.5,-166.35,18.75],[68.95,-152.5,-7.2],[27.95,-180.85,-0.6],[11.85,-174.8,-4.95],[55.7,-169.75,18.3],[68.15,-161.1,15.45],[71.2,-150.85,18.0],[75.35,-146.35,15.15],[73.55,-142.95,18.1],[60.0,-164.85,19.35],[55.2,-168.65,19.25],[51.55,-172.1,18.65],[49.25,-172.6,19.15],[39.1,-175.75,19.0],[32.55,-177.3,18.35],[53.3,-172.55,-3.9],[69.55,-146.35,-10.55],[71.15,-141.3,-10.5],[77.4,-137.1,5.75],[76.15,-145.65,5.6],[72.85,-153.1,15.3],[70.85,-157.1,15.4],[70.95,-158.1,0.7],[73.9,-151.95,0.5],[75.8,-146.7,0.4],[77.1,-140.35,0.15],[27.4,-177.6,17.9],[17.35,-173.0,-11.5],[24.3,-175.05,-11.3],[30.85,-175.55,-11.0],[40.35,-174.35,-10.7],[46.8,-171.75,-10.75],[52.0,-168.9,-10.65],[-3.2,-157.3,-12.25],[3.95,-165.1,-12.0],[10.9,-169.95,-11.7],[36.85,-174.95,-10.95],[59.25,-162.9,-10.55],[23.65,-180.35,-0.65],[15.25,-178.45,-0.75],[11.05,-176.95,-0.85],[20.55,-179.75,2.6],[23.05,-180.25,4.6],[23.35,-180.05,14.35],[18.45,-179.05,14.4],[14.65,-178.2,4.4],[53.85,-173.95,-1.15],[49.0,-176.0,-1.65],[47.15,-177.85,0.05],[53.9,-174.65,0.1],[60.2,-170.35,0.4],[55.25,-173.4,15.15],[66.45,-164.1,0.7],[66.25,-160.45,-3.7],[59.5,-170.3,15.3],[64.1,-165.95,15.3],[49.5,-176.25,15.15],[45.85,-174.75,18.2],[45.15,-177.95,14.9],[40.65,-179.45,9.4],[33.5,-180.4,14.65],[27.55,-180.65,14.5],[37.65,-180.2,-0.1],[30.8,-180.9,-0.25],[11.05,176.95,-0.85],[55.25,173.4,15.15],[65.7,158.9,19.35],[69.2,153.0,19.35],[65.35,155.1,-10.55],[76.85,139.2,15.0],[27.95,180.85,-0.6],[11.85,174.8,-4.95],[53.3,172.55,-3.9],[71.15,141.3,-10.5],[68.95,152.5,-7.2],[55.7,169.75,18.3],[59.5,170.3,15.3],[64.1,165.95,15.3],[68.15,161.1,15.45],[70.85,157.1,15.4],[71.2,150.85,18.0],[75.35,146.35,15.15],[73.55,142.95,18.1],[59.5,166.35,18.75],[60.0,164.85,19.35],[55.2,168.65,19.25],[51.55,172.1,18.65],[39.1,175.75,19.0],[32.55,177.3,18.35],[27.4,177.6,17.9],[77.4,137.1,5.75],[76.15,145.65,5.6],[72.85,153.1,15.3],[70.95,158.1,0.7],[77.1,140.35,0.15],[73.9,151.95,0.5],[75.8,146.7,0.4],[10.9,169.95,-11.7],[24.3,175.05,-11.3],[30.85,175.55,-11.0],[36.85,174.95,-10.95],[40.35,174.35,-10.7],[52.0,168.9,-10.65],[59.25,162.9,-10.55],[-3.2,157.3,-12.25],[3.95,165.1,-12.0],[17.35,173.0,-11.5],[46.8,171.75,-10.75],[69.55,146.35,-10.55],[23.65,180.35,-0.65],[15.25,178.45,-0.75],[20.55,179.75,2.6],[23.05,180.25,4.6],[23.35,180.05,14.35],[18.45,179.05,14.4],[14.65,178.2,4.4],[49.0,176.0,-1.65],[47.15,177.85,0.05],[53.9,174.65,0.1],[60.2,170.35,0.4],[66.45,164.1,0.7],[66.25,160.45,-3.7],[49.5,176.25,15.15],[45.85,174.75,18.2],[49.25,172.6,19.15],[45.15,177.95,14.9],[40.65,179.45,9.4],[33.5,180.4,14.65],[27.55,180.65,14.5],[37.65,180.2,-0.1],[30.8,180.9,-0.25],[53.85,173.95,-1.15]]
def _safe_shot(w, cmd='shot showui'):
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
OUTD = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/') + 'Saved/ClaudeSurvey/b46'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/exit_test.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| BEX ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None, 'setup': None,
     'done': False, 'plan': [], 'shots': [], 'events': [], 'log': [], 'last': {}, 'next_log': 0.0, 'def_t': None, 'crash': None, 'feet': []}
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
def r3(r):
    return [round(r.roll, 1), round(r.pitch, 1), round(r.yaw, 1)]
def plan(at, kind, name):
    S['plan'].append((at, kind, name))
    S['plan'].sort(key=lambda x: x[0])
def edge(key, val):
    old = S['last'].get(key)
    S['last'][key] = val
    return old, val
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'msg': msg, 'shots': S['shots'], 'events': S['events'], 'log': S['log'], 'crash': S['crash'], 'feet': S['feet']}, f, ensure_ascii=False)
    _L('stop:', msg, 'shots', len(S['shots']), 'events', len(S['events']), 'log', len(S['log']))
def floor_z(w, x, y, z0, ignore):
    hit = unreal.SystemLibrary.line_trace_single(w, unreal.Vector(x, y, z0 + 150.0), unreal.Vector(x, y, z0 - 400.0),
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignore, unreal.DrawDebugTrace.NONE, True)
    hit = hit[1] if isinstance(hit, tuple) else hit
    if hit is None:
        return None, None
    t = hit.to_tuple()
    if not t[0]:
        return None, None
    return t[4].z, (t[9].get_name() if t[9] else None)
def crash_check(w, dr, ar):
    # lowest hull points of the drone (world) vs the floor under each of them
    xf = dr.get_actor_transform()
    pts = [unreal.MathLibrary.transform_location(xf, unreal.Vector(*p)) for p in HULL]
    pts.sort(key=lambda p: p.z)
    ign = [dr, ar]
    rows = []
    for p in pts[:12]:
        fz, nm = floor_z(w, p.x, p.y, p.z, ign)
        rows.append([v3(p), None if fz is None else round(fz, 1), nm, None if fz is None else round(p.z - fz, 1)])
    ys = [p.y for p in pts]
    return {'drone': v3(dr.get_actor_location()), 'rot': r3(dr.get_actor_rotation()), 'lowest': rows,
            'min_clear': min([r[3] for r in rows if r[3] is not None] or [None]), 'y_max': round(max(ys), 1), 'y_min': round(min(ys), 1),
            'tick': dr.is_actor_tick_enabled(), 'hover_rel': [v3(dr.get_editor_property('HoverRoot').get_editor_property('relative_location')),
                                                             r3(dr.get_editor_property('HoverRoot').get_editor_property('relative_rotation'))]}
def anim_state(b):
    m = b.get_editor_property('SkeletalMesh')
    an = ''
    try:
        a = m.get_anim_instance().get_animation_asset()
        an = a.get_name() if a else ''
    except Exception:
        an = 'ERR'
    return an, m.get_position(), m.get_play_rate()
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
            try:
                sw.get_editor_property('CameraPanel').set_render_opacity(0.0)
            except Exception:
                pass
        t = round(now - S['t0'], 3)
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
        if now - S['tp_t'] > 110:
            _stop('timeout')
            return
        dr = ar.get_editor_property('Drone')
        if dr is None:
            return
        phase = ar.get_editor_property('Phase')
        stun = ar.get_editor_property('StunMode')
        down = bool(ar.get_editor_property('DroneDown'))
        exit_on = bool(ar.get_editor_property('ExitOn'))
        track = bool(ar.get_editor_property('CamTrack'))
        scw = ar.get_editor_property('StageClearWidget')
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
        vt = pc.get_view_target() if pc else None
        vtn = vt.get_class().get_name() if vt else None
        try:
            fade = round(pcm.get_editor_property('fade_amount'), 2)
        except Exception:
            fade = None
        an, pos, rate = anim_state(b)
        bl = b.get_actor_location()
        # ---- setup: dizzy drone with 1 HP as soon as the HP bar is in
        o, n = edge('phase', phase)
        if o is not None and o != n and n == 1 and S['setup'] is None:
            S['setup'] = now
            S['events'].append([t, 'phase1', 'input', bool(ar.get_editor_property('InputOn'))])
            plan(now + 0.3, 'setup', '')
        # ---- edges
        o, n = edge('anim', an)
        if o != n:
            S['events'].append([t, 'anim', an, round(pos, 2), round(rate, 2), v3(bl)])
        o, n = edge('stun', stun)
        if o is not None and o != n:
            S['events'].append([t, 'stun_mode', o, n, v3(dr.get_actor_location()), 'hp', ar.get_editor_property('DroneHP')])
        o, n = edge('down', down)
        if n and not o:
            S['def_t'] = now
            S['events'].append([t, 'drone_down', v3(dr.get_actor_location()), r3(dr.get_actor_rotation())])
            plan(now + 0.25, 'shot', 'crash_pop')
            plan(now + 0.78, 'shot', 'crash_impact')
            plan(now + 1.5, 'crash', '')
            plan(now + 1.55, 'shot', 'crash_rest')
            plan(now + 2.6, 'shot', 'victory')
        o, n = edge('exit', exit_on)
        if n and not o:
            S['events'].append([t, 'exit_on', v3(bl), 'door', str(ar.get_editor_property('ExitDoorActor'))[:80]])
            plan(now + 0.35, 'shot', 'exit_line')
        o, n = edge('vt', vtn)
        if o is not None and o != n:
            S['events'].append([t, 'view_target', o, n, v3(pcm.get_camera_location()), r3(pcm.get_camera_rotation()), round(pcm.get_fov_angle(), 1)])
        o, n = edge('track', track)
        if o is not None and o != n:
            S['events'].append([t, 'track', n])
        # which ending shot: ExitCam standing on ShotBLoc (door), ShotALoc or ShotCLoc
        shot = None
        if vtn == 'BP_BossArena_C':
            cl = ar.get_editor_property('ExitCam').get_world_location()
            for nm_, var_ in (('door', 'ShotBLoc'), ('A', 'ShotALoc'), ('C', 'ShotCLoc')):
                sv_ = ar.get_editor_property(var_)
                if (cl - sv_).length() < 2.0:
                    shot = nm_
        o, n = edge('shot', shot)
        if o != n and n is not None:
            S['events'].append([t, 'shot_' + n, v3(pcm.get_camera_location()), r3(pcm.get_camera_rotation()), round(pcm.get_fov_angle(), 1), v3(bl)])
            if n == 'door':
                plan(now + 0.1, 'shot', 'door_0')
                plan(now + 0.6, 'shot', 'door_1')
                plan(now + 1.15, 'shot', 'door_2')
            elif n == 'A':
                plan(now + 0.15, 'shot', 'shotA_1')
                plan(now + 0.9, 'shot', 'shotA_2')
                plan(now + 1.7, 'shot', 'shotA_3')
            elif n == 'C':
                plan(now + 0.15, 'shot', 'shotC_1')
                plan(now + 0.75, 'shot', 'shotC_2')
                plan(now + 1.3, 'shot', 'shotC_3')
                plan(now + 1.65, 'shot', 'shotC_4')
        o, n = edge('fade', None if fade is None else fade > 0.05)
        if o is not None and o != n:
            S['events'].append([t, 'fade', n, fade])
        o, n = edge('scw', scw is not None)
        if n and not o:
            S['events'].append([t, 'stage_clear', scw.is_in_viewport() if scw else None, 'gm_shown', gm.get_editor_property('GameOverShown'),
                                'gm_widget_is_it', gm.get_editor_property('GameOverWidget') == scw, 'mouse', pc.get_editor_property('show_mouse_cursor'),
                                'passed', scw.get_editor_property('Passed'), 'progress', scw.get_editor_property('Progress'),
                                'wind', scw.get_editor_property('WindLeft'), scw.get_editor_property('WindTotal'), 'sub_opacity', round(sw.get_render_opacity(), 2)])
            plan(now + 0.2, 'shot', 'clear_0')
            plan(now + 1.2, 'shot', 'clear_1')
            plan(now + 2.6, 'shot', 'clear_2')
            plan(now + 3.2, 'end', '')
        # ---- log (from the defeat on, every 0.05 s)
        if S['def_t'] and now >= S['next_log']:
            S['next_log'] = now + 0.05
            hg = ar.get_editor_property('DoorHinge'); lt = ar.get_editor_property('DoorLight'); smk = ar.get_editor_property('BoxSmoke')
            row = [t, round(now - S['def_t'], 2), v3(dr.get_actor_location()), r3(dr.get_actor_rotation()), int(exit_on),
                   round(ar.get_editor_property('DoorT'), 2), round(hg.get_world_rotation().yaw, 1), round(lt.get_editor_property('intensity'), 1),
                   v3(bl), int(b.is_actor_tick_enabled()), an[:14], round(pos, 2), round(rate, 2), vtn, v3(pcm.get_camera_location()),
                   r3(pcm.get_camera_rotation()), round(pcm.get_fov_angle(), 1), fade, int(track), shot, v3(smk.get_world_location()), int(smk.is_active())]
            S['log'].append(row)
            if exit_on and not b.is_actor_tick_enabled() and scw is None:
                fz, nm = floor_z(w, bl.x, bl.y, bl.z, [b, ar])
                if fz is not None:
                    S['feet'].append([t, v3(bl), round(fz, 1), nm, round(bl.z - fz, 1)])
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name = item[1], item[2]
            if kind == 'shot':
                _safe_shot(w)
                S['shots'].append([name, t, an, round(pos, 2), v3(bl), vtn, fade])
                _L('shot', name, an, round(pos, 2), v3(bl), vtn, fade)
            elif kind == 'osc':
                osc('/jelly/' + name, 1)
                S['events'].append([t, 'osc', name, 'att', bool(ar.get_editor_property('AttackOn'))])
            elif kind == 'setup':
                # the drone where the punches leave it (StunPos, facing the bunny), then the HP-0 event itself
                # (non instance-editable variables like StunMode cannot be set from Python on a level actor)
                dr.set_actor_location_and_rotation(ar.get_editor_property('StunPos'), unreal.Rotator(roll=0.0, pitch=0.0, yaw=180.0), False, True)
                S['events'].append([t, 'setup', v3(dr.get_actor_location()), 'bunny', v3(bl), 'input', bool(ar.get_editor_property('InputOn'))])
                ar.call_method('DroneDefeated')
            elif kind == 'crash':
                S['crash'] = crash_check(w, dr, ar)
                _L('crash', json.dumps(S['crash'])[:600])
            elif kind == 'end':
                _stop('done')
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
