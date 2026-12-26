"""Config persistence (%APPDATA%\\NewsAlerts\\config.json) and defaults."""
from __future__ import annotations

import copy
import json
import math
import os
import re
import sys
import threading
from pathlib import Path, PurePosixPath

try:
    import tomllib
except ImportError:  # pragma: no cover
    import tomli as tomllib  # type: ignore

_SECRETS_LOCK = threading.RLock()

def get_app_dir() -> Path:
    """Resolve and ensure the application data directory exists across all operating systems.

    Resolution Priority:
    1. NEWSALERTS_DIR or NEWSALERTS_HOME environment variable (explicit override).
    2. $HOME/.newsalerts (if it already exists or is configured).
    3. OS Standard Defaults:
       - Windows: %APPDATA%\\NewsAlerts (fallback: ~/.newsalerts)
       - macOS: ~/Library/Application Support/NewsAlerts (fallback: ~/.newsalerts)
       - Linux / Unix: $XDG_CONFIG_HOME/NewsAlerts or ~/.config/NewsAlerts (fallback: ~/.newsalerts)

    Automatically creates the target directory with mkdir(parents=True, exist_ok=True).
    """
    # 1. Explicit environment override
    env_dir = os.environ.get("NEWSALERTS_DIR") or os.environ.get("NEWSALERTS_HOME")
    if env_dir:
        target = Path(os.path.expandvars(env_dir)).expanduser().resolve()
        try:
            target.mkdir(parents=True, exist_ok=True)
            return target
        except Exception:
            pass

    # 2. Check if dotfolder ~/.newsalerts already exists
    dot_dir = Path.home() / ".newsalerts"
    if dot_dir.is_dir():
        return dot_dir

    # 3. Standard OS-specific locations
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        target = base / "NewsAlerts"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
        target = base / "NewsAlerts"
    else:
        xdg = os.environ.get("XDG_CONFIG_HOME")
        if xdg:
            target = Path(os.path.expandvars(xdg)).expanduser() / "NewsAlerts"
        else:
            target = Path.home() / ".config" / "NewsAlerts"

    # Automatically create the directory, falling back to ~/.newsalerts if system path fails
    try:
        target.mkdir(parents=True, exist_ok=True)
        return target
    except Exception:
        try:
            dot_dir.mkdir(parents=True, exist_ok=True)
            return dot_dir
        except Exception:
            return target


APP_DIR = get_app_dir()
CONFIG_PATH = APP_DIR / "config.json"
MEDIA = (
    r"C:\Windows\Media"
    if sys.platform == "win32"
    else "/System/Library/Sounds"
    if sys.platform == "darwin"
    else "/usr/share/sounds"
)


def _default_sound_path(win_name: str, mac_name: str, linux_candidates: tuple[str, ...]) -> str:
    """Resolve an OS-native default alert sound path without mixing path separators."""
    if sys.platform == "win32":
        return str(Path(MEDIA) / win_name)
    if sys.platform == "darwin":
        return str(PurePosixPath(MEDIA) / mac_name)
    for rel in linux_candidates:
        candidate = Path(MEDIA) / rel
        if candidate.is_file():
            return str(candidate)
    return ""


def find_secrets_file() -> Path | None:
    """Find keys.toml / secrets.toml in standard locations:
    1. %APPDATA%\\NewsAlerts\\keys.toml or secrets.toml
    2. Next to the running executable (if frozen)
    3. Project root secrets/keys.toml or secrets/secrets.toml (for dev)
    """
    candidates = [
        APP_DIR / "keys.toml",
        APP_DIR / "secrets.toml",
    ]
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
        candidates.extend([exe_dir / "keys.toml", exe_dir / "secrets.toml"])
    else:
        root = Path(__file__).resolve().parent.parent
        candidates.extend([
            root / "secrets" / "keys.toml",
            root / "secrets" / "secrets.toml",
            root / "keys.toml",
        ])
    for p in candidates:
        if p.is_file():
            return p
    return None


def read_secret_value(section: str, key: str, path: Path | None = None) -> str:
    """Read a single string secret from [section].key in keys.toml without logging it."""
    target = path if path is not None else find_secrets_file()
    if not target or not target.is_file():
        return ""
    try:
        with _SECRETS_LOCK:
            with open(target, "rb") as f:
                data = tomllib.load(f)
        sec = data.get(section)
        if isinstance(sec, dict):
            val = sec.get(key)
            if val is not None:
                return str(val).strip()
    except Exception:
        return ""
    return ""


