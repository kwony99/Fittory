# recog_logs_copy.py - read only on the game side: copies the newest pose logs (pose_log.csv + runtime.log) of the editor project
# and of the exhibition build into Saved/ClaudeSurvey/recog/ so Claude can replay them (12/15 밤, HANDOFF 75).
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/recog_logs_copy.py',encoding='utf-8').read(), {'N': 8})
# Writes Saved/ClaudeSurvey/recog/index.json (every runtime folder: where, id, time, pose_log size, rows) + copies of the newest N
# (by pose_log time) as <where>_<id>_pose_log.csv / _runtime.log. Log 'CLAUDE| RLC'
import unreal, os, json, shutil, time, glob
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
OUTD = ROOT + 'Saved/ClaudeSurvey/recog/'
os.makedirs(OUTD, exist_ok=True)
try:
    N
except NameError:
    N = 8
try:
    MIN_BYTES
except NameError:
    MIN_BYTES = 2000      # {'N': 40, 'MIN_BYTES': 500000}: the newest N logs of at least this size
SRC = {'editor': ROOT + 'Saved/Fittory/Runtime/',
       'build': 'C:/UnrealProjects/Fittory_Build/Windows/Capstone1_Project/Saved/Fittory/Runtime/'}
rows = []
for where, base in SRC.items():
    if not os.path.isdir(base):
        continue
    for d in os.listdir(base):
        p = os.path.join(base, d, 'pose_log.csv')
        if os.path.isfile(p):
            st = os.stat(p)
            rows.append({'where': where, 'id': d, 'mtime': st.st_mtime, 'when': time.strftime('%m-%d %H:%M:%S', time.localtime(st.st_mtime)),
                         'bytes': st.st_size, 'path': p.replace('\\', '/')})
rows.sort(key=lambda r: r['mtime'], reverse=True)
copied = []
for r in [q for q in rows if q['bytes'] >= MIN_BYTES][:N]:
    if os.path.isfile(OUTD + '%s_%s_%s' % (r['where'], time.strftime('%m%d_%H%M', time.localtime(r['mtime'])), r['id'][:8]) + '_pose_log.csv'):
        copied.append('(have) ' + r['id'][:8]); continue
    stem = '%s_%s_%s' % (r['where'], time.strftime('%m%d_%H%M', time.localtime(r['mtime'])), r['id'][:8])
    shutil.copyfile(r['path'], OUTD + stem + '_pose_log.csv')
    rl = os.path.join(os.path.dirname(r['path']), 'runtime.log')
    if os.path.isfile(rl):
        shutil.copyfile(rl, OUTD + stem + '_runtime.log')
    copied.append(stem)
with open(OUTD + 'index.json', 'w', encoding='utf-8') as f:
    json.dump({'all': rows[:400], 'copied': copied, 'count': len(rows)}, f, ensure_ascii=False, indent=1)
unreal.log('CLAUDE| RLC logs %d copied %s' % (len(rows), copied))
