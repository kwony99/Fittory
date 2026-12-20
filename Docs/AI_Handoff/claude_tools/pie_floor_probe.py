# pie_floor_probe.py - how high the bunny's feet are above the floor under it (12/03, HANDOFF 27). Read-only, Play must be running.
#   py FP='probe'; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_floor_probe.py',encoding='utf-8').read())
#   FP='probe'  : where the bunny stands now: floor under it (line trace straight down against the mesh triangles, bunny / player ignored) and the lowest
#                 foot bone, first with the anim it plays (1.5 s), then with its run anim in place (2.5 s) -> gap = lowest foot - floor
#   FP_AT=(x, y) : (optional) also trace the floor at these points (e.g. the boss clearing)
#   FP='track' (+ FP_SEC, default 40): start right after a driver (pie_mainstage_driver.py / pie_sound_test.py 'tut'): every frame anim,
#                 sole height (lowest foot bone - 1.3) - floor under the bunny -> per anim the median of the 0.6 s minimums (contact gap)
#                 -> Saved/ClaudeSurvey/floor/fpt_<map>.json
# Also editor (no Play):  FP='vars' -> BP_Bunny variables with Z / Anim in the name + its mesh component offset
# Result: Saved/ClaudeSurvey/floor/fp_<map>.json, log 'CLAUDE| FP'
import unreal, time, json, os, traceback
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/floor'
os.makedirs(OUTD, exist_ok=True)
def _F(*a):
    unreal.log('CLAUDE| FP ' + ' '.join(str(x) for x in a))
try:
    FP
except NameError:
    FP = 'probe'
try:
    FP_AT
except NameError:
    FP_AT = []
FEET = ['LeftToeBase', 'RightToeBase', 'LeftFoot', 'RightFoot', 'LeftToe_End', 'RightToe_End']
BUNNY = '/Game/_Jelly/Blueprints/BP_Bunny.BP_Bunny_C'
def v3(v):
    return [round(v.x, 2), round(v.y, 2), round(v.z, 2)]
def bunny_vars(obj):
    from editor_toolset.toolsets.blueprint import BlueprintTools as BT
    out = {}
    for v in BT.list_variables(unreal.load_asset('/Game/_Jelly/Blueprints/BP_Bunny'), None):
        n = str(getattr(v, 'name', v))
        if 'Z' in n or 'Anim' in n or 'Speed' in n:
            try:
                x = obj.get_editor_property(n)
                out[n] = x.get_name() if hasattr(x, 'get_name') else (round(x, 3) if isinstance(x, float) else str(x)[:60])
            except Exception as e:
                out[n] = '?'
    return out
try:
    FP_SEC
except NameError:
    FP_SEC = 40.0
if FP == 'track':
    # while a driver plays the level: every frame the anim, the lowest foot bone and the floor (mesh triangles) under the bunny
    W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    R = {'map': W.get_name() if W else None, 'samples': []}
    FEET2 = ['LeftToeBase', 'RightToeBase', 'LeftFoot', 'RightFoot', 'LeftToe_End', 'RightToe_End']
    T = {'h': None, 't0': time.time(), 'done': False}
    def _tfloor(b, comp, ign):
        loc = b.get_actor_location()
        hit = unreal.SystemLibrary.line_trace_single(W, unreal.Vector(loc.x, loc.y, loc.z + 300), unreal.Vector(loc.x, loc.y, loc.z - 800),
                                                     unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ign, unreal.DrawDebugTrace.NONE, True)
        t = hit.to_tuple() if hit is not None else None
        if not t or not t[0]:
            return None, None
        return t[5].z, (t[9].get_actor_label() if t[9] else None)
    def _tstop():
        T['done'] = True
        unreal.unregister_slate_post_tick_callback(T['h'])
        by = {}
        for s_ in R['samples']:
            an, gap = s_[1], s_[5]
            if gap is None:
                continue
            by.setdefault(an, []).append((s_[0], gap))
        st = {}
        for an, v in by.items():
            # per 0.6 s window the smallest gap (= the foot that touches down), then the median of those
            wins = {}
            for t_, g in v:
                wins.setdefault(int(t_ / 0.6), []).append(g)
            mins = sorted(min(x) for x in wins.values())
            st[an] = {'n': len(v), 'contact_gap_median': round(mins[len(mins) // 2], 2) if mins else None,
                      'contact_gap_min': round(mins[0], 2) if mins else None, 'windows': len(mins)}
        R['stats'] = st
        with open(OUTD + '/fpt_%s.json' % R['map'], 'w', encoding='utf-8') as f:
            json.dump(R, f, ensure_ascii=False, indent=0)
        _F('track done', R['map'], json.dumps(st, ensure_ascii=False))
    def _ttick(dt):
        try:
            if T['done']:
                return
            t = time.time() - T['t0']
            if t > FP_SEC:
                _tstop(); return
            bl = unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, BUNNY))
            if not bl:
                return
            b = bl[0]; comp = b.get_editor_property('SkeletalMesh')
            pl = unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'))
            fz, fa = _tfloor(b, comp, [b] + list(pl))
            low = min(comp.get_socket_location(bn).z for bn in FEET2)
            try:
                an = comp.get_anim_instance().get_animation_asset().get_name()
            except Exception:
                an = None
            sole = low - 1.3     # sole of the V4 mesh is 1.3 below the toe bone in the reference pose
            R['samples'].append([round(t, 3), an, round(b.get_actor_location().z, 2), round(comp.get_editor_property('relative_location').z, 2),
                                 fa, round(sole - fz, 2) if fz is not None else None, round(b.get_actor_location().x, 1)])
        except Exception:
            R['err'] = traceback.format_exc(); _tstop()
    T['h'] = unreal.register_slate_post_tick_callback(_ttick)
    _F('track started', R['map'], FP_SEC)
