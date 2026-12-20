# build_voice2.py - the 12/05 voices of the planning team (2026-12-06, HANDOFF 32)
#  25 files (bunny 21 = 17 new + 4 re-recorded, shadow 3, drone 1) -> UE assets + where they play.
#  Source WAVs: Saved/SoundSource/VOICE/<BUNNY|DRONE|SHADOW>/*.wav (not in git), made by voice_prep2.py.
#  Uses the helpers of build_voice.py (run with no steps). Every step can run again: assets are re-imported in place, the
#  Vo* functions are rebuilt, line texts / waits are set again and each voice is put in once.
#  steps (P['steps'], default all but 'check'):
#   'check'   read only: logs every node the other steps change (run this first) and the assets
#   'import'  the 25 WAVs -> /Game/_Jelly/Sound/VOICE/<BUNNY|DRONE|SHADOW>/<name> (SC_Voice, volume 1.4, no loop)
#   'gm'      BP_GameManager: VoiceShadow(Voice) (like VoiceBunny / VoiceDrone, variable ShadowVoice)
#   'boss'    BP_BossArena: intro BS_17 / BS_18 / BS_19 / BS_20, shadow meeting SHADOW_01 BS_21 SHADOW_02 BS_22 SHADOW_03,
#             vent round 2 BS_24, drone hit (after the drone's line) BS_23 / BS_25 / BS_26 by RoundKind, attack cue BS_14,
#             end of a laser round DRONE_10, thanks BS_27 (its 2nd half = the 지금이야 뛰어 line)
#   'stunwait' (12/06) BP_BossArena PartHit: the attack card waits until the bunny's round line is almost said (STUN_WAIT)
#   'player'  BP_Player.SayChallengeLine: squat success line = M1_05 (휴~ 뜨거워라!) + its voice
#   'home'    BP_HomeManager: calibration line CO_10 (Vo_Calib), exercise done CO_11 squat / CO_13 jump squat / CO_15 lunge
#             (others CO_08 as before)
#  BP steps: run them in a map where that BP is not placed (boss / stunwait / gm / player: L_Home, home: L_JellyRoom), not in Play.
#   py P={'steps':['check']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_voice2.py',encoding='utf-8').read())
#  Log 'CLAUDE| VO2'
import unreal, traceback, os, re
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
try:
    P2 = P
except NameError:
    P2 = {}
P = {'steps': []}
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/build_voice.py', encoding='utf-8').read(), globals())
P = P2
P.setdefault('steps', ['import', 'gm', 'boss', 'stunwait', 'player', 'home'])
def L(*a):
    unreal.log('CLAUDE| VO2 ' + ' '.join(str(x) for x in a))
LINE_T = ('say', 'talk', 'showline', 'shadowsay')     # a shadow line is a line too (after() stops there)
def vp(name):
    who = 'DRONE' if name.startswith('VO_DRONE') else ('SHADOW' if name.startswith('VO_SHADOW') else 'BUNNY')
    return '%s/%s/%s.%s' % (VO, who, name, name)
