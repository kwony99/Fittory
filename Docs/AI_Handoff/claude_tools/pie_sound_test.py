# pie_sound_test.py - Play test of the game sounds (2026-11-28, HANDOFF 22): records what the game plays (AudioMixer
#  Start / Stop Recording Output = the whole mix as a WAV) and a timeline of the game events, so analysis can find each sound
#  in the recording (sound_check.py in the container: matched filter of every source WAV against the recording).
#   1) not in Play:  py SNT='pre'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_sound_test.py',encoding='utf-8').read())
#      -> save_guard backup, CPU throttle off, background audio on (LevelEditorMiscSettings bAllowBackgroundAudio, so the
#         recording is not silent while the editor is not the front window); the old values go to snd_pre.json
#   2) StartPIE on L_MainStage, then SNT='main' -> webcam Python stopped -> BeginMainStage -> 5 x hipcircle -> run 16 s
#      (cards: see FAIL_CARD / LAST_CARD) -> WindGauge 99 (no game over) -> DebugJumpToBoss -> intro -> the boss loop plays by itself:
#      wind (fails), laser x3, box, part, pickup, throw (fake jumpsquat), stun, punches (fake crosscrunch, 12/14) ... until the drone falls
#      -> exit -> clear screen + 6 s -> recording stops. Saved/ClaudeSurvey/p22/snd_main.wav + snd_main.json
#   3) StartPIE on L_Home, then SNT='home' -> lobby ambience, settings: 효과음 0 -> test sound (silent) -> 효과음 1 -> test
#      sound, 배경음 0 (ambience gone) -> 1, back to 60 / 80 %; training (2 test days before = new outfit at the end):
#      squatfail, 15 squats, 3 skips -> 훈련 완료 -> recording stops. snd_home.wav + snd_home.json
#   3b) (2026-11-30, voices) StartPIE on L_JellyRoom, then SNT='tut' -> webcam Python stopped -> BeginTutorial -> 5 x
#      hipcircle -> run: oblique practice (one stretch each side), cards get the right move, the squat zone gets squats
#      (2 practice + the count), the teddy is hit -> tutorial clear + 5 s -> recording stops. snd_tut.wav + snd_tut.json
#      (12/14) since the title / opening / wake scene (12/09 - 12/13) open L_JellyRoom with NoOpening first, in Play:
#      py import unreal; unreal.GameplayStatics.open_level(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world(), 'L_JellyRoom', True, 'NoOpening')
#      wait ~5 s, then SNT='tut' (else 'run did not start': BeginTutorial waits behind the title)
#   4) StopPIE, then SNT='post' -> save files back, throttle on, background audio back
#   (2026-12-04, BGM - HANDOFF 31) every mode also writes which music the manager plays ('Music' = MusicNow, 'MusicOn' =
#      MusicAudio playing). SNT_OUT = folder under Saved/ClaudeSurvey (default 'p22'; BGM tests use 'p31').
#      'home' now also opens the locker, pauses / resumes training. New SNT='loop' (L_JellyRoom): stops the start-screen
#      music + ambience, plays LOOP_MS (default MS_BGM_05_Ch1_Run_A, loop end 53.5 s) alone and records 62 s -> bgm_check.py
#      checks the MetaSound loop seam in the recording.
#  Log 'CLAUDE| SNT'
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
try:
    SNT_OUT
except NameError:
    SNT_OUT = 'p22'
OUTD = ROOT + 'Saved/ClaudeSurvey/%s/' % SNT_OUT
os.makedirs(OUTD, exist_ok=True)
def _L(*a):
    unreal.log('CLAUDE| SNT ' + ' '.join(str(x) for x in a))
try:
    SNT
except NameError:
    SNT = 'main'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def gw():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
def one(w, path):
    a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
    return a[0] if a else None
def gp(o, n, d=None):
    try:
        return o.get_editor_property(n)
    except Exception:
        return d
def force(o, **kv):
    # BP variables that are not 'instance editable' (WindMax, WindGauge): set_editor_property refuses them on an actor
    for k, v in kv.items():
        try:
            o.set_editor_property(k, v)
        except Exception:
            unreal.ToolsetLibrary.set_object_properties(o, json.dumps({k: v}))
