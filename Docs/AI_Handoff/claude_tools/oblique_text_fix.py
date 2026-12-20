# oblique_text_fix.py - (2026-12-01, HANDOFF 25) the game text that still described the old oblique (lean the upper body,
# hand over the head) now describes the standing oblique crunch (knee up to the same-side elbow). Changes and saves:
#   'clear' WBP_StageClear2 Col1Name "옆구리 스트레칭" -> "오블리크" (stage clear record column)       (widget BP: compile + save)
#   'cue'   BP_HomeManager default ExCues[3] (training oblique cue) -> NEW_CUE                         (class default + compile + save)
#   'tut'   the open level must be L_JellyRoom: its 2 oblique BP_ObstacleTrigger actors' BunnyLine (tutorial card subtitle)
#           -> TUT_LINES, then saves only those 2 actors' packages (World Partition external actors)
#   'check' log every value again + unsaved maps / assets
# Safety: refuses to run while Play is on; 'pre' refuses if anything is unsaved (so a later map switch can never pop a save
# dialog). Never reloads actor blueprints. Re-running is safe (only changes values that are still the old ones).
#   py P={'steps':['pre','clear','cue','tut','check']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/oblique_text_fix.py',encoding='utf-8').read())
# Log 'CLAUDE| OTF'
import unreal, traceback
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def L(*a):
    unreal.log('CLAUDE| OTF ' + ' '.join(str(x) for x in a))
EAL = unreal.EditorAssetLibrary
UMG = unreal.get_default_object(unreal.UMGToolSet)
CLEAR_WBP = '/Game/_Jelly/UI/WBP_StageClear2'
CLEAR_OLD, CLEAR_NEW = '옆구리 스트레칭', '오블리크'
MGR_PATH = '/Game/_Jelly/Home/Blueprints/BP_HomeManager'
MGR_CLS = MGR_PATH + '.BP_HomeManager_C'
OLD_CUE = '팔을 올리고 옆구리를 쭉 늘려 보자!'
NEW_CUE = '무릎을 들어 팔꿈치에 붙여 보자!'          # 18자 (훈련 HUD 자막 칸은 20자쯤까지, HANDOFF 18-8)
TRIG_CLS = '/Game/_Jelly/Blueprints/BP_ObstacleTrigger.BP_ObstacleTrigger_C'
TUT_LINES = {'stretch_right': '3초 안에 오른쪽 무릎과 팔꿈치를 붙여 길을 옮기자!',
             'stretch_left': '이번엔 왼쪽 무릎과 팔꿈치를 붙여서 가운데로 돌아가자!'}

def ues():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
def dirty():
    out = []
    for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        out.append('MAP ' + p.get_name())
    for p in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages():
        out.append('ASSET ' + p.get_name())
    return out
def no_play():
    if ues().get_game_world() is not None:
        raise RuntimeError('Play is on - stop it first')
def gp(o, names):
    for n in names:
        try:
            return str(o.get_editor_property(n))
        except Exception:
            pass
    raise RuntimeError('none of %s on %s' % (names, o.get_name()))
def as_obj(v):
    if isinstance(v, str):
        return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
    return v
def tree(wbp):
    W = {}
    res = UMG.call_method('GetWidgets', (wbp,))
    for info in res.get_editor_property('widgets'):
        w = as_obj(info.get_editor_property('widget'))
        if w is not None:
            W[w.get_name()] = w
    return W

def step_pre():
    no_play()
    d = dirty()
    L('world', ues().get_editor_world().get_name(), 'unsaved', len(d), d)
    if d:
        raise RuntimeError('unsaved packages before the change - stop (would mix with them)')

