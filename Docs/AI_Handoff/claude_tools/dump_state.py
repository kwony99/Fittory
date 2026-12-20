# dump_state.py — 지금 에디터에 열린 레벨의 게임 액터 위치·BP 변수 값 + BP 기본값(CDO)을 JSON으로 (2026-11-17)
# 실행: Output Log Cmd 칸에  py exec(open(r'C:\UnrealProjects\Capstone1_Project\Docs\AI_Handoff\claude_tools\dump_state.py',encoding='utf-8').read())
# 결과: Saved/ClaudeSurvey/state_dump.json , 로그 "CLAUDE| DUMP ok …"
# 읽기만 함. Play 중이 아닐 때 돌릴 것 (Play 중이면 에디터 월드 값이 나옴).
import unreal, json
OUT = r'C:\UnrealProjects\Capstone1_Project\Saved\ClaudeSurvey\state_dump.json'

def conv(v, depth=0):
    if depth > 3:
        return str(v)
    if v is None or isinstance(v, (bool, int, float, str)):
        return round(v, 2) if isinstance(v, float) else v
    if isinstance(v, unreal.Vector):
        return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
    if isinstance(v, unreal.Rotator):
        return [round(v.pitch, 1), round(v.yaw, 1), round(v.roll, 1)]
    if isinstance(v, unreal.LinearColor):
        return [round(v.r, 3), round(v.g, 3), round(v.b, 3), round(v.a, 3)]
    if isinstance(v, (unreal.Text, unreal.Name)):
        return str(v)
    if isinstance(v, unreal.Object):
        try:
            return v.get_path_name()
        except Exception:
            return str(v)
    if isinstance(v, unreal.Array) or isinstance(v, list):
        return [conv(x, depth + 1) for x in v]
    return str(v)

VARS = {
    'BP_GameManager_C': ['IsMainStage', 'RampStartX', 'RampEndX', 'RampStartSpeed', 'RampEndSpeed', 'LeapSeconds', 'SpeedFOVStart', 'SpeedFOVEnd', 'CamIntro', 'CamGame', 'Cam_Side', 'PlayerRef', 'JellyRef'],
    'BP_Player_C': ['LaneWidth', 'MainRunSpeed', 'MaxRunSpeed', 'RunSpeed', 'LeapDistance', 'BaseZ', 'PendingBaseZ', 'WindGauge', 'WindMax', 'CamBaseZ', 'CamBaseFOV', 'CamLeapYaw', 'CamYawSpeed', 'SlideCamPitch', 'SlideCamRoll', 'SlideCamFOV', 'CamSlideSpeed', 'JumpZ', 'JumpTime', 'SpeedAfterJump', 'BunnyRef', 'ManagerRef', 'DuckOffsetZ', 'BobAmountZ', 'BobAmountY', 'BobSpeed'],
    'BP_Bunny_C': ['LaneWidth', 'RunSpeed', 'MaxRunSpeed', 'BaseZ', 'PendingBaseZ', 'MeshBaseZ', 'TurnYaw', 'KeySpinSpeed', 'KeyIdleSpin', 'KeyWindSpin', 'KeyWindDuration', 'WarmupAnims', 'WarmupFaceYaw', 'JumpZ', 'JumpTime', 'SpeedAfterJump', 'FootDrop'],
    'BP_Drone_C': ['RotorSpeed', 'HoverAmp', 'HoverSpeed', 'HomeLoc', 'HomeYaw', 'DescendTime', 'PauseTime', 'LungeTime', 'ThreatTime', 'RetreatTime', 'DropHeight', 'DropBack', 'LungeStopDist', 'LungeHeight', 'LungeTilt', 'WaitForIntro'],
    'BP_ObstacleTrigger_C': ['RequiredAction', 'TimeLimit', 'CardName', 'CardImage', 'BunnyLine'],
}

def actor_info(a):
    d = {'label': a.get_actor_label(), 'class': a.get_class().get_name(),
         'loc': conv(a.get_actor_location()), 'rot': conv(a.get_actor_rotation()), 'scale': conv(a.get_actor_scale3d())}
    cn = d['class']
    if cn in VARS:
        vals = {}
        for n in VARS[cn]:
            try:
                vals[n] = conv(a.get_editor_property(n))
            except Exception as e:
                vals[n] = 'ERR'
        d['vars'] = vals
    if cn in ('BP_ObstacleTrigger_C', 'BP_MainStageEndZone_C', 'BP_TutorialEndZone_C', 'BP_ObliquePracticeZone_C', 'BP_SquatZone_C'):
        try:
            boxes = a.get_components_by_class(unreal.BoxComponent)
            d['boxes'] = [[b.get_name(), conv(b.get_editor_property('box_extent')), conv(b.get_editor_property('relative_location'))] for b in boxes]
        except Exception as e:
            d['boxes'] = 'ERR ' + str(e)
    if cn == 'StaticMeshActor':
        try:
            sm = a.static_mesh_component.get_editor_property('static_mesh')
            d['mesh'] = sm.get_name() if sm else None
        except Exception:
            pass
    if cn == 'NiagaraActor':
        try:
            nc = a.get_editor_property('niagara_component')
            asset = nc.get_asset() if nc else None
            d['fx'] = asset.get_name() if asset else None
        except Exception:
            pass
    return d

result = {}
try:
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    result['world'] = world.get_name()
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    result['actor_count'] = len(acts)
    counts = {}
    for a in acts:
        c = a.get_class().get_name()
        counts[c] = counts.get(c, 0) + 1
    result['class_counts'] = counts
    keep = ('BP_', 'PlayerStart', 'CameraActor', 'NiagaraActor')
    words = ('saw', 'steam', 'pipe', 'stair', 'door', 'gap', 'end', 'belt', 'drone', 'boss', 'cam_')
    sel = []
    for a in acts:
        c = a.get_class().get_name()
        lab = a.get_actor_label().lower()
        if c.startswith(keep) or any(w in lab for w in words):
            sel.append(actor_info(a))
    sel.sort(key=lambda d: (d['class'], d['loc'][0]))
    result['actors'] = sel
except Exception as e:
    result['world_err'] = str(e)

cdo = {}
for path, cls in [('/Game/_Jelly/Blueprints/BP_GameManager', 'BP_GameManager_C'), ('/Game/_Jelly/Blueprints/BP_Player', 'BP_Player_C'),
                  ('/Game/_Jelly/Blueprints/BP_Bunny', 'BP_Bunny_C'), ('/Game/_Jelly/Blueprints/BP_Drone', 'BP_Drone_C')]:
    try:
        bpc = unreal.load_object(None, path + '.' + cls)
        o = unreal.get_default_object(bpc)
        vals = {}
        for n in VARS[cls]:
            try:
                vals[n] = conv(o.get_editor_property(n))
            except Exception:
                vals[n] = 'ERR'
        cdo[cls] = vals
    except Exception as e:
        cdo[cls] = 'ERR ' + str(e)
result['cdo'] = cdo

with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
unreal.log('CLAUDE| DUMP ok %s actors=%s' % (result.get('world'), result.get('actor_count')))
