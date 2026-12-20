# build_voice3.py - the 12/14 voices of the sound member (2026-12-14, HANDOFF 66)
#  49 files: 33 new bunny lines (12/14, the 48-line list of 12/11), 11 older bunny takes the member pointed to (12/03 batch:
#  M1_04 / 06 / 07 / 08, EN_00, BS_06 / 07 / 12, CO_12 / 14 / 16) and shadow 04 .. 08 (1.3 voice, like SHADOW_01 .. 03).
#  Source WAVs: Saved/SoundSource/VOICE/<BUNNY|SHADOW>/*.wav (not in git), made by voice_prep3.py.
#  Uses the helpers of build_voice.py (run with no steps). Every step can run again: assets re-imported in place, functions
#  rebuilt, line texts / waits set again, each voice put in once.
#  steps (P['steps'], default all but 'check'):
#   'check'   read only: logs every node the other steps change
#   'import'  49 WAVs -> /Game/_Jelly/Sound/VOICE/<BUNNY|SHADOW>/<name> (SC_Voice, volume 1.4, no loop)
#   'gm'      BP_GameManager: VoiceForLine(Line) (a line text -> its voice, for lines that come from variables / map values),
#             BunnyQuiet() -> Quiet (no bunny voice playing now), StartSpeedStep: speed-up line voice (M1_11 .. 13)
#   'player'  BP_Player: main card cue (M1_06 / 07 / 08 / 04, the subtitle without 지금이야!), tutorial card (TU_04 .. 06),
#             warm-up EN_00, squat practice TU_08 / 09, oblique practice TU_01 / 02 / 03, squat zone TU_07 / 10 / 11 / 12 / 13,
#             tutorial end TU_14
#   'boss'    BP_BossArena: wind BS_06 / BS_29, laser BS_30 / BS_07 / BS_32 / BS_33 / BS_34 / BS_35, part BS_36 .. 39, BS_12,
#             BS_41, attack tip BS_42, shadow 04 / 05 / 06 and 07 + 08 at the end; the waits that keep two voices apart
#   'wake'    WBP_BunnyWake.StartWait: EN_04 (허리에 손을 올리고 골반을 크게 돌려 줘!)
#   'home'    BP_HomeManager.Vo_Cue: the cue voice of every exercise (CurEx 0 .. 6)
#  BP steps: not in Play; gm / player / boss / wake in L_Home, home in L_JellyRoom.
#   py P={'steps':['check']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_voice3.py',encoding='utf-8').read())
#  Log 'CLAUDE_VO3' (no bar: the Output Log console splits a typed line at a bar)
import unreal, traceback, os, re
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
try:
    P3 = P
except NameError:
    P3 = {}
P = {'steps': []}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_voice.py', encoding='utf-8').read(), globals())
P = P3
P.setdefault('steps', ['import', 'gm', 'player', 'boss', 'wake'])
def L(*a):
    unreal.log('CLAUDE_VO3 ' + ' '.join(str(x) for x in a))
LINE_T = ('say', 'talk', 'showline', 'shadowsay')
MGRP = '/Game/_Jelly/Home/Blueprints/BP_HomeManager'
WB_PATH = '/Game/_Jelly/Wake/WBP_BunnyWake'
def vp(name):
    who = 'DRONE' if name.startswith('VO_DRONE') else ('SHADOW' if name.startswith('VO_SHADOW') else 'BUNNY')
    return '%s/%s/%s.%s' % (VO, who, name, name)
