# anim_ground_curve.py - how low a bunny anim goes at every moment, measured on the real mesh (12/03 evening, HANDOFF 28).
# Why: GroundDrops (build_ground.py) has ONE value per anim. Stumble_Backwards_V3 (the scare) stands, falls on its bottom and stands
#   again (played backwards = getting up): one value cannot fit both (standing frames floated ~10). A per-time value is written as the
#   anim curve 'GroundDrop' and BP_Bunny UpdateGround adds it (step 'curve' + build_scared.py).
# Two parts:
#   AGC='measure' - Play (L_MainStage open, StartPIE, at the start screen): on the game bunny, for every anim in ANIMS: Play Animation,
#       play rate 0, Set Position at every SAMPLE s -> 2 frames later an orthographic depth picture from the side with only the bunny
#       (SceneCapture, Show Only list, scene depth in a 256 x 256 RGBA16F target, ORTHO cm wide) -> the lowest bunny pixel -> low = its height above the mesh origin.
#       drop = low + MESH_Z - FLOOR (= GroundDrop that puts that point on a main-stage belt, same as build_ground.py's table)
#       -> Saved/ClaudeSurvey/floor/anim_ground_curve.json. The bunny gets Idle_V3 again at the end.
#   AGC='curve'   - editor, not during Play: writes the float curve 'GroundDrop' (a key every STEP s) on the anims in ANIMS and saves
#       them. Key = min(low, 0) + BASE: a body part below the mesh origin (falling, lying, sitting) lifts the bunny so it rests on the
#       floor; while every point is above the origin (standing, a hop) the value stays BASE (= Idle_V3's GroundDrops entry 7.44, so the
#       scare starts and ends at the idle height and hops stay in the air). BP_Bunny's GroundDrops entry of a curved anim must be 0.
# Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/anim_ground_curve.py',encoding='utf-8').read(), {'AGC':'measure'})
# Log 'CLAUDE| AGC'
import unreal, json, os, math, time, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTJ = ROOT + 'Saved/ClaudeSurvey/floor/anim_ground_curve.json'
ANIMP = '/Game/_SourceArt/bunny_v3/Anims/'
try:
    ANIMS
except NameError:
    ANIMS = ['Stumble_Backwards_V3', 'Boss_KnockDown_V3']
try:
    STEP
except NameError:
    STEP = 0.05
try:
    AGC
except NameError:
    AGC = 'measure'
try:
    BASE
except NameError:
    BASE = 7.44
MESH_Z, FLOOR = 14.0, 8.2
RES, ORTHO, SIDE, LIFT = 256, 320.0, 450.0, 80.0
def _L(*a):
    unreal.log('CLAUDE| AGC ' + ' '.join(str(x) for x in a))

