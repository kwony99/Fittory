# pie_wake_test.py - Play tests of the bunny wake scene (2026-12-13, HANDOFF 61)
# StartPIE on any map (editor not saving anything), then in the Output Log:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_wake_test.py',encoding='utf-8').read(), {'WKT': 'hud'})
# Scenes (WKT):
#   'hud'     the HUD card (Task 2): icons for 전신 / 골반 / 완료, SetCardCount shows "n/5" and shortens the bar,
#             a new card clears the count
#   'widget'  the wake widget (Task 3) made by GM.StartWake on L_JellyRoom?NoOpening, start screen removed, webcam Python stopped,
#             three runs (each on a freshly opened map): A = normal (full body found in 03, turns one by one in the wait),
#             B = early full body (during 01) + turns queued in 02 + turns during the 4th turn's voice (max 5),
#             C = the widget removed in 02 (players close). The widget state is sampled every tick (>= 20 ms apart) into
#             the json 'trace', the checks are computed from the trace at the end of each run
#   'flow'    the whole start (Task 4) on L_JellyRoom with the opening: TitleStart -> 2 s -> OpeningEnd -> the wake scene
#             (no start screen, ambience but no music) -> fake OSC trackok / hipcircle x5 / tracklost -> button click ->
#             "정말?! ...좋아, 해 보자!" -> the run starts with the wind gauge full; then a second run with SkipWake = true
#             (the old start screen comes back)
#   'noopening' L_JellyRoom?NoOpening (the tutorial's 다시 하기): start screen -> BeginTutorial -> 3D warm-up -> OSC hipcircle x5 -> run
# 12/15 (HANDOFF 67): the sound member's voices. Lines run on the widget's talk clock (TalkT / TalkGroup), the wait starts after
#   02 and the ask talk, the end after 06 and the rise talk, turns 2 / 3 / 4 say S3_02 in parts, the GM's bunny voice is traced
#   ('vo') and checked for order and for not being cut, the clip sounds run at volume 0.
# Every check logs 'CLAUDE| WKT PASS|FAIL <name> <info>', the end logs 'CLAUDE| WKT RESULT <scene> pass N fail M'.
# Results: Saved/ClaudeSurvey/wake/wkt_<scene>.json. Pictures ('shot showui' -> Saved/Screenshots/WindowsEditor) only while the
# editor window is not minimized (CLAUDE.md: a picture of a minimized editor crashes it later).
import unreal, time, json, os, traceback

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/wake/'
os.makedirs(OUTD, exist_ok=True)
SCENE = globals().get('WKT', 'hud')
GM_CLS = '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'
PL_CLS = '/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'
S43 = 1920 / 1672
BAR_FULL, BAR_SHORT = 320 * S43, 265 * S43
R = {'scene': SCENE, 'checks': [], 'log': [], 'shots': []}
S = {'h': None, 't0': time.time(), 'i': 0, 'mark': None, 'level': None, 'deadline': None}


def _L(*a):
    unreal.log('CLAUDE| WKT ' + ' '.join(str(x) for x in a))


def CHK(name, cond, info=''):
    R['checks'].append([name, bool(cond), str(info)])
    _L('PASS' if cond else 'FAIL', name, info)


def _safe_shot(w, tag):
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
        unreal.SystemLibrary.execute_console_command(w, 'shot showui')
        R['shots'].append([tag, round(time.time(), 2)])
    else:
        _L('SHOT skipped (editor window minimized or not found)', tag)
    return ok


def world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()


def actor_of(w, cls):
    a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, cls))
    return a[0] if a else None


def gm_of(w):
    return actor_of(w, GM_CLS)


def wprop(o, k):
    if o is None:
        return None
    try:
        return o.get_editor_property(k)
    except Exception:
        return None


def hud_of(w):
    return wprop(actor_of(w, PL_CLS), 'SubtitleWidget')


def img_name(img):
    try:
        r = img.get_editor_property('brush').get_editor_property('resource_object')
        return r.get_name() if r else None
    except Exception as ex:
        return 'err %s' % ex


def T(s):
    return unreal.Text(s)


# ---------------- common steps ----------------
def open_map(name, opts=''):
    def f(w, gm):
        S['level'] = name
        if gm is not None:
            gm.set_editor_property('tags', list(gm.get_editor_property('tags')) + ['WKT_OLD'])
        unreal.GameplayStatics.open_level(w, name, True, opts)
        _L('open', name, opts)
        return True
    return f


def wait_map(w, gm):
    if gm is None or unreal.GameplayStatics.get_current_level_name(w) != S['level']:
        return False
    if 'WKT_OLD' in [str(t) for t in gm.get_editor_property('tags')] or hud_of(w) is None:
        return False
    S['mark'] = time.time()
    _L('map ready', S['level'])
    return True


def shot(tag):
    def f(w, gm):
        _safe_shot(w, tag)
        return True
    return f


def clear_start(w, gm):
    sw = wprop(gm, 'StartWidget')
    if sw is not None:
        sw.remove_from_parent()
    return True


# ---------------- 'hud' ----------------
def card(title, name):
    def f(w, gm):
        hud_of(w).call_method('ShowActionCard', (T(title), T(name), None))
        return True
    return f


def hold(p):
    def f(w, gm):
        hud_of(w).call_method('SetHoldBar', (float(p),))
        return True
    return f


def count(s):
    def f(w, gm):
        try:
            hud_of(w).call_method('SetCardCount', (T(s),))
        except Exception as ex:
            CHK('SetCardCount("%s") exists' % s, False, ex)
        return True
    return f


def expect_card(tag, tex, title=None, name=None):
    def f(w, gm):
        hud = hud_of(w)
        n = img_name(wprop(hud, 'CardImage'))
        CHK(tag + ' icon ' + tex, n == tex, n)
        if title is not None:
            t1, t2 = str(wprop(hud, 'CardTitle').get_text()), str(wprop(hud, 'CardName').get_text())
            CHK(tag + ' texts', (t1, t2) == (title, name), (t1, t2))
        return True
    return f


