# build_bgm.py - 배경 음악 (BGM 8곡) (2026-12-04, HANDOFF 31)
#  사운드 팀원 BGM -> bgm_prep.py (컨테이너, 반복 구간 · 크기) -> Saved/SoundSource/BGM/*.wav -> 이 스크립트
#  steps (P['steps'], 기본 전부. BP 를 고치는 단계는 그 BP 가 놓이지 않은 맵에서 — 레벨이 "바뀜" 이 안 되게):
#   'import'  웨이브 8 (/Game/_Jelly/Sound/BGM/BGM_xx, SC_BGM, PCM, Load on Demand) + MetaSound 8 (MS_BGM_xx: Wave Player
#             (Stereo), Loop 켬, 그래프 입력 Wave · LoopStart · LoopDuration = 처음 한 번은 0 부터, 그다음 S ~ E 반복).
#             MetaSound: SC_BGM, Virtualization = Play When Silent (배경음 0 % 에서도 멈추지 않음). 이미 있으면 덮어씀 (참조 유지)
#   'gm'      BP_GameManager: 음악 함수 SetMusic(Sound, Fade) · StopMusic(Fade) · MusicVolume(Level, Time) · MusicLater(Sound,
#             Delay, Fade) · MusicPending + 끼우기 (시작 = 02 준비, StartRun = 05 달리기 A, 맵 뒤 1/3 = 06 달리기 B, 게임오버 = 끔)
#             + 벨트 소리 BeltOn · BeltOff (노션 「컨베이어 벨트」: 달리는 동안 OBS_Conveyor_loop 를 작게, BELT_VOL)
#   'player'  BP_Player: MainStageEnd = 음악 · 벨트 끔, TutorialEnd = 끔 + 7.5초 뒤 01 홈 (결과 곡 대신)       <- 'gm' 다음
#   'boss'    BP_BossArena: 드론 등장 징글 끝 (4.6초 뒤) = 07, 싸움 시작 = 07 (이미 나오면 그대로), 체력 절반 뒤 "재부팅 완료" = 08,
#             드론 쓰러짐 = 끔, 클리어 = 3.5초 뒤 01   <- 'gm' 다음
#             ('gm' · 'player' · 'boss' 는 GM · Player · BossArena 가 없는 L_Home 에서)
#   'home'    BP_HomeManager: 같은 음악 함수 + 운동 사이 쉬는 동안 작게 · 일시정지 작게 · 마지막 운동 끝 = 끔 · 결과 화면 = 01,
#             위젯 4개 Event Construct: WBP_Home = 01 · WBP_TrainingSetup = 02 · WBP_Locker = 04 · WBP_TrainingHUD = 03
#             (BP_HomeManager 가 없는 L_JellyRoom · L_MainStage 에서)
#   'check'   끼운 자리 · MetaSound 입력값을 읽기만
#  다시 돌려도 됨: 함수는 다시 만들고, 끼우기는 그 그래프에 같은 Snd_Bgm* 호출이 이미 있으면 건너뜀.
#  build_sound.py · build_voice.py 를 다시 돌렸다면 이것도 다시 ('home' · 'gm' …).
#  py P={'steps':['import']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_bgm.py',encoding='utf-8').read())
#  Log 'CLAUDE| BGM', 결과 Saved/ClaudeSurvey/bgm/build_bgm.json
import unreal, traceback, os, re, json, hashlib, time
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
def L(*a):
    unreal.log('CLAUDE| BGM ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['import', 'gm', 'player', 'boss', 'home', 'check'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SRC = ROOT + 'Saved/SoundSource/BGM/'
DST = '/Game/_Jelly/Sound/BGM'
SC_BGM = '/Game/_Jelly/Sound/SC_BGM'
JB = '/Game/_Jelly/Blueprints/'
GM_CLS = JB + 'BP_GameManager.BP_GameManager_C'
OUTJ = ROOT + 'Saved/ClaudeSurvey/bgm/build_bgm.json'
# 반복 구간 (초, bgm_prep.py 가 찾음 = bgm_loops.json). 파일은 0 ~ E 까지라 LoopDuration = E - S
LOOPS = {
    'BGM_01_Home':             (15.4529, 76.6758),
    'BGM_02_Training_Ready':   (5.4335, 63.2148),
    'BGM_03_Training_Workout': (18.9010, 81.8291),
    'BGM_04_LockerRoom':       (17.3685, 76.0344),
    'BGM_05_Ch1_Run_A':        (9.8569, 53.4766),
    'BGM_06_Ch1_Run_B':        (49.7255, 117.7979),
    'BGM_07_Ch1_Boss_P1':      (15.6386, 114.8338),
    'BGM_08_Ch1_Boss_P2':      (13.6301, 109.4655),
}
HOME, READY, WORKOUT, LOCKER = 'BGM_01_Home', 'BGM_02_Training_Ready', 'BGM_03_Training_Workout', 'BGM_04_LockerRoom'
RUN_A, RUN_B, BOSS1, BOSS2 = 'BGM_05_Ch1_Run_A', 'BGM_06_Ch1_Run_B', 'BGM_07_Ch1_Boss_P1', 'BGM_08_Ch1_Boss_P2'
BELT = '/Game/_Jelly/Sound/OBS/OBS_Conveyor_loop.OBS_Conveyor_loop'
BELT_VOL = '0.3'      # 벨트 소리 크기 (파일 -15.5 LUFS 로 커서 공장 환경음 근처까지 줄임)
RUNB_X = 33090.0      # 맵 뒤쪽 1/3 = 300 + (49485 - 300) * 2/3 (게임오버 진행도와 같은 범위)
def ms_path(name):
    return '%s/MS_%s.MS_%s' % (DST, name, name)
RES = {'steps': P['steps']}
KEEP = []

# ---------------- import ----------------
def md5(path):
    h = hashlib.md5()
    with open(path, 'rb') as f:
        for blk in iter(lambda: f.read(1 << 20), b''):
            h.update(blk)
    return h.hexdigest()
def chk(r, what):
    if r is None or (hasattr(unreal, 'MetaSoundBuilderResult') and r != unreal.MetaSoundBuilderResult.SUCCEEDED):
        raise RuntimeError('MetaSound %s -> %s' % (what, r))
def lit(x):
    return x[0] if isinstance(x, tuple) else x
def make_ms(name, wave, s, e):
    sub = unreal.get_engine_subsystem(unreal.MetaSoundBuilderSubsystem)
    ed = unreal.get_editor_subsystem(unreal.MetaSoundEditorSubsystem)
    bname = 'ClaudeBGM_%s_%d' % (name, int(time.time() * 1000) % 100000000)
    b, on_play, on_fin, outs, r = sub.create_source_builder(bname, output_format=unreal.MetaSoundOutputAudioFormat.STEREO,
                                                            is_one_shot=False)
    chk(r, 'create builder')
    h_w, r = b.add_graph_input_node('Wave', 'WaveAsset', lit(sub.create_object_meta_sound_literal(wave)), False); chk(r, 'in Wave')
    h_s, r = b.add_graph_input_node('LoopStart', 'Time', lit(sub.create_float_meta_sound_literal(float(s))), False); chk(r, 'in LoopStart')
    h_d, r = b.add_graph_input_node('LoopDuration', 'Time', lit(sub.create_float_meta_sound_literal(float(e - s))), False); chk(r, 'in LoopDuration')
    cn = unreal.MetasoundFrontendClassName()
    cn.set_editor_property('namespace', 'UE'); cn.set_editor_property('name', 'Wave Player'); cn.set_editor_property('variant', 'Stereo')
    wp, r = b.add_node_by_class_name(cn, 1); chk(r, 'Wave Player')
    def inp(n):
        h, r_ = b.find_node_input_by_name(wp, n); chk(r_, 'input ' + n); return h
    def outp(n):
        h, r_ = b.find_node_output_by_name(wp, n); chk(r_, 'output ' + n); return h
    chk(b.connect_nodes(on_play, inp('Play')), 'OnPlay -> Play')
    chk(b.connect_nodes(h_w, inp('Wave Asset')), 'Wave')
    chk(b.connect_nodes(h_s, inp('Loop Start')), 'Loop Start')
    chk(b.connect_nodes(h_d, inp('Loop Duration')), 'Loop Duration')
    chk(b.set_node_input_default(inp('Loop'), lit(sub.create_bool_meta_sound_literal(True))), 'Loop = true')
    names = [str(b.get_node_input_data(o)[0]) for o in outs]
    left = [o for o, n in zip(outs, names) if n.endswith(':0') or 'left' in n.lower()]
    right = [o for o, n in zip(outs, names) if n.endswith(':1') or 'right' in n.lower()]
    if not left or not right:
        left, right = [outs[0]], [outs[1]]
    chk(b.connect_nodes(outp('Out Left'), left[0]), 'Out Left')
    chk(b.connect_nodes(outp('Out Right'), right[0]), 'Out Right')
    try:   # 그래프 정리 (보기용)
        for nm, x, y in [('Wave', -420, 0), ('LoopStart', -420, 160), ('LoopDuration', -420, 280)]:
            nh = lit(b.find_graph_input_node(nm))
            ed.set_node_location(b, nh, unreal.Vector2D(x, y))
        ed.set_node_location(b, wp, unreal.Vector2D(0, 0))
    except Exception as ex:
        L('  node location skipped', ex)
    path = DST + '/MS_' + name
    if EAL.does_asset_exist(path):
        ms = unreal.load_asset(path)
        b.build_and_overwrite_meta_sound(ms, False)
        how = 'overwrite'
    else:
        out = ed.build_to_asset(b, 'Fittory', 'MS_' + name, DST, wave)
        if isinstance(out, tuple):
            chk(out[-1], 'build_to_asset')
        ms = unreal.load_asset(path)
        how = 'new'
    KEEP.append(b)     # unregister 하지 않음 (12/04: 빌더를 unregister 한 시험 뒤 파이썬이 튕김 — 원인 확실치 않아 피함)
    if ms is None:
        raise RuntimeError('MetaSound not made ' + path)
    ms.set_editor_property('sound_class_object', unreal.load_asset(SC_BGM))
    ms.set_editor_property('virtualization_mode', unreal.VirtualizationMode.PLAY_WHEN_SILENT)
    EAL.save_asset(path, only_if_is_dirty=False)
    L('  MetaSound', name, how, 'outs', names)
    return ms
def step_import():
    sc = unreal.load_asset(SC_BGM)
    if sc is None:
        raise RuntimeError('no ' + SC_BGM)
    tasks, sums = [], {}
    for name in LOOPS:
        f = SRC + name + '.wav'
        if not os.path.exists(f):
            raise RuntimeError('no source ' + f)
        sums[name] = md5(f)
        t = unreal.AssetImportTask()
        t.set_editor_property('filename', f)
        t.set_editor_property('destination_path', DST)
        t.set_editor_property('destination_name', name)
        t.set_editor_property('automated', True)
        t.set_editor_property('replace_existing', True)
        t.set_editor_property('save', False)
        tasks.append(t)
    AT.import_asset_tasks(tasks)
    RES['md5'] = sums
    out = {}
    for name, (s, e) in LOOPS.items():
        w = unreal.load_asset(DST + '/' + name)
        if not isinstance(w, unreal.SoundWave):
            raise RuntimeError('not a SoundWave: ' + name)
        w.set_editor_property('looping', False)
        w.set_editor_property('sound_class_object', sc)
        w.set_sound_asset_compression_type(unreal.SoundAssetCompressionType.PCM, True)
        w.set_editor_property('loading_behavior', unreal.SoundWaveLoadingBehavior.LOAD_ON_DEMAND)
        EAL.save_asset(DST + '/' + name, only_if_is_dirty=False)
        dur = float(w.get_editor_property('duration'))
        if abs(dur - e) > 0.05:
            L('  WARN', name, 'wave length %.3f != loop end %.3f' % (dur, e))
        make_ms(name, w, s, e)
        out[name] = {'dur': dur, 'loop_start': s, 'loop_end': e, 'md5': sums[name]}
        L('  wave', name, 'dur %.3f' % dur, 'md5', sums[name])
    RES['import'] = out

# ---------------- graph helpers (build_sound.py 와 같은 것) ----------------
def T(n):
    return re.sub(r'[\s_]', '', str(n.get_node_title()).split('\n')[0]).lower()
def is_call(n, fn):
    return n is not None and isinstance(n, unreal.K2Node_CallFunction) and T(n) == fn.replace('_', '').lower()
def calls(g, fn):
    return [n for n in BT.find_nodes(g, '') if is_call(n, fn)]
def event(g, title):
    want = title.replace(' ', '').lower()
    for n in BT.find_nodes(g, ''):
        if isinstance(n, (unreal.K2Node_Event, unreal.K2Node_CustomEvent, unreal.K2Node_ComponentBoundEvent)) and T(n) == want:
            return n
    raise RuntimeError('event %s not in %s' % (title, g.get_name()))
def set_obj(n, pname, path):
    unreal.load_object(None, path)
    p = pin(n, pname)
    p.set_pin_value(path)
    if path.split('.')[-1] not in str(p.get_pin_value()):
        raise RuntimeError('object pin %s empty (%s)' % (pname, p.get_pin_value()))
def acall(g, what, x, y):
    n = BT.create_node(g, 'Audio|Components|Audio|' + what, IP(x, y), unreal.AudioComponent.static_class())
    if n is None:
        raise RuntimeError('create_node failed AudioComponent.' + what)
    sp_ = [p for p in n.list_all_pins() if str(p.get_pin_name()) == 'self']
    if not sp_ or 'Audio Component' not in str(sp_[0].get_pin_type_display_string()):
        raise RuntimeError('%s target is %s' % (what, sp_[0].get_pin_type_display_string() if sp_ else None))
    return n
def comp_call(g, prev, prevpin, what, var, x, y, **args):
    v = G(g, var, x, y + 220)
    vb, ok, no = valid_branch(g, prev, prevpin, v, x + 200, y)
    n = acall(g, what, x + 520, y)
    link(vb, ok, n, 'execute'); link(v, None, n, 'self')
    for k, val in args.items():
        if isinstance(val, unreal.BlueprintGraphPin):
            link(val, None, n, k)
        else:
            setv(n, k, val)
    return n, vb, no
def fn_build(bp, name, build, params=()):
    g = fgraph(bp, name, True)
    for prm in params:
        fparam(g, prm[0], prm[1], cls=prm[2] if len(prm) > 2 else None)
    en = entry(g); en.set_node_pos(IP(0, 0))
    build(g, en)
    return g
def call_node(g, bp, fn, x, y):
    k = fn.replace('_', '')
    try:
        t = find_tid(g, k, 'CallFunction|' + k)
    except RuntimeError:
        refresh_types(bp)
        t = find_tid(g, k, 'CallFunction|' + k)
    return node(g, t, x, y)
def other_call(g, cls_tag, fn, x, y):
    k = fn.replace('_', '')
    try:
        t = find_tid(g, k, 'Class|%s|%s' % (cls_tag, k))
    except RuntimeError:
        t = 'Class|%s|%s' % (cls_tag, k)        # 다른 BP 함수는 목록에 없어도 이 id 로 만들어짐 (22-8)
    return node(g, t, x, y)
def hook_after(bp, g, n, pname, fn):
    if calls(g, fn):
        L('  hook', fn, '- already in', g.get_name()); return False
    p = pin(n, pname, True)
    nxt = list(p.list_connected_pins())
    x, y = node_xy(n)
    c = call_node(g, bp, fn, x + 40, y - 260)
    for q in nxt:
        p.break_single_pin_link(q)
    link(p, None, c, 'execute')
    for q in nxt:
        link(c, 'then', q, None)
    L('  hook', fn, 'after', str(n.get_node_title()).split('\n')[0], pname, '->', [str(q.get_owning_node().get_node_title()).split('\n')[0] for q in nxt])
    return True
def hook_between(bp, g, a, apin, b, fn):
    # a.apin ▷ b  ->  a.apin ▷ fn ▷ b   (only that one link; b's other incoming links stay)
    if calls(g, fn):
        L('  hook', fn, '- already in', g.get_name()); return False
    pa = pin(a, apin, True); pb = exec_pin(b)
    pa.break_single_pin_link(pb)
    x, y = node_xy(b)
    c = call_node(g, bp, fn, x - 40, y - 260)
    link(pa, None, c, 'execute'); link(c, 'then', pb, None)
    L('  hook', fn, 'between', str(a.get_node_title()).split('\n')[0], 'and', str(b.get_node_title()).split('\n')[0])
    return True
def hook_before(bp, g, n, fn, pname='execute'):
    if calls(g, fn):
        L('  hook', fn, '- already in', g.get_name()); return False
    pi = pin(n, pname)
    prev = list(pi.list_connected_pins())
    if not prev:
        raise RuntimeError('nothing runs %s.%s' % (n.get_node_title(), pname))
    x, y = node_xy(n)
    c = call_node(g, bp, fn, x - 40, y - 260)
    for q in prev:
        q.break_single_pin_link(pi)
        link(q, None, c, 'execute')
    link(c, 'then', pi, None)
    L('  hook', fn, 'before', str(n.get_node_title()).split('\n')[0])
    return True
def one(nodes, what):
    if len(nodes) != 1:
        raise RuntimeError('%s: found %d' % (what, len(nodes)))
    return nodes[0]
def finish(bp, path):
    BT.compile_blueprint(bp)
    st = bp.get_editor_property('status')
    L(bp.get_name(), 'compiled', st)
    if 'ERROR' in str(st).upper():
        raise RuntimeError(bp.get_name() + ' does not compile (not saved)')
    EAL.save_asset(path, only_if_is_dirty=False)
def ensure_float(bp, name):
    ensure_var(bp, name, 'float')
def obj_equal(g, a, b, x, y):
    t = find_tid(g, 'Equal', 'Utilities|Operators|Equal(==)', ctx=a)      # 오브젝트 핀에 맞춘 Equal (==)
    n = node(g, t, x, y)
    ins = [p for p in pins(n, IN) if not is_exec(p)]
    link(a, None, ins[0], None); link(b, None, ins[1], None)
    return opin(n, 'ReturnValue')
def clear_timer(g, prev, prevpin, x, y):
    # Clear Timer by Function Name (MusicPending) — 없으면 건너뜀 (MusicLater 를 못 취소할 뿐)
    try:
        t = find_tid(g, 'ClearTimerbyFunctionName', 'ClearTimerbyFunctionName')
    except RuntimeError as ex:
        L('  no ClearTimerbyFunctionName node', ex)
        return prev, prevpin
    n = node(g, t, x, y)
    link(prev, prevpin, n, 'execute'); setv(n, 'FunctionName', 'MusicPending')
    return n, 'then'

# ---------------- 음악 함수 (게임 매니저 · 홈 매니저 같은 몸통) ----------------
def build_music_core(bp):
    ensure_var(bp, 'MusicAudio', 'obj', unreal.AudioComponent)
    ensure_var(bp, 'MusicNow', 'obj', unreal.SoundBase)
    ensure_var(bp, 'MusicNext', 'obj', unreal.SoundBase)
    ensure_float(bp, 'MusicNextFade')
    def b_pending(g, en):
        pass                                       # 몸통은 SetMusic 을 만든 뒤에 (아래)
    fn_build(bp, 'MusicPending', b_pending)
    def b_set(g, en):
        # 같은 곡이 이미 나오면 그대로 / 아니면 지금 곡 Fade Out ▷ 새 곡 Create Sound 2D ▷ Fade In (둘 다 Sin = 같은 힘 크로스페이드)
        snd = pin(en, 'Sound', True)
        prev, pp = clear_timer(g, en, 'then', 260, 0)
        eq = obj_equal(g, snd, G(g, 'MusicNow', 300, 320), 520, 320)
        br = branch(g, prev, pp, eq, 760, 0)
        vb1, ok1, no1 = valid_branch(g, br, 'then', G(g, 'MusicAudio', 860, -300), 1080, -240)
        s_now = SET(g, br, 'else', 'MusicNow', 1500, 0, val=snd)
        link(vb1, no1, s_now, 'execute')
        fo, vb2, no2 = comp_call(g, s_now, 'then', 'FadeOut', 'MusicAudio', 1800, 0, FadeOutDuration=pin(en, 'Fade', True),
                                 FadeVolumeLevel='0.0', FadeCurve='Sin')
        vb3, ok3, no3 = valid_branch(g, fo, 'then', snd, 2800, 0)
        link(vb2, no2, exec_pin(vb3), None)
        cr = node(g, find_tid(g, 'CreateSound2D', 'Audio|CreateSound2D'), 3200, 0)
        link(vb3, ok3, cr, 'execute'); link(snd, None, cr, 'Sound')
        s_au = SET(g, cr, 'then', 'MusicAudio', 3600, 0, val=opin(cr, 'ReturnValue'))
        fi = acall(g, 'FadeIn', 4000, 0)
        link(s_au, 'then', fi, 'execute'); link(G(g, 'MusicAudio', 3800, 240), None, fi, 'self')
        link(en, 'Fade', fi, 'FadeInDuration'); setv(fi, 'FadeVolumeLevel', '1.0'); setv(fi, 'FadeCurve', 'Sin')
    fn_build(bp, 'SetMusic', b_set, [('Sound', 'obj', unreal.SoundBase.static_class()), ('Fade', 'float')])
    def b_stop(g, en):
        prev, pp = clear_timer(g, en, 'then', 260, 0)
        s = SET(g, prev, pp, 'MusicNow', 600, 0)          # 빈 값 (None)
        comp_call(g, s, 'then', 'FadeOut', 'MusicAudio', 900, 0, FadeOutDuration=pin(en, 'Fade', True), FadeVolumeLevel='0.0',
                  FadeCurve='Sin')
    fn_build(bp, 'StopMusic', b_stop, [('Fade', 'float')])
    def b_vol(g, en):
        comp_call(g, en, 'then', 'AdjustVolume', 'MusicAudio', 260, 0, AdjustVolumeDuration=pin(en, 'Time', True),
                  AdjustVolumeLevel=pin(en, 'Level', True))
    fn_build(bp, 'MusicVolume', b_vol, [('Level', 'float'), ('Time', 'float')])
    def b_later(g, en):
        s1 = SET(g, en, 'then', 'MusicNext', 260, 0, val=pin(en, 'Sound', True))
        s2 = SET(g, s1, 'then', 'MusicNextFade', 560, 0, val=pin(en, 'Fade', True))
        tm = node(g, find_tid(g, 'SetTimerbyFunctionName', 'Utilities|Time|SetTimerbyFunctionName'), 900, 0)
        link(s2, 'then', tm, 'execute'); setv(tm, 'FunctionName', 'MusicPending'); link(en, 'Delay', tm, 'Time')
        setv(tm, 'bLooping', 'false')
    fn_build(bp, 'MusicLater', b_later, [('Sound', 'obj', unreal.SoundBase.static_class()), ('Delay', 'float'), ('Fade', 'float')])
    BT.compile_blueprint(bp)
    def b_pending2(g, en):
        c = call_node(g, bp, 'SetMusic', 300, 0)
        link(en, 'then', c, 'execute')
        link(G(g, 'MusicNext', 60, 220), None, c, 'Sound'); link(G(g, 'MusicNextFade', 60, 320), None, c, 'Fade')
    fn_build(bp, 'MusicPending', b_pending2)
    BT.compile_blueprint(bp)
def own_music(bp, name, fn, x=300, **args):
    # 함수 몸통: 입력 ▷ (이 BP 의) fn(args) — args: Sound=트랙 이름, 나머지는 글자 값
    def b(g, en):
        c = call_node(g, bp, fn, x, 0)
        link(en, 'then', c, 'execute')
        for k, v in args.items():
            if k == 'Sound':
                set_obj(c, 'Sound', ms_path(v))
            else:
                setv(c, k, v)
    fn_build(bp, name, b)
def other_music(bp, name, cls_path, cls_tag, steps):
    # 함수 몸통: 입력 ▷ Get Actor Of Class (매니저) ▷ Is Valid ▷ fn1(args) ▷ fn2(args) …
    def b(g, en):
        ga = node(g, find_tid(g, 'GetActorOfClass', 'Actor|GetActorOfClass'), 260, 0)
        set_cls(ga, 'ActorClass', cls_path)
        link(en, 'then', ga, 'execute')
        vb, ok, no = valid_branch(g, ga, 'then', opin(ga, 'ReturnValue'), 580, 0)
        prev, pp, x = vb, ok, 900
        for fn, args in steps:
            c = other_call(g, cls_tag, fn, x, 0)
            link(prev, pp, c, 'execute'); link(ga, 'ReturnValue', c, 'self')
            for k, v in args.items():
                if k == 'Sound':
                    set_obj(c, 'Sound', ms_path(v))
                else:
                    setv(c, k, v)
            prev, pp, x = c, 'then', x + 380
    fn_build(bp, name, b)

# ---------------- BP_GameManager ----------------
def step_gm():
    path = JB + 'BP_GameManager'
    bp = unreal.load_asset(path)
    build_music_core(bp)
    ensure_var(bp, 'RunBOn', 'bool')
    ensure_var(bp, 'BeltAudio', 'obj', unreal.AudioComponent)
    def b_belton(g, en):
        # 벨트 소리가 아직 없으면 (BeltAudio 가 Is Not Valid): Create Sound 2D (OBS_Conveyor_loop, 크기 BELT_VOL) ▷ Set BeltAudio ▷ Fade In 1초
        ba = G(g, 'BeltAudio', 200, 260)
        vb, ok, no = valid_branch(g, en, 'then', ba, 260, 0)
        cr = node(g, find_tid(g, 'CreateSound2D', 'Audio|CreateSound2D'), 1100, 0)
        link(vb, no, cr, 'execute')
        set_obj(cr, 'Sound', BELT); setv(cr, 'VolumeMultiplier', BELT_VOL)
        s = SET(g, cr, 'then', 'BeltAudio', 1450, 0, val=opin(cr, 'ReturnValue'))
        fi = acall(g, 'FadeIn', 1800, 0)
        link(s, 'then', fi, 'execute'); link(G(g, 'BeltAudio', 1600, 260), None, fi, 'self'); setv(fi, 'FadeInDuration', '1.0')
    fn_build(bp, 'BeltOn', b_belton)
    def b_beltoff(g, en):
        comp_call(g, en, 'then', 'FadeOut', 'BeltAudio', 260, 0, FadeOutDuration='1.5', FadeVolumeLevel='0.0')
    fn_build(bp, 'BeltOff', b_beltoff)
    BT.compile_blueprint(bp)
    own_music(bp, 'Snd_BgmBegin', 'SetMusic', Sound=READY, Fade='2.0')
    def b_run(g, en):
        s = SET(g, en, 'then', 'RunBOn', 260, 0, lit='false')
        c = call_node(g, bp, 'SetMusic', 560, 0); link(s, 'then', c, 'execute')
        set_obj(c, 'Sound', ms_path(RUN_A)); setv(c, 'Fade', '1.5')
        bo = call_node(g, bp, 'BeltOn', 900, 0); link(c, 'then', bo, 'execute')
    fn_build(bp, 'Snd_BgmRun', b_run)
    def b_runb(g, en):
        # 메인 · 달리는 중 · 아직 B 아님 ▷ PlayerRef 있음 ▷ X > RUNB_X ▷ RunBOn ▷ SetMusic(달리기 B, 3초 크로스페이드)
        cond = AND(g, [G(g, 'IsMainStage', 0, 200), G(g, 'RunStarted', 0, 300), NOT(g, 'RunBOn', 0, 400)], 300, 300)
        br = branch(g, en, 'then', cond, 600, 0)
        pr = G(g, 'PlayerRef', 700, 260)
        vb, ok, no = valid_branch(g, br, 'then', pr, 900, 0)
        loc = node(g, find_tid(g, 'GetActorLocation', 'GetActorLocation', ctx=pr), 1100, 300)
        link(pr, None, loc, 'self')
        bv = node(g, find_tid(g, 'BreakVector', 'BreakVector'), 1350, 300)
        link(loc, 'ReturnValue', bv, str(pins(bv, IN)[0].get_pin_name()))
        gt = op(g, 'Greater(>)', opin(bv, 'X'), None, 1600, 300, str(RUNB_X))
        br2 = branch(g, vb, ok, gt, 1800, 0)
        s = SET(g, br2, 'then', 'RunBOn', 2100, 0, lit='true')
        c = call_node(g, bp, 'SetMusic', 2400, 0); link(s, 'then', c, 'execute')
        set_obj(c, 'Sound', ms_path(RUN_B)); setv(c, 'Fade', '3.0')
    fn_build(bp, 'Snd_BgmRunB', b_runb)
    def b_stop(g, en):
        c = call_node(g, bp, 'StopMusic', 300, 0); link(en, 'then', c, 'execute'); setv(c, 'Fade', '1.0')
        bo = call_node(g, bp, 'BeltOff', 600, 0); link(c, 'then', bo, 'execute')
    fn_build(bp, 'Snd_BgmStop', b_stop)
    BT.compile_blueprint(bp)
    eg = BT.get_graph(bp, 'EventGraph')
    bp_ev = event(eg, 'Event BeginPlay')
    sb = [q.get_owning_node() for q in pin(bp_ev, 'then', True).list_connected_pins()]
    if not sb or not is_call(sb[0], 'Snd_Begin'):
        raise RuntimeError('BeginPlay is not followed by Snd_Begin: %s' % [str(n.get_node_title()) for n in sb])
    hook_after(bp, eg, sb[0], 'then', 'Snd_BgmBegin')
    hook_after(bp, eg, event(eg, 'StartRun'), 'then', 'Snd_BgmRun')
    us = BT.add_function_graph(bp, 'UpdateStageSpeed')
    hook_after(bp, us, entry(us), 'then', 'Snd_BgmRunB')
    go = one(calls(eg, 'Snd_GameOver'), 'Snd_GameOver call')
    hook_after(bp, eg, go, 'then', 'Snd_BgmStop')
    finish(bp, path)

# ---------------- BP_Player ----------------
def step_player():
    path = JB + 'BP_Player'
    bp = unreal.load_asset(path)
    other_music(bp, 'Snd_BgmEnd', GM_CLS, 'BPGameManager', [('StopMusic', {'Fade': '2.5'}), ('BeltOff', {})])
    other_music(bp, 'Snd_BgmTutEnd', GM_CLS, 'BPGameManager', [('StopMusic', {'Fade': '3.0'}), ('BeltOff', {}),
                                                                ('MusicLater', {'Sound': HOME, 'Delay': '7.5', 'Fade': '3.0'})])
    BT.compile_blueprint(bp)
    eg = BT.get_graph(bp, 'EventGraph')
    hook_after(bp, eg, event(eg, 'MainStageEnd'), 'then', 'Snd_BgmEnd')
    hook_after(bp, eg, event(eg, 'TutorialEnd'), 'then', 'Snd_BgmTutEnd')
    finish(bp, path)

# ---------------- BP_BossArena ----------------
def step_boss():
    path = JB + 'BP_BossArena'
    bp = unreal.load_asset(path)
    other_music(bp, 'Snd_BgmIntro', GM_CLS, 'BPGameManager', [('MusicLater', {'Sound': BOSS1, 'Delay': '4.6', 'Fade': '1.0'})])
    other_music(bp, 'Snd_BgmFight', GM_CLS, 'BPGameManager', [('SetMusic', {'Sound': BOSS1, 'Fade': '0.5'})])
    other_music(bp, 'Snd_BgmPhase2', GM_CLS, 'BPGameManager', [('SetMusic', {'Sound': BOSS2, 'Fade': '2.0'})])
    other_music(bp, 'Snd_BgmStop', GM_CLS, 'BPGameManager', [('StopMusic', {'Fade': '1.5'})])
    other_music(bp, 'Snd_BgmResult', GM_CLS, 'BPGameManager', [('MusicLater', {'Sound': HOME, 'Delay': '3.5', 'Fade': '3.0'})])
    BT.compile_blueprint(bp)
    eg = BT.get_graph(bp, 'EventGraph')
    # 드론 등장 징글 (JINGLE_BossAppear, 소리 5.05초) 이 끝날 때 보스 1 (노션: 보스 등장 = "보스전 BGM 시작 직전 1회")
    hook_after(bp, eg, one(calls(eg, 'Snd_DroneIn'), 'Snd_DroneIn call'), 'then', 'Snd_BgmIntro')
    # 싸움 시작: StartIntro 의 ShowBossHP 앞 (체력바 + "제거 모드, 실행.") — 이미 보스 1 이면 그대로 (등장 연출을 건너뛴 경우 대비)
    hook_before(bp, eg, one(calls(eg, 'ShowBossHP'), 'ShowBossHP call'), 'Snd_BgmFight')
    # 페이즈 2: StunEnd 에서 체력 절반 갈래의 Delay ▷ Snd_Reboot ("재부팅 완료. 제거모드 재개.") 사이
    rb = one(calls(eg, 'Snd_Reboot'), 'Snd_Reboot call')
    dl = [q.get_owning_node() for q in exec_pin(rb).list_connected_pins() if T(q.get_owning_node()) == 'delay']
    if calls(eg, 'Snd_BgmPhase2'):
        L('  hook Snd_BgmPhase2 - already in EventGraph')
    else:
        d = one(dl, 'Delay before Snd_Reboot')
        hook_between(bp, eg, d, 'then', rb, 'Snd_BgmPhase2')
    hook_after(bp, eg, one(calls(eg, 'Snd_DroneOff'), 'Snd_DroneOff call'), 'then', 'Snd_BgmStop')
    hook_after(bp, eg, one(calls(eg, 'Snd_Clear'), 'Snd_Clear call'), 'then', 'Snd_BgmResult')
    finish(bp, path)

# ---------------- BP_HomeManager + 위젯 ----------------
def step_home():
    path = MGR_PATH
    bp = unreal.load_asset(path)
    build_music_core(bp)
    own_music(bp, 'Snd_BgmDone', 'StopMusic', Fade='1.2')
    own_music(bp, 'Snd_BgmRest', 'MusicVolume', Level='0.45', Time='0.6')
    own_music(bp, 'Snd_BgmBack', 'MusicVolume', Level='1.0', Time='1.0')
    own_music(bp, 'Snd_BgmPause', 'MusicVolume', Level='0.35', Time='0.4')
    own_music(bp, 'Snd_BgmResult', 'SetMusic', Sound=HOME, Fade='3.0')
    BT.compile_blueprint(bp)
    g = BT.add_function_graph(bp, 'BeginSwitch')
    hook_after(bp, g, one(calls(g, 'Snd_TrainDone'), 'Snd_TrainDone call'), 'then', 'Snd_BgmDone')
    hook_after(bp, g, one(calls(g, 'Snd_ExDone'), 'Snd_ExDone call'), 'then', 'Snd_BgmRest')
    g = BT.add_function_graph(bp, 'NextExercise')
    hook_after(bp, g, entry(g), 'then', 'Snd_BgmBack')
    for fname, fn in [('PauseTrain', 'Snd_BgmPause'), ('ResumeTrain', 'Snd_BgmBack')]:
        g = BT.add_function_graph(bp, fname)
        sp_ = one([n for n in BT.find_nodes(g, '') if T(n) == 'settrainpaused'], 'Set TrainPaused in ' + fname)
        hook_after(bp, g, sp_, 'then', fn)
    eg = BT.get_graph(bp, 'EventGraph')
    hook_after(bp, eg, one(calls(eg, 'Snd_NewSkin'), 'Snd_NewSkin call'), 'then', 'Snd_BgmResult')
    finish(bp, path)
    for w, track, fade in [('WBP_Home', HOME, '1.5'), ('WBP_TrainingSetup', READY, '1.2'), ('WBP_Locker', LOCKER, '1.0'),
                           ('WBP_TrainingHUD', WORKOUT, '1.5')]:
        wpath = UIP + '/' + w
        wb = unreal.load_asset(wpath)
        other_music(wb, 'Snd_Bgm', MGR_CLS, 'BPHomeManager', [('SetMusic', {'Sound': track, 'Fade': fade})])
        BT.compile_blueprint(wb)
        eg = BT.get_graph(wb, 'EventGraph')
        hook_after(wb, eg, event(eg, 'Event Construct'), 'then', 'Snd_Bgm')
        finish(wb, wpath)

# ---------------- check ----------------
def step_check():
    out = {}
    for name in LOOPS:
        ms = unreal.load_asset(DST + '/MS_' + name)
        w = unreal.load_asset(DST + '/' + name)
        info = {'ms': ms is not None, 'wave': w is not None}
        if ms is not None:
            info['class'] = str(ms.get_editor_property('sound_class_object'))
            info['virt'] = str(ms.get_editor_property('virtualization_mode'))
            info['ms_dur'] = float(ms.get_editor_property('duration'))
        if w is not None:
            info['wave_dur'] = float(w.get_editor_property('duration'))
            info['wave_class'] = str(w.get_editor_property('sound_class_object'))
            info['comp'] = str(w.get_sound_asset_compression_type())
        out[name] = info
        L('  check', name, json.dumps(info, ensure_ascii=False)[:600])
    hooks = {}
    for path, graphs in [(JB + 'BP_GameManager', ['EventGraph', 'UpdateStageSpeed']), (JB + 'BP_Player', ['EventGraph']),
                         (JB + 'BP_BossArena', ['EventGraph']),
                         (MGR_PATH, ['EventGraph', 'BeginSwitch', 'NextExercise', 'PauseTrain', 'ResumeTrain']),
                         (UIP + '/WBP_Home', ['EventGraph']), (UIP + '/WBP_TrainingSetup', ['EventGraph']),
                         (UIP + '/WBP_Locker', ['EventGraph']), (UIP + '/WBP_TrainingHUD', ['EventGraph'])]:
        b = unreal.load_asset(path)
        found = []
        for gn in graphs:
            g = BT.get_graph(b, gn) if gn == 'EventGraph' else BT.add_function_graph(b, gn)
            for n in BT.find_nodes(g, ''):
                t = str(n.get_node_title()).split('\n')[0]
                if isinstance(n, unreal.K2Node_CallFunction) and t.replace(' ', '').startswith('Snd_Bgm'):
                    prev = [str(q.get_owning_node().get_node_title()).split('\n')[0] for p in pins(n, IN) if is_exec(p) for q in p.list_connected_pins()]
                    nxt = [str(q.get_owning_node().get_node_title()).split('\n')[0] for p in pins(n, OUT) if is_exec(p) for q in p.list_connected_pins()]
                    found.append('%s: %s <- %s -> %s' % (gn, t, prev, nxt))
        hooks[path.split('/')[-1]] = {'status': str(b.get_editor_property('status')), 'hooks': found}
        L('  hooks', path.split('/')[-1], b.get_editor_property('status'), len(found))
    out['hooks'] = hooks
    RES['check'] = out

try:
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    RES['world'] = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    for s in P['steps']:
        L('step', s, 'in', RES['world'])
        {'import': step_import, 'gm': step_gm, 'player': step_player, 'boss': step_boss, 'home': step_home,
         'check': step_check}[s]()
    RES['dirty_maps'] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]
    RES['dirty_content'] = [p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    L('DONE dirty maps', RES['dirty_maps'], 'content', RES['dirty_content'])
except Exception:
    RES['error'] = traceback.format_exc()
    L('ERR', traceback.format_exc().replace('\n', ' / '))
os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
open(OUTJ, 'w', encoding='utf-8').write(json.dumps(RES, ensure_ascii=False, indent=1, default=str))
