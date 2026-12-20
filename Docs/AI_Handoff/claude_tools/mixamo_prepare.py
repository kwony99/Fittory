# mixamo_prepare.py - get downloaded Mixamo FBX files ready for import: In Place where wanted + leg/arm flip fix (2026-11-18, HANDOFF.md 14-17)
# Reads every .fbx in MIXDIR (default Saved/Mixamo), writes the ready file with the same name to OUTDIR (default Saved/ClaudeSurvey/s4/mixready):
#   1) names in INPLACE: hips travel removed with fbx_inplace.py (only when the hips really travel: > 5 % of the hips height)
#   2) every file: fbx_fix_twist.py (smooths a bone that jumps > 100 deg or twists > 45 deg in one frame, plus its children, over that short window)
#      + FORCE windows: frames that still pop on the game bunny after retargeting (found with anim_check.py), blended by hand
#      + KNEE limits: knees folded 160-180 deg on BUNNY_FOR_MIXAMO are turned back to the limit first (else the game bunny's knee pops between two sides)
#   files that need nothing are copied as they are, so OUTDIR always has the full set (OUTDIR/_inplace/ keeps the in-between files).
# Then import from OUTDIR:
#   py MIXDIR=r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/mixready'; REDO=[]; NAMES=None; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/mixamo_import_boss.py',encoding='utf-8').read())
# How: py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/mixamo_prepare.py',encoding='utf-8').read())
#   options on the same line: MIXDIR=r'...'; OUTDIR=r'...'; INPLACE=['Boss_Walk']; NAMES=['Boss_Walk']   (names stay in the editor's globals -> give them every time)
# Result: Saved/ClaudeSurvey/s4/mixamo_prepare.json, log 'CLAUDE| PREP' (per file: hips travel, in place done or not, flip report)
import os, json, shutil, struct
TOOLS = r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools'
try:
    MIXDIR
except NameError:
    MIXDIR = r'C:/UnrealProjects/Capstone1_Project/Saved/Mixamo'
try:
    OUTDIR
except NameError:
    OUTDIR = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/mixready'
try:
    INPLACE
except NameError:
    INPLACE = ['Boss_WindBack', 'Boss_WindLean', 'Boss_Walk']   # loops that must stay in place (HANDOFF 14-17 table: 1, 2, 4)
try:
    NAMES
except NameError:
    NAMES = None
# Hand-picked windows (always from this file - add new ones here, not on the py line: names on the py line stay in the editor's globals).
# 11/18 anim_check.py on the _V3 results: FightIdle left leg folds at frames 18-21, KnockDown right leg at 14-16,
# Throw right leg at 38-39, GetUp left leg 126-140 (+ pops at 123/132/141) and right leg pops at 124/126/136
FORCE = {'Boss_FightIdle': {'LeftUpLeg': [(16, 23)]}, 'Boss_KnockDown': {'RightUpLeg': [(12, 19)]},
         'Boss_Throw': {'RightUpLeg': [(36, 41)]},
         'Boss_GetUp': {'LeftUpLeg': [(121, 143)], 'RightUpLeg': [(122, 128), (134, 138)]},
         'Boss_Walk': {'LeftUpLeg': [(24, 3)], 'RightUpLeg': [(10, 16)]}}   # (24, 3) = over the loop seam: frames 25..31 and 0..2 (left leg folded there on the game bunny)
# Knee limits in degrees (bend 0 = straight leg). 11/18: Boss_WindLean's left knee is folded 160-180 deg in frames 1-38 and the right one in 41-74
# -> on the game bunny the left knee jumped between ~105 and ~170 deg every few frames. Limited to 140 before the flip search.
KNEE = {'Boss_WindLean': {'LeftLeg': 140.0, 'RightLeg': 140.0}}
OUTJ = r'C:/UnrealProjects/Capstone1_Project/Saved/ClaudeSurvey/s4/mixamo_prepare.json'