def expect_count(tag, shown, text=None, bar_w=None):
    def f(w, gm):
        hud = hud_of(w)
        cc = wprop(hud, 'CardCount')
        if cc is None:
            CHK(tag + ' CardCount exists', False)
            return True
        CHK(tag + (' count shown' if shown else ' count hidden'), cc.is_visible() == shown, cc.get_visibility())
        if text is not None:
            CHK(tag + ' count text ' + text, str(cc.get_text()) == text, str(cc.get_text()))
        if bar_w is not None:
            sz = wprop(hud, 'TimeBarBox').get_editor_property('slot').get_size()
            CHK(tag + ' bar width %.1f' % bar_w, abs(sz.x - bar_w) < 1.0, round(sz.x, 1))
        return True
    return f



# ---------------- 'widget' ----------------
WB_CLS = '/Game/_Jelly/Wake/WBP_BunnyWake.WBP_BunnyWake_C'
MPS = [unreal.load_asset('/Game/_Jelly/Wake/MP_Wake%02d' % n) for n in (1, 2, 3, 6, 7)]
CLIP_LEN = [2.4, 7.2, 25.6, 9.7, 25.6]
PHN = ['look', 'detect', 'toask', 'ask', 'wait', 'rise', 'end', 'done']
# (group, talk time, line) - the same table build_wake_widget.py makes (group 0 = 01, 1 = ask from 02, 2 = rise from 06)
LINES = [(0, 0.32, '온몸이 화면에 보이도록 서 줘.'), (1, 0.08, '앗! 보인다...!'), (1, 1.74, '너 움직일 수 있구나. 다행이다...'),
         (1, 4.78, '근데 나는... 태엽이 다 풀려서 몸이 하나도 안 움직여.'), (1, 9.25, '으, 저 소리 점점 가까워지는데...'),
         (1, 12.39, '등에 태엽 있지? 너가 감아줄래? 부탁할게!'), (2, 2.58, '고마워. 네가 아니었으면 난 지금쯤...'),
         (2, 6.78, '나 혼자서는 태엽이 금방 풀리니까...'), (2, 10.02, '같이 가 줄 수 있어?')]
ASK_END, RISE_END, CARD_AT = 16.32, 11.6, 12.39
GUIDE = '허리에 손을 올리고 골반을 크게 돌려 줘!'
TURN_VO = [('VO_BUNNY_S3_02_1', '귀가 움직여...'), ('VO_BUNNY_S3_02_2', '팔도!'), ('VO_BUNNY_S3_02_3', '조금만 더, 조금만...')]
CUE_AT = 0.05
VLEN = {'VO_BUNNY_S2_03': 4.25, 'VO_BUNNY_S2_04': 7.16, 'VO_BUNNY_S3_01': 3.63, 'VO_BUNNY_S4_01': 3.75, 'VO_BUNNY_S4_05': 4.52,
        'VO_BUNNY_S3_02_1': 1.34, 'VO_BUNNY_S3_02_2': 0.82, 'VO_BUNNY_S3_02_3': 1.89, 'VO_BUNNY_EN_04': 3.34}
VO_A = ['VO_BUNNY_S2_03', 'VO_BUNNY_S2_04', 'VO_BUNNY_S3_01', 'VO_BUNNY_EN_04', 'VO_BUNNY_S3_02_1', 'VO_BUNNY_S3_02_2',
        'VO_BUNNY_S3_02_3', 'VO_BUNNY_S4_01', 'VO_BUNNY_S4_05']
VO_B = [v for v in VO_A if v != 'VO_BUNNY_EN_04']
W = {'w': None, 't0': None, 'trace': [], 'acts': [], 'run': None}


def stop_rt(w, gm):
    gi = unreal.GameplayStatics.get_game_instance(w).get_path_name()
    rt = [o for o in (unreal.find_object(None, gi + '.FittoryRuntimeSubsystem_%d' % i) for i in range(4)) if o]
    if rt:
        rt[0].stop_runtime()
    _L('webcam python stopped', bool(rt))
    return True


def txt(o, k):
    x = wprop(o, k)
    try:
        return str(x.get_text()) if x is not None else None
    except Exception:
        return None


def vis(o, k):
    x = wprop(o, k)
    try:
        return bool(x.is_visible()) if x is not None else None
    except Exception:
        return None


def secs(m):
    try:
        return round(unreal.MathLibrary.get_total_seconds(m.get_time()), 3)
    except Exception:
        return None


def sample(w):
    wd = W['w']
    if wd is None or W['t0'] is None:
        return
    t = time.time() - W['t0']
    if W['trace'] and t - W['trace'][-1]['t'] < 0.02:
        return
    hud = hud_of(w)
    d = {'t': round(t, 3)}
    for k in ('Phase', 'Accepted', 'Finished', 'ActiveClip', 'ShownClip', 'PendingClip', 'FullBodyOK', 'VoiceTurn',
              'TalkGroup', 'TalkOn', 'Clip02Done', 'Clip06Done', 'VoiceIdx'):
        d[k] = wprop(wd, k)
    for k in ('ClipTime', 'TurnTime', 'VoiceTime', 'BlendAlpha', 'BlendT', 'TalkT', 'VoiceLen'):
        v = wprop(wd, k)
        d[k] = round(v, 3) if isinstance(v, float) else v
    for k in ('KeyClip', 'MouthClip', 'KeyArc', 'BlendA'):
        d[k] = vis(wd, k)
    for k in ('KeySheet', 'MouthSheet'):
        x = wprop(wd, k)
        try:
            p = x.get_editor_property('slot').get_position(); d[k] = [round(p.x), round(p.y)]
        except Exception:
            d[k] = None
    d['mp'] = [secs(m) for m in MPS]
    d['card'] = [txt(hud, 'CardTitle'), txt(hud, 'CardName')]
    cc = wprop(hud, 'CardCount')
    d['count'] = str(cc.get_text()) if cc is not None and cc.is_visible() else ''
    d['bar'] = vis(hud, 'TimeBarBox')
    d['sub'] = txt(hud, 'SubtitleText')
    d['spk'] = txt(hud, 'SpeakerText')
    sa = wprop(hud, 'SubAlpha')
    d['sub_a'] = round(sa, 2) if isinstance(sa, float) else sa
    ha = wprop(hud, 'SubHideAt')                          # ShowLineAs: hide at game time + Duration
    d['hide_left'] = round(ha - unreal.GameplayStatics.get_time_seconds(w), 1) if isinstance(ha, float) else None
    go = wprop(wd, 'GoWidget')
    d['go'] = vis(go, 'GoButton')
    pc = unreal.GameplayStatics.get_player_controller(w, 0)
    d['cursor'] = wprop(pc, 'show_mouse_cursor')
    gm = wprop(wd, 'GM')
    bv = wprop(gm, 'BunnyVoice') if gm is not None else None
    try:
        d['vo'] = bv.get_editor_property('sound').get_name() if bv is not None and bv.is_playing() else ''
    except Exception:
        d['vo'] = None
    W['trace'].append(d)


