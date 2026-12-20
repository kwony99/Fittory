# boss46_types_probe.py - read-only: node type ids for boss step 4-6 (2026-11-22, HANDOFF.md 14-25). Makes no nodes. Not during Play.
#   Lists BlueprintTools.find_node_types results for the filters below in BP_BossArena (EventGraph) and WBP_GameOver (EventGraph).
#   Out Saved/ClaudeSurvey/b46/types.json, log CLAUDE_B46TY
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss46_types_probe.py',encoding='utf-8').read())
import unreal, json, os, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/b46/'
os.makedirs(OUTD, exist_ok=True)
R = {'arena': {}, 'wbp': {}, 'err': []}
A = ['SetActorTickEnabled', 'SetRelativeLocationAndRotation', 'HoverRoot', 'SetWorldRotation', 'SetWorldLocationAndRotation', 'GetActorRotation',
     'TransformLocation', 'GetWorldRotation', 'GetWorldLocation', 'RInterpTo', 'SetIntensity', 'SetFieldOfView', 'SetViewTargetWithBlend',
     'GetPlayerCameraManager', 'StartCameraFade', 'GetSubtitleWidget', 'ManagerRef', 'GameOverShown', 'GameOverWidget', 'SuccessCount', 'WindGauge',
     'WindMax', 'SetInputModeGameAndUI', 'ShowMouseCursor', 'GetStaticMeshComponent', 'StaticMesh', 'Equal(Object)', 'HideBar', 'SetActorHiddenInGame',
     'GetDefaultSceneRoot', 'FInterpEaseInOut', 'Ease', 'MapRangeClamped', 'Clamp(float)', 'SetRenderOpacity', 'BreakRotator', 'SetVisibility',
     'SetPlayRate', 'MakeTransform', 'SetWorldLocation', 'FindLookatRotation', 'ForEachLoop', 'GetAllActorsOfClass', 'SetWorldTransform',
     'GetActorTransform', 'GetActorOfClass', 'PlayWorldCameraShake', 'Delay', 'MoveComponentTo', 'CreateWidget', 'AddtoViewport', 'SetActorEnableCollision',
     'Retry', 'Progress', 'Passed', 'Total', 'Distance(Vector)', 'VectorLength', 'Min(float)', 'Lerp', 'Abs', 'Sequence']
W = ['SetBrushFromTexture', 'SetBrushResourceObject', 'SetText', 'ToText(String)', 'Append', 'ToString(Integer)', 'SelectObject', 'Select',
     'GreaterEqual', 'SetColorAndOpacity', 'SlotasCanvasSlot', 'SetSize', 'FormatText', 'LineText', 'WindText', 'Cell1', 'Title', 'Vignette',
     'Get Owning Player', 'Progress', 'Passed']
try:
    bp = unreal.load_asset('/Game/_Jelly/Blueprints/BP_BossArena')
    g = BT.get_graph(bp, 'EventGraph')
    for f in A:
        try:
            R['arena'][f] = [str(t) for t in BT.find_node_types(g, f, [])][:25]
        except Exception as ex:
            R['arena'][f] = ['ERR ' + str(ex)[:160]]
    w = unreal.load_asset('/Game/_Jelly/UI/WBP_GameOver')
    gw = BT.get_graph(w, 'EventGraph')
    for f in W:
        try:
            R['wbp'][f] = [str(t) for t in BT.find_node_types(gw, f, [])][:25]
        except Exception as ex:
            R['wbp'][f] = ['ERR ' + str(ex)[:160]]
except Exception:
    R['err'].append(traceback.format_exc())
json.dump(R, open(OUTD + 'types.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
unreal.log('CLAUDE_B46TY done err %d' % len(R['err']))
