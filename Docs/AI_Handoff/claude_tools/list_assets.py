# list_assets.py — /Game 에셋 목록 (템플릿·외부 액터 제외) (2026-11-17)
# 실행: Output Log Cmd 칸에  py exec(open(r'C:\UnrealProjects\Capstone1_Project\Docs\AI_Handoff\claude_tools\list_assets.py',encoding='utf-8').read())
# 결과: Saved/ClaudeSurvey/assets_list.json (폴더 → [이름, 클래스]), 로그 "CLAUDE| ASSETS …"
import unreal, json
OUT = r'C:\UnrealProjects\Capstone1_Project\Saved\ClaudeSurvey\assets_list.json'
ar = unreal.AssetRegistryHelpers.get_asset_registry()
skip = ('/Game/ThirdPerson', '/Game/LevelPrototyping', '/Game/Characters/Mannequins', '/Game/__ExternalActors__', '/Game/__ExternalObjects__', '/Game/StarterContent')
res = {}
f = unreal.ARFilter(package_paths=['/Game'], recursive_paths=True)
for a in ar.get_assets(f):
    pkg = str(a.package_name)
    if pkg.startswith(skip):
        continue
    folder = str(a.package_path)
    cls = str(a.asset_class_path.asset_name) if hasattr(a, 'asset_class_path') else str(a.asset_class)
    res.setdefault(folder, []).append([str(a.asset_name), cls])
for k in res:
    res[k].sort()
with open(OUT, 'w', encoding='utf-8') as fp:
    json.dump(res, fp, ensure_ascii=False, indent=0)
unreal.log('CLAUDE| ASSETS folders=%d total=%d' % (len(res), sum(len(v) for v in res.values())))
