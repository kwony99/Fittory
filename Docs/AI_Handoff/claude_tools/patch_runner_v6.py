"""Insert the GATE lines into a runner_pose.py (team repo ue58 @ d371e58 layout). Every anchor must match exactly once, or it stops.
Run: python -m tools.patch_runner_v6 ORIGINAL OUT"""
import sys
from pathlib import Path

s = Path(sys.argv[1]).read_text(encoding='utf-8')


def rep(a, b):
    global s
    assert s.count(a) == 1, f'anchor found {s.count(a)} times: {a[:70]!r}'
    s = s.replace(a, b)


rep("from jellygym.poselog import PoseLog\n", """from jellygym.poselog import PoseLog
# ==== GATE BEGIN (모델 판단 기록 · 유사도 · 추천 — JELLY_MODEL_GATE=1 일 때만, 기본은 꺼짐. 설명은 fittory_gate.py 맨 위) ====
try:
    from fittory_gate import ModelGate
    gate = ModelGate.from_env()          # 꺼져 있거나 파일이 없으면 None → 아래 GATE 줄은 아무 일도 하지 않는다
except Exception as _e:
    gate = None
    print(f'MODEL GATE OFF ({_e})')
sq_veto = False                          # GATE: 이번 스쿼트를 모델이 다른 운동으로 봐서 막는 중
# ==== GATE END ====
""")
rep("osc = SimpleUDPClient(OSC_IP, OSC_PORT)\n", """osc = SimpleUDPClient(OSC_IP, OSC_PORT)
if gate is not None:
    gate.attach_osc(osc)                 # GATE: JELLY_MODEL_OSC=1 일 때만 모델 판단을 언리얼로도 보낸다
""")
rep("""        if wl:
            wlms = wl[0]
""", """        if wl:
            wlms = wl[0]
        if gate is not None:                               # GATE: 매 프레임 관절을 넘긴다 (0.2초마다 모델 판단 기록, 1회마다 유사도)
            gate.push(lms, w, h, time.time())
            gate.tick()
""")
rep("""                    sb = StandBase(base_hip)                        # LUNGE: 서 있는 높이 기준도 새로
""", """                    sb = StandBase(base_hip)                        # LUNGE: 서 있는 높이 기준도 새로
                    if gate is not None:
                        gate.reset_lunge()                          # GATE
""")
rep("""                cw.reset()                  # 오블리크 크런치 (진행 중인 것만 버림)
""", """                cw.reset()                  # 오블리크 크런치 (진행 중인 것만 버림)
                if gate is not None:
                    gate.reset_lunge()      # GATE
""")
rep("""                        sq_state = 'down'
                        osc.send_message('/jelly/squatdown', 1)
                        flash = ('DOWN OK', time.time())
                        print('SQUAT DOWN')
""", """                        sq_state = 'down'
                        sq_veto = gate is not None and gate.check('squat')   # GATE: 기록. 켜 두었으면 모델이 다른 운동이라고 확신할 때 막는다
                        if sq_veto:
                            flash = ('GATE: NOT SQUAT', time.time())
                            print('SQUAT DOWN blocked by model gate')
                        else:
                            osc.send_message('/jelly/squatdown', 1)
                            flash = ('DOWN OK', time.time())
                            print('SQUAT DOWN')
""")
rep("""                        osc.send_message('/jelly/squatfail', 1)
""", """                        osc.send_message('/jelly/squatfail', 1)
                        if gate is not None:
                            gate.note_fail('squat')        # GATE: 얕아서 실패한 횟수 기록
""")
rep("""                        sq_state = 'stand'
                        sq_count += 1
                        osc.send_message('/jelly/squatup', 1)
                        flash = ('REP +1', time.time())
                        print(f'SQUAT REP  {sq_count}')
""", """                        sq_state = 'stand'
                        if sq_veto:                        # GATE: 막은 스쿼트는 올라올 때도 보내지 않는다
                            sq_veto = False
                        else:
                            sq_count += 1
                            osc.send_message('/jelly/squatup', 1)
                            flash = ('REP +1', time.time())
                            print(f'SQUAT REP  {sq_count}')
""")
rep("""                    vpose = 'jump'                    # 착지할 때까지 일반 점프 판정을 막는다
                    osc.send_message('/jelly/jumpsquat', 1)
                    flash = ('JUMP SQUAT', time.time())
                    print(f'JUMP SQUAT  {jsq.reps}')
""", """                    vpose = 'jump'                    # 착지할 때까지 일반 점프 판정을 막는다
                    if gate is not None and gate.check('jumpsquat'):     # GATE
                        flash = ('GATE: NOT JUMP SQUAT', time.time())
                        print('JUMP SQUAT blocked by model gate')
                    else:
                        osc.send_message('/jelly/jumpsquat', 1)
                        flash = ('JUMP SQUAT', time.time())
                        print(f'JUMP SQUAT  {jsq.reps}')
""")
rep("""                if cr_ev:
                    osc.send_message('/jelly/stretch', cr_ev)
                    side = 'RIGHT' if cr_ev > 0 else 'LEFT'
                    flash = (f'OBLIQUE {side}', time.time())
                    print(f'OBLIQUE {side} ({cr_ev:+d})  {cw.reps} (L{cw.left}/R{cw.right})')
""", """                if cr_ev:
                    side = 'RIGHT' if cr_ev > 0 else 'LEFT'
                    if gate is not None and gate.check('stretch_right' if cr_ev > 0 else 'stretch_left'):   # GATE
                        flash = ('GATE: NOT OBLIQUE', time.time())
                        print('OBLIQUE blocked by model gate')
                    else:
                        osc.send_message('/jelly/stretch', cr_ev)
                        flash = (f'OBLIQUE {side}', time.time())
                        print(f'OBLIQUE {side} ({cr_ev:+d})  {cw.reps} (L{cw.left}/R{cw.right})')
""")
rep("""            l_ev = lunge_step(lw, sb, time.time(), lms, wlms, good, leg, base_stag2d, base_stagz)
            if l_ev == 'rep':
""", """            l_ev = lunge_step(lw, sb, time.time(), lms, wlms, good, leg, base_stag2d, base_stagz)
            if gate is not None and gate.lunge_by_model:
                # GATE: 런지를 모델로 센다 (JELLY_MODEL_LUNGE=1) — 규칙의 lunge · lungefail 은 기록만 하고 보내지 않는다
                if l_ev == 'rep':
                    gate.check('lunge')
                elif l_ev == 'fail':
                    gate.note_fail('lunge')
                m_side = gate.model_lunge()
                if m_side:
                    osc.send_message('/jelly/lunge', m_side)
                    flash = (f"LUNGE {'L' if m_side < 0 else 'R'} (model)", time.time())
                    print(f'LUNGE by model  {gate.model_lunges}')
            elif l_ev == 'rep' and gate is not None and gate.check('lunge'):   # GATE
                flash = ('GATE: NOT LUNGE', time.time())
                print('LUNGE blocked by model gate')
            elif l_ev == 'rep':
""")
rep("""                osc.send_message('/jelly/lungefail', 1)
""", """                osc.send_message('/jelly/lungefail', 1)
                if gate is not None:
                    gate.note_fail('lunge')                # GATE
""")
rep("""feed.close()                                               # CAMFEED (웹캠은 위 with 블록이 이미 닫음)
""", """feed.close()                                               # CAMFEED (웹캠은 위 with 블록이 이미 닫음)
if gate is not None:
    gate.close()                                           # GATE: 요약 · 추천을 찍고 기록을 닫는다
""")
Path(sys.argv[2]).write_text(s, encoding='utf-8')
print('patched', sys.argv[2])
