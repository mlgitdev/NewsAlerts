"""Tests for Issue #107: What's New modal, Update Notifier, Settings -> About check,
GitHub Pages Download Hub (docs/download.md), README Download section, and PyInstaller bundling.
"""
from __future__ import annotations

import io
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from app.config import DEFAULT_CONFIG, _merge
from app.server import make_app

REPO_ROOT = Path(__file__).resolve().parent.parent


def _wsgi_request(app, method: str, path: str, query: str = "", body: dict | None = None, headers: dict | None = None):
    raw_body = json.dumps(body).encode("utf-8") if body is not None else b""
    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": query,
        "CONTENT_TYPE": "application/json",
        "CONTENT_LENGTH": str(len(raw_body)),
        "SERVER_NAME": "127.0.0.1",
        "SERVER_PORT": "49281",
        "wsgi.version": (1, 0),
        "wsgi.url_scheme": "http",
        "wsgi.input": io.BytesIO(raw_body),
        "wsgi.errors": io.StringIO(),
        "wsgi.multithread": False,
        "wsgi.multiprocess": False,
        "wsgi.run_once": False,
    }
    for k, v in (headers or {}).items():
        environ[f"HTTP_{k.upper().replace('-', '_')}"] = v
    status_holder = {}

    def start_response(status, resp_headers, exc_info=None):
        status_holder["status"] = status
        status_holder["headers"] = resp_headers

    chunks = list(app(environ, start_response))
    payload = b"".join(chunks).decode("utf-8", errors="replace")
    return status_holder["status"], payload


class TestUpdatesConfig(unittest.TestCase):
    def test_default_config_contains_whats_new_and_updates_keys(self):
        self.assertIn("last_seen_version", DEFAULT_CONFIG["ui"])
        self.assertEqual(DEFAULT_CONFIG["ui"]["last_seen_version"], "")
        self.assertIn("updates", DEFAULT_CONFIG)
        self.assertEqual(
            DEFAULT_CONFIG["updates"],
            {"check_on_startup": True, "skipped_version": ""},
        )

    def test_merge_preserves_and_normalizes_updates_config(self):
        merged = _merge(DEFAULT_CONFIG, {"updates": {"check_on_startup": False, "skipped_version": "3.5.0"}})
        self.assertFalse(merged["updates"]["check_on_startup"])
        self.assertEqual(merged["updates"]["skipped_version"], "3.5.0")

        legacy = _merge(DEFAULT_CONFIG, {"ui": {"font_size": 14}})
        self.assertEqual(legacy["ui"]["last_seen_version"], "")
        self.assertTrue(legacy["updates"]["check_on_startup"])
        self.assertEqual(legacy["updates"]["skipped_version"], "")


class TestUpdatesService(unittest.TestCase):
    def test_should_show_whats_new_fresh_and_upgrade(self):
        from app.updates import should_show_whats_new

        # Fresh install -> show
        self.assertTrue(should_show_whats_new("3.4.0", ""))
        # Upgrade -> show
        self.assertTrue(should_show_whats_new("3.4.0", "3.1.1"))
        self.assertTrue(should_show_whats_new("3.4.0", "v3.3.0"))
        # Already seen current version -> do not show
        self.assertFalse(should_show_whats_new("3.4.0", "3.4.0"))
        self.assertFalse(should_show_whats_new("3.4.0", "v3.4.0"))
        # Downgrade / older build than seen -> do not show
        self.assertFalse(should_show_whats_new("3.1.1", "3.4.0"))

    def test_render_release_notes_html_sanitizes_xss_and_formats_markdown(self):
        from app.updates import render_release_notes_html

        md = (
            "# NewsAlerts v3.4.0\n\n"
            "## Key Features\n"
            "- Added **What's New** modal with `config.json` persistence\n"
            "- Visit [Download Hub](https://mlgitdev.github.io/NewsAlerts/download)\n"
            "- Bad link [Click](javascript:alert(1))\n"
            "- Raw script <script>alert('xss')</script> & <img src=x onerror=alert(1)>\n"
        )
        rendered = render_release_notes_html(md)
        self.assertIn("<strong>What&#x27;s New</strong>", rendered)
        self.assertIn("<code>config.json</code>", rendered)
        self.assertIn('href="https://mlgitdev.github.io/NewsAlerts/download"', rendered)
        self.assertNotIn("javascript:alert", rendered)
        self.assertNotIn("<script>", rendered)
        self.assertNotIn("onerror=", rendered)

    def test_check_for_update_newer_and_skipped_semantics(self):
        from app.updates import DOWNLOAD_PAGE_URL, UpdateService

        svc = UpdateService(cache_ttl_sec=600)
        fake_resp = MagicMock()
        fake_resp.status_code = 200
        fake_resp.json.return_value = {
            "tag_name": "v3.5.0",
            "name": "NewsAlerts v3.5.0",
            "html_url": "https://github.com/mlgitdev/NewsAlerts/releases/tag/v3.5.0",
            "published_at": "2026-12-15T12:00:00Z",
            "body": "## Highlights\n- Faster scanner",
            "draft": False,
            "prerelease": False,
        }

        with patch("app.updates.requests.get", return_value=fake_resp) as mock_get:
            # First check: unskipped newer release -> notify
            res = svc.check_for_update("3.4.0", skipped_version="")
            self.assertTrue(res["ok"])
            self.assertTrue(res["update_available"])
            self.assertFalse(res["skipped"])
            self.assertTrue(res["should_notify"])
            self.assertEqual(res["latest_version"], "3.5.0")
            self.assertEqual(res["download_url"], DOWNLOAD_PAGE_URL)
            self.assertEqual(mock_get.call_count, 1)

            # Cached check with skipped_version="3.5.0":
            # Startup popup suppressed (should_notify=False), but About tab still sees update_available=True & skipped=True
            res_skip = svc.check_for_update("3.4.0", skipped_version="3.5.0")
            self.assertTrue(res_skip["ok"])
            self.assertTrue(res_skip["update_available"])
            self.assertTrue(res_skip["skipped"])
            self.assertFalse(res_skip["should_notify"])
            self.assertEqual(mock_get.call_count, 1)  # served from cache

            # Force refresh bypasses cache
            res_force = svc.check_for_update("3.4.0", skipped_version="3.5.0", force=True)
            self.assertTrue(res_force["ok"])
            self.assertEqual(mock_get.call_count, 2)

            # Current >= latest -> no update
            res_same = svc.check_for_update("3.5.0", skipped_version="")
            self.assertTrue(res_same["ok"])
            self.assertFalse(res_same["update_available"])
            self.assertFalse(res_same["should_notify"])

    def test_check_for_update_offline_degrades_gracefully(self):
        from app.updates import UpdateService

        svc = UpdateService()
        with patch("app.updates.requests.get", side_effect=OSError("offline")):
            res = svc.check_for_update("3.4.0")
        self.assertFalse(res["ok"])
        self.assertFalse(res["update_available"])
        self.assertFalse(res["should_notify"])
        self.assertTrue(res["error"])


