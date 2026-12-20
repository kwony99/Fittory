# squat_replay.py — Play 중 남긴 판정 숫자 기록(pose_log.csv)을 스쿼트 · 점프 스쿼트 판정에 다시 넣어
#   옛 규칙과 새 규칙 (2026-12-15 밤, HANDOFF.md 75장) 을 나란히 센다.
#  실행 (jelly 파이썬이든 아무 파이썬 3.11+ 든, cv2 · mediapipe · numpy 필요 없음):
#    python Docs/AI_Handoff/claude_tools/squat_replay.py <pose_log.csv 또는 폴더> [...] [--events]
#    폴더면 그 안의 *pose_log.csv 전부 (예: Saved/ClaudeSurvey/recog — claude_tools/recog_logs_copy.py 가 모아 둠)
#  옛 규칙 = 12/15 전 runner_pose.py: 깊이만 (SQ_DOWN 0.22) + 점프 스쿼트는 '앉음' 동안 · 일어난 뒤 1초 안에 코만 보고,
#            앉은 채 코가 올라가 보이면 매 프레임 다시 (카메라 쪽으로 걸으면 1초에 30번)
#  새 규칙 = jellygym/squat.py 그대로: 무릎 (knee_angle_2d ≤ SQ_KNEE) + 점프 스쿼트 1번만 · 발이 바닥에서 JS_FEET 위
#  판정 순서는 runner_pose.py 와 같음 (pose_replay.py 와 같은 추적 끊김 · 다시 붙음 · 사이드 런지 막기 · 런지 기준 높이).
#  캘리브레이션 코 높이 · 몸통은 기록에 칸이 없어서, 캘리브레이션이 끝난 첫 줄 직전 CALIB_LOOKBACK 초의 ready=0 줄 중
#  전신이 보이고 바로 선 (upright_sample) 줄의 평균으로 다시 잼 (runner_pose.py 캘리브레이션과 같은 표본). 못 구하면 점프 스쿼트는 안 셈.
#  출력: 기록마다 옛 → 새 (스쿼트 앉음 · 1회 · 얕음, 점프 스쿼트) + 기록에 남은 'REP +1' · 'JUMP SQUAT' 수 (옛 규칙과 거의 같아야 함),
#        새 규칙에서 빠진 스쿼트 (그 스쿼트에서 가장 굽은 무릎 각도), 새 규칙 점프 스쿼트 (코 dy · 발 들림), 마지막에 합계.
#  테스트: Tools/vision/tests/test_squat.py SquatReplayToolTest
import glob
import os
import sys
from collections import Counter

VISION = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'Tools', 'vision'))
if VISION not in sys.path:
    sys.path.insert(0, VISION)

from jellygym import lunge as L  # noqa: E402
from jellygym import sidelunge as S  # noqa: E402
from jellygym.squat import squat_step, upright_sample, knee_angle_2d, SQ_KNEE, JumpSquatWatch  # noqa: E402
from jellygym.poselog import POSE_IDS, read_log, row_landmarks  # noqa: E402

ASPECT = 640 / 480      # 웹캠 화면 비율 (jellygym/camera.py 가 640×480 으로 엶)
# runner_pose.py 와 같은 값 (그쪽 값은 tests/test_runner_wiring.py 가 지킴)
VIS_MIN = 0.5
LOST_FRAMES = 8
SQ_START = 0.10
SQ_DOWN = 0.22
SQ_UP = 0.10
JS_RISE = 0.08
JS_WINDOW = 1.0
CALIB_LOOKBACK = 3.3    # runner_pose.py CALIB_SEC 3초 + 여유
LOGGED = ('DOWN OK', 'REP +1', 'TOO SHALLOW', 'JUMP SQUAT')


class OldJumpSquatWatch:
    """12/15 전 runner_pose.py 의 점프 스쿼트 (비교용으로 그대로 옮김)."""

    def __init__(self):
        self.reps = 0
        self.until = 0.0

    def reset(self):
        self.until = 0.0

    def update(self, now, squat_down, dy):
        if squat_down:
            self.until = now + JS_WINDOW
        if now <= self.until and dy < -JS_RISE:
            self.until = 0.0
            self.reps += 1
            return True
        return False