def make_wake(run):
    def f(w, gm):
        W['run'] = run
        # Create Widget is not callable from Python: the GM's StartWake makes the widget (Z -1), sets up the clip sounds
        # and calls StartScene (Task 3 owns StartWake; the opening hook that calls it comes with Task 4)
        try:
            gm.call_method('StartWake')
        except Exception as ex:
            CHK(run + ' GM StartWake exists', False, ex)
            stop('no StartWake'); return True
        wd = wprop(gm, 'WakeWidget')
        if wd is None:
            CHK(run + ' StartWake made the widget', False)
            stop('no widget'); return True
        W['w'] = wd; W['trace'] = []; W['acts'] = []
        W['t0'] = time.time(); S['mark'] = time.time()
        _L(run, 'StartScene')
        return True
    return f


def act(name):
    def f(w, gm):
        W['w'].call_method(name)
        W['acts'].append([round(time.time() - W['t0'], 3), name])
        return True
    return f


def wait_until(cond, label):
    def f(w, gm):
        if W['trace'] and cond(W['trace'][-1]):
            S['mark'] = time.time(); _L(W['run'], 'reached', label, round(time.time() - W['t0'], 2))
            return True
        return False
    f.__name__ = 'wait ' + label
    return f


def remove_wake(w, gm):
    W['w'].remove_from_parent()
    _L(W['run'], 'widget removed')
    return True


def _turns(tr):
    starts, ends = [], []
    prev = None
    for d in tr:
        tt = d['TurnTime']
        pt = prev['TurnTime'] if prev is not None else None
        # a queued turn can start on the frame the last one ended (or on a frame the sampler missed), so
        # TurnTime dropping counts as a new turn as well as TurnTime coming back from -1
        if isinstance(tt, float) and tt >= 0 and (not isinstance(pt, float) or pt < 0 or tt < pt):
            starts.append([round(d['t'] - tt, 3), d['Finished'], d['VoiceTurn']])
        if prev is not None and isinstance(d['Finished'], int) and isinstance(prev['Finished'], int) and d['Finished'] > prev['Finished']:
            ends.append(d['t'])
        prev = d
    return starts, ends


TURN_WANT = [0.8, 0.9, 0.9, 0.9, 0.8]
TURN_SLATE_MAX_DT = 0.125     # Slate clamps a widget's tick delta to 1/8 s


def _turn_ends(tr):
    """For each finished turn: [last TurnTime seen before it finished, wall seconds of the frame that finished it]."""
    out = []
    for i in range(1, len(tr)):
        a, b = tr[i - 1], tr[i]
        if isinstance(a['Finished'], int) and isinstance(b['Finished'], int) and b['Finished'] > a['Finished']:
            out.append([a['TurnTime'], round(b['t'] - a['t'], 3)])
    return out


def turn_length_check(tr):
    # Measured on the widget's own clock (TurnTime), not the wall clock: a test screenshot can stall one frame
    # for 0.2 s while the widget only gets Slate's clamped 1/8 s delta (12/13 'B' run: wall 1.012 s, widget 0.924 s).
    # A turn ends on the first tick where TurnTime reaches its length, so the last TurnTime seen is just under it
    # (0.02 s slack: the sampler's wall time of that frame jitters a few ms against the widget's delta).
    ends = _turn_ends(tr)
    lens = [round(last + min(dtw, TURN_SLATE_MAX_DT), 3) if isinstance(last, float) else None for last, dtw in ends]
    ok = len(ends) == 5 and all(isinstance(last, float) and last < TURN_WANT[k] + 0.0015     # the trace rounds to 3 decimals
                                and last + min(dtw, TURN_SLATE_MAX_DT) >= TURN_WANT[k] - 0.02
                                for k, (last, dtw) in enumerate(ends))
    return ok, lens


def voice_segments(tr):
    segs = []
    for d in tr:
        v = d.get('vo') or ''
        if segs and segs[-1][0] == v:
            segs[-1][2] = d['t']
        else:
            segs.append([v, d['t'], d['t']])
    return [s_ for s_ in segs if s_[0]]


