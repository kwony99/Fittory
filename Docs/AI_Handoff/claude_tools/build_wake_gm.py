# build_wake_gm.py - BP_GameManager / BP_Player side of the bunny wake scene (2026-12-13, HANDOFF 61)
# Steps (P = {'steps': [...]}), each can run again:
#   'check'  read only: GM variables, components, events, keys, OpeningEnd chain, OSC routing -> Saved/ClaudeSurvey/wake/gm_check.json
#   'start'  GM: variables WakeOn (bool), SkipWake (bool, instance editable, default false = the scene plays), WakeWidget
#            (WBP_BunnyWake); components WakeSound01 / 02 / 06 (Media Sound, SC_Voice, x1.2, not 3D, auto activate);
#            function WakeSoundRestart(Index) (Stop ▷ Start the sound of clip Index 0 / 1 / 3 - HANDOFF 49-7: a media sound
#            component that ran before its player was attached keeps the video at 0.0 s);
#            event StartWake ▷ WakeOn ▷ game input, no cursor ▷ SetMediaPlayer x3 ▷ camera recalibrate ▷ Create WBP_BunnyWake
#            ▷ Add to Viewport (-1) ▷ StartScene ▷ WakeSoundRestart(0)
#   'player' BP_Player: event StartAwakeRun ▷ WindGauge = WindMax ▷ UpdateCells ▷ IsWarmingUp false ▷ HideActionCard ▷ GM.StartRun
#            ▷ BunnyRef.PlayRun ▷ PlayRun
#   'gm'     GM: OpeningEnd ... Start Camera Fade ▷ Branch(SkipWake) True ▷ as before / False ▷ Snd_Begin ▷ StartWake;
#            OSC before the run ▷ Branch(WakeOn) True ▷ hipcircle / twist -> RegisterHipTurn, trackok -> RegisterFullBody,
#            tracklost ignored / False ▷ as before; Enter (after the OpeningOn check) ▷ Branch(WakeOn) True ▷ PressEnter;
#            P ▷ Branch(WakeOn) True ▷ RegisterHipTurn / False ▷ AddWarmup; new key T ▷ Branch(WakeOn) True ▷ RegisterFullBody;
#            WakeDone ▷ WakeOn false ▷ WakeGoWidget = the scene's button widget (its black covers the HUD too) ▷ the scene
#            forgets it (so its Destruct leaves it) ▷ remove the scene ▷ BeginTutorialAwake;
#            BeginTutorialAwake ▷ game input ▷ WakeGoWidget.FadeFromBlack(0.8) (world + HUD come in together, no camera fade,
#            12/14) ▷ "정말?! ...좋아, 해 보자!" + VO_BUNNY_S4_06 ▷ camera to the player
#            (1.5 s ease out) ▷ Delay 3.2 ▷ PlayerRef.StartAwakeRun (the run music comes with StartRun's Snd_BgmRun)
#   'verify' read only: the hooks above are in place
# Run (editor not in Play):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_wake_gm.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| WKG'
import unreal, json, os, traceback

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/wake_graph_helpers.py', encoding='utf-8').read(), globals())
OUTD = ROOT + 'Saved/ClaudeSurvey/wake/'
WAKE = '/Game/_Jelly/Wake'
WBW_CLS = WAKE + '/WBP_BunnyWake.WBP_BunnyWake_C'
WGO_CLS = WAKE + '/WBP_WakeGo.WBP_WakeGo_C'
GM_PATH = '/Game/_Jelly/Blueprints/BP_GameManager'
PL_PATH = '/Game/_Jelly/Blueprints/BP_Player'
SC_VOICE = '/Game/_Jelly/Sound/SC_Voice'
SOUNDS = [('WakeSound01', 0, 1), ('WakeSound02', 1, 2), ('WakeSound06', 3, 6)]     # component, clip index, clip number
VOLUME = 1.2
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'log': []}


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| WKG ' + s)


def title(n):
    return str(n.get_node_title()).split('\n')[0].replace(' ', '')


def comp_handles(bp):
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    lib = unreal.SubobjectDataBlueprintFunctionLibrary
    have = {}
    for h in sds.k2_gather_subobject_data_for_blueprint(bp):
        have[str(lib.get_variable_name(lib.get_data(h)))] = h
    return sds, lib, have


