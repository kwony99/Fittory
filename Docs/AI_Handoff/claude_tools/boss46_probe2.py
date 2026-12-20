# boss46_probe2.py - read-only survey 2 for boss 4-6 (2026-11-22, HANDOFF.md 14-25). Not during Play. Changes nothing.
#   Run: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/boss46_probe2.py',encoding='utf-8').read())
#   1 door mesh: local vertices + triangles of every section -> door_mesh.json, door material info
#   2 floor height along the exit path (traces start below the ceiling, lamps skipped)
#   3 components (name, class, parent, relative transform) + variable names / values of the level BP_BossArena, BP_Bunny, BP_Drone, BP_Player, GameManager
#   4 WBP_GameOver widget tree (class, parent, slot layout, brush, text) + WBP_Subtitle widget names
#   5 lights + post process near the door, Cam_Boss camera settings, anim lengths, maps, GeometryScript classes, BlueprintTools methods
# Out: Saved/ClaudeSurvey/b46/probe2.json + door_mesh.json. Log CLAUDE_B46P.
import unreal, json, os, math, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUT = ROOT + 'Saved/ClaudeSurvey/b46/'
os.makedirs(OUT, exist_ok=True)
R = {}
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
EAL = unreal.EditorAssetLibrary
V = unreal.Vector
def L(*a):
    unreal.log('CLAUDE_B46P ' + ' '.join(str(x) for x in a))
def v3(v, n=1):
    return [round(v.x, n), round(v.y, n), round(v.z, n)]
def r3(r):
    return [round(r.roll, 2), round(r.pitch, 2), round(r.yaw, 2)]
def safe(f):
    try:
        return f()
    except Exception as ex:
        return 'ERR ' + str(ex)[:100]
def plain(x):
    if isinstance(x, (int, float, bool)) or x is None:
        return x
    if isinstance(x, str):
        return x
    if isinstance(x, unreal.Vector):
        return v3(x, 2)
    if isinstance(x, unreal.Rotator):
        return r3(x)
    if isinstance(x, unreal.Object):
        return x.get_path_name()
    try:
        return [plain(i) for i in list(x)]
    except Exception:
        return str(x)[:160]
def comp_tree(actor):
    out = []
    for c in actor.get_components_by_class(unreal.ActorComponent):
        d = {'name': c.get_name(), 'class': c.get_class().get_name()}
        if isinstance(c, unreal.SceneComponent):
            p = c.get_attach_parent()
            d['parent'] = p.get_name() if p else None
            d['rel_loc'] = v3(c.get_editor_property('relative_location'), 2)
            d['rel_rot'] = r3(c.get_editor_property('relative_rotation'))
            d['rel_scale'] = v3(c.get_editor_property('relative_scale3d'), 3)
            d['world_loc'] = v3(c.get_world_location())
            d['world_rot'] = r3(c.get_world_rotation())
            d['visible'] = safe(lambda: c.get_editor_property('visible'))
            d['hidden_in_game'] = safe(lambda: c.get_editor_property('hidden_in_game'))
            d['mob'] = str(safe(lambda: c.get_editor_property('mobility'))).split('.')[-1].split(':')[0]
        if isinstance(c, unreal.StaticMeshComponent):
            sm = c.static_mesh
            d['mesh'] = sm.get_path_name() if sm else None
            d['mats'] = [safe(lambda i=i: c.get_material(i).get_path_name()) for i in range(c.get_num_materials())]
        if isinstance(c, unreal.SkeletalMeshComponent):
            d['skm'] = safe(lambda: c.get_editor_property('skeletal_mesh_asset').get_path_name())
        if isinstance(c, unreal.LightComponent):
            d['light'] = {'intensity': safe(lambda: c.get_editor_property('intensity')), 'units': str(safe(lambda: c.get_editor_property('intensity_units'))),
                          'radius': safe(lambda: c.get_editor_property('attenuation_radius')), 'color': str(safe(lambda: c.get_editor_property('light_color')))}
        if isinstance(c, unreal.CameraComponent):
            d['cam'] = {'fov': c.get_editor_property('field_of_view'), 'constrain': c.get_editor_property('constrain_aspect_ratio'),
                        'aspect': c.get_editor_property('aspect_ratio'), 'pp_weight': c.get_editor_property('post_process_blend_weight')}
        out.append(d)
    return out