if AGC == 'measure':
    S = {'h': None, 'cap': None, 'ai': 0, 'k': 0, 'wait': 0, 'times': None, 'out': {}, 'done': False, 't0': time.time(), 'err': None}
    def _stop(msg):
        S['done'] = True
        unreal.unregister_slate_post_tick_callback(S['h'])
        os.makedirs(os.path.dirname(OUTJ), exist_ok=True)
        with open(OUTJ, 'w', encoding='utf-8') as f:
            json.dump({'msg': msg, 'err': S['err'], 'step': STEP, 'mesh_z': MESH_Z, 'floor': FLOOR, 'anims': S['out']}, f, ensure_ascii=False, indent=0)
        _L('stop', msg, {k: len(v['rows']) for k, v in S['out'].items()})
    def setup_cap(w, owner):
        rt = unreal.RenderingLibrary.create_render_target2d(w, RES, RES, unreal.TextureRenderTargetFormat.RTF_RGBA16F,
                                                            unreal.LinearColor(0, 0, 0, 1), False)
        c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=owner)
        c.set_editor_property('texture_target', rt)
        c.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_SCENE_DEPTH)
        c.set_editor_property('projection_type', unreal.CameraProjectionMode.ORTHOGRAPHIC)
        c.set_editor_property('ortho_width', ORTHO)
        c.set_editor_property('capture_every_frame', False)
        c.set_editor_property('capture_on_movement', False)
        c.set_editor_property('primitive_render_mode', unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
        c.set_editor_property('show_only_actors', [owner])
        S['cap'] = (c, rt)
    def measure(w, b, m):
        c, rt = S['cap']
        o = m.get_world_location()
        f = b.get_actor_forward_vector()
        s = unreal.Vector(-f.y, f.x, 0.0)
        cl = unreal.Vector(o.x + s.x * SIDE, o.y + s.y * SIDE, o.z + LIFT)
        rot = unreal.Rotator(roll=0.0, pitch=0.0, yaw=math.degrees(math.atan2(-s.y, -s.x)))
        c.set_world_location_and_rotation(cl, rot, False, True)
        c.capture_scene()
        px = unreal.RenderingLibrary.read_render_target_raw(w, rt, False)
        if px is None:
            raise RuntimeError('read_render_target_raw failed')
        low_row, hi_row, n = -1, RES, 0
        for i, p in enumerate(px):
            if 1.0 < p.r < SIDE * 3.0:
                r = i // RES
                n += 1
                if r > low_row:
                    low_row = r
                if r < hi_row:
                    hi_row = r
        if low_row < 0:
            return None, None, 0
        cell = ORTHO / RES
        low = cl.z + (RES / 2.0 - (low_row + 1.0)) * cell - o.z
        top = cl.z + (RES / 2.0 - hi_row) * cell - o.z
        return round(low, 2), round(top, 2), n
    def _tick(dt):
        try:
            if S['done']:
                return
            w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
            if w is None:
                _stop('Play stopped'); return
            bs = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C'))
            if not bs:
                return
            if time.time() - S['t0'] < 2.0:
                return
            b = bs[0]
            m = b.get_editor_property('SkeletalMesh')
            if S['cap'] is None:
                setup_cap(w, b)
            if S['ai'] >= len(ANIMS):
                m.play_animation(unreal.load_asset(ANIMP + 'Idle_V3'), True)
                _stop('done'); return
            nm = ANIMS[S['ai']]
            if S['times'] is None:
                a = unreal.load_asset(ANIMP + nm)
                ln = unreal.AnimationLibrary.get_sequence_length(a)
                S['times'] = [round(i * STEP, 3) for i in range(int(ln / STEP + 1e-6) + 1)]
                if S['times'][-1] < ln - 1e-3:
                    S['times'].append(round(ln, 3))
                S['out'][nm] = {'len': round(ln, 3), 'rows': []}
                m.play_animation(a, False)
                m.set_play_rate(0.0)
                S['k'] = 0; S['wait'] = 0
            if S['wait'] == 0:
                m.set_position(S['times'][S['k']], False)
                S['wait'] = 1
                return
            if S['wait'] < 3:
                S['wait'] += 1
                return
            low, top, n = measure(w, b, m)
            t = S['times'][S['k']]
            S['out'][nm]['rows'].append([t, low, top, n, round(m.get_position(), 3),
                                         None if low is None else round(low + MESH_Z - FLOOR, 2)])
            S['k'] += 1; S['wait'] = 0
            if S['k'] >= len(S['times']):
                _L(nm, 'measured', len(S['times']))
                S['ai'] += 1; S['times'] = None
        except Exception:
            S['err'] = traceback.format_exc()
            _stop('error ' + S['err'].replace('\n', ' / '))
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _L('measure started', ANIMS, STEP)

elif AGC == 'curve':
    try:
        if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
            raise RuntimeError('Play is running - stop it first')
        D = json.load(open(OUTJ, encoding='utf-8'))
        AL = unreal.AnimationLibrary
        for nm in ANIMS:
            rows = [r for r in D['anims'][nm]['rows'] if r[1] is not None]
            vals = [round(min(float(r[1]), 0.0) + BASE, 2) for r in rows]
            a = unreal.load_asset(ANIMP + nm)
            names = [str(x) for x in AL.get_animation_curve_names(a, unreal.RawCurveTrackTypes.RCT_FLOAT)]
            if 'GroundDrop' in names:
                AL.remove_curve(a, 'GroundDrop', False)
            AL.add_curve(a, 'GroundDrop', unreal.RawCurveTrackTypes.RCT_FLOAT, False)
            AL.add_float_curve_keys(a, 'GroundDrop', [float(r[0]) for r in rows], vals)
            unreal.EditorAssetLibrary.save_asset(ANIMP + nm, only_if_is_dirty=False)
            back = AL.get_float_keys(a, 'GroundDrop')
            _L(nm, 'curve keys', len(rows), 'read back', len(back[0]) if back else None, 'min', min(vals), 'max', max(vals))
        dirty = []
        for fn in ('get_dirty_content_packages', 'get_dirty_map_packages'):
            dirty += [p.get_name() for p in getattr(unreal.EditorLoadingAndSavingUtils, fn)()]
        _L('dirty after', dirty)
    except Exception:
        _L('ERROR', traceback.format_exc().replace('\n', ' / '))
