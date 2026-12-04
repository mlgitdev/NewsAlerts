"""Cross-platform power / keep-awake manager (prevent sleep, screen lock, monitors off)."""
from __future__ import annotations

import atexit
import ctypes
import logging
import shutil
import subprocess
import sys
import threading
import weakref

log = logging.getLogger(__name__)

# Windows SetThreadExecutionState flags
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002

# Windows SendInput constants for harmless zero-delta idle timer reset
INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001

HEARTBEAT_SEC = 50.0

_ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32


class _MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_int32),
        ("dy", ctypes.c_int32),
        ("mouseData", ctypes.c_uint32),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", _ULONG_PTR),
    ]


class _KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_uint16),
        ("wScan", ctypes.c_uint16),
        ("dwFlags", ctypes.c_uint32),
        ("time", ctypes.c_uint32),
        ("dwExtraInfo", _ULONG_PTR),
    ]


class _HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_uint32),
        ("wParamL", ctypes.c_uint16),
        ("wParamH", ctypes.c_uint16),
    ]


class _INPUTUNION(ctypes.Union):
    _fields_ = [
        ("mi", _MOUSEINPUT),
        ("ki", _KEYBDINPUT),
        ("hi", _HARDWAREINPUT),
    ]


class _WIN32_INPUT(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint32),
        ("union", _INPUTUNION),
    ]


def _build_win32_mouse_input() -> _WIN32_INPUT:
    """Return a Win32 INPUT struct for a zero-delta MOUSEEVENTF_MOVE idle reset."""
    inp = _WIN32_INPUT()
    inp.type = INPUT_MOUSE
    inp.union.mi = _MOUSEINPUT(0, 0, 0, MOUSEEVENTF_MOVE, 0, 0)
    return inp


def compute_win32_flags(prevent_lock: bool, prevent_sleep: bool, prevent_display_off: bool) -> int:
    """Compute SetThreadExecutionState bitmask from user power flags."""
    flags = ES_CONTINUOUS
    if prevent_sleep or prevent_lock:
        flags |= ES_SYSTEM_REQUIRED
    if prevent_display_off or prevent_lock:
        flags |= ES_DISPLAY_REQUIRED
    return flags


def _release_weak(ref) -> None:
    mgr = ref()
    if mgr is not None:
        mgr.release()


