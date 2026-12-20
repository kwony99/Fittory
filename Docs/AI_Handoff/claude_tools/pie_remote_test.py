# pie_remote_test.py - Play tests of the exhibition remote manager UJellyRemoteSubsystem (2026-12-14, HANDOFF 64).
# The real keys cannot be pressed from here (CLAUDE.md: no PressKey into the editor): every test calls the subsystem's Blueprint
# functions (RemoteMove / RemoteAccept / RemoteBack / ExhibitReset), the same code the keys run after the editor focus check.
#   py SNT='pre'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_sound_test.py',encoding='utf-8').read())
#   StartPIE (any map), then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_remote_test.py',encoding='utf-8').read(), {'PRT': ['smoke']})
#   afterwards StopPIE and SNT='post' (saves back).
# Scenes (PRT = list, run one after another on fresh maps):
#   'smoke'    L_Home: subsystem exists, top WBP_Home, chosen Btn_Continue, frame = chosen rectangle (+ margin)
#   'screens'  L_Home: home -> locker -> back -> settings (slider left / right) -> back -> chapter select -> back -> training setup
#              -> calendar popup -> back -> gift popup -> back; per screen: top, first choice, 4-way move table, 25 random moves stay on
#              shown widgets of the top screen, back goes to the screen before
#   'title'    L_JellyRoom: title (frame hugs the button picture, down = 종료하기, up = 시작하기) -> OK = opening -> no screen during the opening -> SkipKey -> wake scene
#              -> when 같이 가자 shows: top WBP_WakeGo, OK = run starts -> while running no screen, RemoteAccept does nothing
#   'tutclear' L_JellyRoom: run -> SkipKey -> tutorial clear: top WBP_TutorialClear / HomeButton -> OK -> L_Home
#   'main'     L_MainStage: start screen slides in (frame follows, ends on StartButton) -> OK = warm-up starts -> no screen while running
#              -> ShowGameOver -> RetryButton -> OK once = the map opens once, overlay there again
#   'clear'    L_MainStage: SkipKey x2 to the boss, SkipKey = clear -> WBP_StageClear2 / Btn_Train -> OK -> L_Home
#   'train'    L_Home: training tab -> setup -> start (OK) -> HUD Btn_Pause, back = pause, back again = 이어하기, SkipKey -> 훈련 완료
#              Btn_Home -> OK -> home
#   'skip'     L_MainStage: RemoteSkip (= hot-key button A) on the start screen = start, like Ctrl+Space
#   'reset'    L_Home: ExhibitReset -> black + notice, then L_JellyRoom; Locker slot gone, Training slot = 2 demo days (day before
#              yesterday, yesterday), Settings slot bytes the same
# Log 'CLAUDE| PRT PASS|FAIL ...', 'CLAUDE| PRT RESULT pass N fail M'. Result Saved/ClaudeSurvey/remote/prt_<scenes>.json
import unreal, time, json, os, traceback, random, datetime

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/remote/'
SAVED = ROOT + 'Saved/SaveGames/'
os.makedirs(OUTD, exist_ok=True)
SCENES = globals().get('PRT') or ['smoke']
if isinstance(SCENES, str):
    SCENES = [SCENES]
GM_CLS = '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'
PL_CLS = '/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'
HM_CLS = '/Game/_Jelly/Home/Blueprints/BP_HomeManager.BP_HomeManager_C'
R = {'scenes': SCENES, 'checks': [], 'tables': {}, 'marks': {}}
S = {'h': None, 'i': 0, 'plan': [], 'last': time.time(), 'deadline': None, 'scene': None, 'level': None, 'k': {}, 'ts': 0.0, 'v': {}}
random.seed(14)


def _L(*a):
    unreal.log('CLAUDE| PRT ' + ' '.join(str(x) for x in a))


def CHK(name, cond, info=''):
    R['checks'].append([S['scene'], name, bool(cond), str(info)[:500]])
    _L('PASS' if cond else 'FAIL', S['scene'], name, str(info)[:300])


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def actor_of(w, cls):
    a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, cls))
    return a[0] if a else None


def gp(o, k, d=None):
    if o is None:
        return d
    try:
        return o.get_editor_property(k)
    except Exception:
        return d


