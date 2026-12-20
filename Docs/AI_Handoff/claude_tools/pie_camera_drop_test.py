# pie_camera_drop_test.py - Play test for the webcam reconnect (2026-11-22, HANDOFF 14-26)
# How: StartPIE (throttle off: Default__EditorPerformanceSettings bThrottleCPUWhenNotForeground false), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_camera_drop_test.py',encoding='utf-8').read())
#   It stops by itself (CAM_DROP_END seconds, default 50); then StopPIE and throttle back to true.
#   Options (set before exec, e.g. py CAM_DROP_AT=0;exec(...)): CAM_DROP_AT = seconds before the fake drop (0 = no drop,
#   just watch), CAM_DROP_END = test length.
# Every 0.25 s it reads the camera feed the panel uses (JellyCameraFeedSubsystem: IsCameraLive, GetPoseState,
# GetCameraFps, GetPictureDelaySeconds) and FittoryRuntimeSubsystem State. At CAM_DROP_AT it creates camera_drop in this
# Play's runtime folder (FittoryRuntimeSubsystem LogPath) = a fake stream drop (Tools/vision/jellygym/camera.py).
# Numbers only, no picture. Result: Saved/ClaudeDiag/cam_drop_test.json, log lines 'CLAUDE| CAMDROP'.
import unreal, time, json, os, traceback

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = PROJ + 'Saved/ClaudeDiag/cam_drop_test.json'
os.makedirs(os.path.dirname(OUT), exist_ok=True)
DROP_AT = float(globals().get('CAM_DROP_AT', 15.0))
END_AT = float(globals().get('CAM_DROP_END', 50.0))
S = {'h': None, 't0': time.time(), 'samples': [], 'log': None, 'drop_t': None, 'next': 0.0, 'done': False}


def L(*a):
    unreal.log('CLAUDE| CAMDROP ' + ' '.join(str(x) for x in a))


def subsystems():
    # (Python has no "Get Game Instance Subsystem": find the objects under the PIE game instance by name)
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    gi = unreal.GameplayStatics.get_game_instance(w) if w else None
    if not gi:
        return None, None
    gp = gi.get_path_name()
    return (unreal.find_object(None, gp + '.JellyCameraFeedSubsystem_0'),
            unreal.find_object(None, gp + '.FittoryRuntimeSubsystem_0'))


def finish(reason):
    S['done'] = True
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    sm = S['samples']
    live_t = [s['t'] for s in sm if s['live']]
    first = live_t[0] if live_t else None
    gaps, start = [], None          # not-live stretches after the first live picture
    for s in sm:
        if first is None or s['t'] <= first:
            continue
        if not s['live'] and start is None:
            start = s['t']
        elif s['live'] and start is not None:
            gaps.append([round(start, 2), round(s['t'] - start, 2)])
            start = None
    if start is not None:
        gaps.append([round(start, 2), 'until the end'])
    tail = []
    if S['log'] and os.path.exists(S['log']):
        with open(S['log'], encoding='utf-8', errors='replace') as f:
            tail = [ln.rstrip() for ln in f if 'inference_feedback' not in ln and 'landmark_projection' not in ln][-40:]
    res = dict(reason=reason, drop_at=S['drop_t'], first_live=first, gaps=gaps,
               live_at_end=bool(sm and sm[-1]['live']), samples=len(sm), runtime_log=S['log'], runtime_log_tail=tail,
               fps_last=sm[-1]['fps'] if sm else None, states=sorted(set(s['state'] for s in sm)))
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(dict(result=res, samples=sm), f, ensure_ascii=False, indent=1)
    L('done', reason, 'first live', first, 'gaps', gaps, 'live at end', res['live_at_end'], '->', OUT)


def tick(dt):
    if S['done']:
        return
    try:
        t = time.time() - S['t0']
        if t < S['next']:
            return
        S['next'] = t + 0.25
        feed, rt = subsystems()
        if feed is None:
            if t > 5.0:
                finish('Play is not running')
            return
        if S['log'] is None and rt is not None:
            p = rt.get_editor_property('log_path')
            if p:
                S['log'] = str(p)
                L('runtime log', S['log'])
        S['samples'].append(dict(t=round(t, 2), live=bool(feed.is_camera_live()), state=str(feed.get_pose_state()),
                                 fps=round(feed.get_camera_fps(), 1), delay=round(feed.get_picture_delay_seconds(), 3),
                                 runtime=str(rt.get_editor_property('state')) if rt else '?'))
        if DROP_AT > 0 and S['drop_t'] is None and t >= DROP_AT and S['log']:
            with open(os.path.join(os.path.dirname(S['log']), 'camera_drop'), 'w') as f:
                f.write('test')
            S['drop_t'] = round(t, 2)
            L('camera_drop written at', S['drop_t'])
        if t >= END_AT:
            finish('time')
    except Exception:
        L('ERR', traceback.format_exc().replace('\n', ' / '))
        finish('error')


S['h'] = unreal.register_slate_post_tick_callback(tick)
L('started, drop at', DROP_AT, 'end at', END_AT)