NEW = {
    'BUNNY': ['VO_BUNNY_BS_06', 'VO_BUNNY_BS_07', 'VO_BUNNY_BS_12', 'VO_BUNNY_BS_29', 'VO_BUNNY_BS_30', 'VO_BUNNY_BS_32',
              'VO_BUNNY_BS_33', 'VO_BUNNY_BS_34', 'VO_BUNNY_BS_35', 'VO_BUNNY_BS_36', 'VO_BUNNY_BS_37', 'VO_BUNNY_BS_38',
              'VO_BUNNY_BS_39', 'VO_BUNNY_BS_41', 'VO_BUNNY_BS_42', 'VO_BUNNY_CO_12', 'VO_BUNNY_CO_14', 'VO_BUNNY_CO_16',
              'VO_BUNNY_CO_19', 'VO_BUNNY_CO_20', 'VO_BUNNY_CO_21', 'VO_BUNNY_EN_00', 'VO_BUNNY_EN_04', 'VO_BUNNY_M1_04',
              'VO_BUNNY_M1_06', 'VO_BUNNY_M1_07', 'VO_BUNNY_M1_08', 'VO_BUNNY_M1_11', 'VO_BUNNY_M1_12', 'VO_BUNNY_M1_13'] +
             ['VO_BUNNY_TU_%02d' % i for i in range(1, 15)],
    'SHADOW': ['VO_SHADOW_04', 'VO_SHADOW_05', 'VO_SHADOW_06', 'VO_SHADOW_07', 'VO_SHADOW_08'],
}
# the lines as recorded (the subtitle = the recording). M1_06 .. 09 takes have no 지금이야! in front (sound member, 12/14)
LINE.update({
    'VO_BUNNY_M1_06': '같이 점프!',
    'VO_BUNNY_M1_08': '왼쪽으로!',           # the file named 왼쪽으로 is M1_08, 오른쪽으로 is M1_07 (numbers swapped, member's note)
    'VO_BUNNY_M1_07': '오른쪽으로!',
    'VO_BUNNY_M1_04': '머리 조심해~',
    'VO_BUNNY_EN_00': '출발 전에 태엽을 감자! 허리에 손을 올리고 골반을 크게 5바퀴 돌려줘!',
    'VO_BUNNY_EN_04': '허리에 손을 올리고 골반을 크게 돌려 줘!',
    'VO_BUNNY_TU_01': '잠깐! 진짜 오블리크 전에 연습부터 해 보자. 양 옆으로 한 번씩!',
    'VO_BUNNY_TU_02': '좋아! 이번엔 반대쪽도 해 보자!',
    'VO_BUNNY_TU_03': '좋아! 이제 진짜로 해 보자!',
    'VO_BUNNY_TU_08': '좋아! 한 번 더!',
    'VO_BUNNY_TU_09': '좋아, 바로 그거야! 이제 실전이야!',
    'VO_BUNNY_TU_14': '이제 메인 스테이지로 이동해 보자!',
    'VO_BUNNY_BS_06': '바람이 와! 스쿼트로 버텨!',
    'VO_BUNNY_BS_29': '으악, 날아간다~!',
    'VO_BUNNY_BS_30': '레이저다! 무릎을 들고 같은 쪽 팔꿈치로 콩! 오블리크로 피해!',
    'VO_BUNNY_BS_07': '레이저다! 옆으로 피해!',
    'VO_BUNNY_BS_32': '피했다!',
    'VO_BUNNY_BS_35': '앗, 따가워..!',
    'VO_BUNNY_BS_36': '앗, 상자가 터졌다! 부품이야!',
    'VO_BUNNY_BS_37': '가운데로 가서 부품을 줍자!',
    'VO_BUNNY_BS_38': '부품 획득!',
    'VO_BUNNY_BS_39': '드론한테 던지자! 점프 스쿼트!',
    'VO_BUNNY_BS_12': '에잇!',
    'VO_BUNNY_BS_41': '앗, 부품을 놓쳤다...',
    'VO_BUNNY_BS_42': '무릎을 들고 반대쪽 팔꿈치로 콩! 크로스 크런치로 때리자!',
    'VO_SHADOW_04': '지금. 받아. 저 녀석한테 던져.',
    'VO_SHADOW_05': '또 간다. 정신 차려!',
    'VO_SHADOW_06': '이게 마지막이야. 빨리!',
    'VO_SHADOW_07': '...불량품끼리는 도와야지. 됐어. 가.',     # (12/14 user listened: 07 and 08 are two lines)
    'VO_SHADOW_08': '다음에 또 보자. 그때까지 버티든가.',
    'VO_BUNNY_BS_14': '지금이야! 공격해!',          # (12/06, build_voice2.py) only to find the attack nag
    'VO_BUNNY_M1_05': '휴~ 뜨거워라!',              # (12/06, build_voice2.py) only to find the card line chain
})
# length of each game copy (s, voice_prep3.py len3.json)
LEN.update({'VO_BUNNY_BS_06': 2.25, 'VO_BUNNY_BS_07': 1.96, 'VO_BUNNY_BS_12': 0.44, 'VO_BUNNY_BS_29': 1.86, 'VO_BUNNY_BS_30': 5.28,
            'VO_BUNNY_BS_32': 0.71, 'VO_BUNNY_BS_33': 2.74, 'VO_BUNNY_BS_34': 2.75, 'VO_BUNNY_BS_35': 1.29, 'VO_BUNNY_BS_36': 2.92,
            'VO_BUNNY_BS_37': 2.09, 'VO_BUNNY_BS_38': 1.05, 'VO_BUNNY_BS_39': 2.68, 'VO_BUNNY_BS_41': 1.89, 'VO_BUNNY_BS_42': 5.24,
            'VO_BUNNY_CO_12': 2.37, 'VO_BUNNY_CO_14': 2.52, 'VO_BUNNY_CO_16': 2.38, 'VO_BUNNY_CO_19': 2.86, 'VO_BUNNY_CO_20': 3.64,
            'VO_BUNNY_CO_21': 4.67, 'VO_BUNNY_EN_00': 6.26, 'VO_BUNNY_EN_04': 3.34, 'VO_BUNNY_M1_04': 2.04, 'VO_BUNNY_M1_06': 2.02,
            'VO_BUNNY_M1_07': 1.68, 'VO_BUNNY_M1_08': 1.62, 'VO_BUNNY_M1_11': 2.27, 'VO_BUNNY_M1_12': 2.39, 'VO_BUNNY_M1_13': 2.5,
            'VO_BUNNY_TU_01': 5.25, 'VO_BUNNY_TU_02': 2.6, 'VO_BUNNY_TU_03': 2.38, 'VO_BUNNY_TU_04': 4.02, 'VO_BUNNY_TU_05': 4.27,
            'VO_BUNNY_TU_06': 3.92, 'VO_BUNNY_TU_07': 3.47, 'VO_BUNNY_TU_08': 1.48, 'VO_BUNNY_TU_09': 3.21, 'VO_BUNNY_TU_10': 2.25,
            'VO_BUNNY_TU_11': 1.75, 'VO_BUNNY_TU_12': 2.85, 'VO_BUNNY_TU_13': 0.8, 'VO_BUNNY_TU_14': 2.32, 'VO_SHADOW_04': 2.99,
            'VO_SHADOW_05': 2.21, 'VO_SHADOW_06': 2.04, 'VO_SHADOW_07': 3.97, 'VO_SHADOW_08': 3.79})
# VoiceForLine: lines whose text comes from a variable or a map value (main card cue, speed-up, tutorial card, squat zone,
# the built laser result). First rule whose words are in the line wins (so the more special words come first).
FOR_LINE = [('같이 점프!', 'VO_BUNNY_M1_06'), ('왼쪽으로!', 'VO_BUNNY_M1_08'), ('오른쪽으로!', 'VO_BUNNY_M1_07'),
            ('머리 조심해', 'VO_BUNNY_M1_04'),
            ('속도 올린다', 'VO_BUNNY_M1_11'), ('호흡 유지', 'VO_BUNNY_M1_12'), ('최고 속도', 'VO_BUNNY_M1_13'),
            ('오른쪽 무릎과 팔꿈치', 'VO_BUNNY_TU_04'), ('왼쪽 무릎과 팔꿈치', 'VO_BUNNY_TU_05'), ('몸을 낮춰 증기', 'VO_BUNNY_TU_06'),
            ('길이 끊겼네', 'VO_BUNNY_TU_07'), ('같이 일어나자', 'VO_BUNNY_TU_10'), ('조금 더 앉아 볼까', 'VO_BUNNY_TU_11'),
            ('2개만 더', 'VO_BUNNY_TU_12'),
            ('2발 피했어', 'VO_BUNNY_BS_33'), ('1발 피했어', 'VO_BUNNY_BS_34'),
            ('잘했어!', 'VO_BUNNY_TU_13')]
OLD_CUE = {'지금이야! 같이 점프!': 'VO_BUNNY_M1_06', '지금이야! 왼쪽으로!': 'VO_BUNNY_M1_08',
           '지금이야! 오른쪽으로!': 'VO_BUNNY_M1_07', '지금이야! 머리 조심해~': 'VO_BUNNY_M1_04'}
OLD_TU14 = '이제 테디와 함께 메인 스테이지로 이동해 보자!'
OLD_SHADOW = {'지금! 받아! 저 녀석한테 던져!': 'VO_SHADOW_04', '또 간다.': 'VO_SHADOW_05', '마지막이야.': 'VO_SHADOW_06',
              '...불량품끼리는 도와야지. 다음에 또 보자.': 'VO_SHADOW_07'}
OLD_08 = ('다음에 또 보자.',)  # 08 subtitle of the first 12/14 build (before the user listened)
TUT_CARD_T = 4.9          # tutorial card subtitle: longest card voice (TU_05 4.27 s) + 0.6
SPEED_LINE_T = 3.1        # speed-up subtitle at least: longest (M1_13 2.5 s) + 0.6
MID_WAIT = 0.8            # squat zone: the 'N개만 더' voice after the count word (하나 .. 열, ~0.7 s)
FAIL_GAP = 6.0            # squat zone: 'more down' voice at most every 6 s
TIP_WAIT = 3.0            # first laser: the long how-to (5.3 s) ends before the first shot lands
STUN23_WAIT = 1.75        # first stun line BS_23 (1.70 s) ends before the attack card and its how-to BS_42