def ensure_sound(bp, name):
    sds, lib, have = comp_handles(bp)
    h = have.get(name)
    if h is None:
        root = have.get('DefaultSceneRoot')
        if root is None:
            raise RuntimeError('DefaultSceneRoot missing: %s' % sorted(have.keys()))
        h, fail = sds.add_new_subobject(unreal.AddNewSubobjectParams(parent_handle=root, new_class=unreal.MediaSoundComponent, blueprint_context=bp))
        sds.rename_subobject(h, unreal.Text(name))
        L('component added', name, fail)
    c = lib.get_object(lib.get_data(h))
    c.set_editor_property('sound_class', unreal.load_asset(SC_VOICE))
    c.set_editor_property('allow_spatialization', False)
    c.set_editor_property('auto_activate', True)
    return c                                     # volume: SetVolumeMultiplier in StartWake (the property is not in Python)


def keys_of(g):
    out = {}
    for n in BT.find_nodes(g, ''):
        if isinstance(n, unreal.K2Node_InputKey):
            out.setdefault(str(n.get_editor_property('input_key').get_editor_property('key_name')), []).append(n)
    return out


def lowest_y(g):
    ys = [node_xy(n)[1] for n in BT.find_nodes(g, '')]
    return max(ys) if ys else 0


def all_titles(ev, k=16):
    # every node title on the exec tree under ev (follows all exec outs, k steps deep)
    out, todo, seen = [], [(ev, 0)], set()
    while todo:
        n, d = todo.pop()
        if d > k:
            continue
        for p in pins(n, OUT):
            if not is_exec(p):
                continue
            for q in p.list_connected_pins():
                m = q.get_owning_node()
                if m.get_name() in seen:
                    continue
                seen.add(m.get_name()); out.append(title(m)); todo.append((m, d + 1))
    return out


def chain_titles(ev, k=14):
    out, n = [], ev
    for _ in range(k):
        nx = [p.get_owning_node() for p in exec_pin(n, True).list_connected_pins()] if any(is_exec(p) for p in pins(n, OUT)) else []
        if len(nx) != 1:
            if nx:
                out.append('(%d next)' % len(nx))
            break
        n = nx[0]; out.append(title(n))
    return out


# =================== check ===================
def step_check():
    gm = unreal.load_asset(GM_PATH)
    g = BT.get_graph(gm, 'EventGraph')
    RES['vars'] = [v for v in var_names(gm) if 'Wake' in v or v in ('OpeningOn', 'WaitingStart', 'RunStarted', 'BossActive')]
    _, _, have = comp_handles(gm)
    RES['components'] = sorted(k for k in have.keys() if 'Sound' in k or 'Wake' in k)
    evs = events_of(g)
    RES['events'] = sorted(k for k in evs if k in ('StartWake', 'WakeDone', 'BeginTutorialAwake', 'OpeningEnd', 'ShowStartScreen',
                                                 'BeginTutorial', 'StartRun', 'VoiceBunny'))
    RES['keys'] = sorted(keys_of(g).keys())
    RES['opening_end'] = chain_titles(evs['OpeningEnd']) if 'OpeningEnd' in evs else None
    RES['start_wake'] = chain_titles(evs['StartWake'], 30) if 'StartWake' in evs else None
    try:
        BT.get_graph(gm, 'WakeSoundRestart'); RES['has_WakeSoundRestart'] = True
    except Exception:
        RES['has_WakeSoundRestart'] = False
    for k in ('vars', 'components', 'events', 'keys', 'opening_end', 'start_wake', 'has_WakeSoundRestart'):
        L(k, RES[k])
    pl = unreal.load_asset(PL_PATH)
    pe = events_of(BT.get_graph(pl, 'EventGraph'))
    RES['player_events'] = sorted(k for k in pe if k in ('StartAwakeRun', 'StartWarmup', 'AddWarmup', 'StartMainRun', 'TrackLost', 'TrackOk'))
    L('player events', RES['player_events'])


