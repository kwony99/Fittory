# changed_since.py - which project files changed after a commit, checked against .git/index (2026-11-25, HANDOFF 19-7).
# Use when writing the git add list for the user: files whose modified time is newer than CHG_CUT (the commit time in seconds,
# from .git/logs/HEAD: the number after the e-mail on the commit's line) are compared with the hash git keeps in .git/index -
# LFS files (*.uasset *.umap *.png *.jpg ...) by their LFS pointer hash (a file can change and keep its size), text files also
# with CRLF turned into LF. Not in the index = new. Saved/, Intermediate/, DerivedDataCache/, Binaries/, .vs/ are skipped.
# Editor Python (any open level, Play or not - it only reads files):
#   py CHG_CUT=1795537925; exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/changed_since.py',encoding='utf-8').read())
# Result: log 'CLAUDE| CHG' (counts, then one line per file: modified / new / deleted / same) + Saved/ClaudeSurvey/changed_since.json.
# 'same' = touched but equal to the commit (no need to add). Files that were already modified before CHG_CUT (the never-commit
# files in CLAUDE.md) are not listed - git status still shows them.
# Untracked files older than CHG_CUT are skipped too: when the work started before the last commit (the user committed part of
# it in the middle, 2026-12-08), use the time of the commit BEFORE the work began, or new files made earlier are missed.
import unreal, os, struct, hashlib, json, fnmatch, traceback
def _C(*a):
    unreal.log('CLAUDE| CHG ' + ' '.join(str(x) for x in a))
try:
    CHG_CUT
except NameError:
    CHG_CUT = 0
_R = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
_SKIP = {'.git', 'Saved', 'Intermediate', 'DerivedDataCache', 'Binaries', '.vs', '.idea'}
_LFS = ['*.uasset', '*.umap', '*.fbx', '*.blend', '*.png', '*.jpg', '*.tga', '*.psd', '*.wav', '*.mp3', '*.mp4']

def _index():
    b = open(_R + '.git/index', 'rb').read()
    assert b[:4] == b'DIRC', 'not an index'
    ver, n = struct.unpack('>II', b[4:12])
    p, out, prev = 12, {}, b''
    for _ in range(n):
        mt = struct.unpack('>I', b[p + 8:p + 12])[0]
        size = struct.unpack('>I', b[p + 36:p + 40])[0]
        sha = b[p + 40:p + 60].hex()
        flags = struct.unpack('>H', b[p + 60:p + 62])[0]
        q = p + 62
        if ver >= 3 and flags & 0x4000:
            q += 2
        if ver == 4:
            k, s = 0, 0                                   # prefix length to drop (varint)
            c = b[q]; q += 1; k = c & 0x7f
            while c & 0x80:
                c = b[q]; q += 1; k = ((k + 1) << 7) | (c & 0x7f)
            e = b.index(b'\0', q)
            name = prev[:len(prev) - k] + b[q:e]
            p = e + 1
        else:
            e = b.index(b'\0', q)
            name = b[q:e]
            p = p + ((e - p + 8) // 8) * 8
        prev = name
        out[name.decode('utf-8')] = (size, sha, mt)
    return ver, out

def _blob(data):
    return hashlib.sha1(b'blob %d\0' % len(data) + data).hexdigest()

def _same(path, data, sha):
    if any(fnmatch.fnmatch(path.lower(), g) for g in _LFS):
        ptr = b'version https://git-lfs.github.com/spec/v1\noid sha256:%s\nsize %d\n' % (hashlib.sha256(data).hexdigest().encode(), len(data))
        return _blob(ptr) == sha or _blob(data) == sha
    return _blob(data) == sha or _blob(data.replace(b'\r\n', b'\n')) == sha

try:
    ver, idx = _index()
    res = {'cut': CHG_CUT, 'index_version': ver, 'index_entries': len(idx), 'modified': [], 'same': [], 'new': [], 'deleted': []}
    for d, dirs, files in os.walk(_R):
        rel = os.path.relpath(d, _R).replace('\\', '/')
        rel = '' if rel == '.' else rel + '/'
        dirs[:] = [x for x in dirs if not (rel == '' and x in _SKIP) and x not in ('.git',) and not (x in ('Intermediate', 'Binaries') and rel.startswith('Plugins/'))]
        for f in files:
            full = d + '/' + f
            path = rel + f
            try:
                mt = os.path.getmtime(full)
            except OSError:
                continue
            if mt <= CHG_CUT:
                continue
            if path in idx:
                data = open(full, 'rb').read()
                (res['same'] if _same(path, data, idx[path][1]) else res['modified']).append(path)
            else:
                res['new'].append(path)
    for path in idx:
        if not os.path.exists(_R + path):
            res['deleted'].append(path)
    for k in ('modified', 'same', 'new', 'deleted'):
        res[k].sort()
    os.makedirs(_R + 'Saved/ClaudeSurvey', exist_ok=True)
    json.dump(res, open(_R + 'Saved/ClaudeSurvey/changed_since.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    _C('index v%d entries %d cut %s -> modified %d same %d new %d deleted %d' % (ver, len(idx), CHG_CUT, len(res['modified']), len(res['same']), len(res['new']), len(res['deleted'])))
    for k in ('modified', 'new', 'deleted', 'same'):
        for x in res[k]:
            _C(' ', k, x)
except Exception:
    _C('ERR', traceback.format_exc().replace('\n', ' / '))
