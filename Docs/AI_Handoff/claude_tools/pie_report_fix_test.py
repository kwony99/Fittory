# pie_report_fix_test.py - Play test of the stage clear report fixes (12/11 dawn, HANDOFF.md 56, build_report_fix.py). Changes no asset.
#   pie_sound_test.py SNT='pre' first, L_MainStage open, StartPIE, then
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/pie_report_fix_test.py',encoding='utf-8').read(), {})
#   about 25 s, then StopPIE and SNT='post'.
# 1) run start: BeginMainStage -> 5 x /jelly/hipcircle -> StartRun -> ResetModel: check 'runstart' = manager RunStartSec is the game
#    time of that moment (within 1.5 s)
# 2) B-key jump to the boss (DebugJumpToBoss, = the user's boss-only run), when the arena has its PlayerRef: boss throws without a fight: arena PartHit x 2 (ThrowHits +1 each) and ThrowFail x 1 (ThrowFails +1) are called in Play
#    (their drone / line side effects do not matter here; the player's main-stage card counters stay 0 = a boss-only run), then
#    arena.ShowStageClear (like pie_stage_clear_test.py SCT='cases'):
#    'throws'   ThrowHits +2 / ThrowFails +1 from the calls; widget JumpCards = player cards + all throws, JumpCardsOk = player made + hits, ring 3 = that % (was "—" with no cards)
#    'playtime' widget PlaySec = game time - manager RunStartSec (+-0.5 s), kcal text = floor(PlaySec / 60 x KcalPerMin)
# 3) widget only: 'fixed200' KcalPerMin 8.0 (12/11 02:30, was 5.7) + PlaySec 200 -> "26 kcal" (26.67) / 'reps' PlaySec -1 + reps 12 / 10 / 8 -> the old formula "18 kcal" /
#    'nothrow' JumpCards 0 -> ring 3 "—" as before
# (actor variables that are not instance-editable cannot be set from Python in Play, so the counters are made by the game's own events)
# Result: Saved/ClaudeSurvey/report56/report_fix_test.json, log 'CLAUDE| RFT'
import unreal, traceback, time, socket, struct, json, os
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/report56'
os.makedirs(OUTD, exist_ok=True)
SOCK = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def _pad(b):
    return b + b'\x00' * ((4 - len(b) % 4) % 4)
def osc(addr, val=1):
    SOCK.sendto(_pad(addr.encode() + b'\x00') + _pad(b',i\x00') + struct.pack('>i', int(val)), ('127.0.0.1', 7000))
def _L(*a):
    unreal.log('CLAUDE| RFT ' + ' '.join(str(x) for x in a))
S = {'h': None, 't0': time.time(), 'begun': False, 'hips': 0, 'next_hip': 0.0, 'warm': False, 'done': False, 'res': {}, 'run_seen': False, 'clear_at': None}
def res(name, ok, info):
    S['res'][name] = ['PASS' if ok else 'FAIL', info]
    _L('check', name, 'PASS' if ok else 'FAIL', json.dumps(info, ensure_ascii=False, default=str))
def txt(wd, name):
    try:
        return str(wd.get_editor_property(name).get_text())
    except Exception:
        return None