NEW = {
    'BUNNY': ['VO_BUNNY_BS_14', 'VO_BUNNY_BS_17', 'VO_BUNNY_BS_18', 'VO_BUNNY_BS_19', 'VO_BUNNY_BS_20', 'VO_BUNNY_BS_21',
              'VO_BUNNY_BS_22', 'VO_BUNNY_BS_23', 'VO_BUNNY_BS_24', 'VO_BUNNY_BS_25', 'VO_BUNNY_BS_26', 'VO_BUNNY_BS_27',
              'VO_BUNNY_CO_03', 'VO_BUNNY_CO_07_05', 'VO_BUNNY_CO_10', 'VO_BUNNY_CO_11', 'VO_BUNNY_CO_13', 'VO_BUNNY_CO_15',
              'VO_BUNNY_M1_05', 'VO_BUNNY_S2_01', 'VO_BUNNY_S2_04'],
    'SHADOW': ['VO_SHADOW_01', 'VO_SHADOW_02', 'VO_SHADOW_03'],
    'DRONE': ['VO_DRONE_10'],
}
# the lines as recorded (subtitle = recording)
LINE.update({
    'VO_BUNNY_BS_14': '지금이야! 공격해!',
    'VO_BUNNY_BS_17': '너무 고생했어! 덕분에 안전하게 도착했다!',
    'VO_BUNNY_BS_18': '이제 저 문으로 나가자.',
    'VO_BUNNY_BS_19': '으아앗!',
    'VO_BUNNY_BS_20': '빨리 드론을 피해서 문으로 탈출하자!',
    'VO_BUNNY_BS_21': '으앗! 누, 누구야?!',
    'VO_BUNNY_BS_22': '그럼 어떡해?!',
    'VO_BUNNY_BS_23': '멈췄다! 지금이야!',
    'VO_BUNNY_BS_24': '아까 그거 너지?',
    'VO_BUNNY_BS_25': '통했어!',
    'VO_BUNNY_BS_26': '지금이야!',
    'VO_BUNNY_BS_27': '고마워! 지금이야 뛰어!',
    'VO_BUNNY_CO_10': '카메라 앞에서 3초만 가만히 있어!',
    'VO_BUNNY_M1_05': '휴~ 뜨거워라!',
    'VO_SHADOW_01': '...야, 토끼.',
    'VO_SHADOW_02': '그 드론, 그냥 피하기만 해선 못 이겨.',
    'VO_SHADOW_03': '...기다려.',
    'VO_DRONE_10': '출력 과부하.',
})
# length of each game copy (s, voice_prep2.py)
LEN.update({'VO_BUNNY_BS_14': 1.54, 'VO_BUNNY_BS_17': 3.79, 'VO_BUNNY_BS_18': 1.64, 'VO_BUNNY_BS_19': 0.69,
            'VO_BUNNY_BS_20': 2.90, 'VO_BUNNY_BS_21': 1.62, 'VO_BUNNY_BS_22': 1.33, 'VO_BUNNY_BS_23': 1.70,
            'VO_BUNNY_BS_24': 1.59, 'VO_BUNNY_BS_25': 0.78, 'VO_BUNNY_BS_26': 0.68, 'VO_BUNNY_BS_27': 2.58,
            'VO_BUNNY_CO_03': 1.83, 'VO_BUNNY_CO_10': 2.71, 'VO_BUNNY_CO_11': 1.93, 'VO_BUNNY_CO_13': 2.34,
            'VO_BUNNY_CO_15': 1.81, 'VO_BUNNY_M1_05': 1.75, 'VO_SHADOW_01': 1.35, 'VO_SHADOW_02': 3.14,
            'VO_SHADOW_03': 0.96, 'VO_DRONE_10': 1.97})
BS_27_SPLIT = 1.02            # BS_27: "고마워!" 0 .. 0.9 s, "지금이야 뛰어!" from 1.02 s (= the ExitSequence line)
OLD_FIX = '휴~ 안 뜨거웠다!'   # SayChallengeLine squat success, before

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
def step_gm():
    bp = unreal.load_asset(GM_PATH)
    ensure_var(bp, 'ShadowVoice', 'obj', unreal.AudioComponent)
    snd_fn(bp, 'VoiceShadow', b_voice('ShadowVoice'), VOICE_P)
    finish(bp, GM_PATH)
    L('  GM VoiceShadow')

