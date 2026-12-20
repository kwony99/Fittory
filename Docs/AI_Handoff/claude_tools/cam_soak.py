# cam_soak.py - the webcam alone, no game (2026-12-10, HANDOFF 3장 "웹캠 끊김 - 노출 · 장치 (12/10 저녁)")
#   Jelly python, Unreal Play NOT running (the webcam can be open in one program only). No pose finding: only the webcam.
#   cam_soak.py <out.json> <seconds> <config> [<config> ...]     config = msmf:auto  msmf:-5  dshow:auto  dshow:-5
#   e.g. after moving the webcam to another USB port:  ... cam_soak.py soak.json 420 msmf:auto msmf:-5
#   From the editor (Claude): write the arguments into Saved/ClaudeSurvey/cam/soak_args.txt, then
#     py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/cam_soak_launch.py',encoding='utf-8').read())
#   -> Saved/ClaudeSurvey/cam/soak.json (rewritten every 10 s; 'done': true at the end).
# Reads the webcam as fast as it gives pictures and writes down every gap (> 0.15 s), failed-read streak and slow
# read (>= 0.75 s, DirectShow giving the old picture again) with the time since that stream was opened, and pictures/s +
# brightness every 10 s. A stall longer than 3 s -> reopen (written down in 'reopens') and go on.
# The exposure is set with a short DirectShow session before each config (the setting stays in the driver);
# ends with the webcam on auto exposure.
# 12/10 evening (ABKO APC900, rear USB): msmf:auto at 20 pictures/s (dark room) -> reopens at 4.8 / 39 / 122 s;
#   msmf:auto at 30/s -> 0 in 200 s; msmf:-5 -> 0 in 200 s; dshow:-5 -> 1 in 200 s.
import os
os.environ.setdefault('OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS', '0')   # as runner_pose.py
import json
import sys
import time

import cv2

OUT, SECONDS, CONFIGS = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
APIS = {'msmf': cv2.CAP_MSMF, 'dshow': cv2.CAP_DSHOW}
res = {'runs': [], 'done': False, 'start': time.time()}


def save():
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(res, f, indent=1)


def dshow_exposure(expo):
    """Set the exposure with a short DirectShow session (the setting stays in the driver)."""
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    for _ in range(5):
        cap.read()
    if expo == 'auto':
        ok = cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 1)
    else:
        ok = cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0) and cap.set(cv2.CAP_PROP_EXPOSURE, float(expo))
    for _ in range(10):
        cap.read()
    cap.release()
    time.sleep(0.5)
    return ok


def open_cap(api):
    t = time.monotonic()
    cap = cv2.VideoCapture(0, api)
    if api == cv2.CAP_DSHOW:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    n = 0
    while time.monotonic() - t < 8 and n < 5:
        ok, img = cap.read()
        n += 1 if ok else 0
    if api != cv2.CAP_DSHOW:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap, round(time.monotonic() - t, 1), n


for config in CONFIGS:
    name, expo = config.split(':')
    api = APIS[name]
    run = {'config': config, 'set_ok': dshow_exposure(expo), 'events': [], 'per10': [], 'reopens': []}
    res['runs'].append(run)
    cap, sec, n = open_cap(api)
    run['open_sec'], run['open_pictures'] = sec, n
    t0 = time.monotonic()
    last_ok = t0
    fail_start = None
    fails = 0
    win_t, win_n, win_b = t0, 0, []
    while time.monotonic() - t0 < SECONDS:
        a = time.monotonic()
        ok, img = cap.read()
        b = time.monotonic()
        if ok and img is not None and b - a < 0.75:
            if fail_start is not None:
                run['events'].append(['failed', round(fail_start - t0, 2), fails, round(b - fail_start, 2)])
                fail_start, fails = None, 0
            if b - last_ok > 0.15:
                run['events'].append(['gap', round(last_ok - t0, 2), round(b - last_ok, 2)])
            last_ok = b
            win_n += 1
            if win_n % 30 == 1:
                win_b.append(round(float(img[::8, ::8].mean())))
        elif ok:
            run['events'].append(['slow', round(a - t0, 2), round(b - a, 2)])
        else:
            if fail_start is None:
                fail_start = a
            fails += 1
            time.sleep(0.02)
        if b - last_ok > 3.0:
            cap.release()
            time.sleep(0.3)
            cap, sec, n = open_cap(api)
            run['reopens'].append([round(b - t0, 1), sec, n])
            last_ok = time.monotonic()
            fail_start, fails = None, 0
        if b - win_t >= 10:
            run['per10'].append([round(b - t0), round(win_n / (b - win_t), 1), win_b[:1]])
            win_t, win_n, win_b = b, 0, []
            save()
    cap.release()
    time.sleep(0.5)
    save()

res['restored_auto'] = dshow_exposure('auto')
res['done'] = True
save()