# =================== start ===================
def step_start():
    gm = unreal.load_asset(GM_PATH)
    ensure_var(gm, 'WakeOn', 'bool')
    ensure_var(gm, 'SkipWake', 'bool', editable=True)
    ensure_var(gm, 'WakeWidget', 'obj', unreal.load_class(None, WBW_CLS))
    for name, _, _ in SOUNDS:
        ensure_sound(gm, name)
    BT.compile_blueprint(gm)
    # WakeSoundRestart(Index): Stop ▷ Start the clip's sound component
    gf = fgraph(gm, 'WakeSoundRestart', True)
    fparam(gf, 'Index', 'int')
    BT.compile_blueprint(gm)
    en = entry(gf)
    b = GB(gf).at(en, 'then')
    sq = b.seq(len(SOUNDS))
    for k, (name, idx, _) in enumerate(SOUNDS):
        bk = b.fork(sq, 'then_%d' % k, 500 * k)
        br = bk.branch(bk.eq(pin(en, 'Index', True), idx)); bk.at(br, 'then')
        bk.call('Synth|Components|Audio|Stop', target=bk.v(name))
        bk.call('Synth|Components|Audio|Start', target=bk.v(name))
    BT.compile_blueprint(gm)
    # StartWake
    g = BT.get_graph(gm, 'EventGraph')
    evs = events_of(g)
    if 'StartWake' not in evs:
        BT.add_event(gm, 'StartWake', IP(0, lowest_y(g) + 3000))
        evs = events_of(g)
        L('event StartWake added')
    ev = evs['StartWake']
    L('StartWake body cleared', clear_event_body(ev))
    x, y = node_xy(ev)
    b = GB(g, x, y).at(ev, 'then')
    b.setvar('WakeOn', True)
    pc = opin(b.mk('Game|GetPlayerController'), 'ReturnValue')
    b.call(TID['gameonly'], PlayerController=pc)
    n = b.call(TID['cursor'], target=pc)
    setv(n, apin(n, ['bShowMouseCursor', 'ShowMouseCursor']).get_pin_name(), 'false')
    for name, _, num in SOUNDS:
        snd = b.v(name)
        n = b.call('Media|MediaSoundComponent|SetMediaPlayer', target=snd)
        set_obj_pin(n, apin(n, ['NewMediaPlayer', 'MediaPlayer']).get_pin_name(), '%s/MP_Wake%02d.MP_Wake%02d' % (WAKE, num, num))
        x, y = b._exy()
        vol = node_try(g, 'SetVolumeMultiplier', x, y, snd, lambda m: link(snd, None, m, 'self'))
        b.go(vol)
        setv(vol, apin(vol, ['VolumeMultiplier', 'NewVolumeMultiplier']).get_pin_name(), '%.2f' % VOLUME)
    b.call('Jelly|Camera|RequestRecalibrate', target=cam_sub(g, b.x, b.y + 300))
    cw = b.call(TID['create'])
    set_cls(cw, 'Class', WBW_CLS)
    link(pc, None, cw, 'OwningPlayer')
    b.setvar('WakeWidget', opin(cw, 'ReturnValue'))
    b.call(TID['viewport'], target=b.v('WakeWidget'), ZOrder=-1)
    b.call(tid_or(g, 'Class|WBPBunnyWake|StartScene', 'StartScene', 'WBPBunnyWake'), target=b.v('WakeWidget'))
    b.call(selfcall_tid(g, 'WakeSoundRestart'), Index=0)
    BT.compile_blueprint(gm)
    errs = graph_errors(gm, ['EventGraph', 'WakeSoundRestart'])
    L('GM compiled', str(gm.get_editor_property('status')), 'errors', errs[:8])
    if errs:
        raise RuntimeError('GM has node errors - not saved')
    L('GM saved', EAL.save_asset(GM_PATH, only_if_is_dirty=False))


VO_S4_06 = '/Game/_Jelly/Sound/VOICE/BUNNY/VO_BUNNY_S4_06.VO_BUNNY_S4_06'
LINE_S4_06 = ('정말?! ...좋아, 해 보자!', 3.69)


def call_tid(g, name):
    # own function / event: type ids drop '_' sometimes ('Snd_Begin')
    want = name.replace('_', '').replace(' ', '').lower()
    for f in (name, name.replace('_', '')):
        ids = [str(t) for t in BT.find_node_types(g, f, [])]
        cand = sorted([t for t in ids if t.startswith('CallFunction|') and t.split('|')[-1].replace('_', '').replace(' ', '').lower() == want], key=len)
        if cand:
            return cand[0]
    raise RuntimeError('no call node for ' + name)


def nexts(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]


def cond_var(br):
    # the variable a Branch reads ('' when it is not a Branch or its condition is not a plain variable getter)
    if not isinstance(br, unreal.K2Node_IfThenElse):
        return ''
    c = nexts(pin(br, 'Condition'))
    return title(c[0]).replace('Get', '', 1) if c and title(c[0]).startswith('Get') else ''


