# pie_ground_shots.py - Play only, changes nothing: the game bunny's feet against the floor, side pictures (12/03, HANDOFF 27)
#   StartPIE (L_MainStage or L_JellyRoom), then
#   py GSH_PHASE='before'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_ground_shots.py',encoding='utf-8').read())
# For each job (place, anim): bunny moved to X (lane and height stay), RunSpeed 0, the anim plays (looping) - 'low' = frozen on the frame
# where its lowest foot is lowest - then two SceneCapture pictures from the side (feet close-up, whole bunny) + numbers:
# sole (lowest foot bone - 1.3) minus the floor under the bunny (sphere trace radius 12 against the mesh triangles).
# Jobs: GSH_JOBS = [(tag, x or None, anim, 'loop' / 'low'), ...] (default per map below)
# Result: Saved/ClaudeSurvey/floor/shots/<map>_<phase>_<tag>_{feet,body}.png + ground_shots_<map>_<phase>.json, log 'CLAUDE| GSH'
import unreal, json, os, time, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/floor/shots'
os.makedirs(OUTD, exist_ok=True)
ANIMS = '/Game/_SourceArt/bunny_v3/Anims/'
FEET = ['LeftToeBase', 'RightToeBase', 'LeftFoot', 'RightFoot', 'LeftToe_End', 'RightToe_End']
def _L(*a):
    unreal.log('CLAUDE| GSH ' + ' '.join(str(x) for x in a))
try:
    GSH_PHASE
except NameError:
    GSH_PHASE = 'before'
W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
MAP = W.get_name().replace('UEDPIE_0_', '') if W else None
try:
    GSH_JOBS
except NameError:
    if MAP and 'JellyRoom' in MAP:
        GSH_JOBS = [('start_idle', None, 'Idle_V3', 'loop'), ('start_warmup', None, 'A_Warmup_WaistRoll', 'loop'),
                    ('start_squat', None, 'Air_Squat_Bent_Arms_V3', 'low'), ('start_run', None, 'A_Run_V3', 'low')]
    else:
        GSH_JOBS = [('belt_idle', 47000.0, 'Idle_V3', 'loop'), ('belt_run', 47000.0, 'A_Run_V3', 'low'),
                    ('belt_warmup', 47000.0, 'A_Warmup_WaistRoll', 'loop'),
                    ('deck_idle', 50650.0, 'Idle_V3', 'loop'), ('deck_fight', 50650.0, 'Boss_FightIdle_V3', 'loop'),
                    ('deck_knock', 50650.0, 'Boss_KnockDown_V3', 'low'), ('deck2_fight', 50300.0, 'Boss_FightIdle_V3', 'loop')]
S = {'h': None, 'done': False, 'jobs': list(GSH_JOBS), 'cur': None, 'stage': 0, 't': 0.0, 'probe': [], 'rows': [], 'cap': None, 'err': None}
def one(path):
    a = unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, path))
    return a[0] if a else None