# ---------------- small helpers ----------------
def voice_near(n):
    # (stricter than build_voice.py) the Voice* call right after line n: n ▷ [Get Actor Of Class ▷] Is Valid ▷ Voice*, or
    # n ▷ Voice*. build_voice.py looked 8 steps on, which in TutorialEnd reached the RX_YAY voice of the clear banner
    # 4 s later and re-pointed it (12/14 first run, put back by fix_yay)
    for q in pin(n, 'then', True).list_connected_pins():
        o = q.get_owning_node()
        if T(o).startswith('voice'):
            return o
        if T(o) == 'getactorofclass':
            nx = [r.get_owning_node() for r in pin(o, 'then', True).list_connected_pins()]
            o = nx[0] if len(nx) == 1 else None
        if o is not None and T(o) == 'isvalid':
            for r in pin(o, 'Is Valid', True).list_connected_pins():
                if T(r.get_owning_node()).startswith('voice'):
                    return r.get_owning_node()
    return None
def fix_yay(g):
    # TutorialEnd: the voice after AddToViewport (the clear banner) is RX_YAY
    for n in owned(g, 'TutorialEnd'):
        if T(n) != 'voicebunny':
            continue
        prev = [q.get_owning_node() for q in pin(n, 'execute').list_connected_pins()]
        pp = [q.get_owning_node() for m in prev for q in exec_pin(m).list_connected_pins()]
        if any(T(o) == 'addtoviewport' for o in pp) and 'RX_YAY' not in str(pin(n, 'Voice').get_pin_value()):
            set_obj(n, 'Voice', vp('VO_BUNNY_RX_YAY'))
            L('  TutorialEnd banner voice back to RX_YAY', n.get_name())
def str_of(g, src, x, y):
    # a String pin for src (a Text pin gets To String (Text))
    try:
        ty = str(src.get_pin_type_display_string()).lower()
    except Exception:
        ty = ''
    if 'text' in ty:
        ts = node(g, find_tid(g, 'ToString(Text)', 'ToString(Text)'), x, y)
        link(src, None, ts, 'InText')
        return opin(ts, 'ReturnValue')
    return src
def line_src(n):
    s = pin(n, 'Line').list_connected_pins()
    if len(s) != 1:
        raise RuntimeError('%s Line has %d links' % (n.get_name(), len(s)))
    return s[0]
def fl_call(g, bp, via, src_exec, x, y, line_pin):
    # src_exec ▷ VoiceForLine(Line) of the game manager (ManagerRef or the level's BP_GameManager) -> tail pins
    lp = str_of(g, line_pin, x, y + 420)
    if via == 'mgr':
        v = G(g, 'ManagerRef', x, y + 230)
        c = ext_call(g, 'BPGameManager', 'VoiceForLine', x + 420, y)
        link(v, None, c, 'self')
        link(lp, None, c, 'Line')
        return c, valid_tails(g, src_exec, v, c, x + 120, y)
    ga = node(g, find_tid(g, 'GetActorOfClass', 'Actor|GetActorOfClass'), x, y)
    set_cls(ga, 'ActorClass', GM_PATH + '.BP_GameManager_C')
    link(src_exec, None, ga, 'execute')
    c = ext_call(g, 'BPGameManager', 'VoiceForLine', x + 700, y)
    link(ga, 'ReturnValue', c, 'self')
    link(lp, None, c, 'Line')
    return c, valid_tails(g, P_(ga, 'then'), opin(ga, 'ReturnValue'), c, x + 330, y)
def has_after(n, t, depth=8):
    return [o for o in after(n, depth) if T(o) == t]
def fl_after(bp, g, n, via, line_pin=None, pname='then'):
    # n ▷ VoiceForLine(n's Line) ▷ what n ran before; once
    if has_after(n, 'voiceforline'):
        L('   VoiceForLine after', n.get_name(), '(there)'); return
    lp = line_pin if line_pin is not None else line_src(n)
    x, y = node_xy(n)
    insert_after(g, n, pname, lambda p: fl_call(g, bp, via, p, x + 40, y + 320, lp)[1])
    L('   VoiceForLine after', n.get_name(), T(n))
def set_dur(n, secs):
    setv(n, 'Duration', '%.2f' % secs)
def set_select(n, pname, old_new):
    cur = str(pin(n, pname).get_pin_value())
    for old, voice in old_new.items():
        if cur in (old, LINE[voice]):
            setv(n, pname, LINE[voice])
            return voice
    raise RuntimeError('%s.%s = %s (not a card cue)' % (n.get_name(), pname, cur))
def lines_by_var(nodes, var):
    # ShowLine nodes whose Line comes from Get <var>
    r = []
    for n in nodes:
        if T(n) != 'showline':
            continue
        try:
            s = pin(n, 'Line').list_connected_pins()
        except RuntimeError:
            continue
        if len(s) == 1 and T(s[0].get_owning_node()) == 'get' + var.lower():
            r.append(n)
    return r
def find_var_line(nodes, var, n_expect, where):
    r = lines_by_var(nodes, var)
    if len(r) != n_expect:
        raise RuntimeError('%s: %d ShowLine of %s (want %d)' % (where, len(r), var, n_expect))
    return r
def first_after(n, t, stop=None, depth=10):
    for o in after(n, depth, stop_lines=False):
        if stop and T(o) == stop:
            return None
        if T(o) == t:
            return o
    return None
def delay_node(g, x, y, secs):
    d = node(g, find_tid(g, 'Delay', 'Utilities|FlowControl|Delay'), x, y)
    setv(d, 'Duration', '%.2f' % secs)
    return d

# ---------------- import ----------------
def step_import():
    tasks = []
    for who, names in NEW.items():
        for name in names:
            f = SRC + who + '/' + name + '.wav'
            if not os.path.isfile(f):
                raise RuntimeError('no source ' + f)
            t = unreal.AssetImportTask()
            t.set_editor_property('filename', f)
            t.set_editor_property('destination_path', VO + '/' + who)
            t.set_editor_property('destination_name', name)
            t.set_editor_property('automated', True)
            t.set_editor_property('replace_existing', True)
            t.set_editor_property('save', False)
            tasks.append(t)
    for p in [x.get_editor_property('destination_path') for x in tasks]:
        if '//' in p:
            raise RuntimeError('bad path ' + p)
    AT.import_asset_tasks(tasks)
    sc = unreal.load_asset(SC_VOICE)
    if sc is None:
        raise RuntimeError('no ' + SC_VOICE)
    for t in tasks:
        name = t.get_editor_property('destination_name')
        path = vp(name).split('.')[0]
        w = unreal.load_asset(path)
        if not isinstance(w, unreal.SoundWave):
            raise RuntimeError('not a SoundWave: ' + path)
        w.set_editor_property('sound_class_object', sc)
        w.set_editor_property('looping', False)
        w.set_editor_property('volume', VOICE_VOL)
        EAL.save_asset(path, only_if_is_dirty=False)
        L('  ', path, 'duration %.2f' % w.get_editor_property('duration'))
    L('imported', len(tasks))