def stop_runtime(w):
    gi = unreal.GameplayStatics.get_game_instance(w).get_path_name()
    rt = [o for o in (unreal.find_object(None, gi + '.FittoryRuntimeSubsystem_%d' % i) for i in range(4)) if o]
    if rt:
        rt[0].stop_runtime()
    return bool(rt)
def widget(w, cls_name):
    gi = unreal.GameplayStatics.get_game_instance(w).get_path_name()
    best = None
    for i in range(48):
        o = unreal.find_object(None, '%s.%s_C_%d' % (gi, cls_name, i))
        if o is not None and o.is_in_viewport():
            best = o
    return best
def music_of(m):
    # (BGM, 12/04) the track the manager says it plays + whether its MusicAudio is playing
    mn = gp(m, 'MusicNow'); ma = gp(m, 'MusicAudio')
    return (mn.get_name() if mn is not None else None), bool(ma is not None and ma.is_playing())
PERF = '/Script/UnrealEd.Default__EditorPerformanceSettings'
MISC = '/Script/UnrealEd.Default__LevelEditorMiscSettings'
R = {'mode': SNT, 'events': [], 'watch': []}
def save(msg):
    R['msg'] = msg
    with open(OUTD + 'snd_%s.json' % SNT, 'w', encoding='utf-8') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    _L(SNT, 'saved:', msg)
def rec_start(w, dur):
    unreal.AudioMixerLibrary.start_recording_output(w, float(dur))
    R['rec_t0'] = time.time()
    _L('recording started')
def rec_stop(w):
    sw = unreal.AudioMixerLibrary.stop_recording_output(w, unreal.AudioRecordingExportType.WAV_FILE, 'snd_' + SNT, OUTD)
    R['rec_sec'] = round(time.time() - R['rec_t0'], 2)
    _L('recording stopped', R['rec_sec'], sw)

# ---------------- pre / post ----------------
if SNT in ('pre', 'post'):
    SAVE_GUARD = 'backup' if SNT == 'pre' else 'restore'
    exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/save_guard.py', encoding='utf-8').read())
    perf, misc = unreal.find_object(None, PERF), unreal.find_object(None, MISC)
    if SNT == 'pre':
        old = {'throttle': str(unreal.ToolsetLibrary.get_object_properties(perf, ['bThrottleCPUWhenNotForeground'])),
               'bg_audio': str(unreal.ToolsetLibrary.get_object_properties(misc, ['bAllowBackgroundAudio']))}
        json.dump(old, open(OUTD + 'snd_pre.json', 'w', encoding='utf-8'))
        unreal.ToolsetLibrary.set_object_properties(perf, json.dumps({'bThrottleCPUWhenNotForeground': False}))
        unreal.ToolsetLibrary.set_object_properties(misc, json.dumps({'bAllowBackgroundAudio': True}))
        _L('pre', old)
    else:
        old = json.load(open(OUTD + 'snd_pre.json', encoding='utf-8')) if os.path.exists(OUTD + 'snd_pre.json') else {}
        bg = 'true' in old.get('bg_audio', 'false').lower()
        unreal.ToolsetLibrary.set_object_properties(perf, json.dumps({'bThrottleCPUWhenNotForeground': True}))
        unreal.ToolsetLibrary.set_object_properties(misc, json.dumps({'bAllowBackgroundAudio': bg}))
        _L('post: throttle on, background audio', bg)
    _L(SNT, 'now', unreal.ToolsetLibrary.get_object_properties(perf, ['bThrottleCPUWhenNotForeground']),
       unreal.ToolsetLibrary.get_object_properties(misc, ['bAllowBackgroundAudio']))

