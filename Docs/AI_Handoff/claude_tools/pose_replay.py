# pose_replay.py — Play 중 남긴 판정 숫자 기록(pose_log.csv)을 런지 · 오블리크 크런치 판정에 다시 넣어 본다 (2026-11-25, HANDOFF.md 18-8 · 25장)
#  기록: Saved/Fittory/Runtime/<id>/pose_log.csv (Tools/vision/jellygym/poselog.py 가 언리얼 Play 때 남김)
#  실행 (jelly 파이썬이든 아무 파이썬 3.11+ 든, cv2 · mediapipe · numpy 필요 없음):
#    python Docs/AI_Handoff/claude_tools/pose_replay.py <pose_log.csv> [LUNGE_DOWN=0.20 LUNGE_STAG=0.08 CR_DIST_ON=0.35 ...]
#  출력: 엉덩이가 LUNGE_START 아래로 내려갔다 온 구간(dip)마다 한 줄 (시작 · 끝 초, 최대 깊이 · 화면 벌어짐 · 3D 벌어짐,
#        그 구간 최소 신뢰도, 전신이 안 보인 프레임 수, 판정 결과 rep L / rep R / fail / -) + 합계
#        🆕 (12/01) 오블리크 크런치: 무릎을 CR_LIFT_OFF 위로 든 구간(raise)마다 한 줄 (시작 · 끝 초, 든 쪽, 최대 lift,
#        그때 가장 가까운 팔꿈치 거리 dist, 결과 OBLIQUE L / R / -) + 합계. 팔 칸이 없는 12/01 전 기록은 dist '-' (못 셈)
#  판정은 지금 runner_pose.py 와 같게 랜드마크로 다시 정한다 (기록된 tracking · good 칸은 그때 코드의 값이라 안 씀, 11/26):
#    good = 9점 신뢰도 모두 VIS_MIN 초과, 보임 = good 또는 뒤 발목만 가려진 런지 자세 (lunge.stance_seen),
#    안 보임이 LOST_FRAMES 연속이면 추적 끊김 (LungeWatch reset), 전신이 보이고 캘리브레이션 깊이 < SQ_UP 이면 다시 붙음,
#    추적 중 보이는 줄마다 lunge.lunge_step (깊이 기준 = 지금 서 있는 엉덩이 높이 StandBase),
#    추적 중 전신이 보이는 (good) 줄마다 oblique.crunch_step (runner_pose.py 와 같음, 화면 비율 ASPECT 640×480).
#  🆕 (12/07, HANDOFF.md 40장) 사이드 런지 · 크로스 크런치 · 스쿼트 사건도 runner_pose.py 와 같은 순서로 (추적 중 · good 줄:
#    sidelunge.side_lunge_step → squat.squat_step (사이드 런지 중엔 막힘) → oblique.crunch_step → oblique.cross_step, 그 뒤 lunge_step).
#    출력: 두 발이 옆으로 벌어진 구간 (width > SL_WIDE / 2) 마다 한 줄 (시작 · 끝 초, 가장 굽은 무릎 쪽 · 각도, 그때 반대 무릎,
#    최대 벌어짐 · 깊이, 결과 SIDE L / SIDE R / -) + 합계, 크로스 크런치 합계, 스쿼트 사건 (down · up · fail) 합계.
#    base_width 칸이 없는 12/07 전 기록은 0 으로 봄 (사이드 런지 벌어짐이 서 있는 값만큼 크게 나옴).
#  런지 · 크런치 · 사이드 런지 기준값을 바꿔 볼 수 있음 (NAMES). 테스트: Tools/vision/tests/test_poselog.py
#  🆕 (12/15 밤, HANDOFF.md 75장) 스쿼트도 runner_pose.py 와 같게 무릎 조건 (jellygym/squat.py SQ_KNEE). 점프 스쿼트까지 다시 돌려 보려면
#    claude_tools/squat_replay.py (캘리브레이션 코 · 몸통 높이도 기록에서 다시 잼)
import os
import sys