def check_common(run, tr, want_phases, want_vo):
    seq = []
    for d in tr:
        if not seq or seq[-1] != d['Phase']:
            seq.append(d['Phase'])
    CHK(run + ' order ' + '>'.join(PHN[p] for p in want_phases if isinstance(p, int)), seq == want_phases, seq)
    starts, ends = _turns(tr)
    CHK(run + ' 5 turns', len(starts) == 5 and len(ends) == 5, (starts, ends))
    if len(starts) == 5 and len(ends) == 5:
        ok, detail = turn_length_check(tr)
        CHK(run + ' turn lengths 0.8 / voice turns 2-4 0.9 (widget clock)', ok, detail)
        gaps = [round(starts[k + 1][0] - starts[k][0], 3) for k in range(4)]
        CHK(run + ' turns start >= 0.8 s apart', all(g >= 0.78 for g in gaps), gaps)
        CHK(run + ' turns 2 / 3 / 4 are the voice turns', [s[2] for s in starts] == [False, True, True, True, False], [s[2] for s in starts])
        waits = [round(starts[k + 1][0] - starts[k][0], 3) for k in (1, 2, 3)]
        CHK(run + ' the next turn waits for each turn voice', all(waits[i] >= VLEN[TURN_VO[i][0]] - 0.05 for i in range(3)), waits)
        # the wind gauge = finished turns: the card count follows
        cnt = [d['count'] for d in tr if ends[1] + 0.05 < d['t'] < ends[2] - 0.05]     # 2/5 until the 3rd turn ends
        CHK(run + ' count 2/5 after the 2nd turn', bool(cnt) and all(c == '2/5' for c in cnt), cnt[:3])
    # key / mouth / arcs only while turning, key frame from the turn time
    bad_key, bad_pos, bad_mouth = [], [], []
    for d in tr:
        tt, vt = d['TurnTime'], d['VoiceTime']
        if isinstance(tt, float):
            if tt >= 0.06 and d['KeyClip'] is not True:
                bad_key.append(d['t'])
            if tt < 0 and d['KeyClip'] is True and d['Phase'] not in (5, 6, 7):
                bad_key.append(d['t'])
            if tt >= 0.06 and d['KeySheet']:
                f = int((tt - (0.10 if d['VoiceTurn'] else 0.0)) * 30)
                f = max(0, min(23, f))
                ok_frames = {max(0, min(23, f + e)) for e in (-1, 0, 1)}
                if not any(d['KeySheet'] == [-(q % 6) * 160, -(q // 6) * 144] for q in ok_frames):
                    bad_pos.append([d['t'], tt, d['KeySheet']])
        if isinstance(vt, float):
            mend = min(1.4, d['VoiceLen'] if isinstance(d['VoiceLen'], float) else 1.4)
            if 0.06 <= vt <= mend - 0.06 and d['MouthClip'] is not True:
                bad_mouth.append(d['t'])
            if (vt < 0 or vt > mend + 0.06) and d['MouthClip'] is True:
                bad_mouth.append(d['t'])
    CHK(run + ' key picture only while turning', len(bad_key) <= 2, bad_key[:6])
    CHK(run + ' key frame = turn time x 30', len(bad_pos) <= 2, bad_pos[:4])
    CHK(run + ' mouth only in the voice (first 1.4 s at most)', len(bad_mouth) <= 3, bad_mouth[:6])
    # blends: start outside 03 frames 55..69, 5th turn blend >= 0.44 s into the turn, 06 after a full blend
    blends = []
    prev = None
    for d in tr:
        bt = d['BlendT']
        if isinstance(bt, float) and bt >= 0 and (prev is None or not isinstance(prev['BlendT'], float) or prev['BlendT'] < 0):
            t03 = (d['mp'][2] or 0) - bt
            blends.append([round(d['t'] - bt, 3), int(t03 * 30) % 96, d['Phase']])
        prev = d
    CHK(run + ' blends start outside 03 frames 55..69', blends and all(not (56 <= b[1] <= 68) for b in blends), blends)
    if len(starts) == 5:
        b5 = [b for b in blends if b[2] == 4]
        CHK(run + ' last blend starts >= 0.44 s into the 5th turn', bool(b5) and b5[0][0] >= starts[4][0] + 0.44 - 0.03,
            (b5, starts[4][0]))
    sw = [k for k in range(1, len(tr)) if tr[k]['ActiveClip'] == 3 and tr[k - 1]['ActiveClip'] != 3]
    CHK(run + ' 06 starts after a full blend', bool(sw) and (tr[sw[0] - 1]['BlendAlpha'] or 0) >= 0.99,
        tr[sw[0] - 1]['BlendAlpha'] if sw else None)
    # a new picture only once its player has a fresh frame
    hold = []
    for k in range(1, len(tr)):
        a, b = tr[k - 1]['ShownClip'], tr[k]['ShownClip']
        if isinstance(b, int) and b >= 0 and a != b:
            hold.append([tr[k]['t'], b, tr[k]['mp'][b]])
    CHK(run + ' each clip shown only after 0.07 s of play', hold and all(h[2] is not None and 0.069 <= h[2] <= 0.6 for h in hold), hold)
    # card: 전신 인식 without bar -> 골반 돌리기 0/5 at 02 4.98 s -> 태엽 충전 완료 5/5
    first = [d for d in tr if d['t'] < 1.0]
    CHK(run + ' card 카메라 설정 / 전신 인식, no bar', bool(first) and all(d['card'] == ['카메라 설정', '전신 인식'] and d['bar'] is False
                                                                for d in first[3:]), first[-1]['card'] if first else None)
    hip = [d for d in tr if d['card'][1] == '골반 돌리기']
    CHK(run + ' card 골반 돌리기 with "등에 태엽 있지?" (talk %.2f s)' % CARD_AT,
        bool(hip) and hip[0]['TalkGroup'] == 1 and CARD_AT <= (hip[0]['TalkT'] or 0) <= CARD_AT + 0.25,
        (hip[0]['TalkGroup'], hip[0]['TalkT']) if hip else None)
    CHK(run + ' card count 0/5 + bar at the switch', bool(hip) and hip[0]['count'] == '0/5' and hip[0]['bar'] is True,
        (hip[0]['count'], hip[0]['bar']) if hip else None)
    done = [d for d in tr if d['Finished'] == 5]
    CHK(run + ' card 태엽 충전 완료 5/5', bool(done) and done[-1]['card'] == ['준비운동', '태엽 충전 완료'] and done[-1]['count'] == '5/5',
        (done[-1]['card'], done[-1]['count']) if done else None)
    # subtitles at their talk times
    bad_lines = []
    flat = lambda x: ''.join((x or '').split())          # the HUD breaks long lines with '\n'
    for grp, tl, line in LINES:
        hit = [d for d in tr if flat(d['sub']) == flat(line)]
        if not hit or hit[0]['TalkGroup'] != grp or not (tl - 0.01 <= (hit[0]['TalkT'] or -9) <= tl + 0.25):
            bad_lines.append([line[:8], (hit[0]['TalkGroup'], hit[0]['TalkT']) if hit else None])
    CHK(run + ' 9 lines at their talk times', not bad_lines, bad_lines)
    first01 = [d for d in tr if flat(d['sub']) == flat(LINES[0][2])]
    CHK(run + ' 01 line stays until the next line (hides after >= 600 s)', bool(first01) and (first01[0]['hide_left'] or 0) >= 600,
        first01[0]['hide_left'] if first01 else None)
    # 12/15 오후: the 01 line is a guide (name '안내'), the others are the bunny's
    sp1 = [d.get('spk') for d in tr if flat(d['sub']) == flat(LINES[1][2])]
    CHK(run + ' 01 line named 안내, the bunny lines 버니', bool(first01) and '안내' in (first01[0].get('spk') or '')
        and bool(sp1) and '버니' in (sp1[0] or ''), (first01[0].get('spk') if first01 else None, sp1[0] if sp1 else None))
    bad_cue = []
    for v, cue in TURN_VO:
        c = [d for d in tr if flat(d['sub']) == flat(cue)]
        if not c or not (CUE_AT - 0.01 <= (c[0]['VoiceTime'] or -1) <= 0.3):
            bad_cue.append([cue, c[0]['VoiceTime'] if c else None])
    CHK(run + ' turn voice lines at +%.2f s of their voice' % CUE_AT, not bad_cue, bad_cue)
    # the ask talk: 02 ends into the 03 idle, the wait comes after the talk
    idle = [d for d in tr if d['Phase'] == 3 and d['Clip02Done'] is True]
    CHK(run + ' 03 idle while the ask talk goes on', bool(idle) and all(d['ActiveClip'] == 2 for d in idle[2:]),
        sorted({d['ActiveClip'] for d in idle}))
    w4 = [k for k in range(1, len(tr)) if tr[k]['Phase'] == 4 and tr[k - 1]['Phase'] != 4]
    CHK(run + ' wait after 02 ended and the ask talk (%.2f s)' % ASK_END,
        bool(w4) and tr[w4[0] - 1]['Clip02Done'] is True and (tr[w4[0] - 1]['TalkT'] or 0) >= ASK_END - 0.15,
        (tr[w4[0] - 1]['Clip02Done'], tr[w4[0] - 1]['TalkT']) if w4 else None)
    # the bunny's voices: order, none cut short
    segs = voice_segments([d for d in tr if isinstance(d['Phase'], int) and d['Phase'] < 7])   # not the S4_06 after 같이 가자
    names = [x[0] for x in segs]
    CHK(run + ' voices in order', names == want_vo, names)
    short = [[n, round(b - a, 2)] for n, a, b in segs if n in VLEN and b - a < VLEN[n] - 0.3]
    CHK(run + ' no voice cut short', not short, short)
    # the clip sounds' volume is not readable from Python (MediaSoundComponent): build_wake_voice.py 'verify' checks the
    # StartWake nodes, the 'flow' scene records the mix (wkt_flow.wav, wake_rec_check.py: no clip voice, the bunny voices)
    # end: after 06 (9.7 s) the 07 loop + the button + cursor
    e = [k for k in range(1, len(tr)) if tr[k]['Phase'] == 6 and tr[k - 1]['Phase'] != 6]
    CHK(run + ' end after 06 played out and the rise talk (%.2f s)' % RISE_END,
        bool(e) and tr[e[0] - 1]['Clip06Done'] is True and (tr[e[0] - 1]['TalkT'] or 0) >= RISE_END - 0.15,
        (tr[e[0] - 1]['Clip06Done'], tr[e[0] - 1]['TalkT']) if e else None)
    late = [d for d in tr if d['Phase'] == 6 and d['t'] > (tr[e[0]]['t'] + 0.5 if e else 1e9)]
    CHK(run + ' the last line fades as the button comes (no overlap)', bool(late) and (late[-1]['sub_a'] or 0) < 0.1,
        late[-1]['sub_a'] if late else None)
    CHK(run + ' button + cursor in the end', bool(late) and late[-1]['go'] is True and late[-1]['cursor'] is True,
        (late[-1]['go'], late[-1]['cursor']) if late else None)
    CHK(run + ' 07 loops in the end', bool(late) and late[-1]['ActiveClip'] == 4 and late[-1]['ShownClip'] == 4,
        (late[-1]['ActiveClip'], late[-1]['ShownClip']) if late else None)
    return starts, ends


def check_A(w, gm):
    tr = W['trace']
    starts, ends = check_common('A', tr, [0, 1, 2, 3, 4, 5, 6, 7], VO_A)
    g = [d for d in tr if d['sub'] == GUIDE]
    CHK('A guide line when the wait starts with no turn', bool(g) and g[0]['Phase'] == 4, g[0]['Phase'] if g else None)
    CHK('A guide line stays until the first turn (hides after >= 600 s)', bool(g) and (g[0]['hide_left'] or 0) >= 600,
        g[0]['hide_left'] if g else None)
    if starts:
        after = [d for d in tr if starts[0][0] + 0.6 <= d['t'] <= starts[0][0] + 0.8]
        CHK('A guide line goes away at the first turn', bool(after) and all((d['sub_a'] or 0) < 0.5 for d in after),
            [d['sub_a'] for d in after][:3])
    last = tr[-1]
    # 12/14: after WakeDone the GM holds the button widget (the scene's GoWidget is None) -> not visible either way
    CHK('A Enter -> done, button + cursor off', last['Phase'] == 7 and last['go'] is not True and last['cursor'] is False,
        (last['Phase'], last['go'], last['cursor']))
    save_trace('A')
    return True


def check_B(w, gm):
    tr = W['trace']
    check_common('B', tr, [0, 3, 4, 5, 6], VO_B)
    look = [d for d in tr if d['Phase'] == 0]
    CHK('B turn in look ignored', bool(look) and all(d['Accepted'] == 0 for d in look), look[-1]['Accepted'] if look else None)
    CHK('B full body in look remembered', any(d['FullBodyOK'] for d in look))
    sw = [k for k in range(1, len(tr)) if tr[k]['Phase'] == 3 and tr[k - 1]['Phase'] == 0]
    CHK('B 01 plays to the end before 02', bool(sw) and (tr[sw[0] - 1]['mp'][0] or 0) >= 2.2, tr[sw[0] - 1]['mp'][0] if sw else None)
    CHK('B at most 5 turns accepted', max(d['Accepted'] or 0 for d in tr) == 5, max(d['Accepted'] or 0 for d in tr))
    CHK('B no guide line (turns were queued)', not any(d['sub'] == GUIDE for d in tr))
    save_trace('B')
    return True


def check_C(w, gm):
    closed = [m.is_closed() for m in MPS]
    CHK('C players closed after the widget is removed', all(closed), closed)
    go = wprop(W['w'], 'GoWidget')
    CHK('C button widget removed too', go is None or not go.is_in_viewport(), go.is_in_viewport() if go else None)
    save_trace('C')
    return True


def save_trace(run):
    R.setdefault('runs', {})[run] = {'acts': list(W['acts']), 'trace': list(W['trace'])}
    W['w'] = None; W['t0'] = None                 # no more samples until the next run's StartScene


def run_steps(run, extra):
    return [(0.0, open_map('L_JellyRoom', 'NoOpening'), None), (0.0, wait_map, 40), (0.3, stop_rt, None),
            (0.5, clear_start, None), (1.0, make_wake(run), None)] + extra



# ---------------- 'flow' / 'noopening' ----------------
import socket, struct
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)


def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)


def osc_send(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))