# ---------------- boss ----------------
def ar2_targets(bp):
    eg = BT.get_graph(bp, 'EventGraph')
    t = {}
    on = owned(eg, 'StartIntro')
    t['i_thanks'] = one_line(on, ['너무 고생했어'], 'StartIntro')
    t['i_door'] = one_line(on, ['이제 저 문으로 나가'], 'StartIntro')
    t['i_scream'] = one_line(on, ['으앗!', '으아앗!'], 'StartIntro')
    t['i_run'] = one_line(on, ['너, 너무 커', '빨리 드론을 피해서'], 'StartIntro')
    on = owned(eg, 'ShadowIntro')
    t['s1'] = one_line(on, ['...야, 토끼.'], 'ShadowIntro')
    t['s_who'] = one_line(on, ['누, 누구야'], 'ShadowIntro')
    t['s2'] = one_line(on, ['그 드론, 그냥 피하기만'], 'ShadowIntro')
    t['s_how'] = one_line(on, ['그럼 어떡해'], 'ShadowIntro')
    t['s3'] = one_line(on, ['...기다려.'], 'ShadowIntro')
    t['v_you'] = one_line(owned(eg, 'StartVentThrow'), ['아까 그거 너지'], 'StartVentThrow')
    on = owned(eg, 'PartHit')
    t['stun'] = by_title(on, 'say', 1, 'PartHit')[0]
    t['cue'] = one_line(owned(eg, 'StartAttackTurn'), ['지금이야! 스쿼트로 때리자!', LINE['VO_BUNNY_BS_14']], 'StartAttackTurn')
    on = owned(eg, 'LaserEnd')
    t['l_result'] = by_title(on, 'showresult', 1, 'LaserEnd')[0]
    t['l_ok'] = one_line(on, ['휴~ 버텼다!'], 'LaserEnd')
    t['l_over'] = lines_in(on, [LINE['VO_DRONE_10']])
    t['thanks'] = one_line(owned(eg, 'DroneDefeated'), ['고마워!'], 'DroneDefeated')
    return t
def shadow_line(bp, g, n, voice):
    setv(n, 'Duration', '%.2f' % sub_t(voice))
    return voice_after(bp, g, n, voice, 'gm', 'Shadow')
def set_delay(d, secs):
    cur = str(pin(d, 'Duration').get_pin_value())
    setv(d, 'Duration', '%.2f' % secs)
    L('   delay', d.get_name(), cur, '->', '%.2f' % secs)