VISION = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'Tools', 'vision'))
if VISION not in sys.path:
    sys.path.insert(0, VISION)

from jellygym import lunge as L  # noqa: E402
from jellygym import oblique as O  # noqa: E402
from jellygym import sidelunge as S  # noqa: E402
from jellygym.squat import squat_step, knee_angle_2d, SQ_KNEE  # noqa: E402
from jellygym.poselog import POSE_IDS, read_log, row_landmarks  # noqa: E402

LUNGE_NAMES = ('LUNGE_START', 'LUNGE_DOWN', 'LUNGE_UP', 'LUNGE_STAG', 'LUNGE_STAG_Z', 'LUNGE_HOLD', 'LUNGE_COOLDOWN',
               'LUNGE_KNEE_VIS', 'STAND_FOLLOW_UP', 'STAND_FOLLOW_DOWN')
CRUNCH_NAMES = ('CR_LIFT_ON', 'CR_LIFT_OFF', 'CR_DIST_ON', 'CR_HOLD', 'CR_ELBOW_VIS', 'CX_DIST_ON', 'CX_HOLD', 'CR_SAME_VIS', 'CX_VIS_GAP', 'CX_NEAR', 'CX_HIDDEN_ON')
SIDE_NAMES = ('SL_WIDE', 'SL_BENT', 'SL_STRAIGHT', 'SL_DOWN', 'SL_UP', 'SL_HOLD')
NAMES = LUNGE_NAMES + CRUNCH_NAMES + SIDE_NAMES
MODULE = {**{k: L for k in LUNGE_NAMES}, **{k: O for k in CRUNCH_NAMES}, **{k: S for k in SIDE_NAMES}}
ASPECT = 640 / 480      # 웹캠 화면 비율 (jellygym/camera.py 가 640×480 으로 엶) — 기록엔 0~1 좌표만 있음
# runner_pose.py 와 같은 값 (그쪽 값은 tests/test_runner_wiring.py 가 지킴)
VIS_MIN = 0.5
LOST_FRAMES = 8
SQ_START = 0.10
SQ_DOWN = 0.22          # 12/10 0.29 -> 0.22 (runner_pose.py 와 같게, tests/test_squat.py 가 지킴)
SQ_UP = 0.10


def replay(rows, consts=None):
    """rows = read_log() 결과. consts = {'LUNGE_DOWN': 0.2, 'CR_DIST_ON': 0.35, ...} 로 기준값을 잠깐 바꿔 본다 (끝나면 되돌림).
    돌려줌: {'reps': [(t, side, max_depth, max_stag2d, max_stagz)], 'fails': [t], 'frames': 판정한 줄 수,
             'lost': [추적이 끊긴 시각 t],
             'dips': [(t_start, t_end, max_depth, max_stag2d, max_stagz, min_vis, bad_frames, result)],
             'crunches': [(t, side, lift, dist)]  — 오블리크 크런치 1회 (그 순간 값),
             'raises': [(t_start, t_end, side, max_lift, min_dist, min_cross, result)]  — 무릎을 CR_LIFT_OFF 위로 든 구간,
             'sidelunges': [(t, side, width, bent, depth)]  — 사이드 런지 1회 (그 순간 값),
             'wides': [(t_start, t_end, side, min_bent, straight, max_width, max_depth, result)]  — 두 발이 옆으로 벌어진 구간,
             'crosses': [(t, side, lift, cross)]  — 크로스 크런치 1회,
             'squats': [(t, 'down' / 'up' / 'fail')]  — 사이드 런지가 막은 뒤 남은 스쿼트 사건}
    dip 의 깊이는 지금 서 있는 엉덩이 높이 기준, bad_frames = 전신 9점이 다 보이지 않은 (good 아닌) 줄 수."""
    consts = consts or {}
    for k in consts:
        if k not in NAMES:
            raise KeyError(f'unknown constant {k} (one of {", ".join(NAMES)})')
    old = {k: getattr(MODULE[k], k) for k in consts}
    try:
        for k, v in consts.items():
            setattr(MODULE[k], k, type(old[k])(v))
        return _replay(rows)
    finally:
        for k, v in old.items():
            setattr(MODULE[k], k, v)