def osc(method):
    def f(w, gm):
        osc_send('/jelly/' + method)
        F['acts'].append([round(time.time() - (F['t0'] or time.time()), 2), method])
        return True
    f.__name__ = 'osc ' + method
    return f


F = {'t0': None, 'acts': [], 'log': [], 'skip': False}


def rec_on(w, gm):
    # 12/15: the whole wake scene into Saved/ClaudeSurvey/wake/wkt_flow.wav (AudioMixer output, like pie_sound_test.py)
    unreal.AudioMixerLibrary.start_recording_output(w, 150.0)
    F['rec_t0'] = time.time(); _L('recording on')
    return True


def rec_off(w, gm):
    unreal.AudioMixerLibrary.stop_recording_output(w, unreal.AudioRecordingExportType.WAV_FILE, 'wkt_flow', OUTD)
    F['rec_sec'] = round(time.time() - F['rec_t0'], 2); _L('recording off', F['rec_sec'])
    return True


def fstate(w, gm):
    pl = actor_of(w, PL_CLS)
    hud = hud_of(w)
    d = {'t': round(time.time() - (F['t0'] or time.time()), 2)}
    for k in ('WakeOn', 'SkipWake', 'OpeningOn', 'TitleOn', 'WaitingStart', 'RunStarted'):
        d[k] = wprop(gm, k)
    wd = wprop(gm, 'WakeWidget')
    d['wake'] = bool(wd) and wd.is_in_viewport()
    d['phase'] = wprop(wd, 'Phase') if wd else None
    sw = wprop(gm, 'StartWidget')
    d['start_screen'] = bool(sw) and sw.is_in_viewport()
    mn = wprop(gm, 'MusicNow')
    d['music'] = mn.get_name() if mn else None
    ma = wprop(gm, 'MusicAudio')
    d['music_on'] = bool(ma) and ma.is_playing()
    am = wprop(gm, 'AmbAudio')
    d['amb_on'] = bool(am) and am.is_playing()
    d['sub'] = txt(hud, 'SubtitleText')
    sa = wprop(hud, 'SubAlpha')
    d['sub_a'] = round(sa, 2) if isinstance(sa, float) else sa
    d['card'] = vis(hud, 'ActionCard')
    d['wind'] = wprop(pl, 'WindGauge')
    d['warming'] = wprop(pl, 'IsWarmingUp')
    try:
        d['px'] = round(pl.get_actor_location().x, 1)
        d['bx'] = round(actor_of(w, '/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C').get_actor_location().x, 1)
    except Exception:
        d['px'] = d['bx'] = None
    d['players_closed'] = [m.is_closed() for m in MPS]
    d['mp'] = [secs(m) for m in MPS]
    try:
        d['snd'] = [[c.get_name(), c.is_playing()] for c in gm.get_components_by_class(unreal.MediaSoundComponent)]
    except Exception:
        d['snd'] = None
    return d