def save_secret_value(section: str, key: str, value: str, path: Path | None = None) -> Path:
    """Atomically create or update [section].key in keys.toml while preserving other sections."""
    target = path if path is not None else (APP_DIR / "keys.toml")
    sec_name = str(section or "").strip()
    key_name = str(key or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_\-]+", sec_name) or not re.fullmatch(r"[A-Za-z0-9_\-]+", key_name):
        raise ValueError("Invalid TOML section or key name")

    # Strip control characters and encode as a valid TOML basic string
    clean_val = str(value or "").replace("\r", "").replace("\n", "").strip()
    encoded = json.dumps(clean_val)
    new_line = f"{key_name} = {encoded}"

    with _SECRETS_LOCK:
        target.parent.mkdir(parents=True, exist_ok=True)
        existing_lines: list[str] = []
        if target.is_file():
            try:
                existing_lines = target.read_text(encoding="utf-8").splitlines()
            except Exception:
                existing_lines = []

        sec_header_re = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
        key_re = re.compile(rf"^\s*{re.escape(key_name)}\s*=")

        out_lines: list[str] = []
        in_section = False
        section_found = False
        key_updated = False

        for line in existing_lines:
            m = sec_header_re.match(line)
            if m:
                if in_section and not key_updated:
                    out_lines.append(new_line)
                    key_updated = True
                in_section = (m.group(1).strip() == sec_name)
                if in_section:
                    section_found = True
                out_lines.append(line)
                continue
            if in_section and key_re.match(line):
                out_lines.append(new_line)
                key_updated = True
            else:
                out_lines.append(line)

        if in_section and not key_updated:
            out_lines.append(new_line)
            key_updated = True
        elif not section_found:
            if out_lines and out_lines[-1].strip():
                out_lines.append("")
            out_lines.append(f"[{sec_name}]")
            out_lines.append(new_line)

        text = "\n".join(out_lines) + "\n"
        tmp = target.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(target)
    return target

DEFAULT_STRATEGIES = [
    {"name": "Low Float - Former Momo Stock", "family": "low", "trigger": "hod",
     "float_max": 20e6, "relvol_min": 1.5, "hi52_ratio_min": 2.0},
    {"name": "Low Float - High Rel Vol", "family": "low", "trigger": "hod",
     "float_max": 20e6, "relvol_min": 5},
    {"name": "Low Float - High Rel Vol - Price $20+", "family": "low", "trigger": "hod",
     "float_max": 20e6, "relvol_min": 5, "price_min": 20},
    {"name": "Low Float - Med Rel Vol", "family": "low", "trigger": "hod",
     "float_max": 20e6, "relvol_min": 2, "relvol_max": 5},
    {"name": "Medium Float - High Rel Vol - Price $20+", "family": "medium", "trigger": "hod",
     "float_min": 20e6, "float_max": 100e6, "relvol_min": 5, "price_min": 20},
    {"name": "Medium Float - High Rel Vol - Price under $20", "family": "medium", "trigger": "hod",
     "float_min": 20e6, "float_max": 100e6, "relvol_min": 5, "price_max": 20},
    {"name": "Medium Float - Med Rel Vol - Price $20+", "family": "medium", "trigger": "hod",
     "float_min": 20e6, "float_max": 100e6, "relvol_min": 2, "relvol_max": 5, "price_min": 20},
    {"name": "Large Cap / High Float - Momentum Squeeze", "family": "large", "trigger": "squeeze",
     "float_min": 100e6, "up_pct": 5, "window_min": 5},
    {"name": "Large Cap / High Float - High Rel Vol - Price $20+", "family": "large", "trigger": "hod",
     "float_min": 100e6, "relvol_min": 2, "price_min": 20},
    {"name": "Squeeze Alert - 52wk Breakout", "family": "squeeze", "trigger": "52w"},
    {"name": "Squeeze Alert - Up 10% in 5min", "family": "squeeze", "trigger": "squeeze",
     "up_pct": 10, "window_min": 5},
    {"name": "Squeeze Alert - Up 10% in 10min", "family": "squeeze", "trigger": "squeeze",
     "up_pct": 10, "window_min": 10},
    {"name": "Squeeze Alert - Up 5% in 5min", "family": "squeeze", "trigger": "squeeze",
     "up_pct": 5, "window_min": 5},
]