def rs(w):
    # same lookup as stop_rt (FittoryRuntimeSubsystem): the subsystem object lives under the game instance
    try:
        gi = gi_path(w)
    except Exception:
        return None
    for i in range(4):
        o = unreal.find_object(None, gi + '.JellyRemoteSubsystem_%d' % i)
        if o is not None:
            return o
    return None


def top(w):
    s = rs(w)
    return str(s.get_top_screen_name()) if s else None


def sel(w):
    s = rs(w)
    return str(s.get_selected_name()) if s else None


def cands(w):
    s = rs(w)
    out = []
    if not s:
        return out
    for part in str(s.get_candidates_text()).split(';'):
        if part:
            n, x, y, ww, hh = part.split('|')
            out.append((n, float(x), float(y), float(ww), float(hh)))
    return out


def rect_of(res):
    # BlueprintCallable bool + out params: either None / (pos, size) or (ret, pos, size)
    if res is None:
        return None
    if isinstance(res, tuple):
        if len(res) == 3:
            if not res[0]:
                return None
            res = res[1:]
        p, z = res
        return (p.x, p.y, z.x, z.y)
    return None


def osc_send(addr, val=1):
    import socket, struct
    pad = lambda b: b + b'\x00' * ((4 - len(b) % 4) % 4)
    sk = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sk.sendto(pad(addr.encode() + b'\x00') + pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))


def gi_path(w):
    return unreal.GameplayStatics.get_game_instance(w).get_path_name()


def inv(o):
    try:
        return bool(o) and o.is_in_viewport()
    except Exception:
        return False


def find_widget(w, cls_name):
    best = None
    gi = gi_path(w)
    for i in range(64):
        o = unreal.find_object(None, '%s.%s_C_%d' % (gi, cls_name, i))
        if o is not None and inv(o):
            best = o
    return best


# ---------------- steps (fn(w) -> True when done) ----------------
def open_map(name):
    def f(w):
        S['level'] = name
        a = actor_of(w, GM_CLS) or actor_of(w, HM_CLS)
        if a is not None:
            a.set_editor_property('tags', list(a.get_editor_property('tags')) + ['PRT_OLD'])
        unreal.GameplayStatics.open_level(w, name, True, '')
        _L('open', name)
        return True
    f.__name__ = 'open ' + name
    return f


def wait_map(w):
    if unreal.GameplayStatics.get_current_level_name(w) != S['level']:
        return False
    a = actor_of(w, GM_CLS) or actor_of(w, HM_CLS)
    if a is None or 'PRT_OLD' in [str(t) for t in a.get_editor_property('tags')]:
        return False
    if actor_of(w, GM_CLS) is not None and gp(actor_of(w, PL_CLS), 'SubtitleWidget') is None:
        return False
    if actor_of(w, HM_CLS) is not None and gp(actor_of(w, HM_CLS), 'HomeWidget') is None:
        return False
    S['ts'] = time.time()
    _L('map ready', S['level'])
    return True


def stop_rt(w):
    gi = gi_path(w)
    rt = [o for o in (unreal.find_object(None, gi + '.FittoryRuntimeSubsystem_%d' % i) for i in range(4)) if o]
    if rt:
        rt[0].stop_runtime()
    return True


def mark(tag):
    def f(w):
        S['k'][tag] = time.time()
        return True
    f.__name__ = 'mark ' + tag
    return f


def until(label, cond):
    def f(w):
        try:
            ok = bool(cond(w))
        except Exception:
            ok = False
        if ok:
            S['k'][label] = time.time()
            _L('reached', label, round(time.time() - S['ts'], 1))
        return ok
    f.__name__ = 'until ' + label
    return f


def do(label, fn):
    def f(w):
        fn(w)
        return True
    f.__name__ = label
    return f


def skip(w):
    (actor_of(w, GM_CLS) or actor_of(w, HM_CLS)).call_method('SkipKey')


def gm(w):
    return actor_of(w, GM_CLS)


def click(cls_name, btn):
    def f(w):
        wd = find_widget(w, cls_name)
        if wd is None:
            return False
        wd.get_editor_property(btn).on_clicked.broadcast()
        _L('click', cls_name, btn)
        return True
    f.__name__ = 'click %s %s' % (cls_name, btn)
    return f