from editor_toolset.toolsets.blueprint import BlueprintTools as BT
def bp_vars(bp):
    try:
        vs = BT.list_variables(bp)
        return [str(getattr(v, 'name', v)) for v in vs]
    except Exception as ex:
        return ['ERR ' + str(ex)[:100]]
def values(actor, names):
    return {n: plain(safe(lambda n=n: actor.get_editor_property(n))) for n in names}
try:
    if unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).is_in_play_in_editor():
        raise RuntimeError('Play is running - stop it first')
    w = UES.get_editor_world()
    R['world'] = w.get_name()
    acts = EAS.get_all_level_actors()
    byc = {}
    door = None; camboss = None
    lights = []; ppv = []
    for a in acts:
        cn = a.get_class().get_name()
        byc.setdefault(cn, []).append(a)
        if isinstance(a, unreal.StaticMeshActor):
            sm = a.static_mesh_component.static_mesh
            if sm and sm.get_name() == 'Industrial_Door_Closed':
                door = a
        if a.get_actor_label() == 'Cam_Boss':
            camboss = a
        loc = a.get_actor_location()
        if isinstance(a, unreal.Light) and 50500 < loc.x < 54700:
            lc = a.get_component_by_class(unreal.LightComponent)
            lights.append({'label': a.get_actor_label(), 'class': cn, 'loc': v3(loc), 'rot': r3(a.get_actor_rotation()),
                           'intensity': safe(lambda: lc.get_editor_property('intensity')), 'units': str(safe(lambda: lc.get_editor_property('intensity_units'))),
                           'radius': safe(lambda: lc.get_editor_property('attenuation_radius')), 'color': str(safe(lambda: lc.get_editor_property('light_color'))),
                           'mob': str(safe(lambda: lc.get_editor_property('mobility'))).split('.')[-1].split(':')[0],
                           'shadows': safe(lambda: lc.get_editor_property('cast_shadows'))})
        if cn == 'PostProcessVolume':
            s = a.get_editor_property('settings')
            ppv.append({'label': a.get_actor_label(), 'unbound': safe(lambda: a.get_editor_property('unbound')), 'loc': v3(loc),
                        'ae': {k: plain(safe(lambda k=k: s.get_editor_property(k))) for k in (
                            'override_auto_exposure_method', 'auto_exposure_method', 'override_auto_exposure_min_brightness', 'auto_exposure_min_brightness',
                            'override_auto_exposure_max_brightness', 'auto_exposure_max_brightness', 'override_auto_exposure_bias', 'auto_exposure_bias',
                            'override_bloom_intensity', 'bloom_intensity', 'override_auto_exposure_apply_physical_camera_exposure')}})
    R['lights'] = lights
    R['ppv'] = ppv
    R['class_counts'] = {k: len(v) for k, v in byc.items() if k.startswith('BP_')}
    # 1 door mesh
    if door:
        smc = door.static_mesh_component
        sm = smc.static_mesh
        dm = {'mesh': sm.get_path_name(), 'xf': {'loc': v3(door.get_actor_location(), 2), 'rot': r3(door.get_actor_rotation()), 'scale': v3(door.get_actor_scale3d(), 4)},
              'sections': []}
        for si in range(sm.get_num_sections(0)):
            sec = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 0, si)
            dm['sections'].append({'verts': [[round(p.x, 3), round(p.y, 3), round(p.z, 3)] for p in sec[0]], 'tris': [int(i) for i in sec[1]],
                                   'uv': [[round(u.x, 4), round(u.y, 4)] for u in sec[3]] if len(sec) > 3 else []})
        json.dump(dm, open(OUT + 'door_mesh.json', 'w'), separators=(',', ':'))
        mat = smc.get_material(0)
        mi = {'path': mat.get_path_name(), 'class': mat.get_class().get_name()}
        if isinstance(mat, unreal.MaterialInstance):
            par = mat.get_editor_property('parent')
            mi['parent'] = par.get_path_name() if par else None
            mi['tex_params'] = [[str(p.get_editor_property('parameter_info').get_editor_property('name')), plain(p.get_editor_property('parameter_value'))]
                                for p in mat.get_editor_property('texture_parameter_values')]
            mi['scalar_params'] = [[str(p.get_editor_property('parameter_info').get_editor_property('name')), p.get_editor_property('parameter_value')]
                                   for p in mat.get_editor_property('scalar_parameter_values')]
        if isinstance(mat, unreal.Material):
            mi['blend'] = str(mat.get_editor_property('blend_mode'))
            mi['shading'] = str(mat.get_editor_property('shading_model'))
            mi['textures'] = safe(lambda: [t.get_path_name() for t in unreal.MaterialEditingLibrary.get_used_textures(mat)])
        R['door'] = {'label': door.get_actor_label(), 'xf': dm['xf'], 'sections': len(dm['sections']), 'verts': [len(s['verts']) for s in dm['sections']],
                     'mat': mi, 'mob': str(smc.get_editor_property('mobility')), 'collision': str(smc.get_collision_profile_name())}
        L('door', R['door']['sections'], R['door']['verts'])
    # 2 floor profile along the exit path
    def trace_down(x, y, z0=1500.0, z1=-400.0):
        z = z0
        for k in range(6):
            res = unreal.SystemLibrary.line_trace_single(w, V(x, y, z), V(x, y, z1), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [], unreal.DrawDebugTrace.NONE, True)
            hit = res[1] if isinstance(res, tuple) else res
            if hit is None:
                return None
            t = hit.to_tuple()
            if not t[0]:
                return None
            hz = t[4].z
            act = t[9]
            if hz > 700.0:
                z = hz - 3.0
                continue
            return [round(hz, 1), act.get_actor_label() if act else None]
        return None
    prof = {}
    for yy in (0.0, -60.0, 60.0, -150.0, 150.0):
        rows = []
        x = 50400.0
        while x <= 53200.0:
            rows.append([x] + (trace_down(x, yy) or [None, None]))
            x += 10.0
        prof[str(int(yy))] = rows
    R['floor'] = prof
    side = []
    for xx in range(50300, 51501, 50):
        for yy in range(-1050, 1051, 50):
            h = trace_down(float(xx), float(yy))
            side.append([xx, yy] + (h or [None, None]))
    R['arena_grid'] = side
    L('floor done')
    # 3 game actors
    def pick(cn):
        return byc.get(cn, [])
    ar = pick('BP_BossArena_C')
    if ar:
        a = ar[0]
        bp = unreal.load_asset('/Game/_Jelly/Blueprints/BP_BossArena')
        R['arena'] = {'loc': v3(a.get_actor_location()), 'comps': comp_tree(a), 'vars': bp_vars(bp),
                      'vals': values(a, ['HomeX', 'LaserFloorZ', 'StunPos', 'DroneHome', 'StunTime', 'DroneMaxHP', 'AttackMax', 'BossActive', 'IntroStarted'])}
    bn = pick('BP_Bunny_C')
    if bn:
        a = bn[0]
        bp = unreal.load_asset('/Game/_Jelly/Blueprints/BP_Bunny')
        R['bunny'] = {'label': a.get_actor_label(), 'loc': v3(a.get_actor_location()), 'rot': r3(a.get_actor_rotation()), 'comps': comp_tree(a), 'vars': bp_vars(bp),
                      'vals': values(a, ['BaseZ', 'PendingBaseZ', 'TurnYaw', 'SavedTurnYaw', 'RunSpeed', 'LaneConstSpeed', 'TargetY', 'JumpZ', 'LaneWidth', 'MaxRunSpeed'])}
    dr = pick('BP_Drone_C')
    if dr:
        a = dr[0]
        R['drone'] = {'label': a.get_actor_label(), 'comps': comp_tree(a), 'vars': bp_vars(unreal.load_asset(a.get_class().get_path_name().split('.')[0])),
                      'vals': values(a, ['HoverAmp', 'HoverSpeed', 'RotorSpeed', 'RotorBoost', 'WaitForIntro', 'HomeLoc'])}
    pl = pick('BP_Player_C')
    if pl:
        a = pl[0]
        R['player'] = {'loc': v3(a.get_actor_location()), 'vars': bp_vars(unreal.load_asset(a.get_class().get_path_name().split('.')[0])),
                       'vals': values(a, ['SuccessCount', 'WindGauge', 'WindMax', 'IsDead', 'MainRunSpeed'])}
    for cn in byc:
        if 'GameManager' in cn:
            a = byc[cn][0]
            R['gm'] = {'class': cn, 'vars': bp_vars(unreal.load_asset(a.get_class().get_path_name().split('.')[0]))}
    if camboss:
        cc = camboss.camera_component
        pps = cc.get_editor_property('post_process_settings')
        R['camboss'] = {'loc': v3(camboss.get_actor_location()), 'rot': r3(camboss.get_actor_rotation()), 'fov': cc.get_editor_property('field_of_view'),
                        'constrain': cc.get_editor_property('constrain_aspect_ratio'), 'aspect': cc.get_editor_property('aspect_ratio'),
                        'pp_weight': cc.get_editor_property('post_process_blend_weight'),
                        'ae_bias_override': plain(safe(lambda: pps.get_editor_property('override_auto_exposure_bias'))),
                        'ae_bias': plain(safe(lambda: pps.get_editor_property('auto_exposure_bias')))}
    L('actors done')
    # 4 widgets
    UMG = unreal.get_default_object(unreal.UMGToolSet)
    def as_obj(v):
        if isinstance(v, str):
            return unreal.find_object(None, v.split("'")[1] if "'" in v else v)
        return v
    def brush_info(b):
        try:
            ro = b.get_editor_property('resource_object')
            return {'res': ro.get_path_name() if ro else None, 'size': plain(b.get_editor_property('image_size')),
                    'draw': str(b.get_editor_property('draw_as')).split('.')[-1], 'tint': str(b.get_editor_property('tint_color'))[:90]}
        except Exception as ex:
            return 'ERR ' + str(ex)[:80]
    def widget_tree(wbp):
        out = []
        res = UMG.call_method('GetWidgets', (wbp,))
        for info in res.get_editor_property('widgets'):
            wd = as_obj(info.get_editor_property('widget'))
            if wd is None:
                continue
            d = {'name': wd.get_name(), 'class': wd.get_class().get_name()}
            p = safe(lambda: wd.get_parent())
            d['parent'] = p.get_name() if isinstance(p, unreal.Object) else None
            d['var'] = safe(lambda: wd.get_editor_property('is_variable'))
            d['vis'] = str(safe(lambda: wd.get_editor_property('visibility'))).split('.')[-1]
            d['opacity'] = safe(lambda: wd.get_editor_property('render_opacity'))
            sl = safe(lambda: wd.get_editor_property('slot'))
            if isinstance(sl, unreal.CanvasPanelSlot):
                ld = sl.get_editor_property('layout_data')
                o = ld.get_editor_property('offsets'); an = ld.get_editor_property('anchors')
                d['slot'] = {'off': [o.left, o.top, o.right, o.bottom], 'amin': plain(an.get_editor_property('minimum')), 'amax': plain(an.get_editor_property('maximum')),
                             'align': plain(ld.get_editor_property('alignment')), 'auto': sl.get_editor_property('auto_size'), 'z': sl.get_editor_property('z_order')}
            elif isinstance(sl, unreal.Object):
                d['slot'] = sl.get_class().get_name()
            if isinstance(wd, unreal.Image):
                d['brush'] = brush_info(wd.get_editor_property('brush'))
                d['color'] = str(safe(lambda: wd.get_editor_property('color_and_opacity')))[:90]
            if isinstance(wd, unreal.TextBlock):
                d['text'] = str(wd.get_editor_property('text'))
                f = wd.get_editor_property('font')
                d['font'] = {'size': safe(lambda: f.get_editor_property('size')), 'obj': plain(safe(lambda: f.get_editor_property('font_object'))),
                             'face': str(safe(lambda: f.get_editor_property('typeface_font_name')))}
                d['color'] = str(safe(lambda: wd.get_editor_property('color_and_opacity')))[:120]
            if isinstance(wd, unreal.Button):
                st = wd.get_editor_property('widget_style')
                d['style'] = {k: brush_info(st.get_editor_property(k)) for k in ('normal', 'hovered', 'pressed')}
            if isinstance(wd, unreal.ProgressBar):
                st = wd.get_editor_property('widget_style')
                d['bar'] = {'fill': brush_info(st.get_editor_property('fill_image')), 'bg': brush_info(st.get_editor_property('background_image')),
                            'fillcol': str(wd.get_editor_property('fill_color_and_opacity'))[:90], 'pct': wd.get_editor_property('percent')}
            out.append(d)
        return out
    wbps = [p.split('.')[0] for p in EAL.list_assets('/Game/_Jelly', recursive=True, include_folder=False) if p.split('/')[-1].split('.')[0] in ('WBP_GameOver', 'WBP_Subtitle', 'WBP_MainStageStart', 'WBP_StageClear')]
    R['wbps'] = wbps
    for p in wbps:
        nm = p.split('/')[-1]
        wbp = unreal.load_asset(p)
        tree = widget_tree(wbp)
        if nm == 'WBP_GameOver':
            R['gameover'] = {'path': p, 'tree': tree, 'vars': bp_vars(wbp)}
        elif nm == 'WBP_Subtitle':
            R['subtitle'] = {'path': p, 'tree': [{k: d.get(k) for k in ('name', 'class', 'parent', 'var', 'vis')} for d in tree], 'vars': bp_vars(wbp)}
        else:
            R.setdefault('other_wbp', {})[nm] = {'path': p, 'n': len(tree)}
    L('widgets done', wbps)
    # 5 misc
    an = {}
    for nm in ('A_Run_V3', 'Boss_Victory_V3', 'Boss_Punch_V3', 'Jumping_V3', 'Boss_FightIdle_V3', 'Idle_V3', 'Boss_Walk_V3', 'Running_Slide_V3'):
        a = unreal.load_asset('/Game/_SourceArt/bunny_v3/Anims/' + nm)
        an[nm] = safe(lambda: a.get_play_length()) if a else None
    R['anim_len'] = an
    try:
        reg = unreal.AssetRegistryHelpers.get_asset_registry()
        maps = reg.get_assets_by_class(unreal.TopLevelAssetPath('/Script/Engine', 'World'))
        R['maps'] = sorted(str(m.package_name) for m in maps if str(m.package_name).startswith('/Game'))
    except Exception as ex:
        R['maps'] = 'ERR ' + str(ex)[:100]
    R['fx'] = [p.split('.')[0] for p in EAL.list_assets('/Game/_Jelly/FX', recursive=True, include_folder=False)]
    R['go_tex'] = [p.split('.')[0] for p in EAL.list_assets('/Game/_Jelly/UI/Textures/GameOver', recursive=True, include_folder=False)]
    gs = [n for n in dir(unreal) if n.startswith('GeometryScript')]
    R['geometry_script'] = {'n': len(gs), 'some': gs[:40]}
    R['bt_methods'] = [m for m in dir(BT) if not m.startswith('_')]
    json.dump(R, open(OUT + 'probe2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    L('DONE', 'door' if door else 'NO DOOR', 'gameover' if 'gameover' in R else 'NO GAMEOVER')
except Exception:
    L('ERR', traceback.format_exc().replace('\n', ' / '))
    json.dump(R, open(OUT + 'probe2.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