# ---------------- gm ----------------
def b_for_line(bp):
    # VoiceForLine(Line): Contains(Line, words) ▷ VoiceBunny(voice), else the next rule (nothing when no rule fits)
    def b(g, en):
        prev, pp, x = en, 'then', 300
        for k, (word, voice) in enumerate(FOR_LINE):
            c = node(g, find_any(g, [('Contains', 'Utilities|String|Contains'), ('Contains', 'String|Contains')]), x, 300)
            link(en, 'Line', c, 'SearchIn'); setv(c, 'Substring', word)
            br = branch(g, prev, pp, opin(c, 'ReturnValue'), x + 260, 0)
            v = own_call(g, bp, 'VoiceBunny', x + 520, -300); set_obj(v, 'Voice', vp(voice))
            link(br, 'then', v, 'execute')
            prev, pp, x = br, 'else', x + 760
    return b
def b_quiet(bp):
    # BunnyQuiet() -> Quiet: Set QuietTmp true ▷ BunnyVoice valid ? Set QuietTmp (not IsPlaying) ▷ Return (Quiet = QuietTmp)
    def b(g, en):
        s0 = SET(g, en, 'then', 'QuietTmp', 250, 0, lit='true')
        v = G(g, 'BunnyVoice', 400, 300)
        vb, ok, no = valid_branch(g, s0, 'then', v, 560, 0)
        ip = BT.create_node(g, 'Audio|Components|Audio|IsPlaying', IP(800, 320), unreal.AudioComponent.static_class())
        if ip is None:
            ip = node(g, find_tid(g, 'IsPlaying', 'Audio'), 800, 320)
        link(G(g, 'BunnyVoice', 620, 420), None, ip, 'self')
        s1 = SET(g, vb, ok, 'QuietTmp', 1100, 0, val=bool_not(g, opin(ip, 'ReturnValue'), 960, 320))
        r = result(g)
        if r is None:
            raise RuntimeError('BunnyQuiet: no return node')
        r.set_node_pos(IP(1450, 0))
        link(s1, 'then', r, 'execute'); link(vb, no, r, 'execute')
        link(G(g, 'QuietTmp', 1250, 260), None, r, 'Quiet')
    return b
def gm3_targets(bp):
    g = fn_graph(bp, 'StartSpeedStep')
    ns = list(BT.find_nodes(g, ''))
    return {'g': g, 'say': by_title(ns, 'say', 1, 'StartSpeedStep')[0]}
def step_gm():
    bp = unreal.load_asset(GM_PATH)
    ensure_var(bp, 'QuietTmp', 'bool')
    snd_fn(bp, 'VoiceForLine', b_for_line(bp), [('Line', 'string')])
    g = fgraph(bp, 'BunnyQuiet', True)
    fparam(g, 'Quiet', 'bool', out=True)
    b_quiet(bp)(g, entry(g))
    BT.compile_blueprint(bp)
    t = gm3_targets(bp)
    g, say = t['g'], t['say']
    # speed-up line: Say (SpeedStepLines[NewStep - 1]) ▷ VoiceForLine (same text); subtitle at least SPEED_LINE_T
    if has_after(say, 'voiceforline'):
        L('  speed step voice there')
    else:
        lp = line_src(say)
        x, y = node_xy(say)
        def b(p):
            c = own_call(g, bp, 'VoiceForLine', x + 60, y + 320)
            link(p, None, c, 'execute'); link(lp, None, c, 'Line')
            return [P_(c, 'then')]
        insert_after(g, say, 'then', b)
        L('  StartSpeedStep Say ▷ VoiceForLine')
    dp = pin(say, 'Duration')
    src = dp.list_connected_pins()
    if len(src) == 1 and T(src[0].get_owning_node()).startswith('max'):
        L('  speed line time: Max there')
    else:
        x, y = node_xy(say)
        mx = node(g, find_any(g, [('Max(Float)', 'Math|Float|Max(Float)'), ('FMax', None), ('Max', 'Float')]), x - 220, y + 420)
        for q in src:
            dp.break_single_pin_link(q)
            link(q, None, mx, 'A')
        setv(mx, 'B', '%.2f' % SPEED_LINE_T)
        link(opin(mx, 'ReturnValue'), None, say, 'Duration')
        L('  speed line time = Max(StepLineTime, %.2f)' % SPEED_LINE_T)
    finish(bp, GM_PATH)

# ---------------- player ----------------
def is_quiet_or(br):
    # a Branch whose condition is (BunnyQuiet.Quiet or ...)
    for q in pin(br, 'Condition').list_connected_pins():
        o = q.get_owning_node()
        if 'or' in T(o):
            for p in pins(o, IN):
                if any(T(r.get_owning_node()) == 'bunnyquiet' for r in p.list_connected_pins()):
                    return True
    return False
def pl3_targets(bp):
    t = {}
    g = fn_graph(bp, 'SayChallengeLine')
    ns = list(BT.find_nodes(g, ''))
    t['scl'] = g
    sels = [n for n in ns if T(n) == 'selectstring']
    cue = []
    for n in sels:
        for pn in ('A', 'B'):
            v = str(pin(n, pn).get_pin_value())
            if v in OLD_CUE or v in [LINE[x] for x in OLD_CUE.values()]:
                cue.append((n, pn))
    if len(cue) != 4:
        raise RuntimeError('SayChallengeLine: %d card cue texts' % len(cue))
    t['cue'] = cue
    t['scl_say'] = by_title(ns, 'say', 1, 'SayChallengeLine')[0]
    t['scl_entry'] = entry(g)
    # the last Branch of the chain after Say (Line == 휴~ 뜨거워라!): its else is free
    br = [n for n in ns if T(n) == 'branch' and any(T(q.get_owning_node()) == 'equalexactly(string)' and
                                                     str(pin(q.get_owning_node(), 'B').get_pin_value()) == LINE['VO_BUNNY_M1_05']
                                                     for q in pin(n, 'Condition').list_connected_pins())]
    if len(br) != 1:
        raise RuntimeError('SayChallengeLine: %d M1_05 Branch' % len(br))
    t['scl_last'] = br[0]
    eg = BT.get_graph(bp, 'EventGraph')
    t['eg'] = eg
    on = owned(eg, 'StartChallenge')
    ev = on[0]
    cl = [n for n in on if T(n) == 'showline' and any(q.get_owning_node() == ev for q in pin(n, 'Line').list_connected_pins())]
    if len(cl) != 1:
        raise RuntimeError('StartChallenge: %d ShowLine of the card line' % len(cl))
    t['tcard'] = cl[0]
    t['warm'] = one_line(owned(eg, 'StartWarmup'), ['출발 전에 태엽을 감자'], 'StartWarmup')
    on = owned(eg, 'PracticeRep')
    t['p_more'] = one_line(on, ['좋아! 한 번 더!'], 'PracticeRep')
    t['p_real'] = one_line(on, ['좋아, 바로 그거야! 이제 실전이야'], 'PracticeRep')
    t['o_start'] = one_line(owned(eg, 'StartObliquePractice'), ['잠깐! 진짜 오블리크 전에'], 'StartObliquePractice')
    t['o_other'] = one_line(owned(eg, 'ObliqueRep'), ['이번엔 반대쪽도'], 'ObliqueRep')
    t['o_end'] = one_line(owned(eg, 'EndObliquePractice'), ['이제 진짜로 해 보자'], 'EndObliquePractice')
    t['tut_end'] = one_line(owned(eg, 'TutorialEnd'), [OLD_TU14, LINE['VO_BUNNY_TU_14']], 'TutorialEnd')
    on = owned(eg, 'Event ActorBeginOverlap')
    st = find_var_line(on, 'StartLine', 2, 'ActorBeginOverlap')
    first = [n for n in st if first_after(n, 'delay', depth=3) is not None and
             [o for o in after(n, 6) if T(o) == 'showline' and '처음이구나' in line_val(o)]]
    if len(first) != 1:
        raise RuntimeError('ActorBeginOverlap: %d first-visit StartLine' % len(first))
    t['z_start1'] = first[0]
    t['z_start2'] = [n for n in st if n != first[0]][0]
    sc = by_title(on, 'setsquatcount', 1, 'ActorBeginOverlap')
    t['z_reset'] = sc[0]
    t['z_down'] = find_var_line(owned(eg, 'SquatDown'), 'DownLine', 1, 'SquatDown')[0]
    t['z_fail'] = find_var_line(owned(eg, 'SquatFail'), 'FailLine', 1, 'SquatFail')[0]
    on = owned(eg, 'SquatUp')
    t['z_mid'] = find_var_line(on, 'MidLine', 1, 'SquatUp')[0]
    t['z_end'] = find_var_line(on, 'EndLine', 1, 'SquatUp')[0]
    t['z_count'] = by_title(on, 'voicecount', 1, 'SquatUp')[0]
    d = first_after(t['z_end'], 'delay', depth=6)
    if d is None:
        raise RuntimeError('SquatUp: no Delay after the EndLine')
    t['z_end_delay'] = d
    return t
