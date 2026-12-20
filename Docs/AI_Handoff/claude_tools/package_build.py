# package_build.py - exhibition build of Fittory (12/15 저녁, HANDOFF 72). Editor Python, NOT during Play.
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/package_build.py',encoding='utf-8').read(), {'P': {'steps': ['check']}})
# Steps (P['steps']):
#   'check'  read only: engine path, free disk space, Tools/vision, Content/Movies, a build already running?
#   'start'  writes Saved/ClaudeSurvey/build/run_build.bat (RunUAT BuildCookRun, Win64 Development, maps L_JellyRoom + L_MainStage +
#            L_Home, pak + iostore, prereqs, archive to ARCHIVE) and starts it detached (keeps running if the editor closes).
#            Output: Saved/ClaudeSurvey/build/uat.log, last line 'EXITCODE=<n>' when done. Cook runs in its own UnrealEditor-Cmd
#            (like the editor's Platforms > Package Project), so the editor can stay open; do not Play / save assets meanwhile.
#   'post'   after EXITCODE=0: copies Tools/vision (no __pycache__ / tests) next to the game (the C++ runtime looks for
#            <game>/Capstone1_Project/Tools/vision, FittoryRuntimeSubsystem.cpp), writes 시연_점검.bat · 시연_준비.bat · 실행 방법.txt ·
#            BUILD_INFO.txt, _check_cam.py, and checks exe / paks / movies / the VC++ runtime installer (vc_redist.x64.exe)
#   'smoke'  starts the built game windowed 1280x720; a tick callback grabs its window twice (PrintWindow -> smoke_<s>.bmp), reads
#            the game log + the Python runtime log after SMOKE_S s, then ends the game (taskkill). Webcam: the editor must not be in Play.
# Log 'CLAUDE| PKG', results Saved/ClaudeSurvey/build/<step>.json
import unreal, os, json, shutil, subprocess, time, traceback, glob, ctypes
from ctypes import wintypes
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()).replace('\\', '/')
ENGINE = unreal.Paths.convert_relative_path_to_full(unreal.Paths.engine_dir()).replace('\\', '/').rstrip('/')
OUTD = ROOT + 'Saved/ClaudeSurvey/build/'
ARCHIVE = 'C:/UnrealProjects/Fittory_Build'
GAME = ARCHIVE + '/Windows'
MAPS = ['/Game/_Jelly/Maps/L_JellyRoom', '/Game/_Jelly/Maps/L_MainStage', '/Game/_Jelly/Maps/L_Home']
PYEXE = 'C:/Miniconda3/envs/jelly/python.exe'
os.makedirs(OUTD, exist_ok=True)
P = globals().get('P') or {}
STEPS = P.get('steps', ['check'])
SMOKE_S = float(P.get('smoke_s', 45))
R = {'log': []}
def L(*a):
    s = ' '.join(str(x) for x in a)
    R['log'].append(s)
    unreal.log('CLAUDE| PKG ' + s)
def free_gb(path):
    return round(shutil.disk_usage(path).free / 1024 ** 3, 1)
def alive(pid):
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    code = wintypes.DWORD()
    ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
    ctypes.windll.kernel32.CloseHandle(h)
    return code.value == 259                                             # STILL_ACTIVE
def running():
    try:
        st = json.load(open(OUTD + 'start.json', encoding='utf-8'))
        return st.get('pid') if st.get('pid') and alive(st['pid']) else None
    except Exception:
        return None

def step_check():
    R['engine'] = ENGINE
    R['runuat'] = os.path.exists(ENGINE + '/Build/BatchFiles/RunUAT.bat')
    R['editor_cmd'] = os.path.exists(ENGINE + '/Binaries/Win64/UnrealEditor-Cmd.exe')
    R['free_gb_C'] = free_gb('C:/')
    R['movies'] = sorted(os.path.basename(f) for f in glob.glob(ROOT + 'Content/Movies/*.mp4'))
    R['vision'] = sorted(os.listdir(ROOT + 'Tools/vision'))
    R['python'] = os.path.exists(PYEXE)
    R['archive_exists'] = os.path.exists(ARCHIVE)
    R['build_running_pid'] = running()
    L('check', json.dumps({k: R[k] for k in R if k != 'log'}, ensure_ascii=False))

