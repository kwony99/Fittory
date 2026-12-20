# pie_windkey_test.py — 버니 태엽 Play 자동 테스트 (2026-11-17)
# 순서 (Claude가 MCP로):
#   1) EditorAppToolset.IsPIERunning 이 false 인지 확인 (사용자가 Play 중이면 하지 말 것)
#   2) ObjectTools.set_properties  instance /Script/UnrealEd.Default__EditorPerformanceSettings ,
#        values {"bThrottleCPUWhenNotForeground": false}   (에디터가 뒤에 있어도 느려지지 않게)
#   3) L_MainStage 가 열린 상태에서 EditorAppToolset.StartPIE (bSimulate false, PlayMode_InViewPort, warmupSeconds 1)
#   4) Output Log Cmd 칸에  py exec(open(r'C:\UnrealProjects\Capstone1_Project\Docs\AI_Handoff\claude_tools\pie_windkey_test.py',encoding='utf-8').read())
#   5) LogsToolset.GetLogEntries pattern "CLAUDE\| KD" 로 진행 확인 (약 25초). 끝나면 "stop: ok"
#   6) StopPIE → 2)의 값을 true 로 되돌림 → 결과를 device_stage_files 로 가져와 확인
# 하는 일: BeginMainStage → 워밍업 시작 2초 뒤 캡처(버니가 카메라를 봄) → 3초마다 가짜 /jelly/hipcircle ×5
#   → 동작 뒤 캡처(뒤돌기 중 / 감는 중 / 한 바퀴 끝) → 달리기 시작 뒤 캡처. 버니 값을 30Hz로 기록
# 결과: Saved/ClaudeSurvey/windkey/key_driver.json + shot_*.png (HighResShot 1280x720)
#   samples 한 줄 = [게임 시각, KeyAngle, KeyWindT, KeyWindTo, KeyWindFrom, KeyUnwindAngle, KeyBackShown, IsWarmupAnim,
#                    TurnYaw, 메시 Yaw, 버니 RunSpeed, 플레이어 WindGauge, IsWarmingUp, WindKey Roll]
#   정상이면: 동작 k번 뒤 KeyWindTo = -360*k / 0.8초 안에 KeyAngle 이 그 값에 닿음 / 첫 동작 뒤 메시 Yaw 180→0, 그 뒤 계속 0
#            (달리기 시작 때도 튀지 않음) / TurnYaw 90 으로 돌아옴 / 달리는 동안 KeyUnwindAngle 이 RunSpeed×0.2 °/초로 늘어남
#   SCALE_COMPARE = True 면 태엽 1.5배 비교 캡처(D15, E15)도 찍음 — Play 중 복사본만 바꾸고 에셋은 안 바꿈
# 웹캠 파이썬도 같이 켜지니까 카메라 앞에서 사람이 움직이면 결과가 섞일 수 있음.
SCALE_COMPARE = False
import unreal, traceback, time, socket, struct, json, os
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/windkey'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/key_driver.json'
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| KD ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': None, 'begun': False, 'W': None, 'run_t': None, 'hips': [], 'shots': [], 'samples': [],
     'last_s': -1.0, 'done': False, 'plan': None, 'events': []}
def _save():
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({k: S[k] for k in ('hips', 'shots', 'samples', 'events', 'run_t', 'W')}, f, ensure_ascii=False)
def _stop(msg):
    S['done'] = True
    _save()
    unreal.unregister_slate_post_tick_callback(S['h'])
    _L('stop:', msg)
def shot(w, name, gt):
    fn = OUTD + '/shot_' + name + '.png'
    try:
        unreal.SystemLibrary.execute_console_command(w, 'HighResShot 1280x720 filename="' + fn + '"')
        S['shots'].append([name, round(gt, 3), fn])
        _L('shot', name, round(gt, 2))
    except Exception as e:
        _L('shot ERR', name, str(e))