def frec(tag):
    def f(w, gm):
        d = fstate(w, gm); d['tag'] = tag
        F['log'].append(d)
        _L(tag, json.dumps(d, ensure_ascii=False, default=str)[:400])
        return True
    return f


def gm_call(name):
    def f(w, gm):
        gm.call_method(name)
        _L('gm', name)
        return True
    f.__name__ = 'gm ' + name
    return f


def set_skip(v):
    def f(w, gm):
        gm.set_editor_property('SkipWake', v)
        return True
    return f


def flow_mark(w, gm):
    F['t0'] = time.time()
    return True


def wake_phase(ph):
    def f(w, gm):
        wd = wprop(gm, 'WakeWidget')
        if wd is not None and wprop(wd, 'Phase') == ph:
            S['mark'] = time.time(); _L('wake phase', PHN[ph], round(time.time() - F['t0'], 2))
            return True
        return False
    f.__name__ = 'wake phase %d' % ph
    return f


def click_go(w, gm):
    wd = wprop(gm, 'WakeWidget')
    F['gow'] = wprop(wd, 'GoWidget')                      # the black of the end lives here (fade_watch)
    btn = wprop(F['gow'], 'GoButton')
    try:
        btn.on_clicked.broadcast()
        F['click'] = 'button'
    except Exception as ex:
        _L('button broadcast failed', ex, '-> PressEnter')
        wd.call_method('PressEnter'); F['click'] = 'PressEnter'
    return True