def insert_wake_branch(g, from_pin, old_in_pin, x, y):
    # from_pin ▷ Branch(WakeOn): False ▷ old node (as before), True ▷ returned builder
    for q in list(from_pin.list_connected_pins()):
        from_pin.break_single_pin_link(q)
    b = GB(g, x, y)
    br = node(g, TID['branch'], x, y)
    link(from_pin, None, br, 'execute')
    link(b.v('WakeOn'), None, br, 'Condition')
    if old_in_pin is not None:
        link(br, 'else', old_in_pin.get_owning_node(), str(old_in_pin.get_pin_name()))
    return b.at(br, 'then'), br


def step_player():
    pl = unreal.load_asset(PL_PATH)
    g = BT.get_graph(pl, 'EventGraph')
    evs = events_of(g)
    if 'StartAwakeRun' not in evs:
        BT.add_event(pl, 'StartAwakeRun', IP(0, lowest_y(g) + 3000)); evs = events_of(g)
        L('player StartAwakeRun added')
    ev = evs['StartAwakeRun']
    clear_event_body(ev)
    x, y = node_xy(ev)
    b = GB(g, x, y).at(ev, 'then')
    b.setvar('WindGauge', b.v('WindMax'))
    gauge = b.ext('WindGauge', b.v('SubtitleWidget'), 'WBPSubtitle')
    b.call(tid_or(g, 'Class|WBPWindGauge|UpdateCells', 'UpdateCells', 'WBPWindGauge'), target=gauge, Current=b.v('WindGauge'))
    b.setvar('IsWarmingUp', False)
    b.call('Class|WBPSubtitle|HideActionCard', target=b.v('SubtitleWidget'))
    b.call('Class|BPGameManager|StartRun', target=b.v('ManagerRef'))
    b.call('Class|BPBunny|PlayRun', target=b.v('BunnyRef'))
    b.call(call_tid(g, 'PlayRun'))
    BT.compile_blueprint(pl)
    errs = graph_errors(pl, ['EventGraph'])
    L('player compiled', str(pl.get_editor_property('status')), 'errors', errs[:6])
    if errs:
        raise RuntimeError('BP_Player has node errors - not saved')
    L('player saved', EAL.save_asset(PL_PATH, only_if_is_dirty=False))