def step_boss():
    bp = unreal.load_asset(AR_PATH)
    t = ar2_targets(bp)
    eg = BT.get_graph(bp, 'EventGraph')
    D = 'Drone'
    # intro (TalkCamOn): BS_17 (a longer wait), BS_18 (the drone comes in at its end), scream BS_19, BS_20 (wait 4.9 -> 3.4)
    say_line(bp, eg, t['i_thanks'], 'VO_BUNNY_BS_17', 'gm')
    delay_at_least(next_of(t['i_thanks'], 'delay'), 3.95)
    say_line(bp, eg, t['i_door'], 'VO_BUNNY_BS_18', 'gm')
    delay_at_least(next_of(t['i_door'], 'delay'), 1.45)
    say_line(bp, eg, t['i_scream'], 'VO_BUNNY_BS_19', 'gm')
    say_line(bp, eg, t['i_run'], 'VO_BUNNY_BS_20', 'gm')
    set_delay(next_of(t['i_run'], 'delay'), 3.4)
    # shadow meeting: shadow 01, bunny BS_21, shadow 02 (the wait after it 2.7 -> 3.3), bunny BS_22, shadow 03
    shadow_line(bp, eg, t['s1'], 'VO_SHADOW_01')
    say_line(bp, eg, t['s_who'], 'VO_BUNNY_BS_21', 'gm')
    shadow_line(bp, eg, t['s2'], 'VO_SHADOW_02')
    delay_at_least(next_of(t['s2'], 'delay'), 3.3)
    say_line(bp, eg, t['s_how'], 'VO_BUNNY_BS_22', 'gm')
    shadow_line(bp, eg, t['s3'], 'VO_SHADOW_03')
    # vent round 2: BS_24
    say_line(bp, eg, t['v_you'], 'VO_BUNNY_BS_24', 'gm')
    # the part hits the drone: the drone says DRONE_07 (4 s) first, then the bunny's round line (2.8 s more before it)
    #   + its voice by RoundKind: 0 BS_23 멈췄다! 지금이야! / 2 BS_26 지금이야! / else BS_25 통했어! (= StunLines)
    st = t['stun']
    delay_before(eg, st, 2.8)
    setv(st, 'Duration', '%.2f' % sub_t('VO_BUNNY_BS_23'))
    if [o for o in after(st, 6) if T(o) == 'voicebunny']:
        L('  PartHit round voices there')
    else:
        x, y = node_xy(st)
        def b(p):
            rk0 = op(eg, 'Equal(==)', G(eg, 'RoundKind', x + 100, y + 700), None, x + 300, y + 700, '0')
            b1 = branch(eg, p, None, rk0, x + 500, y + 300)
            c1, t1 = voice_call(eg, bp, 'gm', 'Bunny', P_(b1, 'then'), x + 800, y + 200, 'VO_BUNNY_BS_23')
            rk2 = op(eg, 'Equal(==)', G(eg, 'RoundKind', x + 500, y + 1000), None, x + 700, y + 1000, '2')
            b2 = branch(eg, b1, 'else', rk2, x + 900, y + 700)
            c2, t2 = voice_call(eg, bp, 'gm', 'Bunny', P_(b2, 'then'), x + 1200, y + 600, 'VO_BUNNY_BS_26')
            c3, t3 = voice_call(eg, bp, 'gm', 'Bunny', P_(b2, 'else'), x + 1200, y + 1100, 'VO_BUNNY_BS_25')
            return t1 + t2 + t3
        insert_after(eg, st, 'then', b)
        L('  PartHit ▷ wait 2.8 ▷ round line ▷ RoundKind 0 BS_23 / 2 BS_26 / else BS_25')
    # attack cue: BS_14 (the action card still says 스쿼트로 펀치)
    say_line(bp, eg, t['cue'], 'VO_BUNNY_BS_14', 'gm')
    # end of a laser round: drone DRONE_10 출력 과부하. (where the old box round had this line), 2 s later the result +
    #   the bunny's line, the vent 2.4 s after that (BS_02 is not cut by the next bunny line)
    if t['l_over']:
        talk = t['l_over'][0]
        L('  LaserEnd DRONE_10 there')
    else:
        x, y = node_xy(t['l_result'])
        box = {}
        def b2_(prev):
            n = drone_talk(eg, x - 200, y + 400, 'VO_DRONE_10')
            for q in prev:
                link(q, None, n, 'execute')
            box['n'] = n
            return [P_(n, 'then')]
        insert_before(eg, t['l_result'], b2_)
        talk = box['n']
        L('  LaserEnd ▷ Talk DRONE_10 ▷ ShowResult')
    set_line(talk, LINE['VO_DRONE_10'], sub_t('VO_DRONE_10'))
    voice_after(bp, eg, talk, 'VO_DRONE_10', 'gm', D)
    delay_before(eg, t['l_result'], 2.0)
    delay_at_least(next_of(t['l_ok'], 'delay'), 2.4)
    # thanks: BS_27 "고마워! 지금이야 뛰어!", the subtitle 고마워! first, ExitSequence's 지금이야 뛰어!! when that half starts
    set_line(t['thanks'], '고마워!', 1.15)
    voice_after(bp, eg, t['thanks'], 'VO_BUNNY_BS_27', 'gm')
    set_delay(next_of(t['thanks'], 'delay'), BS_27_SPLIT)
    finish(bp, AR_PATH)

# ---------------- player ----------------
def feeders(n, depth=4):
    out, front = [], [n]
    for _ in range(depth):
        nxt = []
        for m in front:
            for p in pins(m, IN):
                if is_exec(p):
                    continue
                for q in p.list_connected_pins():
                    o = q.get_owning_node()
                    if not has_exec(o):
                        out.append(o); nxt.append(o)
        front = nxt
    return out
def voice_of(n):
    try:
        return str(pin(n, 'Voice').get_pin_value())
    except RuntimeError:
        return ''