def step_player():
    bp = unreal.load_asset(PL_PATH)
    ensure_var(bp, 'DownSaid', 'bool')
    fvar(bp, 'NextFailVoAt')
    BT.compile_blueprint(bp)
    t = pl3_targets(bp)
    # main card cue (Moment 0): texts without 지금이야!, then (Moment == 0) ▷ VoiceForLine(the line)
    for n, pn in t['cue']:
        v = set_select(n, pn, OLD_CUE)
        L('  card cue', n.get_name(), pn, '->', LINE[v])
    g = t['scl']
    last = t['scl_last']
    if pin(last, 'else', True).list_connected_pins():
        L('  card cue voice there')
    else:
        x, y = node_xy(last)
        lp = line_src(t['scl_say'])
        m0 = op(g, 'Equal(==)', pin(t['scl_entry'], 'Moment', True), None, x + 200, y + 600, '0')
        br = branch(g, last, 'else', m0, x + 300, y + 400)
        fl_call(g, bp, 'mgr', P_(br, 'then'), x + 600, y + 400, lp)
        L('  SayChallengeLine ▷ (Moment 0) VoiceForLine')
    eg = t['eg']
    # tutorial card: ShowLine (the trigger's line) ▷ VoiceForLine, subtitle TUT_CARD_T
    set_dur(t['tcard'], TUT_CARD_T)
    fl_after(bp, eg, t['tcard'], 'mgr')
    fix_yay(eg)
    # literal lines + their voice
    for k, voice in [('warm', 'VO_BUNNY_EN_00'), ('p_more', 'VO_BUNNY_TU_08'), ('p_real', 'VO_BUNNY_TU_09'),
                     ('o_start', 'VO_BUNNY_TU_01'), ('o_other', 'VO_BUNNY_TU_02'), ('o_end', 'VO_BUNNY_TU_03'),
                     ('tut_end', 'VO_BUNNY_TU_14')]:
        say_line(bp, eg, t[k], voice, 'mgr')
    # squat zone start (StartLine = 길이 끊겼네... TU_07): first visit waits for it before 이 운동은 처음이구나 (1.7 -> 3.6 s)
    for k in ('z_start1', 'z_start2'):
        set_dur(t[k], sub_t('VO_BUNNY_TU_07'))
        fl_after(bp, eg, t[k], 'mgr')
    delay_at_least(first_after(t['z_start1'], 'delay', depth=8), LEN['VO_BUNNY_TU_07'] + 0.13)
    # zone entry: DownSaid = false (after Set SquatCount)
    zr = t['z_reset']
    nxt = [q.get_owning_node() for q in pin(zr, 'then', True).list_connected_pins()]
    if nxt and T(nxt[0]) == 'setdownsaid':
        L('  zone entry DownSaid reset there')
    else:
        x, y = node_xy(zr)
        insert_after(eg, zr, 'then', lambda p: [P_(SET(eg, p, None, 'DownSaid', x + 60, y + 260, lit='false'), 'then')])
        L('  zone entry ▷ Set DownSaid false')
    # squat down (DownLine = 천천히, 같이 일어나자! TU_10): once per zone visit, not in practice, only when the bunny is quiet
    dn = t['z_down']
    if has_after(dn, 'voiceforline', 10):
        L('  DownLine voice there')
    else:
        x, y = node_xy(dn)
        lp = line_src(dn)
        def b_down(p):
            cond = bool_and(eg, NOT(eg, 'IsPracticing', x + 100, y + 520), NOT(eg, 'DownSaid', x + 100, y + 620), x + 300, y + 560)
            b1 = branch(eg, p, None, cond, x + 400, y + 400)
            mgr = G(eg, 'ManagerRef', x + 560, y + 640)
            q = ext_call(eg, 'BPGameManager', 'BunnyQuiet', x + 900, y + 400)
            link(mgr, None, q, 'self')
            vb, ok, no = valid_branch(eg, b1, 'then', mgr, x + 650, y + 400)
            link(vb, ok, q, 'execute')
            b2 = branch(eg, q, 'then', opin(q, 'Quiet'), x + 1150, y + 400)
            s = SET(eg, b2, 'then', 'DownSaid', x + 1400, y + 400, lit='true')
            c, tails = fl_call(eg, bp, 'mgr', P_(s, 'then'), x + 1650, y + 400, lp)
            return tails + [P_(b1, 'else'), P_(vb, no), P_(b2, 'else')]
        insert_after(eg, dn, 'then', b_down)
        L('  DownLine ▷ (not practice, once, bunny quiet) VoiceForLine')
    set_dur(dn, max(float(str(pin(dn, 'Duration').get_pin_value()) or 0), 1.5))
    # squat fail (FailLine = 조금 더 앉아 볼까? TU_11): at most every FAIL_GAP s
    fl = t['z_fail']
    if has_after(fl, 'voiceforline', 10):
        L('  FailLine voice there')
    else:
        x, y = node_xy(fl)
        lp = line_src(fl)
        def b_fail(p):
            now = opin(node(eg, find_tid(eg, 'GetGameTimeinSeconds', 'GetGameTimeinSeconds'), x + 100, y + 520), 'ReturnValue')
            cond = op(eg, 'Greater(>)', now, G(eg, 'NextFailVoAt', x + 100, y + 640), x + 300, y + 560)
            b1 = branch(eg, p, None, cond, x + 400, y + 400)
            s = SET(eg, b1, 'then', 'NextFailVoAt', x + 650, y + 400, val=op(eg, 'Add', now, None, x + 500, y + 640, str(FAIL_GAP)))
            c, tails = fl_call(eg, bp, 'mgr', P_(s, 'then'), x + 900, y + 400, lp)
            return tails + [P_(b1, 'else')]
        insert_after(eg, fl, 'then', b_fail)
        L('  FailLine ▷ (every %.0f s) VoiceForLine' % FAIL_GAP)
    set_dur(fl, sub_t('VO_BUNNY_TU_11'))
    # MidLine (2개만 더..!! TU_12): after the count word
    md = t['z_mid']
    if has_after(md, 'voiceforline', 10):
        L('  MidLine voice there')
    else:
        x, y = node_xy(md)
        lp = line_src(md)
        def b_mid(p):
            d = delay_node(eg, x + 60, y + 320, MID_WAIT)
            link(p, None, d, 'execute')
            c, tails = fl_call(eg, bp, 'mgr', P_(d, 'then'), x + 360, y + 320, lp)
            return tails
        insert_after(eg, md, 'then', b_mid)
        L('  MidLine ▷ Delay %.1f ▷ VoiceForLine' % MID_WAIT)
    set_dur(md, MID_WAIT + sub_t('VO_BUNNY_TU_12'))
    # rep count (하나 .. 열, 12/14 Play: cut 2개만 더 / 이제 실전이야 / 천천히 at the next rep): a count word only while the
    #   bunny is quiet, the last one (마지막!) always
    vc = t['z_count']
    pv = [q.get_owning_node() for q in pin(vc, 'execute').list_connected_pins()]
    if any(T(o) == 'branch' and is_quiet_or(o) for o in pv):
        L('  count gate there')
    else:
        x, y = node_xy(vc)
        src_n = pin(vc, 'N').list_connected_pins()[0]
        src_t = pin(vc, 'Total').list_connected_pins()[0]
        prev_p = list(pin(vc, 'execute').list_connected_pins())
        nxt_p = list(pin(vc, 'then', True).list_connected_pins())
        for q in prev_p:
            q.break_single_pin_link(pin(vc, 'execute'))
        bq = ext_call(eg, 'BPGameManager', 'BunnyQuiet', x - 700, y - 260)
        link(G(eg, 'ManagerRef', x - 900, y - 60), None, bq, 'self')
        for q in prev_p:
            link(q, None, bq, 'execute')
        cond = bool_or(eg, opin(bq, 'Quiet'), opx(eg, GE, src_n, src_t, x - 500, y + 300), x - 300, y + 200)
        br = branch(eg, bq, 'then', cond, x - 250, y - 260)
        link(br, 'then', vc, 'execute')
        for q in nxt_p:
            link(br, 'else', q, None)
        L('  count word ▷ only when BunnyQuiet or the last rep')
    # EndLine (잘했어! TU_13): after the zone's 1 s wait (마지막! is said first)
    en_, ed = t['z_end'], t['z_end_delay']
    if has_after(ed, 'voiceforline', 4):
        L('  EndLine voice there')
    else:
        fl_after(bp, eg, ed, 'mgr', line_pin=line_src(en_))
    set_dur(en_, float(str(pin(ed, 'Duration').get_pin_value())) + sub_t('VO_BUNNY_TU_13'))
    finish(bp, PL_PATH)

