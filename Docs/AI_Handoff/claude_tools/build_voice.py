# build_voice.py - 버니 · 경비 드론 목소리 (2026-11-30, HANDOFF 23)
#  The VOICE folder of the sound member (Notion 「보이스 대사 리스트 (버니·경비 드론)」, 55 WAVs) -> UE assets + where they play.
#  Source WAVs: Saved/SoundSource/VOICE/<BUNNY|DRONE>/*.wav (not in git). Made from the VOICE folder by voice_prep.py
#  (ASCII names, bunny lead silence cut to 0.02 s).
#  Every step can run again: assets are re-imported in place, the Vo* functions are rebuilt, the subtitle texts are set again
#  and each voice call is inserted once (when a Voice* call is already right after a line, only its sound is set again).
#  steps (P['steps'], default all):
#   'check'   read only: finds every node the other steps change and logs it (run this first after the graphs changed)
#   'import'  55 WAVs -> /Game/_Jelly/Sound/VOICE/<BUNNY|DRONE>/<name> (SoundWave, Sound Class SC_Voice, volume 1.4),
#             SM_VoiceDuck (the other sounds lower while a voice plays: passive sound mix of SC_Voice)
#   'gm'      BP_GameManager: VoiceBunny(Voice) / VoiceDrone(Voice) (one voice at a time per speaker: the new one cuts the
#             old one), VoiceCount(N, Total) (하나 .. 열 again and again, the last rep = 마지막), Vo_Lost (CO_06, at most every
#             12 s); BeginTutorial: S4_06 + subtitle, the wait before the warm-up 1.5 -> 3.2 s
#   'player'  BP_Player: warm-up start (EN_01 main / S3_01 tutorial, then the old instruction line), 3rd turn in the tutorial
#             (S3_02), wound up (EN_02 main / S4_01 tutorial), main run start (+2.6 s M1_01), card fail (M1_02), jump-squat
#             success (RX_JUMP), 3 cards in a row (M1_03), obstacle (M1_02), boss hit (RX_HIT), tutorial clear (RX_YAY),
#             squat zone count, squat / oblique practice start (CO_01), body lost (CO_06)
#   'boss'    BP_BossArena: drone 01 .. 09 and bunny BS_01 .. 05, RX_HIT / RX_HOLD / RX_YAY, the subtitle texts = the lines
#   'home'    BP_HomeManager: rep count, squat cue (CO_05), shallow squat / lunge (CO_03), body lost (CO_06), exercise done
#             (CO_08, 1 s after 마지막), training done (CO_09)
#  Not in Play:
#   py P={}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_voice.py',encoding='utf-8').read())
#   py P={'steps':['check']}; exec(...)        one step
#  Log 'CLAUDE| VO'
import unreal, traceback, os, re
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
def L(*a):
    unreal.log('CLAUDE| VO ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['import', 'gm', 'player', 'boss', 'home'])
AT = unreal.AssetToolsHelpers.get_asset_tools()
LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
SRC = ROOT + 'Saved/SoundSource/VOICE/'
VO = '/Game/_Jelly/Sound/VOICE'
SC_VOICE = '/Game/_Jelly/Sound/SC_Voice'
JB = '/Game/_Jelly/Blueprints/'
GM_PATH = JB + 'BP_GameManager'
PL_PATH = JB + 'BP_Player'
AR_PATH = JB + 'BP_BossArena'
SOUNDBASE = unreal.SoundBase.static_class()
# 11/30 Play recording: the voices were 6 - 14 dB under the other sounds in busy moments (wind loop, boss jingles, hits)
#  -> voice files 1.4 x, and SM_VoiceDuck while a voice plays: effects (SC_SFX itself, not its child SC_Voice) 0.6,
#     ambience / music (SC_BGM and its child SC_AMB) 0.5
VOICE_VOL = 1.4
DUCK = '/Game/_Jelly/Sound/SM_VoiceDuck'
DUCK_ADJ = [('SC_SFX', 0.6, False), ('SC_BGM', 0.5, True)]
def vp(name):
    who = 'DRONE' if name.startswith('VO_DRONE') else 'BUNNY'
    return '%s/%s/%s.%s' % (VO, who, name, name)

# the lines as recorded (Notion list; '…' written '...' like the other subtitles, Notion typos 버텨다 / 모가 fixed)
LINE = {
    'VO_BUNNY_S3_01': '등에 태엽 있지? 너가 감아줄래? 부탁할게!',
    'VO_BUNNY_S3_02': '귀가 움직여... 팔도! 조금만 더, 조금만...',
    'VO_BUNNY_S4_01': '고마워. 네가 아니었으면 난 지금쯤...',
    'VO_BUNNY_S4_06': '정말?! ...좋아, 해 보자!',
    'VO_BUNNY_CO_01': '이 운동은 처음이구나! 한번 연습해 볼까?',
    'VO_BUNNY_CO_06': '어? 네가 잘 안 보여! 화면 가운데로 와 줄래?',
    'VO_BUNNY_CO_09': '오늘 훈련 끝! 태엽이 빵빵하게 감겨서 힘이 넘쳐!',
    'VO_BUNNY_EN_01': '어라, 몸이 느려져... 미안, 한 번만 더 감아 줄래?',
    'VO_BUNNY_EN_02': '힘이 나! 다시 달려 보자!',
    'VO_BUNNY_M1_01': '괜찮아, 할 수 있어!',
    'VO_BUNNY_M1_02': '으앗! ...괜찮아, 계속 가자!',
    'VO_BUNNY_M1_03': '좋아, 그대로야!',
    'VO_BUNNY_BS_01': '너, 너무 커...! 그래도 여기서 멈출 수 없어!',
    'VO_BUNNY_BS_02': '휴~ 버텼다!',
    'VO_BUNNY_BS_03': '얍!',
    'VO_BUNNY_BS_04': '또 일어났어?! 좋아, 끝까지 간다!',
    'VO_BUNNY_BS_05': '이겼다...! 우리가 해낸 거야!',
    'VO_BUNNY_RX_HIT': '으앗!',
    'VO_BUNNY_RX_JUMP': '읏차!',
    'VO_DRONE_01': '침입자 감지. 불량품 확인.',
    'VO_DRONE_02': '제거 모드, 실행.',
    'VO_DRONE_03': '바람 모드 가동.',
    'VO_DRONE_04': '출력 상승.',
    'VO_DRONE_05': '대상... 여전히 감지됨.',
    'VO_DRONE_06': '시스템 손상. 출력 저하.',
    'VO_DRONE_07': '오류... 오류... 기능 정지.',
    'VO_DRONE_08': '재부팅 완료. 제거모드 재개.',
    'VO_DRONE_09': '시스템... 종료...',
}
# length of each game copy (s), for subtitle times and waits
LEN = {'VO_BUNNY_BS_01': 4.75, 'VO_BUNNY_BS_02': 2.34, 'VO_BUNNY_BS_03': 0.89, 'VO_BUNNY_BS_04': 3.41, 'VO_BUNNY_BS_05': 2.73,
       'VO_BUNNY_CO_01': 3.68, 'VO_BUNNY_CO_05': 3.05, 'VO_BUNNY_CO_06': 3.94, 'VO_BUNNY_CO_08': 3.05, 'VO_BUNNY_CO_09': 4.55,
       'VO_BUNNY_EN_01': 5.22, 'VO_BUNNY_EN_02': 2.31, 'VO_BUNNY_M1_01': 2.19, 'VO_BUNNY_M1_02': 2.96, 'VO_BUNNY_M1_03': 1.85,
       'VO_BUNNY_RX_HIT': 0.75, 'VO_BUNNY_RX_JUMP': 1.14, 'VO_BUNNY_S3_01': 4.21, 'VO_BUNNY_S3_02': 4.95, 'VO_BUNNY_S4_01': 4.06,
       'VO_BUNNY_S4_06': 3.09, 'VO_DRONE_01': 3.45, 'VO_DRONE_02': 2.48, 'VO_DRONE_03': 2.13, 'VO_DRONE_04': 1.79,
       'VO_DRONE_05': 3.11, 'VO_DRONE_06': 3.37, 'VO_DRONE_07': 3.98, 'VO_DRONE_08': 3.6, 'VO_DRONE_09': 2.56}
def sub_t(v):
    return LEN[v] + 0.6                      # subtitle time = the voice + 0.6 s
COUNT = ['VO_BUNNY_CO_07_%02d' % i for i in range(1, 11)]
S3_02_TURN = 3                               # tutorial warm-up: the turn of the key that says S3_02

# ---------------- import ----------------
def step_import():
    tasks = []
    for who in ['BUNNY', 'DRONE']:
        for f in sorted(os.listdir(SRC + who)):
            if not f.lower().endswith('.wav'):
                continue
            t = unreal.AssetImportTask()
            t.set_editor_property('filename', SRC + who + '/' + f)
            t.set_editor_property('destination_path', VO + '/' + who)
            t.set_editor_property('destination_name', f[:-4])
            t.set_editor_property('automated', True)
            t.set_editor_property('replace_existing', True)
            t.set_editor_property('save', False)
            tasks.append(t)
    AT.import_asset_tasks(tasks)
    sc = unreal.load_asset(SC_VOICE)
    if sc is None:
        raise RuntimeError('no ' + SC_VOICE + ' (run build_sound.py import first)')
    n = 0
    for t in tasks:
        name = t.get_editor_property('destination_name')
        w = unreal.load_asset(vp(name).split('.')[0])
        if not isinstance(w, unreal.SoundWave):
            raise RuntimeError('not a SoundWave: ' + name)
        w.set_editor_property('sound_class_object', sc)
        w.set_editor_property('looping', False)
        w.set_editor_property('volume', VOICE_VOL)
        n += 1
    # ducking: while a voice plays (SC_Voice), SM_VoiceDuck lowers the other sounds (passive sound mix of the voice class)
    mix = EAL.load_asset(DUCK) if EAL.does_asset_exist(DUCK) else AT.create_asset('SM_VoiceDuck', '/Game/_Jelly/Sound', unreal.SoundMix, unreal.SoundMixFactory())
    effs = []
    for cname, vol, kids in DUCK_ADJ:
        a = unreal.SoundClassAdjuster()
        a.set_editor_property('sound_class_object', unreal.load_asset('/Game/_Jelly/Sound/' + cname))
        a.set_editor_property('volume_adjuster', vol); a.set_editor_property('pitch_adjuster', 1.0)
        a.set_editor_property('apply_to_children', kids)
        effs.append(a)
    mix.set_editor_property('sound_class_effects', effs)
    mix.set_editor_property('fade_in_time', 0.15); mix.set_editor_property('fade_out_time', 0.6)
    pm = unreal.PassiveSoundMixModifier()
    pm.set_editor_property('sound_mix', mix)
    pm.set_editor_property('min_volume_threshold', 0.0); pm.set_editor_property('max_volume_threshold', 10.0)
    sc.set_editor_property('passive_sound_mix_modifiers', [pm])
    EAL.save_asset(DUCK, only_if_is_dirty=False); EAL.save_asset(SC_VOICE, only_if_is_dirty=False)
    EAL.save_directory(VO, only_if_is_dirty=False, recursive=True)
    L('voices', n, 'volume', VOICE_VOL, 'saved', VO, '; duck', DUCK_ADJ)

# ---------------- graph helpers ----------------
def T(n):
    return re.sub(r'[\s_]', '', str(n.get_node_title()).split('\n')[0]).lower()
def event(g, title):
    want = title.replace(' ', '').lower()
    for n in BT.find_nodes(g, ''):
        if isinstance(n, (unreal.K2Node_Event, unreal.K2Node_CustomEvent, unreal.K2Node_ComponentBoundEvent)) and T(n) == want:
            return n
    raise RuntimeError('event %s not in %s' % (title, g.get_name()))
def owned(g, ev_title):
    ev = event(g, ev_title)
    return [ev] + owned_nodes(ev)
def by_title(nodes, t, n_expect=1, where=''):
    r = [n for n in nodes if T(n) == t]
    if n_expect is not None and len(r) != n_expect:
        raise RuntimeError('%s: %d nodes %s (want %d)' % (where, len(r), t, n_expect))
    return r
LINE_T = ('say', 'talk', 'showline')
def line_val(n):
    try:
        return str(pin(n, 'Line').get_pin_value())
    except RuntimeError:
        return ''
def lines_in(nodes, texts):
    return [n for n in nodes if T(n) in LINE_T and any(t in line_val(n) for t in texts)]
def one_line(nodes, texts, where):
    r = lines_in(nodes, texts)
    if len(r) != 1:
        raise RuntimeError('%s: %d line nodes for %s' % (where, len(r), texts))
    return r[0]
def set_obj(n, pname, path):
    unreal.load_object(None, path)
    p = pin(n, pname)
    p.set_pin_value(path)
    if path.split('.')[-1] not in str(p.get_pin_value()):
        raise RuntimeError('object pin %s empty (%s)' % (pname, p.get_pin_value()))
def set_line(n, text, dur=None):
    p = pin(n, 'Line')
    for q in list(p.list_connected_pins()):
        p.break_single_pin_link(q)
    p.set_pin_value(text)
    if text not in str(p.get_pin_value()):
        raise RuntimeError('line not set on %s: %s' % (n.get_name(), p.get_pin_value()))
    if dur is not None:
        setv(n, 'Duration', '%.2f' % dur)
def ext_call(g, cls_tag, fn, x, y):
    # a function / event of another blueprint (type id 'Class|BPGameManager|VoiceBunny'; a '_' in the name is dropped)
    k = fn.replace('_', '')
    n = BT.create_node(g, 'Class|%s|%s' % (cls_tag, k), IP(x, y))
    if n is None:
        n = node(g, find_tid(g, k, 'Class|' + cls_tag), x, y)
    return n
def own_call(g, bp, fn, x, y):
    k = fn.replace('_', '')
    try:
        t = find_tid(g, k, 'CallFunction|' + k)
    except RuntimeError:
        refresh_types(bp)
        _tid.clear()
        t = find_tid(g, k, 'CallFunction|' + k)
    return node(g, t, x, y)
def is_call(n, fn):
    return n is not None and isinstance(n, unreal.K2Node_CallFunction) and T(n) == fn.replace('_', '').lower()
def hook_after(bp, g, n, pname, fn):
    # n.pname ▷ <fn> (a function of this blueprint) ▷ what n.pname ran before; once
    p = pin(n, pname, True)
    nxt = list(p.list_connected_pins())
    if any(is_call(q.get_owning_node(), fn) for q in nxt):
        L('  hook', fn, 'after', n.get_name(), '- there'); return
    x, y = node_xy(n)
    c = own_call(g, bp, fn, x + 40, y - 260)
    for q in nxt:
        p.break_single_pin_link(q)
    link(p, None, c, 'execute')
    for q in nxt:
        link(c, 'then', q, None)
    L('  hook', fn, 'after', n.get_name(), T(n))
def hook_before(bp, g, n, fn):
    pi = pin(n, 'execute')
    prev = list(pi.list_connected_pins())
    if any(is_call(q.get_owning_node(), fn) for q in prev):
        L('  hook', fn, 'before', n.get_name(), '- there'); return
    if not prev:
        raise RuntimeError('nothing runs ' + n.get_name())
    x, y = node_xy(n)
    c = own_call(g, bp, fn, x - 40, y - 260)
    for q in prev:
        q.break_single_pin_link(pi)
        link(q, None, c, 'execute')
    link(c, 'then', pi, None)
    L('  hook', fn, 'before', n.get_name(), T(n))
def pure(n):
    return not has_exec(n)
def unhook_line(g, talk):
    # take out a 'Branch ▷ Talk ▷ (voice chain)' that an earlier run put between two nodes, and join them again
    br = [q.get_owning_node() for q in pin(talk, 'execute').list_connected_pins()]
    if len(br) != 1 or T(br[0]) != 'branch':
        raise RuntimeError('unhook: %s is not after a Branch' % talk.get_name())
    br = br[0]
    prev = list(pin(br, 'execute').list_connected_pins())
    nxt = list(pin(br, 'else', True).list_connected_pins())
    # only the voice chain right after the Talk (v2 took every Is Valid within 4 steps and so also deleted the
    # 'Is Valid (HPWidget)' after it, which broke PunchHit - fix_punchhit puts it back, 11/30)
    ga = [q.get_owning_node() for q in pin(talk, 'then', True).list_connected_pins()]
    vb = [q.get_owning_node() for q in pin(ga[0], 'then', True).list_connected_pins()] if len(ga) == 1 and T(ga[0]) == 'getactorofclass' else []
    vc = [q.get_owning_node() for q in pin(vb[0], 'Is Valid', True).list_connected_pins()] if len(vb) == 1 and T(vb[0]) == 'isvalid' else []
    if len(vc) != 1 or not T(vc[0]).startswith('voice'):
        raise RuntimeError('unhook: no voice chain after ' + talk.get_name())
    kill = [br, talk, ga[0], vb[0], vc[0]]
    gone = set(k.get_path_name() for k in kill)
    feeders = []
    for k in list(kill):
        for p in pins(k, IN):
            for q in p.list_connected_pins():
                o = q.get_owning_node()
                if pure(o) and o.get_path_name() not in gone:
                    feeders.append(o); gone.add(o.get_path_name())
    i = 0
    while i < len(feeders):                       # pure nodes that only feed nodes going away
        o = feeders[i]; i += 1
        for p in pins(o, IN):
            for q in p.list_connected_pins():
                m = q.get_owning_node()
                if pure(m) and m.get_path_name() not in gone:
                    feeders.append(m); gone.add(m.get_path_name())
    keep = []
    for o in feeders:
        users = [q.get_owning_node().get_path_name() for p in pins(o, OUT) for q in p.list_connected_pins()]
        if all(u in gone for u in users):
            kill.append(o)
        else:
            keep.append(o.get_name())
    for q in prev:
        for t_ in nxt:
            link(q, None, t_, None)
    for k in kill:
        BT.delete_node(k)
    L('  unhooked', talk.get_name(), 'deleted', len(kill), 'kept', keep)
def fix_punchhit(g):
    # PunchHit: Set DroneHP ▷ Is Valid (HPWidget) ─valid▷ SetHP ▷ Set HitT …  └not valid▷ Set HitT
    # (put back when an earlier run of this script deleted the Is Valid; nothing to do when Set DroneHP still goes on)
    s = by_title(owned(g, 'PunchHit'), 'setdronehp', 1, 'PunchHit')[0]
    if pin(s, 'then', True).list_connected_pins():
        return
    alln = list(BT.find_nodes(g, ''))
    sethp = [n for n in alln if T(n) == 'sethp' and not pin(n, 'execute').list_connected_pins()]
    if len(sethp) != 1:
        raise RuntimeError('fix_punchhit: %d loose SetHP' % len(sethp))
    hitt = [q.get_owning_node() for q in pin(sethp[0], 'then', True).list_connected_pins()]
    if len(hitt) != 1 or T(hitt[0]) != 'sethitt':
        raise RuntimeError('fix_punchhit: SetHP goes to %s' % [T(h) for h in hitt])
    x, y = node_xy(s)
    vb, ok, no = valid_branch(g, pin(s, 'then', True), None, G(g, 'HPWidget', x + 200, y + 260), x + 320, y)
    link(vb, ok, sethp[0], 'execute'); link(vb, no, hitt[0], 'execute')
    L('  PunchHit: Is Valid (HPWidget) put back after', s.get_name())
def exec_outs(n):
    return [p for p in pins(n, OUT) if is_exec(p)]
def after(n, depth=8, stop_lines=True):
    # nodes reached from n on exec links, nearest first (not n itself)
    out, seen = [], {n.get_path_name()}
    front = [n]
    for _ in range(depth):
        nxt = []
        for m in front:
            for p in exec_outs(m):
                for q in p.list_connected_pins():
                    o = q.get_owning_node()
                    if o.get_path_name() in seen:
                        continue
                    seen.add(o.get_path_name()); out.append(o)
                    if not (stop_lines and T(o) in LINE_T):
                        nxt.append(o)
        front = nxt
    return out
def next_of(n, t, depth=8):
    for o in after(n, depth, stop_lines=False):
        if T(o) == t:
            return o
    raise RuntimeError('no %s after %s' % (t, n.get_name()))
def voice_near(n):
    # the Voice* call that belongs to line n: reached from n without passing another line (after() does not walk past lines;
    # v2 returned None at the first line it met, so a Sequence with a later line beside the voice hid the voice, 11/30)
    vs = [o for o in after(n, 8) if T(o).startswith('voice')]
    while len(vs) > 1:                       # a second voice put in by v2: take out the one right after n
        drop_gm_voice(vs[0]); vs = vs[1:]
    return vs[0] if vs else None
def drop_gm_voice(vc):
    # Get Actor Of Class ▷ Is Valid ▷ Voice*  ->  what ran before ▷ what ran after
    vb = [q.get_owning_node() for q in pin(vc, 'execute').list_connected_pins()]
    ga = [q.get_owning_node() for q in exec_pin(vb[0]).list_connected_pins()] if len(vb) == 1 else []
    if len(vb) != 1 or T(vb[0]) != 'isvalid' or len(ga) != 1 or T(ga[0]) != 'getactorofclass':
        raise RuntimeError('drop_gm_voice: %s is not a GM voice chain' % vc.get_name())
    prev = list(pin(ga[0], 'execute').list_connected_pins())
    nxt = list(pin(vc, 'then', True).list_connected_pins())
    for q in prev:
        for t_ in nxt:
            link(q, None, t_, None)
    for k in (vc, vb[0], ga[0]):
        BT.delete_node(k)
    L('   dropped a second voice', vc.get_name())
def insert_after(g, n, pname, build):
    # n.pname ▷ (build(pin) -> tail pins) ▷ what n.pname ran before
    p = pin(n, pname, True)
    nxt = list(p.list_connected_pins())
    for q in nxt:
        p.break_single_pin_link(q)
    tails = build(p)
    for t in tails:
        for q in nxt:
            link(t, None, q, None)
def insert_before(g, n, build, pname='execute'):
    pi = pin(n, pname)
    prev = list(pi.list_connected_pins())
    for q in prev:
        q.break_single_pin_link(pi)
    tails = build(prev)
    for t in tails:
        link(t, None, pi, None)
def P_(n, name, out=True):
    return pin(n, name, out)
def valid_tails(g, src_pin, obj_pin, fn_node, x, y):
    vb, ok, no = valid_branch(g, src_pin, None, obj_pin, x, y)
    link(vb, ok, fn_node, 'execute')
    return [P_(fn_node, 'then'), P_(vb, no)]
def voice_call(g, bp, via, who, src_pin, x, y, voice=None):
    # src_pin ▷ a Voice<who> call (of this BP, of ManagerRef, or of the level's BP_GameManager) -> tail pins
    fn = 'Voice' + who
    if via == 'self':
        c = own_call(g, bp, fn, x, y)
        link(src_pin, None, c, 'execute')
        tails = [P_(c, 'then')]
    elif via == 'mgr':
        v = G(g, 'ManagerRef', x, y + 230)
        c = ext_call(g, 'BPGameManager', fn, x + 420, y)
        link(v, None, c, 'self')
        tails = valid_tails(g, src_pin, v, c, x + 120, y)
    else:
        ga = node(g, find_tid(g, 'GetActorOfClass', 'Actor|GetActorOfClass'), x, y)
        set_cls(ga, 'ActorClass', GM_PATH + '.BP_GameManager_C')
        link(src_pin, None, ga, 'execute')
        c = ext_call(g, 'BPGameManager', fn, x + 700, y)
        link(ga, 'ReturnValue', c, 'self')
        tails = valid_tails(g, P_(ga, 'then'), opin(ga, 'ReturnValue'), c, x + 330, y)
    if voice:
        set_obj(c, 'Voice', vp(voice))
    return c, tails
def voice_after(bp, g, n, voice, via, who='Bunny', pname='then'):
    v = voice_near(n)
    if v is not None:
        set_obj(v, 'Voice', vp(voice))
        L('   voice', voice, 'after', n.get_name(), '(there)')
        return v
    x, y = node_xy(n)
    box = {}
    def b(p):
        c, tails = voice_call(g, bp, via, who, p, x + 40, y + 300, voice)
        box['c'] = c
        return tails
    insert_after(g, n, pname, b)
    L('   voice', voice, 'after', n.get_name(), T(n))
    return box['c']
def say_line(bp, g, n, voice, via, who='Bunny', extra=0.0):
    set_line(n, LINE[voice], sub_t(voice) + extra)
    return voice_after(bp, g, n, voice, via, who)
def delay_at_least(d, secs):
    cur = float(str(pin(d, 'Duration').get_pin_value()) or 0)
    if cur < secs - 0.01:
        setv(d, 'Duration', '%.2f' % secs)
        L('   delay', d.get_name(), cur, '->', secs)
def delay_before(g, n, secs):
    prev = [q.get_owning_node() for q in pin(n, 'execute').list_connected_pins()]
    if len(prev) == 1 and T(prev[0]) == 'delay':
        delay_at_least(prev[0], secs); return
    x, y = node_xy(n)
    def b(prev_pins):
        d = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay'), x - 60, y + 260)
        for q in prev_pins:
            link(q, None, d, 'execute')
        setv(d, 'Duration', '%.2f' % secs)
        return [P_(d, 'then')]
    insert_before(g, n, b)
    L('   delay', secs, 'before', n.get_name(), T(n))
def is_main(g, x, y):
    return P_(get_ext(g, 'IsMainStage', G(g, 'ManagerRef', x, y), x + 200, y, 'BPGameManager'), 'IsMainStage')
def sub_line(g, x, y):
    n = ext_call(g, 'WBPSubtitle', 'ShowLine', x, y)
    link(G(g, 'SubtitleWidget', x - 220, y + 200), None, n, 'self')
    return n
def ext_line(g, cls_tag, var, fn, x, y):
    n = ext_call(g, cls_tag, fn, x, y)
    link(G(g, var, x - 220, y + 200), None, n, 'self')
    return n
def opx(g, tries, a, b, x, y, bval=None):
    t = find_any(g, tries)
    n = node(g, t, x, y)
    link(a, None, n, 'A')
    if b is not None:
        link(b, None, n, 'B')
    else:
        setv(n, 'B', bval)
    return opin(n, 'ReturnValue')
MOD = [('%(Integer)', None), ('%', 'Integer'), ('Modulo', None)]
SUB = [('Subtract', 'Utilities|Operators|Subtract'), ('-', 'Operators')]
GE = [('GreaterEqual(>=)', 'Utilities|Operators|GreaterEqual(>=)'), ('GreaterEqual(>=)', None), ('>=', 'Operators')]
def snd_fn(bp, name, build, params=()):
    g = fgraph(bp, name, True)
    for prm in params:
        fparam(g, prm[0], prm[1], cls=prm[2] if len(prm) > 2 else None)
    en = entry(g); en.set_node_pos(IP(0, 0))
    build(g, en)
    return g
def fn_graph(bp, name):
    if name not in [x.get_name() for x in BT.list_graphs(bp)]:
        raise RuntimeError('function %s not in %s' % (name, bp.get_name()))
    return BT.add_function_graph(bp, name)
def fvar(bp, name):
    if name in var_names(bp):
        return
    for kind in ['float', 'real', 'double']:
        try:
            BT.add_variable(bp, name, kind, None, None)
            L('   var', name, kind); return
        except Exception as ex:
            last = ex
    raise last
def finish(bp, path):
    if '//' in path:
        raise RuntimeError('bad path ' + path)
    BT.compile_blueprint(bp)
    st = bp.get_editor_property('status')
    L(bp.get_name(), 'compiled', st)
    if 'ERROR' in str(st).upper():
        raise RuntimeError(bp.get_name() + ' does not compile (not saved)')
    EAL.save_asset(path, only_if_is_dirty=False)

# shared function bodies (GM and BP_HomeManager)
def b_voice(var):
    # Voice(Voice): <var>.FadeOut 0.1 s (when valid) ▷ Spawn Sound 2D (Voice) ▷ Set <var>   -> one voice at a time
    def b(g, en):
        v = G(g, var, 260, 220)
        vb, ok, no = valid_branch(g, en, 'then', v, 300, 0)
        fo = BT.create_node(g, 'Audio|Components|Audio|FadeOut', IP(620, 0), unreal.AudioComponent.static_class())
        if fo is None:
            raise RuntimeError('FadeOut node')
        link(vb, ok, fo, 'execute'); link(v, None, fo, 'self')
        setv(fo, 'FadeOutDuration', '0.1'); setv(fo, 'FadeVolumeLevel', '0.0')
        sp_ = node(g, find_tid(g, 'SpawnSound2D', 'Audio|SpawnSound2D'), 1000, 0)
        link(fo, 'then', sp_, 'execute'); link(vb, no, sp_, 'execute')
        link(en, 'Voice', sp_, 'Sound')
        SET(g, sp_, 'then', var, 1380, 0, val=opin(sp_, 'ReturnValue'))
    return b
def b_count(bp):
    # VoiceCount(N, Total): N >= Total (and Total > 0) -> 마지막, else the number ((N - 1) % 10) + 1
    def b(g, en):
        n_, t_ = P_(en, 'N'), P_(en, 'Total')
        last = AND(g, [opx(g, GE, n_, t_, 200, 300), op(g, 'Greater(>)', t_, None, 200, 420, '0')], 420, 300)
        br = branch(g, en, 'then', last, 600, 0)
        c = own_call(g, bp, 'VoiceBunny', 900, -260); set_obj(c, 'Voice', vp('VO_BUNNY_CO_07_LAST'))
        link(br, 'then', c, 'execute')
        k = opx(g, MOD, opx(g, SUB, n_, None, 600, 500, '1'), None, 800, 500, '10')
        prev, pp, x = br, 'else', 1000
        for i in range(10):
            b2 = branch(g, prev, pp, op(g, 'Equal(==)', k, None, x, 400, str(i)), x + 160, 0)
            c = own_call(g, bp, 'VoiceBunny', x + 440, -260); set_obj(c, 'Voice', vp(COUNT[i]))
            link(b2, 'then', c, 'execute')
            prev, pp, x = b2, 'else', x + 700
    return b
def b_cool(bp, var, gap, fixed=None, gate=None):
    # (Voice): Game Time > <var> (and <gate>) -> Set <var> = now + gap ▷ VoiceBunny(Voice)   -> at most every <gap> s
    def b(g, en):
        now = opin(node(g, find_tid(g, 'GetGameTimeinSeconds', 'GetGameTimeinSeconds'), 0, 300), 'ReturnValue')
        cond = op(g, 'Greater(>)', now, G(g, var, 0, 420), 220, 300)
        if gate:
            cond = bool_and(g, cond, G(g, gate, 220, 460), 380, 300)
        br = branch(g, en, 'then', cond, 520, 0)
        s = SET(g, br, 'then', var, 800, 0, val=op(g, 'Add', now, None, 600, 300, str(gap)))
        c = own_call(g, bp, 'VoiceBunny', 1100, 0); link(s, 'then', c, 'execute')
        if fixed:
            set_obj(c, 'Voice', vp(fixed))
        else:
            link(en, 'Voice', c, 'Voice')
    return b
VOICE_P = [('Voice', 'obj', SOUNDBASE)]
COUNT_P = [('N', 'int'), ('Total', 'int')]

# ---------------- gm ----------------
def gm_targets(bp):
    eg = BT.get_graph(bp, 'EventGraph')
    on = owned(eg, 'BeginTutorial')
    return {'warm': by_title(on, 'startwarmupanim', 1, 'BeginTutorial')[0], 'delay': by_title(on, 'delay', 1, 'BeginTutorial')[0]}
def step_gm():
    bp = unreal.load_asset(GM_PATH)
    need = gm_targets(bp)
    for v in ['BunnyVoice', 'DroneVoice']:
        ensure_var(bp, v, 'obj', unreal.AudioComponent)
    fvar(bp, 'NextLostAt')
    snd_fn(bp, 'VoiceBunny', b_voice('BunnyVoice'), VOICE_P)
    snd_fn(bp, 'VoiceDrone', b_voice('DroneVoice'), VOICE_P)
    BT.compile_blueprint(bp)
    snd_fn(bp, 'VoiceCount', b_count(bp), COUNT_P)
    snd_fn(bp, 'Vo_Lost', b_cool(bp, 'NextLostAt', 12.0, 'VO_BUNNY_CO_06'))
    BT.compile_blueprint(bp)
    eg = BT.get_graph(bp, 'EventGraph')
    on = owned(eg, 'BeginTutorial')
    if [n for n in on if T(n) == 'voicebunny']:
        L('  BeginTutorial S4_06 there')
    else:
        x, y = node_xy(need['warm'])
        def b(prev):
            sw = get_ext(g=eg, var='SubtitleWidget', ctx_pin=G(eg, 'PlayerRef', x - 300, y + 420), x=x - 80, y=y + 420, cls_tag='BPPlayer')
            vb, ok, no = valid_branch(eg, prev[0], None, P_(sw, 'SubtitleWidget'), x - 40, y + 260)
            for q in prev[1:]:
                link(q, None, exec_pin(vb) if T(vb) != 'branch' else vb, 'execute')
            sl = ext_call(eg, 'WBPSubtitle', 'ShowLine', x + 280, y + 260)
            link(sw, 'SubtitleWidget', sl, 'self'); link(vb, ok, sl, 'execute')
            set_line(sl, LINE['VO_BUNNY_S4_06'], sub_t('VO_BUNNY_S4_06'))
            c = own_call(eg, bp, 'VoiceBunny', x + 640, y + 260); set_obj(c, 'Voice', vp('VO_BUNNY_S4_06'))
            link(sl, 'then', c, 'execute'); link(vb, no, c, 'execute')
            return [P_(c, 'then')]
        insert_before(eg, need['warm'], b)
        L('  BeginTutorial ▷ subtitle + S4_06 ▷ StartWarmupAnim')
    delay_at_least(need['delay'], 3.2)
    finish(bp, GM_PATH)

# ---------------- player ----------------
def pl_targets(bp):
    eg = BT.get_graph(bp, 'EventGraph')
    t = {}
    on = owned(eg, 'StartWarmup')
    t['warm'] = one_line(on, ['출발 전에 태엽을 감자'], 'StartWarmup')
    on = owned(eg, 'AddWarmup')
    t['cells'] = by_title(on, 'updatecells', 1, 'AddWarmup')[0]
    t['full'] = one_line(on, ['태엽 완충! 이제 출발하자!', LINE['VO_BUNNY_EN_02']], 'AddWarmup')
    t['mainrun'] = event(eg, 'StartMainRun')
    on = owned(eg, 'ChallengeTimeout')
    cl = by_title(on, 'saychallengeline', 2, 'ChallengeTimeout')
    t['m1'] = [n for n in cl if str(pin(n, 'Moment').get_pin_value()) == '1'][0]
    t['m2'] = [n for n in cl if str(pin(n, 'Moment').get_pin_value()) == '2'][0]
    t['obstacle'] = event(eg, 'ObstacleHit')
    t['bossdmg'] = event(eg, 'BossDamage')
    on = owned(eg, 'TutorialEnd')
    t['tclear'] = by_title(on, 'addtoviewport', 1, 'TutorialEnd')[0]
    on = owned(eg, 'SquatUp')
    t['squatcnt'] = [n for n in by_title(on, 'setsquatcount', None) if pin(n, 'SquatCount').list_connected_pins()]
    if len(t['squatcnt']) != 1:
        raise RuntimeError('SquatUp: %d Set SquatCount (+1)' % len(t['squatcnt']))
    t['squatcnt'] = t['squatcnt'][0]
    on = owned(eg, 'Event ActorBeginOverlap')
    t['sqpractice'] = one_line(on, ['처음이구나'], 'ActorBeginOverlap')
    on = owned(eg, 'StartObliquePractice')
    t['oblique'] = one_line(on, ['진짜 오블리크 전에 연습부터'], 'StartObliquePractice')
    t['lost'] = event(eg, 'TrackLost')
    on = owned(eg, 'TrackLost')
    t['lostline'] = one_line(on, ['몸 전체가 보이게 뒤로 물러나 줘!', LINE['VO_BUNNY_CO_06']], 'TrackLost')
    g = fn_graph(bp, 'SayChallengeLine')
    t['cl_say'] = by_title(list(BT.find_nodes(g, '')), 'say', 1, 'SayChallengeLine')[0]
    return t
CL_TEXT = {'호잇짜!': LINE['VO_BUNNY_RX_JUMP'], '으앗, 아슬아슬!': LINE['VO_BUNNY_M1_02'], '아야!': LINE['VO_BUNNY_M1_02'],
           '앗 뜨거워라..!': LINE['VO_BUNNY_M1_02']}
def line_first(bp, g, n, voices, guard):
    # the voice line comes first, n (the old instruction line) a little later:
    #   (before n) ▷ [Branch(IsMainStage) ▷] ShowLine(voice line) ▷ Voice ▷ Sequence ─0▷ (what ran after n)
    #                                                                          └1▷ Delay ▷ Branch(guard) ▷ n
    pi = pin(n, 'execute')
    prev = list(pi.list_connected_pins())
    if prev and T(prev[0].get_owning_node()) == 'branch':
        pp = list(pin(prev[0].get_owning_node(), 'execute').list_connected_pins())
        if pp and T(pp[0].get_owning_node()) == 'delay':
            L('  line first', voices, '- there'); return
    nt = pin(n, 'then', True)
    nxt = list(nt.list_connected_pins())
    for q in prev:
        q.break_single_pin_link(pi)
    for q in nxt:
        nt.break_single_pin_link(q)
    x, y = node_xy(n)
    sq = node(g, find_tid(g, 'Sequence', 'Utilities|FlowControl|Sequence'), x + 1500, y)
    if len(voices) == 2:
        im = is_main(g, x - 300, y + 520)
        br = node(g, find_tid(g, 'Branch', 'Utilities|FlowControl|Branch'), x, y + 300)
        for q in prev:
            link(q, None, br, 'execute')
        link(im, None, br, 'Condition')
        heads = [(br, 'then'), (br, 'else')]
    else:
        heads = [(None, prev)]
    lines = []
    for k, ((src, sp_), v) in enumerate(zip(heads, voices)):
        sl = sub_line(g, x + 300, y + 300 + 300 * k)
        if src is None:
            for q in sp_:
                link(q, None, sl, 'execute')
        else:
            link(src, sp_, sl, 'execute')
        set_line(sl, LINE[v], sub_t(v))
        link(sl, 'then', sq, 'execute')
        lines.append((sl, v))
    for q in nxt:
        link(sq, 'then_0', q, None)
    d = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay'), x + 1800, y + 300)
    link(sq, 'then_1', d, 'execute')
    if len(voices) == 2:
        sf = node(g, find_tid(g, 'SelectFloat', 'SelectFloat'), x + 1600, y + 520)
        setv(sf, 'A', '%.2f' % (LEN[voices[0]] + 0.3)); setv(sf, 'B', '%.2f' % (LEN[voices[1]] + 0.3)); link(im, None, sf, 'bPickA')
        link(sf, 'ReturnValue', d, 'Duration')
    else:
        setv(d, 'Duration', '%.2f' % (LEN[voices[0]] + 0.3))
    gb = branch(g, d, 'then', G(g, guard, x + 1900, y + 520), x + 2100, y + 300)
    link(gb, 'then', n, 'execute')
    for sl, v in lines:
        voice_after(bp, g, sl, v, 'mgr')
    L('  line first', voices, 'then', n.get_name())
def step_player():
    bp = unreal.load_asset(PL_PATH)
    t = pl_targets(bp)
    eg = BT.get_graph(bp, 'EventGraph')
    ensure_var(bp, 'Streak', 'int')
    BT.compile_blueprint(bp)
    # warm-up start / practice starts: the voice line first, the instruction after it
    line_first(bp, eg, t['warm'], ['VO_BUNNY_EN_01', 'VO_BUNNY_S3_01'], 'IsWarmingUp')
    line_first(bp, eg, t['oblique'], ['VO_BUNNY_CO_01'], 'ObliquePracticing')
    say_line(bp, eg, t['sqpractice'], 'VO_BUNNY_CO_01', 'mgr')
    # 3rd turn of the key in the tutorial: S3_02 (v1-v4: 2nd turn; at the fast pace of the Play test it cut S3_01, 11/30)
    if lines_in(owned(eg, 'AddWarmup'), [LINE['VO_BUNNY_S3_02']]):
        L('  AddWarmup S3_02 there')
        for n in owned(eg, 'AddWarmup'):
            if has_exec(n):
                continue
            try:
                a, b_ = pin(n, 'A'), pin(n, 'B')
            except RuntimeError:
                continue
            src = [q.get_owning_node() for q in a.list_connected_pins()]
            if src and T(src[0]) in ('windgauge', 'getwindgauge') and str(b_.get_pin_value()) in ('2', '3'):
                if str(b_.get_pin_value()) != str(S3_02_TURN):
                    b_.set_pin_value(str(S3_02_TURN)); L('   S3_02 now on turn', S3_02_TURN)
    else:
        x, y = node_xy(t['cells'])
        box = {}
        def b(p):
            cond = bool_and(eg, bool_not(eg, is_main(eg, x, y + 600), x + 400, y + 600),
                            op(eg, 'Equal(==)', G(eg, 'WindGauge', x, y + 720), None, x + 200, y + 720, str(S3_02_TURN)), x + 600, y + 600)
            br = branch(eg, p, None, cond, x + 40, y + 300)
            sl = sub_line(eg, x + 400, y + 300); link(br, 'then', sl, 'execute')
            set_line(sl, LINE['VO_BUNNY_S3_02'], sub_t('VO_BUNNY_S3_02'))
            box['sl'] = sl
            return [P_(sl, 'then'), P_(br, 'else')]
        insert_after(eg, t['cells'], 'then', b)
        voice_after(bp, eg, box['sl'], 'VO_BUNNY_S3_02', 'mgr')
    # wound up: EN_02 main / S4_01 tutorial
    full = t['full']
    tut = lines_in(owned(eg, 'AddWarmup'), [LINE['VO_BUNNY_S4_01']])
    if tut:
        L('  AddWarmup full split there')
        set_line(full, LINE['VO_BUNNY_EN_02'], sub_t('VO_BUNNY_EN_02'))
        voice_after(bp, eg, full, 'VO_BUNNY_EN_02', 'mgr'); voice_after(bp, eg, tut[0], 'VO_BUNNY_S4_01', 'mgr')
    else:
        x, y = node_xy(full)
        nxt = list(pin(full, 'then', True).list_connected_pins())
        box = {}
        def b(prev):
            br = node(eg, find_tid(eg, 'Branch', 'Utilities|FlowControl|Branch'), x - 300, y + 300)
            for q in prev:
                link(q, None, br, 'execute')
            link(is_main(eg, x - 600, y + 520), None, br, 'Condition')
            sl = sub_line(eg, x, y + 600); link(br, 'else', sl, 'execute')
            set_line(sl, LINE['VO_BUNNY_S4_01'], sub_t('VO_BUNNY_S4_01'))
            for q in nxt:
                link(sl, 'then', q, None)
            box['sl'] = sl
            return [P_(br, 'then')]
        insert_before(eg, full, b)
        set_line(full, LINE['VO_BUNNY_EN_02'], sub_t('VO_BUNNY_EN_02'))
        voice_after(bp, eg, full, 'VO_BUNNY_EN_02', 'mgr'); voice_after(bp, eg, box['sl'], 'VO_BUNNY_S4_01', 'mgr')
    # main run start: 2.6 s later M1_01
    if lines_in(owned(eg, 'StartMainRun'), [LINE['VO_BUNNY_M1_01']]):
        L('  StartMainRun M1_01 there')
    else:
        x, y = node_xy(t['mainrun'])
        box = {}
        def b(p):
            sq = node(eg, find_tid(eg, 'Sequence', 'Utilities|FlowControl|Sequence'), x + 200, y + 300)
            link(p, None, sq, 'execute')
            d = node(eg, find_tid(eg, 'Delay', 'Utilities|FlowControl|Delay'), x + 500, y + 500)
            link(sq, 'then_1', d, 'execute'); setv(d, 'Duration', '2.6')
            sl = sub_line(eg, x + 800, y + 500); link(d, 'then', sl, 'execute')
            set_line(sl, LINE['VO_BUNNY_M1_01'], sub_t('VO_BUNNY_M1_01'))
            box['sl'] = sl
            return [P_(sq, 'then_0')]
        insert_after(eg, t['mainrun'], 'then', b)
        voice_after(bp, eg, box['sl'], 'VO_BUNNY_M1_01', 'mgr')
    # cards: fail M1_02 (3.6 s subtitle), jump-squat success RX_JUMP, 3 in a row M1_03
    setv(t['m2'], 'Duration', '%.2f' % sub_t('VO_BUNNY_M1_02'))
    g = fn_graph(bp, 'SayChallengeLine')
    nset = 0
    for n in BT.find_nodes(g, ''):
        for p in pins(n, IN):
            v = str(p.get_pin_value())
            if v in CL_TEXT and not p.list_connected_pins():
                p.set_pin_value(CL_TEXT[v]); nset += 1
    L('  SayChallengeLine texts set', nset)
    if [n for n in BT.find_nodes(g, '') if T(n) == 'voicebunny']:
        L('  SayChallengeLine voices there')
    else:
        say = t['cl_say']
        x, y = node_xy(say)
        en = entry(g)
        def b(p):
            mo = P_(en, 'Moment')
            b1 = branch(g, p, None, op(g, 'Equal(==)', mo, None, x, y + 500, '2'), x + 200, y + 300)
            c1, t1 = voice_call(g, bp, 'mgr', 'Bunny', P_(b1, 'then'), x + 500, y + 200, 'VO_BUNNY_M1_02')
            sw = node(g, find_tid(g, 'StartsWith', 'Utilities|String|StartsWith'), x + 200, y + 900)
            link(G(g, 'ChallengeAction', x, y + 900), None, sw, 'SourceString'); setv(sw, 'InPrefix', 'jumpsquat')
            cj = bool_and(g, op(g, 'Equal(==)', mo, None, x + 200, y + 780, '1'), opin(sw, 'ReturnValue'), x + 500, y + 800)
            b2 = branch(g, b1, 'else', cj, x + 500, y + 600)
            c2, t2 = voice_call(g, bp, 'mgr', 'Bunny', P_(b2, 'then'), x + 800, y + 600, 'VO_BUNNY_RX_JUMP')
            return t1 + t2 + [P_(b2, 'else')]
        insert_after(g, say, 'then', b)
        L('  SayChallengeLine ▷ M1_02 (fail) / RX_JUMP (jump-squat success)')
    on = owned(eg, 'ChallengeTimeout')
    if lines_in(on, [LINE['VO_BUNNY_M1_03']]):
        L('  streak there')
    else:
        x, y = node_xy(t['m1'])
        box = {}
        def b(p):
            inc = INC(eg, p, None, 'Streak', x + 40, y + 300)
            k = opx(eg, MOD, P_(inc, 'Output_Get') if [q for q in pins(inc, OUT) if str(q.get_pin_name()) == 'Output_Get'] else G(eg, 'Streak', x, y + 700),
                    None, x + 300, y + 700, '3')
            cond = bool_and(eg, op(eg, 'Equal(==)', k, None, x + 500, y + 700, '0'), is_main(eg, x + 300, y + 820), x + 700, y + 700)
            br = branch(eg, inc, 'then', cond, x + 500, y + 300)
            sy = ext_line(eg, 'BPBunny', 'BunnyRef', 'Say', x + 800, y + 300); link(br, 'then', sy, 'execute')
            set_line(sy, LINE['VO_BUNNY_M1_03'], sub_t('VO_BUNNY_M1_03'))
            box['sy'] = sy
            return [P_(sy, 'then'), P_(br, 'else')]
        insert_after(eg, t['m1'], 'then', b)
        voice_after(bp, eg, box['sy'], 'VO_BUNNY_M1_03', 'mgr')
        x, y = node_xy(t['m2'])
        def b0(p):
            s = SET(eg, p, None, 'Streak', x + 40, y + 300, lit='0')
            return [P_(s, 'then')]
        insert_after(eg, t['m2'], 'then', b0)
        L('  streak: +1 on success, 0 on fail, every 3rd in a row M1_03')
    # obstacle: M1_02 with subtitle
    if lines_in(owned(eg, 'ObstacleHit'), [LINE['VO_BUNNY_M1_02']]):
        L('  ObstacleHit line there')
    else:
        x, y = node_xy(t['obstacle'])
        box = {}
        def b(p):
            sy = ext_line(eg, 'BPBunny', 'BunnyRef', 'Say', x + 300, y + 300); link(p, None, sy, 'execute')
            set_line(sy, LINE['VO_BUNNY_M1_02'], sub_t('VO_BUNNY_M1_02'))
            box['sy'] = sy
            return [P_(sy, 'then')]
        insert_after(eg, t['obstacle'], 'then', b)
        voice_after(bp, eg, box['sy'], 'VO_BUNNY_M1_02', 'mgr')
    # boss hit: RX_HIT (the boss arena shows its own line), tutorial clear: RX_YAY
    voice_after(bp, eg, t['bossdmg'], 'VO_BUNNY_RX_HIT', 'mgr')
    voice_after(bp, eg, t['tclear'], 'VO_BUNNY_RX_YAY', 'mgr')
    # squat zone count
    sc = t['squatcnt']
    if [o for o in after(sc, 4) if T(o) == 'voicecount']:
        L('  squat count there')
    else:
        x, y = node_xy(sc)
        def b(p):
            v = G(eg, 'ManagerRef', x, y + 520)
            c = ext_call(eg, 'BPGameManager', 'VoiceCount', x + 420, y + 300)
            link(v, None, c, 'self')
            link(set_out(sc), None, c, 'N')
            link(P_(get_ext(eg, 'SquatNeeded', G(eg, 'ZoneRef', x, y + 640), x + 200, y + 640, 'BPSquatZone'), 'SquatNeeded'), None, c, 'Total')
            return valid_tails(eg, p, v, c, x + 120, y + 300)
        insert_after(eg, sc, 'then', b)
        L('  SquatUp ▷ VoiceCount(SquatCount, ZoneRef.SquatNeeded)')
    # body lost: CO_06 (GM, at most every 12 s) + the subtitle
    set_line(t['lostline'], LINE['VO_BUNNY_CO_06'])
    ev = t['lost']
    if [o for o in after(ev, 3) if T(o) == 'volost']:
        L('  TrackLost voice there')
    else:
        x, y = node_xy(ev)
        def b(p):
            v = G(eg, 'ManagerRef', x, y + 520)
            c = ext_call(eg, 'BPGameManager', 'Vo_Lost', x + 420, y + 300)
            link(v, None, c, 'self')
            return valid_tails(eg, p, v, c, x + 120, y + 300)
        insert_after(eg, ev, 'then', b)
        L('  TrackLost ▷ ManagerRef.Vo_Lost')
    finish(bp, PL_PATH)
def set_out(s):
    return [p for p in pins(s, OUT) if not is_exec(p)][0]

# ---------------- boss ----------------
def ar_targets(bp):
    eg = BT.get_graph(bp, 'EventGraph')
    t = {}
    on = owned(eg, 'StartIntro')
    t['i_drone'] = one_line(on, ['불량품 탈출 감지', LINE['VO_DRONE_01']], 'StartIntro')
    t['i_scream'] = one_line(on, ['으아아아아악', LINE['VO_BUNNY_RX_HIT']], 'StartIntro')
    t['i_bunny'] = one_line(on, ['드론을 피해 문으로 탈출하자!', LINE['VO_BUNNY_BS_01']], 'StartIntro')
    t['i_hp'] = by_title(on, 'showbosshp', 1, 'StartIntro')[0]
    t['wind'] = one_line(owned(eg, 'StartWind'), [LINE['VO_DRONE_03']], 'StartWind')
    on = owned(eg, 'WindSuccess')
    t['wins'] = one_line(on, [LINE['VO_BUNNY_BS_02']], 'WindSuccess')
    t['wins_next'] = by_title(on, 'nextattack', 1, 'WindSuccess')[0]
    t['laser'] = one_line(owned(eg, 'StartLaser'), ['레이저 조준.', LINE['VO_DRONE_04']], 'StartLaser')
    t['laserend'] = one_line(owned(eg, 'LaserEnd'), ['휴~ 다 피했다!', LINE['VO_BUNNY_BS_02']], 'LaserEnd')
    t['laserhit'] = one_line(owned(eg, 'PlayLaserHit'), ['아야!', LINE['VO_BUNNY_RX_HIT']], 'PlayLaserHit')
    t['stun'] = one_line(owned(eg, 'PartHit'), ['치지직... 시스템 오류.', LINE['VO_DRONE_07']], 'PartHit')
    on = owned(eg, 'StunEnd')
    t['reboot'] = one_line(on, [LINE['VO_DRONE_08']], 'StunEnd')
    t['again'] = one_line(on, ['앗, 다시 움직인다!', LINE['VO_BUNNY_BS_04']], 'StunEnd')
    t['punch'] = by_title(owned(eg, 'DoPunch'), 'say', 1, 'DoPunch')[0]
    t['hp'] = by_title(owned(eg, 'PunchHit'), 'setdronehp', 1, 'PunchHit')[0]
    on = owned(eg, 'DroneDefeated')
    t['down'] = one_line(on, ['치지지직... 시스템... 정지...', LINE['VO_DRONE_09']], 'DroneDefeated')
    t['won'] = one_line(on, ['해냈다! 드론을 쓰러뜨렸어!', LINE['VO_BUNNY_BS_05']], 'DroneDefeated')
    t['victory'] = by_title(on, 'playanimation', 1, 'DroneDefeated')[0]
    t['squat'] = event(eg, 'BossSquatDown')
    t['clear'] = event(eg, 'ShowStageClear')
    return t
def drone_talk(g, x, y, voice):
    n = ext_line(g, 'BPDrone', 'Drone', 'Talk', x, y)
    set_line(n, LINE[voice], sub_t(voice))
    return n
def step_boss():
    bp = unreal.load_asset(AR_PATH)
    t = ar_targets(bp)
    eg = BT.get_graph(bp, 'EventGraph')
    D, B = 'Drone', 'Bunny'
    # intro: DRONE_01 (a longer wait after it), the bunny's scream = RX_HIT, BS_01 (a longer wait), DRONE_02 when the fight starts
    say_line(bp, eg, t['i_drone'], 'VO_DRONE_01', 'gm', D)
    delay_at_least(next_of(t['i_drone'], 'delay'), 1.9)
    say_line(bp, eg, t['i_scream'], 'VO_BUNNY_RX_HIT', 'gm')
    say_line(bp, eg, t['i_bunny'], 'VO_BUNNY_BS_01', 'gm')
    delay_at_least(next_of(t['i_bunny'], 'delay'), 4.9)
    on = owned(eg, 'StartIntro')
    tk = lines_in(on, [LINE['VO_DRONE_02']])
    if tk:
        voice_after(bp, eg, tk[0], 'VO_DRONE_02', 'gm', D)
    else:
        x, y = node_xy(t['i_hp'])
        box = {}
        def b(p):
            n = drone_talk(eg, x + 200, y + 300, 'VO_DRONE_02'); link(p, None, n, 'execute'); box['n'] = n
            return [P_(n, 'then')]
        insert_after(eg, t['i_hp'], 'then', b)
        tk = [box['n']]
        voice_after(bp, eg, tk[0], 'VO_DRONE_02', 'gm', D)
    delay_at_least(next_of(tk[0], 'delay'), 2.8)
    # wind
    say_line(bp, eg, t['wind'], 'VO_DRONE_03', 'gm', D)
    say_line(bp, eg, t['wins'], 'VO_BUNNY_BS_02', 'gm')
    if lines_in(owned(eg, 'WindSuccess'), [LINE['VO_DRONE_05']]):
        L('  WindSuccess DRONE_05 there')
    else:
        x, y = node_xy(t['wins'])
        box = {}
        def b(p):
            sq = node(eg, find_tid(eg, 'Sequence', 'Utilities|FlowControl|Sequence'), x + 100, y + 300)
            link(p, None, sq, 'execute')
            d = node(eg, find_tid(eg, 'Delay', 'Utilities|FlowControl|Delay'), x + 400, y + 600)
            link(sq, 'then_1', d, 'execute'); setv(d, 'Duration', '2.4')
            n = drone_talk(eg, x + 700, y + 600, 'VO_DRONE_05'); link(d, 'then', n, 'execute'); box['n'] = n
            return [P_(sq, 'then_0')]
        insert_after(eg, t['wins'], 'then', b)
        voice_after(bp, eg, box['n'], 'VO_DRONE_05', 'gm', D)
    delay_before(eg, t['wins_next'], 1.5)
    # laser
    say_line(bp, eg, t['laser'], 'VO_DRONE_04', 'gm', D)
    say_line(bp, eg, t['laserend'], 'VO_BUNNY_BS_02', 'gm')
    set_line(t['laserhit'], LINE['VO_BUNNY_RX_HIT'], 1.2)        # BP_Player.BossDamage says it
    # stun, reboot
    say_line(bp, eg, t['stun'], 'VO_DRONE_07', 'gm', D)
    say_line(bp, eg, t['reboot'], 'VO_DRONE_08', 'gm', D)
    delay_at_least(next_of(t['reboot'], 'delay'), 3.6)
    say_line(bp, eg, t['again'], 'VO_BUNNY_BS_04', 'gm')
    # punch: 얍! every time
    say_line(bp, eg, t['punch'], 'VO_BUNNY_BS_03', 'gm', extra=-0.5)
    # the first reboot after the drone lost half its HP: DRONE_06, then (3.5 s later) DRONE_08
    #  (v1 said it at the half-HP punch: the reboot 1 s later cut it, 11/30 Play recording -> that chain is taken out)
    old6 = lines_in(owned(eg, 'PunchHit'), [LINE['VO_DRONE_06']])
    if old6:
        unhook_line(eg, old6[0])
    fix_punchhit(eg)
    ensure_var(bp, 'DamageSaid', 'bool')
    BT.compile_blueprint(bp)
    on = owned(eg, 'StunEnd')
    if lines_in(on, [LINE['VO_DRONE_06']]):
        L('  StunEnd DRONE_06 there')
    else:
        rb = t['reboot']
        prev = [q.get_owning_node() for q in pin(rb, 'execute').list_connected_pins()]
        at = prev[0] if len(prev) == 1 and is_call(prev[0], 'Snd_Reboot') else rb
        x, y = node_xy(at)
        box = {}
        def b(prev_pins):
            half = op(eg, 'Multiply', G(eg, 'DroneMaxHP', x - 900, y + 760), None, x - 700, y + 760, '0.5')
            cond = bool_and(eg, op(eg, 'LessEqual(<=)', G(eg, 'DroneHP', x - 900, y + 640), half, x - 500, y + 640),
                            bool_not(eg, G(eg, 'DamageSaid', x - 700, y + 880), x - 500, y + 880), x - 300, y + 700)
            br = node(eg, find_tid(eg, 'Branch', 'Utilities|FlowControl|Branch'), x - 900, y + 300)
            for q in prev_pins:
                link(q, None, br, 'execute')
            link(cond, None, br, 'Condition')
            sv = SET(eg, br, 'then', 'DamageSaid', x - 600, y + 300, lit='true')
            n = drone_talk(eg, x - 300, y + 300, 'VO_DRONE_06'); link(sv, 'then', n, 'execute'); box['n'] = n
            d = node(eg, find_tid(eg, 'Delay', 'Utilities|FlowControl|Delay'), x, y + 500)
            setv(d, 'Duration', '%.2f' % (LEN['VO_DRONE_06'] + 0.15)); box['d'] = d
            link(n, 'then', d, 'execute')
            return [P_(d, 'then'), P_(br, 'else')]
        insert_before(eg, at, b)
        voice_after(bp, eg, box['n'], 'VO_DRONE_06', 'gm', D)
        L('  StunEnd ▷ (HP <= half, once) DRONE_06 ▷ wait ▷', at.get_name())
    # defeated: DRONE_09, 1.4 s more before the bunny cheers, BS_05
    say_line(bp, eg, t['down'], 'VO_DRONE_09', 'gm', D)
    delay_before(eg, t['victory'], 1.4)
    say_line(bp, eg, t['won'], 'VO_BUNNY_BS_05', 'gm')
    # squat in the wind: RX_HOLD, clear screen: RX_YAY
    ev = t['squat']
    if voice_near(ev) is not None:
        L('  BossSquatDown voice there')
    else:
        x, y = node_xy(ev)
        def b(p):
            br = branch(eg, p, None, G(eg, 'WindOn', x, y + 500), x + 200, y + 300)
            c, tails = voice_call(eg, bp, 'gm', 'Bunny', P_(br, 'then'), x + 500, y + 300, 'VO_BUNNY_RX_HOLD')
            return tails + [P_(br, 'else')]
        insert_after(eg, ev, 'then', b)
        L('  BossSquatDown ▷ (wind) RX_HOLD')
    voice_after(bp, eg, t['clear'], 'VO_BUNNY_RX_YAY', 'gm')
    finish(bp, AR_PATH)

# ---------------- home ----------------
def hm_targets(bp):
    t = {}
    g = fn_graph(bp, 'Counted')
    t['counted'] = by_title(list(BT.find_nodes(g, '')), 'settrainversion', 1, 'Counted')[0]
    g = fn_graph(bp, 'BeginSwitch')
    ns = list(BT.find_nodes(g, ''))
    t['done'] = by_title(ns, 'settraindone', 1, 'BeginSwitch')[0]
    t['switch'] = by_title(ns, 'settrainswitching', 1, 'BeginSwitch')[0]
    t['doneline'] = [n for n in by_title(ns, 'settrainline', None) if '오늘' in str(pin(n, 'TrainLine').get_pin_value())]
    t['fmt'] = [n for n in by_title(ns, 'format', None) + by_title(ns, 'formattext', None) if '다음은' in str(pin(n, 'Format').get_pin_value())]
    if len(t['doneline']) != 1 or len(t['fmt']) != 1:
        raise RuntimeError('BeginSwitch: TrainLine %d, Format %d' % (len(t['doneline']), len(t['fmt'])))
    g = fn_graph(bp, 'TrainTick')
    t['cue1'] = [n for n in by_title(list(BT.find_nodes(g, '')), 'settrainline', None) if pin(n, 'TrainLine').list_connected_pins()]
    g = fn_graph(bp, 'NextExercise')
    t['cue2'] = [n for n in by_title(list(BT.find_nodes(g, '')), 'settrainline', None) if pin(n, 'TrainLine').list_connected_pins()]
    if len(t['cue1']) != 1 or len(t['cue2']) != 1:
        raise RuntimeError('cue setters %d / %d' % (len(t['cue1']), len(t['cue2'])))
    g = fn_graph(bp, 'HandleMotion')
    ns = list(BT.find_nodes(g, ''))
    t['warn'] = [n for n in by_title(ns, 'traintoast', None) if str(pin(n, 'Warn').get_pin_value()).lower() == 'true']
    if len(t['warn']) != 2:
        raise RuntimeError('HandleMotion: %d warning toasts' % len(t['warn']))
    t['hm_entry'] = entry(g)
    return t
def step_home():
    bp = unreal.load_asset(MGR_PATH)
    t = hm_targets(bp)
    ensure_var(bp, 'BunnyVoice', 'obj', unreal.AudioComponent)
    fvar(bp, 'NextCoachAt')
    snd_fn(bp, 'VoiceBunny', b_voice('BunnyVoice'), VOICE_P)
    BT.compile_blueprint(bp)
    snd_fn(bp, 'VoiceCount', b_count(bp), COUNT_P)
    snd_fn(bp, 'VoiceCoach', b_cool(bp, 'NextCoachAt', 8.0), VOICE_P)
    BT.compile_blueprint(bp)
    def b_cnt(g, en):
        c = own_call(g, bp, 'VoiceCount', 300, 0); link(en, 'then', c, 'execute')
        link(G(g, 'TrainCount', 60, 200), None, c, 'N'); link(G(g, 'CurTarget', 60, 300), None, c, 'Total')
    snd_fn(bp, 'Vo_Count', b_cnt)
    def b_cue(g, en):
        br = branch(g, en, 'then', op(g, 'Equal(==)', G(g, 'CurEx', 60, 300), None, 200, 300, '0'), 300, 0)
        c = own_call(g, bp, 'VoiceBunny', 600, 0); link(br, 'then', c, 'execute'); set_obj(c, 'Voice', vp('VO_BUNNY_CO_05'))
    snd_fn(bp, 'Vo_Cue', b_cue)
    def b_one(voice):
        def b(g, en):
            c = own_call(g, bp, 'VoiceBunny', 300, 0); link(en, 'then', c, 'execute'); set_obj(c, 'Voice', vp(voice))
        return b
    snd_fn(bp, 'Vo_ExDone', b_one('VO_BUNNY_CO_08'))
    snd_fn(bp, 'Vo_TrainDone', b_one('VO_BUNNY_CO_09'))
    def b_coach(voice, gate=None):
        def b(g, en):
            prev, pp = en, 'then'
            if gate:
                prev = branch(g, en, 'then', G(g, gate, 60, 300), 260, 0); pp = 'then'
            c = own_call(g, bp, 'VoiceCoach', 600, 0); link(prev, pp, c, 'execute'); set_obj(c, 'Voice', vp(voice))
        return b
    snd_fn(bp, 'Vo_Fail', b_coach('VO_BUNNY_CO_03'))
    snd_fn(bp, 'Vo_Lost', b_coach('VO_BUNNY_CO_06', 'TrainOn'))
    BT.compile_blueprint(bp)
    def b_later(fn):
        # 1 s later (after the count's 마지막)
        def b(g, en):
            tm = node(g, find_tid(g, 'SetTimerbyFunctionName', 'Utilities|Time|SetTimerbyFunctionName'), 300, 0)
            link(en, 'then', tm, 'execute'); setv(tm, 'FunctionName', fn); setv(tm, 'Time', '1.0')
        return b
    snd_fn(bp, 'Vo_ExDoneLater', b_later('Vo_ExDone'))
    snd_fn(bp, 'Vo_TrainDoneLater', b_later('Vo_TrainDone'))
    BT.compile_blueprint(bp)
    t = hm_targets(bp)
    g = fn_graph(bp, 'Counted'); hook_after(bp, g, t['counted'], 'then', 'Vo_Count')
    g = fn_graph(bp, 'BeginSwitch')
    hook_before(bp, g, t['done'], 'Vo_TrainDoneLater')
    hook_before(bp, g, t['switch'], 'Vo_ExDoneLater')
    setv(t['doneline'][0], 'TrainLine', LINE['VO_BUNNY_CO_09'])
    f = t['fmt'][0]
    fv = str(pin(f, 'Format').get_pin_value())
    if '해냈다' not in fv:
        setv(f, 'Format', '해냈다! {0} 끝! 다음은 {1}야!')
    g = fn_graph(bp, 'TrainTick'); hook_after(bp, g, t['cue1'][0], 'then', 'Vo_Cue')
    g = fn_graph(bp, 'NextExercise'); hook_after(bp, g, t['cue2'][0], 'then', 'Vo_Cue')
    g = fn_graph(bp, 'HandleMotion')
    for n in t['warn']:
        hook_after(bp, g, n, 'then', 'Vo_Fail')
    en = t['hm_entry']
    if [o for o in after(en, 3) if T(o) == 'volost']:
        L('  HandleMotion tracklost there')
    else:
        def b(p):
            br = branch(g, p, None, str_is(g, P_(en, 'Motion'), 'tracklost', 100, 400), 200, 300)
            c = own_call(g, bp, 'Vo_Lost', 500, 300); link(br, 'then', c, 'execute')
            return [P_(c, 'then'), P_(br, 'else')]
        insert_after(g, en, 'then', b)
        L('  HandleMotion ▷ tracklost ▷ Vo_Lost')
    finish(bp, MGR_PATH)

# ---------------- check ----------------
def step_check():
    for nm, path, fn in [('gm', GM_PATH, gm_targets), ('player', PL_PATH, pl_targets), ('boss', AR_PATH, ar_targets),
                         ('home', MGR_PATH, hm_targets)]:
        t = fn(unreal.load_asset(path))
        for k, v in t.items():
            for n in (v if isinstance(v, list) else [v]):
                L('  check', nm, k, n.get_name(), T(n), line_val(n)[:60])
    for v in list(LINE) + COUNT + ['VO_BUNNY_CO_07_LAST', 'VO_BUNNY_CO_03', 'VO_BUNNY_CO_05', 'VO_BUNNY_CO_08', 'VO_BUNNY_RX_HOLD', 'VO_BUNNY_RX_YAY']:
        if not EAL.does_asset_exist(vp(v).split('.')[0]):
            L('  check MISSING asset', v)

try:
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    for s in P['steps']:
        L('step', s)
        {'check': step_check, 'import': step_import, 'gm': step_gm, 'player': step_player, 'boss': step_boss,
         'home': step_home}[s]()
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