# ---------------- main: run + boss ----------------
elif SNT == 'main':
    S = {'h': None, 't0': time.time(), 'begun': False, 'hips': 0, 'next_hip': None, 'run_t': None, 'tp_t': None,
         'clear_t': None, 'done': False, 'prev': {}, 'sq': 0.0, 'sq_down': False, 'js_t': 0.0, 'boost': False,
         'cards': 0, 'card_ca': False, 'card_act': None, 'wind_on': False, 'wind_up': None, 'shot': 0, 'dodge': None,
         'center_t': 0.0}
    PJ, BU, GM, AR = ('/Game/_Jelly/Blueprints/%s.%s_C' % (n, n) for n in ('BP_Player', 'BP_Bunny', 'BP_GameManager', 'BP_BossArena'))
    # 11/30: cards 1-3 right (3 in a row = M1_03), card 4 fails (M1_02), card 5 right, then to the boss (11/28: card 2 failed, 3 cards)
    FAIL_CARD, LAST_CARD = 4, 5
    def _stop(msg):
        S['done'] = True
        unreal.unregister_slate_post_tick_callback(S['h'])
        try:
            rec_stop(gw())
        except Exception as ex:
            R['rec_err'] = str(ex)
        save(msg)
    def watch(t, name, val):
        if S['prev'].get(name, '#') != val:
            S['prev'][name] = val
            R['watch'].append([t, name, val])
    def _tick(dt):
        try:
            if S['done']:
                return
            now = time.time()
            w = gw()
            if w is None:
                _stop('no game world'); return
            p, b, gm, ar = one(w, PJ), one(w, BU), one(w, GM), one(w, AR)
            if p is None or b is None or gm is None:
                return
            if 'rec_t0' not in R:
                rec_start(w, 420); R['runtime_stopped'] = stop_runtime(w)
                return
            t = round(now - R['rec_t0'], 2)
            for n_, o_ in (('IsWarmingUp', p), ('WindGauge', p), ('SuccessCount', p), ('ChallengeActive', p)):
                watch(t, n_, gp(o_, n_))
            for n_ in ('FootOn', 'IsJumping', 'RunSpeed', 'CurrentLane'):
                v = gp(b, n_)
                watch(t, n_, round(v / 50) * 50 if n_ == 'RunSpeed' and v is not None else v)
            fa = gp(b, 'FootAudio')
            watch(t, 'FootAudio', bool(fa is not None and fa.is_playing()))
            watch(t, 'RunStarted', gp(gm, 'RunStarted')); watch(t, 'GameOverShown', gp(gm, 'GameOverShown'))
            if ar is not None:
                for n_ in ('Phase', 'WindOn', 'LaserOn', 'LaserShot', 'PartMode', 'ThrowReady', 'Stunned', 'AttackOn', 'AttackHits', 'DroneDown', 'ExitOn'):
                    watch(t, n_, gp(ar, n_))
                watch(t, 'DroneHP', gp(ar, 'DroneHP'))
                for n_ in ('HoverAudio', 'WindAudio', 'ChargeAudio'):
                    c = gp(ar, n_)
                    watch(t, n_, bool(c is not None and c.is_playing()))
            amb = gp(gm, 'AmbAudio')
            watch(t, 'AmbSound', amb.get_editor_property('sound').get_name() if amb is not None and amb.is_playing() else None)
            for n_ in ('BunnyVoice', 'DroneVoice', 'ShadowVoice'):          # ShadowVoice: 12/06 (HANDOFF 32)
                c = gp(gm, n_)
                watch(t, n_, c.get_editor_property('sound').get_name() if c is not None and c.is_playing() else None)
            watch(t, 'Streak', gp(p, 'Streak'))
            mu, mo = music_of(gm); watch(t, 'Music', mu); watch(t, 'MusicOn', mo)
            if not S['begun'] and t > 1.5:
                gm.call_method('BeginMainStage'); S['begun'] = True; R['events'].append([t, 'BeginMainStage']); return
            if S['run_t'] is None:
                if gp(p, 'IsWarmingUp'):
                    if S['next_hip'] is None:
                        S['next_hip'] = now + 2.0
                    if S['hips'] < 5 and now >= S['next_hip']:
                        osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 1.6; R['events'].append([t, 'osc hipcircle', S['hips']])
                if gp(gm, 'RunStarted') and gp(p, 'RunSpeed', 0) > 0:
                    S['run_t'] = now; R['events'].append([t, 'run'])
                if t > 50 and S['run_t'] is None:
                    _stop('run did not start')
                return
            if S['tp_t'] is None:
                # cards: card 2 fails (hit), the others get the right move 0.6 s after they show (success ding,
                # slide on a squat, leap on a jump squat)
                ca = bool(gp(p, 'ChallengeActive'))
                if ca and not S['card_ca']:
                    S['cards'] += 1; S['card_act'] = (now + 0.6, str(gp(p, 'ChallengeAction')))
                    R['events'].append([t, 'card', S['cards'], S['card_act'][1]])
                S['card_ca'] = ca
                if S['card_act'] is not None and now >= S['card_act'][0] and S['cards'] != FAIL_CARD and ca:
                    a_ = S['card_act'][1]; S['card_act'] = None
                    if a_ == 'squat':
                        osc('/jelly/squatdown'); osc('/jelly/squatup')
                    elif a_.startswith('stretch'):
                        osc('/jelly/stretch', 1 if a_.endswith('right') else -1)
                    elif a_.startswith('jumpsquat'):
                        osc('/jelly/jumpsquat')
                    R['events'].append([t, 'card move', a_])
                # to the boss after card 3 (squat ok = slide, card 2 fails = hit, card 3 ok), only in the middle lane and not in
                # the air: passing the end zone on a side lane did not start the boss (11/28 test)
                if S['cards'] >= LAST_CARD and not ca and gp(b, 'CurrentLane', 0) == 0 and not gp(b, 'IsJumping') and gp(p, 'SuccessCount', 0) >= LAST_CARD - 1:
                    gm.call_method('DebugJumpToBoss'); S['tp_t'] = now; R['events'].append([t, 'DebugJumpToBoss'])
                if now - S['run_t'] > 70.0:
                    gm.call_method('DebugJumpToBoss'); S['tp_t'] = now; R['events'].append([t, 'DebugJumpToBoss (time)'])
                return
            if ar is None:
                return
            # wind: squat down when it starts, up after 3.6 s (3 s held = success)
            wo = bool(gp(ar, 'WindOn'))
            if wo and not S['wind_on']:
                osc('/jelly/squatdown'); S['wind_up'] = now + 3.6; R['events'].append([t, 'osc squatdown (wind)'])
            S['wind_on'] = wo
            if S['wind_up'] is not None and now >= S['wind_up']:
                osc('/jelly/squatup'); S['wind_up'] = None; R['events'].append([t, 'osc squatup (wind)'])
            # laser: each new shot -> one lane away 0.3 s later (oblique)
            ls = gp(ar, 'LaserShot', 0)
            if gp(ar, 'LaserOn') and ls != S['shot']:
                S['shot'] = ls; S['dodge'] = now + 0.3
            if S['dodge'] is not None and now >= S['dodge']:
                ln = gp(b, 'CurrentLane', 0); d_ = 1 if ln <= 0 else -1
                osc('/jelly/stretch', d_); S['dodge'] = None; R['events'].append([t, 'osc stretch (laser)', d_])
            # part on the floor: back to the middle lane to pick it up
            if gp(ar, 'PartMode') == 2 and gp(b, 'CurrentLane', 0) != 0 and now - S['center_t'] > 0.9:
                osc('/jelly/stretch', -1 if gp(b, 'CurrentLane', 0) > 0 else 1); S['center_t'] = now
                R['events'].append([t, 'osc stretch (to middle)'])
            if gp(ar, 'ThrowReady') and now - S['js_t'] > 1.0:
                osc('/jelly/jumpsquat'); S['js_t'] = now; R['events'].append([t, 'osc jumpsquat'])
            # punches: cross crunch since 12/07 (HANDOFF 40; squats did nothing in an attack turn any more), sides alternate
            if gp(ar, 'AttackOn') and not gp(ar, 'Punching') and now - S['sq'] > 0.9:
                osc('/jelly/crosscrunch', 1 if S['sq_down'] else -1)
                R['events'].append([t, 'osc crosscrunch'])
                S['sq_down'] = not S['sq_down']; S['sq'] = now
            if gp(ar, 'ClearWidget') is not None and S['clear_t'] is None:
                S['clear_t'] = now; R['events'].append([t, 'clear shown'])
            if S['clear_t'] is not None and now - S['clear_t'] > 6.0:
                _stop('done'); return
            if now - S['tp_t'] > 300:
                _stop('timeout')
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            _stop('error')
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('main registered')

