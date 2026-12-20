# pie_f10_probe.py - read only, Play (12/15 오후 5, HANDOFF 71): what F10 (ExhibitReset) opens. Start Play on L_Home (or any map),
#   then py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_f10_probe.py',encoding='utf-8').read(), {})
#   -> calls JellyRemoteSubsystem.ExhibitReset (= F10) after 2 s, then for 8 s logs the level, the top screen and the GM's
#   TitleOn / OpeningOn once a second. Log 'CLAUDE| F10' (it deletes Locker.sav and writes Training.sav like F10 does - run
#   pie_sound_test.py SNT='pre' before (it backs the saves up) and SNT='post' after (it puts them back))
import unreal, time, json
S = {'t0': time.time(), 'done': False, 'reset': False, 'next': 0.0, 'h': None}
def L(*a):
    unreal.log('CLAUDE| F10 ' + ' '.join(str(x) for x in a))
def tick(dt):
    try:
        if S['done']:
            return
        now = time.time() - S['t0']
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            S['done'] = True; unreal.unregister_slate_post_tick_callback(S['h']); L('no game world'); return
        gi = unreal.GameplayStatics.get_game_instance(w)
        rs = None
        for i in range(4):
            o = unreal.find_object(None, gi.get_path_name() + '.JellyRemoteSubsystem_%d' % i)
            if o is not None:
                rs = o
        if not S['reset'] and now > 2.0:
            S['reset'] = True; rs.exhibit_reset(); L('ExhibitReset called'); return
        if S['reset'] and now >= S['next']:
            S['next'] = now + 1.0
            gms = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C'))
            g = gms[0] if gms else None
            def gp(n):
                try:
                    return g.get_editor_property(n) if g else None
                except Exception:
                    return 'n/a'
            L(json.dumps({'t': round(now, 1), 'level': unreal.GameplayStatics.get_current_level_name(w), 'top': str(rs.get_top_screen_name()) if rs else None,
                          'TitleOn': gp('TitleOn'), 'OpeningOn': gp('OpeningOn'), 'fading': rs.is_fading() if rs else None}, ensure_ascii=False, default=str))
        if now > 11.0:
            S['done'] = True; unreal.unregister_slate_post_tick_callback(S['h']); L('done')
    except Exception as ex:
        S['done'] = True; unreal.unregister_slate_post_tick_callback(S['h']); L('ERR', ex)
S['h'] = unreal.register_slate_post_tick_callback(tick)
L('started')
