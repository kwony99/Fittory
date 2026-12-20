# pause_state_probe.py - during Play: what BP_GameManager.PauseKey reads (12/15, HANDOFF 74). Log 'CLAUDE| PSP'
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pause_state_probe.py',encoding='utf-8').read(), {})
import unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
def one(path):
    a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
    return a
gms = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
pls = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
def pv(o, n):
    try:
        return o.get_editor_property(n)
    except Exception as e:
        return 'ERR ' + str(e)[:60]
out = {'level': unreal.GameplayStatics.get_current_level_name(w), 'gms': len(gms), 'players': [p.get_name() for p in pls]}
for g in gms:
    pr = pv(g, 'PlayerRef')
    out[g.get_name()] = {k: str(pv(g, k)) for k in ('RunStarted', 'BossActive', 'GameOverShown', 'IsMainStage', 'WaitingStart', 'TitleOn', 'OpeningOn', 'WakeOn')}
    out[g.get_name()]['PlayerRef'] = pr.get_name() if pr else None
    out[g.get_name()]['PlayerRef.IsWarmingUp'] = str(pv(pr, 'IsWarmingUp')) if pr else None
for p in pls:
    out[p.get_name() + '.IsWarmingUp'] = str(pv(p, 'IsWarmingUp'))
    v = p.get_actor_location()
    out['player_pos'] = [round(v.x), round(v.y), round(v.z)]
    for k in ('IsRunning', 'RunSpeed', 'MainRunSpeed', 'ObliquePracticing', 'ChallengeActive', 'IsStumbling', 'IsDead', 'CurrentLane', 'Speed'):
        out['p.' + k] = str(pv(p, k))
out['game_time'] = round(unreal.GameplayStatics.get_time_seconds(w), 2)
out['paused'] = unreal.GameplayStatics.is_game_paused(w)
gi = unreal.GameplayStatics.get_game_instance(w)
for i in range(4):
    rm = unreal.find_object(None, gi.get_path_name() + '.JellyRemoteSubsystem_%d' % i)
    if rm:
        out['top'] = (rm.get_top_screen_name(), rm.get_selected_name()); break
ws = []
for x in unreal.ObjectIterator(unreal.UserWidget):
    try:
        if x.get_world() == w and x.is_in_viewport():
            ws.append(x.get_class().get_name())
    except Exception:
        pass
out['widgets'] = sorted(set(ws))
unreal.log('CLAUDE| PSP ' + str(out))