DEFAULT_HOTKEYS = {
    "mute": "m",
    "toggle_telegram": "Ctrl+Shift+T",
    "popout_tape": "t",
    "pause_tape": "Space",
    "settings": "s",
    "refresh": "r",
    "close_modal": "Escape",
    "focus_story": "Enter",
    "preset_1": "1",
    "preset_2": "2",
    "preset_3": "3",
    "preset_4": "4",
    "preset_5": "5",
}

DEFAULT_CONFIG = {
    "tv": {"sessionid": "", "sessionid_sign": ""},
    "borrow": {"alpaca_key_id": "", "alpaca_secret_key": "", "mode": "auto"},
    "poll": {"screener_sec": 3, "tape_sec": 2, "news_sec": 30},
    "alerts": {
        "reentry_min": 15,
        "mute": False,
        "volume": 80,
        "quiet_when_focused": False,
        "sound_new_symbol": _default_sound_path(
            "Windows Notify System Generic.wav",
            "Glass.aiff",
            ("freedesktop/stereo/message-new-instant.oga", "freedesktop/stereo/bell.oga", "alsa/Front_Center.wav"),
        ),
        "news_sound_enabled": True,
        "sound_news": _default_sound_path(
            "Windows Ding.wav",
            "Ping.aiff",
            ("freedesktop/stereo/message.oga", "freedesktop/stereo/complete.oga", "alsa/Front_Center.wav"),
        ),
        "tape_sound_enabled": False,
        "sound_tape": _default_sound_path(
            "Windows Navigation Start.wav",
            "Pop.aiff",
            ("freedesktop/stereo/audio-volume-change.oga", "freedesktop/stereo/bell.oga", "alsa/Front_Center.wav"),
        ),
        "telegram_enabled": True,
        "telegram_tape_enabled": True,
        "telegram_tape_cooldown_sec": 60,
        "telegram_bot_token": "",
        "telegram_chat_id": "",
    },
    "news": {
        "recency_hours": 12,
        "benzinga_only": False,
        "custom_symbols": [],
        "bamsec_enabled": True,
        "bamsec_mode": "drawer",
        "bamsec_drawer_open": True,
        "earnings_enabled": True,
        "stock_info_split": False,
        "stock_info_split_pct": 55,
        "alphai_enabled": False,
        "alphai_mode": "manual",
        "alphai_daily_cap": 0,
        "alphai_cache_hours": 6,
        "alphai_radar_enabled": False,
        "alphai_radar_source": "screener",
        "alphai_radar_window": "4h",
        "alphai_radar_refresh": "tier",
        "alphai_radar_min_z": 0.0,
        "alphai_news_enabled": False,
        "alphai_news_min_relevance": 5,
        "alphai_news_local_cutoff": 7,
        "alphai_news_refresh": "tier",
        "alphai_earnings_enabled": False,
        "alphai_earnings_mode": "manual",
        "alphai_insider_enabled": False,
        "alphai_insider_mode": "manual",
        "alphai_insider_cache_hours": 6,
        "finnhub_enabled": False,
        "finnhub_earnings_enabled": True,
        "finnhub_news_enabled": False,
    },
    "screens": [
        {
            "id": "s1",
            "name": "2-10 small floats",
            "session": "auto",
            "alert": True,
            "filters": [
                {"field": "float", "min": 300e3, "max": 25e6},
                {"field": "price", "min": 1, "max": 20},
                {"field": "chg", "min": 10, "max": None},
                {"field": "vol", "min": 50e3, "max": None},
                {"field": "relvol", "min": None, "max": None},
            ],
            "sort": {"field": "sc", "dir": "desc"},
        }
    ],
    "active_screen": "s1",
    "tape": {
        "universe": {"price_min": 1, "price_max": 500, "chg_min": 1, "vol_min": 20e3, "limit": 400},
        "cooldown_sec": 30,
        "max_events": 5000,
        "retention_days": 4,
        "enabled": [s["name"] for s in DEFAULT_STRATEGIES],
        "strategies": DEFAULT_STRATEGIES,
        "deleted_strategies": [],
    },
    "hotkeys": copy.deepcopy(DEFAULT_HOTKEYS),
    "watchlist": {
        "active_id": "",
        "active_title": "Default",
        "custom_lists": [
            {"id": "local_default", "title": "Momentum Watchlist", "symbols": []}
        ],
    },
    "banned_symbols": ["YMAT"],
    "filter_banned": False,
    "power": {
        "prevent_lock": False,
        "prevent_sleep": False,
        "prevent_display_off": False,
    },
    "ui": {
        "always_on_top": False,
        "font_size": 13,
        "news_width": 420,
        "tape_height": 300,
        "theme": "glass",
        "glass_intensity": 65,
        "last_seen_version": "",
    },
    "updates": {
        "check_on_startup": True,
        "skipped_version": "",
    },
    "tv_link": {
        "enabled": True,
        "active_color": "orange",
        "return_focus": True,
        "include_exchange": False,
        "slots": {},
    },
}


