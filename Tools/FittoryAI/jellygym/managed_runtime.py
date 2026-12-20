"""Unreal-owned process lifecycle. No camera/model imports until ownership is acquired."""
import argparse
from contextlib import contextmanager, redirect_stderr, redirect_stdout
import ctypes
import json
import os
from pathlib import Path
import signal
import tempfile
import threading
import time
import traceback


def parent_alive(pid):
    if os.name == "nt":
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.WaitForSingleObject.restype = wintypes.DWORD
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if not handle:
            return False
        try:
            return kernel.WaitForSingleObject(handle, 0) == 0x102  # WAIT_TIMEOUT
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def write_status(control, state, message=""):
    temporary = control / "status.tmp"
    temporary.write_text(json.dumps(dict(state=state, message=message, pid=os.getpid()),
                                    ensure_ascii=False), encoding="utf-8")
    os.replace(temporary, control / "status.json")


@contextmanager
def runtime_lock(port, stop, timeout=10.):
    """OS-released lock survives crashes without a stale PID/lock-file problem."""
    path = Path(tempfile.gettempdir()) / f"fittory-ai-{port}.lock"
    with path.open("a+b") as stream:
        stream.seek(0, 2)
        if stream.tell() == 0:
            stream.write(b"0")
            stream.flush()
        deadline = time.monotonic() + timeout
        while True:
            if stop.is_set():
                raise InterruptedError("Startup cancelled")
            try:
                stream.seek(0)
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise RuntimeError("Another Fittory AI is running. Stop the other Play session first.")
                stop.wait(.1)
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == "nt":
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def exercise_runner(arguments, stop, ready):
    from .exercise_runtime import parse_args, run
    args = parse_args(arguments)
    if args.check or args.replay:
        raise ValueError("Managed runtime cannot use --check or --replay")
    # Game-owned recognition never renders or sends camera images, even when
    # an older local configuration still includes --stream-preview.
    args.headless = args.wait_scene = True
    args.stream_preview = False
    run(args, stop_event=stop, on_ready=ready)


def serve(control, parent_pid, arguments, runner=exercise_runner, shutdown_grace=5.):
    control = Path(control)
    control.mkdir(parents=True, exist_ok=True)
    stop, finished = threading.Event(), threading.Event()
    port_parser = argparse.ArgumentParser(add_help=False)
    port_parser.add_argument("--ws-port", type=int, default=8768)
    port = port_parser.parse_known_args(arguments)[0].ws_port
    if port != 8768:
        raise ValueError("Managed runtime uses port 8768 to match FittoryMissionZone")

    def watch():
        while not finished.wait(.2):
            if (control / "stop").exists() or not parent_alive(parent_pid):
                stop.set()
            if stop.is_set():
                # Native camera/model startup may block before the runtime can
                # observe cancellation. Exit only THIS owned process after grace.
                if not finished.wait(shutdown_grace):
                    os._exit(0)
                return

    previous = {}
    for sig in (signal.SIGINT, signal.SIGTERM):
        previous[sig] = signal.signal(sig, lambda *_: stop.set())
    watcher = threading.Thread(target=watch, name="fittory-owner", daemon=True)
    watcher.start()
    try:
        write_status(control, "starting", "Loading AI and opening camera")
        if (control / "stop").exists() or not parent_alive(parent_pid):
            stop.set()
        with runtime_lock(port, stop):
            if not stop.is_set():
                runner(arguments, stop, lambda: write_status(control, "ready"))
        write_status(control, "stopped")
        return 0
    except (Exception, SystemExit) as exc:
        if stop.is_set():
            write_status(control, "stopped")
            return 0
        traceback.print_exc()
        write_status(control, "error", str(exc) or type(exc).__name__)
        return 1
    finally:
        finished.set()
        watcher.join(timeout=1)
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--control-dir", type=Path, required=True)
    parser.add_argument("--parent-pid", type=int, required=True)
    args = parser.parse_args()
    if args.parent_pid <= 0:
        parser.error("--parent-pid must be positive")
    args.control_dir.mkdir(parents=True, exist_ok=True)
    # Both Python exceptions and native-library diagnostics go to the same log.
    with (args.control_dir / "runtime.log").open("a", encoding="utf-8", buffering=1) as log:
        os.dup2(log.fileno(), 1)
        os.dup2(log.fileno(), 2)
        with redirect_stdout(log), redirect_stderr(log):
            try:
                config = Path("unreal_runtime.json")
                arguments = json.loads(config.read_text(encoding="utf-8"))["arguments"] if config.exists() else []
                if not isinstance(arguments, list) or not all(isinstance(arg, str) for arg in arguments):
                    raise ValueError("unreal_runtime.json arguments must be a list of strings")
                return serve(args.control_dir, args.parent_pid, arguments)
            except (Exception, SystemExit) as exc:
                traceback.print_exc()
                write_status(args.control_dir, "error", str(exc))
                return 1


if __name__ == "__main__":
    raise SystemExit(main())
