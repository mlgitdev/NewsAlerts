"""Unit tests for cross-platform PowerManager, API wiring, and HTTP /api/set_power."""
from __future__ import annotations

import ctypes
import io
import json
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from app.api import Api, Bus
from app.config import DEFAULT_CONFIG, _merge
from app.power import (
    ES_CONTINUOUS,
    ES_DISPLAY_REQUIRED,
    ES_SYSTEM_REQUIRED,
    PowerManager,
    _build_win32_mouse_input,
    compute_win32_flags,
)
from app.server import make_app


class _FakeConfig:
    def __init__(self, data=None):
        self._data = _merge(DEFAULT_CONFIG, data or {})

    def get(self):
        return self._data

    def update(self, cfg):
        self._data = _merge(DEFAULT_CONFIG, cfg)

    def __getitem__(self, k):
        return self._data[k]


class _DummyApp:
    def __init__(self, power=None):
        self.cfg = _FakeConfig()
        self.bus = Bus()
        self.power = power
        self.client = mock.MagicMock()
        self.client.get_auth_status.return_value = {"connected": False}
        self.borrow = mock.MagicMock(key_id="", secret_key="")
        self.telegram = mock.MagicMock()
        self.sounds = mock.MagicMock()
        self.screener = mock.MagicMock(last_rows=None)
        self.screener.status_payload.return_value = {"ok": True}
        self.tape = mock.MagicMock()
        self.tape.snapshot.return_value = []
        self.tape_window = None
        self.main_window = None


class TestPowerFlagsAndStruct(unittest.TestCase):
    def test_win32_flags_combinations(self):
        self.assertEqual(compute_win32_flags(False, False, False), ES_CONTINUOUS)
        self.assertEqual(
            compute_win32_flags(False, True, False),
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED,
        )
        self.assertEqual(
            compute_win32_flags(False, False, True),
            ES_CONTINUOUS | ES_DISPLAY_REQUIRED,
        )
        self.assertEqual(
            compute_win32_flags(False, True, True),
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED,
        )
        # prevent_lock requires both display and system awake
        self.assertEqual(
            compute_win32_flags(True, False, False),
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED,
        )

    def test_win32_input_struct_size(self):
        inp = _build_win32_mouse_input()
        expected = 40 if ctypes.sizeof(ctypes.c_void_p) == 8 else 28
        self.assertEqual(ctypes.sizeof(inp), expected)
        self.assertEqual(inp.type, 0)
        self.assertEqual(inp.union.mi.dx, 0)
        self.assertEqual(inp.union.mi.dy, 0)


class TestPowerManagerLifecycle(unittest.TestCase):
    def test_win32_dedicated_thread_applies_and_clears_state(self):
        calls = []
        pulses = []
        done_evt = threading.Event()
        clear_evt = threading.Event()

        mgr = PowerManager(platform_name="win32", heartbeat_sec=60.0)

        def fake_set(flags):
            calls.append((threading.current_thread().name, flags))
            if flags != ES_CONTINUOUS:
                done_evt.set()
            elif done_evt.is_set():
                clear_evt.set()
            return True

        def fake_pulse():
            pulses.append(threading.current_thread().name)
            return True

        with mock.patch.object(mgr, "_set_win32_execution_state", side_effect=fake_set), \
             mock.patch.object(mgr, "_send_win32_idle_reset", side_effect=fake_pulse):
            st = mgr.apply(prevent_lock=True, prevent_sleep=False, prevent_display_off=False)
            self.assertEqual(st, {"prevent_lock": True, "prevent_sleep": False, "prevent_display_off": False})
            self.assertTrue(done_evt.wait(timeout=2.0))
            # Verify SetThreadExecutionState ran on the dedicated keep-awake thread, not MainThread
            self.assertTrue(any(name == "PowerKeepAwake" for name, _ in calls))
            self.assertTrue(any(f == (ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED) for _, f in calls))
            # Wait briefly for pulse after _apply_platform_state
            deadline = time.time() + 1.0
            while not pulses and time.time() < deadline:
                time.sleep(0.02)
            self.assertTrue(len(pulses) >= 1)

            mgr.apply(prevent_lock=False, prevent_sleep=False, prevent_display_off=False)
            self.assertTrue(clear_evt.wait(timeout=2.0))
            self.assertEqual(calls[-1][1], ES_CONTINUOUS)
            mgr.release()

    def test_macos_caffeinate_args(self):
        mgr = PowerManager(platform_name="darwin", heartbeat_sec=60.0)
        started = []
        fake_proc = mock.MagicMock()
        fake_proc.poll.return_value = None

        def fake_popen(cmd, **kwargs):
            started.append(cmd)
            return fake_proc

        with mock.patch("app.power.shutil.which", return_value="/usr/bin/caffeinate"), \
             mock.patch("app.power.subprocess.Popen", side_effect=fake_popen):
            mgr._sync_macos_caffeinate(False, True, False)
            self.assertEqual(started[-1], ["/usr/bin/caffeinate", "-i"])
            mgr._sync_macos_caffeinate(False, False, True)
            self.assertEqual(started[-1], ["/usr/bin/caffeinate", "-d"])
            mgr._sync_macos_caffeinate(True, False, False)
            self.assertEqual(started[-1], ["/usr/bin/caffeinate", "-i", "-d"])
            mgr._sync_macos_caffeinate(False, False, False)
            self.assertTrue(fake_proc.terminate.called)

    def test_linux_systemd_inhibit_args(self):
        mgr = PowerManager(platform_name="linux", heartbeat_sec=60.0)
        started = []
        fake_proc = mock.MagicMock()
        fake_proc.poll.return_value = None

        def fake_popen(cmd, **kwargs):
            started.append(cmd)
            return fake_proc

        with mock.patch("app.power.shutil.which", return_value="/usr/bin/systemd-inhibit"), \
             mock.patch("app.power.subprocess.Popen", side_effect=fake_popen):
            mgr._sync_linux_inhibit(False, True, False)
            self.assertIn("--what=sleep", started[-1])
            mgr._sync_linux_inhibit(False, False, True)
            self.assertIn("--what=idle", started[-1])
            mgr._sync_linux_inhibit(True, False, False)
            self.assertIn("--what=sleep:idle", started[-1])
            mgr._sync_linux_inhibit(False, False, False)
            self.assertTrue(fake_proc.terminate.called)


