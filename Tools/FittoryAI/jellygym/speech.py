"""Optional offline coaching speech. Windows SAPI / macOS say; no cloud API.

Playback runs in a child process, never in the camera inference loop. There is
no speech backlog: completion interrupts, routine cues are dropped while busy.
"""
import argparse
import base64
import json
import os
import platform
import re
import subprocess
import time


WINDOWS_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
try {
    Add-Type -AssemblyName System.Speech
    $s = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $p = [Console]::In.ReadToEnd() | ConvertFrom-Json
    $voices = @($s.GetInstalledVoices() | Where-Object {
        $_.Enabled -and $_.VoiceInfo.Culture.Name -eq 'ko-KR'
    } | ForEach-Object { $_.VoiceInfo.Name })
    if ($voices.Count -eq 0) { throw 'No Korean SAPI voice. Install Korean text-to-speech and retry. Narrator natural voices may not be SAPI voices.' }
    $voice = $voices[0]
    if ($p.voice) {
        if ($voices -notcontains $p.voice) { throw 'Requested Korean SAPI voice is not installed.' }
        $voice = $p.voice
    }
    $s.SelectVoice($voice)
    if ($p.mode -eq 'probe') {
        [Console]::WriteLine((@{voice=$voice; voices=$voices; backend='windows-sapi'} | ConvertTo-Json -Compress))
    } else {
        $s.SetOutputToDefaultAudioDevice()
        $s.Speak([string]$p.text)
    }
    $s.Dispose()
} catch {
    [Console]::Error.WriteLine($_.Exception.Message)
    exit 1
}
"""


def windows_command():
    executable = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                              "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    encoded = base64.b64encode(WINDOWS_SCRIPT.encode("utf-16le")).decode("ascii")
    return [executable, "-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded]


def child_options():
    return dict(creationflags=subprocess.CREATE_NO_WINDOW) if os.name == "nt" else {}


def probe(voice=None):
    system = platform.system()
    if system == "Windows":
        result = subprocess.run(windows_command(), input=json.dumps(dict(mode="probe", voice=voice)).encode(),
                                capture_output=True, timeout=15, **child_options())
        if result.returncode:
            raise RuntimeError(result.stderr.decode("utf-8", errors="replace").strip())
        return json.loads(result.stdout.decode("utf-8-sig"))
    if system == "Darwin":
        result = subprocess.run(["/usr/bin/say", "-v", "?"], capture_output=True, text=True, timeout=10, check=True)
        voices = [m.group(1).strip() for line in result.stdout.splitlines()
                  if (m := re.match(r"^(.*?)\s+ko_KR\s+#", line))]
        if not voices or (voice and voice not in voices):
            raise RuntimeError("설치된 한국어 음성을 찾지 못했습니다.")
        return dict(backend="macos-say", voices=voices, voice=voice or ("Yuna" if "Yuna" in voices else voices[0]))
    raise RuntimeError("기본 TTS는 Windows/macOS에서 지원합니다.")


class LocalSpeech:
    def __init__(self, voice=None):
        self.info = probe(voice)
        self.process = None
        self.started = 0.
        self.error = None
        self.last_text = ""

    def poll(self):
        if self.process is None:
            return False
        code = self.process.poll()
        if code is None:
            if time.monotonic()-self.started > 20:
                self.cancel()
                self.error = "음성 엔진 응답 시간 초과"
                return False
            return True
        _, error = self.process.communicate()
        self.process = None
        if code:
            self.error = error.decode("utf-8", errors="replace").strip() or f"음성 엔진 종료 코드 {code}"
            print("TTS 중단:", self.error, flush=True)
        return False

    def speak(self, text, interrupt=False):
        busy = self.poll()
        if self.error or (busy and not interrupt):
            return False
        if interrupt:
            self.cancel()
        if not isinstance(text, str) or not 1 <= len(text) <= 250:
            raise ValueError("Speech must contain 1..250 characters")
        if self.info["backend"] == "windows-sapi":
            command = windows_command()
            # Text is JSON data on stdin, never interpolated as PowerShell code.
            payload = json.dumps(dict(mode="speak", voice=self.info["voice"], text=text)).encode()
        else:
            command = ["/usr/bin/say", "-v", self.info["voice"]]
            payload = text.encode("utf-8")
        try:
            self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                            stderr=subprocess.PIPE, **child_options())
            self.started = time.monotonic()
            self.process.stdin.write(payload)
            self.process.stdin.close()
            self.process.stdin = None
            self.last_text = text
            return True
        except OSError as exc:
            self.error = str(exc)
            self.cancel()
            print("TTS 중단:", self.error, flush=True)
            return False

    def cancel(self):
        if self.process:
            if self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=.2)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=.2)
            self.process.communicate()
            self.process = None

    def close(self):
        self.cancel()


class CoachingPolicy:
    """Select one truthful cue per snapshot, consuming events exactly once."""
    def __init__(self):
        self.mission = None
        self.stage = None
        self.last_sequence = 0
        self.last_spoken = -float("inf")
        self.by_code = {}
        self.last_phase = None
        self.completed = False

    def update(self, state):
        now = float(state["timestamp_s"])
        new = state["mission_id"] != self.mission
        if new:
            self.mission = state["mission_id"]
            self.last_sequence = 0
            self.last_spoken = now-30
            self.by_code.clear()
            self.completed = False
        stage, previous_stage = state["stage"], self.stage
        self.stage = stage
        phase, previous_phase = state.get("phase"), self.last_phase
        self.last_phase = phase
        recent = []
        for event in state.get("events", []):
            if event.get("mission_id") == self.mission and event["sequence"] > self.last_sequence:
                self.last_sequence = event["sequence"]
                if 0 <= now-event["timestamp_s"] <= 3:
                    recent.append(event)
        # Pausing/leaving cancels speech and never generates exercise prompts.
        if stage == "paused":
            return dict(cancel=True) if new or previous_stage != stage else None
        if stage == "complete":
            if self.completed:
                return None
            self.completed = True
            return self.cue("complete", "해냈어! 목표를 모두 채웠어. 잠깐 편하게 서 있어 줘.", now, True)
        if stage != "active":
            return None
        exercise = "제자리 런지" if state.get("exercise") == "lunge" else "스쿼트"
        if new or previous_stage == "paused":
            return self.cue("start", f"{exercise} 차례야. 온몸이 보이게 서서 준비해 줘.", now, True)
        messages = {
            "retry_depth": "편한 범위에서 조금 더 앉았다가 다시 일어나 볼까?",
            "retry_tempo": "서두르지 말고 천천히 내려갔다 올라와 줘.",
            "tracking_interrupted": "몸이 잘 보이지 않아. 온몸이 화면에 들어오게 서 줘.",
            "wrong_exercise": f"지금은 {exercise} 차례야. 준비 자세부터 다시 해보자.",
            "retry_uncertain": "동작을 확실히 확인하지 못했어. 천천히 다시 해볼까?",
            "retry_form_reference": "이번 동작은 다시 확인해보자. 시범 자세를 참고해 줘.",
        }
        candidate = None
        for event in recent:
            code = event.get("feedback_code")
            if code in messages:
                candidate = (code, messages[code])
            elif code == "accepted":
                remaining = state["target_repetitions"]-event["accepted_repetitions"]
                text = "한 번 남았어! 천천히 마무리해 보자." if remaining == 1 else "좋아, 해냈어! 네 속도에 맞춰 계속해 보자."
                candidate = ("encourage", text)
        if phase == "tracking_lost" and previous_phase != phase:
            candidate = ("tracking_interrupted", messages["tracking_interrupted"])
        elif not candidate and phase == "ready" and previous_phase in ("calibrating", "tracking_lost"):
            candidate = ("ready", "준비됐어. 천천히 시작해 보자.")
        # No inference of tiredness, knee alignment or back angle from class scores.
        if not candidate and state.get("tracking_valid") and phase == "ready" and now-self.last_spoken >= 25:
            candidate = ("encourage", "천천히 해도 괜찮아. 준비되면 함께 해보자.")
        if candidate and now-self.last_spoken >= 3 and now-self.by_code.get(candidate[0], -float("inf")) >= 8:
            return self.cue(*candidate, now)
        return None

    def cue(self, code, text, now, interrupt=False):
        self.last_spoken = now
        self.by_code[code] = now
        return dict(code=code, text=text, interrupt=interrupt)


class SpeechCoach:
    def __init__(self, voice=None):
        self.policy = CoachingPolicy()
        self.output = None
        self.error = None
        try:
            self.output = LocalSpeech(voice)
            print("TTS:", self.output.info["backend"], self.output.info["voice"], flush=True)
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
            self.error = str(exc)
            print("TTS 사용 불가; 자막과 운동 판정은 계속합니다:", self.error, flush=True)

    def update(self, state):
        cue = self.policy.update(state)
        if self.output:
            self.output.poll()
            if cue:
                if cue.get("cancel"):
                    self.output.cancel()
                else:
                    self.output.speak(cue["text"], cue["interrupt"])
        return dict(enabled=bool(self.output and not self.output.error),
                    speaking=bool(self.output and self.output.process),
                    text=self.output.last_text if self.output else "",
                    error=self.error or (self.output.error if self.output else None))

    def close(self):
        if self.output:
            self.output.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="설치된 한국어 음성 확인, 소리 재생 없음")
    parser.add_argument("--voice", help="설치된 한국어 음성의 정확한 이름")
    parser.add_argument("--test", action="store_true", help="카메라 없이 한국어 시험 음성 재생")
    args = parser.parse_args()
    output = None
    try:
        print(json.dumps(probe(args.voice), ensure_ascii=False, indent=2))
        if args.test:
            output = LocalSpeech(args.voice)
            output.speak("안녕! 함께 운동해 보자. 천천히 해도 괜찮아.")
            while output.poll():
                time.sleep(.05)
            if output.error:
                raise RuntimeError(output.error)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print("TTS 확인 실패:", exc)
        return 1
    finally:
        if output:
            output.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
