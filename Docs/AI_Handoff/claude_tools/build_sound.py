# build_sound.py - 게임 사운드 (2026-11-28, HANDOFF 22)
#  The sound files of the team's sound member (Notion 사운드 page · 사운드 후보들 DB) -> UE assets + where they play.
#  Source WAVs: Saved/SoundSource/<CAT>/*.wav (not in git; from the SFX folder of 11/28 + the 3 AMB files sent in chat).
#  Every step can run again: assets are re-imported in place, the Snd_* functions are rebuilt, and each hook (a call node of a
#  Snd_* function at one place in a graph) is inserted once (skipped when the call is already there).
#  steps (P['steps'], default all):
#   'import'   43 WAVs -> /Game/_Jelly/Sound/<CAT>/<name> (SoundWave; *_loop = Looping), Sound Classes SC_BGM (music, none yet)
#              · SC_AMB (child of SC_BGM) · SC_SFX · SC_Voice (child of SC_SFX, voice files later), Sound Mix SM_Settings,
#              attenuation SA_DroneHover (3D drone hum). AMB -> SC_AMB, the rest -> SC_SFX. Volume per file in VOL.
#   'settings' BFL_Settings: ApplyVolumes(Bgm, Sfx) = Set Sound Mix Class Override (SC_BGM, SC_SFX) + Push Sound Mix Modifier,
#              ApplySound() = LoadSettings ▷ ApplyVolumes. WBP_Settings sliders call ApplyVolumes while dragging,
#              letting go of the 효과음 slider plays UI_Click (to hear the new level).
#   'ui'       button press / hover sounds (Button style, no graph): BTN_PRESS / BTN_HOVER tables, CheckBox SubToggle
#   'home'     BP_HomeManager: lobby ambience, rep count, posture warning, exercise done, training done, new outfit
#   'runner'   BP_GameManager (ambience functions SetAmbience / StopAmbience, factory ambience, game over), BP_Player (rep count,
#              exercise done, posture warning, obstacle crash), BP_Bunny (footsteps loop, jump, land, slide, wind-up),
#              WBP_Subtitle (3·2·1 beeps, success ding), WBP_WindGauge (hit), WBP_TutorialClear (clear jingle)
#   'boss'     BP_BossArena: boss ambience, boss jingle + drone hum (3D, on the drone), wind loop, laser charge, box crash,
#              coin, metal hit, stun, reboot, punch, explosion + defeat jingle, clear jingle
#  Not in Play:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_sound.py',encoding='utf-8').read())
#   py P={'steps':['import']}; exec(...)        one step
#  Log 'CLAUDE| SND'
import unreal, traceback, os, re
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
def L(*a):
    unreal.log('CLAUDE| SND ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['import', 'settings', 'ui', 'home', 'runner', 'boss'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SRC = ROOT + 'Saved/SoundSource/'
SND = '/Game/_Jelly/Sound'
CATS = ['UI', 'TRAIN', 'BUNNY', 'OBS', 'BOSS', 'JINGLE', 'AMB']
# volume of the sound asset (1 = the file as it is). AMB files are mixed very quiet (rms -41..-43 dB), PostureWarning peaks
# at -17 dB, the drone hum and the wind loop play long and loud (hum 0.6 was as loud as the hits in the 11/28 Play
# recording: 0.3), the rep count plays every rep.
VOL = {'AMB_BossRoom_loop': 2.0, 'AMB_Factory_loop': 2.0, 'AMB_Lobby_loop': 2.0, 'TRAIN_PostureWarning': 2.0,
       'BOSS_DroneHover_loop': 0.3, 'BOSS_WindMode_loop': 0.8, 'TRAIN_RepCount': 0.7}
JB = '/Game/_Jelly/Blueprints/'
JU = '/Game/_Jelly/UI/'
BFL_PATH = HB + '/BFL_Settings'
SG_CLS = HB + '/SG_Settings.SG_Settings_C'
GM_CLS = JB + 'BP_GameManager.BP_GameManager_C'
def sp(name):
    cat = name.split('_')[0]
    return '%s/%s/%s.%s' % (SND, cat, name, name)

# ---------------- import ----------------
def new_asset(name, path, cls, factory):
    full = path + '/' + name
    if EAL.does_asset_exist(full):
        return unreal.load_asset(full)
    a = AT.create_asset(name, path, cls, factory)
    if a is None:
        raise RuntimeError('create failed ' + full)
    return a
def set_prop(obj, names, value):
    for n in names:
        try:
            obj.set_editor_property(n, value)
            return n
        except Exception:
            pass
    raise RuntimeError('no property %s on %s' % (names, obj.get_name()))

def step_import():
    tasks = []
    for cat in CATS:
        d = SRC + cat
        for f in sorted(os.listdir(d)):
            if not f.lower().endswith('.wav'):
                continue
            t = unreal.AssetImportTask()
            t.set_editor_property('filename', d + '/' + f)
            t.set_editor_property('destination_path', SND + '/' + cat)
            t.set_editor_property('destination_name', f[:-4])
            t.set_editor_property('automated', True)
            t.set_editor_property('replace_existing', True)
            t.set_editor_property('save', False)
            tasks.append(t)
    AT.import_asset_tasks(tasks)
    L('imported tasks', len(tasks))
    cf = unreal.SoundClassFactory()
    sc = {n: new_asset(n, SND, unreal.SoundClass, cf) for n in ['SC_BGM', 'SC_AMB', 'SC_SFX', 'SC_Voice']}
    for parent, child in [('SC_BGM', 'SC_AMB'), ('SC_SFX', 'SC_Voice')]:
        kids = list(sc[parent].get_editor_property('child_classes'))
        if sc[child] not in kids:
            kids.append(sc[child])
            sc[parent].set_editor_property('child_classes', kids)
        if sc[child].get_editor_property('parent_class') != sc[parent]:
            try:
                sc[child].set_editor_property('parent_class', sc[parent])
            except Exception as ex:
                L('parent_class set failed', child, ex)
        L('class', child, 'parent =', sc[child].get_editor_property('parent_class'))
    mix = new_asset('SM_Settings', SND, unreal.SoundMix, unreal.SoundMixFactory())
    effs = []
    for n in ['SC_BGM', 'SC_SFX']:
        a = unreal.SoundClassAdjuster()
        a.set_editor_property('sound_class_object', sc[n]); a.set_editor_property('volume_adjuster', 1.0)
        a.set_editor_property('pitch_adjuster', 1.0); a.set_editor_property('apply_to_children', True)
        effs.append(a)
    mix.set_editor_property('sound_class_effects', effs)
    att = new_asset('SA_DroneHover', SND + '/BOSS', unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
    s = att.get_editor_property('attenuation')
    s.set_editor_property('attenuate', True); s.set_editor_property('spatialize', True)
    s.set_editor_property('attenuation_shape_extents', unreal.Vector(1800.0, 0.0, 0.0))   # full volume inside 18 m
    s.set_editor_property('falloff_distance', 5000.0)                                    # silent 68 m away
    att.set_editor_property('attenuation', s)
    n = 0
    for cat in CATS:
        for f in sorted(os.listdir(SRC + cat)):
            if not f.lower().endswith('.wav'):
                continue
            name = f[:-4]
            w = unreal.load_asset(sp(name).split('.')[0])
            if not isinstance(w, unreal.SoundWave):
                raise RuntimeError('not a SoundWave: ' + name)
            set_prop(w, ['looping', 'b_looping'], name.endswith('_loop'))
            w.set_editor_property('sound_class_object', sc['SC_AMB' if cat == 'AMB' else 'SC_SFX'])
            set_prop(w, ['volume'], float(VOL.get(name, 1.0)))
            if name == 'BOSS_DroneHover_loop':
                w.set_editor_property('attenuation_settings', att)
            n += 1
    EAL.save_directory(SND, only_if_is_dirty=False, recursive=True)
    L('sound waves', n, 'saved', SND)

# ---------------- graph helpers ----------------
def T(n):
    return re.sub(r'[\s_]', '', str(n.get_node_title()).split('\n')[0]).lower()
def is_call(n, fn):
    return n is not None and isinstance(n, unreal.K2Node_CallFunction) and T(n) == fn.replace('_', '').lower()
def by_name(g, name, title=None):
    for n in BT.find_nodes(g, ''):
        if n.get_name() == name:
            if title and title.replace(' ', '').lower() not in T(n):
                raise RuntimeError('%s is %s, not %s' % (name, n.get_node_title(), title))
            return n
    raise RuntimeError('node %s not in %s' % (name, g.get_name()))
def event(g, title):
    want = title.replace(' ', '').lower()
    for n in BT.find_nodes(g, ''):
        if isinstance(n, (unreal.K2Node_Event, unreal.K2Node_CustomEvent, unreal.K2Node_ComponentBoundEvent)) and T(n) == want:
            return n
    raise RuntimeError('event %s not in %s' % (title, g.get_name()))
def set_obj(n, pname, path):
    if path.endswith('_C'):
        unreal.load_class(None, path)
    else:
        unreal.load_object(None, path)
    p = pin(n, pname)
    p.set_pin_value(path)
    if path.split('.')[-1] not in str(p.get_pin_value()):
        raise RuntimeError('object pin %s empty (%s)' % (pname, p.get_pin_value()))
def play2d(g, prev, prevpin, name, x, y):
    n = node(g, find_tid(g, 'PlaySound2D', 'Audio|PlaySound2D'), x, y)
    set_obj(n, 'Sound', sp(name))
    if prev is not None:
        link(prev, prevpin, n, 'execute')
    return n
def spawn2d(g, prev, prevpin, name, var, x, y, create=False, keep=False):
    # prev ▷ Spawn Sound 2D (or Create Sound 2D = not playing yet) ▷ Set <var>
    what = 'CreateSound2D' if create else 'SpawnSound2D'
    n = node(g, find_tid(g, what, 'Audio|' + what), x, y)
    set_obj(n, 'Sound', sp(name))
    if keep:
        setv(n, 'bAutoDestroy', 'false')
    link(prev, prevpin, n, 'execute')
    return SET(g, n, 'then', var, x + 380, y, val=opin(n, 'ReturnValue'))
def acall(g, what, x, y):
    # an AudioComponent function node. Its type id ('Audio|Components|Audio|FadeIn') is the same as the SynthComponent one and
    # create_node gives the SynthComponent node unless the declaring class is given (11/28)
    n = BT.create_node(g, 'Audio|Components|Audio|' + what, IP(x, y), unreal.AudioComponent.static_class())
    if n is None:
        raise RuntimeError('create_node failed AudioComponent.' + what)
    sp_ = [p for p in n.list_all_pins() if str(p.get_pin_name()) == 'self']
    if not sp_ or 'Audio Component' not in str(sp_[0].get_pin_type_display_string()):
        raise RuntimeError('%s target is %s' % (what, sp_[0].get_pin_type_display_string() if sp_ else None))
    return n
def comp_call(g, prev, prevpin, what, var, x, y, **args):
    # prev ▷ <var>.<what>(args) on an AudioComponent variable, only when it is valid -> (node, pin that goes on in both cases)
    v = G(g, var, x, y + 220)
    vb, ok, no = valid_branch(g, prev, prevpin, v, x + 200, y)
    n = acall(g, what, x + 520, y)
    link(vb, ok, n, 'execute'); link(v, None, n, 'self')
    for k, val in args.items():
        setv(n, k, val)
    return n, vb, no
def set_out(s):
    # the value pin of a Set <var> node (named Output_Get)
    return [p for p in pins(s, OUT) if not is_exec(p)][0]
def tail_join(g, n, vb, no, nxt_node):
    # both ways of comp_call go on to nxt_node
    link(n, 'then', nxt_node, 'execute'); link(vb, no, nxt_node, 'execute')

def snd_fn(bp, name, build, params=()):
    g = fgraph(bp, name, True)
    for prm in params:
        fparam(g, prm[0], prm[1], cls=prm[2] if len(prm) > 2 else None)
    en = entry(g); en.set_node_pos(IP(0, 0))
    build(g, en)
    return g
def call_node(g, bp, fn, x, y):
    # type ids drop the '_' of a function name: Snd_Begin -> 'CallFunction|SndBegin'
    k = fn.replace('_', '')
    try:
        t = find_tid(g, k, 'CallFunction|' + k)
    except RuntimeError:
        refresh_types(bp)
        t = find_tid(g, k, 'CallFunction|' + k)
    return node(g, t, x, y)
def hook_after(bp, g, n, pname, fn, data=None):
    p = pin(n, pname, True)
    nxt = list(p.list_connected_pins())
    if any(is_call(q.get_owning_node(), fn) for q in nxt):
        L('  hook', fn, 'after', n.get_node_title(), pname, '- already there'); return
    x, y = node_xy(n)
    c = call_node(g, bp, fn, x + 40, y - 260)
    for q in nxt:
        p.break_single_pin_link(q)
    link(p, None, c, 'execute')
    for q in nxt:
        link(c, 'then', q, None)
    for k, v in (data or {}).items():
        link(v, None, c, k)
    L('  hook', fn, 'after', n.get_node_title().split('\n')[0], pname, '->', [q.get_owning_node().get_node_title().split('\n')[0] for q in nxt])
def hook_before(bp, g, n, fn, pname='execute'):
    pi = pin(n, pname)
    prev = list(pi.list_connected_pins())
    if any(is_call(q.get_owning_node(), fn) for q in prev):
        L('  hook', fn, 'before', n.get_node_title(), '- already there'); return
    if not prev:
        raise RuntimeError('nothing runs %s.%s' % (n.get_node_title(), pname))
    x, y = node_xy(n)
    c = call_node(g, bp, fn, x - 40, y - 260)
    for q in prev:
        q.break_single_pin_link(pi)
        link(q, None, c, 'execute')
    link(c, 'then', pi, None)
    L('  hook', fn, 'before', n.get_node_title().split('\n')[0], 'from', [q.get_owning_node().get_node_title().split('\n')[0] for q in prev])
def ev_graph(bp):
    return BT.get_graph(bp, 'EventGraph')
def fn_graph(bp, name):
    if name not in [x.get_name() for x in BT.list_graphs(bp)]:
        raise RuntimeError('function %s not in %s' % (name, bp.get_name()))
    return BT.add_function_graph(bp, name)
def need_vars(bp, names, kind='obj', cls=None):
    for n in names:
        ensure_var(bp, n, kind, cls)
def plays(*names):
    # build(): entry ▷ Play Sound 2D (each name)
    def b(g, en):
        prev, pp, x = en, 'then', 260
        for nm in names:
            prev = play2d(g, prev, pp, nm, x, 0); pp = 'then'; x += 320
    return b
def finish(bp, path):
    if '//' in path:
        raise RuntimeError('bad path ' + path)
    BT.compile_blueprint(bp)
    st = bp.get_editor_property('status')
    L(bp.get_name(), 'compiled', st)
    if 'ERROR' in str(st).upper():
        raise RuntimeError(bp.get_name() + ' does not compile (not saved)')
    EAL.save_asset(path, only_if_is_dirty=False)
def gm_call(g, prev, prevpin, fn, x, y, sound=None):
    # prev ▷ Get Actor Of Class (BP_GameManager) ▷ Is Valid ▷ <fn>(Sound) on it -> (call node, IsValid node, its not-valid pin)
    # Get Actor Of Class has exec pins here: off the exec chain it is pruned and the Target link is lost (11/28)
    ga = node(g, find_tid(g, 'GetActorOfClass', 'Actor|GetActorOfClass'), x, y)
    set_cls(ga, 'ActorClass', GM_CLS)
    link(prev, prevpin, ga, 'execute')
    vb, ok, no = valid_branch(g, ga, 'then', opin(ga, 'ReturnValue'), x + 320, y)
    c = node(g, find_tid(g, fn, 'Class|BPGameManager|' + fn), x + 640, y)
    link(vb, ok, c, 'execute'); link(ga, 'ReturnValue', c, 'self')
    if sound:
        set_obj(c, 'Sound', sp(sound))
    return c, vb, no

# ---------------- settings ----------------
def step_settings():
    bfl = unreal.load_asset(BFL_PATH)
    mix = SND + '/SM_Settings.SM_Settings'
    def b_apply(g, en):
        prev, pp, x = en, 'then', 300
        for sc, src in [('SC_BGM', 'Bgm'), ('SC_SFX', 'Sfx')]:
            n = node(g, find_tid(g, 'SetSoundMixClassOverride', 'Audio|SetSoundMixClassOverride'), x, 0)
            set_obj(n, 'InSoundMixModifier', mix); set_obj(n, 'InSoundClass', '%s/%s.%s' % (SND, sc, sc))
            link(en, src, n, 'Volume'); setv(n, 'Pitch', '1.0'); setv(n, 'FadeInTime', '0.0'); setv(n, 'bApplyToChildren', 'true')
            link(prev, pp, n, 'execute'); prev, pp = n, 'then'; x += 380
        pu = node(g, find_tid(g, 'PushSoundMixModifier', 'Audio|PushSoundMixModifier'), x, 0)
        set_obj(pu, 'InSoundMixModifier', mix); link(prev, pp, pu, 'execute')
    snd_fn(bfl, 'ApplyVolumes', b_apply, [('Bgm', 'float'), ('Sfx', 'float')])
    BT.compile_blueprint(bfl)
    def b_sound(g, en):
        ll = call(g, 'LoadSettings', 'CallFunction|LoadSettings', 260, 0)
        link(en, 'then', ll, 'execute')
        av = call(g, 'ApplyVolumes', 'CallFunction|ApplyVolumes', 900, 0)
        link(ll, 'then', av, 'execute')
        link(get_ext(g, 'BgmVolume', opin(ll, 'Settings'), 560, 200, 'SGSettings'), 'BgmVolume', av, 'Bgm')
        link(get_ext(g, 'SfxVolume', opin(ll, 'Settings'), 560, 320, 'SGSettings'), 'SfxVolume', av, 'Sfx')
    snd_fn(bfl, 'ApplySound', b_sound)
    finish(bfl, BFL_PATH)
    # WBP_Settings: sliders -> ApplyVolumes, letting go of the SFX slider -> UI_Click
    w = unreal.load_asset(UIP + '/WBP_Settings')
    g = ev_graph(w)
    for sl, mine in [('BgmSlider', 'Bgm'), ('SfxSlider', 'Sfx')]:
        ev = [n for n in BT.find_nodes(g, sl) if isinstance(n, unreal.K2Node_ComponentBoundEvent) and 'valuechanged' in T(n)][0]
        t = exec_tail(ev)
        if is_call(t, 'ApplyVolumes'):
            L('  ', sl, 'already applies'); continue
        x, y = node_xy(t)
        av = node(g, find_tid(g, 'ApplyVolumes', 'BFLSettings|ApplyVolumes'), x + 360, y)
        link(t, 'then', av, 'execute')
        sv = G(g, 'Save', x + 40, y + 260)
        other = 'Sfx' if mine == 'Bgm' else 'Bgm'
        link(pin(ev, 'Value', True), None, av, mine)
        link(get_ext(g, other + 'Volume', sv, x + 200, y + 260, 'SGSettings'), other + 'Volume', av, other)
        L('  ', sl, 'OnValueChanged ▷ ApplyVolumes')
    ev = [n for n in BT.find_nodes(g, 'SfxSlider') if isinstance(n, unreal.K2Node_ComponentBoundEvent) and 'capture' in T(n)][0]
    t = exec_tail(ev)
    if isinstance(t, unreal.K2Node_CallFunction) and 'playsound2d' in T(t):
        L('   SfxSlider release click already there')
    else:
        x, y = node_xy(t)
        play2d(g, t, 'then', 'UI_Click', x + 360, y)
        L('   SfxSlider OnMouseCaptureEnd ▷ UI_Click')
    finish(w, UIP + '/WBP_Settings')

# ---------------- ui (button styles) ----------------
WBPS = {'WBP_Home': UIP, 'WBP_TrainingSetup': UIP, 'WBP_TrainingHUD': UIP, 'WBP_Locker': UIP, 'WBP_RewardPopup': UIP,
        'WBP_RecordPopup': UIP, 'WBP_TrainComplete': UIP, 'WBP_ChapterSelect': UIP, 'WBP_Settings': UIP,
        'WBP_StageClear2': JU, 'WBP_GameOver': JU, 'WBP_MainStageStart': JU, 'WBP_TutorialStart': JU}
BTN_PRESS = {
    'UI_Back': ['WBP_TrainingSetup.Btn_Back', 'WBP_ChapterSelect.Btn_Back', 'WBP_Settings.Btn_Back', 'WBP_Locker.Btn_Exit',
                'WBP_RewardPopup.Btn_X', 'WBP_RecordPopup.Btn_X', 'WBP_TrainingHUD.Btn_Home', 'WBP_StageClear2.Btn_Home',
                'WBP_GameOver.HomeButton', 'WBP_TrainingHUD.Btn_CamClose'],
    'UI_Confirm': ['WBP_Home.Btn_Continue', 'WBP_Home.Btn_TrainPlay', 'WBP_Home.Btn_TopPlay', 'WBP_TrainingSetup.Btn_StartTraining',
                   'WBP_ChapterSelect.Btn_Play', 'WBP_MainStageStart.StartButton', 'WBP_TutorialStart.StartButton',
                   'WBP_StageClear2.Btn_Retry', 'WBP_GameOver.RetryButton', 'WBP_TrainingHUD.Btn_Resume', 'WBP_TrainComplete.Btn_Home'],
    'UI_PopupOpen': ['WBP_Home.Btn_Settings', 'WBP_Home.Btn_Locker', 'WBP_Home.Btn_ChapterSelect', 'WBP_TrainingSetup.Btn_Gift',
                     'WBP_TrainingSetup.Btn_Calendar', 'WBP_TrainingSetup.Btn_AddExercise', 'WBP_TrainingHUD.Btn_Pause',
                     'WBP_TrainingHUD.Btn_Gift', 'WBP_TrainingHUD.Btn_Calendar', 'WBP_TrainingHUD.Btn_CamOpen'],
    'UI_AddItem': ['WBP_TrainingSetup.Btn_Ex%d' % i for i in range(4)],
    'UI_RemoveItem': ['WBP_TrainingSetup.Btn_Row%dRemove' % i for i in range(6)],
    'UI_OutfitChange': ['WBP_Locker.Btn_Equip'],
}
NO_HOVER = re.compile(r'^(Day\d+|Btn_Row\d+(Up|Remove)|Btn_Cam(Open|Close)|Btn_X)$')
def step_ui():
    press = {}
    for snd, keys in BTN_PRESS.items():
        for k in keys:
            press[k] = snd
    used = set()
    def slate(name):
        s = unreal.SlateSound()
        s.set_editor_property('resource_object', unreal.load_object(None, sp(name)))
        return s
    for wn, d in WBPS.items():
        d = d.rstrip('/')                    # JU ends with '/': a '//' package name makes the editor crash (11/28)
        w = unreal.load_asset(d + '/' + wn)
        if w is None:
            raise RuntimeError('missing ' + wn)
        res = UMG.call_method('GetWidgets', (w,))
        nb = 0
        for e in res.get_editor_property('widgets'):
            x = e.get_editor_property('widget')
            key = wn + '.' + x.get_name()
            if isinstance(x, unreal.Button):
                st = x.get_editor_property('widget_style')
                snd = press.get(key, 'UI_Click'); used.add(key)
                st.set_editor_property('pressed_slate_sound', slate(snd))
                st.set_editor_property('hovered_slate_sound', unreal.SlateSound() if NO_HOVER.match(x.get_name()) else slate('UI_Hover'))
                x.set_editor_property('widget_style', st)
                nb += 1
            elif isinstance(x, unreal.CheckBox):
                st = x.get_editor_property('widget_style')
                st.set_editor_property('checked_slate_sound', slate('UI_Click'))
                st.set_editor_property('unchecked_slate_sound', slate('UI_Click'))
                x.set_editor_property('widget_style', st)
                nb += 1
        finish(w, d + '/' + wn)
        L('  ', wn, 'buttons', nb)
    miss = [k for k in press if k not in used]
    if miss:
        L('   WARN table buttons not found:', miss)
    # check one
    w = unreal.load_asset(UIP + '/WBP_Home')
    for e in UMG.call_method('GetWidgets', (w,)).get_editor_property('widgets'):
        x = e.get_editor_property('widget')
        if x.get_name() == 'Btn_Continue':
            L('   check WBP_Home.Btn_Continue pressed =',
              x.get_editor_property('widget_style').get_editor_property('pressed_slate_sound').get_editor_property('resource_object'))

# ---------------- home ----------------
def step_home():
    path = MGR_PATH
    bp = unreal.load_asset(path)
    need_vars(bp, ['LobbyAudio'], 'obj', unreal.AudioComponent)
    def b_begin(g, en):
        ap = node(g, find_tid(g, 'ApplySound', 'BFLSettings|ApplySound'), 260, 0); link(en, 'then', ap, 'execute')
        s = spawn2d(g, ap, 'then', 'AMB_Lobby_loop', 'LobbyAudio', 600, 0, create=True)
        v = G(g, 'LobbyAudio', 1200, 220)
        fi = acall(g, 'FadeIn', 1400, 0)
        link(s, 'then', fi, 'execute'); link(v, None, fi, 'self'); setv(fi, 'FadeInDuration', '1.5')
    snd_fn(bp, 'Snd_Begin', b_begin)
    snd_fn(bp, 'Snd_Rep', plays('TRAIN_RepCount'))
    def b_toast(g, en):
        br = branch(g, en, 'then', pin(en, 'Warn', True), 260, 0)
        play2d(g, br, 'then', 'TRAIN_PostureWarning', 560, 0)
    snd_fn(bp, 'Snd_Toast', b_toast, [('Warn', 'bool')])
    snd_fn(bp, 'Snd_ExDone', plays('TRAIN_ExerciseComplete'))
    snd_fn(bp, 'Snd_TrainDone', plays('JINGLE_TrainingComplete'))
    def b_newskin(g, en):
        gt = op(g, 'Greater(>)', G(g, 'NewSkin', 60, 200), None, 260, 200, '0')
        br = branch(g, en, 'then', gt, 460, 0)
        play2d(g, br, 'then', 'JINGLE_NewOutfit', 760, 0)
    snd_fn(bp, 'Snd_NewSkin', b_newskin)
    BT.compile_blueprint(bp)
    eg = ev_graph(bp)
    hook_after(bp, eg, event(eg, 'Event BeginPlay'), 'then', 'Snd_Begin')
    g = fn_graph(bp, 'Counted'); hook_after(bp, g, entry(g), 'then', 'Snd_Rep')
    g = fn_graph(bp, 'TrainToast'); en = entry(g); hook_after(bp, g, en, 'then', 'Snd_Toast', {'Warn': pin(en, 'Warn', True)})
    g = fn_graph(bp, 'BeginSwitch')
    hook_before(bp, g, by_name(g, 'K2Node_VariableSet_43', 'SetTrainDone'), 'Snd_TrainDone')
    hook_before(bp, g, by_name(g, 'K2Node_VariableSet_47', 'SetTrainSwitching'), 'Snd_ExDone')
    hook_before(bp, eg, by_name(eg, 'K2Node_CallFunction_386', 'StartCameraFade'), 'Snd_NewSkin')
    finish(bp, path)

# ---------------- runner ----------------
AR_PATH = JB + 'BP_BossArena'
def b_over(g, en):
    # game over: ambience out, the drone hum out (game over in the boss fight), JINGLE_Fail
    st = call(g, 'StopAmbience', 'CallFunction|StopAmbience', 260, 0); link(en, 'then', st, 'execute')
    prev, pp = st, 'then'
    ar = unreal.load_asset(AR_PATH)
    if ar is not None and 'Snd_DroneOff' in [x.get_name() for x in BT.list_graphs(ar)]:
        v = G(g, 'BossArena', 560, 220)
        vb, ok, no = valid_branch(g, st, 'then', v, 600, 0)
        do = node(g, 'Class|BPBossArena|SndDroneOff', 900, 0)   # find_node_types does not list it here; the id works (CLAUDE.md 4장)
        cs = None
        try:
            link(v, None, do, 'self'); link(vb, ok, do, 'execute')
        except RuntimeError:                          # BossArena held as a plain Actor: cast first
            cs = node(g, find_tid(g, 'CastToBP_BossArena', 'Casting|CastToBP_BossArena', ['Class']), 760, 160)
            link(vb, ok, cs, 'execute'); link(v, None, cs, 'Object')
            link(cs, 'then', do, 'execute'); link(opin(cs, 'As'), None, do, 'self')
        pj = play2d(g, do, 'then', 'JINGLE_Fail', 1240, 0)
        link(vb, no, pj, 'execute')
        if cs is not None:
            link(cs, 'CastFailed', pj, 'execute')
    else:
        play2d(g, prev, pp, 'JINGLE_Fail', 600, 0)

def step_runner():
    # BP_GameManager
    path = JB + 'BP_GameManager'
    bp = unreal.load_asset(path)
    need_vars(bp, ['AmbAudio'], 'obj', unreal.AudioComponent)
    def b_setamb(g, en):
        n, vb, no = comp_call(g, en, 'then', 'FadeOut', 'AmbAudio', 260, 0, FadeOutDuration='1.5', FadeVolumeLevel='0.0')
        cr = node(g, find_tid(g, 'CreateSound2D', 'Audio|CreateSound2D'), 1160, 0)
        tail_join(g, n, vb, no, cr)
        link(en, 'Sound', cr, 'Sound')
        s = SET(g, cr, 'then', 'AmbAudio', 1540, 0, val=opin(cr, 'ReturnValue'))
        v = G(g, 'AmbAudio', 1700, 220)
        fi = acall(g, 'FadeIn', 1900, 0)
        link(s, 'then', fi, 'execute'); link(v, None, fi, 'self'); setv(fi, 'FadeInDuration', '1.5')
    snd_fn(bp, 'SetAmbience', b_setamb, [('Sound', 'obj', unreal.SoundBase.static_class())])
    def b_stopamb(g, en):
        comp_call(g, en, 'then', 'FadeOut', 'AmbAudio', 260, 0, FadeOutDuration='1.5', FadeVolumeLevel='0.0')
    snd_fn(bp, 'StopAmbience', b_stopamb)
    BT.compile_blueprint(bp)
    def b_begin(g, en):
        ap = node(g, find_tid(g, 'ApplySound', 'BFLSettings|ApplySound'), 260, 0); link(en, 'then', ap, 'execute')
        sa = call(g, 'SetAmbience', 'CallFunction|SetAmbience', 600, 0); link(ap, 'then', sa, 'execute')
        set_obj(sa, 'Sound', sp('AMB_Factory_loop'))
    snd_fn(bp, 'Snd_Begin', b_begin)
    snd_fn(bp, 'Snd_GameOver', b_over)
    BT.compile_blueprint(bp)
    eg = ev_graph(bp)
    hook_after(bp, eg, event(eg, 'Event BeginPlay'), 'then', 'Snd_Begin')
    hook_after(bp, eg, event(eg, 'ShowGameOver'), 'then', 'Snd_GameOver')
    finish(bp, path)
    # BP_Player
    path = JB + 'BP_Player'
    bp = unreal.load_asset(path)
    snd_fn(bp, 'Snd_Rep', plays('TRAIN_RepCount'))
    snd_fn(bp, 'Snd_ExDone', plays('TRAIN_ExerciseComplete'))
    snd_fn(bp, 'Snd_Warn', plays('TRAIN_PostureWarning'))
    snd_fn(bp, 'Snd_Crash', plays('OBS_BoxCrash'))
    BT.compile_blueprint(bp)
    eg = ev_graph(bp)
    hook_after(bp, eg, event(eg, 'PracticeRep'), 'then', 'Snd_Rep')
    hook_after(bp, eg, event(eg, 'ObliqueRep'), 'then', 'Snd_Rep')
    hook_before(bp, eg, by_name(eg, 'K2Node_VariableSet_59', 'SetSquatCount'), 'Snd_Rep')
    hook_before(bp, eg, by_name(eg, 'K2Node_CallFunction_28', 'ShowLine'), 'Snd_ExDone')
    hook_before(bp, eg, by_name(eg, 'K2Node_VariableSet_23', 'SetIsPracticing'), 'Snd_ExDone')
    hook_before(bp, eg, by_name(eg, 'K2Node_VariableSet_64', 'SetObliquePracticing'), 'Snd_ExDone')
    hook_before(bp, eg, by_name(eg, 'K2Node_VariableSet_88', 'SetIsWarmingUp'), 'Snd_ExDone')
    hook_before(bp, eg, by_name(eg, 'K2Node_ExecutionSequence_4', 'Sequence'), 'Snd_Warn')
    hook_after(bp, eg, event(eg, 'ObstacleHit'), 'then', 'Snd_Crash')
    finish(bp, path)
    # BP_Bunny
    path = JB + 'BP_Bunny'
    bp = unreal.load_asset(path)
    need_vars(bp, ['FootAudio', 'WindUpAudio'], 'obj', unreal.AudioComponent)
    ensure_var(bp, 'FootOn', 'bool')
    def b_footinit(g, en):
        spawn2d(g, en, 'then', 'BUNNY_Footsteps_loop', 'FootAudio', 260, 0, create=True, keep=True)
    snd_fn(bp, 'Snd_FootInit', b_footinit)
    def b_foot(g, en):
        want = AND(g, [op(g, 'Greater(>)', G(g, 'RunSpeed', 0, 300), None, 200, 300, '50.0'),
                       NOT(g, 'IsJumping', 0, 420), NOT(g, 'IsDead', 0, 540), NOT(g, 'IsWaiting', 0, 660)], 400, 420)
        xo = node(g, find_tid(g, 'XORBoolean', 'Math|Boolean|XORBoolean'), 900, 300)
        link(want, None, xo, 'A'); link(G(g, 'FootOn', 700, 380), None, xo, 'B')
        br = branch(g, en, 'then', opin(xo, 'ReturnValue'), 1100, 0)
        s = SET(g, br, 'then', 'FootOn', 1400, 0, val=want)
        v = G(g, 'FootAudio', 1650, 260)
        vb, ok, no = valid_branch(g, s, 'then', v, 1700, 0)
        b2 = branch(g, vb, ok, want, 2050, 0)
        fi = acall(g, 'FadeIn', 2400, -120)
        link(b2, 'then', fi, 'execute'); link(v, None, fi, 'self'); setv(fi, 'FadeInDuration', '0.12')
        fo = acall(g, 'FadeOut', 2400, 160)
        link(b2, 'else', fo, 'execute'); link(v, None, fo, 'self'); setv(fo, 'FadeOutDuration', '0.2'); setv(fo, 'FadeVolumeLevel', '0.0')
    snd_fn(bp, 'Snd_FootUpdate', b_foot)
    snd_fn(bp, 'Snd_Jump', plays('BUNNY_Jump'))
    snd_fn(bp, 'Snd_Land', plays('BUNNY_Land'))
    snd_fn(bp, 'Snd_Slide', plays('BUNNY_Slide'))
    def b_windstop(g, en):
        comp_call(g, en, 'then', 'FadeOut', 'WindUpAudio', 260, 0, FadeOutDuration='0.25', FadeVolumeLevel='0.0')
    snd_fn(bp, 'Snd_WindUpStop', b_windstop)
    def b_wind(g, en):
        # one ratchet per turn of the key (the file has 4 ratchets in 4 s): stop the one before, play, stop it after 0.8 s
        n, vb, no = comp_call(g, en, 'then', 'FadeOut', 'WindUpAudio', 260, 0, FadeOutDuration='0.08', FadeVolumeLevel='0.0')
        sp_ = node(g, find_tid(g, 'SpawnSound2D', 'Audio|SpawnSound2D'), 1160, 0)
        set_obj(sp_, 'Sound', sp('BUNNY_WindUp'))
        tail_join(g, n, vb, no, sp_)
        s = SET(g, sp_, 'then', 'WindUpAudio', 1540, 0, val=opin(sp_, 'ReturnValue'))
        tm = node(g, find_tid(g, 'SetTimerbyFunctionName', 'Utilities|Time|SetTimerbyFunctionName'), 1900, 0)
        link(s, 'then', tm, 'execute'); setv(tm, 'FunctionName', 'Snd_WindUpStop'); setv(tm, 'Time', '0.8')
    snd_fn(bp, 'Snd_WindUp', b_wind)
    BT.compile_blueprint(bp)
    eg = ev_graph(bp)
    hook_after(bp, eg, event(eg, 'Event BeginPlay'), 'then', 'Snd_FootInit')
    hook_after(bp, eg, event(eg, 'Event Tick'), 'then', 'Snd_FootUpdate')
    tl = by_name(eg, 'K2Node_Timeline_0', 'JumpTimeline')
    for p in pins(tl, IN):
        if is_exec(p) and p.list_connected_pins():
            hook_before(bp, eg, tl, 'Snd_Jump', str(p.get_pin_name()))
    hook_after(bp, eg, tl, 'Finished', 'Snd_Land')
    hook_before(bp, eg, by_name(eg, 'K2Node_CallFunction_7', 'PlayAnimation'), 'Snd_Slide')
    hook_after(bp, eg, event(eg, 'WindKeyTurn'), 'then', 'Snd_WindUp')
    finish(bp, path)
    # WBP_Subtitle
    path = JU + 'WBP_Subtitle'
    bp = unreal.load_asset(path)
    need_vars(bp, ['CountAudio'], 'obj', unreal.AudioComponent)
    def b_count(g, en):
        spawn2d(g, en, 'then', 'TRAIN_Countdown', 'CountAudio', 260, 0)
    snd_fn(bp, 'Snd_Count', b_count)
    def b_result(g, en):
        n, vb, no = comp_call(g, en, 'then', 'FadeOut', 'CountAudio', 260, 0, FadeOutDuration='0.1', FadeVolumeLevel='0.0')
        br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), 1160, 0)
        tail_join(g, n, vb, no, br); link(en, 'Success', br, 'Condition')
        play2d(g, br, 'then', 'TRAIN_GoodPosture', 1460, 0)
    snd_fn(bp, 'Snd_Result', b_result, [('Success', 'bool')])
    BT.compile_blueprint(bp)
    eg = ev_graph(bp)
    hook_after(bp, eg, event(eg, 'StartCountdown'), 'then', 'Snd_Count')
    ev = event(eg, 'ShowResult')
    hook_after(bp, eg, ev, 'then', 'Snd_Result', {'Success': pin(ev, 'Success', True)})
    finish(bp, path)
    # WBP_WindGauge
    path = JU + 'WBP_WindGauge'
    bp = unreal.load_asset(path)
    snd_fn(bp, 'Snd_Hit', plays('BUNNY_Hit'))
    BT.compile_blueprint(bp)
    eg = ev_graph(bp)
    hook_after(bp, eg, event(eg, 'PlayDamage'), 'then', 'Snd_Hit')
    finish(bp, path)
    # WBP_TutorialClear
    path = JU + 'WBP_TutorialClear'
    bp = unreal.load_asset(path)
    snd_fn(bp, 'Snd_Clear', plays('JINGLE_StageClear'))
    BT.compile_blueprint(bp)
    eg = ev_graph(bp)
    hook_after(bp, eg, event(eg, 'Event Construct'), 'then', 'Snd_Clear')
    finish(bp, path)

