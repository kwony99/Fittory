# pie_boss_knock_test.py - Play test: the bunny after a failed wind (12/15 오후 3, HANDOFF 69). Changes nothing.
#   L_MainStage open, throttle off (pie_sound_test.py SNT='pre'), StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_boss_knock_test.py',encoding='utf-8').read(), {'RUN': 'fail'})
#   RUN='fail': no squat -> the first wind fails -> watch the knockdown, the slow get-up, the walk home, the next attack (laser)
#   RUN='skip': the same, then SkipKey (Ctrl+Space event) SKIP_AT s after the fail (the bunny is still down) -> the late
#               PlayKnockDown nodes must not play the victory / idle anim backwards
# t = game seconds after WindFails went up (WindFail ran). Every frame: bunny anim, its position and play rate, InputOn, Returning,
# bunny X / Z. Pictures (SceneCapture from the player camera, game paused for it) at CAPS s -> Saved/ClaudeSurvey/knock/k_<RUN>_<ms>.png
# User 15:00 12/15: "바람 공격에서 버니가 버티지 못하고 뒤로 쓰러지고 나서 너무 빠르게 후다닥 일어나서 돌아와. 천천히 일어나게."
# Checks (RUN='fail'):
#   knock_starts   Boss_KnockDown_V3 plays forward within 0.3 s
#   hold           the bunny lies still (rate 0) for >= 0.45 s, starting 1.3 ~ 1.8 s
#   slow_rise      getting up (KnockDown played backwards) at |rate| <= 0.8 and it takes >= 2.0 s
#   up_then_walk   the walk home (Boss_Walk_V3) starts after the get-up ended (position <= 0.15) and >= 0.2 s later
#   walk_late      the walk starts >= 4.5 s after the fail (it was about 3.6 s)
#   input_back     InputOn comes back on at the walk (+-0.3 s), never while the bunny is still down
#   loop_goes_on   the next attack (laser) still comes
# Checks (RUN='skip'):
#   skip_no_back   from SKIP_AT + 0.4 s to +4 s the bunny's anim never plays backwards (rate >= 0)
#   skip_defeated  the drone is down
# Result: Saved/ClaudeSurvey/knock/knock_<RUN>.json, log 'CLAUDE| BKT'
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/knock'
os.makedirs(OUTD, exist_ok=True)
try:
    RUN
except NameError:
    RUN = 'fail'
try:
    CAPS
except NameError:
    CAPS = [0.8, 1.7, 2.6, 3.4, 4.2, 4.9] if RUN == 'fail' else []
try:
    SKIP_AT
except NameError:
    SKIP_AT = 1.0
KNOCK, WALK = 'Boss_KnockDown_V3', 'Boss_Walk_V3'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| BKT ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips': 0, 'next_hip': 0.0, 'run_t': None, 'tp_t': None,
     'g0': None, 'fails0': None, 'fail_g': None, 'laser': None, 'skip': False, 'done': False, 'cap': None, 'rows': [], 'events': [],
     'err': None, 'caps': list(CAPS), 'paused': 0}
def prop(o, n, default=None):
    try:
        return o.get_editor_property(n)
    except Exception:
        return default
def anim_state(b):
    m = b.get_editor_property('SkeletalMesh')
    an = ''
    try:
        a = m.get_anim_instance().get_animation_asset()
        an = a.get_name() if a else ''
    except Exception:
        an = 'ERR'
    return an, round(m.get_position(), 3), round(m.get_play_rate(), 3)
def ev(name, t):
    S['events'].append([name, t]); _L('event', name, t)