class PowerManager:
    """Manages OS keep-awake assertions on a dedicated thread so per-thread Win32 state persists."""

    def __init__(self, platform_name: str | None = None, heartbeat_sec: float = HEARTBEAT_SEC) -> None:
        self._platform = platform_name or sys.platform
        self._heartbeat_sec = max(1.0, float(heartbeat_sec))
        self._lock = threading.Lock()
        self._proc_lock = threading.Lock()
        self._state = {
            "prevent_lock": False,
            "prevent_sleep": False,
            "prevent_display_off": False,
        }
        self._wake = threading.Event()
        self._stop = False
        self._thread: threading.Thread | None = None
        self._proc: subprocess.Popen | None = None
        self._proc_cmd: list[str] | None = None
        atexit.register(_release_weak, weakref.ref(self))

    def state(self) -> dict[str, bool]:
        with self._lock:
            return dict(self._state)

    def apply(
        self,
        prevent_lock: bool = False,
        prevent_sleep: bool = False,
        prevent_display_off: bool = False,
    ) -> dict[str, bool]:
        new_state = {
            "prevent_lock": bool(prevent_lock),
            "prevent_sleep": bool(prevent_sleep),
            "prevent_display_off": bool(prevent_display_off),
        }
        any_on = any(new_state.values())
        with self._lock:
            self._state = new_state
            self._stop = False
            if any_on and (self._thread is None or not self._thread.is_alive()):
                self._thread = threading.Thread(
                    target=self._run_loop,
                    daemon=True,
                    name="PowerKeepAwake",
                )
                self._thread.start()
            self._wake.set()
        return dict(new_state)

    def apply_config(self, cfg: dict | None) -> dict[str, bool]:
        p = (cfg or {}).get("power") if isinstance(cfg, dict) else None
        if not isinstance(p, dict):
            p = {}
        return self.apply(
            prevent_lock=bool(p.get("prevent_lock", False)),
            prevent_sleep=bool(p.get("prevent_sleep", False)),
            prevent_display_off=bool(p.get("prevent_display_off", False)),
        )

    def release(self) -> None:
        with self._lock:
            self._state = {
                "prevent_lock": False,
                "prevent_sleep": False,
                "prevent_display_off": False,
            }
            self._stop = True
            self._wake.set()
            th = self._thread
        if th is not None and th.is_alive() and th is not threading.current_thread():
            th.join(timeout=2.0)
        self._terminate_proc()

    # ------------------------------------------------------------- worker loop
    def _run_loop(self) -> None:
        me = threading.current_thread()
        try:
            while True:
                self._wake.clear()
                with self._lock:
                    st = dict(self._state)
                    stopping = self._stop

                if stopping or not any(st.values()):
                    self._apply_platform_state(False, False, False)
                    with self._lock:
                        if self._stop or not any(self._state.values()):
                            if self._thread is me:
                                self._thread = None
                            break
                    continue

                self._apply_platform_state(
                    st["prevent_lock"],
                    st["prevent_sleep"],
                    st["prevent_display_off"],
                )
                if st["prevent_lock"]:
                    self._pulse_lock_prevention()
                elif st["prevent_display_off"] and self._platform.startswith("linux"):
                    self._reset_linux_screensaver()

                self._wake.wait(timeout=self._heartbeat_sec)
        except Exception as e:
            log.warning("PowerManager loop error: %s", e)
        finally:
            should_clear = False
            with self._lock:
                if self._thread is me:
                    self._thread = None
                if self._stop or not any(self._state.values()):
                    should_clear = True
            if self._platform == "win32":
                # Always clear this exiting thread's Win32 execution state
                self._set_win32_execution_state(ES_CONTINUOUS)
            elif should_clear:
                self._terminate_proc()

    # ------------------------------------------------------ platform backends
    def _apply_platform_state(
        self,
        prevent_lock: bool,
        prevent_sleep: bool,
        prevent_display_off: bool,
    ) -> None:
        if self._platform == "win32":
            flags = compute_win32_flags(prevent_lock, prevent_sleep, prevent_display_off)
            self._set_win32_execution_state(flags)
        elif self._platform == "darwin":
            self._sync_macos_caffeinate(prevent_lock, prevent_sleep, prevent_display_off)
        else:
            self._sync_linux_inhibit(prevent_lock, prevent_sleep, prevent_display_off)

    def _set_win32_execution_state(self, flags: int) -> bool:
        try:
            res = ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint32(flags))
            return bool(res)
        except Exception as e:
            log.warning("SetThreadExecutionState failed: %s", e)
            return False

    def _pulse_lock_prevention(self) -> None:
        if self._platform == "win32":
            self._send_win32_idle_reset()
        elif self._platform == "darwin":
            exe = shutil.which("caffeinate")
            if exe:
                try:
                    subprocess.run(
                        [exe, "-u", "-t", "1"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=5,
                        check=False,
                    )
                except Exception as e:
                    log.debug("macOS caffeinate -u pulse failed: %s", e)
        else:
            self._reset_linux_screensaver()

    def _send_win32_idle_reset(self) -> bool:
        try:
            inp = _build_win32_mouse_input()
            sent = ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))
            return sent == 1
        except Exception as e:
            log.debug("Win32 idle reset SendInput failed: %s", e)
            return False

    def _sync_macos_caffeinate(
        self,
        prevent_lock: bool,
        prevent_sleep: bool,
        prevent_display_off: bool,
    ) -> None:
        if not (prevent_lock or prevent_sleep or prevent_display_off):
            self._terminate_proc()
            return
        exe = shutil.which("caffeinate")
        if not exe:
            return
        cmd = [exe]
        if prevent_sleep or prevent_lock:
            cmd.append("-i")
        if prevent_display_off or prevent_lock:
            cmd.append("-d")
        self._ensure_proc(cmd)

    def _sync_linux_inhibit(
        self,
        prevent_lock: bool,
        prevent_sleep: bool,
        prevent_display_off: bool,
    ) -> None:
        if not (prevent_lock or prevent_sleep or prevent_display_off):
            self._terminate_proc()
            return
        exe = shutil.which("systemd-inhibit")
        if not exe:
            return
        whats = []
        if prevent_sleep or prevent_lock:
            whats.append("sleep")
        if prevent_display_off or prevent_lock:
            whats.append("idle")
        cmd = [
            exe,
            f"--what={':'.join(whats)}",
            "--who=NewsAlerts",
            "--why=Active trading terminal keep-awake",
            "--mode=block",
            "sleep",
            "infinity",
        ]
        self._ensure_proc(cmd)

    def _reset_linux_screensaver(self) -> None:
        exe = shutil.which("xdg-screensaver")
        if not exe:
            return
        try:
            subprocess.run(
                [exe, "reset"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=5,
                check=False,
            )
        except Exception as e:
            log.debug("xdg-screensaver reset failed: %s", e)

    def _ensure_proc(self, cmd: list[str]) -> None:
        with self._proc_lock:
            if self._proc is not None and self._proc.poll() is None and self._proc_cmd == cmd:
                return
            self._terminate_proc_locked()
            try:
                self._proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                self._proc_cmd = list(cmd)
            except Exception as e:
                log.warning("Failed to start keep-awake helper %s: %s", cmd[0], e)
                self._proc = None
                self._proc_cmd = None

    def _terminate_proc(self) -> None:
        with self._proc_lock:
            self._terminate_proc_locked()

    def _terminate_proc_locked(self) -> None:
        proc = self._proc
        self._proc = None
        self._proc_cmd = None
        if proc is not None and proc.poll() is None:
            try:
                proc.terminate()
                proc.wait(timeout=1.5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