# ---------------- tut: the tutorial map (voices) ----------------
elif SNT == 'tut':
    S = {'h': None, 'done': False, 'begun': False, 'hips': 0, 'next_hip': None, 'run_t': None, 'clear_t': None, 'prev': {},
         'card_ca': False, 'card_act': None, 'cards': 0, 'obl': 0.0, 'obl_dir': 1, 'sq': 0.0, 'sq_down': False}
    PJ, BU, GM = ('/Game/_Jelly/Blueprints/%s.%s_C' % (n, n) for n in ('BP_Player', 'BP_Bunny', 'BP_GameManager'))
    def _stop(msg):
        S['done'] = True
        unreal.unregister_slate_post_tick_callback(S['h'])
        try:
            rec_stop(gw())
        except Exception as ex:
            R['rec_err'] = str(ex)
        save(msg)
    def watch(t, name, val):
        if S['prev'].get(name, '#') != val:
            S['prev'][name] = val
            R['watch'].append([t, name, val])
    def _tick(dt):
        try:
            if S['done']:
                return
            now = time.time()
            w = gw()
            if w is None:
                _stop('no game world'); return
            p, b, gm = one(w, PJ), one(w, BU), one(w, GM)
            if p is None or b is None or gm is None:
                return
            if 'rec_t0' not in R:
                rec_start(w, 300); R['runtime_stopped'] = stop_runtime(w)
                return
            t = round(now - R['rec_t0'], 2)
            for n_ in ('IsWarmingUp', 'WindGauge', 'ChallengeActive', 'ObliquePracticing', 'IsPracticing', 'IsWaiting', 'SquatCount', 'Streak'):
                watch(t, n_, gp(p, n_))
            watch(t, 'RunStarted', gp(gm, 'RunStarted'))
            bv = gp(gm, 'BunnyVoice')
            watch(t, 'BunnyVoice', bv.get_editor_property('sound').get_name() if bv is not None and bv.is_playing() else None)
            mu, mo = music_of(gm); watch(t, 'Music', mu); watch(t, 'MusicOn', mo)
            if not S['begun'] and t > 1.5:
                gm.call_method('BeginTutorial'); S['begun'] = True; R['events'].append([t, 'BeginTutorial']); return
            if S['run_t'] is None:
                if gp(p, 'IsWarmingUp'):
                    if S['next_hip'] is None:
                        S['next_hip'] = now + 2.0
                    if S['hips'] < 5 and now >= S['next_hip']:
                        osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 1.6; R['events'].append([t, 'osc hipcircle', S['hips']])
                if gp(gm, 'RunStarted') and gp(p, 'RunSpeed', 0) > 0:
                    S['run_t'] = now; R['events'].append([t, 'run'])
                if t > 60 and S['run_t'] is None:
                    _stop('run did not start')
                return
            # body lost once, 6 s into the run (CO_06), back 1.5 s later
            if S.get('lost') is None and now - S['run_t'] > 6.0:
                osc('/jelly/tracklost'); S['lost'] = now; R['events'].append([t, 'osc tracklost'])
            if S.get('lost') and S.get('found') is None and now - S['lost'] > 1.5:
                osc('/jelly/trackok'); S['found'] = now; R['events'].append([t, 'osc trackok'])
            # oblique practice: one stretch to each side
            if gp(p, 'ObliquePracticing') and now - S['obl'] > 2.0 and t > 0:
                osc('/jelly/stretch', S['obl_dir']); R['events'].append([t, 'osc stretch (practice)', S['obl_dir']])
                S['obl_dir'] = -S['obl_dir']; S['obl'] = now
            # squat zone (practice reps, then the counted ones): down / up every 0.8 s
            if gp(p, 'IsWaiting') and now - S['sq'] > 0.8:
                osc('/jelly/squatup' if S['sq_down'] else '/jelly/squatdown')
                R['events'].append([t, 'osc', 'squatup' if S['sq_down'] else 'squatdown'])
                S['sq_down'] = not S['sq_down']; S['sq'] = now
            # cards: the right move 0.6 s after they show
            ca = bool(gp(p, 'ChallengeActive'))
            if ca and not S['card_ca']:
                S['cards'] += 1; S['card_act'] = (now + 0.6, str(gp(p, 'ChallengeAction')))
                R['events'].append([t, 'card', S['cards'], S['card_act'][1]])
            S['card_ca'] = ca
            if S['card_act'] is not None and now >= S['card_act'][0] and ca:
                a_ = S['card_act'][1]; S['card_act'] = None
                if a_ == 'squat':
                    osc('/jelly/squatdown'); osc('/jelly/squatup')
                elif a_.startswith('stretch'):
                    osc('/jelly/stretch', 1 if a_.endswith('right') else -1)
                R['events'].append([t, 'card move', a_])
            if widget(w, 'WBP_TutorialClear') is not None and S['clear_t'] is None:
                S['clear_t'] = now; R['events'].append([t, 'tutorial clear'])
            if S['clear_t'] is not None and now - S['clear_t'] > 5.0:
                _stop('done'); return
            if now - S['run_t'] > 200:
                _stop('timeout')
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            _stop('error')
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('tut registered')

