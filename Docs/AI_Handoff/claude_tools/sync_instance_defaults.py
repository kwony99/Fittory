# sync_instance_defaults.py — BP 기본값(CDO)을 지금 열린 레벨의 인스턴스에 복사 (2026-11-17)
#
# 언제 쓰나:
#   BP에 변수를 새로 만들거나(add_variable) 기본값을 MCP로 바꾼 뒤, 마지막 컴파일까지 끝낸 다음.
#   열린 레벨의 인스턴스는 새 변수가 0(또는 옛 값)으로 남아 있어서, 그대로 레벨을 저장하면 그 값이 굳음
#   (HANDOFF.md 6장 "레벨 인스턴스 함정". 11/17 BP_Bunny KeyTurnDegrees 등이 실제로 0이었음)
# 쓰는 법:
#   1) 맨 아래 JOBS 를 고친다: [BP 클래스 경로(_C), [변수 이름들]]
#   2) Play 중이 아닌지 확인 (EditorAppToolset.IsPIERunning → false)
#   3) 에디터 파이썬으로 실행 (README.md). 결과 로그: "CLAUDE| SYNC <라벨> <변수> <전> -> <후>"
# 주의:
#   - 인스턴스 편집 가능(Instance Editable)이 아닌 변수는 set_editor_property 가 거절할 수 있음 → 로그에 ERR
#     (그럴 땐 BlueprintTools.set_variable_instance_editable 로 켜고 다시)
#   - 값이 기본값과 같아지면 레벨을 저장해도 덮어쓴 값으로 안 남음. 레벨을 저장할지는 사용자와 정할 것
import unreal

JOBS = [
    ['/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C', ['KeyTurnDegrees', 'KeyTurnTime', 'KeyUnwindRate']],
]

w = unreal.EditorLevelLibrary.get_editor_world()
for cls_path, names in JOBS:
    cls = unreal.load_class(None, cls_path)
    cdo = unreal.get_default_object(cls)
    actors = unreal.GameplayStatics.get_all_actors_of_class(w, cls)
    if not actors:
        unreal.log('CLAUDE| SYNC no instance of %s in %s' % (cls_path, w.get_name()))
    for a in actors:
        for n in names:
            try:
                v = cdo.get_editor_property(n)
                old = a.get_editor_property(n)
                if old != v:
                    a.set_editor_property(n, v)
                unreal.log('CLAUDE| SYNC %s %s %s -> %s' % (a.get_actor_label(), n, old, a.get_editor_property(n)))
            except Exception as e:
                unreal.log('CLAUDE| SYNC ERR %s %s %s' % (a.get_actor_label(), n, e))
unreal.log('CLAUDE| SYNC done world=%s' % w.get_name())
