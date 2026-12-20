# cam_diag_info.py - why does the webcam picture stop during Play ("카메라 준비 중…")? (2026-11-22, HANDOFF 14-26)
# Collects facts only. Nothing in the project changes; no camera is opened; no picture is taken.
#   1. which programs used a webcam today and when (Windows privacy record:
#      HKCU\Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\webcam, last use per program)
#   2. camera devices (Get-PnpDevice) and today's device / USB events (System log, Kernel-PnP)
#   3. git log of Tools/vision and the camera plugin (hash, date, message only)
# Output: Saved/ClaudeDiag/cam_info.txt   Log line: 'CLAUDE| CAMINFO'
# Run in the Unreal Editor console:
#   py exec(open(r'C:/UnrealProjects/Capstone1_Project/Docs/AI_Handoff/claude_tools/cam_diag_info.py',encoding='utf-8').read())
import os, subprocess, datetime, traceback
import unreal

PROJ = r'C:/UnrealProjects/Capstone1_Project'
OUT_DIR = os.path.join(PROJ, 'Saved', 'ClaudeDiag')
os.makedirs(OUT_DIR, exist_ok=True)
OUT = os.path.join(OUT_DIR, 'cam_info.txt')
lines = []


def W(*a):
    lines.append(' '.join(str(x) for x in a))


def local_time(filetime):
    if not filetime:
        return None
    return datetime.datetime.fromtimestamp((filetime - 116444736000000000) / 1e7)


def webcam_record():
    import winreg
    base = r'Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\webcam'
    since = datetime.datetime.now() - datetime.timedelta(days=2)
    rows = []

    def walk(path, kind):
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, path)
        except OSError:
            return
        i = 0
        while True:
            try:
                name = winreg.EnumKey(key, i)
            except OSError:
                break
            i += 1
            if name == 'NonPackaged':
                walk(path + '\\NonPackaged', 'program')
                continue
            try:
                sub = winreg.OpenKey(key, name)
                start = winreg.QueryValueEx(sub, 'LastUsedTimeStart')[0]
                stop = winreg.QueryValueEx(sub, 'LastUsedTimeStop')[0]
            except OSError:
                continue
            t0, t1 = local_time(start), local_time(stop)
            if t0 and t0 >= since:
                rows.append((t0, t1, kind, name.replace('#', '\\')))

    walk(base, 'app')
    W('== 1. webcam use in the last 2 days (Windows keeps only the LAST use of each program)')
    if not rows:
        W('   (none)')
    for t0, t1, kind, name in sorted(rows):
        W('  ', t0.strftime('%m-%d %H:%M:%S'), '->', t1.strftime('%m-%d %H:%M:%S') if t1 else 'STILL USING',
          f'({(t1 - t0).total_seconds():.0f}s)' if t1 else '', kind, name)


PS = r'''
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$since = (Get-Date).Date
"== 2a. camera devices"
Get-PnpDevice -Class Camera,Image -ErrorAction SilentlyContinue | Format-Table -AutoSize Status,Class,FriendlyName,InstanceId | Out-String -Width 260
"== 2b. today's device / USB events (newest 150)"
$ev = @()
$ev += Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=$since} -ErrorAction SilentlyContinue | Where-Object { $_.ProviderName -match 'Kernel-PnP|USB|usbhub|UsbHub3|DriverFrameworks|Kernel-Power' }
$ev += Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Kernel-PnP/Configuration'; StartTime=$since} -ErrorAction SilentlyContinue
$ev | Sort-Object TimeCreated | Select-Object -Last 150 | ForEach-Object { '{0:HH:mm:ss}  {1}  id {2}  {3}' -f $_.TimeCreated, $_.ProviderName, $_.Id, ((($_.Message -split "`n") | Select-Object -First 3) -join ' / ') }
"== 2c. camera frame server service"
Get-Service FrameServer, FrameServerMonitor -ErrorAction SilentlyContinue | Format-Table -AutoSize Status,Name,StartType | Out-String -Width 200
'''


def powershell():
    flags = 0x08000000  # CREATE_NO_WINDOW
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', PS],
                       capture_output=True, timeout=90, creationflags=flags)
    out = r.stdout.decode('utf-8', 'replace')
    err = r.stderr.decode('utf-8', 'replace').strip()
    for ln in out.splitlines():
        if ln.strip():
            W(ln.rstrip())
    if err:
        W('   powershell stderr:', err[:800])


def git_log():
    W('== 3. git log (Tools/vision, Plugins/JellyGymBridge, Config)')
    for git in ('git', r'C:/Program Files/Git/cmd/git.exe'):
        try:
            r = subprocess.run([git, 'log', '-12', '--date=format:%m-%d %H:%M', '--format=%h %ad %s', '--',
                                'Tools/vision', 'Plugins/JellyGymBridge', 'Config'],
                               cwd=PROJ, capture_output=True, timeout=30, creationflags=0x08000000)
            if r.returncode == 0:
                for ln in r.stdout.decode('utf-8', 'replace').splitlines():
                    W('  ', ln)
                return
        except Exception:
            continue
    W('   (git not found)')


for step in (webcam_record, powershell, git_log):
    try:
        step()
    except Exception:
        W('ERR in', step.__name__, traceback.format_exc().replace('\n', ' / '))
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines) + '\n')
unreal.log('CLAUDE| CAMINFO wrote ' + OUT + ' (' + str(len(lines)) + ' lines)')
