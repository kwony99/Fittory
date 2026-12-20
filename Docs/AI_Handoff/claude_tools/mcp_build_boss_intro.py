# mcp_build_boss_intro.py - built the BP_BossArena StartIntro graph (2026-11-17, HANDOFF.md 14-11)
# Record only: send the whole text as the script of editor_toolset.toolsets.programmatic.ProgrammaticToolset.execute_tool_script.
# Running it again adds a second copy of every node (add_event returns the existing StartIntro, so its exec pin would get two links).
# It took more than 80 s on 11/17 (the MCP call timed out but the editor finished it) -> check with find_nodes before re-sending anything.
# Useful as a reference for node type ids and pin names (Class|BPBunny|..., Class|BPDrone|..., Components|MoveComponentTo ...).
import json
BT = 'editor_toolset.toolsets.blueprint.BlueprintTools.'
BPP = '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena'
BP = {'refPath': BPP}
EG = BPP + ':EventGraph'
ALL = []
LOG = []
X = [400]
L1 = '너무 고생했어! 덕분에 안전하게 도착했다!'
L2 = '이제 저 문으로 나가..'
L3 = '불량품 탈출 감지. 제거모드 시작'
L4 = '으아아아아악'
L5 = '드론을 피해 문으로 탈출하자!'
DELAY = 'Utilities|FlowControl|Delay'

def T(n, a):
    return execute_tool(n, json.dumps(a))

def I(r):
    return T(BT + 'get_node_infos', {'nodes': [r]})['returnValue'][0]

def C(t, x, y):
    r = {'refPath': T(BT + 'create_node', {'graph': {'refPath': EG}, 'type_id': t, 'pos': {'x': x, 'y': y}})['returnValue']['refPath']}
    ALL.append(r)
    return r

def S(t):
    r = C(t, X[0], 0)
    X[0] += 340
    return r

def P(r, n, d):
    i = I(r)
    pl = i['input_pins'] if d == 'in' else i['output_pins']
    for p in pl:
        if p['name'] == n:
            return p['pin_id']
    raise RuntimeError('no pin %s.%s %s have %s' % (r['refPath'].split('.')[-1], n, d, [p['name'] for p in pl]))

def W(a, an, b, bn):
    T(BT + 'connect_pins', {'output_pin': P(a, an, 'out'), 'input_pin': P(b, bn, 'in')})

def V(r, n, v):
    T(BT + 'set_pin_value', {'pin': P(r, n, 'in'), 'value': v})

def GB():
    return C('Variables|Default|GetBunny', X[0] - 300, 220)

def GD():
    return C('Variables|Default|GetDrone', X[0] - 300, 220)

def NX(a, b, aout='then', bin='execute'):
    W(a, aout, b, bin)

def DL(prev, sec):
    d = S(DELAY)
    V(d, 'Duration', sec)
    NX(prev, d)
    return d

def BUN(t, prev):
    n = S(t)
    W(GB(), 'Bunny', n, 'self')
    NX(prev, n)
    return n

def DRO(t, prev):
    n = S(t)
    W(GD(), 'Drone', n, 'self')
    NX(prev, n)
    return n

