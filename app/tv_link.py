"""Pure-Python MCP-ready TradingView Desktop 9-Color Workspace Linking service.

Zero webview/bottle dependencies. Enumerates live TradingView Desktop windows and
dispatches symbol changes to color-bound workspace targets so TradingView's native
Tab Linking propagates the symbol across all linked charts, windows, and broker panels.
"""
from __future__ import annotations

import ctypes
import logging
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

log = logging.getLogger(__name__)

# Exact 9 TradingView Desktop Tab Linking colors (left-to-right order in TV menu)
TV_LINK_COLORS: tuple[dict[str, str], ...] = (
    {"id": "red", "name": "Red", "hex": "#F23645"},
    {"id": "green", "name": "Green", "hex": "#4CAF50"},
    {"id": "blue", "name": "Blue", "hex": "#2962FF"},
    {"id": "yellow", "name": "Yellow", "hex": "#F2C94C"},
    {"id": "orange", "name": "Orange", "hex": "#FF9800"},
    {"id": "cyan", "name": "Cyan", "hex": "#00BCD4"},
    {"id": "purple", "name": "Purple", "hex": "#9C27B0"},
    {"id": "pink", "name": "Pink", "hex": "#F48FB1"},
    {"id": "violet", "name": "Violet", "hex": "#651FFF"},
)
TV_LINK_COLOR_IDS: tuple[str, ...] = tuple(c["id"] for c in TV_LINK_COLORS)
TV_LINK_COLOR_MAP: dict[str, dict[str, str]] = {c["id"]: dict(c) for c in TV_LINK_COLORS}

_SYMBOL_RE = re.compile(r"^[A-Z0-9][A-Z0-9.\-]{0,15}(?::[A-Z0-9][A-Z0-9.\-]{0,15})?$")
_ULONG_PTR = ctypes.c_uint64 if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_uint32
_MAX_HWND = 0xFFFFFFFFFFFFFFFF

# Win32 constants (all fixed-width integer fields for cross-OS ABI safety)
_INPUT_KEYBOARD = 1
_KEYEVENTF_KEYUP = 0x0002
_KEYEVENTF_UNICODE = 0x0004
_VK_RETURN = 0x0D
_VK_CONTROL = 0x11
_VK_ESCAPE = 0x1B
_SW_RESTORE = 9
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_MONITOR_DEFAULTTONEAREST = 2


class _RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_int32),
        ("top", ctypes.c_int32),
        ("right", ctypes.c_int32),
        ("bottom", ctypes.c_int32),
    ]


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


def _safe_int(raw: object, default: int, lo: int, hi: int) -> int:
    """Parse finite integer safely (rejects bool/NaN/Infinity and clamps to [lo, hi])."""
    if isinstance(raw, bool) or raw is None or raw == "":
        return default
    try:
        if isinstance(raw, int):
            val = raw
        else:
            f = float(raw)
            if not math.isfinite(f):
                return default
            val = int(round(f))
    except (TypeError, ValueError, OverflowError):
        return default
    return max(lo, min(hi, val))


def normalize_color(color: str | None, default: str = "orange") -> str:
    c = str(color or "").strip().lower()
    return c if c in TV_LINK_COLOR_MAP else default


def sanitize_symbol(raw: str | None, include_exchange: bool = False) -> str:
    """Validate and normalize a ticker symbol before OS keystroke dispatch."""
    txt = str(raw or "").strip().upper()
    if not txt or len(txt) > 24:
        return ""
    if not _SYMBOL_RE.fullmatch(txt):
        return ""
    if not include_exchange and ":" in txt:
        txt = txt.split(":", 1)[1].strip()
    if not txt or not _SYMBOL_RE.fullmatch(txt):
        return ""
    return txt


def parse_tv_window_title(title: str | None) -> dict[str, str]:
    """Extract leading ticker symbol and trailing TradingView layout name from window title."""
    t = str(title or "").strip()
    if not t:
        return {"symbol": "", "layout": ""}
    layout = ""
    left = t
    if " / " in t:
        left, layout = t.rsplit(" / ", 1)
        layout = layout.strip()
    elif "/" in t:
        parts = t.rsplit("/", 1)
        if len(parts) == 2 and parts[1].strip():
            left, layout = parts[0], parts[1].strip()
    first_tok = left.strip().split(" ", 1)[0].strip().upper()
    sym = first_tok if _SYMBOL_RE.fullmatch(first_tok) else ""
    return {"symbol": sym, "layout": layout}


