# pie_shadow_vent_shots.py - Play pictures of the boss vent with the Shadow's eyes on (12/09, HANDOFF 46). Changes nothing saved.
#   L_MainStage open, StartPIE, then
#   py SVS_TAG='before'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_shadow_vent_shots.py',encoding='utf-8').read())
#   On the start screen it calls BP_BossArena's ShadowIntro (eyes on) and 1.6 s later StartVentThrow (louver opens), runs VentUpdate
#   itself every frame (the start screen's Tick does not), and takes SceneCapture pictures (3D only, no UI) of the vent cut view
#   (VentCamLoc, VentCamFov) and the boss camera (BossCam, full + an 8 deg zoom on the vent). Throwaway Play: the intro lines,
#   laser and part run on afterwards; stop Play after it. SVS_SET = instance-editable arena values to try (PeekOpen, ShadowBodyMax). SVS_MEASURE=True also spawns an SK_Shadow (Play world only) and takes front / side
#   orthographic base-colour pictures to find the face (eyes) in mesh units.
#   svs_<tag>.json: 'pre' (before the eyes), 'peek' (eyes on), 'open' (throw), 'off' (4.5 s after the throw: the eyes have faded out)
#   each with eyes_now, louver pitch, body_visible / body_loc / body_scale, eyes_visible.
# Result: Saved/ClaudeSurvey/sv/<tag>_*.png + svs_<tag>.json, log 'CLAUDE| SVS'
import unreal, json, os, time, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/sv'
os.makedirs(OUTD, exist_ok=True)
try:
    SVS_TAG
except NameError:
    SVS_TAG = 'shot'
try:
    SVS_MEASURE
except NameError:
    SVS_MEASURE = False
try:
    SVS_VARIANTS
except NameError:
    SVS_VARIANTS = []     # extra peek pictures: [{'name': 'p4', 'PeekOpen': 0.4, 'dz': -8.0, 'mat': {'RimStrength': 0.1}}, ...]
try:
    SVS_SET
except NameError:
    SVS_SET = {}          # arena values to try in Play only, e.g. {'PeekOpen': 0.4, 'EyeSize': 0.2}
def _L(*a):
    unreal.log('CLAUDE| SVS ' + ' '.join(str(x) for x in a))
def v3(v):
    return [round(v.x, 1), round(v.y, 1), round(v.z, 1)]