class Rule:
    """한 규칙 (옛 / 새) 의 스쿼트 상태 · 점프 스쿼트 · 사건 목록.
    squats = [(t, 'down' / 'up' / 'fail', 그 스쿼트에서 가장 굽은 무릎)], jumps = [(t, dy, 발 들림 (새 규칙만, 옛 규칙은 None))]."""

    def __init__(self, new):
        self.new = new
        self.jsq = JumpSquatWatch(JS_RISE, JS_WINDOW) if new else OldJumpSquatWatch()
        self.squats, self.jumps = [], []
        self.state = 'stand'
        self.knee = 180.0

    def reset(self):
        """캘리브레이션 끝 · 추적 끊김 (runner_pose.py: sq_state = 'stand', jsq.reset())."""
        self.state = 'stand'
        self.jsq.reset()

    def step(self, t, depth, blocked, knee, dy, ankle_y, leg):
        self.knee = knee if self.state == 'stand' else min(self.knee, knee)
        bent = knee <= SQ_KNEE if self.new else True
        self.state, ev = squat_step(self.state, depth, blocked, SQ_START, SQ_DOWN, SQ_UP, bent)
        if ev:
            self.squats.append((t, ev, round(self.knee)))
        if self.new:
            if self.jsq.update(t, self.state == 'down', dy, ankle_y, leg):
                floor = self.jsq.floor_sum / max(self.jsq.floor_n, 1)
                self.jumps.append((t, round(dy, 3), round((floor - ankle_y) / max(leg, 1e-6), 3)))
        elif self.jsq.update(t, self.state == 'down', dy):
            self.jumps.append((t, round(dy, 3), None))

    def count(self, ev):
        return sum(1 for _, e, _ in self.squats if e == ev)


def calibration(rows, k):
    """rows[k] = 캘리브레이션이 끝난 첫 줄. 그 앞의 ready=0 줄 (앞의 ready=1 줄까지) 중 마지막 CALIB_LOOKBACK 초의 전신 · 바로 선 줄로
    (코 높이, 몸통, 표본 수). 표본이 없으면 None (기록이 캘리브레이션 뒤에 시작함 등).
    시간은 마지막 ready=0 줄부터 잼 (테스트용으로 자른 기록은 캘리브레이션과 판정 구간 사이가 비어 있음)."""
    t_end = None
    nose = body = 0.0
    n = 0
    for j in range(k - 1, -1, -1):
        r = rows[j]
        if r['ready'] == '1':
            break
        if t_end is None:
            t_end = float(r['t'])
        if float(r['t']) < t_end - CALIB_LOOKBACK:
            break
        lms, _ = row_landmarks(r)
        if lms is None or min(lms[i].visibility for i in POSE_IDS) <= VIS_MIN:
            continue
        nose_y = lms[0].y
        hip_y = (lms[23].y + lms[24].y) / 2
        ankle_y = (lms[27].y + lms[28].y) / 2
        if upright_sample(nose_y, hip_y, ankle_y):
            nose += nose_y
            body += hip_y - nose_y
            n += 1
    return (nose / n, body / n, n) if n else None


def replay(rows):
    """돌려줌: {'old': Rule, 'new': Rule, 'frames': 판정한 (추적 중 · 전신) 줄 수, 'calibs': [(t, 표본 수 또는 0)],
    'logged': Counter (기록 ev 칸: LOGGED 의 글자별 수)}."""
    lw, sb, slw = L.LungeWatch(), L.StandBase(), S.SideLungeWatch()
    old, new = Rule(False), Rule(True)
    calibs, logged = [], Counter()
    frames = 0
    calib, cal = None, None
    tracking, lost = True, 0
    for k, row in enumerate(rows):
        ev = (row.get('ev') or '').strip()
        for name in LOGGED:
            if ev.startswith(name):
                logged[name] += 1
        if row['ready'] != '1':
            continue
        base_hip, leg = float(row['base_hip']), float(row['leg'])
        base2d, basez = float(row['base_stag2d']), float(row['base_stagz'])
        base_w = float(row.get('base_width') or 0.0)          # 12/07 전 기록엔 칸이 없음
        if (base_hip, leg, base2d, basez, base_w) != calib:  # 캘리브레이션 (다시 맞추기 포함) 끝 = runner_pose.py 와 같게 처음부터
            calib = (base_hip, leg, base2d, basez, base_w)
            cal = calibration(rows, k)
            calibs.append((float(row['t']), cal[2] if cal else 0))
            lw.reset()
            slw.reset()
            sb = L.StandBase(base_hip)
            old.reset()
            new.reset()
            tracking, lost = True, 0
        t = float(row['t'])
        lms, wlms = row_landmarks(row)
        good = lms is not None and min(lms[i].visibility for i in POSE_IDS) > VIS_MIN
        seen = good or (lms is not None and L.stance_seen(lms, wlms, leg, base2d, basez))
        if not seen:
            lost += 1
            if tracking and lost >= LOST_FRAMES:
                tracking = False
                lw.reset()
                slw.reset()
                old.reset()
                new.reset()
            continue
        lost = 0
        depth = ((lms[23].y + lms[24].y) / 2 - base_hip) / max(leg, 1e-6)
        if not tracking and good and depth < SQ_UP:
            tracking = True                                   # 전신이 보이고 서 있으면 다시 붙음 (runner_pose.py: sq_state 만 처음으로)
            old.state = new.state = 'stand'
        if tracking and good:                                 # runner_pose.py: 사이드 런지 → 스쿼트 → 점프 스쿼트
            s_ev, sf = S.side_lunge_step(slw, t, lms, ASPECT, sb.hip, leg, base_w)
            blocked = slw.busy(sf)
            knee = knee_angle_2d(lms, ASPECT)
            ankle_y = (lms[27].y + lms[28].y) / 2
            dy = (lms[0].y - cal[0]) / max(cal[1], 1e-6) if cal else 0.0
            old.step(t, depth, blocked, knee, dy, ankle_y, leg)
            new.step(t, depth, blocked, knee, dy, ankle_y, leg)
        if tracking:
            frames += 1
            L.lunge_step(lw, sb, t, lms, wlms, good, leg, base2d, basez)
    return {'old': old, 'new': new, 'frames': frames, 'calibs': calibs, 'logged': logged}