def sanitize_slot(raw: object) -> dict | None:
    """Whitelist and clamp a single color slot binding from config/API input."""
    if not isinstance(raw, dict):
        return None
    layout = str(raw.get("layout") or "").strip()[:120]
    title_hint = str(raw.get("title_hint") or "").strip()[:160]
    hwnd = _safe_int(raw.get("hwnd"), 0, 0, _MAX_HWND)
    monitor = _safe_int(raw.get("monitor"), 1, 1, 16)
    tab = _safe_int(raw.get("tab"), 0, 0, 9)
    if not (hwnd or layout or title_hint):
        return None
    return {
        "hwnd": hwnd,
        "layout": layout,
        "title_hint": title_hint,
        "monitor": monitor,
        "tab": tab,
    }


def match_target_window(
    slot: dict | None,
    windows: list[dict],
    prefer_hwnd: bool = True,
) -> dict | None:
    """Resolve a bound color slot to one live TradingView Desktop window safely.

    Priority (Windows / Linux X11 with stable window handles, `prefer_hwnd=True`):
    1. Exact live HWND / X11 window ID match (survives active-tab title changes).
    2. Exact case-insensitive layout name match (survives restarts).
    3. Layout prefix match (handles truncated tab titles like '1Min-4-Stocha...').
    4. Exact title_hint match.
    5. Unique monitor fallback (only if exactly one TradingView window lives on that monitor).

    On macOS (`prefer_hwnd=False`), System Events window indices reorder on AXRaise, so
    layout / title_hint matching runs ahead of window index fallback.
    """
    if not isinstance(slot, dict) or not windows:
        return None

    saved_hwnd = _safe_int(slot.get("hwnd"), 0, 0, _MAX_HWND)
    if prefer_hwnd and saved_hwnd > 0:
        for w in windows:
            if _safe_int(w.get("hwnd"), 0, 0, _MAX_HWND) == saved_hwnd:
                return w

    saved_layout = str(slot.get("layout") or "").strip().lower()
    if saved_layout:
        exact = [w for w in windows if str(w.get("layout") or "").strip().lower() == saved_layout]
        if len(exact) == 1:
            return exact[0]
        if len(exact) > 1:
            mon = _safe_int(slot.get("monitor"), 0, 0, 16)
            same_mon = [w for w in exact if _safe_int(w.get("monitor"), 0, 0, 16) == mon]
            return same_mon[0] if same_mon else exact[0]

        pref = [
            w for w in windows
            if str(w.get("layout") or "").strip().lower().startswith(saved_layout)
            or (
                str(w.get("layout") or "").strip()
                and saved_layout.startswith(str(w.get("layout") or "").strip().lower())
            )
        ]
        if len(pref) == 1:
            return pref[0]

    saved_title = str(slot.get("title_hint") or "").strip().lower()
    if saved_title:
        t_matches = [w for w in windows if str(w.get("title") or "").strip().lower() == saved_title]
        if len(t_matches) == 1:
            return t_matches[0]

    if not prefer_hwnd and saved_hwnd > 0 and len(windows) == 1:
        return windows[0]

    saved_mon = _safe_int(slot.get("monitor"), 0, 0, 16)
    if saved_mon > 0:
        mon_matches = [w for w in windows if _safe_int(w.get("monitor"), 0, 0, 16) == saved_mon]
        if len(mon_matches) == 1:
            return mon_matches[0]

    return None