def _clamp_int(raw, default: int, lo: int, hi: int) -> int:
    try:
        if isinstance(raw, bool):
            raise ValueError("bool not allowed")
        f = float(raw)
        if not math.isfinite(f):
            raise ValueError("non-finite float")
        val = int(round(f))
    except (TypeError, ValueError, OverflowError):
        return default
    return max(lo, min(hi, val))


def _clamp_float(raw, default: float, lo: float, hi: float) -> float:
    try:
        if isinstance(raw, bool):
            raise ValueError("bool not allowed")
        val = float(raw)
        if not math.isfinite(val):
            raise ValueError("non-finite float")
    except (TypeError, ValueError, OverflowError):
        return default
    return max(lo, min(hi, val))


def _merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    if not isinstance(override, dict):
        override = {}
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        elif k in out and isinstance(out.get(k), dict) and not isinstance(v, dict):
            # Never let a malformed scalar/list replace a structured config section
            continue
        else:
            out[k] = copy.deepcopy(v)
    # Validate poll intervals so corrupt config.json can never tight-loop or crash workers
    if "poll" in out and isinstance(out["poll"], dict):
        out["poll"]["screener_sec"] = _clamp_int(out["poll"].get("screener_sec", 3), 3, 1, 300)
        out["poll"]["tape_sec"] = _clamp_int(out["poll"].get("tape_sec", 2), 2, 1, 300)
        out["poll"]["news_sec"] = _clamp_int(out["poll"].get("news_sec", 30), 30, 10, 3600)
    if "alerts" in out and isinstance(out["alerts"], dict):
        out["alerts"]["volume"] = _clamp_int(out["alerts"].get("volume", 80), 80, 0, 100)
        out["alerts"]["reentry_min"] = _clamp_int(out["alerts"].get("reentry_min", 15), 15, 0, 1440)
        out["alerts"]["telegram_tape_cooldown_sec"] = _clamp_int(
            out["alerts"].get("telegram_tape_cooldown_sec", 60), 60, 0, 3600
        )
        out["alerts"]["mute"] = bool(out["alerts"].get("mute", False))
    # Ensure any new default tape strategies are added to existing configs, respecting user deletions
    if "tape" in out and isinstance(out["tape"], dict) and "strategies" in out["tape"]:
        if not isinstance(out["tape"]["strategies"], list):
            out["tape"]["strategies"] = copy.deepcopy(DEFAULT_STRATEGIES)
        raw_deleted = out["tape"].get("deleted_strategies", [])
        if not isinstance(raw_deleted, list):
            raw_deleted = []
            out["tape"]["deleted_strategies"] = []
        deleted = set(raw_deleted)
        existing_names = {s.get("name") for s in out["tape"]["strategies"] if isinstance(s, dict)}
        for default_s in DEFAULT_STRATEGIES:
            if default_s["name"] not in existing_names and default_s["name"] not in deleted:
                out["tape"]["strategies"].append(copy.deepcopy(default_s))
                if "enabled" in out["tape"] and isinstance(out["tape"]["enabled"], list):
                    out["tape"]["enabled"].append(default_s["name"])
    if "ui" in out and isinstance(out["ui"], dict):
        theme = out["ui"].get("theme")
        out["ui"]["theme"] = theme if theme in ("glass", "standard") else "glass"
        out["ui"]["glass_intensity"] = _clamp_int(out["ui"].get("glass_intensity", 65), 65, 0, 100)
        out["ui"]["font_size"] = _clamp_int(out["ui"].get("font_size", 13), 13, 10, 24)
        out["ui"]["news_width"] = _clamp_int(out["ui"].get("news_width", 420), 420, 280, 1200)
        out["ui"]["tape_height"] = _clamp_int(out["ui"].get("tape_height", 300), 300, 140, 1200)
        last_seen = out["ui"].get("last_seen_version", "")
        out["ui"]["last_seen_version"] = str(last_seen).strip() if last_seen is not None else ""
    if "news" in out and isinstance(out["news"], dict):
        out["news"]["recency_hours"] = _clamp_int(out["news"].get("recency_hours", 12), 12, 1, 168)
        out["news"]["benzinga_only"] = bool(out["news"].get("benzinga_only", False))
        out["news"]["bamsec_enabled"] = bool(out["news"].get("bamsec_enabled", True))
        bmode = str(out["news"].get("bamsec_mode", "drawer") or "drawer").strip().lower()
        out["news"]["bamsec_mode"] = bmode if bmode in ("drawer", "tabs") else "drawer"
        out["news"]["earnings_enabled"] = bool(out["news"].get("earnings_enabled", True))
        out["news"]["stock_info_split"] = bool(out["news"].get("stock_info_split", False))
        out["news"]["stock_info_split_pct"] = _clamp_int(out["news"].get("stock_info_split_pct", 55), 55, 20, 80)
        out["news"]["alphai_enabled"] = bool(out["news"].get("alphai_enabled", False))
        mode = str(out["news"].get("alphai_mode", "manual") or "manual").strip().lower()
        out["news"]["alphai_mode"] = mode if mode in ("manual", "auto") else "manual"
        out["news"]["alphai_daily_cap"] = _clamp_int(out["news"].get("alphai_daily_cap", 0), 0, 0, 1000000)
        out["news"]["alphai_cache_hours"] = _clamp_int(out["news"].get("alphai_cache_hours", 6), 6, 1, 24)
        out["news"]["alphai_radar_enabled"] = bool(out["news"].get("alphai_radar_enabled", False))
        rsrc = str(out["news"].get("alphai_radar_source", "screener") or "screener").strip().lower()
        out["news"]["alphai_radar_source"] = rsrc if rsrc in ("screener", "watchlist", "alphai_watchlist", "market") else "screener"
        rwin = str(out["news"].get("alphai_radar_window", "4h") or "4h").strip().lower()
        out["news"]["alphai_radar_window"] = rwin if rwin in ("4h", "24h") else "4h"
        rref = str(out["news"].get("alphai_radar_refresh", "tier") or "tier").strip().lower()
        out["news"]["alphai_radar_refresh"] = rref if rref in ("tier", "manual") else "tier"
        out["news"]["alphai_radar_min_z"] = round(_clamp_float(out["news"].get("alphai_radar_min_z", 0.0), 0.0, 0.0, 8.0), 2)
        out["news"]["alphai_news_enabled"] = bool(out["news"].get("alphai_news_enabled", False))
        out["news"]["alphai_news_min_relevance"] = _clamp_int(out["news"].get("alphai_news_min_relevance", 5), 5, 1, 10)
        out["news"]["alphai_news_local_cutoff"] = _clamp_int(out["news"].get("alphai_news_local_cutoff", 7), 7, 1, 10)
        nref = str(out["news"].get("alphai_news_refresh", "tier") or "tier").strip().lower()
        out["news"]["alphai_news_refresh"] = nref if nref in ("tier", "manual") else "tier"
        out["news"]["alphai_earnings_enabled"] = bool(out["news"].get("alphai_earnings_enabled", False))
        aemode = str(out["news"].get("alphai_earnings_mode", "manual") or "manual").strip().lower()
        out["news"]["alphai_earnings_mode"] = aemode if aemode in ("manual", "auto") else "manual"
        out["news"]["alphai_insider_enabled"] = bool(out["news"].get("alphai_insider_enabled", False))
        aimode = str(out["news"].get("alphai_insider_mode", "manual") or "manual").strip().lower()
        out["news"]["alphai_insider_mode"] = aimode if aimode in ("manual", "auto") else "manual"
        out["news"]["alphai_insider_cache_hours"] = _clamp_int(out["news"].get("alphai_insider_cache_hours", 6), 6, 1, 24)
        out["news"]["finnhub_enabled"] = bool(out["news"].get("finnhub_enabled", False))
        out["news"]["finnhub_earnings_enabled"] = bool(out["news"].get("finnhub_earnings_enabled", True))
        out["news"]["finnhub_news_enabled"] = bool(out["news"].get("finnhub_news_enabled", False))
        # Ensure raw API keys are never accidentally persisted inside config.json
        out["news"].pop("alphai_api_key", None)
        out["news"].pop("finnhub_api_key", None)
    if "updates" not in out or not isinstance(out["updates"], dict):
        out["updates"] = {"check_on_startup": True, "skipped_version": ""}
    else:
        out["updates"]["check_on_startup"] = bool(out["updates"].get("check_on_startup", True))
        skipped = out["updates"].get("skipped_version", "")
        out["updates"]["skipped_version"] = str(skipped).strip() if skipped is not None else ""
    if "tv_link" in out and isinstance(out["tv_link"], dict):
        from .tv_link import TV_LINK_COLOR_MAP, normalize_color, sanitize_slot

        tl = out["tv_link"]
        raw_slots = tl.get("slots")
        clean_slots = {}
        if isinstance(raw_slots, dict):
            for k, v in raw_slots.items():
                ck = str(k or "").strip().lower()
                if ck not in TV_LINK_COLOR_MAP:
                    continue
                san = sanitize_slot(v)
                if san is not None:
                    clean_slots[ck] = san
        out["tv_link"] = {
            "enabled": bool(tl.get("enabled", True)),
            "active_color": normalize_color(tl.get("active_color"), "orange"),
            "return_focus": bool(tl.get("return_focus", True)),
            "include_exchange": bool(tl.get("include_exchange", False)),
            "slots": clean_slots,
        }
    return out