class TestUpdatesServerRoutes(unittest.TestCase):
    def _make_stub_api(self):
        api = MagicMock()
        api.get_whats_new.return_value = {
            "version": "3.4.0",
            "tag": "v3.4.0",
            "should_show": True,
            "html": "<p>Notes</p>",
        }
        api.mark_whats_new_seen.return_value = {"ok": True, "last_seen_version": "3.4.0"}
        api.check_update.return_value = {
            "ok": True,
            "current_version": "3.4.0",
            "latest_version": "3.5.0",
            "update_available": True,
            "skipped": False,
            "should_notify": True,
            "download_url": "https://mlgitdev.github.io/NewsAlerts/download",
        }
        api.skip_update_version.return_value = {"ok": True, "skipped_version": "3.5.0"}
        return api

    def test_get_and_post_update_routes_and_csrf_guard(self):
        api = self._make_stub_api()
        wsgi = make_app(api, REPO_ROOT / "web")

        status, body = _wsgi_request(wsgi, "GET", "/api/whats_new")
        self.assertTrue(status.startswith("200"))
        self.assertTrue(json.loads(body)["should_show"])

        status, body = _wsgi_request(wsgi, "GET", "/api/check_update", query="force=1")
        self.assertTrue(status.startswith("200"))
        self.assertEqual(json.loads(body)["latest_version"], "3.5.0")
        api.check_update.assert_called_with(force=True)

        status, body = _wsgi_request(
            wsgi, "POST", "/api/mark_whats_new_seen", body={"version": "3.4.0"},
            headers={"Origin": "http://127.0.0.1:49281"},
        )
        self.assertTrue(status.startswith("200"))
        self.assertTrue(json.loads(body)["ok"])

        status, body = _wsgi_request(
            wsgi, "POST", "/api/skip_update_version", body={"version": "3.5.0"},
            headers={"Origin": "http://127.0.0.1:49281"},
        )
        self.assertTrue(status.startswith("200"))
        api.skip_update_version.assert_called_with("3.5.0")

        # Cross-origin POST must be blocked by CSRF hook
        status, _ = _wsgi_request(
            wsgi, "POST", "/api/skip_update_version", body={"version": "3.5.0"},
            headers={"Origin": "https://evil.example"},
        )
        self.assertTrue(status.startswith("403"))


class TestDownloadHubAndPackaging(unittest.TestCase):
    def test_pyinstaller_spec_bundles_release_notes(self):
        spec_text = (REPO_ROOT / "NewsAlerts.spec").read_text(encoding="utf-8")
        self.assertIn("('docs/releases', 'docs/releases')", spec_text)

    def test_github_pages_download_hub_exists_with_permalink_and_assets(self):
        dl_page = REPO_ROOT / "docs" / "download.md"
        self.assertTrue(dl_page.is_file(), "docs/download.md must exist for GitHub Pages Download Hub")
        text = dl_page.read_text(encoding="utf-8")
        self.assertIn("permalink: /download/", text)
        self.assertIn("NewsAlerts-Windows-x64.zip", text)
        self.assertIn("NewsAlerts-macOS-arm64.dmg", text)
        self.assertIn("NewsAlerts-Linux-x64.tar.gz", text)
        self.assertIn("api.github.com/repos/mlgitdev/NewsAlerts/releases/latest", text)

    def test_readme_links_to_download_hub(self):
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://mlgitdev.github.io/NewsAlerts/download", readme)

    def test_version_and_footer_and_release_notes_parity(self):
        from app.version import SemVer
        ver = (REPO_ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertGreaterEqual(SemVer.parse(ver), SemVer.parse("3.4.0"))
        footer = (REPO_ROOT / "docs" / "wiki" / "_Footer.md").read_text(encoding="utf-8")
        self.assertIn(f"v{ver}", footer)
        rel_notes = REPO_ROOT / "docs" / "releases" / f"v{ver}.md"
        self.assertTrue(rel_notes.is_file(), f"Missing release notes {rel_notes}")


if __name__ == "__main__":
    unittest.main()