class TVLinkService:
    """Cross-platform TradingView Desktop 9-Color Workspace Linker (MCP-ready)."""

    def __init__(self, platform_name: str | None = None) -> None:
        self._platform = platform_name or sys.platform
        self._dispatch_lock = threading.Lock()
        self._win32_lock = threading.Lock()
        self._user32 = None
        self._kernel32 = None

    def _unsupported_reason(self) -> str:
        if self._platform == "win32":
            return ""
        if self._platform == "darwin":
            return "" if shutil.which("osascript") else "TradingView window linking requires macOS osascript."
        # Linux: X11 only (wmctrl + xdotool require DISPLAY and cannot drive native Wayland)
        session_type = str(os.environ.get("XDG_SESSION_TYPE", "")).strip().lower()
        if session_type == "wayland":
            return "TradingView window linking on Linux requires an X11 session (Wayland blocks external window activation and keystroke injection)."
        if not os.environ.get("DISPLAY"):
            return "TradingView window linking on Linux requires an active X11 DISPLAY session."
        if not (shutil.which("xdotool") and shutil.which("wmctrl")):
            return "Install wmctrl and xdotool (X11) to enable TradingView window linking on Linux."
        return ""

    def is_supported(self) -> bool:
        return not self._unsupported_reason()

    def list_windows(self) -> dict:
        """Enumerate currently open TradingView Desktop top-level windows."""
        reason = self._unsupported_reason()
        if reason:
            return {
                "ok": False,
                "supported": False,
                "platform": self._platform,
                "windows": [],
                "error": reason,
            }
        try:
            wins = self._enumerate_windows()
            return {
                "ok": True,
                "supported": True,
                "platform": self._platform,
                "windows": wins,
            }
        except (subprocess.TimeoutExpired, OSError, RuntimeError) as e:
            log.warning("TVLinkService.list_windows failed: %s", e)
            return {
                "ok": False,
                "supported": True,
                "platform": self._platform,
                "windows": [],
                "error": str(e),
            }
        except Exception as e:
            log.warning("TVLinkService.list_windows failed: %s", e)
            return {
                "ok": False,
                "supported": True,
                "platform": self._platform,
                "windows": [],
                "error": str(e),
            }

    def status(self, cfg: dict | None) -> dict:
        """Return full 9-color palette metadata and current slot bindings."""
        tl = (cfg or {}).get("tv_link") if isinstance(cfg, dict) else {}
        if not isinstance(tl, dict):
            tl = {}
        active = normalize_color(tl.get("active_color"), "orange")
        slots = tl.get("slots") if isinstance(tl.get("slots"), dict) else {}
        colors_out = []
        for c in TV_LINK_COLORS:
            cid = c["id"]
            slot = sanitize_slot(slots.get(cid))
            colors_out.append({
                "id": cid,
                "name": c["name"],
                "hex": c["hex"],
                "active": cid == active,
                "bound": slot is not None,
                "slot": slot,
            })
        return {
            "ok": True,
            "supported": self.is_supported(),
            "platform": self._platform,
            "enabled": bool(tl.get("enabled", True)),
            "active_color": active,
            "return_focus": bool(tl.get("return_focus", True)),
            "include_exchange": bool(tl.get("include_exchange", False)),
            "colors": colors_out,
        }

    def push_symbol(self, symbol: str, color: str | None, cfg: dict | None) -> dict:
        """Push a ticker symbol into the TradingView Desktop window bound to `color`."""
        tl = (cfg or {}).get("tv_link") if isinstance(cfg, dict) else {}
        if not isinstance(tl, dict):
            tl = {}
        target_color = normalize_color(color or tl.get("active_color"), "orange")
        include_exchange = bool(tl.get("include_exchange", False))
        return_focus = bool(tl.get("return_focus", True))

        clean_sym = sanitize_symbol(symbol, include_exchange=include_exchange)
        if not clean_sym:
            return {
                "ok": False,
                "code": "invalid_symbol",
                "color": target_color,
                "error": "Invalid ticker symbol.",
            }

        slots = tl.get("slots") if isinstance(tl.get("slots"), dict) else {}
        slot = sanitize_slot(slots.get(target_color))
        color_meta = TV_LINK_COLOR_MAP[target_color]
        if not slot:
            return {
                "ok": False,
                "code": "not_bound",
                "color": target_color,
                "color_name": color_meta["name"],
                "error": f"{color_meta['name']} workspace is not bound to a TradingView window yet. Click the workspace pill in the topbar or right-click the color dot to bind it.",
            }

        reason = self._unsupported_reason()
        if reason:
            return {
                "ok": False,
                "code": "unsupported_platform",
                "color": target_color,
                "error": reason,
            }

        with self._dispatch_lock:
            try:
                windows = self._enumerate_windows()
            except (subprocess.TimeoutExpired, OSError, RuntimeError) as e:
                return {
                    "ok": False,
                    "code": "enumerate_failed",
                    "color": target_color,
                    "color_name": color_meta["name"],
                    "error": str(e),
                }

            target_win = match_target_window(
                slot,
                windows,
                prefer_hwnd=(self._platform != "darwin"),
            )
            if not target_win:
                hint = slot.get("layout") or slot.get("title_hint") or f"Monitor {slot.get('monitor', 1)}"
                return {
                    "ok": False,
                    "code": "window_not_found",
                    "color": target_color,
                    "color_name": color_meta["name"],
                    "error": f"Could not find bound {color_meta['name']} TradingView window ({hint}). Make sure TradingView Desktop is open or re-bind the color.",
                }

            tab = _safe_int(slot.get("tab"), 0, 0, 9)
            try:
                res = self._dispatch_to_window(target_win, clean_sym, tab, return_focus)
            except (subprocess.TimeoutExpired, OSError) as e:
                return {
                    "ok": False,
                    "code": "dispatch_failed",
                    "color": target_color,
                    "color_name": color_meta["name"],
                    "error": f"TradingView dispatch timed out or failed: {e}",
                }

            if not res.get("ok"):
                return {
                    "ok": False,
                    "code": res.get("code", "dispatch_failed"),
                    "color": target_color,
                    "color_name": color_meta["name"],
                    "error": res.get("error", "Failed to send symbol to TradingView Desktop."),
                }

            return {
                "ok": True,
                "symbol": clean_sym,
                "color": target_color,
                "color_name": color_meta["name"],
                "color_hex": color_meta["hex"],
                "tab": tab,
                "window": {
                    "hwnd": target_win.get("hwnd", 0),
                    "title": target_win.get("title", ""),
                    "layout": target_win.get("layout", ""),
                    "monitor": target_win.get("monitor", 1),
                },
            }

    # --------------------------------------------------------- OS backends
    def _enumerate_windows(self) -> list[dict]:
        if self._platform == "win32":
            return self._list_windows_win32()
        if self._platform == "darwin":
            return self._list_windows_darwin()
        return self._list_windows_linux()

    def _dispatch_to_window(self, win: dict, symbol: str, tab: int, return_focus: bool) -> dict:
        if self._platform == "win32":
            return self._dispatch_win32(win, symbol, tab, return_focus)
        if self._platform == "darwin":
            return self._dispatch_darwin(win, symbol, tab, return_focus)
        return self._dispatch_linux(win, symbol, tab, return_focus)

    # --------------------------------------------------------- Windows Win32
    def _win32_libs(self):
        """Return private WinDLL instances so argtypes NEVER collide with shared global Win32 singletons (e.g. app/power.py)."""
        with self._win32_lock:
            if self._user32 is None or self._kernel32 is None:
                u32 = ctypes.WinDLL("user32", use_last_error=True)
                k32 = ctypes.WinDLL("kernel32", use_last_error=True)

                u32.IsWindow.argtypes = [ctypes.c_void_p]
                u32.IsWindow.restype = ctypes.c_int32
                u32.IsWindowVisible.argtypes = [ctypes.c_void_p]
                u32.IsWindowVisible.restype = ctypes.c_int32
                u32.IsIconic.argtypes = [ctypes.c_void_p]
                u32.IsIconic.restype = ctypes.c_int32
                u32.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
                u32.GetWindowTextLengthW.restype = ctypes.c_int32
                u32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int32]
                u32.GetWindowTextW.restype = ctypes.c_int32
                u32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(_RECT)]
                u32.GetWindowRect.restype = ctypes.c_int32
                u32.MonitorFromWindow.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
                u32.MonitorFromWindow.restype = ctypes.c_void_p
                u32.GetForegroundWindow.argtypes = []
                u32.GetForegroundWindow.restype = ctypes.c_void_p
                u32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
                u32.SetForegroundWindow.restype = ctypes.c_int32
                u32.BringWindowToTop.argtypes = [ctypes.c_void_p]
                u32.BringWindowToTop.restype = ctypes.c_int32
                u32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int32]
                u32.ShowWindow.restype = ctypes.c_int32
                u32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32)]
                u32.GetWindowThreadProcessId.restype = ctypes.c_uint32
                u32.AttachThreadInput.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int32]
                u32.AttachThreadInput.restype = ctypes.c_int32
                u32.GetKeyboardLayout.argtypes = [ctypes.c_uint32]
                u32.GetKeyboardLayout.restype = ctypes.c_void_p
                u32.SendInput.argtypes = [ctypes.c_uint32, ctypes.POINTER(_WIN32_INPUT), ctypes.c_int32]
                u32.SendInput.restype = ctypes.c_uint32

                k32.GetCurrentThreadId.argtypes = []
                k32.GetCurrentThreadId.restype = ctypes.c_uint32
                k32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int32, ctypes.c_uint32]
                k32.OpenProcess.restype = ctypes.c_void_p
                k32.QueryFullProcessImageNameW.argtypes = [
                    ctypes.c_void_p, ctypes.c_uint32, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32)
                ]
                k32.QueryFullProcessImageNameW.restype = ctypes.c_int32
                k32.CloseHandle.argtypes = [ctypes.c_void_p]
                k32.CloseHandle.restype = ctypes.c_int32

                self._user32 = u32
                self._kernel32 = k32
            return self._user32, self._kernel32

    def _win32_process_exe_name(self, hwnd: int) -> str:
        user32, kernel32 = self._win32_libs()
        pid = ctypes.c_uint32(0)
        user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(pid))
        if not pid.value:
            return ""
        hproc = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, 0, pid.value)
        if not hproc:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(1024)
            size = ctypes.c_uint32(1024)
            ok = kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(size))
            if not ok or not buf.value:
                return ""
            return Path(buf.value).name.lower()
        finally:
            kernel32.CloseHandle(hproc)

    def _win32_monitor_map(self) -> dict[int, int]:
        user32, _ = self._win32_libs()
        monitors: list[tuple[int, int, int]] = []
        cb_type = ctypes.WINFUNCTYPE(
            ctypes.c_int32,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.POINTER(_RECT),
            _ULONG_PTR,
        )

        def _cb(hmon, _hdc, rect_ptr, _lparam):
            r = rect_ptr.contents
            monitors.append((int(r.left), int(r.top), int(hmon or 0)))
            return 1

        enum_monitors = user32.EnumDisplayMonitors
        enum_monitors.argtypes = [ctypes.c_void_p, ctypes.c_void_p, cb_type, _ULONG_PTR]
        enum_monitors.restype = ctypes.c_int32
        enum_monitors(None, None, cb_type(_cb), 0)
        monitors.sort(key=lambda x: (x[0], x[1]))
        return {hmon: idx + 1 for idx, (_, _, hmon) in enumerate(monitors)}

    def _list_windows_win32(self) -> list[dict]:
        user32, _ = self._win32_libs()
        mon_map = self._win32_monitor_map()
        found: list[dict] = []

        cb_type = ctypes.WINFUNCTYPE(ctypes.c_int32, ctypes.c_void_p, _ULONG_PTR)

        def _enum_cb(hwnd_ptr, _lparam):
            hwnd = int(hwnd_ptr or 0)
            if not hwnd or not user32.IsWindowVisible(ctypes.c_void_p(hwnd)):
                return 1
            tlen = user32.GetWindowTextLengthW(ctypes.c_void_p(hwnd))
            if tlen <= 0:
                return 1
            exe = self._win32_process_exe_name(hwnd)
            if exe != "tradingview.exe":
                return 1
            buf = ctypes.create_unicode_buffer(tlen + 1)
            user32.GetWindowTextW(ctypes.c_void_p(hwnd), buf, tlen + 1)
            title = buf.value.strip()
            if not title:
                return 1
            rect = _RECT()
            user32.GetWindowRect(ctypes.c_void_p(hwnd), ctypes.byref(rect))
            width = max(0, int(rect.right - rect.left))
            height = max(0, int(rect.bottom - rect.top))
            # Skip tiny hidden Chromium helper windows
            if width < 120 or height < 80:
                if not user32.IsIconic(ctypes.c_void_p(hwnd)):
                    return 1
            hmon = int(user32.MonitorFromWindow(ctypes.c_void_p(hwnd), _MONITOR_DEFAULTTONEAREST) or 0)
            parsed = parse_tv_window_title(title)
            found.append({
                "hwnd": hwnd,
                "title": title,
                "symbol": parsed["symbol"],
                "layout": parsed["layout"],
                "monitor": mon_map.get(hmon, 1),
                "left": int(rect.left),
                "top": int(rect.top),
                "width": width,
                "height": height,
                "minimized": bool(user32.IsIconic(ctypes.c_void_p(hwnd))),
            })
            return 1

        enum_windows = user32.EnumWindows
        enum_windows.argtypes = [cb_type, _ULONG_PTR]
        enum_windows.restype = ctypes.c_int32
        enum_windows(cb_type(_enum_cb), 0)
        found.sort(key=lambda w: (w["monitor"], w["left"], w["top"], w["title"].lower()))
        return found

    def _send_win32_inputs(self, inputs: list[_WIN32_INPUT]) -> int:
        if not inputs:
            return 0
        user32, _ = self._win32_libs()
        arr = (_WIN32_INPUT * len(inputs))(*inputs)
        return int(user32.SendInput(len(inputs), arr, ctypes.sizeof(_WIN32_INPUT)))

    def _send_win32_vk(self, vk: int) -> None:
        down = _WIN32_INPUT(type=_INPUT_KEYBOARD)
        down.union.ki = _KEYBDINPUT(vk, 0, 0, 0, 0)
        up = _WIN32_INPUT(type=_INPUT_KEYBOARD)
        up.union.ki = _KEYBDINPUT(vk, 0, _KEYEVENTF_KEYUP, 0, 0)
        self._send_win32_inputs([down, up])

    def _send_win32_ctrl_digit(self, digit: int) -> None:
        vk_digit = 0x30 + max(1, min(9, int(digit)))
        k_ctrl_down = _WIN32_INPUT(type=_INPUT_KEYBOARD)
        k_ctrl_down.union.ki = _KEYBDINPUT(_VK_CONTROL, 0, 0, 0, 0)
        k_num_down = _WIN32_INPUT(type=_INPUT_KEYBOARD)
        k_num_down.union.ki = _KEYBDINPUT(vk_digit, 0, 0, 0, 0)
        k_num_up = _WIN32_INPUT(type=_INPUT_KEYBOARD)
        k_num_up.union.ki = _KEYBDINPUT(vk_digit, 0, _KEYEVENTF_KEYUP, 0, 0)
        k_ctrl_up = _WIN32_INPUT(type=_INPUT_KEYBOARD)
        k_ctrl_up.union.ki = _KEYBDINPUT(_VK_CONTROL, 0, _KEYEVENTF_KEYUP, 0, 0)
        self._send_win32_inputs([k_ctrl_down, k_num_down, k_num_up, k_ctrl_up])

    def _send_win32_unicode_char(self, ch: str) -> None:
        code = ord(ch)
        down = _WIN32_INPUT(type=_INPUT_KEYBOARD)
        down.union.ki = _KEYBDINPUT(0, code, _KEYEVENTF_UNICODE, 0, 0)
        up = _WIN32_INPUT(type=_INPUT_KEYBOARD)
        up.union.ki = _KEYBDINPUT(0, code, _KEYEVENTF_UNICODE | _KEYEVENTF_KEYUP, 0, 0)
        self._send_win32_inputs([down, up])

    def _dispatch_win32(self, win: dict, symbol: str, tab: int, return_focus: bool) -> dict:
        user32, kernel32 = self._win32_libs()
        target_hwnd = _safe_int(win.get("hwnd"), 0, 0, _MAX_HWND)
        if not target_hwnd:
            return {"ok": False, "code": "window_not_found", "error": "Missing target window handle."}

        def _still_focused() -> bool:
            return int(user32.GetForegroundWindow() or 0) == target_hwnd

        # Defense in depth: verify target HWND still belongs to tradingview.exe right before focus
        if not user32.IsWindow(ctypes.c_void_p(target_hwnd)):
            return {"ok": False, "code": "window_not_found", "error": "Bound TradingView window was closed."}
        if self._win32_process_exe_name(target_hwnd) != "tradingview.exe":
            return {"ok": False, "code": "window_not_found", "error": "Target window handle is no longer TradingView Desktop."}

        prev_hwnd = int(user32.GetForegroundWindow() or 0)
        try:
            if user32.IsIconic(ctypes.c_void_p(target_hwnd)):
                user32.ShowWindow(ctypes.c_void_p(target_hwnd), _SW_RESTORE)
                time.sleep(0.08)

            user32.SetForegroundWindow(ctypes.c_void_p(target_hwnd))
            if not _still_focused():
                cur_tid = int(kernel32.GetCurrentThreadId())
                fg_hwnd = int(user32.GetForegroundWindow() or 0)
                fg_tid = int(user32.GetWindowThreadProcessId(ctypes.c_void_p(fg_hwnd), None)) if fg_hwnd else 0
                tgt_tid = int(user32.GetWindowThreadProcessId(ctypes.c_void_p(target_hwnd), None))
                attached_fg = False
                attached_tgt = False
                try:
                    if fg_tid and fg_tid != cur_tid:
                        attached_fg = bool(user32.AttachThreadInput(cur_tid, fg_tid, 1))
                    if tgt_tid and tgt_tid != cur_tid:
                        attached_tgt = bool(user32.AttachThreadInput(cur_tid, tgt_tid, 1))
                    user32.BringWindowToTop(ctypes.c_void_p(target_hwnd))
                    user32.SetForegroundWindow(ctypes.c_void_p(target_hwnd))
                finally:
                    if attached_tgt:
                        user32.AttachThreadInput(cur_tid, tgt_tid, 0)
                    if attached_fg:
                        user32.AttachThreadInput(cur_tid, fg_tid, 0)

            # Wait up to 250ms for foreground confirmation; NEVER type if focus failed
            focused = False
            for _ in range(10):
                if _still_focused():
                    focused = True
                    break
                time.sleep(0.025)

            if not focused:
                return {
                    "ok": False,
                    "code": "focus_failed",
                    "error": "Could not focus the target TradingView Desktop window. Ensure NewsAlerts and TradingView run at the same privilege level.",
                }

            time.sleep(0.04)

            if 1 <= tab <= 9:
                if not _still_focused():
                    return {"ok": False, "code": "focus_lost", "error": "TradingView window lost focus before tab switch."}
                self._send_win32_ctrl_digit(tab)
                time.sleep(0.14)

            if not _still_focused():
                return {"ok": False, "code": "focus_lost", "error": "TradingView window lost focus before symbol entry."}

            # Dismiss any open modal/dialog so typing triggers TradingView's pure Symbol Search
            self._send_win32_vk(_VK_ESCAPE)
            time.sleep(0.05)

            # Determine if target TradingView thread is currently using an English (Latin) layout
            tgt_tid = int(user32.GetWindowThreadProcessId(ctypes.c_void_p(target_hwnd), None))
            hkl = int(user32.GetKeyboardLayout(tgt_tid) or 0)
            primary_lang = hkl & 0x3FF  # 0x09 == LANG_ENGLISH

            for idx, ch in enumerate(symbol):
                if not _still_focused():
                    return {"ok": False, "code": "focus_lost", "error": "TradingView window lost focus during symbol dispatch."}
                if idx == 0 and primary_lang == 0x09 and ("A" <= ch <= "Z" or "0" <= ch <= "9"):
                    # First character as physical VK guarantees Chromium keyCode + code + key fire
                    self._send_win32_vk(ord(ch))
                else:
                    # Unicode injection guarantees exact Latin chars even under non-US keyboard layouts
                    self._send_win32_unicode_char(ch)
                if idx == 0:
                    # Give TradingView's Symbol Search modal time to mount & focus its input
                    time.sleep(0.095)
                else:
                    time.sleep(0.015)

            time.sleep(0.14)
            if not _still_focused():
                return {"ok": False, "code": "focus_lost", "error": "TradingView window lost focus before confirming symbol."}
            self._send_win32_vk(_VK_RETURN)
            time.sleep(0.16)
            return {"ok": True}
        finally:
            if return_focus and prev_hwnd and prev_hwnd != target_hwnd and user32.IsWindow(ctypes.c_void_p(prev_hwnd)):
                try:
                    user32.SetForegroundWindow(ctypes.c_void_p(prev_hwnd))
                except Exception:
                    pass

    # --------------------------------------------------------- macOS
    def _list_windows_darwin(self) -> list[dict]:
        osa = shutil.which("osascript")
        if not osa:
            return []
        script = (
            'tell application "System Events"\n'
            '  if not (exists process "TradingView") then return ""\n'
            '  tell process "TradingView"\n'
            '    set out to ""\n'
            '    repeat with i from 1 to count of windows\n'
            '      set w to window i\n'
            '      set nm to name of w\n'
            '      set out to out & i & tab & nm & linefeed\n'
            '    end repeat\n'
            '    return out\n'
            '  end tell\n'
            'end tell'
        )
        res = subprocess.run([osa, "-e", script], capture_output=True, text=True, timeout=5)
        if res.returncode != 0:
            err = (res.stderr or "").strip() or "macOS Automation/Accessibility permission is required to read TradingView windows."
            raise RuntimeError(err)
        wins = []
        for line in res.stdout.splitlines():
            if "\t" not in line:
                continue
            idx_s, title = line.split("\t", 1)
            title = title.strip()
            if not title:
                continue
            try:
                idx = int(idx_s.strip())
            except ValueError:
                continue
            parsed = parse_tv_window_title(title)
            wins.append({
                "hwnd": idx,
                "title": title,
                "symbol": parsed["symbol"],
                "layout": parsed["layout"],
                "monitor": 1,
                "minimized": False,
            })
        return wins

    def _dispatch_darwin(self, win: dict, symbol: str, tab: int, return_focus: bool) -> dict:
        osa = shutil.which("osascript")
        if not osa:
            return {"ok": False, "code": "unsupported_platform", "error": "osascript not available."}
        win_idx = max(1, _safe_int(win.get("hwnd"), 1, 1, 64))
        first_char = symbol[0]
        rest_chars = symbol[1:]
        tab_cmd = f'    keystroke "{tab}" using command down\n    delay 0.14\n' if 1 <= tab <= 9 else ""
        rest_cmd = '    keystroke restChars\n' if rest_chars else ""
        ret_cmd = '  if prevApp is not "TradingView" then set frontmost of process prevApp to true\n' if return_focus else ""
        script = (
            'on run argv\n'
            '  set firstChar to item 1 of argv\n'
            '  set restChars to item 2 of argv\n'
            '  tell application "System Events"\n'
            '    set prevApp to name of first application process whose frontmost is true\n'
            '    tell process "TradingView"\n'
            '      set frontmost to true\n'
            f'      perform action "AXRaise" of window {win_idx}\n'
            '      delay 0.06\n'
            f'{tab_cmd}'
            '      key code 53\n'
            '      delay 0.05\n'
            '      keystroke firstChar\n'
            '      delay 0.10\n'
            f'{rest_cmd}'
            '      delay 0.14\n'
            '      key code 36\n'
            '      delay 0.16\n'
            '    end tell\n'
            f'{ret_cmd}'
            '  end tell\n'
            'end run'
        )
        res = subprocess.run([osa, "-e", script, first_char, rest_chars], capture_output=True, text=True, timeout=5)
        if res.returncode != 0:
            err = (res.stderr or "").strip() or "macOS Accessibility permission may be required for NewsAlerts."
            return {"ok": False, "code": "dispatch_failed", "error": err}
        return {"ok": True}

    # --------------------------------------------------------- Linux X11
    def _list_windows_linux(self) -> list[dict]:
        wmctrl = shutil.which("wmctrl")
        if not wmctrl:
            return []
        res = subprocess.run([wmctrl, "-lpx"], capture_output=True, text=True, timeout=5)
        if res.returncode != 0:
            err = (res.stderr or "").strip() or "wmctrl failed to enumerate X11 windows."
            raise RuntimeError(err)
        wins = []
        for line in res.stdout.splitlines():
            # wmctrl -lpx columns: <wid> <desk> <pid> <wm_class> <host> <title...>
            parts = line.split(None, 5)
            if len(parts) < 6:
                continue
            wid_hex, _desk, _pid, wm_class, _host, raw_title = parts
            if "tradingview" not in wm_class.lower():
                continue
            title = raw_title.strip()
            if not title:
                continue
            try:
                wid = int(wid_hex, 16)
            except ValueError:
                continue
            parsed = parse_tv_window_title(title)
            wins.append({
                "hwnd": wid,
                "title": title,
                "symbol": parsed["symbol"],
                "layout": parsed["layout"],
                "monitor": 1,
                "minimized": False,
            })
        return wins

    def _dispatch_linux(self, win: dict, symbol: str, tab: int, return_focus: bool) -> dict:
        xdotool = shutil.which("xdotool")
        if not xdotool:
            return {"ok": False, "code": "unsupported_platform", "error": "xdotool is required on Linux X11."}
        wid = str(_safe_int(win.get("hwnd"), 0, 0, _MAX_HWND))
        prev_wid = ""
        if return_focus:
            prev = subprocess.run([xdotool, "getactivewindow"], capture_output=True, text=True, timeout=5)
            if prev.returncode == 0:
                prev_wid = prev.stdout.strip()
        try:
            act = subprocess.run([xdotool, "windowactivate", "--sync", wid], capture_output=True, text=True, timeout=5)
            if act.returncode != 0:
                return {"ok": False, "code": "focus_failed", "error": "Could not activate target TradingView window."}
            if 1 <= tab <= 9:
                r = subprocess.run([xdotool, "key", "--clearmodifiers", f"ctrl+{tab}"], capture_output=True, text=True, timeout=5)
                if r.returncode != 0:
                    return {"ok": False, "code": "dispatch_failed", "error": (r.stderr or "").strip() or "xdotool tab switch failed."}
                time.sleep(0.14)
            r = subprocess.run([xdotool, "key", "--clearmodifiers", "Escape"], capture_output=True, text=True, timeout=5)
            if r.returncode != 0:
                return {"ok": False, "code": "dispatch_failed", "error": (r.stderr or "").strip() or "xdotool Escape failed."}
            time.sleep(0.05)
            # Send first char, wait for TradingView Symbol Search modal mount, then remainder
            r = subprocess.run([xdotool, "type", "--clearmodifiers", "--delay", "20", "--", symbol[0]], capture_output=True, text=True, timeout=5)
            if r.returncode != 0:
                return {"ok": False, "code": "dispatch_failed", "error": (r.stderr or "").strip() or "xdotool type failed."}
            time.sleep(0.095)
            if len(symbol) > 1:
                r = subprocess.run([xdotool, "type", "--clearmodifiers", "--delay", "20", "--", symbol[1:]], capture_output=True, text=True, timeout=5)
                if r.returncode != 0:
                    return {"ok": False, "code": "dispatch_failed", "error": (r.stderr or "").strip() or "xdotool type failed."}
            time.sleep(0.14)
            r = subprocess.run([xdotool, "key", "--clearmodifiers", "Return"], capture_output=True, text=True, timeout=5)
            if r.returncode != 0:
                return {"ok": False, "code": "dispatch_failed", "error": (r.stderr or "").strip() or "xdotool Return failed."}
            time.sleep(0.16)
            return {"ok": True}
        finally:
            if return_focus and prev_wid and prev_wid != wid:
                subprocess.run([xdotool, "windowactivate", prev_wid], capture_output=True, timeout=5)