def run():
    try:
        if T('EditorToolset.EditorAppToolset.IsPIERunning', {})['returnValue']:
            return {'abort': 'PIE'}
        rt = T(BT + 'find_node_types', {'graph': {'refPath': EG}, 'type_id_filter': 'BPDrone|GetDefaultSceneRoot', 'context_pins': []})['returnValue']
        LOG.append('root types ' + str(rt))
        E = {'refPath': T(BT + 'add_event', {'blueprint': BP, 'event_name': 'StartIntro', 'position': {'x': 0, 'y': 0}})['returnValue']['refPath']}
        ALL.append(E)
        gis = C('Variables|Default|GetIntroStarted', 100, 220)
        br = S('Utilities|FlowControl|Branch')
        W(gis, 'IntroStarted', br, 'Condition')
        NX(E, br)
        sis = S('Variables|Default|SetIntroStarted')
        V(sis, 'IntroStarted', 'true')
        NX(br, sis, 'else')
        gab = S('Actor|GetActorOfClass')
        V(gab, 'ActorClass', '/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        NX(sis, gab)
        sb = S('Variables|Default|SetBunny')
        W(gab, 'ReturnValue', sb, 'Bunny')
        NX(gab, sb)
        gad = S('Actor|GetActorOfClass')
        V(gad, 'ActorClass', '/Game/_Jelly/Blueprints/BP_Drone.BP_Drone_C')
        NX(sb, gad)
        sd = S('Variables|Default|SetDrone')
        W(gad, 'ReturnValue', sd, 'Drone')
        NX(gad, sd)
        gal = C('Transformation|GetActorLocation', X[0] - 100, 300)
        W(GD(), 'Drone', gal, 'self')
        sh = S('Variables|Default|SetDroneHome')
        W(gal, 'ReturnValue', sh, 'DroneHome')
        NX(sd, sh)
        LOG.append('refs ok')
        gpc = C('Game|GetPlayerController', X[0] - 200, 260)
        gbc = C('Variables|Default|GetBossCam', X[0] - 200, 380)
        vt = S('Game|Player|SetViewTargetwithBlend')
        W(gpc, 'ReturnValue', vt, 'self')
        W(gbc, 'BossCam', vt, 'NewViewTarget')
        V(vt, 'BlendTime', '2.0')
        V(vt, 'BlendFunc', 'VTBlend_EaseInOut')
        V(vt, 'BlendExp', '2.0')
        NX(sh, vt)
        d1 = DL(vt, '0.3')
        LOG.append('camera ok')
        ml = BUN('Class|BPBunny|MovetoLane', d1)
        V(ml, 'Lane', '0')
        pr = BUN('Class|BPBunny|PlayRun', ml)
        sr1 = BUN('Class|BPBunny|SetRunSpeed', pr)
        V(sr1, 'RunSpeed', '380.0')
        gl = C('Transformation|GetActorLocation', X[0] - 200, 320)
        W(GB(), 'Bunny', gl, 'self')
        bv = C('Math|Vector|BreakVector', X[0] - 60, 420)
        W(gl, 'ReturnValue', bv, 'InVec')
        sub = C('Utilities|Operators|Subtract', X[0] + 60, 520)
        W(bv, 'X', sub, 'B')
        V(sub, 'A', '50650.0')
        dv = C('Utilities|Operators|Divide', X[0] + 180, 600)
        W(sub, 'ReturnValue', dv, 'A')
        V(dv, 'B', '380.0')
        mx = C('Math|Float|Max(Float)', X[0] + 300, 680)
        W(dv, 'ReturnValue', mx, 'A')
        V(mx, 'B', '0.1')
        d2 = S(DELAY)
        W(mx, 'ReturnValue', d2, 'Duration')
        NX(sr1, d2)
        sr0 = BUN('Class|BPBunny|SetRunSpeed', d2)
        V(sr0, 'RunSpeed', '0.0')
        pi = BUN('Class|BPBunny|PlayIdle', sr0)
        gl2 = C('Transformation|GetActorLocation', X[0] - 200, 320)
        W(GB(), 'Bunny', gl2, 'self')
        bv2 = C('Math|Vector|BreakVector', X[0] - 60, 420)
        W(gl2, 'ReturnValue', bv2, 'InVec')
        mv = C('Math|Vector|MakeVector', X[0] + 60, 520)
        V(mv, 'X', '50650.0')
        W(bv2, 'Y', mv, 'Y')
        W(bv2, 'Z', mv, 'Z')
        sl = BUN('Transformation|SetActorLocation', pi)
        W(mv, 'ReturnValue', sl, 'NewLocation')
        LOG.append('walk ok')
        gty = C('Class|BPBunny|GetTurnYaw', X[0] - 100, 360)
        W(GB(), 'Bunny', gty, 'self')
        st1 = BUN('Class|BPBunny|SetSavedTurnYaw', sl)
        W(gty, 'TurnYaw', st1, 'SavedTurnYaw')
        st2 = BUN('Class|BPBunny|SetTurnYaw', st1)
        V(st2, 'TurnYaw', '180.0')
        st3 = BUN('Class|BPBunny|SetRestoreTurnYaw', st2)
        V(st3, 'RestoreTurnYaw', 'true')
        tp = BUN('Class|BPBunny|TurntoPlayer', st3)
        d3 = DL(tp, '0.7')
        s1 = BUN('Class|BPBunny|Say', d3)
        V(s1, 'Line', L1)
        V(s1, 'Duration', '2.8')
        d4 = DL(s1, '3.0')
        s2 = BUN('Class|BPBunny|Say', d4)
        V(s2, 'Line', L2)
        V(s2, 'Duration', '1.4')
        d5 = DL(s2, '0.8')
        LOG.append('lines ok')
        rs = C('Math|Rotator|MakeRotator', X[0] - 100, 420)
        V(rs, 'Roll', '-25.0')
        V(rs, 'Yaw', '180.0')
        dr1 = DRO('Transformation|SetActorLocationAndRotation', d5)
        V(dr1, 'NewLocation', '51514.0,-2600.0,1300.0')
        W(rs, 'ReturnValue', dr1, 'NewRotation')
        V(dr1, 'bTeleport', 'true')
        dr2 = DRO('Rendering|SetActorHiddenInGame', dr1)
        V(dr2, 'bNewHidden', 'false')
        rb1 = DRO('Class|BPDrone|SetRotorBoost', dr2)
        V(rb1, 'RotorBoost', '1.8')
        root = C('Class|BPDrone|GetDefaultSceneRoot', X[0] - 120, 320)
        W(GD(), 'Drone', root, 'self')
        gh = C('Variables|Default|GetDroneHome', X[0] - 120, 440)
        rh = C('Math|Rotator|MakeRotator', X[0] - 120, 540)
        V(rh, 'Yaw', '180.0')
        mct = S('Components|MoveComponentTo')
        W(root, 'DefaultSceneRoot', mct, 'Component')
        W(gh, 'DroneHome', mct, 'TargetRelativeLocation')
        W(rh, 'ReturnValue', mct, 'TargetRelativeRotation')
        V(mct, 'bEaseOut', 'true')
        V(mct, 'bEaseIn', 'false')
        V(mct, 'OverTime', '0.9')
        V(mct, 'bForceShortestRotationPath', 'true')
        NX(rb1, mct, 'then', 'Move')
        rb2 = DRO('Class|BPDrone|SetRotorBoost', mct)
        V(rb2, 'RotorBoost', '1.0')
        dis = DRO('Class|BPDrone|SetIntroState', rb2)
        V(dis, 'IntroState', '6')
        gh2 = C('Variables|Default|GetDroneHome', X[0] - 100, 320)
        shk = S('Camera|PlayWorldCameraShake')
        V(shk, 'Shake', '/Game/_Jelly/FX/CS_DroneThreat.CS_DroneThreat_C')
        W(gh2, 'DroneHome', shk, 'Epicenter')
        V(shk, 'InnerRadius', '4000.0')
        V(shk, 'OuterRadius', '8000.0')
        V(shk, 'Falloff', '1.0')
        NX(dis, shk)
        LOG.append('swoop ok')
        d6 = DL(shk, '0.2')
        eye = DRO('Class|BPDrone|SetEyes', d6)
        V(eye, 'Target', '1.0')
        tk = DRO('Class|BPDrone|Talk', eye)
        V(tk, 'Line', L3)
        V(tk, 'Duration', '2.6')
        d7 = DL(tk, '1.0')
        tf = BUN('Class|BPBunny|TurntoFront', d7)
        d8 = DL(tf, '1.6')
        s3 = BUN('Class|BPBunny|Say', d8)
        V(s3, 'Line', L4)
        V(s3, 'Duration', '1.6')
        sc = BUN('Class|BPBunny|PlayScared', s3)
        d9 = DL(sc, '1.8')
        s4 = BUN('Class|BPBunny|Say', d9)
        V(s4, 'Line', L5)
        V(s4, 'Duration', '2.4')
        d10 = DL(s4, '2.4')
        sp = S('Variables|Default|SetPhase')
        V(sp, 'Phase', '1')
        NX(d10, sp)
        LOG.append('end ok nodes %d' % len(ALL))
        r = T(BT + 'compile_blueprint', {'blueprint': BP, 'warnings_as_errors': False})
        LOG.append('compile ' + json.dumps(r)[:300])
    except Exception as e:
        LOG.append('ERR ' + str(e)[:900])
        n = 0
        for r in ALL:
            try:
                T(BT + 'delete_node', {'node': r})
                n += 1
            except Exception as e2:
                pass
        LOG.append('cleaned %d' % n)
    return {'log': LOG}