class TestPowerApiAndServer(unittest.TestCase):
    def test_default_config_has_power_keys(self):
        self.assertIn("power", DEFAULT_CONFIG)
        self.assertEqual(
            DEFAULT_CONFIG["power"],
            {"prevent_lock": False, "prevent_sleep": False, "prevent_display_off": False},
        )

    def test_api_set_power_and_save_config(self):
        power_mock = mock.MagicMock()
        power_mock.apply_config.side_effect = lambda c: dict(c.get("power", {}))
        app = _DummyApp(power=power_mock)
        api = Api(app)

        res = api.set_power(prevent_lock=True)
        self.assertTrue(res["ok"])
        self.assertTrue(res["power"]["prevent_lock"])
        self.assertFalse(res["power"]["prevent_sleep"])
        self.assertFalse(res["power"]["prevent_display_off"])
        self.assertTrue(app.cfg.get()["power"]["prevent_lock"])

        # Partial update preserves other flags
        res2 = api.set_power(prevent_sleep=True, prevent_display_off=True)
        self.assertTrue(res2["power"]["prevent_lock"])
        self.assertTrue(res2["power"]["prevent_sleep"])
        self.assertTrue(res2["power"]["prevent_display_off"])

        # save_config also triggers power.apply_config
        cfg = app.cfg.get()
        cfg["power"]["prevent_lock"] = False
        api.save_config(cfg)
        self.assertFalse(app.cfg.get()["power"]["prevent_lock"])
        self.assertGreaterEqual(power_mock.apply_config.call_count, 3)

    def test_http_set_power_endpoint(self):
        power_mock = mock.MagicMock()
        power_mock.apply_config.side_effect = lambda c: dict(c.get("power", {}))
        app = _DummyApp(power=power_mock)
        api = Api(app)
        web_dir = Path(__file__).resolve().parent.parent / "web"
        wsgi = make_app(api, web_dir)

        payload = json.dumps({"prevent_lock": True, "prevent_sleep": True}).encode("utf-8")
        status_box = []

        def start_resp(status, headers, exc_info=None):
            status_box.append(status)

        def make_env(origin):
            return {
                "REQUEST_METHOD": "POST",
                "PATH_INFO": "/api/set_power",
                "CONTENT_TYPE": "application/json",
                "CONTENT_LENGTH": str(len(payload)),
                "HTTP_ORIGIN": origin,
                "wsgi.input": io.BytesIO(payload),
                "wsgi.errors": sys.stderr,
                "wsgi.url_scheme": "http",
                "SERVER_NAME": "127.0.0.1",
                "SERVER_PORT": "49281",
            }

        body = b"".join(wsgi(make_env("http://127.0.0.1:49281"), start_resp))
        self.assertTrue(status_box[0].startswith("200"))
        data = json.loads(body.decode("utf-8"))
        self.assertTrue(data["ok"])
        self.assertTrue(data["power"]["prevent_lock"])
        self.assertTrue(data["power"]["prevent_sleep"])
        self.assertFalse(data["power"]["prevent_display_off"])

        # Cross-origin POST must be blocked by CSRF guard
        status_box.clear()
        b"".join(wsgi(make_env("https://evil.example"), start_resp))
        self.assertTrue(status_box[0].startswith("403"))


if __name__ == "__main__":
    unittest.main()