# ---------------- boss ----------------
def is_quiet_gate(n):
    return T(n) == 'branch' and any(T(q.get_owning_node()) == 'bunnyquiet' for q in pin(n, 'Condition').list_connected_pins())
def nag_dedupe(g, nb):
    # the 12/14 second run put a second BunnyQuiet gate in front of the nag (its 'there' check wanted one exec link):
    #   GA ▷ IsValid ▷ BunnyQuiet ▷ Branch ─▷ nag, when the GA itself comes after another such gate -> take the inner one out
    prev = [q.get_owning_node() for q in pin(nb, 'execute').list_connected_pins()]
    gate = [o for o in prev if is_quiet_gate(o)]
    if not gate:
        return
    bq = [q.get_owning_node() for q in pin(gate[0], 'execute').list_connected_pins()]
    iv = [q.get_owning_node() for q in exec_pin(bq[0]).list_connected_pins()] if len(bq) == 1 else []
    ga = [q.get_owning_node() for q in exec_pin(iv[0]).list_connected_pins()] if len(iv) == 1 else []
    if len(ga) != 1 or T(ga[0]) != 'getactorofclass':
        return
    before = [q.get_owning_node() for q in pin(ga[0], 'execute').list_connected_pins()]
    if not any(is_quiet_gate(o) for o in before):
        return
    srcs = list(pin(ga[0], 'execute').list_connected_pins())
    for k in (gate[0], bq[0], iv[0], ga[0]):
        BT.delete_node(k)
    for q in srcs:
        link(q, None, nb, 'execute')
    L('  nag: second BunnyQuiet gate taken out')