def step_clear():
    no_play()
    wbp = unreal.load_asset(CLEAR_WBP)
    w = tree(wbp)['Col1Name']
    cur = str(w.get_editor_property('text'))
    if cur == CLEAR_NEW:
        L('clear already', cur); return
    if cur != CLEAR_OLD:
        raise RuntimeError('Col1Name is %r (not the old text) - leave it' % cur)
    w.set_editor_property('text', CLEAR_NEW)
    ok = UMG.call_method('CompileWidgetBlueprint', (wbp,))
    st = str(wbp.get_editor_property('status'))
    if 'ERROR' in st.upper():
        raise RuntimeError('compile error (not saved) ' + st)
    EAL.save_asset(CLEAR_WBP, only_if_is_dirty=False)
    L('clear', cur, '->', str(tree(unreal.load_asset(CLEAR_WBP))['Col1Name'].get_editor_property('text')), 'compiled', ok, st)

def step_cue():
    no_play()
    bp = unreal.load_asset(MGR_PATH)
    cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
    cues = [str(t) for t in cdo.get_editor_property('ExCues')]
    if len(cues) < 4:
        raise RuntimeError('ExCues has %d items' % len(cues))
    if cues[3] == NEW_CUE:
        L('cue already', cues[3]); return
    if cues[3] != OLD_CUE:
        raise RuntimeError('ExCues[3] is %r (not the old text) - leave it' % cues[3])
    cues[3] = NEW_CUE
    cdo.set_editor_property('ExCues', [unreal.Text(t) for t in cues])
    BT.compile_blueprint(bp)
    EAL.save_asset(MGR_PATH, only_if_is_dirty=False)
    cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
    L('cue', [str(t) for t in cdo.get_editor_property('ExCues')])

def step_tut():
    no_play()
    w = ues().get_editor_world()
    if w.get_name() != 'L_JellyRoom':
        L('tut skipped: open level is', w.get_name(), '(open L_JellyRoom to change the tutorial card lines)'); return
    cls = unreal.load_class(None, TRIG_CLS)
    todo, n = [], 0
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, cls):
        act = gp(a, ['RequiredAction', 'Action'])
        line = str(a.get_editor_property('BunnyLine'))
        if act not in TUT_LINES:
            continue
        n += 1
        if line == TUT_LINES[act]:
            L('tut already', a.get_actor_label(), act); continue
        if '기울' not in line:
            L('tut left alone (not the old lean text)', a.get_actor_label(), act, line); continue
        pkg = a.get_package()
        if '__ExternalActors__' not in pkg.get_name():          # check every actor before changing any
            raise RuntimeError('trigger %s is not an external actor (package %s) - not saving the whole map' % (a.get_actor_label(), pkg.get_name()))
        todo.append((a, act, line, pkg))
    if n != 2:
        L('tut warning: oblique triggers found', n, '(expected 2)')
    for a, act, line, pkg in todo:
        a.modify()
        a.set_editor_property('BunnyLine', TUT_LINES[act])
        L('tut', a.get_actor_label(), act, line, '->', str(a.get_editor_property('BunnyLine')), 'pkg', pkg.get_name())
    if todo:
        ok = unreal.EditorLoadingAndSavingUtils.save_packages([t[3] for t in todo], True)
        L('tut saved', len(todo), ok)

def step_check():
    cdo = unreal.get_default_object(unreal.load_object(None, MGR_CLS))
    L('check cue3', str(cdo.get_editor_property('ExCues')[3]))
    L('check clear', str(tree(unreal.load_asset(CLEAR_WBP))['Col1Name'].get_editor_property('text')))
    w = ues().get_editor_world()
    cls = unreal.load_class(None, TRIG_CLS)
    for a in unreal.GameplayStatics.get_all_actors_of_class(w, cls):
        L('check trigger', w.get_name(), a.get_actor_label(), gp(a, ['RequiredAction', 'Action']), str(a.get_editor_property('BunnyLine')))
    L('check unsaved', dirty())

STEPS = {'pre': step_pre, 'clear': step_clear, 'cue': step_cue, 'tut': step_tut, 'check': step_check}
try:
    for s in P['steps']:
        L('==', s)
        STEPS[s]()
    L('DONE', P['steps'])
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
