# pie_anim_sheet.py - PIE contact sheet: hold each animation on the game bunny at a few times and screenshot (no UI) (2026-11-18, HANDOFF.md 14-18)
# Runtime only (camera + bunny animation changed during Play, level NOT changed). Does not start the run: works on the start screen.
# How: StartPIE on L_MainStage (throttle off), then
#   py SHEET=[('Boss_Brace_V3', None), ('Boss_GetUp_V3', [2.0, 3.0, 3.8, 4.3, 4.8])]; COLS=5; TAG='a'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_anim_sheet.py',encoding='utf-8').read())
#   None = COLS times spread over the clip. Camera: CAM_OFS from the bunny (default: its right side, a bit in front).
# Result: Saved/ClaudeSurvey/s4/anim_sheet_<TAG>.json (shot order: anim, time), log 'CLAUDE| SHEET'. Screenshots: Saved/Screenshots/WindowsEditor (console 'shot', no UI).
import unreal, traceback, time, json, os
try:
    SHEET
except NameError:
    SHEET = [('Boss_FightIdle_V3', None)]
try:
    COLS
except NameError:
    COLS = 5
try:
    TAG
except NameError:
    TAG = 'x'
try:
    CAM_OFS
except NameError:
    CAM_OFS = (70.0, 270.0, 55.0)
OUTD = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4'
os.makedirs(OUTD, exist_ok=True)
OUTP = OUTD + '/anim_sheet_' + TAG + '.json'
def _L(*a):
    unreal.log('CLAUDE| SHEET ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'plan': None, 'shots': [], 'done': False}
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    with open(OUTP, 'w', encoding='utf-8') as f:
        json.dump({'shots': S['shots'], 'msg': msg}, f, ensure_ascii=False, indent=1)
    _L('stop:', msg, 'shots', len(S['shots']))
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            if now - S['t0'] > 20:
                _stop('no game world')
            return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        b = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        if b is None or ar is None or pc is None:
            return
        m = b.get_editor_property('SkeletalMesh')
        cam = ar.get_editor_property('BossCam')
        if S['plan'] is None:
            if now - S['t0'] < 2.0:
                return
            bl = b.get_actor_location()
            pos = unreal.Vector(bl.x + CAM_OFS[0], bl.y + CAM_OFS[1], bl.z + CAM_OFS[2])
            look = unreal.Vector(bl.x, bl.y, bl.z + 35.0)
            cam.set_actor_location_and_rotation(pos, unreal.MathLibrary.find_look_at_rotation(pos, look), False, True)
            pc.set_view_target_with_blend(cam, 0.0)
            plan = []; t = now + 0.4
            for name, times in SHEET:
                anim = unreal.load_asset('/Game/_SourceArt/bunny_v3/Anims/' + name)
                if anim is None:
                    _L('missing', name)
                    continue
                L = unreal.AnimationLibrary.get_sequence_length(anim)
                ts = times or [L * (i + 0.5) / COLS for i in range(COLS)]
                plan.append((t, 'play', name, anim)); t += 0.25
                for x in ts:
                    plan.append((t, 'pos', name, x)); plan.append((t + 0.2, 'shot', name, x)); t += 0.3
            plan.append((t + 0.2, 'end', '', None))
            S['plan'] = plan
            S['bunny'] = [round(bl.x), round(bl.y), round(bl.z)]
            _L('plan', len(plan), 'bunny', S['bunny'])
            return
        for item in list(S['plan']):
            if now < item[0]:
                break
            S['plan'].remove(item)
            kind, name, val = item[1], item[2], item[3]
            if kind == 'play':
                m.play_animation(val, False)
                m.set_play_rate(0.0)
                pc.set_view_target_with_blend(cam, 0.0)
            elif kind == 'pos':
                m.set_play_rate(0.0)
                m.set_position(val, False)
            elif kind == 'shot':
                unreal.SystemLibrary.execute_console_command(w, 'shot')
                S['shots'].append([name, round(val, 3)])
            elif kind == 'end':
                _stop('done')
                return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered', TAG, len(SHEET))