class Config:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.data = self._load()

    def _load(self) -> dict:
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return _merge(DEFAULT_CONFIG, json.load(f))
        except FileNotFoundError:
            # First launch: persist initial default config.json immediately
            cfg = copy.deepcopy(DEFAULT_CONFIG)
            try:
                APP_DIR.mkdir(parents=True, exist_ok=True)
                tmp = CONFIG_PATH.with_suffix(".tmp")
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(cfg, f, indent=2)
                tmp.replace(CONFIG_PATH)
            except Exception:
                pass
            return cfg
        except Exception:
            # Corrupt file: keep a backup, start fresh with defaults
            try:
                CONFIG_PATH.replace(CONFIG_PATH.with_suffix(".bad.json"))
            except Exception:
                pass
            cfg = copy.deepcopy(DEFAULT_CONFIG)
            try:
                APP_DIR.mkdir(parents=True, exist_ok=True)
                tmp = CONFIG_PATH.with_suffix(".tmp")
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump(cfg, f, indent=2)
                tmp.replace(CONFIG_PATH)
            except Exception:
                pass
            return cfg


    def save(self) -> None:
        with self._lock:
            APP_DIR.mkdir(parents=True, exist_ok=True)
            tmp = CONFIG_PATH.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
            tmp.replace(CONFIG_PATH)

    def get(self) -> dict:
        with self._lock:
            return copy.deepcopy(self.data)

    def update(self, new: dict) -> None:
        with self._lock:
            self.data = _merge(DEFAULT_CONFIG, new)
            self.save()

    def reset(self) -> dict:
        with self._lock:
            self.data = copy.deepcopy(DEFAULT_CONFIG)
            self.save()
            return copy.deepcopy(self.data)

    def __getitem__(self, key):
        with self._lock:
            return self.data[key]


def get_default_config() -> dict:
    return copy.deepcopy(DEFAULT_CONFIG)


def ensure_app_dir_initialized() -> Path:
    """Ensure APP_DIR exists and initial configuration files are provisioned."""
    d = get_app_dir()
    d.mkdir(parents=True, exist_ok=True)
    if not CONFIG_PATH.is_file():
        try:
            tmp = CONFIG_PATH.with_suffix(".tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_CONFIG, f, indent=2)
            tmp.replace(CONFIG_PATH)
        except Exception:
            pass
    return d