def _L(msg):
    try:
        import unreal
        unreal.log('CLAUDE| PREP ' + msg)
    except ImportError:
        print(msg)

# load the two tools into their own namespaces (so a SRC / DST left in the editor's globals cannot start them)
NS_IN = {'__name__': 'fbx_inplace'}
exec(open(TOOLS + '/fbx_inplace.py', encoding='utf-8').read(), NS_IN)
NS_TW = {'__name__': 'fbx_fix_twist'}
exec(open(TOOLS + '/fbx_fix_twist.py', encoding='utf-8').read(), NS_TW)

def hips_travel(path):
    # (travel on X and Z from the first to the last key, hips height) of mixamorig:Hips 'Lcl Translation'
    d = bytearray(open(path, 'rb').read())
    big = struct.unpack_from('<I', d, 23)[0] >= 7500
    off = 27; top = {}
    while True:
        n, off = NS_IN['_node'](d, off, big)
        if n is None:
            break
        top[n[0]] = n
    objs = top['Objects'][2]; conns = top['Connections'][2]
    byid = {c[1][0]: c for c in objs if c[1] and isinstance(c[1][0], int)}
    hips = [c for c in objs if c[0] == 'Model' and str(c[1][1]).startswith('mixamorig:Hips')]
    if not hips:
        return None
    hid = hips[0][1][0]
    cn = [c[1][1] for c in conns if c[1][0] == 'OP' and c[1][2] == hid and c[1][3] == 'Lcl Translation']
    if not cn:
        return None
    out = {}
    for c in conns:
        if c[1][0] == 'OP' and c[1][2] == cn[0]:
            cur = byid[c[1][1]]
            kv = [k for k in cur[2] if k[0] == 'KeyValueFloat'][0][1][0]
            vals = NS_IN['_arr'](d, kv)[0]
            out[c[1][3][-1]] = (vals[0], vals[-1], sum(vals) / len(vals))
    if not all(a in out for a in 'XYZ'):
        return None
    return {'x': out['X'][1] - out['X'][0], 'z': out['Z'][1] - out['Z'][0], 'height': out['Y'][2]}

os.makedirs(OUTDIR, exist_ok=True)
R = {'mixdir': MIXDIR, 'outdir': OUTDIR, 'inplace': INPLACE, 'files': {}}
files = sorted(f for f in os.listdir(MIXDIR) if f.lower().endswith('.fbx'))
for f in files:
    name = os.path.splitext(f)[0]
    if NAMES and name not in NAMES:
        continue
    src = MIXDIR + '/' + f
    dst = OUTDIR + '/' + f
    tmp = OUTDIR + '/_inplace/' + f   # in-between file (kept, overwritten next time)
    info = {}
    try:
        tr = hips_travel(src)
        info['hips'] = None if tr is None else {k: round(v, 4) for k, v in tr.items()}
        cur = src
        if name in INPLACE and tr is not None and max(abs(tr['x']), abs(tr['z'])) > 0.05 * abs(tr['height'] or 1.0):
            info['inplace'] = NS_IN['fbx_inplace'](src, tmp, 'XZ')
            cur = tmp
        else:
            info['inplace'] = 'not needed' if name in INPLACE else 'not asked'
        shutil.copyfile(cur, dst)                              # as it is ...
        info['flip'] = NS_TW['fbx_fix_twist'](cur, dst, 100.0, 45.0, FORCE.get(name), KNEE.get(name))  # ... and overwritten only when something was fixed
    except Exception as e:
        info['error'] = str(e)[:200]
    R['files'][name] = info
    _L('%s hips %s | in place: %s | flip: %s%s' % (name, info.get('hips'), info.get('inplace'), info.get('flip'), (' | ERROR ' + info['error']) if 'error' in info else ''))
with open(OUTJ, 'w', encoding='utf-8') as fo:
    json.dump(R, fo, ensure_ascii=False, indent=1)
_L('done %d files -> %s' % (len(R['files']), OUTDIR))