def fade_watch(w, gm):
    # from WakeDone (WakeOn false) for 1.5 s: the go widget's black should stay over the HUD, then fade out in 0.8 s and go
    now = time.time()
    if F.get('done_t') is None:
        if wprop(gm, 'WakeOn') is False:
            F['done_t'] = now
        else:
            return False
    gow = F.get('gow')
    d = {'t': round(now - F['done_t'], 3)}
    try:
        d['in_vp'] = bool(gow) and gow.is_in_viewport()
    except Exception:
        d['in_vp'] = None
    fd = wprop(gow, 'Fade') if gow else None
    try:
        d['op'] = round(fd.get_render_opacity(), 3) if fd else None
        d['vis'] = str(fd.get_visibility()) if fd else None
    except Exception:
        d['op'] = d['vis'] = None
    # (the camera fade amount is not readable from Python: build_wake_gm.py 'verify' checks there is no Start Camera Fade)
    F.setdefault('fade', []).append(d)
    if now - F['done_t'] >= 1.5:
        S['mark'] = now
        return True
    return False


def wait_run(w, gm):
    if wprop(gm, 'RunStarted'):
        S['mark'] = time.time(); F['run_t'] = round(time.time() - F['t0'], 2)
        return True
    return False


def fcheck(name):
    def f(w, gm):
        L_ = {d['tag']: d for d in F['log']}
        if name == 'wake':
            d = L_.get('in_wake')
            CHK('flow opening end -> wake scene (WakeOn, widget, no start screen)', d and d['WakeOn'] and d['wake'] and not d['start_screen']
                and not d['WaitingStart'], d and (d['WakeOn'], d['wake'], d['start_screen'], d['WaitingStart']))
            CHK('flow ambience on, music off in the scene', d and d['amb_on'] and not d['music_on'], d and (d['amb_on'], d['music_on'], d['music']))
            CHK('flow 01 plays with its sound component on', d and (d['mp'][0] or 0) > 0.3 and d['snd']
                and any(n == 'WakeSound01' and on for n, on in d['snd']), d and (d['mp'][0], d['snd']))
        elif name == 'lost':
            d = L_.get('after_lost')
            CHK('flow tracklost in the scene: no "잘 안 보여"', d and '안 보여' not in (d['sub'] or ''), d and d['sub'])
        elif name == 'go':
            d = L_.get('after_go')
            CHK('flow 같이 가자 -> scene gone, players closed', d and not d['WakeOn'] and not d['wake'] and all(d['players_closed']),
                d and (d['WakeOn'], d['wake'], d['players_closed']))
            CHK('flow "정말?! ...좋아, 해 보자!" line', d and d['sub'] == '정말?! ...좋아, 해 보자!', d and d['sub'])
            fl = F.get('fade') or []
            # the frame that closes the scene (5 players) runs long and Slate gives the widget 1/8 s: 1 - 0.125 / 0.8 = 0.844
            CHK('flow after 같이 가자 the black stays over the HUD', bool(fl) and fl[0]['in_vp'] is True and (fl[0]['op'] or 0) >= 0.8,
                fl[0] if fl else None)
            mid = [x for x in fl if 0.2 <= x['t'] <= 0.6]
            CHK('flow then it fades out (HUD and world together)', bool(mid) and any(0.1 < (x['op'] or 0) < 0.9 for x in mid),
                [x['op'] for x in mid][:6])
            late = [x for x in fl if x['t'] >= 1.2]
            CHK('flow the black is gone after the fade', bool(late) and all(x['in_vp'] is False for x in late), [x['in_vp'] for x in late][:3])
            CHK('flow run starts within 4.5 s of the click', F.get('run_t') is not None and F['run_t'] - F.get('go_t', 0) <= 4.5,
                (F.get('go_t'), F.get('run_t')))
            r = L_.get('run_1s')
            CHK('flow run: wind gauge full, not warming, card hidden, music on', r and r['wind'] == 5 and r['warming'] is False
                and r['card'] is False and r['music_on'], r and (r['wind'], r['warming'], r['card'], r['music_on'], r['music']))
            r2 = L_.get('run_10s')
            CHK('flow 10 s later the player and the bunny run forward', r and r2 and r2['px'] is not None and r2['px'] - r['px'] > 500
                and r2['bx'] - r['bx'] > 500, r and r2 and (r['px'], r2['px'], r['bx'], r2['bx']))
        elif name == 'skip':
            d = L_.get('skip_after')
            CHK('flow SkipWake = true -> old start screen, no scene', d and d['start_screen'] and not d['WakeOn'] and not d['wake']
                and d['music_on'], d and (d['start_screen'], d['WakeOn'], d['wake'], d['music_on']))
        elif name == 'noop':
            d0, d1 = L_.get('noop_start'), L_.get('noop_run')
            CHK('noopening: start screen, no scene', d0 and d0['start_screen'] and not d0['WakeOn'] and not d0['wake'],
                d0 and (d0['start_screen'], d0['WakeOn'], d0['wake']))
            CHK('noopening: 3D warm-up x5 -> run (old path)', d1 and d1['RunStarted'] and d1['wind'] == 5, d1 and (d1['RunStarted'], d1['wind']))
        R['flow'] = F
        return True
    f.__name__ = 'check ' + name
    return f


def go_mark(w, gm):
    F['go_t'] = round(time.time() - F['t0'], 2)
    return True


