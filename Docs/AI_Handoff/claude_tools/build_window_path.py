# build_window_path.py - the boss drone flies in through the OPEN part of the left-wall window (2026-12-06, HANDOFF 33)
#  BP_BossArena StartIntro puts the drone outside (Set Actor Location And Rotation, Target = Drone, just before Snd_DroneIn) and
#  Move Component To takes it in a straight line to DroneHome (= its level spot, 52350, 0, 850).
#  Old start (51514, -2600, 1300): the line crossed the wall (Y -1353) at X 51915 Z 1084 = the middle of Arena_WindowFrame, a
#  CLOSED niche (Wall_Recess_Frame, back panel at Y -1470) -> the drone went through its back panel (user, 12/06).
#  The wall's hole is X 51680 .. 52762, the niche covers 51610 .. 52222, open part X 52222 .. 52732, Z 706 .. 1482
#  (window_probe.py geometry). New start (52594.1, -2600, 1318.9): the line crosses at X 52477 Z 1094 = the middle of the open
#  part; the drone (X 374 wide at Yaw 180, Z about 485 with its roll there) keeps about 20 cm from both sides.
#  The window shot camera (WinCamLoc / WinCamRot) stays: the open part is in the middle of that shot.
#  steps (P['steps']): 'check' (read only) / 'set' (set the start, compile, save). 'set' only in L_Home, not in Play.
#   py P={'steps':['check']}; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_window_path.py',encoding='utf-8').read())
#  Log 'CLAUDE| WPT'
import unreal, traceback, re
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
def L(*a):
    unreal.log('CLAUDE| WPT ' + ' '.join(str(x) for x in a))
try:
    P
except NameError:
    P = {}
P.setdefault('steps', ['check'])
ARENA = '/Game/_Jelly/Blueprints/BP_BossArena'
OLD = (51514.0, -2600.0, 1300.0)
NEW = (52594.1, -2600.0, 1318.9)
def vstr(v):
    return '%.1f,%.1f,%.1f' % v
def T(n):
    return re.sub(r'[\s_]', '', str(n.get_node_title()).split('\n')[0]).lower()
def target_node(bp):
    g = BT.get_graph(bp, 'EventGraph')
    evs = [n for n in BT.find_nodes(g, '') if isinstance(n, unreal.K2Node_CustomEvent) and T(n) == 'startintro']
    if len(evs) != 1:
        raise RuntimeError('StartIntro events: %d' % len(evs))
    hits = []
    for n in owned_nodes(evs[0]):
        if T(n) != 'setactorlocationandrotation':
            continue
        v = str(pin(n, 'NewLocation').get_pin_value())
        if v in (vstr(OLD), vstr(NEW)):
            hits.append((n, v))
    if len(hits) != 1:
        raise RuntimeError('drone start nodes: %s' % [(h[0].get_name(), h[1]) for h in hits])
    return hits[0]
try:
    LS = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if LS.is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world().get_name()
    L('map', w, 'steps', P['steps'])
    bp = unreal.load_asset(ARENA)
    for s in P['steps']:
        n, v = target_node(bp)
        L('step', s, n.get_name(), 'NewLocation', v, '(old)' if v == vstr(OLD) else '(new)')
        if s == 'set':
            if w != 'L_Home':
                raise RuntimeError('open L_Home first (BP_BossArena is placed in L_MainStage)')
            setv(n, 'NewLocation', vstr(NEW))
            got = str(pin(n, 'NewLocation').get_pin_value())
            if got != vstr(NEW):
                raise RuntimeError('value did not stick: ' + got)
            BT.compile_blueprint(bp)
            st = bp.get_editor_property('status')
            L('  compiled', st)
            if 'ERROR' in str(st).upper():
                raise RuntimeError('BP_BossArena does not compile - not saved')
            unreal.EditorAssetLibrary.save_asset(ARENA, only_if_is_dirty=False)
            L('  saved, NewLocation', got)
    L('DONE')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
