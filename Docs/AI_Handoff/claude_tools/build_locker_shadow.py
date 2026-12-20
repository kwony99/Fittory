# build_locker_shadow.py - Shadow in the locker's character panel, preview only (2026-12-08, HANDOFF 41)
#   User 12/08: Shadow (the cat plush who peeks from the vent) goes into the locker's character slot; he is for Capstone 2,
#   so for now he is only put in: the 2nd character card shows him, clicking it shows him on the ring (the bunny steps away),
#   the skin panel shows his one default card and a grey "곧 공개" button. Clicking the bunny card brings the bunny back.
#   The game itself stays bunny-only.
# Steps (P = {'steps': [...]}, each can run again):
#   'check'   read only
#   'actor'   L_Home (must be the open level): SkeletalMeshActor Home_Shadow on Home_Bunny's spot / turn / scale, SK_Shadow playing
#             Idle_Shadow, Render CustomDepth (the locker room picture keeps only Custom Depth things), Hidden In Game, tag ShadowPreview
#   'thumb'   card photo of Home_Shadow like skin_thumbs.py's '_card' shots (same camera as the bunny cards)
#             -> Saved/ClaudeSurvey/shadow/thumbs/thumb_Shadow_card_ldr/hdr.png (then make_shadow_tex.py outside Unreal)
#   'tex'     Docs/UI_Source/Locker/textures_v2/T_UI_SkinHead_Shadow.png / T_UI_CharHead_Shadow.png -> /Game/_Jelly/Home/UI/Textures/
#             (settings copied from T_UI_SkinHead_Default / T_UI_CharHead_Bunny)
#   (widgets: spec_locker_shadow.py adds them to spec_WBP_Locker.json, then build_home_ui.py with the Locker spec_v2 folder)
#   'mgr'     BP_HomeManager: variable ShadowActor (instance editable), function SetCharPreview(Shadow):
#             Set Actor Hidden In Game (Bunny ← Shadow) ▷ Is Valid (ShadowActor) ▷ Set Actor Hidden In Game (ShadowActor ← NOT Shadow)
#             ▷ Set Actor Rotation (ShadowActor ← (0, TurnYaw, 0)); StopLocker: ... Delay ▷ SetCharPreview(false) ▷ ApplySkin ...
#   'locker'  WBP_Locker: variable ShadowView, function ApplyShadowView (card frames, skin scroll / Shadow card, name plate, label,
#             grey "곧 공개" button) called at the end of Refresh, On Clicked Btn_CharShadow / Btn_CharBunny ▷ Set ShadowView
#             ▷ Mgr.SetCharPreview ▷ Refresh.  (build_locker2_logic.py 'locker' clears this graph - run this step again after it)
#   'level'   L_Home HomeManager instance ShadowActor = Home_Shadow -> Save Current Level
# Run (editor not in Play, L_Home open):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/build_locker_shadow.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Log 'CLAUDE| LKS', result Saved/ClaudeSurvey/shadow/build_locker_shadow.json
import unreal, json, os, math, traceback

ROOT = 'C:/UnrealProjects/Capstone1_Project/'
exec(open(ROOT + 'Docs/AI_Handoff/claude_tools/bp_build_helpers.py', encoding='utf-8').read(), globals())
OUTD = ROOT + 'Saved/ClaudeSurvey/shadow/'
SH_LABEL, BUNNY_LABEL, TAG = 'Home_Shadow', 'Home_Bunny', 'ShadowPreview'
SH_MESH = '/Game/_Jelly/Characters/Shadow/SK_Shadow'
SH_ANIM = '/Game/_Jelly/Characters/Shadow/Anims/Idle_Shadow'
UIT = '/Game/_Jelly/Home/UI/Textures'
TEX_SRC = ROOT + 'Docs/UI_Source/Locker/textures_v2/'
NEW_TEX = {'T_UI_SkinHead_Shadow': 'T_UI_SkinHead_Default', 'T_UI_CharHead_Shadow': 'T_UI_CharHead_Bunny'}
TEX_PROPS = ['compression_settings', 'srgb', 'mip_gen_settings', 'lod_group', 'filter', 'never_stream', 'address_x', 'address_y']
WL = UIP + '/WBP_Locker'
CARD = dict(w=1000, h=920, dist=760.0, dir_yaw=138.0, cz=232.0, tz=240.0, fov=28.0, t=0.5)   # skin_thumbs.py '_card'
SHADOW_TEXT = {'name': '섀도우', 'level': '곧 공개', 'label': '섀도우 기본 스킨', 'locked': '곧 공개'}
BUNNY_TEXT = {'name': '버니', 'level': 'Lv. 01'}
P = globals().get('P') or {'steps': ['check']}
RES = {'steps': list(P['steps']), 'errors': [], 'log': []}
EAS = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
UES = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)