def make_checks():
    ck = {}
    R = S['rows']
    if S['fail_g'] is None or not R:
        return {'reached': 'FAIL (no wind fail)'}
    if RUN == 'skip':
        late = [r for r in R if SKIP_AT + 0.4 <= r['t'] <= SKIP_AT + 4.0]
        back = [r for r in late if r['rate'] < 0]
        ck['skip_no_back'] = ('PASS' if late and not back else 'FAIL') + ' rows %d, backwards %s' % (len(late), back[:2])
        ck['skip_defeated'] = ('PASS' if any(r['down'] for r in R) else 'FAIL') + ''
        return ck
    first = [r for r in R if r['t'] <= 0.3 and r['anim'] == KNOCK and r['rate'] > 0]
    ck['knock_starts'] = ('PASS' if first else 'FAIL') + ' %s' % (R[:2],)
    # hold: longest run of rows with KNOCK and rate 0
    best, cur = None, None
    for r in R:
        if r['anim'] == KNOCK and r['rate'] == 0:
            cur = [cur[0], r['t']] if cur else [r['t'], r['t']]
            if best is None or cur[1] - cur[0] > best[1] - best[0]:
                best = list(cur)
        else:
            cur = None
    ok = best is not None and best[1] - best[0] >= 0.45 and 1.3 <= best[0] <= 1.8
    ck['hold'] = ('PASS' if ok else 'FAIL') + ' still %s' % best
    rise = [r for r in R if r['anim'] == KNOCK and r['rate'] < 0]
    if rise:
        # the get-up = from the first backwards row until the anim is back at its start (it may then sit at 0 until the walk)
        r0 = rise[0]['t']
        top = [r['t'] for r in rise if r['pos'] <= 0.15]
        r1 = top[0] if top else rise[-1]['t']
        rates = sorted(set(r['rate'] for r in rise))
        ck['slow_rise'] = ('PASS' if top and all(abs(v) <= 0.8 for v in rates) and r1 - r0 >= 2.0 else 'FAIL') + \
            ' rates %s from %.2f, up at %.2f (%.2f s)' % (rates, r0, r1, r1 - r0)
    else:
        ck['slow_rise'] = 'FAIL no backwards rows'
    walk = [r for r in R if r['anim'] == WALK]
    if walk and rise:
        w0 = walk[0]['t']
        up = [r for r in rise if r['pos'] <= 0.15]
        up_t = up[0]['t'] if up else None
        ck['up_then_walk'] = ('PASS' if up_t is not None and w0 - up_t >= 0.2 else 'FAIL') + ' up at %s, walk at %.2f' % (up_t, w0)
        ck['walk_late'] = ('PASS' if w0 >= 4.5 else 'FAIL') + ' walk at %.2f' % w0
        on = [r['t'] for r in R if r['input']]
        on_t = on[0] if on else None
        ck['input_back'] = ('PASS' if on_t is not None and abs(on_t - w0) <= 0.3 and (up_t is None or on_t >= up_t) else 'FAIL') + \
            ' input on at %s, walk %.2f, up %s' % (on_t, w0, up_t)
    else:
        ck['up_then_walk'] = ck['walk_late'] = ck['input_back'] = 'FAIL no walk (or no get-up) rows'
    ck['loop_goes_on'] = ('PASS' if S['laser'] is not None else 'FAIL') + ' laser at %s' % S['laser']
    return ck
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    try:
        checks = make_checks()
    except Exception:
        checks = {'error': traceback.format_exc()}
    npass = sum(1 for v in checks.values() if str(v).startswith('PASS'))
    with open(OUTD + '/knock_%s.json' % RUN, 'w', encoding='utf-8') as f:
        json.dump({'run': RUN, 'msg': msg, 'err': S['err'], 'checks': checks, 'events': S['events'], 'rows': S['rows']},
                  f, ensure_ascii=False, indent=1)
    _L('RESULT', RUN, msg, 'pass', npass, 'fail', len(checks) - npass, json.dumps(checks, ensure_ascii=False))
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
        if p is None or b is None or gm is None or ar is None:
            return
        try:
            p.get_editor_property('SubtitleWidget').get_editor_property('CameraPanel').set_render_opacity(0.0)
        except Exception:
            pass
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
        if S['fails0'] is None:
            if int(prop(ar, 'Phase', 0)) >= 1:
                S['fails0'] = int(prop(ar, 'WindFails', 0)); ev('phase 1', round(g, 2))
            elif now - S['tp_t'] > 60:
                _stop('no phase 1')
            return
        if S['fail_g'] is None:
            if int(prop(ar, 'WindFails', 0)) > S['fails0']:
                S['fail_g'] = g; ev('wind failed (game s)', round(g, 2))
            elif now - S['tp_t'] > 120:
                _stop('no wind fail')
            return
        t = round(g - S['fail_g'], 3)
        an, pos, rate = anim_state(b)
        l = b.get_actor_location()
        row = {'t': t, 'anim': an, 'pos': pos, 'rate': rate, 'input': bool(prop(ar, 'InputOn', False)),
               'ret': bool(prop(ar, 'Returning', False)), 'x': round(l.x, 1), 'z': round(l.z, 2), 'down': bool(prop(ar, 'DroneDown', False)),
           'gd': round(float(prop(b, 'GroundDrop', 0.0) or 0.0), 2)}
        last = S['rows'][-1] if S['rows'] else None
        if last is None or (last['anim'], last['rate'], last['input'], last['ret']) != (an, rate, row['input'], row['ret']):
            _L('row', json.dumps(row, ensure_ascii=False))
        S['rows'].append(row)
        if RUN == 'skip' and not S['skip'] and t >= SKIP_AT:
            S['skip'] = True; gm.call_method('SkipKey'); ev('SkipKey', t)
        if S['laser'] is None and bool(prop(ar, 'LaserOn', False)):
            S['laser'] = t; ev('laser on', t)
        if S['caps'] and t >= S['caps'][0]:
            c = S['caps'].pop(0)
            pcm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
            unreal.GameplayStatics.set_game_paused(w, True)
            cap(w, ar, 'k_%s_%04d' % (RUN, int(round(c * 1000))), pcm.get_camera_location(), pcm.get_camera_rotation(), pcm.get_fov_angle())
            ev('picture %.1f %s %.2f %.2f' % (c, an, pos, rate), t); S['paused'] = 2
            return
        if RUN == 'fail' and (S['laser'] is not None and t - S['laser'] > 0.5 or t > 25):
            _stop('done')
        elif RUN == 'skip' and t > SKIP_AT + 4.5:
            _stop('done')
    except Exception:
        S['err'] = traceback.format_exc()
        try:
            unreal.GameplayStatics.set_game_paused(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(), False)
        except Exception:
            pass
        _stop('error ' + S['err'].replace('\n', ' / '))
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', RUN, CAPS, SKIP_AT)
