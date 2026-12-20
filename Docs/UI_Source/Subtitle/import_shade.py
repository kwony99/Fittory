# import_shade.py - T_UI_SubtitleShade.png 를 언리얼 텍스처로 가져온 기록 (2026-11-18, HANDOFF.md 14-12)
# 11/18에 이미 가져옴 (/Game/_Jelly/UI/Textures/T_UI_SubtitleShade). 에셋이 있으면 'already exists' 로 멈춤.
# 그날은 Saved/ClaudeSurvey/sub/ 에 둔 같은 PNG(바이트까지 같음)로 가져왔고, 여기선 이 폴더의 PNG를 가리키게 바꿔 둠.
# 돌리는 법: 에디터 Output Log 입력 칸(Cmd)에 py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/UI_Source/Subtitle/import_shade.py',encoding='utf-8').read())
#   (Play 중이 아닐 때. 로그 'CLAUDE| IMS')
# PNG만 다시 만들었으면 이 스크립트 대신 콘텐츠 브라우저에서 텍스처를 Reimport 하면 됨.
import unreal, traceback
def L(*a):
    unreal.log('CLAUDE| IMS ' + ' '.join(str(x) for x in a))
SRC = r'C:/UnrealProjects/Capstone1_Project/Docs/UI_Source/Subtitle/T_UI_SubtitleShade.png'
DST = '/Game/_Jelly/UI/Textures'
try:
    if unreal.EditorAssetLibrary.does_asset_exist(DST + '/T_UI_SubtitleShade'):
        raise RuntimeError('already exists')
    t = unreal.AssetImportTask()
    t.filename = SRC
    t.destination_path = DST
    t.destination_name = 'T_UI_SubtitleShade'
    t.automated = True
    t.replace_existing = False
    t.save = False
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
    tex = unreal.load_asset(DST + '/T_UI_SubtitleShade')
    tex.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    tex.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI)
    tex.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    tex.set_editor_property('never_stream', True)
    tex.set_editor_property('srgb', True)
    ok = unreal.EditorAssetLibrary.save_asset(DST + '/T_UI_SubtitleShade', only_if_is_dirty=False)
    L('imported', tex, tex.blueprint_get_size_x(), tex.blueprint_get_size_y(), 'saved', ok)
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