B = one('/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C')
M = B.get_editor_property('SkeletalMesh') if B else None
def floor_at(x, y, g):
    h = unreal.SystemLibrary.sphere_trace_single(W, unreal.Vector(x, y, g + 45), unreal.Vector(x, y, g - 60), 12.0,
                                                 unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [B], unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h is not None else None
    if not t or not t[0]:
        return None, None
    return t[5].z, (t[9].get_actor_label() if t[9] else None)
def sole():
    return min(M.get_socket_location(b).z for b in FEET) - 1.3
def cap(name, loc, tgt, fov):
    if S['cap'] is None:
        rt = unreal.RenderingLibrary.create_render_target2d(W, 960, 720, unreal.TextureRenderTargetFormat.RTF_RGBA8,
                                                            unreal.LinearColor(0, 0, 0, 1), False)
        c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=B)
        c.set_editor_property('texture_target', rt)
        c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        c.set_editor_property('capture_every_frame', False)
        c.set_editor_property('capture_on_movement', False)
        c.set_editor_property('always_persist_rendering_state', True)
        S['cap'] = (c, rt)
    c, rt = S['cap']
    c.set_world_location_and_rotation(loc, unreal.MathLibrary.find_look_at_rotation(loc, tgt), False, True)
    c.set_editor_property('fov_angle', fov)
    c.capture_scene()
    fn = '%s_%s_%s.png' % (MAP, GSH_PHASE, name)
    unreal.RenderingLibrary.export_render_target(W, rt, OUTD, fn)
    return fn
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    out = {'map': MAP, 'phase': GSH_PHASE, 'rows': S['rows'], 'msg': msg, 'err': S['err']}
    with open(OUTD + '/../ground_shots_%s_%s.json' % (MAP, GSH_PHASE), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    _L('stop', msg, json.dumps([[r['tag'], r['anim_now'], r['floor'], r['gap'], r['mesh_z']] for r in S['rows']], ensure_ascii=False))
def _tick(dt):
    try:
        if S['done']:
            return
        if unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world() is None:
            _stop('Play stopped'); return
        S['t'] += dt
        if S['cur'] is None:
            if not S['jobs']:
                _stop('done'); return
            S['cur'] = S['jobs'].pop(0); S['stage'] = 0; S['t'] = 0.0; S['probe'] = []
            tag, x, an, mode = S['cur']
            try:
                B.set_editor_property('RunSpeed', 0.0)
            except Exception:
                pass
            l = B.get_actor_location()
            if x is not None:
                B.set_actor_location(unreal.Vector(x, l.y, l.z), False, True)
            M.play_animation(unreal.load_asset(ANIMS + an), True)
            M.set_play_rate(1.0)
            return
        tag, x, an, mode = S['cur']
        if S['stage'] == 0:
            if S['t'] < 0.5:
                return
            if mode == 'low':
                ln = unreal.AnimationLibrary.get_sequence_length(unreal.load_asset(ANIMS + an))
                S['ln'] = ln; S['k'] = 0; S['n'] = 24
                M.set_play_rate(0.0)
                M.set_position(0.0, False)
                S['stage'] = 1
            else:
                S['stage'] = 3
            S['t'] = 0.0
            return
        if S['stage'] == 1:
            # one frame per sample: the pose of set_position is evaluated on the next tick
            if S['k'] > 0:
                S['probe'].append((sole(), M.get_position()))
            if S['k'] >= S['n']:
                best = min(S['probe'])[1]
                M.set_position(best, False)
                S['stage'] = 2; S['t'] = 0.0
                return
            M.set_position(S['ln'] * S['k'] / S['n'], False)
            S['k'] += 1
            return
        if S['stage'] == 2:
            if S['t'] < 0.15:
                return
            S['stage'] = 3; S['t'] = 0.0
            return
        if S['stage'] == 3:
            if S['t'] < 0.1:
                return
            l = B.get_actor_location()
            jz = 0.0
            try:
                jz = B.get_editor_property('JumpZ')
            except Exception:
                pass
            g = l.z - jz
            fz, fa = floor_at(l.x, l.y, g)
            so = sole()
            fl = fz if fz is not None else g + 8.2
            f1 = cap(tag + '_feet', unreal.Vector(l.x, l.y + 230.0, fl + 14.0), unreal.Vector(l.x, l.y, fl + 9.0), 28.0)
            f2 = cap(tag + '_body', unreal.Vector(l.x - 120.0, l.y + 330.0, fl + 70.0), unreal.Vector(l.x, l.y, fl + 48.0), 40.0)
            try:
                a = M.get_anim_instance().get_animation_asset(); anow = a.get_name() if a else None
            except Exception:
                anow = None
            S['rows'].append({'tag': tag, 'anim': an, 'anim_now': anow, 'pos': round(M.get_position(), 3), 'loc': [round(l.x, 1), round(l.y, 1), round(l.z, 2)],
                              'floor': round(fz, 2) if fz is not None else None, 'floor_actor': fa, 'sole': round(so, 2),
                              'gap': round(so - fz, 2) if fz is not None else None,
                              'mesh_z': round(M.get_editor_property('relative_location').z, 2), 'pics': [f1, f2]})
            _L('job', tag, anow, 'gap', S['rows'][-1]['gap'], 'floor', S['rows'][-1]['floor'], fa)
            M.set_play_rate(1.0)
            S['cur'] = None
    except Exception:
        S['err'] = traceback.format_exc()
        _stop('error ' + S['err'].replace('\n', ' / '))
if W is None or B is None:
    _L('no Play world or no bunny')
else:
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('started', MAP, GSH_PHASE, len(S['jobs']))