def pl2_targets(bp):
    g = fn_graph(bp, 'SayChallengeLine')
    ns = list(BT.find_nodes(g, ''))
    t = {'g': g}
    t['sel'] = [n for n in ns if T(n) == 'selectstring' and str(pin(n, 'B').get_pin_value()) in (OLD_FIX, LINE['VO_BUNNY_M1_05'])]
    if len(t['sel']) != 1:
        raise RuntimeError('SayChallengeLine: %d Select String with %s' % (len(t['sel']), OLD_FIX))
    t['sel'] = t['sel'][0]
    t['say'] = by_title(ns, 'say', 1, 'SayChallengeLine')[0]
    t['jump'] = [n for n in ns if T(n) == 'branch' and any(T(f) == 'startswith' and 'jumpsquat' in str(pin(f, 'InPrefix').get_pin_value())
                                                       for f in feeders(n))]
    if len(t['jump']) != 1:
        raise RuntimeError('SayChallengeLine: %d jump-squat Branch' % len(t['jump']))
    t['jump'] = t['jump'][0]
    t['m1_05'] = [n for n in ns if T(n) == 'voicebunny' and 'M1_05' in voice_of(n)]
    return t
def step_player():
    bp = unreal.load_asset(PL_PATH)
    t = pl2_targets(bp)
    g = t['g']
    setv(t['sel'], 'B', LINE['VO_BUNNY_M1_05'])
    if t['m1_05']:
        L('  SayChallengeLine M1_05 there')
    else:
        src = pin(t['say'], 'Line').list_connected_pins()
        if len(src) != 1:
            raise RuntimeError('Say.Line has %d links' % len(src))
        x, y = node_xy(t['jump'])
        def b(p):
            br = branch(g, p, None, str_is(g, src[0], LINE['VO_BUNNY_M1_05'], x + 200, y + 700), x + 300, y + 500)
            c, tails = voice_call(g, bp, 'mgr', 'Bunny', P_(br, 'then'), x + 600, y + 500, 'VO_BUNNY_M1_05')
            return tails
        insert_after(g, t['jump'], 'else', b)
        L('  SayChallengeLine ▷ (line == 휴~ 뜨거워라!) M1_05')
    finish(bp, PL_PATH)

# ---------------- home ----------------
def hm2_targets(bp):
    t = {}
    g = fn_graph(bp, 'ResetSession')
    s = [n for n in by_title(list(BT.find_nodes(g, '')), 'settrainline', None) if '카메라 앞에서' in str(pin(n, 'TrainLine').get_pin_value())]
    if len(s) != 1:
        raise RuntimeError('ResetSession: %d Set TrainLine 카메라' % len(s))
    t['calib'] = s[0]
    return t
def step_home():
    bp = unreal.load_asset(MGR_PATH)
    t = hm2_targets(bp)
    def b_one(voice):
        def b(g, en):
            c = own_call(g, bp, 'VoiceBunny', 300, 0); link(en, 'then', c, 'execute'); set_obj(c, 'Voice', vp(voice))
        return b
    snd_fn(bp, 'Vo_Calib', b_one('VO_BUNNY_CO_10'))
    def b_ex(g, en):
        # CurEx (ExNames 0 스쿼트 · 1 점프 스쿼트 · 2 런지) -> CO_11 / CO_13 / CO_15, other exercises CO_08
        prev, pp, x = en, 'then', 200
        for k, v in enumerate(['VO_BUNNY_CO_11', 'VO_BUNNY_CO_13', 'VO_BUNNY_CO_15']):
            br = branch(g, prev, pp, op(g, 'Equal(==)', G(g, 'CurEx', x, 300), None, x + 160, 300, str(k)), x + 300, 0)
            c = own_call(g, bp, 'VoiceBunny', x + 600, -260); set_obj(c, 'Voice', vp(v)); link(br, 'then', c, 'execute')
            prev, pp, x = br, 'else', x + 700
        c = own_call(g, bp, 'VoiceBunny', x + 300, 0); set_obj(c, 'Voice', vp('VO_BUNNY_CO_08')); link(prev, pp, c, 'execute')
    snd_fn(bp, 'Vo_ExDone', b_ex)
    BT.compile_blueprint(bp)
    t = hm2_targets(bp)
    setv(t['calib'], 'TrainLine', LINE['VO_BUNNY_CO_10'])
    g = fn_graph(bp, 'ResetSession')
    hook_after(bp, g, t['calib'], 'then', 'Vo_Calib')
    finish(bp, MGR_PATH)