def ar3_targets(bp):
    eg = BT.get_graph(bp, 'EventGraph')
    t = {'eg': eg}
    on = owned(eg, 'StartWind')
    t['wind'] = one_line(on, [LINE['VO_BUNNY_BS_06']], 'StartWind')
    t['wind_fail'] = one_line(owned(eg, 'WindFail'), [LINE['VO_BUNNY_BS_29']], 'WindFail')
    on = owned(eg, 'StartLaser')
    t['laser'] = one_line(on, [LINE['VO_BUNNY_BS_07']], 'StartLaser')
    t['laser_tip'] = one_line(on, [LINE['VO_BUNNY_BS_30']], 'StartLaser')
    b = [q.get_owning_node() for q in pin(t['laser'], 'execute').list_connected_pins()]
    if len(b) != 1 or T(b[0]) != 'branch':
        raise RuntimeError('StartLaser: the laser line is not right after a Branch')
    t['laser_branch'] = b[0]
    t['dodge'] = one_line(owned(eg, 'LaserFire'), [LINE['VO_BUNNY_BS_32']], 'LaserFire')
    on = owned(eg, 'LaserEnd')
    t['l_hurt'] = one_line(on, [LINE['VO_BUNNY_BS_35']], 'LaserEnd')
    built = [n for n in on if T(n) == 'say' and pin(n, 'Line').list_connected_pins()]
    if len(built) != 1:
        raise RuntimeError('LaserEnd: %d built Say' % len(built))
    t['l_some'] = built[0]
    t['box'] = one_line(owned(eg, 'BoxBurstFx'), [LINE['VO_BUNNY_BS_36']], 'BoxBurstFx')
    t['landed'] = one_line(owned(eg, 'PartLanded'), [LINE['VO_BUNNY_BS_37']], 'PartLanded')
    t['pick'] = one_line(owned(eg, 'StartPickup'), [LINE['VO_BUNNY_BS_38']], 'StartPickup')
    t['throw'] = one_line(owned(eg, 'StartThrowPhase'), [LINE['VO_BUNNY_BS_39']], 'StartThrowPhase')
    t['eit'] = one_line(owned(eg, 'DoThrow'), [LINE['VO_BUNNY_BS_12']], 'DoThrow')
    t['miss'] = one_line(owned(eg, 'ThrowFail'), [LINE['VO_BUNNY_BS_41']], 'ThrowFail')
    on = owned(eg, 'StartAttackTurn')
    t['tip'] = one_line(on, [LINE['VO_BUNNY_BS_42']], 'StartAttackTurn')
    nag = one_line(on, [LINE['VO_BUNNY_BS_14']], 'StartAttackTurn')
    b = [q.get_owning_node() for q in pin(nag, 'execute').list_connected_pins()]
    if len(b) != 1 or T(b[0]) != 'branch':
        raise RuntimeError('StartAttackTurn: the nag line is not right after a Branch')
    t['nag_branch'] = b[0]
    on = owned(eg, 'StartVentThrow')
    t['vent'] = []
    for n in on:
        if T(n) == 'shadowsay':
            v = line_val(n)
            key = [o for o in OLD_SHADOW if v.endswith('"%s")' % o) or v == o] + [s for s in ('VO_SHADOW_04', 'VO_SHADOW_05', 'VO_SHADOW_06')
                                                                              if LINE[s] in v]
            if not key:
                raise RuntimeError('StartVentThrow: shadow line %s' % v)
            k = key[0]
            t['vent'].append((n, OLD_SHADOW.get(k, k)))
    if sorted(v for _, v in t['vent']) != ['VO_SHADOW_04', 'VO_SHADOW_05', 'VO_SHADOW_05', 'VO_SHADOW_06']:
        raise RuntimeError('StartVentThrow: shadow lines %s' % [v for _, v in t['vent']])
    on = owned(eg, 'DroneDefeated')
    bye = [n for n in on if T(n) == 'shadowsay']
    if len(bye) not in (1, 2):
        raise RuntimeError('DroneDefeated: %d shadow lines' % len(bye))
    def is08(n):
        v = line_val(n)
        return any(v == x or v.endswith('"%s")' % x) for x in (LINE['VO_SHADOW_08'],) + OLD_08)
    t['bye'] = [n for n in bye if not is08(n)]
    if len(t['bye']) != 1:
        raise RuntimeError('DroneDefeated: shadow line 07 not found')
    t['bye'] = t['bye'][0]
    t['bye2'] = [n for n in bye if is08(n)]
    return t
def step_boss():
    bp = unreal.load_asset(AR_PATH)
    t = ar3_targets(bp)
    eg = t['eg']
    # wind: the drone says 바람 모드 가동. (DRONE_03 2.13 s) at the start, the bunny's line came 1.2 s later (over the drone)
    delay_before(eg, t['wind'], round(LEN['VO_DRONE_03'] - 1.2 + 0.05, 2))
    #   the voice only when the player is not squatting yet (Branch (Squatting or Dodging) after the line, else = PlayBlown):
    #   a player already down needs no 'squat!' and keeps the strain voice RX_HOLD
    w = t['wind']
    set_line(w, LINE['VO_BUNNY_BS_06'], sub_t('VO_BUNNY_BS_06'))
    v = voice_near(w)
    if v is not None:
        drop_gm_voice(v)
    br = [q.get_owning_node() for q in pin(w, 'then', True).list_connected_pins()]
    if len(br) != 1 or T(br[0]) != 'branch':
        raise RuntimeError('StartWind: after the line comes %s, not the Squatting Branch' % [T(o) for o in br])
    br = br[0]
    nx = [q.get_owning_node() for q in pin(br, 'else', True).list_connected_pins()]
    if any(T(o) == 'getactorofclass' for o in nx):
        L('   wind voice on the not-squatting path there')
    else:
        x, y = node_xy(br)
        insert_after(eg, br, 'else', lambda p: voice_call(eg, bp, 'gm', 'Bunny', p, x + 40, y + 300, 'VO_BUNNY_BS_06')[1])
        L('   wind line ▷ Branch (Squatting or Dodging) ─else▷ BS_06 ▷ PlayBlown')
    say_line(bp, eg, t['wind_fail'], 'VO_BUNNY_BS_29', 'gm')
    # laser: the drone says 출력 상승. (DRONE_04 1.79 s) at the start -> the bunny's line after it; the first time the long
    #   how-to BS_30 (5.3 s) gets TIP_WAIT more before the drone moves and shoots
    delay_before(eg, t['laser_branch'], round(LEN['VO_DRONE_04'] + 0.05, 2))
    tip = t['laser_tip']
    d = first_after(tip, 'delay', stop='movecomponentto', depth=8)
    if d is not None:
        delay_at_least(d, TIP_WAIT)
    else:
        x, y = node_xy(tip)
        def b_tip(p):
            dd = delay_node(eg, x + 80, y + 260, TIP_WAIT)
            link(p, None, dd, 'execute')
            return [P_(dd, 'then')]
        insert_after(eg, tip, 'then', b_tip)
        L('  laser how-to ▷ Delay %.1f ▷ move' % TIP_WAIT)
    say_line(bp, eg, tip, 'VO_BUNNY_BS_30', 'gm')
    say_line(bp, eg, t['laser'], 'VO_BUNNY_BS_07', 'gm')
    say_line(bp, eg, t['dodge'], 'VO_BUNNY_BS_32', 'gm')
    say_line(bp, eg, t['l_hurt'], 'VO_BUNNY_BS_35', 'gm')
    ls = t['l_some']
    set_dur(ls, max(LEN['VO_BUNNY_BS_33'], LEN['VO_BUNNY_BS_34']) + 0.6)
    fl_after(bp, eg, ls, 'gm')
    for k, v in [('box', 'VO_BUNNY_BS_36'), ('landed', 'VO_BUNNY_BS_37'), ('pick', 'VO_BUNNY_BS_38'), ('throw', 'VO_BUNNY_BS_39'),
                 ('eit', 'VO_BUNNY_BS_12'), ('miss', 'VO_BUNNY_BS_41'), ('tip', 'VO_BUNNY_BS_42')]:
        say_line(bp, eg, t[k], v, 'gm')
    # first stun: the round line BS_23 (멈췄다! 지금이야! 1.70 s) now runs into the attack how-to BS_42 (Play 12/14: cut 0.4 s
    #   before its end) -> its wait before the attack card (build_voice2 STUN_WAIT 1.3) = the whole line
    for v in [n for n in owned(eg, 'PartHit') if T(n) == 'voicebunny' and 'BS_23' in str(pin(n, 'Voice').get_pin_value())]:
        nx = [q.get_owning_node() for q in pin(v, 'then', True).list_connected_pins()]
        if len(nx) == 1 and T(nx[0]) == 'delay':
            delay_at_least(nx[0], STUN23_WAIT)
        else:
            raise RuntimeError('PartHit: no Delay after the BS_23 voice (%s)' % [T(o) for o in nx])
    # attack tip (5.2 s): the nag 지금이야! 공격해! 2.2 s later only when the bunny is quiet
    nb = t['nag_branch']
    nag_dedupe(eg, nb)
    prev = [q.get_owning_node() for q in pin(nb, 'execute').list_connected_pins()]
    if any(is_quiet_gate(o) for o in prev):
        L('  nag gate there')
    else:
        x, y = node_xy(nb)
        def b_nag(prev_pins):
            ga = node(eg, find_tid(eg, 'GetActorOfClass', 'Actor|GetActorOfClass'), x - 1200, y + 300)
            set_cls(ga, 'ActorClass', GM_PATH + '.BP_GameManager_C')
            for q in prev_pins:
                link(q, None, ga, 'execute')
            q_ = ext_call(eg, 'BPGameManager', 'BunnyQuiet', x - 600, y + 300)
            link(ga, 'ReturnValue', q_, 'self')
            vb, ok, no = valid_branch(eg, P_(ga, 'then'), None, opin(ga, 'ReturnValue'), x - 900, y + 300)
            link(vb, ok, q_, 'execute')
            b2 = branch(eg, q_, 'then', opin(q_, 'Quiet'), x - 300, y + 300)
            return [P_(b2, 'then'), P_(vb, no)]
        insert_before(eg, nb, b_nag)
        L('  attack nag ▷ only when BunnyQuiet')
    # shadow at the vent: 04 / 05 (twice) / 06, texts as recorded
    for n, v in t['vent']:
        set_line(n, LINE[v], sub_t(v))
        voice_after(bp, eg, n, v, 'gm', 'Shadow')
    # shadow at the end: 07 "...불량품끼리는 도와야지. 됐어. 가." then 08 "다음에 또 보자. 그때까지 버티든가." (two files)
    bye = t['bye']
    set_line(bye, LINE['VO_SHADOW_07'], LEN['VO_SHADOW_07'] + 0.15)
    voice_after(bp, eg, bye, 'VO_SHADOW_07', 'gm', 'Shadow')
    tail_delay = first_after(bye, 'delay', depth=8)
    if tail_delay is None:
        raise RuntimeError('DroneDefeated: no Delay after the shadow line')
    if t['bye2']:
        b2 = t['bye2'][0]
        set_line(b2, LINE['VO_SHADOW_08'], sub_t('VO_SHADOW_08'))
        voice_after(bp, eg, b2, 'VO_SHADOW_08', 'gm', 'Shadow')
        tail_delay = first_after(b2, 'delay', depth=8)
        L('  shadow 08 there')
    else:
        x, y = node_xy(tail_delay)
        def b_bye(prev_pins):
            d0 = delay_node(eg, x, y + 300, LEN['VO_SHADOW_07'] + 0.1)
            for q in prev_pins:
                link(q, None, d0, 'execute')
            ss = own_call(eg, bp, 'ShadowSay', x + 300, y + 300)
            link(d0, 'then', ss, 'execute')
            set_line(ss, LINE['VO_SHADOW_08'], sub_t('VO_SHADOW_08'))
            c, tails = voice_call(eg, bp, 'gm', 'Shadow', P_(ss, 'then'), x + 650, y + 300, 'VO_SHADOW_08')
            return tails
        insert_before(eg, tail_delay, b_bye)
        L('  shadow 07 ▷ Delay ▷ ShadowSay 08 ▷ VoiceShadow 08 ▷ the old wait')
    setv(tail_delay, 'Duration', '%.2f' % (LEN['VO_SHADOW_08'] + 0.2))
    finish(bp, AR_PATH)