def W(t):
    return (t, lambda w: True, None)


def S_(fn, delay=0.0, timeout=None):
    return (delay, fn, timeout)


# ---------------- remote checks ----------------
DIRS = ['Up', 'Down', 'Left', 'Right']


def expect(label, want_top, want_sel=None):
    def f(w):
        t, s = top(w), sel(w)
        CHK('%s: top %s' % (label, want_top), t == want_top, (t, s))
        if want_sel is not None:
            CHK('%s: first choice %s' % (label, want_sel), s == want_sel, (t, s, [c[0] for c in cands(w)]))
        return True
    f.__name__ = 'expect ' + label
    return f


def frame_ok(label, tol=3.0):
    def f(w):
        s = rs(w)
        a = rect_of(s.get_selected_rect())
        b = rect_of(s.get_frame_rect())
        if a is None or b is None:
            CHK(label + ': frame drawn on the chosen widget', False, (a, b))
            return True
        # the frame rectangle is the chosen rectangle (margin is added when painting)
        d = max(abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2]), abs(a[3] - b[3]))
        CHK(label + ': frame on the chosen widget (%.1f px)' % d, d <= tol, (a, b))
        return True
    f.__name__ = 'frame ' + label
    return f


def move_table(label):
    # from the first choice: each direction once (back to the first choice in between by its name)
    def f(w):
        s = rs(w)
        start = sel(w)
        tab = {'start': start, 'cands': [c[0] for c in cands(w)]}
        path = []
        for d in [3, 3, 3, 1, 1, 2, 2, 2, 0, 0, 3, 1]:
            s.remote_move(d)
            path.append(DIRS[d][0] + ':' + sel(w))
        tab['path'] = path
        R['tables'].setdefault(S['scene'], {})[label] = tab
        _L('table', label, start, ' '.join(path))
        return True
    f.__name__ = 'table ' + label
    return f


def wander(label, n=25):
    def f(w):
        s = rs(w)
        t0 = top(w)
        bad = []
        for i in range(n):
            s.remote_move(random.randint(0, 3))
            names = [c[0] for c in cands(w)]
            cur = sel(w)
            if top(w) != t0 or cur not in names:
                bad.append((i, top(w), cur))
        CHK('%s: %d moves stay on shown widgets of %s' % (label, n, t0), not bad, bad[:5])
        return True
    f.__name__ = 'wander ' + label
    return f


def goto(name, tries=20):
    # move the choice to a named widget by stepping toward its centre
    def f(w):
        s = rs(w)
        for _ in range(tries):
            cs = {c[0]: c for c in cands(w)}
            cur = sel(w)
            if cur == name:
                return True
            if name not in cs or cur not in cs:
                break
            a, b = cs[cur], cs[name]
            dx = (b[1] + b[3] / 2) - (a[1] + a[3] / 2)
            dy = (b[2] + b[4] / 2) - (a[2] + a[4] / 2)
            order = ([3 if dx > 0 else 2, 1 if dy > 0 else 0] if abs(dx) > abs(dy) else [1 if dy > 0 else 0, 3 if dx > 0 else 2])
            if not s.remote_move(order[0]):
                if not s.remote_move(order[1]):
                    break
        CHK('reach %s by moving' % name, sel(w) == name, (sel(w), [c[0] for c in cands(w)]))
        return True
    f.__name__ = 'goto ' + name
    return f


def accept(label):
    def f(w):
        s = rs(w)
        n0 = s.get_accept_count()
        ok = s.remote_accept()
        CHK(label + ': OK pressed ' + str(sel(w) if not ok else ''), ok and s.get_accept_count() == n0 + 1, (ok, n0, s.get_accept_count(), s.get_last_log()))
        S['k'][label] = time.time()
        return True
    f.__name__ = 'accept ' + label
    return f


def back(label, want_top):
    def f(w):
        ok = rs(w).remote_back()
        S['v']['back_' + label] = ok
        return True
    f.__name__ = 'back ' + label
    return f