S = {'h': None, 't0': time.time(), 'step': 0, 'next': time.time() + 1.5, 'cap': {}, 'out': {'tag': SVS_TAG, 'pics': []}, 'sk': None}
def cap(w, owner, name, loc, rot, fov, w_=1280, h_=720, source=None, ortho=None):
    key = (w_, h_, str(source), ortho is not None)
    if key not in S['cap']:
        rt = unreal.RenderingLibrary.create_render_target2d(w, w_, h_, unreal.TextureRenderTargetFormat.RTF_RGBA8, unreal.LinearColor(0, 0, 0, 1), False)
        c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=owner)
        c.set_editor_property('texture_target', rt)
        c.set_editor_property('capture_source', source or unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
        c.set_editor_property('capture_every_frame', False)
        c.set_editor_property('capture_on_movement', False)
        c.set_editor_property('always_persist_rendering_state', True)
        if ortho is not None:
            c.set_editor_property('projection_type', unreal.CameraProjectionMode.ORTHOGRAPHIC)
        S['cap'][key] = (c, rt)
    c, rt = S['cap'][key]
    if ortho is not None:
        c.set_editor_property('ortho_width', ortho)
    c.set_world_location_and_rotation(loc, rot, False, True)
    c.set_editor_property('fov_angle', fov)
    c.capture_scene()
    unreal.RenderingLibrary.export_render_target(w, rt, OUTD, '%s_%s.png' % (SVS_TAG, name))
    S['out']['pics'].append(name)
def setp(o, k, v):
    try:
        o.set_editor_property(k, v)
    except Exception:
        unreal.ToolsetLibrary.set_object_properties(o, json.dumps({k: v}))
def look(a, b):
    return unreal.MathLibrary.find_look_at_rotation(a, b)
def _stop(msg):
    if S['h'] is not None:
        unreal.unregister_slate_post_tick_callback(S['h'])
    S['out']['msg'] = msg
    with open(OUTD + '/svs_%s.json' % SVS_TAG, 'w', encoding='utf-8') as f:
        json.dump(S['out'], f, ensure_ascii=False, indent=1)
    _L('stop', msg)
def _tick(dt):
    try:
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('Play stopped'); return
        ars = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C'))
        if not ars:
            return
        ar = ars[0]
        st = S['step']
        if 1 <= st < 4 or st == 6:
            ar.call_method('VentUpdate', (max(float(dt), 0.016),))      # the start screen's Tick does not run it
        if now < S['next']:
            return
        vr = ar.get_editor_property('VentRoot')
        vc = vr.get_world_location()
        cam_loc = ar.get_editor_property('VentCamLoc')
        tgt = unreal.Vector(vc.x - 20.0, vc.y, vc.z)
        bc = ar.get_editor_property('BossCam').get_editor_property('camera_component')
        def state():
            bd = ar.get_editor_property('ShadowBody')
            return {'eyes_now': round(ar.get_editor_property('EyesNow'), 3), 'grill': round(ar.get_editor_property('GrillOpen'), 3),
                    'louver_pitch': round(ar.get_editor_property('VentGrill').get_editor_property('relative_rotation').pitch, 2),
                    'body_visible': bool(bd.is_visible()), 'body_loc': v3(bd.get_world_location()), 'body_scale': v3(bd.get_world_scale()),
                    'eyes_visible': [bool(ar.get_editor_property(n).is_visible()) for n in ('ShadowEyeL', 'ShadowEyeR')]}
        if st == 0:
            S['out']['pre'] = state()                # before the eyes come on: body hidden
            for k, v in SVS_SET.items():
                setp(ar, k, v)
            S['out']['set'] = SVS_SET
            S['out']['vent'] = v3(vc); S['out']['ventcam'] = v3(cam_loc)
            S['out']['bosscam'] = [v3(bc.get_world_location()), round(bc.get_editor_property('field_of_view'), 1)]
            ar.call_method('ShadowIntro')            # eyes on + rattle (+ its lines / vent cut; a throwaway Play)
            S['step'] = 1; S['next'] = now + 1.6; return
        if st == 1:
            S['out']['peek'] = state()
            cap(w, ar, 'vent_peek', cam_loc, look(cam_loc, tgt), ar.get_editor_property('VentCamFov'))
            cap(w, ar, 'boss_peek', bc.get_world_location(), bc.get_world_rotation(), bc.get_editor_property('field_of_view'))
            cap(w, ar, 'boss_zoom_peek', bc.get_world_location(), look(bc.get_world_location(), vc), 8.0)
            S['var_i'] = 0; S['base'] = {}
            body = ar.get_editor_property('ShadowBody')
            for nm in ('ShadowBody', 'ShadowEyeL', 'ShadowEyeR'):
                c = ar.get_editor_property(nm); S['base'][nm] = c.get_editor_property('relative_location')
            S['step'] = 2; S['next'] = now + 0.05; return
        if st == 2:
            if S.get('var_wait'):
                vv = SVS_VARIANTS[S['var_i']]
                S['out'].setdefault('variants', {})[vv['name']] = state()
                cl = unreal.Vector(cam_loc.x, cam_loc.y, float(vv['camz'])) if 'camz' in vv else cam_loc
                cap(w, ar, 'vent_peek_' + vv['name'], cl, look(cl, tgt), ar.get_editor_property('VentCamFov'))
                cap(w, ar, 'boss_zoom_peek_' + vv['name'], bc.get_world_location(), look(bc.get_world_location(), vc), 8.0)
                S['var_wait'] = False; S['var_i'] += 1
            if S['var_i'] < len(SVS_VARIANTS):
                vv = SVS_VARIANTS[S['var_i']]
                if 'PeekOpen' in vv:
                    setp(ar, 'PeekOpen', vv['PeekOpen'])
                dz = float(vv.get('dz', 0.0)) / 1.3          # world cm -> VentRoot units
                for nm, b in S['base'].items():
                    ar.get_editor_property(nm).set_relative_location(unreal.Vector(b.x, b.y, b.z + dz), False, True)
                if 'scale' in vv:
                    # body scaled about its feet (VentRoot units; eyes = body + (-22.7, -16.3 / +13.0, 83) x scale, see build_shadow_vent.py)
                    sc_ = float(vv['scale']); bb = S['base']['ShadowBody']; zb = float(vv.get('zb', bb.z))
                    ar.get_editor_property('ShadowBody').set_relative_location(unreal.Vector(bb.x, bb.y, zb), False, True)
                    ar.get_editor_property('ShadowBody').set_relative_scale3d(unreal.Vector(sc_, sc_, sc_))
                    for nm, lat in (('ShadowEyeL', -16.3), ('ShadowEyeR', 13.0)):
                        ar.get_editor_property(nm).set_relative_location(unreal.Vector(bb.x - 22.7 * sc_, bb.y + lat * sc_, zb + 83.0 * sc_), False, True)
                for k, v in vv.get('mat', {}).items():
                    body = ar.get_editor_property('ShadowBody')
                    for i in range(body.get_num_materials()):
                        mi = body.get_material(i)
                        if not isinstance(mi, unreal.MaterialInstanceDynamic):
                            mi = body.create_dynamic_material_instance(i, mi)
                        if isinstance(v, (list, tuple)):
                            mi.set_vector_parameter_value(k, unreal.LinearColor(v[0], v[1], v[2], 1.0))
                        else:
                            mi.set_scalar_parameter_value(k, float(v))
                S['var_wait'] = True; S['next'] = now + 0.5; return
            ar.call_method('StartVentThrow')         # the louver opens for the throw
            S['step'] = 3; S['next'] = now + 1.3; return
        if st == 3:
            S['out']['open'] = state()
            cap(w, ar, 'vent_open', cam_loc, look(cam_loc, tgt), ar.get_editor_property('VentCamFov'))
            cap(w, ar, 'boss_zoom_open', bc.get_world_location(), look(bc.get_world_location(), vc), 8.0)
            S['step'] = 6; S['next'] = now + 4.5; return     # the throw sets EyesTarget 0 ~2.65 s after StartVentThrow
        if st == 6:
            S['out']['off'] = state()                # eyes faded out: body hidden again
            cap(w, ar, 'vent_off', cam_loc, look(cam_loc, tgt), ar.get_editor_property('VentCamFov'))
            cap(w, ar, 'boss_zoom_off', bc.get_world_location(), look(bc.get_world_location(), vc), 8.0)
            S['step'] = 4; S['next'] = now + 0.2; return
        if st == 4:
            if not SVS_MEASURE:
                _stop('done'); return
            # the game bunny (BP_Jelly) wears SK_Shadow for a moment (Play world only): Idle_Shadow frame 0, paused; base colour
            # = no lighting needed; front / side orthographic pictures, then the bunny mesh comes back
            bun = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C'))[0]
            m = bun.get_component_by_class(unreal.SkeletalMeshComponent)
            S['sk'] = (m, m.get_skeletal_mesh_asset())
            m.set_skeletal_mesh_asset(unreal.load_asset('/Game/_Jelly/Characters/Shadow/SK_Shadow'))
            m.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            m.play_animation(unreal.load_asset('/Game/_Jelly/Characters/Shadow/Anims/Idle_Shadow'), False)
            m.set_position(0.0, False); m.set_play_rate(0.0)
            S['step'] = 5; S['next'] = now + 0.6; return
        if st == 5:
            m = S['sk'][0]
            o = m.get_world_location(); fwd = m.get_right_vector(); up = m.get_up_vector(); rx = m.get_forward_vector()
            sc = m.get_world_scale()
            BC = unreal.SceneCaptureSource.SCS_BASE_COLOR
            mid = o + up * (70.0 * sc.z)
            camf = mid + fwd * 400.0
            cap(w, ar, 'shadow_front', camf, look(camf, mid), 90, 1024, 1024, BC, 160.0 * sc.x)
            cams = mid + rx * 400.0
            cap(w, ar, 'shadow_side', cams, look(cams, mid), 90, 1024, 1024, BC, 160.0 * sc.x)
            c = S['cap'][(1024, 1024, str(BC), True)][0]
            S['out']['measure'] = {'comp_loc': v3(o), 'comp_rot': [round(x, 2) for x in (m.get_world_rotation().roll, m.get_world_rotation().pitch, m.get_world_rotation().yaw)],
                                   'scale': v3(sc), 'mid': v3(mid), 'axes_x_y_z': [v3(rx), v3(fwd), v3(up)], 'ortho': 160.0 * sc.x,
                                   'front_cam': v3(camf), 'side_cam': v3(cams)}
            m.set_skeletal_mesh_asset(S['sk'][1]); m.set_play_rate(1.0)
            _stop('done + measure'); return
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered', SVS_TAG)