def _replay(rows):
    w = L.LungeWatch()
    sb = L.StandBase()
    cw = O.CrunchWatch()
    xw = O.CrossWatch()
    slw = S.SideLungeWatch()
    sq_state = 'stand'
    reps, fails, dips, lost_at = [], [], [], []
    crunches, raises = [], []
    sidelunges, wides, crosses, squats = [], [], [], []
    rz = None                                                 # 지금 무릎을 든 구간
    wd = None                                                 # 지금 두 발이 옆으로 벌어진 구간
    frames = 0
    dip = None
    calib = None
    tracking, lost = True, 0
    for row in rows:
        if row['ready'] != '1':
            continue
        base_hip, leg = float(row['base_hip']), float(row['leg'])
        base2d, basez = float(row['base_stag2d']), float(row['base_stagz'])
        base_w = float(row.get('base_width') or 0.0)          # 12/07 전 기록엔 칸이 없음
        if (base_hip, leg, base2d, basez, base_w) != calib:  # 캘리브레이션 (다시 맞추기 포함) 끝 = runner_pose.py 와 같게 처음부터
            calib = (base_hip, leg, base2d, basez, base_w)
            w.reset()
            cw.reset()
            xw.reset()
            slw.reset()
            sq_state = 'stand'
            sb = L.StandBase(base_hip)
            tracking, lost = True, 0
        t = float(row['t'])
        lms, wlms = row_landmarks(row)
        good = lms is not None and min(lms[i].visibility for i in POSE_IDS) > VIS_MIN
        seen = good or (lms is not None and L.stance_seen(lms, wlms, leg, base2d, basez))
        if not seen:
            lost += 1
            if tracking and lost >= LOST_FRAMES:
                tracking = False
                w.reset()
                cw.reset()
                xw.reset()
                slw.reset()
                sq_state = 'stand'
                lost_at.append(t)
            if dip is not None and lms is not None:
                dip['bad'] += 1
            continue
        lost = 0
        if not tracking and good and ((lms[23].y + lms[24].y) / 2 - base_hip) / max(leg, 1e-6) < SQ_UP:
            tracking = True                                   # 전신이 보이고 서 있으면 다시 붙음
            sq_state = 'stand'

        f = L.lunge_frame(lms, wlms, sb.hip, leg)
        vis = min(lms[i].visibility for i in POSE_IDS)
        if dip is None and f.depth > L.LUNGE_START:
            dip = {'t0': t, 'depth': f.depth, 's2': f.stag2d, 'sz': f.stagz, 'vis': vis, 'bad': 0, 'result': None}
        if dip is not None:
            dip['depth'] = max(dip['depth'], f.depth)
            dip['s2'] = max(dip['s2'], f.stag2d)
            dip['sz'] = max(dip['sz'], f.stagz)
            dip['vis'] = min(dip['vis'], vis)
            dip['bad'] += 0 if good else 1

        if tracking and good:                                 # runner_pose.py: 판정 칸 (전신이 보일 때) 순서 그대로
            s_ev, sf = S.side_lunge_step(slw, t, lms, ASPECT, sb.hip, leg, base_w)
            depth_cal = ((lms[23].y + lms[24].y) / 2 - base_hip) / max(leg, 1e-6)
            # 12/15 (HANDOFF.md 75장): runner_pose.py 와 같게 무릎이 SQ_KNEE 아래로 굽어야 '앉음'
            sq_state, sq_ev = squat_step(sq_state, depth_cal, slw.busy(sf), SQ_START, SQ_DOWN, SQ_UP,
                                         knee_angle_2d(lms, ASPECT) <= SQ_KNEE)
            if sq_ev:
                squats.append((t, sq_ev))
            if wd is None and sf.width > S.SL_WIDE / 2:
                wd = {'t0': t, 'side': sf.side, 'bent': sf.bent, 'straight': sf.straight, 'width': sf.width,
                      'depth': sf.depth, 'result': None}
            if wd is not None:
                if sf.bent < wd['bent']:
                    wd['bent'], wd['straight'], wd['side'] = sf.bent, sf.straight, sf.side
                wd['width'] = max(wd['width'], sf.width)
                wd['depth'] = max(wd['depth'], sf.depth)
            if s_ev:
                sidelunges.append((t, s_ev, round(sf.width, 4), round(sf.bent, 2), round(sf.depth, 4)))
                if wd is not None:
                    wd['result'] = 'SIDE L' if s_ev < 0 else 'SIDE R'
            if wd is not None and sf.width < S.SL_WIDE / 2:
                wides.append((wd['t0'], t, wd['side'], round(wd['bent'], 2), round(wd['straight'], 2), round(wd['width'], 4),
                              round(wd['depth'], 4), wd['result']))
                wd = None

            c_ev, cf = O.crunch_step(cw, t, lms, ASPECT, other=xw)
            x_ev = O.cross_step(xw, t, cf, other=cw)
            if rz is None and cf.lift > O.CR_LIFT_OFF:
                rz = {'t0': t, 'side': cf.side, 'lift': cf.lift, 'dist': cf.dist, 'cross': cf.cross, 'result': None}
            if rz is not None:
                if cf.lift > rz['lift']:
                    rz['lift'], rz['side'] = cf.lift, cf.side
                rz['dist'] = min(rz['dist'], cf.dist)
                rz['cross'] = min(rz['cross'], cf.cross)
            if c_ev:
                crunches.append((t, c_ev, round(cf.lift, 4), round(cf.dist, 4)))
                if rz is not None:
                    rz['result'] = 'OBLIQUE L' if c_ev < 0 else 'OBLIQUE R'
            if x_ev:
                crosses.append((t, x_ev, round(cf.lift, 4), round(cf.cross, 4)))
                if rz is not None:
                    rz['result'] = 'CROSS L' if x_ev < 0 else 'CROSS R'
            if rz is not None and cf.lift < O.CR_LIFT_OFF:
                raises.append((rz['t0'], t, rz['side'], round(rz['lift'], 4), round(rz['dist'], 4), round(rz['cross'], 4),
                               rz['result']))
                rz = None

        ev = None
        if tracking:
            frames += 1
            ev = L.lunge_step(w, sb, t, lms, wlms, good, leg, base2d, basez)
        if ev == 'rep':
            d = dip or {'depth': f.depth, 's2': f.stag2d, 'sz': f.stagz}
            reps.append((t, w.last_side, round(d['depth'], 4), round(d['s2'], 4), round(d['sz'], 4)))
            if dip is not None:
                dip['result'] = 'rep L' if w.last_side < 0 else ('rep R' if w.last_side > 0 else 'rep')
        elif ev == 'fail':
            fails.append(t)
            if dip is not None:
                dip['result'] = 'fail'

        if dip is not None and f.depth < L.LUNGE_UP:
            dips.append((dip['t0'], t, round(dip['depth'], 4), round(dip['s2'], 4), round(dip['sz'], 4),
                         round(dip['vis'], 3), dip['bad'], dip['result']))
            dip = None
    if dip is not None:
        dips.append((dip['t0'], None, round(dip['depth'], 4), round(dip['s2'], 4), round(dip['sz'], 4),
                     round(dip['vis'], 3), dip['bad'], dip['result']))
    if rz is not None:
        raises.append((rz['t0'], None, rz['side'], round(rz['lift'], 4), round(rz['dist'], 4), round(rz['cross'], 4),
                       rz['result']))
    if wd is not None:
        wides.append((wd['t0'], None, wd['side'], round(wd['bent'], 2), round(wd['straight'], 2), round(wd['width'], 4),
                      round(wd['depth'], 4), wd['result']))
    return {'reps': reps, 'fails': fails, 'frames': frames, 'lost': lost_at, 'dips': dips,
            'crunches': crunches, 'raises': raises, 'sidelunges': sidelunges, 'wides': wides, 'crosses': crosses,
            'squats': squats}


