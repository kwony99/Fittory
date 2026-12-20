"""Observable framing hints and continuous animation signals, NOT form scores."""
import numpy as np


def point(frame, index):
    landmarks = frame.get('landmarks', [])
    if not frame.get('pose_detected') or len(landmarks) != 33:
        return None
    lm = landmarks[index]
    if not lm or not np.isfinite([lm.get(k, float('nan')) for k in ('x','y','visibility','presence')]).all():
        return None
    if lm['visibility'] < .5 or lm['presence'] < .5 or not 0 <= lm['x'] <= 1 or not 0 <= lm['y'] <= 1:
        return None
    return np.array([lm['x'], lm['y']], dtype=float)


def framing_status(frame, exercise):
    lower_body = exercise in ('squat', 'lunge')
    required = [0,11,12,23,24,25,26,27,28,29,30,31,32] if lower_body else [0,11,12,13,14,15,16]
    points = {j: point(frame, j) for j in required}
    missing = [j for j,p in points.items() if p is None]
    if not frame.get('pose_detected'):
        state, message = 'not_found', '사람을 찾지 못했어요. 조명과 카메라 방향을 확인하세요.'
    elif missing:
        state, message = 'incomplete', ('머리부터 발까지 보이게 카메라 위치·각도와 가림을 확인하세요.' if lower_body
                                        else '머리와 양쪽 어깨·팔꿈치·손목이 보이게 조정하세요.')
    else:
        xy = np.stack(list(points.values()))
        if np.any(xy < .04) or np.any(xy > .96):
            state, message = 'edge', '몸이 화면 가장자리에 있어요. 움직일 여유 공간을 확보하세요.'
        elif float(np.ptp(xy[:,1])) < (.45 if lower_body else .25):
            state, message = 'small', '몸이 작게 보여요. 전신을 유지하면서 조금 가까이 서보세요.'
        else:
            state, message = 'ready', '현재 필요한 부위가 보여요. 동작 전체에서도 잘리지 않는지 확인하세요.'
    return {'state': state, 'message': message, 'missing_joints': missing,
            'purpose': 'framing only, not posture correctness or distance measurement'}


def motion_signal(frame, exercise):
    """Unsmoothed, camera-view-dependent 0..1 animation control, never a reward."""
    kind = 'squat_bend' if exercise == 'squat' else 'arm_raise'
    invalid = {'kind':kind, 'valid':False, 'value':None, 'is_quality_score':False}
    ids = (23,25,27,24,26,28) if exercise == 'squat' else (11,12,15,16)
    points = [point(frame,j) for j in ids]
    if any(p is None for p in points):
        return invalid
    xy = np.stack(points)
    xy[:,0] *= frame['width']/frame['height']
    if exercise == 'squat':
        triples = xy.reshape(2,3,2)
        a, b = triples[:,0]-triples[:,1], triples[:,2]-triples[:,1]
        denom = np.linalg.norm(a,axis=1)*np.linalg.norm(b,axis=1)
        if np.any(denom < 1e-6): return invalid
        angles = np.degrees(np.arccos(np.clip((a*b).sum(axis=1)/denom,-1,1)))
        value = float(np.clip((170-float(angles.mean()))/80,0,1))
    else:
        width = np.linalg.norm(xy[0]-xy[1])
        if width < .05: return invalid
        value = float(np.clip(((xy[:2,1].mean()-xy[2:,1].mean())/width+.6)/1.6,0,1))
    return {'kind':kind, 'valid':True, 'value':value, 'is_quality_score':False}