# ---------------- wake ----------------
def step_wake():
    bp = unreal.load_asset(WB_PATH)
    g = fn_graph(bp, 'StartWait')
    n = one_line(list(BT.find_nodes(g, '')), [LINE['VO_BUNNY_EN_04']], 'StartWait')
    voice_after(bp, g, n, 'VO_BUNNY_EN_04', 'gm')
    finish(bp, WB_PATH)

# ---------------- home ----------------
CUE_VOICE = ['VO_BUNNY_CO_05', 'VO_BUNNY_CO_12', 'VO_BUNNY_CO_14', 'VO_BUNNY_CO_16', 'VO_BUNNY_CO_19', 'VO_BUNNY_CO_20', 'VO_BUNNY_CO_21']
def step_home():
    bp = unreal.load_asset(MGRP)
    def b_cue(g, en):
        # CurEx (ExNames 0 스쿼트 · 1 점프 스쿼트 · 2 런지 · 3 오블리크 · 4 와이드 스쿼트 · 5 사이드 런지 · 6 크로스 크런치) -> its cue voice
        prev, pp, x = en, 'then', 200
        for k, v in enumerate(CUE_VOICE):
            br = branch(g, prev, pp, op(g, 'Equal(==)', G(g, 'CurEx', x, 300), None, x + 160, 300, str(k)), x + 300, 0)
            c = own_call(g, bp, 'VoiceBunny', x + 600, -260); set_obj(c, 'Voice', vp(v)); link(br, 'then', c, 'execute')
            prev, pp, x = br, 'else', x + 700
    snd_fn(bp, 'Vo_Cue', b_cue)
    finish(bp, MGRP)

# ---------------- check ----------------
def step_check():
    for who, names in NEW.items():
        for name in names:
            path = vp(name).split('.')[0]
            ok = EAL.does_asset_exist(path)
            src = os.path.isfile(SRC + who + '/' + name + '.wav')
            L('  check asset', name, 'in UE' if ok else 'NOT in UE', '/ source' if src else '/ NO source')
    for nm, path, fn in [('gm', GM_PATH, gm3_targets), ('player', PL_PATH, pl3_targets), ('boss', AR_PATH, ar3_targets)]:
        try:
            t = fn(unreal.load_asset(path))
        except Exception as ex:
            L('  check', nm, 'FAILED', str(ex)); continue
        for k, v in t.items():
            if k in ('g', 'eg', 'scl'):
                continue
            for n in (v if isinstance(v, list) else [v]):
                if isinstance(n, tuple):
                    n = n[0]
                if n is None:
                    L('  check', nm, k, 'None'); continue
                L('  check', nm, k, n.get_name(), T(n), line_val(n)[:40])
    wb = unreal.load_asset(WB_PATH)
    try:
        n = one_line(list(BT.find_nodes(fn_graph(wb, 'StartWait'), '')), [LINE['VO_BUNNY_EN_04']], 'StartWait')
        L('  check wake', n.get_name(), line_val(n)[:40])
    except Exception as ex:
        L('  check wake FAILED', str(ex))

try:
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    L('map', w, 'steps', P['steps'])
    for s in P['steps']:
        if s in ('gm', 'player', 'boss', 'wake') and w != 'L_Home':
            raise RuntimeError('open L_Home first for ' + s)
        if s == 'home' and w != 'L_JellyRoom':
            raise RuntimeError('open L_JellyRoom first for home')
        L('step', s)
        {'check': step_check, 'import': step_import, 'gm': step_gm, 'player': step_player, 'boss': step_boss, 'wake': step_wake,
         'home': step_home}[s]()
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