def removed_squats(r):
    """옛 규칙에서 1회였는데 새 규칙에선 1회가 아닌 스쿼트 [(t, 가장 굽은 무릎)] (같은 프레임에 끝나므로 시각으로 맞춤)."""
    new_ups = {t for t, e, _ in r['new'].squats if e == 'up'}
    return [(t, kn) for t, e, kn in r['old'].squats if e == 'up' and t not in new_ups]


def log_paths(args):
    out = []
    for a in args:
        if os.path.isdir(a):
            out += sorted(glob.glob(os.path.join(a, '*pose_log.csv')))
        else:
            out.append(a)
    return out


def main(argv):
    show = '--events' in argv
    paths = log_paths([a for a in argv if a != '--events'])
    if not paths:
        print('usage: python squat_replay.py <pose_log.csv or folder> [...] [--events]')
        return 2
    tot = Counter()
    knees = []
    for path in paths:
        rows = read_log(path)
        r = replay(rows)
        o, n, lg = r['old'], r['new'], r['logged']
        cal = ', '.join(f'{t:.1f}s n{c}' if c else f'{t:.1f}s ?' for t, c in r['calibs'])
        print(f'{os.path.basename(path)}: {len(rows)} rows, judged {r["frames"]}, calibrations [{cal}]')
        print(f'  squat  old down {o.count("down")} up {o.count("up")} fail {o.count("fail")}'
              f'  ->  new down {n.count("down")} up {n.count("up")} fail {n.count("fail")}'
              f'   (log DOWN OK {lg["DOWN OK"]} REP +1 {lg["REP +1"]} TOO SHALLOW {lg["TOO SHALLOW"]})')
        print(f'  jump squat  old {len(o.jumps)}  ->  new {len(n.jumps)}   (log JUMP SQUAT {lg["JUMP SQUAT"]})')
        gone = removed_squats(r)
        if gone:
            print('  squats no longer counted (t, most bent knee): ' + ', '.join(f'{t:.1f}s {kn}°' for t, kn in gone))
        if n.jumps:
            print('  jump squats (new): ' + ', '.join(f'{t:.1f}s dy {dy:+.2f} feet {ft:.2f}' for t, dy, ft in n.jumps))
        if show:
            for name, rule in (('old', o), ('new', n)):
                print(f'  [{name}] squat events: ' + ' '.join(f'{t:.2f}{e[0].upper()}{kn}' for t, e, kn in rule.squats))
        for name, rule in (('old', o), ('new', n)):
            for ev in ('down', 'up', 'fail'):
                tot[f'{name} {ev}'] += rule.count(ev)
            tot[f'{name} jump'] += len(rule.jumps)
        for name in LOGGED:
            tot[f'log {name}'] += lg[name]
        knees += [kn for _, kn in gone]
    print(f'TOTAL {len(paths)} logs: squat up old {tot["old up"]} -> new {tot["new up"]} (log REP +1 {tot["log REP +1"]}), '
          f'down old {tot["old down"]} -> new {tot["new down"]}, fail old {tot["old fail"]} -> new {tot["new fail"]}; '
          f'jump squat old {tot["old jump"]} -> new {tot["new jump"]} (log JUMP SQUAT {tot["log JUMP SQUAT"]})')
    if knees:
        print(f'  squats no longer counted: {len(knees)}, most bent knee {min(knees)}° ~ {max(knees)}° (SQ_KNEE {SQ_KNEE:.0f}°)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