def L(*a):
    s = ' '.join(str(x) for x in a)
    RES['log'].append(s)
    unreal.log('CLAUDE| LKS ' + s)


def title(n):
    return str(n.get_node_title()).split('\n')[0]


def low(n):
    return title(n).replace(' ', '').lower()


def ev_name(n):
    try:
        return str(n.get_editor_property('custom_function_name'))
    except Exception:
        return title(n)


def linked(p):
    return [q.get_owning_node() for q in p.list_connected_pins()]


def find_actor(label):
    for a in EAS.get_all_level_actors():
        if a.get_actor_label() == label:
            return a
    return None


def widget_vars(wbp):
    # widgets of the designer tree that are variables (BlueprintTools.list_variables lists member variables only)
    out = []
    try:
        for info in UMG.call_method('GetWidgets', (wbp,)).get_editor_property('widgets'):
            wd = info.get_editor_property('widget')
            if isinstance(wd, str):
                wd = unreal.find_object(None, wd.split("'")[1] if "'" in wd else wd)
            if wd is not None:
                try:
                    if wd.get_editor_property('is_variable'):
                        out.append(wd.get_name())
                except Exception:
                    out.append(wd.get_name())
    except Exception as ex:
        L('GetWidgets failed', ex)
    return out


def node_errors(bp, graphs):
    errs, total = [], 0
    for gname in graphs:
        try:
            gg = BT.get_graph(bp, gname)
        except Exception:
            continue
        for n in BT.find_nodes(gg, ''):
            total += 1
            try:
                js = unreal.ToolsetLibrary.get_object_properties(n, ['ErrorMsg'])
                em = json.loads(js).get('ErrorMsg', '') if js else ''
            except Exception as ex:
                em = 'probe failed %s' % ex
            if em:
                errs.append('%s: %s' % (title(n), em))
    return total, errs


def finish_bp(bp, path, graphs):
    BT.compile_blueprint(bp)
    total, errs = node_errors(bp, graphs)
    L(path.split('/')[-1], 'nodes', total, 'errors', errs)
    if errs:
        raise RuntimeError('%s has node errors - not saved' % path)
    L(path.split('/')[-1], 'saved', EAL.save_asset(path, only_if_is_dirty=False))


def need_home():
    w = UES.get_editor_world()
    if w is None or w.get_name() != 'L_Home':
        raise RuntimeError('open L_Home first (now %s)' % (w.get_name() if w else None))
    if UES.get_game_world() is not None:
        raise RuntimeError('Play is running - stop it first')
    return w