def step_gm():
    gm = unreal.load_asset(GM_PATH)
    g = BT.get_graph(gm, 'EventGraph')
    evs = events_of(g)
    wake = lambda b: b.v('WakeWidget')
    # ---- 1) OpeningEnd ... Start Camera Fade ▷ Branch(SkipWake): True ▷ (as before) / False ▷ Snd_Begin ▷ StartWake
    n = evs['OpeningEnd']
    fade_n = None
    for _ in range(12):
        nx = nexts(exec_pin(n, True)) if title(n) != 'Branch' else nexts(pin(n, 'then', True))
        if not nx:
            break
        n = nx[0]
        if title(n) == 'StartCameraFade':
            fade_n = n; break
    if fade_n is None:
        raise RuntimeError('OpeningEnd: no Start Camera Fade')
    after = nexts(exec_pin(fade_n, True))
    if after and title(after[0]) == 'Branch' and cond_var(after[0]) == 'SkipWake':
        L('OpeningEnd already hooked')
    else:
        if len(after) != 1 or title(after[0]) != 'Snd_Begin':
            raise RuntimeError('OpeningEnd: after the fade comes %s' % [title(a) for a in after])
        old = after[0]
        exec_pin(fade_n, True).break_single_pin_link(exec_pin(old))
        x, y = node_xy(old)
        b = GB(g, x - 300, y + 700)
        br = node(g, TID['branch'], x - 300, y + 700)
        link(exec_pin(fade_n, True), None, br, 'execute')
        link(b.v('SkipWake'), None, br, 'Condition')
        link(br, 'then', old, 'execute')
        b.at(br, 'else')
        b.call(call_tid(g, 'Snd_Begin'))
        b.call(call_tid(g, 'StartWake'))
        L('OpeningEnd hooked: SkipWake false -> Snd_Begin -> StartWake')
    # ---- 2) OSC before the run: Branch(RunStarted) else ▷ Branch(WakeOn) True ▷ hipcircle / twist -> RegisterHipTurn,
    #         trackok -> RegisterFullBody (tracklost: nothing) / False ▷ the old switch
    rs = [b_ for b_ in BT.find_nodes(g, '') if isinstance(b_, unreal.K2Node_IfThenElse) and cond_var(b_) == 'RunStarted'
          and any(isinstance(m, unreal.K2Node_SwitchString) or cond_var(m) == 'WakeOn' for m in nexts(pin(b_, 'else', True)))]
    if len(rs) != 1:
        raise RuntimeError('OSC: Branch(RunStarted) -> switch found %d times' % len(rs))
    el = pin(rs[0], 'else', True)
    nx = nexts(el)
    if nx and cond_var(nx[0]) == 'WakeOn':
        L('OSC already hooked')
    else:
        sw = nx[0]
        method = list(pin(sw, 'Selection').list_connected_pins())[0]
        x, y = node_xy(sw)
        b, br = insert_wake_branch(g, el, exec_pin(sw), x, y - 900)
        hip = b.or_(str_is(g, method, 'hipcircle', x + 200, y - 700), str_is(g, method, 'twist', x + 200, y - 620))
        b1 = b.branch(hip)
        bh = b.fork(b1, 'then', 0)
        bh.call('Class|WBPBunnyWake|RegisterHipTurn', target=wake(bh))
        bt = b.fork(b1, 'else', 300)
        b2 = bt.branch(str_is(g, method, 'trackok', bt.x + 100, bt.y + 200)); bt.at(b2, 'then')
        bt.call('Class|WBPBunnyWake|RegisterFullBody', target=wake(bt))
        L('OSC hooked: WakeOn -> hipcircle/twist RegisterHipTurn, trackok RegisterFullBody, others ignored')
    # ---- 3) keys
    ks = keys_of(g)
    # Enter: Branch(TitleOn) else ▷ Branch(OpeningOn) else ▷ [Branch(WakeOn) True ▷ PressEnter] ▷ (as before)
    ent = ks['Enter'][0]
    b_title = nexts(pin(ent, 'Pressed', True))[0]
    b_open = nexts(pin(b_title, 'else', True))[0]
    if cond_var(b_title) != 'TitleOn' or cond_var(b_open) != 'OpeningOn':
        raise RuntimeError('Enter chain is not TitleOn -> OpeningOn: %s %s' % (cond_var(b_title), cond_var(b_open)))
    nx = nexts(pin(b_open, 'else', True))
    if nx and cond_var(nx[0]) == 'WakeOn':
        L('Enter already hooked')
    else:
        x, y = node_xy(nx[0])
        b, _ = insert_wake_branch(g, pin(b_open, 'else', True), exec_pin(nx[0]), x, y - 500)
        b.call('Class|WBPBunnyWake|PressEnter', target=wake(b))
        L('Enter hooked')
    # P: ▷ [Branch(WakeOn) True ▷ RegisterHipTurn] / False ▷ AddWarmup
    pk = ks['P'][0]
    nx = nexts(pin(pk, 'Pressed', True))
    if nx and cond_var(nx[0]) == 'WakeOn':
        L('P already hooked')
    else:
        x, y = node_xy(nx[0])
        b, _ = insert_wake_branch(g, pin(pk, 'Pressed', True), exec_pin(nx[0]), x, y - 400)
        b.call('Class|WBPBunnyWake|RegisterHipTurn', target=wake(b))
        L('P hooked')
    # T (new, test key): Pressed ▷ Branch(WakeOn) True ▷ RegisterFullBody
    if 'T' in ks:
        L('T already there')
    else:
        x, y = node_xy(pk)
        tk = node(g, tid_or(g, 'Input|KeyboardEvents|T', 'T', 'KeyboardEvents|T'), x, y + 900)
        b, _ = insert_wake_branch(g, pin(tk, 'Pressed', True), None, x + 300, y + 900)
        b.call('Class|WBPBunnyWake|RegisterFullBody', target=wake(b))
        L('T added')
    # ---- 4) WakeDone ▷ WakeOn false ▷ keep the button widget's black ▷ remove the scene widget ▷ BeginTutorialAwake
    evs = events_of(g)
    for nm in ('BeginTutorialAwake',):
        if nm not in evs:
            BT.add_event(gm, nm, IP(0, lowest_y(g) + 3000)); L('event added', nm)
    ensure_var(gm, 'WakeGoWidget', 'obj', unreal.load_class(None, WGO_CLS))
    BT.compile_blueprint(gm)                     # a new event / variable gets its node types only after a compile
    evs = events_of(g)
    ev = evs['WakeDone']
    clear_event_body(ev)
    x, y = node_xy(ev)
    b = GB(g, x, y).at(ev, 'then')
    b.setvar('WakeOn', False)
    b.setvar('WakeGoWidget', b.ext('GoWidget', wake(b), 'WBPBunnyWake'))
    b.call(tid_or(g, 'Class|WBPBunnyWake|SetGoWidget', 'SetGoWidget', 'WBPBunnyWake'), target=wake(b))   # None: Destruct leaves it
    b.call(TID['remove'], target=wake(b))
    b.setvar('WakeWidget', None)
    b.call(call_tid(g, 'BeginTutorialAwake'))
    # ---- 5) BeginTutorialAwake ▷ game input ▷ fade in 0.8 s ▷ "정말?! ...좋아, 해 보자!" + voice ▷ camera to the player 1.5 s ▷ 3.2 s ▷ StartAwakeRun
    ev = evs['BeginTutorialAwake']
    clear_event_body(ev)
    x, y = node_xy(ev)
    b = GB(g, x, y).at(ev, 'then')
    pc = opin(b.mk('Game|GetPlayerController'), 'ReturnValue')
    b.call(TID['gameonly'], PlayerController=pc)
    n = b.call(TID['cursor'], target=pc)
    setv(n, apin(n, ['bShowMouseCursor', 'ShowMouseCursor']).get_pin_name(), 'false')
    iv, ok_pin, no_pin = valid_branch(g, b.cur[0], b.cur[1], b.v('WakeGoWidget'), b.x + 300, b.y)
    b.x += 600; b.at(iv, ok_pin)
    b.call(tid_or(g, 'Class|WBPWakeGo|FadeFromBlack', 'FadeFromBlack', 'WBPWakeGo'), target=b.v('WakeGoWidget'), Seconds=0.8)
    hud = b.ext('SubtitleWidget', b.v('PlayerRef'), 'BPPlayer')
    sl = b.call('Class|WBPSubtitle|ShowLine', target=hud, Line=LINE_S4_06[0], Duration=LINE_S4_06[1])
    link(iv, no_pin, sl, 'execute')                  # no button widget (should not happen): go on without the fade
    b.call(call_tid(g, 'VoiceBunny'), Voice=Obj(VO_S4_06))
    vt = b.call(tid_or(g, 'Game|SetViewTargetwithBlend', 'SetViewTargetwithBlend', 'SetViewTarget'), target=pc)
    link(b.v('PlayerRef'), None, vt, 'NewViewTarget')
    setv(vt, 'BlendTime', '1.5'); setv(vt, 'BlendFunc', 'VTBlend_EaseOut'); setv(vt, 'BlendExp', '2.0')
    b.call(TID['delay'], Duration=3.2)
    b.call('Class|BPPlayer|StartAwakeRun', target=b.v('PlayerRef'))
    BT.compile_blueprint(gm)
    errs = graph_errors(gm, ['EventGraph'])
    L('GM compiled', str(gm.get_editor_property('status')), 'errors', errs[:8])
    if errs:
        raise RuntimeError('GM has node errors - not saved')
    L('GM saved', EAL.save_asset(GM_PATH, only_if_is_dirty=False))