# ---------------- stunwait (12/06) ----------------
# PartHit used to start the bunny's round line (BS_23 / BS_26 / BS_25) and the attack card (Set StunMode 2 > StartAttackTurn)
# in the same frame, so a squat right away played the punch voice "얍!" over it (Play recording p32: BS_23 cut after 0.01 s,
# BS_25 after 0.46 s). Now VoiceBunny ▷ Delay (STUN_WAIT) ▷ Set StunMode: the card comes while the line ends (line − ~0.4 s,
# a real squat takes more than that).
STUN_WAIT = {'VO_BUNNY_BS_23': 1.3, 'VO_BUNNY_BS_26': 0.3, 'VO_BUNNY_BS_25': 0.4}
def step_stunwait():
    bp = unreal.load_asset(AR_PATH)
    eg = BT.get_graph(bp, 'EventGraph')
    vs = [n for n in owned(eg, 'PartHit') if T(n) == 'voicebunny']
    done = []
    for v in vs:
        key = [k for k in STUN_WAIT if k in voice_of(v)]
        if not key:
            continue
        secs = STUN_WAIT[key[0]]
        nxt = [q.get_owning_node() for q in P_(v, 'then').list_connected_pins()]
        if len(nxt) == 1 and T(nxt[0]) == 'delay':
            set_delay(nxt[0], secs); done.append(key[0]); continue
        if len(nxt) != 1 or T(nxt[0]) != 'setstunmode':
            raise RuntimeError('PartHit: after %s comes %s, not Set StunMode' % (key[0], [T(o) for o in nxt]))
        x, y = node_xy(v)
        def b(p, secs=secs, x=x, y=y):
            d = node(eg, find_tid(eg, 'Delay', 'Utilities|FlowControl|Delay'), x + 350, y + 160)
            link(p, None, d, 'execute')
            setv(d, 'Duration', '%.2f' % secs)
            return [P_(d, 'then')]
        insert_after(eg, v, 'then', b)
        L('   delay', secs, 'after', v.get_name(), key[0])
        done.append(key[0])
    if sorted(done) != sorted(STUN_WAIT):
        raise RuntimeError('PartHit voices found: %s' % done)
    finish(bp, AR_PATH)
    L('  PartHit ▷ voice ▷ Delay', STUN_WAIT, '▷ Set StunMode 2')

# ---------------- check ----------------
def step_check():
    for who, names in NEW.items():
        for name in names:
            path = vp(name).split('.')[0]
            ok = EAL.does_asset_exist(path)
            src = os.path.isfile(SRC + who + '/' + name + '.wav')
            L('  check asset', name, 'in UE' if ok else 'NOT in UE', '/ source' if src else '/ NO source')
    for nm, path, fn in [('boss', AR_PATH, ar2_targets), ('player', PL_PATH, pl2_targets), ('home', MGR_PATH, hm2_targets)]:
        t = fn(unreal.load_asset(path))
        for k, v in t.items():
            if k == 'g':
                continue
            for n in (v if isinstance(v, list) else [v]):
                L('  check', nm, k, n.get_name(), T(n), line_val(n)[:50])
    gm = unreal.load_asset(GM_PATH)
    L('  check GM VoiceShadow', 'VoiceShadow' in [x.get_name() for x in BT.list_graphs(gm)])

try:
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    L('map', w, 'steps', P['steps'])
    for s in P['steps']:
        if s in ('gm', 'boss', 'stunwait', 'player') and w != 'L_Home':
            raise RuntimeError('open L_Home first for ' + s)
        if s == 'home' and w != 'L_JellyRoom':
            raise RuntimeError('open L_JellyRoom first for home')
        L('step', s)
        {'check': step_check, 'import': step_import, 'gm': step_gm, 'boss': step_boss, 'stunwait': step_stunwait, 'player': step_player,
         'home': step_home}[s]()
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
