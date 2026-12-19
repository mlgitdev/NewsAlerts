"""Unit tests for scripts/snapshot_downloads.py and download-metrics.yml workflow."""
from __future__ import annotations

import csv
import datetime as dt
import importlib.util
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = ROOT / "scripts" / "snapshot_downloads.py"
WORKFLOW_PATH = ROOT / ".github" / "workflows" / "download-metrics.yml"
README_PATH = ROOT / "README.md"


def _load_module():
    spec = importlib.util.spec_from_file_location("snapshot_downloads", SCRIPT_PATH)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


class TestSnapshotDownloads(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = _load_module()

    def test_categorize_asset_covers_all_release_artifact_types(self):
        cases = {
            "NewsAlerts-Setup-v3.5.0.exe": "windows_setup",
            "NewsAlerts-Windows-x64.zip": "windows_portable",
            "NewsAlerts-macOS-arm64.dmg": "macos_dmg",
            "NewsAlerts-macOS-arm64.tar.gz": "macos_tar",
            "NewsAlerts-Linux-x64.tar.gz": "linux_tar",
            "ReleaseNotes-v3.5.0.md": "release_notes",
            "checksums.txt": "other",
        }
        for filename, expected in cases.items():
            self.assertEqual(self.mod.categorize_asset(filename), expected, filename)

    def test_fetch_all_releases_follows_pagination_link_header(self):
        page1 = [{"tag_name": "v2.0.0", "assets": []}]
        page2 = [{"tag_name": "v1.0.0", "assets": []}]
        seen_urls: List[str] = []

        def fake_get(url: str, token: str) -> Tuple[Any, Dict[str, str]]:
            seen_urls.append(url)
            if url.endswith("&page=1"):
                return page1, {"link": '<https://api.github.com/repos/o/r/releases?per_page=100&page=2>; rel="next"'}
            return page2, {}

        out = self.mod.fetch_all_releases("o/r", token="tok", get_json=fake_get)
        self.assertEqual([r["tag_name"] for r in out], ["v2.0.0", "v1.0.0"])
        self.assertEqual(len(seen_urls), 2)

    def test_multi_day_deltas_same_day_idempotency_and_traffic_403_handling(self):
        day1_releases = [
            {
                "tag_name": "v3.5.0",
                "published_at": "2026-12-14T10:00:00Z",
                "draft": False,
                "assets": [
                    {"name": "NewsAlerts-Setup-v3.5.0.exe", "download_count": 2},
                    {"name": "NewsAlerts-Windows-x64.zip", "download_count": 1},
                    {"name": "ReleaseNotes-v3.5.0.md", "download_count": 1},
                ],
            },
            {
                "tag_name": "v3.6.0-draft",
                "published_at": "2026-12-14T11:00:00Z",
                "draft": True,
                "assets": [{"name": "NewsAlerts-Setup-v3.6.0.exe", "download_count": 99}],
            },
        ]
        day2_releases_run1 = [
            {
                "tag_name": "v3.5.0",
                "published_at": "2026-12-14T10:00:00Z",
                "draft": False,
                "assets": [
                    {"name": "NewsAlerts-Setup-v3.5.0.exe", "download_count": 5},
                    {"name": "NewsAlerts-Windows-x64.zip", "download_count": 2},
                    {"name": "ReleaseNotes-v3.5.0.md", "download_count": 1},
                ],
            },
        ]
        day2_releases_run2 = [
            {
                "tag_name": "v3.5.0",
                "published_at": "2026-12-14T10:00:00Z",
                "draft": False,
                "assets": [
                    {"name": "NewsAlerts-Setup-v3.5.0.exe", "download_count": 7},
                    {"name": "NewsAlerts-Windows-x64.zip", "download_count": 2},
                    {"name": "ReleaseNotes-v3.5.0.md", "download_count": 1},
                ],
            },
            {
                "tag_name": "v3.6.0",
                "published_at": "2026-12-15T08:00:00Z",
                "draft": False,
                "assets": [
                    {"name": "NewsAlerts-Linux-x64.tar.gz", "download_count": 3},
                ],
            },
        ]

        state = {
            "releases": day1_releases,
            "stars": 5,
            "traffic_forbidden": True,
            "views_payload": {
                "count": 40,
                "uniques": 12,
                "views": [
                    {"timestamp": "2026-12-01T00:00:00Z", "count": 15, "uniques": 5},
                    {"timestamp": "2026-12-14T00:00:00Z", "count": 25, "uniques": 8},
                ],
            },
            "clones_payload": {
                "count": 100,
                "uniques": 20,
                "clones": [
                    {"timestamp": "2026-12-01T00:00:00Z", "count": 30, "uniques": 6},
                    {"timestamp": "2026-12-14T00:00:00Z", "count": 70, "uniques": 15},
                ],
            },
        }

        def fake_get(url: str, token: str) -> Tuple[Any, Dict[str, str]]:
            if "/releases" in url:
                return state["releases"], {}
            if "/traffic/" in url:
                if state["traffic_forbidden"]:
                    raise urllib.error.HTTPError(url, 403, "Forbidden", hdrs=None, fp=None)
                if url.endswith("/views"):
                    return state["views_payload"], {}
                return state["clones_payload"], {}
            return {"stargazers_count": state["stars"], "forks_count": 1}, {}

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "metrics"
            summary = Path(tmp) / "summary.md"

            # Day 1 baseline (traffic 403 -> graceful blank)
            p1 = self.mod.collect_and_persist_snapshot(
                "mlgitdev/NewsAlerts",
                out_dir,
                releases_token="t",
                now_utc=dt.datetime(2026, 12, 14, 0, 15, tzinfo=dt.timezone.utc),
                summary_file=summary,
                get_json=fake_get,
            )
            self.assertEqual(p1["summary"]["releases_count"], 1)  # draft excluded
            self.assertEqual(p1["summary"]["total_downloads"], 4)
            self.assertEqual(p1["summary"]["binary_downloads"], 3)
            self.assertEqual(p1["summary"]["delta_total"], 0)
            self.assertIsNone(p1["summary"]["views_14d"])
            self.assertIsNone(p1["summary"]["cumulative_views"])

            # Day 2 first run (traffic enabled -> builds permanent traffic-daily.csv)
            state["releases"] = day2_releases_run1
            state["stars"] = 6
            state["traffic_forbidden"] = False
            p2a = self.mod.collect_and_persist_snapshot(
                "mlgitdev/NewsAlerts",
                out_dir,
                releases_token="t",
                now_utc=dt.datetime(2026, 12, 15, 0, 15, tzinfo=dt.timezone.utc),
                get_json=fake_get,
            )
            self.assertEqual(p2a["summary"]["total_downloads"], 8)
            self.assertEqual(p2a["summary"]["delta_total"], 4)
            self.assertEqual(p2a["summary"]["binary_downloads"], 7)
            self.assertEqual(p2a["summary"]["delta_binary"], 4)
            self.assertEqual(p2a["summary"]["views_14d"], 40)
            self.assertEqual(p2a["summary"]["cumulative_views"], 40)
            self.assertEqual(p2a["summary"]["cumulative_clones"], 100)
            self.assertEqual(p2a["summary"]["traffic_tracked_days"], 2)

            # Day 2 second run (same UTC date -> replaces Day 2 row, delta still vs Day 1!)
            state["releases"] = day2_releases_run2
            p2b = self.mod.collect_and_persist_snapshot(
                "mlgitdev/NewsAlerts",
                out_dir,
                releases_token="t",
                now_utc=dt.datetime(2026, 12, 15, 18, 0, tzinfo=dt.timezone.utc),
                get_json=fake_get,
            )
            self.assertEqual(p2b["summary"]["releases_count"], 2)
            self.assertEqual(p2b["summary"]["total_downloads"], 13)
            self.assertEqual(p2b["summary"]["delta_total"], 9)  # 13 - 4
            self.assertEqual(p2b["summary"]["binary_downloads"], 12)
            self.assertEqual(p2b["summary"]["delta_binary"], 9)  # 12 - 3

            # Rolling window 20 days later: 2026-12-01 dropped from GitHub's 14-day API,
            # but MUST remain summed in cumulative_views / cumulative_clones!
            state["views_payload"] = {
                "count": 10,
                "uniques": 4,
                "views": [{"timestamp": "2027-01-04T00:00:00Z", "count": 10, "uniques": 4}],
            }
            state["clones_payload"] = {
                "count": 20,
                "uniques": 5,
                "clones": [{"timestamp": "2027-01-04T00:00:00Z", "count": 20, "uniques": 5}],
            }
            p3 = self.mod.collect_and_persist_snapshot(
                "mlgitdev/NewsAlerts",
                out_dir,
                releases_token="t",
                now_utc=dt.datetime(2027, 1, 4, 0, 15, tzinfo=dt.timezone.utc),
                get_json=fake_get,
            )
            self.assertEqual(p3["summary"]["cumulative_views"], 50)  # 15 + 25 + 10
            self.assertEqual(p3["summary"]["cumulative_clones"], 120)  # 30 + 70 + 20
            self.assertEqual(p3["summary"]["traffic_tracked_days"], 3)
            self.assertEqual(p3["traffic_since"], "2026-12-01")

            # Subsequent 403 on traffic MUST preserve existing cumulative traffic history!
            state["traffic_forbidden"] = True
            p4 = self.mod.collect_and_persist_snapshot(
                "mlgitdev/NewsAlerts",
                out_dir,
                releases_token="t",
                now_utc=dt.datetime(2027, 1, 5, 0, 15, tzinfo=dt.timezone.utc),
                get_json=fake_get,
            )
            self.assertEqual(p4["summary"]["cumulative_views"], 50)
            self.assertEqual(p4["summary"]["cumulative_clones"], 120)
            self.assertEqual(p4["summary"]["traffic_tracked_days"], 3)

            # Verify CSV row counts (strictly 4 daily rows, no duplicate 2026-12-15)
            with (out_dir / "downloads-daily.csv").open("r", encoding="utf-8", newline="") as fh:
                daily_rows = list(csv.DictReader(fh))
            self.assertEqual(
                [r["date_utc"] for r in daily_rows],
                ["2026-12-14", "2026-12-15", "2027-01-04", "2027-01-05"],
            )
            self.assertEqual(daily_rows[1]["delta_total"], "9")
            self.assertEqual(daily_rows[1]["linux_tar"], "3")

            with (out_dir / "traffic-daily.csv").open("r", encoding="utf-8", newline="") as fh:
                traffic_rows = list(csv.DictReader(fh))
            self.assertEqual([r["date_utc"] for r in traffic_rows], ["2026-12-01", "2026-12-14", "2027-01-04"])

            # Verify JSON & Markdown outputs
            latest_json = json.loads((out_dir / "downloads-latest.json").read_text(encoding="utf-8"))
            self.assertEqual(latest_json["summary"]["total_downloads"], 13)
            readme_text = (out_dir / "README.md").read_text(encoding="utf-8")
            self.assertIn("Release Download Metrics", readme_text)
            self.assertIn("Cumulative Page Views", readme_text)
            self.assertTrue(summary.is_file())

    def test_readme_marker_injection_updates_only_when_metrics_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            readme = Path(tmp) / "README.md"
            readme.write_text(
                "# Header\n\n<!-- DOWNLOAD_ANALYTICS:START -->\nold\n<!-- DOWNLOAD_ANALYTICS:END -->\n\n# Footer\n",
                encoding="utf-8",
            )
            row = {
                "releases_count": 34,
                "total_downloads": 195,
                "binary_downloads": 165,
                "delta_total": 0,
                "delta_binary": 0,
                "windows_setup": 36,
                "windows_portable": 39,
                "macos_dmg": 19,
                "macos_tar": 33,
                "linux_tar": 38,
                "release_notes": 30,
                "other": 0,
                "stars": 5,
                "forks": 0,
                "views_14d": 33,
                "views_14d_uniques": 16,
                "clones_14d": 901,
                "clones_14d_uniques": 255,
                "cumulative_views": 33,
                "cumulative_clones": 901,
                "traffic_tracked_days": 14,
            }
            block_day1 = self.mod.build_readme_analytics_block("mlgitdev/NewsAlerts", "2026-12-14", row, "2026-11-30")
            self.assertTrue(self.mod.update_readme_file(readme, block_day1))
            text1 = readme.read_text(encoding="utf-8")
            self.assertIn("# Header", text1)
            self.assertIn("# Footer", text1)
            self.assertIn("**195**", text1)
            self.assertIn("Cumulative Page Views *(since 2026-11-30, 14d)*", text1)
            # Kramdown requires blank lines around marker comments and HTML <table> inside <details>
            self.assertIn("<!-- DOWNLOAD_ANALYTICS:START -->\n\n| Metric |", text1)
            self.assertIn("<table>", text1)
            self.assertIn("<td>Windows Setup (.exe)</td>", text1)

            # Same numbers on next day -> MUST suppress no-op timestamp-only rewrite!
            block_day2_same = self.mod.build_readme_analytics_block("mlgitdev/NewsAlerts", "2026-12-15", row, "2026-11-30")
            self.assertFalse(self.mod.update_readme_file(readme, block_day2_same))
            self.assertEqual(readme.read_text(encoding="utf-8"), text1)

            # Any metric changes -> updates both table and date stamp
            row_changed = dict(row, total_downloads=196, binary_downloads=166, delta_total=1, delta_binary=1)
            block_day2_changed = self.mod.build_readme_analytics_block("mlgitdev/NewsAlerts", "2026-12-15", row_changed, "2026-11-30")
            self.assertTrue(self.mod.update_readme_file(readme, block_day2_changed))
            text2 = readme.read_text(encoding="utf-8")
            self.assertIn("**196**", text2)
            self.assertIn("`2026-12-15`", text2)

    def test_readme_missing_markers_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            readme = Path(tmp) / "README.md"
            readme.write_text("# No markers here\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.mod.update_readme_file(readme, "content")

    def test_invalid_repo_name_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                self.mod.collect_and_persist_snapshot("https://evil.example/a/b", Path(tmp))

    def test_repo_readme_has_download_analytics_markers_and_workflow_wired(self):
        readme = README_PATH.read_text(encoding="utf-8")
        self.assertIn(self.mod.README_START_MARKER, readme)
        self.assertIn(self.mod.README_END_MARKER, readme)
        self.assertLess(
            readme.index(self.mod.README_START_MARKER),
            readme.index(self.mod.README_END_MARKER),
        )
        wf = WORKFLOW_PATH.read_text(encoding="utf-8")
        self.assertIn("schedule:", wf)
        self.assertIn("workflow_dispatch:", wf)
        self.assertIn("scripts/snapshot_downloads.py", wf)
        self.assertIn("--readme-file repo/README.md", wf)
        self.assertIn("traffic-daily.csv", wf)
        self.assertIn("refs/heads/metrics", wf)
        self.assertIn("pull-requests: write", wf)
        self.assertIn("chore/readme-download-metrics", wf)
        self.assertIn("gh pr create", wf)
        self.assertNotIn("refs/heads/main", wf)
        self.assertNotIn("--auto", wf)

    def test_workflows_resolve_remote_lease_and_check_open_pr_only(self):
        # Shallow checkouts have no remote-tracking ref for rolling PR branches,
        # so bare `git push --force-with-lease` fails with `(stale info)`.
        # Also `gh pr view <branch>` matches closed/merged PRs instead of only open PRs.
        for rel in (
            Path(".github/workflows/download-metrics.yml"),
            Path(".github/workflows/release.yml"),
        ):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("git ls-remote --heads origin", text, f"{rel} must resolve remote branch SHA")
            self.assertIn('--force-with-lease="refs/heads/${BRANCH}:${REMOTE_SHA}"', text, f"{rel} must pass explicit lease SHA")
            self.assertNotIn("git push --force-with-lease origin ", text, f"{rel} must not use bare --force-with-lease on shallow checkout")
            self.assertIn('gh pr list --head "${BRANCH}" --state open', text, f"{rel} must check only open PRs")
            self.assertNotIn('gh pr view "${BRANCH}"', text, f"{rel} must not use gh pr view which matches closed/merged PRs")


if __name__ == "__main__":
    unittest.main()