def no_screen(label):
    def f(w):
        s = rs(w)
        t = top(w)
        n0 = s.get_accept_count()
        a = s.remote_accept()
        m = s.remote_move(3)
        CHK(label + ': no screen takes the remote, OK / move do nothing', t == '' and not a and not m and s.get_accept_count() == n0, (t, a, m))
        return True
    f.__name__ = 'none ' + label
    return f


def expect_locker(w):
    want = 'Btn_Card0'
    sg = unreal.GameplayStatics.load_game_from_slot('Locker', 0) if os.path.exists(SAVED + 'Locker.sav') else None
    if sg is not None:
        want = 'Btn_Card%d' % int(gp(sg, 'EquippedSkin') or 0)
    return expect('locker', 'WBP_Locker', want)(w)


def slider_test(w):
    s = rs(w)
    sw = find_widget(w, 'WBP_Settings')
    sl = gp(sw, 'BgmSlider')
    v0 = sl.get_value()
    if v0 >= 0.95:
        s.remote_move(2)
        v0 = sl.get_value()
    s.remote_move(3)
    v1 = sl.get_value()
    s.remote_move(2)
    v2 = sl.get_value()
    CHK('settings: right = +0.05, left = back', abs(v1 - v0 - 0.05) < 0.011 and abs(v2 - v0) < 0.011, (v0, v1, v2))


def level_is(name):
    return lambda w: unreal.GameplayStatics.get_current_level_name(w) == name


def gm_flag(k):
    return lambda w: bool(gp(gm(w), k))


def day_num(d):
    y = d.year
    return (y - 2000) * 365 + (y - 2001) // 4 + d.timetuple().tm_yday


def reset_checks(w):
    lk = os.path.exists(SAVED + 'Locker.sav')
    CHK('reset: Locker slot gone (first state)', not lk, lk)
    sg = unreal.GameplayStatics.load_game_from_slot('Training', 0)
    days = list(gp(sg, 'Days') or []) if sg else None
    today = datetime.date.today()
    want = [day_num(today - datetime.timedelta(days=2)), day_num(today - datetime.timedelta(days=1))]
    CHK('reset: Training = day before yesterday + yesterday', days == want, (days, want))
    txt = list(gp(sg, 'SessText') or []) if sg else []
    CHK('reset: two demo records', len(txt) == 2 and len(list(gp(sg, 'SessKcal') or [])) == 2, txt)
    # 12/15: 사이드 런지 left the 훈련소 add list, the demo records must not name it (C++ JellyExhibitReset.cpp - needs a C++ build)
    CHK('reset: demo records without 사이드 런지', len(txt) == 2 and not any('사이드' in str(x) for x in txt), txt)
    try:
        now = open(SAVED + 'Settings.sav', 'rb').read()
    except Exception:
        now = None
    CHK('reset: Settings slot unchanged', now == S['v'].get('settings0'), (len(now) if now else None))


def remember_settings(w):
    try:
        S['v']['settings0'] = open(SAVED + 'Settings.sav', 'rb').read()
    except Exception:
        S['v']['settings0'] = None


def title_probe(w):
    t = find_widget(w, 'WBP_Title')
    out = {}
    for n in ('StartButton', 'ExitButton'):
        b = t.get_editor_property(n)
        g = b.get_cached_geometry()
        SB = unreal.SlateLibrary
        info = {'abs': str(SB.local_to_absolute(g, unreal.Vector2D(0, 0))), 'size': str(SB.get_absolute_size(g)), 'local': str(SB.get_local_size(g))}
        try:
            st = b.get_editor_property('widget_style')
            nb = st.get_editor_property('normal')
            info['draw_as'] = str(nb.get_editor_property('draw_as'))
            info['image_size'] = str(nb.get_editor_property('image_size'))
            info['margin'] = str(nb.get_editor_property('margin'))
            info['res'] = str(nb.get_editor_property('resource_object'))
            info['npad'] = str(st.get_editor_property('normal_padding'))
        except Exception as ex:
            info['style_err'] = str(ex)[:120]
        try:
            c = b.get_content()
            if c:
                cg = c.get_cached_geometry()
                info['child'] = (c.get_name(), c.get_class().get_name(), str(unreal.SlateLibrary.local_to_absolute(cg, unreal.Vector2D(0, 0))),
                                 str(unreal.SlateLibrary.get_absolute_size(cg)))
        except Exception as ex:
            info['child_err'] = str(ex)[:120]
        try:
            info['slot_pad'] = str(b.get_editor_property('slot').get_editor_property('padding'))
        except Exception:
            pass
        out[n] = info
    _L('titleprobe', json.dumps(out, ensure_ascii=False))