# ---------------- home: ambience, settings volumes, training ----------------
elif SNT == 'home':
    TEST = '/Game/_Jelly/Sound/UI/UI_Confirm.UI_Confirm'
    def sl(w, name, v, release=True):
        sw = widget(w, 'WBP_Settings')
        s = sw.get_editor_property(name)
        s.set_value(v); s.on_value_changed.broadcast(v)
        if release and name == 'BgmSlider':
            s.on_mouse_capture_end.broadcast()
    def click(w, cls, btn):
        widget(w, cls).get_editor_property(btn).on_clicked.broadcast()
    def mgr(w):
        return one(w, '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C')
    PLAN = [(1.0, 'stoprt', None),
            (1.5, 'mcall', ('ResetTraining', ())), (1.6, 'mcall', ('RelockSkins', ())),
            (1.7, 'mcall', ('AddTestDay', ())), (1.8, 'mcall', ('AddTestDay', ())),
            (4.0, 'click', ('WBP_Home', 'Btn_Settings')),
            (5.0, 'slider', ('SfxSlider', 0.0)), (5.5, 'test', 'sfx 0 (silent)'),
            (7.5, 'slider', ('SfxSlider', 1.0)), (8.0, 'test', 'sfx 1 (loud)'),
            (10.0, 'slider', ('BgmSlider', 0.0)), (13.0, 'slider', ('BgmSlider', 1.0)),
            (16.0, 'slider', ('BgmSlider', 0.6)), (16.1, 'slider', ('SfxSlider', 0.8)),
            (16.5, 'click', ('WBP_Settings', 'Btn_Back')),
            (18.0, 'click', ('WBP_Home', 'Btn_Locker')), (25.0, 'click', ('WBP_Locker', 'Btn_Exit')),
            (30.0, 'click', ('WBP_Home', 'Btn_TabTraining')), (30.6, 'click', ('WBP_Home', 'Btn_TrainPlay')),
            (37.0, 'click', ('WBP_TrainingSetup', 'Btn_StartTraining')),
            (39.0, 'osc', ('/jelly/trackok', 1)), (39.5, 'osc', ('/jelly/squatfail', 1))] + \
           [(41.0 + 0.5 * k, 'osc', ('/jelly/squatup', 1)) for k in range(15)] + \
           [(50.0, 'click', ('WBP_TrainingHUD', 'Btn_Pause')), (53.0, 'click', ('WBP_TrainingHUD', 'Btn_Resume'))] + \
           [(55.0 + 2.6 * k, 'mcall', ('SkipExercise', ())) for k in range(3)] + [(72.0, 'end', None)]
    S = {'h': None, 't0': time.time(), 'done': False, 'i': 0, 'prev': {}}
    def _stop(msg):
        S['done'] = True
        unreal.unregister_slate_post_tick_callback(S['h'])
        try:
            rec_stop(gw())
        except Exception as ex:
            R['rec_err'] = str(ex)
        save(msg)
    def _tick(dt):
        try:
            if S['done']:
                return
            w = gw()
            if w is None:
                _stop('no game world'); return
            m = mgr(w)
            if m is None or widget(w, 'WBP_Home') is None and 'rec_t0' not in R:
                return
            if 'rec_t0' not in R:
                rec_start(w, 150); return
            t = round(time.time() - R['rec_t0'], 2)
            for n_ in ('TrainOn', 'TrainIdx', 'TrainCount', 'TrainSwitching', 'TrainDone', 'NewSkin', 'ToastSeq', 'CalibWait'):
                v = gp(m, n_)
                if S['prev'].get(n_, '#') != v:
                    S['prev'][n_] = v; R['watch'].append([t, n_, v])
            mu, mo = music_of(m)
            for n_, v_ in (('Music', mu), ('MusicOn', mo)):
                if S['prev'].get(n_, '#') != v_:
                    S['prev'][n_] = v_; R['watch'].append([t, n_, v_])
            la = gp(m, 'LobbyAudio')
            v = bool(la is not None and la.is_playing())
            if S['prev'].get('LobbyAudio', '#') != v:
                S['prev']['LobbyAudio'] = v; R['watch'].append([t, 'LobbyAudio', v])
            while S['i'] < len(PLAN) and t >= PLAN[S['i']][0]:
                _, kind, arg = PLAN[S['i']]; S['i'] += 1
                if kind == 'stoprt':
                    R['events'].append([t, 'runtime stop', stop_runtime(w)])
                elif kind == 'mcall':
                    m.call_method(arg[0], tuple(arg[1])); R['events'].append([t, 'mcall', arg[0]])
                elif kind == 'click':
                    click(w, arg[0], arg[1]); R['events'].append([t, 'click', arg[0], arg[1]])
                elif kind == 'slider':
                    sl(w, arg[0], arg[1]); R['events'].append([t, 'slider', arg[0], arg[1]])
                elif kind == 'test':
                    unreal.GameplayStatics.play_sound2d(w, unreal.load_object(None, TEST)); R['events'].append([t, 'test sound', arg])
                elif kind == 'osc':
                    osc(arg[0], arg[1]); R['events'].append([t, 'osc', arg[0]])
                elif kind == 'end':
                    _stop('done'); return
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            _stop('error')
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('home registered')

