"""model_log*.csv (fittory_gate.py 가 남긴 기록) → 정확도 · F1 · 혼동표.  파이썬 기본 기능만 사용.

쓰는 법:  python model_log_report.py 기록1.csv 기록2.csv ...   (폴더를 주면 그 안의 model_log*.csv 전부)
          python model_log_report.py model_logs --json 결과.json

정답(gt)은 실행할 때 준 JELLY_GT 값이다 (그 실행에서 실제로 한 동작). gt 가 빈 기록은 A · B 에서 빠지고 C 에만 들어간다.
 A. 규칙이 신호를 낸 순간의 모델 분류 — 정답 × 모델 혼동표, 정확도, 동작별 정밀도 · 재현율 · F1
    (점프 스쿼트는 먼저 스쿼트 신호가 나가므로, 정답이 jump_squat 일 때 스쿼트 신호 줄은 A 에서 뺀다)
 B. 모델 단독 감지 횟수 (0.6초 연속 같은 동작) — 정답 × 감지 동작
 C. 규칙 신호와 모델의 일치 / 막은 횟수
 D. 유사도 (기준 동작과 얼마나 비슷했나, 참고 점수) — 동작 (squat / lunge / side_lunge / crunch) · 정답별 횟수 · 중앙값 · 가장 낮은 값
 E. 규칙이 얕다고 실패 처리한 횟수
 F. 추천 — D 와 E 로 고른 '더 연습할 동작' (fittory_gate.recommend 와 같은 규칙. 이 파일 옆에 fittory_gate.py 가 있을 때만)
규칙 신호 이름: stretch_left / stretch_right = 서서 하는 크런치 (모델 동작 crunch_left / crunch_right).
"""
import csv, glob, json, os, sys

CLASSES = ['other', 'squat', 'jump_squat', 'lunge', 'side_lunge', 'crunch_left', 'crunch_right']
AGREE = {'squat': ('squat', 'jump_squat'), 'jumpsquat': ('jump_squat', 'squat'), 'lunge': ('lunge',),
         'stretch_left': ('crunch_left',), 'stretch_right': ('crunch_right',)}


def table(m, rows, cols, title):
    out = [title, '정답\\모델'.ljust(15) + ''.join(c[:13].rjust(14) for c in cols)]
    for r in rows:
        if any(m.get((r, c), 0) for c in cols):
            out.append(r.ljust(15) + ''.join(str(m.get((r, c), 0)).rjust(14) for c in cols))
    return '\n'.join(out)