def set_idle(smc):
    smc.set_editor_property('animation_mode', unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    ad = smc.get_editor_property('animation_data')
    ad.set_editor_property('anim_to_play', unreal.load_asset(SH_ANIM))
    ad.set_editor_property('saved_looping', True)
    ad.set_editor_property('saved_playing', True)
    smc.set_editor_property('animation_data', ad)


# ---------------- actor ----------------
def step_actor():
    need_home()
    bun = find_actor(BUNNY_LABEL)
    if bun is None:
        raise RuntimeError('Home_Bunny missing')
    a = find_actor(SH_LABEL)
    if a is None:
        a = EAS.spawn_actor_from_class(unreal.SkeletalMeshActor, bun.get_actor_location(), bun.get_actor_rotation())
        a.set_actor_label(SH_LABEL)
        L('actor spawned')
    a.set_actor_location_and_rotation(bun.get_actor_location(), bun.get_actor_rotation(), False, True)
    a.set_actor_scale3d(bun.get_actor_scale3d())
    tags = list(a.get_editor_property('tags'))
    if TAG not in [str(t) for t in tags]:
        a.set_editor_property('tags', tags + [TAG])
    smc, bsc = a.skeletal_mesh_component, bun.skeletal_mesh_component
    smc.set_skeletal_mesh_asset(unreal.load_asset(SH_MESH))
    set_idle(smc)
    for k in ('render_custom_depth', 'custom_depth_stencil_value', 'cast_shadow', 'lighting_channels', 'bounds_scale'):
        try:
            smc.set_editor_property(k, bsc.get_editor_property(k))
        except Exception as ex:
            L('actor copy', k, ex)
    smc.set_editor_property('render_custom_depth', True)
    a.set_actor_hidden_in_game(True)
    L('actor ready', str(a.get_actor_location()), round(a.get_actor_rotation().yaw, 1), str(a.get_actor_scale3d()))


# ---------------- thumb ----------------
def step_thumb():
    w = need_home()
    a = find_actor(SH_LABEL)
    if a is None:
        raise RuntimeError('Home_Shadow missing - run actor first')
    out = OUTD + 'thumbs/'
    os.makedirs(out, exist_ok=True)
    smc = a.skeletal_mesh_component
    a.set_actor_hidden_in_game(False)
    try:
        smc.play_animation(unreal.load_asset(SH_ANIM), False)
        smc.set_position(float(CARD['t']), False)
        smc.stop()
        b = a.get_actor_location()
        yaw = math.radians(CARD['dir_yaw'])
        cam = unreal.Vector(b.x + CARD['dist'] * math.cos(yaw), b.y + CARD['dist'] * math.sin(yaw), CARD['cz'])
        rot = unreal.MathLibrary.find_look_at_rotation(cam, unreal.Vector(b.x, b.y, CARD['tz']))
        c = unreal.new_object(unreal.SceneCaptureComponent2D, outer=a)
        c.set_editor_property('capture_every_frame', False)
        c.set_editor_property('always_persist_rendering_state', True)
        c.set_editor_property('fov_angle', float(CARD['fov']))
        c.set_editor_property('primitive_render_mode', unreal.SceneCapturePrimitiveRenderMode.PRM_USE_SHOW_ONLY_LIST)
        c.show_only_actor_components(a, False)
        c.set_editor_property('show_flag_settings', [unreal.EngineShowFlagsSetting(show_flag_name=n, enabled=False)
                                                     for n in ('Fog', 'Atmosphere', 'VolumetricFog', 'Bloom', 'Vignette', 'MotionBlur')])
        pps = c.get_editor_property('post_process_settings')
        pps.set_editor_property('override_vignette_intensity', True); pps.set_editor_property('vignette_intensity', 0.0)
        pps.set_editor_property('override_bloom_intensity', True); pps.set_editor_property('bloom_intensity', 0.0)
        c.set_editor_property('post_process_settings', pps)
        c.set_world_location_and_rotation(cam, rot, False, True)
        for src, suf in [(unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR, 'ldr'), (unreal.SceneCaptureSource.SCS_SCENE_COLOR_HDR, 'hdr')]:
            rt = unreal.RenderingLibrary.create_render_target2d(w, CARD['w'], CARD['h'], unreal.TextureRenderTargetFormat.RTF_RGBA8,
                                                               unreal.LinearColor(0, 0, 0, 1), False)
            c.set_editor_property('texture_target', rt)
            c.set_editor_property('capture_source', src)
            for _ in range(3):
                c.capture_scene()
            unreal.RenderingLibrary.export_render_target(w, rt, out, 'thumb_Shadow_card_%s.png' % suf)
        c.destroy_component(c)
        L('thumb', [round(cam.x, 1), round(cam.y, 1), round(cam.z, 1)], [round(rot.pitch, 2), round(rot.yaw, 2)])
    finally:
        a.set_actor_hidden_in_game(True)
        set_idle(smc)


# ---------------- tex ----------------
def step_tex():
    AT = unreal.AssetToolsHelpers.get_asset_tools()
    out = {}
    for name, pair in NEW_TEX.items():
        t = unreal.AssetImportTask()
        t.set_editor_property('filename', TEX_SRC + name + '.png')
        t.set_editor_property('destination_path', UIT); t.set_editor_property('destination_name', name)
        t.set_editor_property('automated', True); t.set_editor_property('replace_existing', True); t.set_editor_property('save', False)
        AT.import_asset_tasks([t])
        tex, src = unreal.load_asset(UIT + '/' + name), unreal.load_asset(UIT + '/' + pair)
        for p in TEX_PROPS:
            try:
                tex.set_editor_property(p, src.get_editor_property(p))
            except Exception as ex:
                L('tex prop', p, ex)
        EAL.save_asset(UIT + '/' + name, only_if_is_dirty=False)
        out[name] = [tex.blueprint_get_size_x(), tex.blueprint_get_size_y()]
    L('tex', json.dumps(out))


# ---------------- BP_HomeManager ----------------
def step_mgr():
    need_home()
    bp = unreal.load_asset(MGR_PATH)
    ensure_var(bp, 'ShadowActor', 'obj', unreal.SkeletalMeshActor, editable=True)
    BT.compile_blueprint(bp)
    g = fgraph(bp, 'SetCharPreview', True)
    fparam(g, 'Shadow', 'bool')
    BT.compile_blueprint(bp)
    g = BT.get_graph(bp, 'SetCharPreview')
    en = entry(g)
    sh = pin(en, 'Shadow', True)
    hid = find_tid(g, 'SetActorHiddenInGame', 'SetActorHiddenInGame')
    h1 = node(g, hid, 360, 0)
    link(en, 'then', h1, 'execute'); link(G(g, 'Bunny', 160, 220), None, h1, 'self'); link(sh, None, h1, 'bNewHidden')
    gs = G(g, 'ShadowActor', 560, 260)
    vb, vpin, _ = valid_branch(g, h1, 'then', gs, 700, 0)
    h2 = node(g, hid, 1000, 0)
    link(vb, vpin, h2, 'execute'); link(gs, None, h2, 'self'); link(bool_not(g, sh, 860, 260), None, h2, 'bNewHidden')
    mr = node(g, find_tid(g, 'MakeRotator', 'Math|Rotator|MakeRotator'), 1240, 260); link(G(g, 'TurnYaw', 1060, 360), None, mr, 'Yaw')
    sr = node(g, find_tid(g, 'SetActorRotation', 'Transformation|SetActorRotation'), 1400, 0)
    link(h2, 'then', sr, 'execute'); link(gs, None, sr, 'self'); link(mr, 'ReturnValue', sr, 'NewRotation')
    L('mgr SetCharPreview built')
    # StopLocker: ... Delay ▷ SetCharPreview(false) ▷ ApplySkin ...
    eg = BT.get_graph(bp, 'EventGraph')
    stop = [n for n in BT.find_nodes(eg, '') if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == 'StopLocker']
    if len(stop) != 1:
        raise RuntimeError('StopLocker found %d times' % len(stop))
    chain = [n for n in owned_nodes(stop[0]) if has_exec(n)]
    if any(low(n) == 'setcharpreview' for n in chain):
        L('mgr StopLocker already calls SetCharPreview')
    else:
        dl = [n for n in chain if low(n) == 'delay']
        if len(dl) != 1:
            raise RuntimeError('StopLocker has %d Delay nodes' % len(dl))
        nxt = list(pin(dl[0], 'Completed', True).list_connected_pins()) if any(str(p.get_pin_name()) == 'Completed' for p in pins(dl[0], OUT)) \
            else list(pin(dl[0], 'then', True).list_connected_pins())
        outp = 'Completed' if any(str(p.get_pin_name()) == 'Completed' for p in pins(dl[0], OUT)) else 'then'
        if len(nxt) != 1:
            raise RuntimeError('StopLocker Delay has %d next nodes' % len(nxt))
        x, y = node_xy(dl[0])
        sc = call(eg, 'SetCharPreview', 'CallFunction|SetCharPreview', x + 120, y + 360)
        setv(sc, 'Shadow', 'false')
        pin(dl[0], outp, True).break_single_pin_link(nxt[0])
        link(dl[0], outp, sc, 'execute'); link(sc, 'then', nxt[0], None)
        L('mgr StopLocker ▷ SetCharPreview(false) after the Delay')
    finish_bp(bp, MGR_PATH, ['EventGraph', 'SetCharPreview'])


# ---------------- WBP_Locker ----------------
def lit_text(g, s, x, y):
    return fmt_text(g, s, [], x, y)


def build_apply(w):
    g = fgraph(w, 'ApplyShadowView', True)
    BT.compile_blueprint(w)
    g = BT.get_graph(w, 'ApplyShadowView')
    en = entry(g)
    sv = G(g, 'ShadowView', 60, 300)
    nsv = bool_not(g, sv, 240, 300)
    prev, pp, x = en, 'then', 300
    for wname, cond, onv in (('BunnyCardFrame', nsv, VIS_ON), ('ShadowCardFrame', sv, VIS_ON), ('SkinScroll', nsv, 'Visible'), ('ShadowSkin', sv, VIS_ON)):
        n = set_vis(g, prev, pp, WV(g, wname, x - 20, 200), x, 0, cond=cond, onv=onv)
        prev, pp, x = n, 'then', x + 300
    br = branch(g, prev, pp, sv, x, 0)
    # True: Shadow texts + grey button
    p2, pp2, x2 = br, 'then', x + 300
    for wname, s in (('NameText', SHADOW_TEXT['name']), ('LevelText', SHADOW_TEXT['level']), ('SkinLabel', SHADOW_TEXT['label']),
                     ('LockedText', SHADOW_TEXT['locked'])):
        n = set_text(g, p2, pp2, WV(g, wname, x2 - 20, 200), lit_text(g, s, x2 - 40, 320), x2, 0)
        p2, pp2, x2 = n, 'then', x2 + 300
    for wname, lit in (('Btn_Equip', 'Collapsed'), ('EquipOn', 'Collapsed'), ('EquipLocked', VIS_ON)):
        n = set_vis(g, p2, pp2, WV(g, wname, x2 - 20, 200), x2, 0, lit=lit)
        p2, pp2, x2 = n, 'then', x2 + 300
    # False: the bunny's name plate back
    p3, pp3, x3 = br, 'else', x + 300
    for wname, s in (('NameText', BUNNY_TEXT['name']), ('LevelText', BUNNY_TEXT['level'])):
        n = set_text(g, p3, pp3, WV(g, wname, x3 - 20, 900), lit_text(g, s, x3 - 40, 1020), x3, 700)
        p3, pp3, x3 = n, 'then', x3 + 300
    L('locker ApplyShadowView built')


def hook_refresh(w):
    g = BT.get_graph(w, 'Refresh')
    loops = [n for n in BT.find_nodes(g, '') if any(str(p.get_pin_name()) == 'Completed' for p in pins(n, OUT))]
    if len(loops) != 1:
        raise RuntimeError('Refresh has %d loop nodes' % len(loops))
    first = linked(pin(loops[0], 'Completed', True))
    if len(first) != 1:
        raise RuntimeError('Refresh Completed has %d links' % len(first))
    tail = exec_tail(first[0])
    if low(tail) == 'applyshadowview':
        L('locker Refresh already ends with ApplyShadowView'); return
    x, y = node_xy(tail)
    c = call(g, 'ApplyShadowView', 'CallFunction|ApplyShadowView', x + 320, y)
    link(tail, 'then', c, 'execute')
    L('locker Refresh ▷ ApplyShadowView after', title(tail))


def hook_clicks(w):
    g = BT.get_graph(w, 'EventGraph')
    y0 = max([node_xy(n)[1] for n in BT.find_nodes(g, '')] + [0]) + 600
    for k, (btn, val) in enumerate((('Btn_CharShadow', 'true'), ('Btn_CharBunny', 'false'))):
        have = [n for n in BT.find_nodes(g, btn) if isinstance(n, unreal.K2Node_ComponentBoundEvent)]
        ev = have[0] if have else bind_event(w, g, btn, 'OnClicked', 0, y0 + 420 * k)
        if linked(pin(ev, 'then', True)):
            L('locker', btn, 'already hooked'); continue
        y = y0 + 420 * k
        s = SET(g, ev, 'then', 'ShadowView', 300, y, lit=val)
        sc = call(g, 'SetCharPreview', 'BPHomeManager', 600, y)
        link(s, 'then', sc, 'execute'); link(G(g, 'Mgr', 420, y + 200), None, sc, 'self'); setv(sc, 'Shadow', val)
        rf = call(g, 'Refresh', 'CallFunction|Refresh', 940, y)
        link(sc, 'then', rf, 'execute')
        L('locker', btn, '▷ ShadowView', val, '▷ Mgr.SetCharPreview ▷ Refresh')


def step_locker():
    if UES.get_game_world() is not None:
        raise RuntimeError('Play is running - stop it first')
    w = unreal.load_asset(WL)
    W = widget_vars(w)
    for need in ('Btn_CharShadow', 'Btn_CharBunny', 'ShadowCardFrame', 'ShadowSkin', 'NameText', 'LevelText', 'BunnyCardFrame'):
        if need not in W:
            raise RuntimeError('WBP_Locker has no variable %s - run spec_locker_shadow.py + build_home_ui.py first' % need)
    ensure_var(w, 'ShadowView', 'bool')
    BT.compile_blueprint(w)
    refresh_types(w)
    build_apply(w)
    BT.compile_blueprint(w)
    hook_refresh(w)
    hook_clicks(w)
    finish_bp(w, WL, ['EventGraph', 'Refresh', 'ApplyShadowView', 'SelectCard'])


# ---------------- level ----------------
def step_level():
    need_home()
    a = find_actor(SH_LABEL)
    mg = [x for x in EAS.get_all_level_actors() if x.get_class().get_name() == 'BP_HomeManager_C']
    if a is None or len(mg) != 1:
        raise RuntimeError('Home_Shadow %s, managers %d' % (a, len(mg)))
    mg[0].set_editor_property('ShadowActor', a)
    L('level ShadowActor set, save', unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level())


# ---------------- check ----------------
def check():
    out, st = {}, {}
    w = UES.get_editor_world()
    out['world'] = w.get_name() if w else None
    a = find_actor(SH_LABEL) if w and w.get_name() == 'L_Home' else None
    if a is not None:
        smc = a.skeletal_mesh_component
        ad = smc.get_editor_property('animation_data')
        an = ad.get_editor_property('anim_to_play')
        bun = find_actor(BUNNY_LABEL)
        out['actor'] = {'mesh': smc.get_editor_property('skeletal_mesh_asset').get_name() if smc.get_editor_property('skeletal_mesh_asset') else None,
                        'anim': an.get_name() if an else None, 'looping': ad.get_editor_property('saved_looping'),
                        'hidden_in_game': a.get_editor_property('hidden'), 'custom_depth': smc.get_editor_property('render_custom_depth'),
                        'same_spot': bun is not None and (a.get_actor_location() - bun.get_actor_location()).length() < 1,
                        'scale': round(a.get_actor_scale3d().x, 3), 'tags': [str(t) for t in a.tags]}
        mg = [x for x in EAS.get_all_level_actors() if x.get_class().get_name() == 'BP_HomeManager_C']
        try:
            sa = mg[0].get_editor_property('ShadowActor') if mg else None
            out['mgr_instance'] = sa.get_actor_label() if sa else None
        except Exception as ex:
            out['mgr_instance'] = 'n/a %s' % str(ex)[:60]
    st['actor'] = 'new' if a is not None and out['actor']['mesh'] == 'SK_Shadow' and out['actor']['anim'] == 'Idle_Shadow' \
        and out['actor']['hidden_in_game'] and out['actor']['custom_depth'] and out['actor']['same_spot'] else 'old'
    th = OUTD + 'thumbs/thumb_Shadow_card_ldr.png'
    st['thumb'] = 'new' if os.path.exists(th) else 'old'
    out['tex'] = {}
    for name in NEW_TEX:
        t = unreal.load_asset(UIT + '/' + name) if EAL.does_asset_exist(UIT + '/' + name) else None
        out['tex'][name] = [t.blueprint_get_size_x(), t.blueprint_get_size_y()] if t else None
    st['tex'] = 'new' if all(out['tex'].values()) else 'old'
    bp = unreal.load_asset(MGR_PATH)
    mv = var_names(bp)
    out['mgr'] = {'ShadowActor': 'ShadowActor' in mv}
    try:
        g = BT.get_graph(bp, 'SetCharPreview')
        out['mgr']['SetCharPreview'] = [title(n) for n in owned_nodes(entry(g)) if has_exec(n)]
    except Exception as ex:
        out['mgr']['SetCharPreview'] = None
    eg = BT.get_graph(bp, 'EventGraph')
    stop = [n for n in BT.find_nodes(eg, '') if isinstance(n, unreal.K2Node_CustomEvent) and ev_name(n) == 'StopLocker']
    out['mgr']['StopLocker'] = [title(n) for n in owned_nodes(stop[0]) if has_exec(n)] if stop else None
    st['mgr'] = 'new' if out['mgr']['ShadowActor'] and out['mgr']['SetCharPreview'] and out['mgr']['StopLocker'] \
        and 'setcharpreview' in [t.replace(' ', '').lower() for t in out['mgr']['StopLocker']] else 'old'
    wl = unreal.load_asset(WL)
    wv = widget_vars(wl)
    out['locker'] = {'widgets': [v for v in ('Btn_CharShadow', 'Btn_CharBunny', 'ShadowCardFrame', 'ShadowSkin', 'NameText', 'LevelText',
                                             'BunnyCardFrame') if v in wv], 'ShadowView': 'ShadowView' in var_names(wl)}
    try:
        g = BT.get_graph(wl, 'ApplyShadowView')
        out['locker']['ApplyShadowView'] = len([n for n in owned_nodes(entry(g)) if has_exec(n)])
    except Exception:
        out['locker']['ApplyShadowView'] = None
    g = BT.get_graph(wl, 'Refresh')
    loops = [n for n in BT.find_nodes(g, '') if any(str(p.get_pin_name()) == 'Completed' for p in pins(n, OUT))]
    out['locker']['refresh_tail'] = title(exec_tail(linked(pin(loops[0], 'Completed', True))[0])) if loops else None
    eg = BT.get_graph(wl, 'EventGraph')
    out['locker']['clicks'] = {}
    for n in BT.find_nodes(eg, ''):
        if isinstance(n, unreal.K2Node_ComponentBoundEvent) and ('CharShadow' in title(n) or 'CharBunny' in title(n)):
            out['locker']['clicks'][title(n)] = [title(m) for m in owned_nodes(n) if has_exec(m)]
    st['widgets'] = 'new' if len(out['locker']['widgets']) == 7 else 'old'
    st['locker'] = 'new' if out['locker']['ShadowView'] and out['locker']['ApplyShadowView'] \
        and str(out['locker']['refresh_tail']).replace(' ', '').lower() == 'applyshadowview' \
        and len(out['locker']['clicks']) == 2 and all(len(v) >= 3 for v in out['locker']['clicks'].values()) else 'old'
    st['level'] = 'new' if out.get('mgr_instance') == SH_LABEL else 'old'
    out['state'] = st
    L('check', json.dumps(out, ensure_ascii=False, default=str))
    RES['check'] = out


STEP_FN = {'actor': step_actor, 'thumb': step_thumb, 'tex': step_tex, 'mgr': step_mgr, 'locker': step_locker, 'level': step_level, 'check': check}
try:
    for s in P['steps']:
        L('step', s)
        STEP_FN[s]()
except Exception as ex:
    RES['errors'].append(str(ex))
    L('ERROR', ex, traceback.format_exc().replace('\n', ' / ')[-1500:])
os.makedirs(OUTD, exist_ok=True)
json.dump(RES, open(OUTD + 'build_locker_shadow.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
L('done', P['steps'], 'errors', len(RES['errors']))