EXPECT = ['runstart', 'throws', 'playtime', 'fixed200', 'reps', 'nothrow']
def _stop(msg):
    S['done'] = True
    unreal.unregister_slate_post_tick_callback(S['h'])
    for n in EXPECT:
        if n not in S['res']:
            S['res'][n] = ['FAIL', 'not reached']
    npass = sum(1 for v in S['res'].values() if v[0] == 'PASS')
    json.dump({'msg': msg, 'pass': npass, 'fail': len(S['res']) - npass, 'results': S['res']},
              open(OUTD + '/report_fix_test.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
    _L('stop:', msg, 'pass', npass, 'fail', len(S['res']) - npass, json.dumps({k: v[0] for k, v in S['res'].items()}))
def setw(scw, name, v):
    scw.set_editor_property(name, v)          # the clear widget's variables are instance-editable
def _tick(dt):
    try:
        if S['done']:
            return
        now = time.time()
        w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
        if w is None:
            _stop('no game world')
            return
        def one(path):
            a = unreal.GameplayStatics.get_all_actors_of_class(w, unreal.load_class(None, path))
            return a[0] if a else None
        p = one('/Game/_Jelly/Blueprints/BP_Player.BP_Player_C')
        gm = one('/Game/_Jelly/Blueprints/BP_GameManager.BP_GameManager_C')
        ar = one('/Game/_Jelly/Blueprints/BP_BossArena.BP_BossArena_C')
        if p is None or gm is None or ar is None:
            return
        if not S['begun'] and now - S['t0'] > 1.0:
            gm.call_method('BeginMainStage')
            S['begun'] = True
            return
        if now - S['t0'] > 75:
            _stop('timeout')
            return
        if not S['run_seen']:
            if p.get_editor_property('IsWarmingUp'):
                if not S['warm']:
                    S['warm'] = True; S['next_hip'] = now + 2.0
                if S['hips'] < 5 and now >= S['next_hip']:
                    osc('/jelly/hipcircle'); S['hips'] += 1; S['next_hip'] = now + 1.2
            if gm.get_editor_property('RunStarted'):
                S['run_seen'] = True
                gt = unreal.GameplayStatics.get_time_seconds(w)
                rs = gm.get_editor_property('RunStartSec')
                res('runstart', rs > 0 and abs(gt - rs) < 1.5, {'RunStartSec': round(rs, 2), 'game_time': round(gt, 2)})
                S['tp_at'] = now + 1.0
            return
        if not S.get('tp'):
            if now >= S['tp_at']:
                gm.call_method('DebugJumpToBoss')          # like the user's boss-only run (B key); the boss sets the arena's PlayerRef
                S['tp'] = True
            return
        if S.get('clear_at') is None:
            if ar.get_editor_property('PlayerRef') is not None:
                S['clear_at'] = now + 0.5
            return
        if now < S['clear_at']:
            return
        sw = p.get_editor_property('SubtitleWidget')
        if sw is not None:
            try:
                sw.get_editor_property('CameraPanel').set_render_opacity(0.0)
            except Exception:
                pass
        if not S.get('thrown'):
            # counters before the calls (12/11: a second run in the same Play session started from 2/1 -> compare the change, not the total)
            S['h0'], S['f0'] = ar.get_editor_property('ThrowHits'), ar.get_editor_property('ThrowFails')
            ar.call_method('PartHit'); ar.call_method('PartHit'); ar.call_method('ThrowFail')
            S['thrown'] = True; S['clear_at'] = now + 0.5
            return
        hits, fails = ar.get_editor_property('ThrowHits'), ar.get_editor_property('ThrowFails')
        pc, pok = p.get_editor_property('JumpCards'), p.get_editor_property('JumpCardsOk')
        old = ar.get_editor_property('ClearWidget')
        if old is not None:
            old.remove_from_parent()
        ar.call_method('ShowStageClear')
        gt = unreal.GameplayStatics.get_time_seconds(w)
        rs = gm.get_editor_property('RunStartSec')
        scw = ar.get_editor_property('ClearWidget')
        jc, jok = scw.get_editor_property('JumpCards'), scw.get_editor_property('JumpCardsOk')
        h0, f0 = S['h0'], S['f0']
        want_jc, want_ok = pc + hits + fails, pok + hits      # = player cards + every throw, player made + throws that hit
        want_pct = '%d%%' % int(100.0 * want_ok / want_jc + 0.5)
        res('throws', (hits - h0, fails - f0) == (2, 1) and (jc, jok) == (want_jc, want_ok) and txt(scw, 'Ring2Pct') == want_pct,
            {'ThrowHits': [h0, hits], 'ThrowFails': [f0, fails], 'player_cards': [pc, pok], 'widget': [jc, jok], 'want_widget': [want_jc, want_ok], 'ring2': txt(scw, 'Ring2Pct'), 'want': want_pct})
        ps = scw.get_editor_property('PlaySec')
        kpm = scw.get_editor_property('KcalPerMin')
        want_k = '%d kcal' % int(ps / 60.0 * kpm)
        res('playtime', abs(ps - (gt - rs)) < 0.5 and txt(scw, 'KcalText') == want_k,
            {'PlaySec': round(ps, 2), 'game_time': round(gt, 2), 'RunStartSec': round(rs, 2), 'kcal': txt(scw, 'KcalText'), 'want': want_k})
        setw(scw, 'PlaySec', 200.0); scw.call_method('ApplyRecord')
        res('fixed200', txt(scw, 'KcalText') == '26 kcal' and abs(kpm - 8.0) < 1e-3,
            {'kcal': txt(scw, 'KcalText'), 'KcalPerMin': round(kpm, 3)})   # 12/11 02:30 "칼로리만 조금 더" -> 8.0 / min: 200 s = 26.67
        for n, v in (('SquatReps', 12), ('StretchReps', 10), ('JumpReps', 8), ('PlaySec', -1.0)):
            setw(scw, n, v)
        scw.call_method('ApplyRecord')
        res('reps', txt(scw, 'KcalText') == '18 kcal', {'kcal': txt(scw, 'KcalText')})
        setw(scw, 'JumpCards', 0); setw(scw, 'JumpCardsOk', 0); scw.call_method('ApplyRecord')
        res('nothrow', txt(scw, 'Ring2Pct') == '—', {'ring2': txt(scw, 'Ring2Pct')})
        _stop('done')
    except Exception:
        _L('ERR', traceback.format_exc().replace('\n', ' / '))
        _stop('error')
S['h'] = unreal.register_slate_post_tick_callback(_tick)
_L('registered')