def main(argv):
    if not argv:
        print('usage: python pose_replay.py <pose_log.csv> [NAME=VALUE ...]   names: ' + ', '.join(NAMES))
        return 2
    path, consts = argv[0], {}
    for a in argv[1:]:
        k, _, v = a.partition('=')
        consts[k] = float(v)
    rows = read_log(path)
    r = replay(rows, consts)
    span = (float(rows[-1]['t']) - float(rows[0]['t'])) if rows else 0.0
    print(f'{path}: {len(rows)} rows, {span:.1f} s, judged {r["frames"]}')
    print('constants: ' + '  '.join(f'{k} {getattr(MODULE[k], k)}' for k in NAMES) + (f'   (this run: {consts})' if consts else ''))
    print(f'{"#":>3} {"t_start":>8} {"t_end":>8} {"depth":>6} {"2d":>6} {"z":>6} {"vis":>5} {"bad":>4}  result')
    for n, (t0, t1, d, s2, sz, vis, bad, res) in enumerate(r['dips'], 1):
        t1s = f'{t1:8.2f}' if t1 is not None else '       -'
        print(f'{n:>3} {t0:8.2f} {t1s} {d:6.3f} {s2:6.3f} {sz:6.3f} {vis:5.2f} {bad:>4}  {res or "-"}')
    n_l = sum(1 for x in r['reps'] if x[1] < 0)
    n_r = sum(1 for x in r['reps'] if x[1] > 0)
    print(f'reps {len(r["reps"])} (L {n_l} / R {n_r}), fails {len(r["fails"])}, dips {len(r["dips"])}, '
          f'tracking lost {len(r["lost"])}' + (f' at {", ".join(f"{t:.1f}" for t in r["lost"][:12])}' if r['lost'] else ''))
    print(f'oblique crunch — knee raises (lift > {O.CR_LIFT_OFF}):')
    print(f'{"#":>3} {"t_start":>8} {"t_end":>8} {"side":>4} {"lift":>6} {"dist":>6} {"cross":>6}  result')
    for n, (t0, t1, side, lift, dist, cross, res) in enumerate(r['raises'], 1):
        t1s = f'{t1:8.2f}' if t1 is not None else '       -'
        ds = f'{dist:6.3f}' if dist < 9 else '     -'
        xs = f'{cross:6.3f}' if cross < 9 else '     -'
        print(f'{n:>3} {t0:8.2f} {t1s} {"L" if side < 0 else "R":>4} {lift:6.3f} {ds} {xs}  {res or "-"}')
    c_l = sum(1 for x in r['crunches'] if x[1] < 0)
    print(f'oblique {len(r["crunches"])} (L {c_l} / R {len(r["crunches"]) - c_l}), knee raises {len(r["raises"])}')
    x_l = sum(1 for x in r['crosses'] if x[1] < 0)
    print(f'cross crunch {len(r["crosses"])} (L {x_l} / R {len(r["crosses"]) - x_l})')
    print(f'side lunge — wide stances (width > {S.SL_WIDE / 2:.3f}):')
    print(f'{"#":>3} {"t_start":>8} {"t_end":>8} {"side":>4} {"bent":>6} {"strt":>6} {"width":>6} {"depth":>6}  result')
    for n, (t0, t1, side, bent, strt, width, depth, res) in enumerate(r['wides'], 1):
        t1s = f'{t1:8.2f}' if t1 is not None else '       -'
        sd = 'L' if side < 0 else ('R' if side > 0 else '-')
        print(f'{n:>3} {t0:8.2f} {t1s} {sd:>4} {bent:6.1f} {strt:6.1f} {width:6.3f} {depth:6.3f}  {res or "-"}')
    s_l = sum(1 for x in r['sidelunges'] if x[1] < 0)
    print(f'side lunge {len(r["sidelunges"])} (L {s_l} / R {len(r["sidelunges"]) - s_l}), wide stances {len(r["wides"])}')
    ev = [e for _, e in r['squats']]
    print(f'squat events: down {ev.count("down")}, up {ev.count("up")}, fail {ev.count("fail")} (after side-lunge blocking)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
