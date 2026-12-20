# package_zip.py - zips the exhibition build into one file on the Desktop (2026-12-15 밤, HANDOFF.md 75-7) to send it to someone.
#   Editor Python (빌드 게임은 꺼 두는 게 좋음):
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/package_zip.py',encoding='utf-8').read())
#   -> starts itself again with the jelly Python (no window) and returns at once (the editor does not wait, about 2 - 4 minutes).
#   Zip: <바탕 화면>/Fittory_Build_<월일>.zip, top folder Fittory_Build_<월일>/ = everything in C:/UnrealProjects/Fittory_Build/Windows
#   except Capstone1_Project/Saved (Play logs · pose logs with body points · save files · settings the game made while running)
#   and __pycache__. Already-compressed files (.pak .ucas .utoc .mp4 .npz .task) are stored, the rest deflated. Written as
#   <zip>.part, checked (every CRC read back), then renamed. Same name again = replaced.
#   Progress / result: Saved/ClaudeSurvey/build/zip.json ('state': running / done / error), log 'CLAUDE| ZIP' (start only).
import json
import os
import sys
import time
import traceback
import zipfile

ROOT = r'C:\UnrealProjects\Capstone1_Project'
PY = r'C:/Miniconda3/envs/jelly/python.exe'
SRC = r'C:\UnrealProjects\Fittory_Build\Windows'
SCRIPT = ROOT + r'\Docs\AI_Handoff\claude_tools\package_zip.py'
OUT = ROOT + r'\Saved\ClaudeSurvey\build\zip.json'
STORE = ('.pak', '.ucas', '.utoc', '.mp4', '.npz', '.task', '.zip', '.png', '.jpg')
SKIP_DIRS = (os.path.join('Capstone1_Project', 'Saved'),)

try:
    import unreal
except ImportError:
    unreal = None


def desktop():
    """진짜 바탕 화면 폴더 (OneDrive 로 옮겨져 있어도)."""
    import ctypes
    buf = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(0, 0x10, 0, 0, buf)      # CSIDL_DESKTOPDIRECTORY
    return buf.value or os.path.join(os.path.expanduser('~'), 'Desktop')


def files_to_zip():
    out = []
    for d, dirs, names in os.walk(SRC):
        rel_d = os.path.relpath(d, SRC)
        dirs[:] = [x for x in dirs if x != '__pycache__' and os.path.normpath(os.path.join(rel_d, x)) not in SKIP_DIRS]
        for n in names:
            p = os.path.join(d, n)
            out.append((p, os.path.normpath(os.path.join(rel_d, n)), os.path.getsize(p)))
    return out


def save(r):
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(r, f, ensure_ascii=False, indent=1)


def worker(name):
    r = {'state': 'running', 'src': SRC, 'started': time.strftime('%H:%M:%S')}
    try:
        dst = os.path.join(desktop(), name + '.zip')
        r['zip'] = dst
        items = files_to_zip()
        total = sum(s for _, _, s in items)
        r.update(files=len(items), src_bytes=total, done_bytes=0)
        save(r)
        part = dst + '.part'
        done, last = 0, 0
        with zipfile.ZipFile(part, 'w', allowZip64=True) as z:
            for p, rel, size in items:
                arc = name + '/' + rel.replace('\\', '/')
                if rel.lower().endswith(STORE):
                    z.write(p, arc, compress_type=zipfile.ZIP_STORED)
                else:
                    z.write(p, arc, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)
                done += size
                if done - last > 100 * 1024 * 1024:
                    last = done
                    r['done_bytes'] = done
                    save(r)
        r['done_bytes'] = done
        r['state'] = 'checking'
        save(r)
        with zipfile.ZipFile(part) as z:
            bad = z.testzip()
            r['entries'] = len(z.namelist())
        if bad:
            raise RuntimeError('CRC check failed: ' + bad)
        os.replace(part, dst)
        r.update(state='done', zip_bytes=os.path.getsize(dst), finished=time.strftime('%H:%M:%S'))
    except Exception:
        r.update(state='error', error=traceback.format_exc())
    save(r)


if unreal is None:                       # jelly Python: the real work
    worker(sys.argv[1])
else:                                    # editor: start the worker and return
    import subprocess
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    _name = 'Fittory_Build_' + time.strftime('%m%d')
    save({'state': 'starting', 'name': _name})
    _log = open(OUT[:-5] + '.log', 'w')
    _p = subprocess.Popen([PY, SCRIPT, _name], stdout=_log, stderr=subprocess.STDOUT, creationflags=0x08000000, cwd=ROOT)
    unreal.log('CLAUDE| ZIP started pid %d name %s -> %s' % (_p.pid, _name, OUT))