def step_verify():
    # read only: the hooks are in place
    gm = unreal.load_asset(GM_PATH)
    g = BT.get_graph(gm, 'EventGraph')
    evs = events_of(g)
    ks = keys_of(g)
    out = {}
    out['opening_end'] = chain_titles(evs['OpeningEnd'], 10)
    out['wake_done'] = chain_titles(evs['WakeDone'], 10)
    out['awake'] = chain_titles(evs['BeginTutorialAwake'], 14)
    out['no_camera_fade'] = 'StartCameraFade' not in all_titles(evs['WakeDone']) + all_titles(evs['BeginTutorialAwake'])   # 12/14
    out['fade_from_black'] = any('FadeFromBlack' in t for t in all_titles(evs['BeginTutorialAwake'], 16))
    out['P'] = [title(m) + '(' + cond_var(m) + ')' for m in nexts(pin(ks['P'][0], 'Pressed', True))]
    out['T'] = [title(m) + '(' + cond_var(m) + ')' for m in nexts(pin(ks['T'][0], 'Pressed', True))] if 'T' in ks else None
    pl = unreal.load_asset(PL_PATH)
    out['awake_run'] = chain_titles(events_of(BT.get_graph(pl, 'EventGraph'))['StartAwakeRun'], 12)
    for k, v in out.items():
        L('verify', k, v)
    RES['verify'] = out


try:
    for st in P['steps']:
        {'check': step_check, 'start': step_start, 'player': step_player, 'gm': step_gm, 'verify': step_verify}[st]()
    L('DONE')
except Exception as ex:
    RES['error'] = traceback.format_exc()
    L('ERROR', ex, traceback.format_exc().replace('\n', ' / ')[-1200:])
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'gm_check.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