def title_exit_checks(w):
    # 12/14 04:13: 종료하기 (ExitButton) can be chosen; the frame hugs the visible picture (2.8 % / 12.2 % transparent edges)
    s = rs(w)
    CHK('title: ExitButton can be chosen', 'ExitButton' in [c[0] for c in cands(w)], cands(w))
    s.remote_move(1)
    CHK('title: down = 종료하기', sel(w) == 'ExitButton', sel(w))
    a = rect_of(s.get_selected_rect())
    time.sleep(0.0)
    S['v']['exit_rect'] = a
    s.remote_move(0)
    CHK('title: up = 시작하기', sel(w) == 'StartButton', sel(w))


def frame_inset(label, fx, fy, tol=3.0):
    def f(w):
        s = rs(w)
        a = rect_of(s.get_selected_rect())
        b = rect_of(s.get_frame_rect())
        if a is None or b is None:
            CHK(label + ': frame drawn', False, (a, b)); return True
        want = (a[0] + a[2] * fx, a[1] + a[3] * fy, a[2] * (1 - 2 * fx), a[3] * (1 - 2 * fy))
        d = max(abs(want[i] - b[i]) for i in range(4))
        CHK(label + ': frame hugs the visible button (%.1f px)' % d, d <= tol, (want, b))
        return True
    f.__name__ = 'frame inset ' + label
    return f


def home():
    return [S_(open_map('L_Home')), S_(wait_map, 0, 40), S_(stop_rt, 0.3)]


def jelly():
    return [S_(open_map('L_JellyRoom')), S_(wait_map, 0, 40), S_(stop_rt, 0.3)]


def mainst():
    return [S_(open_map('L_MainStage')), S_(wait_map, 0, 40), S_(stop_rt, 0.3)]


def slide_watch(w):
    s = rs(w)
    S['v'].setdefault('slide', []).append((round(time.time() - S['ts'], 2), sel(w), rect_of(s.get_frame_rect()), rect_of(s.get_selected_rect())))
    return False