def step_start():
    if running():
        raise RuntimeError('a build is already running (pid %s)' % running())
    if free_gb('C:/') < 25:
        raise RuntimeError('only %s GB free on C:' % free_gb('C:/'))
    log = (OUTD + 'uat.log').replace('/', '\\')
    for f in ('uat.log',):
        if os.path.exists(OUTD + f):
            os.replace(OUTD + f, OUTD + f.replace('.log', '_prev.log'))
    args = ['BuildCookRun',
            '-project="%s"' % (ROOT + 'Capstone1_Project.uproject').replace('/', '\\'),
            '-noP4', '-platform=Win64', '-clientconfig=Development', '-target=Capstone1_Project',
            '-installed', '-unrealexe="%s"' % (ENGINE + '/Binaries/Win64/UnrealEditor-Cmd.exe').replace('/', '\\'),
            '-utf8output', '-nocompileeditor', '-skipbuildeditor', '-nocompile', '-nocompileuat',
            '-build', '-cook', '-map=' + '+'.join(MAPS),
            '-stage', '-package', '-pak', '-iostore', '-compressed', '-prereqs',
            '-archive', '-archivedirectory="%s"' % ARCHIVE.replace('/', '\\')]
    bat = OUTD + 'run_build.bat'
    with open(bat, 'w', encoding='utf-8') as f:
        f.write('@echo off\r\nchcp 65001 >nul\r\n')
        f.write('echo START %%DATE%% %%TIME%% > "%s"\r\n' % log)
        f.write('call "%s" %s >> "%s" 2>&1\r\n' % ((ENGINE + '/Build/BatchFiles/RunUAT.bat').replace('/', '\\'), ' '.join(args), log))
        f.write('echo EXITCODE=%%ERRORLEVEL%% >> "%s"\r\n' % log)
        f.write('echo END %%DATE%% %%TIME%% >> "%s"\r\n' % log)
    flags = 0x00000008 | 0x00000200 | 0x08000000      # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW
    p = subprocess.Popen(['cmd.exe', '/c', bat.replace('/', '\\')], creationflags=flags, close_fds=True,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    st = {'pid': p.pid, 'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'args': args, 'archive': ARCHIVE, 'uat_log': log}
    json.dump(st, open(OUTD + 'start.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    R.update(st)
    L('started pid', p.pid, 'log', log)

CHECK_BAT = r'''@echo off
chcp 65001 >nul
title Fittory 시연 점검
echo ==== Fittory 시연 점검 ====
set PY=C:\Miniconda3\envs\jelly\python.exe
if not exist "%PY%" (
  echo [X] 파이썬이 없음: %PY%
  echo     시연_준비.bat 을 먼저 실행해 주세요 (인터넷 필요^)
  goto end
)
echo [O] 파이썬: %PY%
"%PY%" -c "import cv2, mediapipe, pythonosc, numpy; print('[O] 패키지 cv2', cv2.__version__, '/ mediapipe', mediapipe.__version__)"
if errorlevel 1 (
  echo [X] 패키지가 모자람 - 시연_준비.bat 을 실행해 주세요
  goto end
)
if not exist "%~dp0Capstone1_Project\Tools\vision\jellygym\managed_runtime.py" (
  echo [X] Tools\vision 폴더가 없음 - 빌드 폴더를 통째로 다시 복사해 주세요
  goto end
)
echo [O] Tools\vision 있음
echo 웹캠을 5초 동안 열어 봅니다 (게임은 꺼 두세요^) ...
"%PY%" "%~dp0_check_cam.py"
echo.
echo 노트북이면: 내장 카메라가 0번이면 TV 위 웹캠 대신 내장 카메라를 잡을 수 있음 - 장치 관리자에서 내장 카메라 "사용 안 함"
:end
echo.
pause
'''
SETUP_BAT = r'''@echo off
chcp 65001 >nul
title Fittory 시연 준비 (인터넷 필요)
echo ==== Fittory 시연 준비 ====
echo 1) Miniconda 가 C:\Miniconda3 에 있어야 합니다 (없으면 https://docs.conda.io 에서 받아 "C:\Miniconda3" 로 설치^)
if not exist "C:\Miniconda3\Scripts\conda.exe" (
  echo [X] C:\Miniconda3 가 없음
  goto end
)
if exist "C:\Miniconda3\envs\jelly\python.exe" (
  echo [O] jelly 환경이 이미 있음 - 패키지만 맞춥니다
) else (
  call "C:\Miniconda3\Scripts\conda.exe" tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main
  call "C:\Miniconda3\Scripts\conda.exe" tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r
  call "C:\Miniconda3\Scripts\conda.exe" tos accept --override-channels --channel https://repo.anaconda.com/pkgs/msys2
  call "C:\Miniconda3\Scripts\conda.exe" create -y -n jelly python=3.11
)
"C:\Miniconda3\envs\jelly\python.exe" -m pip install -r "%~dp0Capstone1_Project\Tools\vision\requirements-jelly.txt"
echo.
echo 2) 처음 한 번: "%~dp0Engine\Extras\Redist\en-us\vc_redist.x64.exe" 를 실행해 Visual C++ 런타임 설치 (게임이 안 켜질 때^)
echo 3) 시연_점검.bat 으로 확인
:end
echo.
pause
'''
CAM_PY = """# _check_cam.py - 시연_점검.bat 이 부름: 웹캠 0 ~ 2번을 5초씩 열어 초당 장 수
import cv2, time
for i in range(3):
    c = cv2.VideoCapture(i, cv2.CAP_MSMF)
    if not c.isOpened():
        print('[ ] 카메라 %d 번: 없음' % i)
        continue
    t, n, size = time.time(), 0, None
    while time.time() - t < 5:
        r, f = c.read()
        if r:
            n += 1
            size = f.shape[1], f.shape[0]
    c.release()
    print('[O] 카메라 %d 번: %s, 초당 %.1f 장 (25 이상이면 좋음)' % (i, size, n / 5.0))
print('게임은 밝기 검사를 통과한 첫 카메라를 씀 (0 번부터). TV 위 웹캠이 0 번이 아니면 노트북 내장 카메라를 장치 관리자에서 끄기')
"""
HOWTO = '''Fittory 시연용 빌드 ({when}, 커밋 {commit})

실행: 이 폴더의 Capstone1_Project.exe (처음 실행 때 방화벽 창이 뜨면 "허용" - 7000 · 7001 포트, 이 PC 안에서만 씀)
끄기: Ctrl+Shift+Q (Alt+F4 · 창 닫기는 막혀 있음)
운영자 키 (노트북 키보드): F10 다음 관람객 (타이틀 · 오프닝 영상부터) / F7 태엽 한 칸 / F9 키 확인 판 / Ctrl+Space 스킵 / E 카메라 다시 맞추기
리모컨: 방향키 이동 · OK 누르기 · 뒤로 (BackSpace) · 단축키 A 스킵

웹캠 · 자세 인식은 파이썬으로 돌아감: C:\\Miniconda3\\envs\\jelly\\python.exe 가 꼭 있어야 함
  - 데스크탑: 이미 있음
  - 다른 PC: 시연_준비.bat (인터넷 필요) -> 시연_점검.bat
  - 이 폴더 안 Capstone1_Project\\Tools\\vision 을 지우면 카메라가 안 켜짐
판마다 기록: Capstone1_Project\\Saved\\Fittory\\Runtime\\<번호>\\runtime.log (카메라) · Capstone1_Project\\Saved\\Logs (게임)
'''

def step_post():
    log = OUTD + 'uat.log'
    txt = open(log, encoding='utf-8', errors='replace').read() if os.path.exists(log) else ''
    if 'EXITCODE=0' not in txt:
        raise RuntimeError('build not finished with EXITCODE=0 (%s)' % [l for l in txt.splitlines() if 'EXITCODE' in l])
    game = GAME + '/Capstone1_Project'
    if not os.path.exists(GAME + '/Capstone1_Project.exe'):
        raise RuntimeError('no Capstone1_Project.exe in ' + GAME)
    dst = game + '/Tools/vision'
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(ROOT + 'Tools/vision', dst, ignore=shutil.ignore_patterns('__pycache__', 'tests', '*.pyc'))
    R['vision_copied'] = sorted(os.listdir(dst))
    head = open(ROOT + '.git/HEAD', encoding='utf-8').read().strip()
    commit = head
    if head.startswith('ref:'):
        rp = ROOT + '.git/' + head.split(' ', 1)[1]
        commit = open(rp, encoding='utf-8').read().strip() if os.path.exists(rp) else head
    when = time.strftime('%Y-%m-%d %H:%M')
    with open(GAME + '/시연_점검.bat', 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(CHECK_BAT)
    with open(GAME + '/시연_준비.bat', 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(SETUP_BAT)
    with open(GAME + '/_check_cam.py', 'w', encoding='utf-8', newline='\r\n') as f:
        f.write(CAM_PY)
    with open(GAME + '/실행 방법.txt', 'w', encoding='utf-8-sig', newline='\r\n') as f:
        f.write(HOWTO.format(when=when, commit=commit[:7]))
    with open(GAME + '/BUILD_INFO.txt', 'w', encoding='utf-8', newline='\r\n') as f:
        f.write('built %s\ncommit %s\nbranch %s\nconfig Win64 Development\nmaps %s\n' % (when, commit, head, ' '.join(MAPS)))
    size = 0
    for d, _, fs in os.walk(GAME):
        for fn in fs:
            size += os.path.getsize(os.path.join(d, fn))
    R['size_gb'] = round(size / 1024 ** 3, 2)
    R['movies'] = sorted(os.path.basename(f) for f in glob.glob(game + '/Content/Movies/*.mp4'))
    R['paks'] = sorted(os.path.basename(f) for f in glob.glob(game + '/Content/Paks/*'))
    R['prereq'] = os.path.exists(GAME + '/Engine/Extras/Redist/en-us/vc_redist.x64.exe')   # 5.8: no UEPrereqSetup, the VC++ runtime
    R['top'] = sorted(os.listdir(GAME))
    R['commit'] = commit
    lines = txt.splitlines()
    R['cooked_maps'] = sorted(set(l.strip()[-120:] for l in lines if 'L_MainStage' in l or 'L_Home' in l or 'L_JellyRoom' in l))[:12]
    R['warnings'] = len([l for l in lines if 'Warning:' in l])
    R['errors'] = [l[-200:] for l in lines if 'Error:' in l][:20]
    L('post', json.dumps({k: R[k] for k in R if k not in ('log', 'cooked_maps')}, ensure_ascii=False))

# ---------------- smoke ----------------
def windows_of(pid):
    u = ctypes.windll.user32
    out = []
    def cb(h, l):
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h):
            n = u.GetWindowTextLengthW(h)
            b = ctypes.create_unicode_buffer(n + 1)
            u.GetWindowTextW(h, b, n + 1)
            out.append((h, b.value))
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(cb), 0)
    return out
def grab(hwnd, path):
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    r = wintypes.RECT()
    u.GetClientRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    hdc = u.GetDC(hwnd); mdc = g.CreateCompatibleDC(hdc); bmp = g.CreateCompatibleBitmap(hdc, w, h)
    g.SelectObject(mdc, bmp)
    ok = u.PrintWindow(hwnd, mdc, 3)          # PW_CLIENTONLY | PW_RENDERFULLCONTENT
    class BIH(ctypes.Structure):
        _fields_ = [('biSize', wintypes.DWORD), ('biWidth', wintypes.LONG), ('biHeight', wintypes.LONG), ('biPlanes', wintypes.WORD),
                    ('biBitCount', wintypes.WORD), ('biCompression', wintypes.DWORD), ('biSizeImage', wintypes.DWORD),
                    ('biXPelsPerMeter', wintypes.LONG), ('biYPelsPerMeter', wintypes.LONG), ('biClrUsed', wintypes.DWORD),
                    ('biClrImportant', wintypes.DWORD)]
    bi = BIH(40, w, h, 1, 24, 0, 0, 0, 0, 0, 0)
    stride = ((w * 3 + 3) // 4) * 4
    buf = ctypes.create_string_buffer(stride * h)
    g.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    import struct
    with open(path, 'wb') as f:
        f.write(b'BM' + struct.pack('<IHHI', 14 + 40 + len(buf.raw), 0, 0, 54))
        f.write(bytes(bi)); f.write(buf.raw)
    g.DeleteObject(bmp); g.DeleteDC(mdc); u.ReleaseDC(hwnd, hdc)
    return ok, w, h
def step_smoke():
    # non-blocking: starts the game, a slate tick callback grabs its window at SMOKE_S / 2 and SMOKE_S - 2, then reads the logs,
    # ends the game and writes smoke.json (log 'CLAUDE| PKG smoke done')
    exe = GAME + '/Capstone1_Project.exe'
    if not os.path.exists(exe):
        raise RuntimeError('no build')
    game = GAME + '/Capstone1_Project'
    S = {'t0': time.time(), 'logs0': set(glob.glob(game + '/Saved/Fittory/Runtime/*')), 'marks': [SMOKE_S * 0.5, SMOKE_S - 2],
         'shots': [], 'h': None}
    p = subprocess.Popen([exe.replace('/', '\\'), '-windowed', '-ResX=1280', '-ResY=720', '-log=SmokeTest.log'], cwd=GAME.replace('/', '\\'))
    R['pid'] = p.pid
    L('smoke: game started pid', p.pid, '- results in', SMOKE_S, 's')
    def game_pids():
        out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Capstone1_Project.exe', '/FO', 'CSV', '/NH'],
                             capture_output=True, text=True, creationflags=0x08000000).stdout
        return [int(l.split('","')[1]) for l in out.strip().splitlines() if l.startswith('"Capstone1')]
    def finish():
        unreal.unregister_slate_post_tick_callback(S['h'])
        R['shots'] = S['shots']
        gl = game + '/Saved/Logs/SmokeTest.log'
        if os.path.exists(gl):
            lines = open(gl, encoding='utf-8', errors='replace').read().splitlines()
            keys = ('LoadMap', 'Error', 'Fittory', 'JellyRemote', 'LogMedia', 'OSC', 'Python', 'runtime', 'Warning: Failed')
            R['game_log'] = [l[-220:] for l in lines if any(k in l for k in keys)][:80]
            R['game_log_lines'] = len(lines)
        new = sorted(set(glob.glob(game + '/Saved/Fittory/Runtime/*')) - S['logs0'])
        R['runtime_dirs'] = new
        if new and os.path.exists(new[-1] + '/runtime.log'):
            R['runtime_log'] = open(new[-1] + '/runtime.log', encoding='utf-8', errors='replace').read().splitlines()[-30:]
        subprocess.run(['taskkill', '/F', '/T', '/IM', 'Capstone1_Project.exe'], capture_output=True, creationflags=0x08000000)
        with open(OUTD + 'smoke.json', 'w', encoding='utf-8') as f:
            json.dump(R, f, ensure_ascii=False, indent=1, default=str)
        L('smoke done shots', len(S['shots']), 'runtime dirs', len(new), 'game log lines', R.get('game_log_lines'))
    def tick(dt):
        try:
            el = time.time() - S['t0']
            if S['marks'] and el >= S['marks'][0]:
                S['marks'].pop(0)
                for pid in game_pids():
                    for h, t in windows_of(pid):
                        path = OUTD + 'smoke_%02d.bmp' % int(el)
                        ok, w, hh = grab(h, path)
                        S['shots'].append([path, t, ok, w, hh])
            if el >= SMOKE_S:
                finish()
        except Exception:
            R['smoke_err'] = traceback.format_exc()
            L('smoke ERR', R['smoke_err'].replace('\n', ' / '))
            try:
                finish()
            except Exception:
                unreal.unregister_slate_post_tick_callback(S['h'])
    S['h'] = unreal.register_slate_post_tick_callback(tick)

STEP_FN = {'check': step_check, 'start': step_start, 'post': step_post, 'smoke': step_smoke}
for s_name in STEPS:
    try:
        L('step', s_name)
        STEP_FN[s_name]()
    except Exception as ex:
        R.setdefault('err', []).append('%s: %s' % (s_name, ex))
        L('ERROR in', s_name, ex, traceback.format_exc().replace('\n', ' / ')[-600:])
        break
    with open(OUTD + s_name + '.json', 'w', encoding='utf-8') as f:
        json.dump(R, f, ensure_ascii=False, indent=1, default=str)
L('done', STEPS, 'errors', len(R.get('err', [])))