# ---------------- loop: one BGM MetaSound alone, past its loop end (BGM, 12/04) ----------------
elif SNT == 'loop':
    try:
        LOOP_MS
    except NameError:
        LOOP_MS = '/Game/_Jelly/Sound/BGM/MS_BGM_05_Ch1_Run_A.MS_BGM_05_Ch1_Run_A'
    try:
        LOOP_SEC
    except NameError:
        LOOP_SEC = 62.0
    S = {'h': None, 'done': False, 'quiet_t': None, 'play_t': None, 'prev': {}}
    GM = '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'
    def _stop(msg):
        S['done'] = True
        unreal.unregister_slate_post_tick_callback(S['h'])
        try:
            rec_stop(gw())
        except Exception as ex:
            R['rec_err'] = str(ex)
        save(msg)
    def _tick(dt):
        try:
            if S['done']:
                return
            now = time.time()
            w = gw()
            if w is None:
                _stop('no game world'); return
            gm = one(w, GM)
            if gm is None:
                return
            if S['quiet_t'] is None:
                R['runtime_stopped'] = stop_runtime(w)
                gm.call_method('StopMusic', (0.05,)); gm.call_method('StopAmbience')
                S['quiet_t'] = now; return
            if S['play_t'] is None and now - S['quiet_t'] > 2.5:
                rec_start(w, LOOP_SEC + 10)
                S['snd'] = unreal.GameplayStatics.spawn_sound2d(w, unreal.load_object(None, LOOP_MS))
                S['play_t'] = now; R['events'].append([0.0, 'play', LOOP_MS]); R['loop_ms'] = LOOP_MS
                return
            if S['play_t'] is not None:
                t = round(now - R['rec_t0'], 2)
                c = S.get('snd')
                v = bool(c is not None and c.is_playing())
                if S['prev'].get('playing', '#') != v:
                    S['prev']['playing'] = v; R['watch'].append([t, 'playing', v])
                if now - S['play_t'] > LOOP_SEC:
                    if c is not None:
                        c.stop()
                    _stop('done')
        except Exception:
            _L('ERR', traceback.format_exc().replace('\n', ' / '))
            _stop('error')
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('loop registered', LOOP_MS)