PLANS = {
    'smoke': home() + [S_(until('ready', lambda w: rs(w) is not None and top(w) == 'WBP_Home'), 0.5, 8),
                       S_(expect('home', 'WBP_Home', 'Btn_Continue')), S_(frame_ok('home'), 0.5),
                       S_(do('cands', lambda w: _L('cands', cands(w)))), S_(move_table('home'))],
    'screens': home() + [S_(until('ready', lambda w: top(w) == 'WBP_Home'), 0.5, 8),
                         S_(goto('Btn_Locker'), 0.3), S_(accept('locker'), 0.2), S_(until('locker', lambda w: top(w) == 'WBP_Locker'), 0.3, 5),
                         S_(expect_locker, 0.6), S_(frame_ok('locker'), 0.4), S_(move_table('locker')), S_(wander('locker')),
                         S_(back('locker', 'WBP_Home')), S_(until('home2', lambda w: top(w) == 'WBP_Home'), 0.3, 5),
                         S_(expect('home again', 'WBP_Home', 'Btn_Locker'), 0.4),
                         S_(goto('Btn_Settings'), 0.2), S_(accept('settings')), S_(until('settings', lambda w: top(w) == 'WBP_Settings'), 0.3, 5),
                         S_(expect('settings', 'WBP_Settings', 'BgmSlider'), 0.5), S_(do('slider', slider_test)), S_(move_table('settings')),
                         S_(wander('settings', 12)), S_(back('settings', 'WBP_Home')), S_(until('home3', lambda w: top(w) == 'WBP_Home'), 0.3, 5),
                         S_(goto('Btn_ChapterSelect'), 0.3), S_(accept('chapter')), S_(until('chapter', lambda w: top(w) == 'WBP_ChapterSelect'), 0.3, 5),
                         S_(expect('chapter', 'WBP_ChapterSelect', 'Btn_Play'), 0.5), S_(move_table('chapter')), S_(wander('chapter')),
                         S_(back('chapter', 'WBP_Home')), S_(until('home4', lambda w: top(w) == 'WBP_Home'), 0.3, 5),
                         S_(goto('Btn_TabTraining'), 0.3), S_(accept('tabtrain')), S_(goto('Btn_TrainPlay'), 0.6), S_(accept('trainplay')),
                         S_(until('setup', lambda w: top(w) == 'WBP_TrainingSetup'), 0.3, 5),
                         S_(expect('training setup', 'WBP_TrainingSetup', 'Btn_StartTraining'), 0.6), S_(frame_ok('setup'), 0.3),
                         S_(move_table('setup')), S_(wander('setup', 40)),
                         S_(goto('Btn_Calendar'), 0.3), S_(accept('calendar')), S_(until('record', lambda w: top(w) == 'WBP_RecordPopup'), 0.3, 5),
                         S_(expect('record popup', 'WBP_RecordPopup', 'Btn_X'), 0.5), S_(wander('record', 30)),
                         S_(back('record', 'WBP_TrainingSetup')), S_(until('setup2', lambda w: top(w) == 'WBP_TrainingSetup'), 0.3, 5),
                         S_(expect('setup after popup', 'WBP_TrainingSetup', 'Btn_Calendar'), 0.3),
                         S_(goto('Btn_Gift'), 0.2), S_(accept('gift')), S_(until('reward', lambda w: top(w) == 'WBP_RewardPopup'), 0.3, 5),
                         S_(expect('reward popup', 'WBP_RewardPopup', 'Btn_X'), 0.5), S_(back('reward', 'WBP_TrainingSetup')),
                         S_(until('setup3', lambda w: top(w) == 'WBP_TrainingSetup'), 0.3, 5)],
    'title': jelly() + [S_(until('title', lambda w: top(w) == 'WBP_Title'), 0.3, 8), S_(expect('title', 'WBP_Title', 'StartButton'), 0.3), S_(frame_inset('title start', 0.028, 0.122), 0.4),
                        S_(do('exit', title_exit_checks), 0.5),
                        S_(wander('title', 8)), S_(goto('StartButton')), S_(accept('title')), S_(until('opening', gm_flag('OpeningOn')), 0, 4),
                        S_(no_screen('opening'), 0.8), S_(do('skip opening', skip), 0.2),
                        S_(until('wake', gm_flag('WakeOn')), 0, 6), S_(do('body', lambda w: gp(gm(w), 'WakeWidget').call_method('RegisterFullBody')), 2.0)]
             + [S_(do('hip', lambda w: osc_send('/jelly/hipcircle', 1)), 1.4) for _ in range(6)]
             + [S_(until('go', lambda w: top(w) == 'WBP_WakeGo'), 0, 60),
                        S_(expect('같이 가자', 'WBP_WakeGo', 'GoButton'), 0.4), S_(accept('go')), S_(until('run', gm_flag('RunStarted')), 0, 10),
                        S_(no_screen('running'), 1.0)],
    'tutclear': jelly() + [S_(do('skip title', skip), 1.0), S_(until('opening', gm_flag('OpeningOn')), 0, 4), S_(do('skip opening', skip), 1.0),
                           S_(until('wake', gm_flag('WakeOn')), 0, 6), S_(do('skip wake', skip), 2.5), S_(until('run', gm_flag('RunStarted')), 0, 8),
                           S_(do('skip tutorial', skip), 1.5), S_(until('tclear', lambda w: top(w) == 'WBP_TutorialClear'), 0, 15),
                           S_(expect('tutorial clear', 'WBP_TutorialClear', 'HomeButton'), 0.5), S_(accept('tclear')),
                           S_(until('home', level_is('L_Home')), 0, 15)],
    'main': mainst() + [S_(mark('slide')), S_(slide_watch, 0, 1.8), S_(until('start', lambda w: top(w) == 'WBP_MainStageStart'), 0, 8),
                        S_(expect('main start', 'WBP_MainStageStart', 'StartButton'), 1.2), S_(frame_ok('main start after slide-in'), 0),
                        S_(accept('start')), S_(until('warm', lambda w: not gp(gm(w), 'WaitingStart')), 0, 6), S_(no_screen('warm-up'), 1.5),
                        S_(do('gameover', lambda w: gm(w).call_method('ShowGameOver')), 0.5),
                        S_(until('go', lambda w: top(w) == 'WBP_GameOver'), 0, 6), S_(expect('game over', 'WBP_GameOver', 'RetryButton'), 0.5),
                        S_(do('tag', lambda w: gm(w).set_editor_property('tags', ['PRT_OLD']))), S_(accept('retry')),
                        S_(until('reopened', lambda w: gm(w) is not None and 'PRT_OLD' not in [str(t) for t in gm(w).get_editor_property('tags')]), 0, 15),
                        S_(do('once', lambda w: S['v'].__setitem__('lvl_t', time.time()))), W(2.5),
                        S_(until('start again', lambda w: top(w) == 'WBP_MainStageStart'), 0, 8),
                        S_(do('one retry', lambda w: CHK('game over: OK once = the map opened once (start screen again, accept count +1)',
                                                         rs(w).get_accept_count() >= 2, rs(w).get_last_log())))],
    'clear': mainst() + [S_(do('skip start', skip), 1.0), S_(until('begun', lambda w: gp(gm(w), 'WaitingStart') is False), 0, 3),
                         S_(until('warm', lambda w: bool(gp(actor_of(w, PL_CLS), 'IsWarmingUp'))), 0, 8),
                         S_(do('skip warm', skip), 0.5), S_(until('boss', gm_flag('BossActive')), 0, 45),
                         S_(do('skip boss', skip), 0.5), S_(until('clear2', lambda w: top(w) == 'WBP_StageClear2'), 0, 45),
                         S_(expect('stage clear', 'WBP_StageClear2', 'Btn_Train'), 0.8), S_(move_table('clear')), S_(goto('Btn_Train'), 0.2),
                         S_(accept('clear')), S_(until('home', level_is('L_Home')), 0, 15)],
    'train': home() + [S_(until('ready', lambda w: top(w) == 'WBP_Home'), 0.5, 8), S_(goto('Btn_TabTraining'), 0.2), S_(accept('tab')),
                       S_(goto('Btn_TrainPlay'), 0.6), S_(accept('trainplay')), S_(until('setup', lambda w: top(w) == 'WBP_TrainingSetup'), 0.3, 5),
                       S_(accept('start training'), 0.6), S_(until('hud', lambda w: top(w) == 'WBP_TrainingHUD'), 0.3, 10),
                       S_(expect('training HUD', 'WBP_TrainingHUD', 'Btn_Pause'), 0.5), S_(wander('training HUD', 15)),
                       S_(back('pause', 'WBP_TrainingHUD')),
                       S_(until('paused', lambda w: bool(gp(actor_of(w, HM_CLS), 'TrainPaused'))), 0.2, 4),
                       S_(do('pause menu', lambda w: CHK('pause menu: only 이어하기 / 홈 can be chosen, 이어하기 first',
                                                          sorted(c[0] for c in cands(w)) == ['Btn_Home', 'Btn_Resume'] and sel(w) == 'Btn_Resume', (sel(w), cands(w)))), 0.5),
                       S_(wander('pause menu', 10)),
                       S_(back('resume', 'WBP_TrainingHUD')),
                       S_(until('resumed', lambda w: gp(actor_of(w, HM_CLS), 'TrainPaused') is False), 0.2, 4),
                       S_(do('skip training', skip), 1.0), S_(until('done', lambda w: top(w) == 'WBP_TrainComplete'), 0, 8),
                       S_(expect('training complete', 'WBP_TrainComplete', 'Btn_Home'), 0.5), S_(accept('done home')),
                       S_(until('home', lambda w: top(w) == 'WBP_Home'), 0.3, 8)],
    'skip': mainst() + [S_(until('start', lambda w: top(w) == 'WBP_MainStageStart'), 0, 8),
                        S_(do('skip', lambda w: CHK('remote skip (= Ctrl+Space) on the start screen calls SkipKey', rs(w).remote_skip(), rs(w).get_last_log())), 0.5),
                        S_(until('begun', lambda w: gp(gm(w), 'WaitingStart') is False), 0, 4)],
    'titleprobe': jelly() + [S_(until('title', lambda w: top(w) == 'WBP_Title'), 0.3, 8), S_(do('probe', title_probe), 1.5)],
    'rects': home() + [S_(until('ready', lambda w: top(w) == 'WBP_Home'), 0.5, 8), S_(goto('Btn_Locker'), 0.3), S_(accept('locker')),
                       S_(until('locker', lambda w: top(w) == 'WBP_Locker'), 0.3, 5), S_(do('rects', lambda w: _L('rects', top(w), cands(w))), 0.8)],
    'reset': home() + [S_(until('ready', lambda w: top(w) == 'WBP_Home'), 0.5, 8), S_(do('settings0', remember_settings)),
                       S_(do('reset', lambda w: rs(w).exhibit_reset())), S_(until('jelly', level_is('L_JellyRoom')), 0, 10), W(1.0),
                       S_(do('checks', reset_checks)), S_(until('title', lambda w: top(w) == 'WBP_Title'), 0, 10),
                       S_(do('no black', lambda w: CHK('reset: black fade gone on the new level', not rs(w).is_fading(), rs(w).get_last_log())), 0.5)],
}


