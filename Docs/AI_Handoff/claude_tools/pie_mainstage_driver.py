# pie_mainstage_driver.py — 메인 스테이지 Play 자동 테스트 (2026-11-17)
# 순서 (Claude가 MCP로):
#   1) EditorAppToolset.IsPIERunning 이 false 인지 확인 (사용자가 Play 중이면 하지 말 것)
#   2) 에디터가 다른 창 뒤에 있으면 느려지니까 ObjectTools.set_properties
#        instance /Script/UnrealEd.Default__EditorPerformanceSettings , values {"bThrottleCPUWhenNotForeground": false}
#   3) L_MainStage 가 열린 상태에서 EditorAppToolset.StartPIE (bSimulate false, PlayMode_InViewPort, warmupSeconds 2)
#   4) Output Log Cmd 칸에  py exec(open(r'C:\UnrealProjects\Capstone1_Project\Docs\AI_Handoff\claude_tools\pie_mainstage_driver.py',encoding='utf-8').read())
#   5) LogsToolset.GetLogEntries pattern "CLAUDE\| MD" 로 진행 확인 (약 45초). 끝나면 "stop: …"
#   6) StopPIE → 2)의 값을 true 로 되돌림
# 하는 일: BeginMainStage 부름 → 워밍업 중 /jelly/hipcircle 5번 → 달리기 시작 뒤 카드마다 맞는 가짜 OSC
#   (squat: squatdown→squatup / stretch: stretch ±1 / jumpsquat: squatdown→squatup→jumpsquat) → 점프 스쿼트 3번 끝나면 멈춤
# 결과: Saved/ClaudeSurvey/motion_driver.json (카드별 성공·태엽), 로그 "CLAUDE| MD FIRE/END …"
# 웹캠 파이썬도 같이 켜지니까 카메라 앞에서 사람이 움직이면 결과가 섞일 수 있음.
import unreal, traceback, time, socket, struct, json
OUTP = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/motion_driver.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| MD ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'warm_t': None, 'hips_sent': 0, 'next_hip': 0.0, 'run_t': None,
     'was_active': False, 'queue': [], 'events': [], 'cur': None, 'done': False, 'gauge_log': [], 'anim': None, 'js_seen': 0}
def _anim_name(b):
    try:
        mesh = b.get_component_by_class(unreal.SkeletalMeshComponent)
        inst = mesh.get_single_node_instance() if mesh else None
        for fn in ('get_animation_asset', 'get_current_asset'):
            if inst is not None and hasattr(inst, fn):
                a = getattr(inst, fn)()
                return a.get_name() if a else None
        return 'inst=%s' % (inst.get_class().get_name() if inst else None)
    except Exception:
        return 'err'
def _save():
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({k: S[k] for k in ('events', 'gauge_log', 'anim')}, f, ensure_ascii=False, indent=1)
def _stop(msg):
    S['done'] = True; _save(); unreal.unregister_slate_post_tick_callback(S['h']); _L('stop:', msg)
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('no game world'); return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        b = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        if p is None or b is None or gm is None:
            return
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage'); S['begun'] = True; _L('BeginMainStage')
            return
        # ---- warm-up: real OSC /jelly/hipcircle x5 ----
        if S['run_t'] is None:
            if p.get_editor_property('IsWarmingUp'):
                if S['warm_t'] is None:
                    S['warm_t'] = now; S['next_hip'] = now + 2.5; _L('warm-up started')
                if S['anim'] is None and now - S['warm_t'] > 1.0:
                    S['anim'] = _anim_name(b); _L('bunny warm-up anim =', S['anim'])
                if S['hips_sent'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle'); S['hips_sent'] += 1; S['next_hip'] = now + 0.8
                    S['gauge_log'].append([S['hips_sent'], None])
                if S['gauge_log'] and S['gauge_log'][-1][1] is None and now >= S['next_hip'] - 0.4:
                    S['gauge_log'][-1][1] = p.get_editor_property('WindGauge'); _L('hip sent', S['gauge_log'][-1][0], 'gauge', S['gauge_log'][-1][1])
            if gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
                S['run_t'] = now; _L('run started')
            if now - S['t0'] > 40 and S['run_t'] is None:
                _stop('run did not start')
            return
        t = now - S['run_t']
        active = p.get_editor_property('ChallengeActive')
        act = str(p.get_editor_property('ChallengeAction'))
        if active and not S['was_active']:
            ev = {'action': act, 't_fire': round(t, 2)}
            S['events'].append(ev); S['cur'] = ev
            if act == 'squat':
                S['queue'] += [(now + 1.0, '/jelly/squatdown', 1), (now + 1.3, '/jelly/squatup', 1)]
            elif act.startswith('stretch'):
                S['queue'] += [(now + 1.0, '/jelly/stretch', 1 if act == 'stretch_right' else -1)]
            elif act.startswith('jumpsquat'):
                S['js_seen'] += 1
                S['queue'] += [(now + 1.0, '/jelly/squatdown', 1), (now + 1.3, '/jelly/squatup', 1), (now + 1.45, '/jelly/jumpsquat', 1)]
            _L('FIRE', act, 't=%.2f' % t)
        if (not active) and S['was_active'] and S['cur'] is not None:
            S['cur']['success'] = bool(p.get_editor_property('ChallengeSuccess')); S['cur']['gauge'] = p.get_editor_property('WindGauge')
            _L('END', S['cur']['action'], 'success=%s gauge=%s' % (S['cur']['success'], S['cur']['gauge']))
        S['was_active'] = active
        for item in list(S['queue']):
            if now >= item[0]:
                S['queue'].remove(item); osc(item[1], item[2])
                if S['cur'] is not None:
                    S['cur'].setdefault('sent', []).append(item[1].split('/')[-1])
        if S['js_seen'] >= 3 and not active and not S['queue']:
            _stop('3 jump squat challenges done')
        elif t > 45:
            _stop('time limit')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
