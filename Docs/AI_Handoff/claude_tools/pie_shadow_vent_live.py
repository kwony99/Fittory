# pie_shadow_vent_live.py - real-renderer pictures of the vent Shadow (HighResShot = the game's own post process, 12/09)
# Run on L_MainStage during PIE (StartPIE first). The editor window must be on screen (not minimized).
#   py SVL_TAG='a'; SVL_STEPS=['base','nobody','norim','nofog']; exec(open(r'.../pie_shadow_vent_live.py',encoding='utf-8').read())
# From the start screen: ShadowIntro (vent cut, eyes on) -> 2.6 s -> pause the game -> one HighResShot per step
# (each step changes something live, only in this Play) -> log 'SVL done' with the new file names. Then StopPIE.
# Steps: base | probe (log) | set:Var=v (arena float) | matasset:/Game/... (all body slots) | origmats (SK_Shadow's own) | lightloc:x/y/z (VentLight, VentRoot units) | glow:Name=v (MID on ShadowBackGlow) | glowloc:x/y/z | cloc:Comp=x/y/z | cscale:Comp=x/y/z | a;b (several in one picture) | pause | unpause | call:Event | wait:sec (before the picture) | view:boss / view:vent | nobody (hidden, but VentUpdate shows it again) | norim (MID RimStrength 0) | nofog (fog components hidden) |
#        mat:Name=v,... (MID scalar params, vectors as r/g/b) | vis:Comp=0/1 | light:int (VentLight candela)
import unreal, os, json, time
try:
    SVL_TAG
except NameError:
    SVL_TAG = 'a'
try:
    SVL_STEPS
except NameError:
    SVL_STEPS = ['base']
SHOTDIR = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()) + 'Screenshots/WindowsEditor/'

def _L(*a):
    unreal.log('CLAUDE| SVL ' + ' '.join(str(x) for x in a))

def _pie_world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()

def _files():
    try:
        return set(os.listdir(SHOTDIR))
    except Exception:
        return set()

S = {'gmid': None, 'st': 0, 't0': time.time(), 'next': 0.0, 'i': 0, 'mid': None, 'before': _files(), 'out': [], 'h': None}

def _arena(w):
    a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C'))
    return a[0] if a else None

def _mid(ar):
    if S['mid'] is None:
        b = ar.get_editor_property('ShadowBody')
        S['mid'] = b.create_dynamic_material_instance(0)
        for k in range(1, b.get_num_materials()):
            b.set_material(k, S['mid'])
    return S['mid']

def _apply(w, ar, step):
    if ';' in step:
        for sub in step.split(';'):
            _apply(w, ar, sub)
        return
    if step == 'pause' or step == 'unpause':
        unreal.GameplayStatics.set_game_paused(w, step == 'pause'); return
    if step.startswith('call:'):
        ar.call_method(step[5:]); return
    if step.startswith('wait:'):
        S['wait'] = float(step[5:]); return
    if step.startswith('view:'):
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        tgt = ar.get_editor_property('BossCam') if step == 'view:boss' else ar
        pc.set_view_target_with_blend(tgt, 0.0); return
    if step.startswith('cloc:') or step.startswith('cscale:'):
        n, v = step.split(':', 1)[1].split('=')
        x, y, z = [float(t) for t in v.split('/')]
        c = ar.get_editor_property(n)
        if step.startswith('cloc:'):
            c.set_relative_location(unreal.Vector(x, y, z), False, False)
        else:
            c.set_relative_scale3d(unreal.Vector(x, y, z))
        return
    if step == 'base':
        return
    if step == 'nobody':
        ar.get_editor_property('ShadowBody').set_visibility(False); return
    if step == 'norim':
        _mid(ar).set_scalar_parameter_value('RimStrength', 0.0); return
    if step == 'nofog':
        for c in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.ExponentialHeightFog):
            c.get_component_by_class(unreal.ExponentialHeightFogComponent).set_visibility(False)
        return
    if step.startswith('mat:'):
        m = _mid(ar)
        for kv in step[4:].split(','):
            k, v = kv.split('=')
            if '/' in v:
                r, g, b = [float(x) for x in v.split('/')]
                m.set_vector_parameter_value(k, unreal.LinearColor(r, g, b, 1.0))
            else:
                m.set_scalar_parameter_value(k, float(v))
        return
    if step.startswith('vis:'):
        n, v = step[4:].split('=')
        ar.get_editor_property(n).set_visibility(v == '1'); return
    if step.startswith('glow:'):
        gl = ar.get_editor_property('ShadowBackGlow')
        if S.get('gmid') is None:
            S['gmid'] = gl.create_dynamic_material_instance(0)
        for kv in step[5:].split(','):
            k, v = kv.split('=')
            if '/' in v:
                r, g_, b = [float(x) for x in v.split('/')]
                S['gmid'].set_vector_parameter_value(k, unreal.LinearColor(r, g_, b, 1.0))
            else:
                S['gmid'].set_scalar_parameter_value(k, float(v))
        return
    if step.startswith('glowloc:'):
        x, y, z = [float(v) for v in step[8:].split('/')]
        ar.get_editor_property('ShadowBackGlow').set_relative_location(unreal.Vector(x, y, z), False, False); return
    if step.startswith('set:'):
        n, v = step[4:].split('=')
        ar.set_editor_property(n, float(v)); return
    if step.startswith('matasset:'):
        b = ar.get_editor_property('ShadowBody'); m = unreal.load_asset(step[9:])
        for k in range(b.get_num_materials()):
            b.set_material(k, m)
        S['mid'] = None; return
    if step == 'probe':
        b = ar.get_editor_property('ShadowBody')
        gl = ar.get_editor_property('ShadowBackGlow') if 'ShadowBackGlow' in [c.get_name() for c in ar.get_components_by_class(unreal.StaticMeshComponent)] else None
        _L('probe glow', gl.is_visible() if gl else None, gl.get_world_location() if gl else None, 'VentLight', ar.get_editor_property('VentLight').intensity, ar.get_editor_property('VentLight').is_visible())
        _L('probe mats', [x.get_path_name() if x else None for x in b.get_materials()], 'vis', b.is_visible(), 'hidden_in_game', b.get_editor_property('hidden_in_game'),
           'loc', b.get_world_location(), 'scale', b.get_world_scale())
        for a2 in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.Actor):
            for c in a2.get_components_by_class(unreal.SkeletalMeshComponent):
                sk = c.get_editor_property('skeletal_mesh_asset')
                if sk and 'Shadow' in sk.get_name():
                    _L('probe shadow mesh comp', a2.get_name(), c.get_name(), c.get_world_location(), c.is_visible())
        return
    if step.startswith('lightloc:'):
        x, y, z = [float(v) for v in step[9:].split('/')]
        ar.get_editor_property('VentLight').set_relative_location(unreal.Vector(x, y, z), False, False); return
    if step == 'origmats':
        b = ar.get_editor_property('ShadowBody'); sk = b.get_editor_property('skeletal_mesh_asset')
        for k, sm in enumerate(sk.get_editor_property('materials')):
            b.set_material(k, sm.get_editor_property('material_interface'))
        S['mid'] = None; return
    if step.startswith('light:'):
        ar.get_editor_property('VentLight').set_intensity(float(step[6:])); return
    _L('unknown step', step)