def build_plan():
    pl = []
    for sc in SCENES:
        pl.append((0.0, ('scene', sc), None))
        pl += PLANS[sc]
        pl.append((0.0, ('end', sc), None))
    return pl


def scene_end(sc):
    cs = [c for c in R['checks'] if c[0] == sc]
    npass = sum(1 for c in cs if c[2])
    R['marks'][sc] = {k: round(v - S['ts'], 2) for k, v in S['k'].items()}
    if 'slide' in S['v']:
        R['tables'].setdefault(sc, {})['slide'] = S['v'].pop('slide')
    _L('SCENE', sc, 'pass', npass, 'fail', len(cs) - npass)


def save():
    npass = sum(1 for c in R['checks'] if c[2]); nfail = len(R['checks']) - npass
    R['result'] = {'pass': npass, 'fail': nfail}
    open(OUTD + 'prt_%s.json' % '_'.join(SCENES)[:60], 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1, default=str))
    return npass, nfail


def stop(msg):
    S['i'] = 10 ** 6
    npass, nfail = save()
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    _L('RESULT', 'pass', npass, 'fail', nfail, '|', msg)


def _tick(dt):
    try:
        plan = S['plan']
        if S['i'] >= len(plan):
            if S['i'] < 10 ** 6:
                stop('done')
            return
        w = world()
        if w is None:
            stop('no game world'); return
        at, fn, tmo = plan[S['i']]
        if isinstance(fn, tuple):
            kind, sc = fn
            if kind == 'scene':
                S['scene'] = sc; S['k'] = {}; S['ts'] = 0.0; S['abort'] = False
                _L('scene', sc)
            else:
                scene_end(sc)
            S['i'] += 1; S['last'] = time.time()
            return
        if S.get('abort'):
            while S['i'] < len(plan) and not (isinstance(plan[S['i']][1], tuple) and plan[S['i']][1][0] == 'end'):
                S['i'] += 1
            return
        if time.time() - S['last'] < at:
            return
        if tmo and S['deadline'] is None:
            S['deadline'] = time.time() + tmo
        done = fn(w)
        if not done:
            if S['deadline'] and time.time() > S['deadline']:
                if fn is slide_watch:
                    done = True
                else:
                    CHK('step %d (%s) finished in time' % (S['i'], getattr(fn, '__name__', '?')), False, (top(w), sel(w)))
                    S['abort'] = True; S['deadline'] = None
                    return
            else:
                return
        S['deadline'] = None
        S['i'] += 1
        S['last'] = time.time()
    except Exception:
        CHK('no script error', False, traceback.format_exc().replace('\n', ' / ')[-700:])
        S['abort'] = True


S['plan'] = build_plan()
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', SCENES)