PLANS = {
    'hud': [
        (0.0, open_map('L_JellyRoom', 'NoOpening'), None),
        (0.0, wait_map, 40),
        (1.0, clear_start, None),
        (1.2, card('카메라 설정', '전신 인식'), None),
        (1.4, expect_card('fullbody', 'T_GH_Card_FullBody', '카메라 설정', '전신 인식'), None),
        (1.6, shot('hud_fullbody'), None),
        (2.2, card('준비운동', '골반 돌리기'), None),
        (2.3, hold(0.6), None),
        (2.3, count('3/5'), None),
        (2.5, expect_card('hip', 'T_GH_Card_HipCircle'), None),
        (2.5, expect_count('hip 3/5', True, '3/5', BAR_SHORT), None),
        (2.8, shot('hud_hip_3of5'), None),
        (3.4, card('준비운동', '태엽 충전 완료'), None),
        (3.5, hold(1.0), None),
        (3.5, count('5/5'), None),
        (3.7, expect_card('done', 'T_GH_Card_Check'), None),
        (3.7, expect_count('done 5/5', True, '5/5', BAR_SHORT), None),
        (4.0, shot('hud_done'), None),
        (4.6, card('점프 스쿼트!', '점프 스쿼트'), None),
        (4.8, expect_card('jump', 'T_GH_Card_JumpSquat'), None),
        (4.8, expect_count('new card clears', False, None, BAR_FULL), None),
        (5.0, count('2/5'), None),
        (5.1, count(''), None),
        (5.3, expect_count('empty count', False, None, BAR_FULL), None),
    ],
    'widget': run_steps('A', [
        (3.5, act('RegisterFullBody'), None),
        (0.0, wait_until(lambda d: d['Phase'] == 4, 'wait'), 45),
        (1.5, act('RegisterHipTurn'), None), (2.7, act('RegisterHipTurn'), None), (3.9, act('RegisterHipTurn'), None),
        (5.1, act('RegisterHipTurn'), None), (7.2, act('RegisterHipTurn'), None),
        (0.0, wait_until(lambda d: d['Phase'] == 6, 'end'), 50),
        (0.6, shot('wake_A_end'), None),
        (1.0, act('PressEnter'), None),
        (1.5, check_A, None)]) +
        run_steps('B', [
        (0.5, act('RegisterFullBody'), None), (0.7, act('RegisterHipTurn'), None),
        (0.0, wait_until(lambda d: d['Phase'] == 3, 'ask'), 10),
        (1.0, act('RegisterHipTurn'), None), (1.5, act('RegisterHipTurn'), None), (2.0, act('RegisterHipTurn'), None),
        (0.0, wait_until(lambda d: d['Phase'] == 4, 'wait'), 40),
        (0.0, wait_until(lambda d: d['Finished'] == 3, '3 turns'), 15),
        (0.3, act('RegisterHipTurn'), None),
        (0.0, wait_until(lambda d: isinstance(d['VoiceTime'], float) and d['VoiceTime'] >= 0.3, 'voice'), 5),
        (0.0, shot('wake_B_voice'), None),
        (0.05, act('RegisterHipTurn'), None), (0.15, act('RegisterHipTurn'), None), (0.25, act('RegisterHipTurn'), None),
        (0.0, wait_until(lambda d: d['Phase'] == 6, 'end'), 45),
        (1.0, check_B, None)]) +
        run_steps('C', [
        (0.3, act('RegisterFullBody'), None),
        (0.0, wait_until(lambda d: d['Phase'] == 3, 'ask'), 10),
        (1.0, remove_wake, None),
        (0.5, check_C, None)]),
    'flow': [
        (0.0, open_map('L_JellyRoom'), None), (0.0, wait_map, 40), (0.3, stop_rt, None), (0.4, flow_mark, None),
        (1.0, gm_call('TitleStart'), None),
        (3.0, gm_call('OpeningEnd'), None), (3.05, rec_on, None),
        (4.0, frec('in_wake'), None), (4.1, fcheck('wake'), None),
        (4.4, osc('trackok'), None),
        (0.0, wake_phase(3), 15),
        (1.0, osc('hipcircle'), None),
        (0.0, wake_phase(4), 40),
        (0.5, osc('tracklost'), None), (1.5, frec('after_lost'), None), (1.6, fcheck('lost'), None),
        (2.0, osc('hipcircle'), None), (3.2, osc('hipcircle'), None), (4.4, osc('hipcircle'), None), (6.5, osc('hipcircle'), None),
        (0.0, wake_phase(6), 60),
        (0.9, rec_off, None), (1.0, go_mark, None), (1.0, click_go, None),
        (0.0, fade_watch, 6),
        (0.0, frec('after_go'), None),
        (0.0, wait_run, 15),
        (1.0, frec('run_1s'), None),
        (11.0, frec('run_10s'), None),
        (11.1, fcheck('go'), None),
        (11.5, open_map('L_JellyRoom'), None), (0.0, wait_map, 40), (0.3, stop_rt, None), (0.4, set_skip(True), None),
        (1.0, gm_call('TitleStart'), None), (3.0, gm_call('OpeningEnd'), None),
        (5.0, frec('skip_after'), None), (5.1, fcheck('skip'), None)],
    'noopening': [
        (0.0, open_map('L_JellyRoom', 'NoOpening'), None), (0.0, wait_map, 40), (0.3, stop_rt, None), (0.4, flow_mark, None),
        (1.5, frec('noop_start'), None),
        (2.0, gm_call('BeginTutorial'), None),
        (8.5, osc('hipcircle'), None), (9.5, osc('hipcircle'), None), (10.5, osc('hipcircle'), None), (11.5, osc('hipcircle'), None),
        (12.5, osc('hipcircle'), None),
        (15.0, frec('noop_run'), None), (15.1, fcheck('noop'), None)],
}
PLAN = PLANS[SCENE]


def save():
    npass = sum(1 for c in R['checks'] if c[1]); nfail = len(R['checks']) - npass
    R['result'] = {'pass': npass, 'fail': nfail}
    open(OUTD + 'wkt_%s.json' % SCENE, 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=False, indent=1, default=str))
    return npass, nfail


def stop(msg):
    S['i'] = 999
    npass, nfail = save()
    try:
        unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception:
        pass
    _L('RESULT', SCENE, 'pass', npass, 'fail', nfail, '|', msg)


def _tick(dt):
    try:
        if S['i'] >= len(PLAN):
            if S['i'] < 999:
                stop('done')
            return
        w = world()
        if w is None:
            stop('no game world'); return
        if SCENE == 'widget':
            sample(w)
        at, fn, tmo = PLAN[S['i']]
        base = S['mark'] or S['t0']
        if time.time() - base < at:
            return
        if tmo and S['deadline'] is None:
            S['deadline'] = time.time() + tmo
        gm = gm_of(w)
        done = fn(w, gm)
        if not done:
            if S['deadline'] and time.time() > S['deadline']:
                CHK('step %d finished in time' % S['i'], False, getattr(fn, '__name__', fn)); stop('timeout at step %d' % S['i'])
            return
        S['deadline'] = None
        S['i'] += 1
    except Exception:
        CHK('no script error', False, traceback.format_exc().replace('\n', ' / ')[-700:])
        stop('error')


S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('started', SCENE)