elif FP == 'vars':
    cdo = unreal.get_default_object(unreal.load_class(None, BUNNY))
    R = {'vars': bunny_vars(cdo)}
    _F('vars', json.dumps(R, ensure_ascii=False))
else:
    W = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    R = {'map': W.get_name() if W else None, 'samples': []}
    b = unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, BUNNY))[0]
    comp = b.get_editor_property('SkeletalMesh')
    pl = unreal.GameplayStatics.get_all_actors_of_class(W, unreal.load_class(None, '/Game/_Jelly/Blueprints/BP_Player.BP_Player_C'))
    ign = [b] + list(pl)
    def floor_at(x, y, z):
        # complex = the mesh triangles (the simple collision box of a belt is higher than its visible top)
        hit = unreal.SystemLibrary.line_trace_single(W, unreal.Vector(x, y, z + 300), unreal.Vector(x, y, z - 800),
                                                     unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ign,
                                                     unreal.DrawDebugTrace.NONE, True)
        if hit is None:
            return None
        t = hit.to_tuple()
        # (blocking_hit, initial_overlap, time, distance, location, impact_point, normal, impact_normal, phys_mat, hit_actor, hit_component, ...)
        if not t[0]:
            return None
        a = t[9]; c = t[10]
        return [round(t[5].z, 2), a.get_actor_label() if a else None, c.get_name() if c else None]
    loc = b.get_actor_location()
    R['actor'] = v3(loc)
    R['actor_scale'] = v3(b.get_actor_scale3d())
    R['mesh_rel'] = v3(comp.get_editor_property('relative_location'))
    R['mesh_scale'] = v3(comp.get_editor_property('relative_scale3d'))
    R['vars'] = bunny_vars(b)
    R['floor_here'] = floor_at(loc.x, loc.y, loc.z)
    R['floor_line'] = {dx: floor_at(loc.x + dx, loc.y, loc.z) for dx in (-300, -150, 150, 300, 600)}
    R['floor_side'] = {dy: floor_at(loc.x, loc.y + dy, loc.z) for dy in (-60, -30, 30, 60)}
    R['floor_at'] = {str(p): floor_at(p[0], p[1], loc.z + 200) for p in FP_AT}
    try:
        R['anim_now'] = comp.get_anim_instance().get_animation_asset().get_name()
    except Exception:
        R['anim_now'] = None
    RUN = None
    for nm in ('A_Run_V3', 'Run_V3'):
        RUN = unreal.load_asset('/Game/_SourceArt/bunny_v3/Anims/' + nm)
        if RUN:
            break
    S = {'h': None, 't0': time.time(), 'ph': 'now', 'done': False}
    def lowest():
        best = (1e9, None)
        for bn in FEET:
            try:
                z = comp.get_socket_location(bn).z
            except Exception:
                continue
            if z < best[0]:
                best = (z, bn)
        return best
    def _stop():
        S['done'] = True
        unreal.unregister_slate_post_tick_callback(S['h'])
        fl = R['floor_here'][0] if R['floor_here'] else None
        for ph in ('now', 'run'):
            zs = [s[2] for s in R['samples'] if s[0] == ph]
            if zs:
                R['min_foot_' + ph] = round(min(zs), 2)
                R['gap_' + ph] = round(min(zs) - fl, 2) if fl is not None else None
                srt = sorted(zs); R['median_foot_' + ph] = round(srt[len(srt) // 2], 2)
        R['head_z'] = round(comp.get_socket_location('Head').z, 2)
        with open(OUTD + '/fp_%s.json' % R['map'], 'w', encoding='utf-8') as f:
            json.dump(R, f, ensure_ascii=False, indent=0)
        _F('done', json.dumps({k: R[k] for k in R if k != 'samples'}, ensure_ascii=False))
    def _tick(dt):
        try:
            if S['done']:
                return
            t = time.time() - S['t0']
            z, bn = lowest()
            R['samples'].append([S['ph'], round(t, 3), round(z, 2), bn])
            if S['ph'] == 'now' and t > 1.5:
                if RUN:
                    comp.play_animation(RUN, True)
                S['ph'] = 'run'
            elif S['ph'] == 'run' and t > 4.0:
                _stop()
        except Exception:
            R['err'] = traceback.format_exc(); _stop()
    S['h'] = unreal.register_slate_post_tick_callback(_tick)
    _F('probe started', R['map'], 'run anim', RUN.get_name() if RUN else None)
