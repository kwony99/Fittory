"""판정 숫자 기록 — Play 중 프레임마다 판정에 쓰는 랜드마크 원래 값을 CSV 로 남긴다 (HANDOFF.md 18-8).

언리얼 Play 로 켜졌을 때만 (managed_runtime.py 가 JELLY_CONTROL_DIR 을 넣음) <그 폴더>/pose_log.csv
= Saved/Fittory/Runtime/<id>/pose_log.csv (git 이 무시하는 폴더). 최대 MAX_SEC 초까지만.
계산한 값이 아니라 원래 값(화면 x · y · 신뢰도, 3D z) + 캘리브레이션 값을 남겨서, 나중에 판정 계산을 바꿔도
같은 기록을 Docs/AI_Handoff/claude_tools/pose_replay.py 로 다시 돌려 볼 수 있다. 카메라 · cv2 · numpy 없음.
"""
import csv
import os
from types import SimpleNamespace

POSE_IDS = (0, 11, 12, 23, 24, 25, 26, 27, 28)     # 코 · 어깨 · 엉덩이 · 무릎 · 발목
WORLD_IDS = (23, 24, 25, 26, 27, 28)               # 3D z (m): 엉덩이 · 무릎 · 발목
ARM_IDS = (13, 14, 15, 16)                         # 팔꿈치 · 손목 (12/01 오블리크 크런치 — 옛 기록엔 없음, good 판정엔 안 씀)
MAX_SEC = 1800.0                                   # 30분
FLUSH_EVERY = 20                                   # 줄 (≈ 1초) — Play 를 끄면 파이썬이 바로 끝나서 close() 를 못 할 수 있음

HEADER = (['t', 'ready', 'tracking', 'good', 'base_hip', 'leg', 'base_stag2d', 'base_stagz', 'base_width']
          + [f'{c}{i}' for i in POSE_IDS for c in ('x', 'y', 'v')]
          + [f'wz{i}' for i in WORLD_IDS]
          + [f'{c}{i}' for i in ARM_IDS for c in ('x', 'y', 'v')]
          + ['ev'])


def _f(v):
    return f'{v:.5f}'


class PoseLog:
    def __init__(self, path, max_sec=MAX_SEC):
        self.path = path
        self.max_sec = max_sec
        self.t0 = None
        self.rows = 0
        self.file = open(path, 'w', newline='', encoding='utf-8')
        self.writer = csv.writer(self.file)
        self.writer.writerow(HEADER)

    @staticmethod
    def from_env():
        """언리얼 Play (JELLY_CONTROL_DIR 있음) 면 <그 폴더>/pose_log.csv, 아니면 (run.bat 등) None. 못 열어도 None."""
        folder = os.environ.get('JELLY_CONTROL_DIR')
        if not folder:
            return None
        try:
            return PoseLog(os.path.join(folder, 'pose_log.csv'))
        except OSError as e:
            print(f'[poselog] cannot open: {e}', flush=True)
            return None

    def write(self, t, ready, tracking, good, base, lms, wlms, ev=''):
        """한 프레임. base = (base_hip, leg, base_stag2d, base_stagz, base_width) — base_width (12/07 사이드 런지) 가 없는
        4칸이면 0 으로 씀. lms / wlms 가 None 이면 그 칸은 비움."""
        if self.file is None:
            return
        if self.t0 is None:
            self.t0 = t
        if t - self.t0 > self.max_sec:
            return
        base = tuple(base) + (0.0,) * (5 - len(base))
        row = [f'{t:.3f}', int(bool(ready)), int(bool(tracking)), int(bool(good))] + [_f(b) for b in base]
        for i in POSE_IDS:
            if lms is None:
                row += ['', '', '']
            else:
                lm = lms[i]
                row += [_f(lm.x), _f(lm.y), _f(getattr(lm, 'visibility', 1.0) or 0.0)]
        for i in WORLD_IDS:
            row.append('' if wlms is None else _f(wlms[i].z))
        for i in ARM_IDS:
            if lms is None:
                row += ['', '', '']
            else:
                lm = lms[i]
                row += [_f(lm.x), _f(lm.y), _f(getattr(lm, 'visibility', 1.0) or 0.0)]
        row.append(str(ev).replace(',', ' ').replace('\n', ' '))
        try:
            self.writer.writerow(row)
            self.rows += 1
            if self.rows % FLUSH_EVERY == 0:
                self.file.flush()
        except OSError as e:
            self._stop(e)

    def _stop(self, e):
        """기록이 실패하면 (디스크가 꽉 참 등) 기록만 끈다 — 카메라 인식 (runner_pose.py) 은 멈추면 안 됨."""
        print(f'[poselog] stopped: {e}', flush=True)
        f, self.file = self.file, None
        try:
            f.close()
        except OSError:
            pass

    def close(self):
        if self.file is not None:
            f, self.file = self.file, None
            try:
                f.close()
            except OSError as e:
                print(f'[poselog] close failed: {e}', flush=True)


def read_log(path):
    """CSV 를 줄마다 dict (값은 글자) 로."""
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def row_landmarks(row):
    """한 줄 → (lms, wlms). 33칸 목록 (기록에 없는 번호는 None, 팔 칸이 없는 옛 기록이면 팔꿈치 · 손목도 None). 랜드마크가 없던 줄이면 (None, None), 3D 가 없으면 wlms = None."""
    if row.get('x0', '') == '':
        return None, None
    lms = [None] * 33
    for i in POSE_IDS:
        lms[i] = SimpleNamespace(x=float(row[f'x{i}']), y=float(row[f'y{i}']), z=0.0, visibility=float(row[f'v{i}']))
    for i in ARM_IDS:                                 # 12/01 전 기록엔 칸이 없음 → None (팔꿈치를 못 봄)
        if row.get(f'x{i}', '') != '':
            lms[i] = SimpleNamespace(x=float(row[f'x{i}']), y=float(row[f'y{i}']), z=0.0, visibility=float(row[f'v{i}']))
    wlms = None
    if row.get(f'wz{WORLD_IDS[0]}', '') != '':
        wlms = [None] * 33
        for i in WORLD_IDS:
            wlms[i] = SimpleNamespace(x=0.0, y=0.0, z=float(row[f'wz{i}']), visibility=1.0)
    return lms, wlms