# ---------------- boss ----------------
def step_boss():
    path = JB + 'BP_BossArena'
    bp = unreal.load_asset(path)
    need_vars(bp, ['HoverAudio', 'WindAudio', 'ChargeAudio'], 'obj', unreal.AudioComponent)
    def b_intro(g, en):
        gm_call(g, en, 'then', 'SetAmbience', 260, 0, sound='AMB_BossRoom_loop')
    snd_fn(bp, 'Snd_IntroStart', b_intro)
    def b_drone(g, en):
        pj = play2d(g, en, 'then', 'JINGLE_BossAppear', 260, 0)
        d = G(g, 'Drone', 560, 260)
        vb, ok, no = valid_branch(g, pj, 'then', d, 620, 0)
        rc = get_ext(g, 'DefaultSceneRoot', d, 760, 300, 'BPDrone')      # the drone's root (the same one MoveComponentTo moves)
        sa = node(g, find_tid(g, 'SpawnSoundAttached', 'Audio|SpawnSoundAttached'), 1000, 0)
        set_obj(sa, 'Sound', sp('BOSS_DroneHover_loop'))
        link(vb, ok, sa, 'execute'); link(rc, 'DefaultSceneRoot', sa, 'AttachToComponent')
        SET(g, sa, 'then', 'HoverAudio', 1400, 0, val=opin(sa, 'ReturnValue'))
    snd_fn(bp, 'Snd_DroneIn', b_drone)
    def b_on(name, var):
        def b(g, en):
            spawn2d(g, en, 'then', name, var, 260, 0)
        return b
    def b_off(var, t):
        def b(g, en):
            comp_call(g, en, 'then', 'FadeOut', var, 260, 0, FadeOutDuration=str(t), FadeVolumeLevel='0.0')
        return b
    snd_fn(bp, 'Snd_WindOn', b_on('BOSS_WindMode_loop', 'WindAudio'))
    snd_fn(bp, 'Snd_WindOff', b_off('WindAudio', 0.6))
    snd_fn(bp, 'Snd_ChargeOn', b_on('BOSS_Charge', 'ChargeAudio'))
    snd_fn(bp, 'Snd_ChargeOff', b_off('ChargeAudio', 0.2))
    snd_fn(bp, 'Snd_DroneOff', b_off('HoverAudio', 1.2))
    snd_fn(bp, 'Snd_Crash', plays('OBS_BoxCrash'))
    snd_fn(bp, 'Snd_Coin', plays('UI_Coin'))
    snd_fn(bp, 'Snd_PartHit', plays('BOSS_MetalHit', 'BOSS_Stun'))
    snd_fn(bp, 'Snd_Reboot', plays('BOSS_Reboot'))
    snd_fn(bp, 'Snd_Punch', plays('BUNNY_SquatPunch'))
    snd_fn(bp, 'Snd_PunchHit', plays('BOSS_MetalHit'))
    snd_fn(bp, 'Snd_Boom', plays('BOSS_Explosion', 'JINGLE_BossDefeat'))
    def b_clear(g, en):
        c, vb, no = gm_call(g, en, 'then', 'StopAmbience', 260, 0)
        pj = play2d(g, c, 'then', 'JINGLE_StageClear', 1260, 0)
        link(vb, no, pj, 'execute')
    snd_fn(bp, 'Snd_Clear', b_clear)
    BT.compile_blueprint(bp)
    eg = ev_graph(bp)
    hook_before(bp, eg, by_name(eg, 'K2Node_CallFunction_18', 'SetViewTargetwithBlend'), 'Snd_IntroStart')
    hook_before(bp, eg, by_name(eg, 'K2Node_CallFunction_38', 'SetActorHiddenInGame'), 'Snd_DroneIn')
    hook_before(bp, eg, by_name(eg, 'K2Node_VariableSet_30', 'SetWindTime'), 'Snd_WindOn')
    hook_before(bp, eg, by_name(eg, 'K2Node_VariableSet_35', 'SetWindOn'), 'Snd_WindOff')
    hook_before(bp, eg, by_name(eg, 'K2Node_VariableSet_38', 'SetWindOn'), 'Snd_WindOff')
    hook_after(bp, eg, event(eg, 'LaserFire'), 'then', 'Snd_ChargeOn')
    hook_before(bp, eg, by_name(eg, 'K2Node_CallFunction_1026', 'HideLaserBeams'), 'Snd_ChargeOff')
    hook_after(bp, eg, event(eg, 'BoxBurstFx'), 'then', 'Snd_Crash')
    hook_after(bp, eg, event(eg, 'ShowItem'), 'then', 'Snd_Coin')
    hook_after(bp, eg, event(eg, 'PartHit'), 'then', 'Snd_PartHit')
    hook_before(bp, eg, by_name(eg, 'K2Node_CallFunction_376', 'Talk'), 'Snd_Reboot')
    hook_before(bp, eg, by_name(eg, 'K2Node_VariableSet_145', 'SetPunching'), 'Snd_Punch')
    hook_after(bp, eg, event(eg, 'PunchHit'), 'then', 'Snd_PunchHit')
    hook_after(bp, eg, event(eg, 'DroneDefeated'), 'then', 'Snd_DroneOff')
    hook_before(bp, eg, by_name(eg, 'K2Node_CallFunction_938', 'PlayWorldCameraShake'), 'Snd_Boom')
    hook_after(bp, eg, event(eg, 'ShowStageClear'), 'then', 'Snd_Clear')
    finish(bp, path)
    gpath = JB + 'BP_GameManager'
    gmb = unreal.load_asset(gpath)
    snd_fn(gmb, 'Snd_GameOver', b_over)            # now with the drone hum out
    finish(gmb, gpath)

try:
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for s in P['steps']:
        L('step', s)
        {'import': step_import, 'settings': step_settings, 'ui': step_ui, 'home': step_home, 'runner': step_runner,
         'boss': step_boss}[s]()
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
