# pie_cam_drop_test.py - Play check of a webcam drop (2026-12-10, HANDOFF 3장 "웹캠 끊김" 12/10)
#   User 12/10 16:59: "카메라로 동작을 하면서 게임을 진행하고 있는데 중간중간 가끔씩 계속 검은 화면이 뜨더니 카메라 준비중이라고 떠"
#   Makes a test drop (camera_drop file in the Play runtime folder, camera.py throws pictures away until it notices)
#   and watches Unreal's camera feed (JellyCameraFeedSubsystem.IsCameraLive = what hides the picture and shows
#   "카메라 준비 중"). Before 12/10 the feed was dead for about 3-6 s per drop; with camfeed.hold it must stay live.
# Use: Play (any map, the webcam starts with Play) -> py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_cam_drop_test.py',encoding='utf-8').read(), {})
#   ~20 s. Do not read the log while it runs. Log 'CLAUDE| CDT'. Result Saved/ClaudeSurvey/cam/cdt.json. Stop Play after 'stop'.
import unreal, os, time, json

RUNTIME = r'C:/UnrealProjects/Capstone1_Project/Saved/Fittory/Runtime/'
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/cam/'
os.makedirs(OUTD, exist_ok=True)


def _L(*a):
    unreal.log('CLAUDE| CDT ' + ' '.join(str(x) for x in a))


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def feed_of(w):
    # no SubsystemBlueprintLibrary in this Python: find the live subsystem object (not the class default)
    f = S.get('feed')
    if f is not None:
        return f
    for o in unreal.ObjectIterator(unreal.JellyCameraFeedSubsystem):
        if not o.get_name().startswith('Default__'):
            S['feed'] = o
            return o
    return None


def newest_runtime():
    best = None
    for d in os.listdir(RUNTIME):
        f = RUNTIME + d + '/runtime.log'
        if os.path.exists(f) and not os.path.exists(RUNTIME + d + '/stop'):
            t = os.path.getmtime(f)
            if best is None or t > best[0]:
                best = (t, d)
    return best[1] if best else None


R = {'checks': {}}
S = {'h': None, 'state': 'wait_live', 't0': time.time(), 'live_since': None, 'drop_t': None, 'dead': [], 'dead_start': None,
     'samples': 0, 'dir': None}


def check(name, ok, info):
    R['checks'][name] = 'PASS' if ok else 'FAIL'
    _L('check', name, 'PASS' if ok else 'FAIL', json.dumps(info, ensure_ascii=False, default=str))


def stop(msg):
    S['state'] = 'done'
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    open(OUTD + 'cdt.json', 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1))
    _L('stop:', msg, json.dumps(R, ensure_ascii=False))


def _tick(dt):
    try:
        w = world()
        if w is None:
            stop('Play ended'); return
        feed = feed_of(w)
        now = time.time()
        live = bool(feed and feed.is_camera_live())
        if S['state'] == 'wait_live':
            if now - S.get('diag_t', 0) > 2.0:
                S['diag_t'] = now
                try:
                    _L('wait', 'feed', feed.get_name() if feed else None, 'live', live,
                       'fps', round(feed.get_camera_fps(), 1) if feed else None, 'state', feed.get_pose_state() if feed else None)
                except Exception as ex:
                    _L('wait diag error', ex)
            if live:
                S['live_since'] = S['live_since'] or now
                if now - S['live_since'] > 3.0:
                    S['dir'] = newest_runtime()
                    open(RUNTIME + S['dir'] + '/camera_drop', 'w').close()
                    S['drop_t'] = now; S['state'] = 'watch'
                    _L('drop file made in', S['dir'])
            else:
                S['live_since'] = None
            if now - S['t0'] > 40:
                stop('camera never live')
            return
        if S['state'] == 'watch':
            S['samples'] += 1
            if not live and S['dead_start'] is None:
                S['dead_start'] = now
            if live and S['dead_start'] is not None:
                S['dead'].append(round(now - S['dead_start'], 2)); S['dead_start'] = None
            if now - S['drop_t'] > 12.0:
                if S['dead_start'] is not None:
                    S['dead'].append(round(now - S['dead_start'], 2))
                log = open(RUNTIME + S['dir'] + '/runtime.log', encoding='utf-8', errors='replace').read().splitlines()
                cam = [l for l in log if l.startswith('camera') and ('TEST drop' in l or 'closing' in l or 'again' in l or 'chosen' in l)]
                R['runtime_log'] = cam[-6:]
                dropped = any('closing and opening' in l for l in cam)
                back = [l for l in cam if 'pictures again' in l]
                check('drop_happened', dropped, cam[-6:])
                check('pictures_back', bool(back), back[-1:] if back else None)
                check('panel_stayed_live', not S['dead'] or max(S['dead']) < 0.3, {'dead_periods_s': S['dead'], 'samples': S['samples']})
                stop('done')
    except Exception:
        import traceback
        _L('ERROR', traceback.format_exc().replace('\n', ' / ')); stop('error')


S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started')