def main(argv):
    js = argv[argv.index('--json') + 1] if '--json' in argv else None
    paths = []
    for a in (x for x in argv if x != '--json' and x != js):
        paths += sorted(glob.glob(os.path.join(a, '**', 'model_log*.csv'), recursive=True)) if os.path.isdir(a) else [a]
    A, B, nojudge = {}, {}, 0
    S = {}
    F = {}
    C = {e: dict(n=0, agree=0, blocked=0, no_judgment=0) for e in AGREE}
    for p in paths:
        with open(p, encoding='utf-8', newline='') as f:
            for r in csv.DictReader(f):
                gt, top = r['gt'], r['model_top']
                if r['kind'] == 'rule':
                    c = C.setdefault(r['event'], dict(n=0, agree=0, blocked=0, no_judgment=0))
                    c['n'] += 1; c['blocked'] += r['blocked'] == '1'
                    c['no_judgment'] += top == ''; c['agree'] += top in AGREE.get(r['event'], ())
                    if gt and not (gt == 'jump_squat' and r['event'] == 'squat'):
                        if top: A[(gt, top)] = A.get((gt, top), 0) + 1
                        else: nojudge += 1
                elif r['kind'] == 'fail':
                    F[(r['event'], gt or '-')] = F.get((r['event'], gt or '-'), 0) + 1
                elif r['kind'] == 'score' and r.get('similarity'):
                    S.setdefault((r['event'], gt or '-'), []).append((float(r['similarity']), float(r['similarity_pct'])))
                elif r['kind'] == 'detect' and gt:
                    B[(gt, r['event'])] = B.get((gt, r['event']), 0) + 1
    total = sum(A.values()); right = sum(v for (g, m), v in A.items() if g == m)
    per = {}
    for c in CLASSES:
        tp = A.get((c, c), 0); fp = sum(v for (g, m), v in A.items() if m == c and g != c)
        fn = sum(v for (g, m), v in A.items() if g == c and m != c)
        if tp + fp + fn:
            pr, rc = tp / (tp + fp) if tp + fp else 0.0, tp / (tp + fn) if tp + fn else 0.0
            per[c] = dict(n=tp + fn, precision=round(pr, 3), recall=round(rc, 3), f1=round(2 * pr * rc / (pr + rc), 3) if pr + rc else 0.0)
    f1s = [v['f1'] for v in per.values() if v['n']]
    res = dict(files=len(paths), A_events=total, A_accuracy=round(right / total, 3) if total else None,
               A_macro_f1=round(sum(f1s) / len(f1s), 3) if f1s else None, A_per_class=per, A_no_model_judgment=nojudge,
               A_confusion={f'{g}>{m}': v for (g, m), v in sorted(A.items())},
               B_detections={f'{g}>{m}': v for (g, m), v in sorted(B.items())}, C_rule_vs_model=C)
    print(f'기록 파일 {len(paths)}개')
    print(f'\nA. 규칙 신호 순간의 모델 분류: {total}건, 정확도 {res["A_accuracy"]}, 매크로 F1 {res["A_macro_f1"]} (모델 판단 불가 {nojudge}건 제외)')
    for c, v in per.items():
        print(f'   {c:<14} n={v["n"]:<4} 정밀도 {v["precision"]:.3f}  재현율 {v["recall"]:.3f}  F1 {v["f1"]:.3f}')
    print(table(A, CLASSES, CLASSES, '\n   혼동표'))
    print(table(B, CLASSES, CLASSES[1:], '\nB. 모델 단독 감지 횟수'))
    print('\nC. 규칙 신호별: 건수 / 모델 일치 / 막음 / 모델 판단 불가')
    for e, c in C.items():
        if c['n']: print(f'   {e:<14} {c["n"]:>4} / {c["agree"]:>4} / {c["blocked"]:>4} / {c["no_judgment"]:>4}')
    med = lambda v: sorted(v)[len(v) // 2]
    D = {f'{e}|gt={g}': dict(n=len(v), similarity_median=round(med([a for a, _ in v]), 3), similarity_min=round(min(a for a, _ in v), 3),
                             pct_median=med([b for _, b in v])) for (e, g), v in sorted(S.items())}
    res['D_similarity'] = D
    res['E_rule_shallow_fails'] = {f'{e}|gt={g}': n for (e, g), n in sorted(F.items())}
    print('\nD. 유사도 (기준 동작 | 정답): 횟수 / 유사도 중앙값 / 최저 / 백분위 중앙값')
    for k, d in D.items():
        print(f'   {k:<28} {d["n"]:>4} / {d["similarity_median"]:.3f} / {d["similarity_min"]:.3f} / {d["pct_median"]:.0f}')
    if F:
        print('\nE. 규칙이 얕다고 실패 처리한 횟수 (동작 | 정답)')
        for k, n in res['E_rule_shallow_fails'].items():
            print(f'   {k:<28} {n:>4}')
    try:                                     # F. 추천 (여러 기록을 합쳐서)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from fittory_gate import recommend
        sim, fails = {}, {}
        for (e, g), v in S.items():
            sim.setdefault(e, []).extend(b for _, b in v)
        for (e, g), n in F.items():
            fails[e] = fails.get(e, 0) + n
        res['F_recommendation'] = recommend({e: dict(n=len(v), pct_median=med(v)) for e, v in sim.items()}, fails)
        print('\nF. 추천:', res['F_recommendation']['message'])
    except Exception as ex:
        print(f'\nF. 추천 없음 ({ex})')
    if js:
        with open(js, 'w', encoding='utf-8') as f: json.dump(res, f, indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main(sys.argv[1:])