def _tick(dt):
    try:
        if S['done']:
            return
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('no game world')
            return
        gt = unreal.GameplayStatics.get_time_seconds(w)
        if S['t0'] is None:
            S['t0'] = gt
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        b = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        if p is None or b is None or gm is None:
            return
        if not S['begun'] and gt - S['t0'] > 1.0:
            gm.call_method('BeginMainStage')
            S['begun'] = True
            _L('BeginMainStage', round(gt, 2))
            return
        # samples ~30 Hz
        if gt - S['last_s'] >= 0.033:
            S['last_s'] = gt
            sk = b.get_component_by_class(unreal.SkeletalMeshComponent)
            key = None
            for c in b.get_components_by_class(unreal.StaticMeshComponent):
                if c.get_name() == 'WindKey':
                    key = c
            S['samples'].append([round(gt, 3),
                                 round(b.get_editor_property('KeyAngle'), 2),
                                 round(b.get_editor_property('KeyWindT'), 3),
                                 round(b.get_editor_property('KeyWindTo'), 1),
                                 round(b.get_editor_property('KeyWindFrom'), 1),
                                 round(b.get_editor_property('KeyUnwindAngle'), 2),
                                 bool(b.get_editor_property('KeyBackShown')),
                                 bool(b.get_editor_property('IsWarmupAnim')),
                                 round(b.get_editor_property('TurnYaw'), 1),
                                 round(sk.get_editor_property('relative_rotation').yaw, 1) if sk else None,
                                 round(b.get_editor_property('RunSpeed'), 1),
                                 p.get_editor_property('WindGauge'),
                                 bool(p.get_editor_property('IsWarmingUp')),
                                 round(key.get_editor_property('relative_rotation').roll, 1) if key else None])
        if S['W'] is None:
            if p.get_editor_property('IsWarmingUp'):
                S['W'] = gt
                W = gt
                S['plan'] = [[W + 2.0, 'shot', 'A_face'], [W + 3.0, 'hip', 1], [W + 3.25, 'shot', 'B_turning'],
                             [W + 3.70, 'shot', 'C_wind1_mid'], [W + 4.6, 'shot', 'D_wind1_done'], [W + 6.0, 'hip', 2],
                             [W + 9.0, 'hip', 3], [W + 12.0, 'hip', 4], [W + 15.0, 'hip', 5], [W + 15.3, 'shot', 'F_wind5_run']]
                if SCALE_COMPARE:
                    S['plan'] += [[W + 4.8, 'scale', 1.5], [W + 5.0, 'shot', 'D15_wind1_done_x15'],
                                  [W + 6.4, 'shot', 'E15_wind2_mid_x15'], [W + 7.6, 'scale', 1.0]]
                else:
                    S['plan'] += [[W + 6.4, 'shot', 'E_wind2_mid']]
                _L('warm-up started', round(gt, 2))
            elif gt - S['t0'] > 15:
                _stop('warm-up did not start')
            return
        for item in list(S['plan']):
            if gt >= item[0]:
                S['plan'].remove(item)
                if item[1] == 'hip':
                    osc('/jelly/hipcircle')
                    S['hips'].append([item[2], round(gt, 3)])
                    _L('hip', item[2], round(gt, 2))
                elif item[1] == 'scale':
                    for c in b.get_components_by_class(unreal.StaticMeshComponent):
                        if c.get_name() == 'WindKey':
                            c.set_relative_scale3d(unreal.Vector(item[2], item[2], item[2]))
                    S['events'].append(['scale', item[2], round(gt, 3)])
                    _L('key scale', item[2], round(gt, 2))
                else:
                    shot(w, item[2], gt)
        if S['run_t'] is None and gm.get_editor_property('RunStarted') and p.get_editor_property('RunSpeed') > 0:
            S['run_t'] = round(gt, 3)
            S['plan'].append([gt + 2.0, 'shot', 'G_run_unwind'])
            _L('run started', round(gt, 2))
        if S['run_t'] is not None and gt - S['run_t'] > 4.0 and not S['plan']:
            _stop('ok')
        elif gt - S['W'] > 40:
            _stop('time limit')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