def _tick(dt):
    try:
        w = _pie_world()
        now = time.time() - S['t0']
        if w is None:
            if now > 5:
                _L('no game world'); unreal.unregister_slate_post_tick_callback(S['h'])
            return
        ar = _arena(w)
        if ar is None:
            return
        if S['st'] in (1, 2) and not S.get('ticks_itself'):
            ar.call_method('VentUpdate', (max(float(dt), 0.016),))
        if now < S['next']:
            return
        if S['st'] == 0:
            ar.call_method('ShadowIntro')
            S['st'] = 1; S['next'] = now + 2.6; return
        if S['st'] == 1:
            unreal.GameplayStatics.set_game_paused(w, True)
            pc = unreal.GameplayStatics.get_player_controller(w, 0)
            vt = pc.get_view_target()
            cm = unreal.GameplayStatics.get_player_camera_manager(w, 0)
            _L('paused eyes', round(ar.get_editor_property('EyesNow'), 3), 'grill', round(ar.get_editor_property('GrillOpen'), 3),
               'view', vt.get_name() if vt else None, 'cam', cm.get_camera_location(), 'fov', round(cm.get_fov_angle(), 1),
               'body', ar.get_editor_property('ShadowBody').is_visible())
            S['st'] = 2; S['next'] = now + 0.5; return
        if S['st'] == 2:
            if S['i'] >= len(SVL_STEPS):
                S['st'] = 3; S['next'] = now + 2.0; return
            step = SVL_STEPS[S['i']]
            if S.get('applied') != S['i']:
                S['wait'] = 0.6
                _apply(w, ar, step); S['applied'] = S['i']; S['next'] = now + S['wait']; return
            gl = ar.get_editor_property('ShadowBackGlow')
            _L('shot', S['i'], step, 'eyes', round(ar.get_editor_property('EyesNow'), 3), 'body', ar.get_editor_property('ShadowBody').is_visible(),
               'glow', gl.is_visible(), 'louver', round(ar.get_editor_property('VentGrill').get_editor_property('relative_rotation').pitch, 1),
               'view', unreal.GameplayStatics.get_player_controller(w, 0).get_view_target().get_name())
            unreal.SystemLibrary.execute_console_command(w, 'HighResShot 1920x1080')
            S['out'].append(step); S['i'] += 1; S['next'] = now + 1.2; return
        if S['st'] == 3:
            new = sorted(_files() - S['before'])
            _L('done', SVL_TAG, 'steps', S['out'], 'files', new, 'dir', SHOTDIR)
            unreal.unregister_slate_post_tick_callback(S['h'])
    except Exception as e:
        _L('ERR', e)
        try:
            unreal.unregister_slate_post_tick_callback(S['h'])
        except Exception:
            pass

S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered', SVL_TAG, SVL_STEPS)
