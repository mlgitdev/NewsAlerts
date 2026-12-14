#!/usr/bin/env python3
"""Snapshot GitHub Release asset download metrics into time-series CSV/JSON/Markdown.

Designed for zero-dependency execution on Python 3.11+ (stdlib only) inside a
scheduled GitHub Actions workflow or locally. Persists idempotent daily rows so
re-running on the same UTC date updates that day's snapshot without duplicating
entries or corrupting deltas.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

API_ROOT = "https://api.github.com"
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
NEXT_LINK_RE = re.compile(r'<([^>]+)>;\s*rel="next"')
MAX_PAGES = 100

CATEGORIES = (
    "windows_setup",
    "windows_portable",
    "macos_dmg",
    "macos_tar",
    "linux_tar",
    "release_notes",
    "other",
)

CATEGORY_LABELS = {
    "windows_setup": "Windows Setup (.exe)",
    "windows_portable": "Windows Portable (.zip)",
    "macos_dmg": "macOS Installer (.dmg)",
    "macos_tar": "macOS Archive (.tar.gz)",
    "linux_tar": "Linux Archive (.tar.gz)",
    "release_notes": "Release Notes (.md)",
    "other": "Other Assets",
}

DAILY_COLUMNS = (
    "date_utc",
    "releases_count",
    "total_downloads",
    "binary_downloads",
    "delta_total",
    "delta_binary",
    "windows_setup",
    "windows_portable",
    "macos_dmg",
    "macos_tar",
    "linux_tar",
    "release_notes",
    "other",
    "stars",
    "forks",
    "views_14d",
    "views_14d_uniques",
    "clones_14d",
    "clones_14d_uniques",
)

ASSET_COLUMNS = (
    "date_utc",
    "tag",
    "published_date",
    "asset",
    "category",
    "downloads",
    "delta",
)


def categorize_asset(name: str) -> str:
    """Map a release asset filename to a stable platform/artifact category."""
    if re.search(r"Setup.*\.exe$", name, re.IGNORECASE):
        return "windows_setup"
    if re.search(r"Windows.*\.zip$", name, re.IGNORECASE):
        return "windows_portable"
    if re.search(r"macOS.*\.dmg$", name, re.IGNORECASE):
        return "macos_dmg"
    if re.search(r"macOS.*\.tar\.gz$", name, re.IGNORECASE):
        return "macos_tar"
    if re.search(r"Linux.*\.tar\.gz$", name, re.IGNORECASE):
        return "linux_tar"
    if re.search(r"ReleaseNotes.*\.md$", name, re.IGNORECASE):
        return "release_notes"
    return "other"


def _parse_next_link(link_header: str) -> Optional[str]:
    if not link_header:
        return None
    m = NEXT_LINK_RE.search(link_header)
    if not m:
        return None
    next_url = m.group(1).strip()
    if not next_url.startswith(API_ROOT + "/"):
        return None
    return next_url


def _resolve_token(env_names: Iterable[str], allow_gh_cli: bool = True) -> str:
    for name in env_names:
        val = os.environ.get(name, "").strip()
        if val:
            return val
    if allow_gh_cli:
        try:
            proc = subprocess.run(
                ["gh", "auth", "token"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                return proc.stdout.strip()
        except OSError:
            pass
    return ""


def http_get_json(url: str, token: str = "", timeout: int = 30) -> Tuple[Any, Dict[str, str]]:
    """Perform a GitHub REST API GET request and return (parsed_json, lowercased_headers)."""
    if not url.startswith(API_ROOT + "/"):
        raise ValueError(f"Refusing non-GitHub API URL: {url}")
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "NewsAlerts-Download-Metrics-Snapshot",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        resp_headers = {k.lower(): v for k, v in resp.headers.items()}
    return json.loads(raw), resp_headers


def fetch_all_releases(
    repo: str,
    token: str = "",
    get_json: Callable[[str, str], Tuple[Any, Dict[str, str]]] = http_get_json,
) -> List[Dict[str, Any]]:
    """Fetch all GitHub releases across paginated API responses."""
    url: Optional[str] = f"{API_ROOT}/repos/{repo}/releases?per_page=100&page=1"
    releases: List[Dict[str, Any]] = []
    pages = 0
    while url and pages < MAX_PAGES:
        pages += 1
        data, headers = get_json(url, token)
        if not isinstance(data, list):
            raise RuntimeError(f"Expected list from releases API, got {type(data).__name__}")
        releases.extend(data)
        if not data:
            break
        url = _parse_next_link(headers.get("link", ""))
    return releases


def fetch_repo_info(
    repo: str,
    token: str = "",
    get_json: Callable[[str, str], Tuple[Any, Dict[str, str]]] = http_get_json,
) -> Dict[str, int]:
    """Fetch basic repository counters (stars, forks)."""
    data, _ = get_json(f"{API_ROOT}/repos/{repo}", token)
    return {
        "stars": int(data.get("stargazers_count", 0) or 0),
        "forks": int(data.get("forks_count", 0) or 0),
    }


def fetch_optional_traffic(
    repo: str,
    token: str = "",
    get_json: Callable[[str, str], Tuple[Any, Dict[str, str]]] = http_get_json,
) -> Dict[str, Optional[int]]:
    """Fetch rolling 14-day traffic if token has permission; return None fields on 401/403/404."""
    result: Dict[str, Optional[int]] = {
        "views_14d": None,
        "views_14d_uniques": None,
        "clones_14d": None,
        "clones_14d_uniques": None,
    }
    if not token:
        return result
    for endpoint, count_key, uniq_key in (
        ("views", "views_14d", "views_14d_uniques"),
        ("clones", "clones_14d", "clones_14d_uniques"),
    ):
        try:
            data, _ = get_json(f"{API_ROOT}/repos/{repo}/traffic/{endpoint}", token)
            if isinstance(data, dict):
                result[count_key] = int(data.get("count", 0) or 0)
                result[uniq_key] = int(data.get("uniques", 0) or 0)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403, 404):
                continue
            raise
    return result


def _atomic_write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    tmp_path.write_text(content, encoding="utf-8", newline="\n")
    os.replace(tmp_path, path)


def _read_csv_rows(path: Path) -> List[Dict[str, str]]:
    if not path.is_file():
        return []
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _atomic_write_csv(path: Path, fieldnames: Tuple[str, ...], rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    with tmp_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("" if row.get(k) is None else row.get(k)) for k in fieldnames})
    os.replace(tmp_path, path)


def _fmt_delta(val: int) -> str:
    if val > 0:
        return f"+{val}"
    return str(val)


def build_markdown_report(
    repo: str,
    snapshot_utc: str,
    daily_rows: List[Dict[str, Any]],
    latest_releases: List[Dict[str, Any]],
    latest_row: Dict[str, Any],
) -> str:
    """Render a concise Markdown dashboard for both the metrics branch README and Actions Job Summary."""
    lines: List[str] = [
        f"# Release Download Metrics — `{repo}`",
        "",
        f"> Last snapshot: `{snapshot_utc}` (UTC) · Automated via GitHub Releases API (`download_count`).",
        "> Note: GitHub does not track `Code > Download ZIP` or auto-generated release source archives.",
        "",
        "## Latest Summary",
        "",
        "| Metric | Value | Change vs. Prior Snapshot |",
        "|---|---:|---:|",
        f"| Releases | {latest_row['releases_count']} | — |",
        f"| Total Asset Downloads | **{latest_row['total_downloads']}** | {_fmt_delta(int(latest_row['delta_total']))} |",
        f"| Binary/Installer Downloads (excl. `.md`) | **{latest_row['binary_downloads']}** | {_fmt_delta(int(latest_row['delta_binary']))} |",
        f"| Stars / Forks | {latest_row['stars']} / {latest_row['forks']} | — |",
    ]
    if latest_row.get("views_14d") not in (None, ""):
        lines.append(
            f"| 14-Day Page Views (Total / Unique) | {latest_row['views_14d']} / {latest_row['views_14d_uniques']} | — |"
        )
    if latest_row.get("clones_14d") not in (None, ""):
        lines.append(
            f"| 14-Day Git Clones (Total / Unique) | {latest_row['clones_14d']} / {latest_row['clones_14d_uniques']} | — |"
        )

    lines.extend([
        "",
        "## Downloads by Asset Type",
        "",
        "| Asset Category | Cumulative Downloads |",
        "|---|---:|",
    ])
    for cat in CATEGORIES:
        count = int(latest_row.get(cat, 0) or 0)
        if count > 0 or cat != "other":
            lines.append(f"| {CATEGORY_LABELS[cat]} | {count} |")

    lines.extend([
        "",
        "## Recent Daily Snapshots (Last 30)",
        "",
        "| Date (UTC) | Releases | Total | Delta | Binaries | Binary Delta | Stars |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for row in reversed(daily_rows[-30:]):
        lines.append(
            f"| {row['date_utc']} | {row['releases_count']} | {row['total_downloads']} | "
            f"{_fmt_delta(int(row['delta_total']))} | {row['binary_downloads']} | "
            f"{_fmt_delta(int(row['delta_binary']))} | {row['stars']} |"
        )

    lines.extend([
        "",
        "## Top Releases by Asset Downloads",
        "",
        "| Release | Published | Total Downloads | Delta | Assets |",
        "|---|---|---:|---:|---:|",
    ])
    top_releases = sorted(
        latest_releases,
        key=lambda r: (r["total_downloads"], r["published_date"], r["tag"]),
        reverse=True,
    )[:15]
    for rel in top_releases:
        lines.append(
            f"| `{rel['tag']}` | {rel['published_date']} | {rel['total_downloads']} | "
            f"{_fmt_delta(rel['delta'])} | {len(rel['assets'])} |"
        )

    lines.append("")
    return "\n".join(lines)


def collect_and_persist_snapshot(
    repo: str,
    output_dir: Path,
    *,
    releases_token: str = "",
    traffic_token: str = "",
    now_utc: Optional[dt.datetime] = None,
    summary_file: Optional[Path] = None,
    get_json: Callable[[str, str], Tuple[Any, Dict[str, str]]] = http_get_json,
) -> Dict[str, Any]:
    """Fetch current metrics, merge idempotently with historical CSVs, and write outputs."""
    if not REPO_RE.match(repo):
        raise ValueError(f"Invalid repository format (expected owner/repo): {repo!r}")

    ts = now_utc or dt.datetime.now(dt.timezone.utc)
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=dt.timezone.utc)
    else:
        ts = ts.astimezone(dt.timezone.utc)
    date_utc = ts.strftime("%Y-%m-%d")
    snapshot_iso = ts.strftime("%Y-%m-%dT%H:%M:%SZ")

    releases_raw = fetch_all_releases(repo, token=releases_token, get_json=get_json)
    repo_info = fetch_repo_info(repo, token=releases_token, get_json=get_json)
    traffic = fetch_optional_traffic(repo, token=traffic_token or releases_token, get_json=get_json)

    daily_path = output_dir / "downloads-daily.csv"
    assets_path = output_dir / "downloads-assets.csv"
    latest_json_path = output_dir / "downloads-latest.json"
    readme_path = output_dir / "README.md"

    existing_daily = _read_csv_rows(daily_path)
    existing_assets = _read_csv_rows(assets_path)

    # Identify most recent prior snapshot date strictly earlier than today (idempotent on re-run)
    prior_daily_rows = [r for r in existing_daily if r.get("date_utc", "") < date_utc]
    prior_daily_rows.sort(key=lambda r: r.get("date_utc", ""))
    prev_daily = prior_daily_rows[-1] if prior_daily_rows else None
    has_prior_snapshot = prev_daily is not None

    # Build lookup of most recent earlier download_count per (tag, asset)
    prev_asset_counts: Dict[Tuple[str, str], int] = {}
    prior_asset_rows = [r for r in existing_assets if r.get("date_utc", "") < date_utc]
    prior_asset_rows.sort(key=lambda r: r.get("date_utc", ""))
    for row in prior_asset_rows:
        key = (row.get("tag", ""), row.get("asset", ""))
        try:
            prev_asset_counts[key] = int(row.get("downloads", 0) or 0)
        except ValueError:
            prev_asset_counts[key] = 0

    category_totals: Dict[str, int] = {c: 0 for c in CATEGORIES}
    total_downloads = 0
    binary_downloads = 0
    today_asset_rows: List[Dict[str, Any]] = []
    latest_releases_summary: List[Dict[str, Any]] = []

    for rel in releases_raw:
        if rel.get("draft"):
            continue
        tag = str(rel.get("tag_name") or rel.get("name") or "unknown")
        pub_raw = str(rel.get("published_at") or rel.get("created_at") or "")
        pub_date = pub_raw.split("T", 1)[0] if pub_raw else ""

        rel_total = 0
        rel_delta = 0
        rel_assets_json: List[Dict[str, Any]] = []

        for asset in rel.get("assets") or []:
            asset_name = str(asset.get("name") or "")
            count = int(asset.get("download_count", 0) or 0)
            cat = categorize_asset(asset_name)
            category_totals[cat] += count
            total_downloads += count
            if cat != "release_notes":
                binary_downloads += count
            rel_total += count

            if has_prior_snapshot:
                prev_c = prev_asset_counts.get((tag, asset_name), 0)
                asset_delta = count - prev_c
            else:
                asset_delta = 0
            rel_delta += asset_delta

            today_asset_rows.append({
                "date_utc": date_utc,
                "tag": tag,
                "published_date": pub_date,
                "asset": asset_name,
                "category": cat,
                "downloads": count,
                "delta": asset_delta,
            })
            rel_assets_json.append({
                "name": asset_name,
                "category": cat,
                "downloads": count,
                "delta": asset_delta,
            })

        rel_assets_json.sort(key=lambda a: a["name"])
        latest_releases_summary.append({
            "tag": tag,
            "published_date": pub_date,
            "total_downloads": rel_total,
            "delta": rel_delta,
            "assets": rel_assets_json,
        })

    if prev_daily is not None:
        delta_total = total_downloads - int(prev_daily.get("total_downloads", 0) or 0)
        delta_binary = binary_downloads - int(prev_daily.get("binary_downloads", 0) or 0)
    else:
        delta_total = 0
        delta_binary = 0

    latest_daily_row: Dict[str, Any] = {
        "date_utc": date_utc,
        "releases_count": len(latest_releases_summary),
        "total_downloads": total_downloads,
        "binary_downloads": binary_downloads,
        "delta_total": delta_total,
        "delta_binary": delta_binary,
        **category_totals,
        "stars": repo_info["stars"],
        "forks": repo_info["forks"],
        **traffic,
    }

    # Merge idempotently: keep all other dates, replace today's row(s)
    merged_daily = [r for r in existing_daily if r.get("date_utc") != date_utc]
    merged_daily.append(latest_daily_row)
    merged_daily.sort(key=lambda r: str(r.get("date_utc", "")))

    today_asset_rows.sort(key=lambda r: (r["published_date"], r["tag"], r["asset"]))
    merged_assets = [r for r in existing_assets if r.get("date_utc") != date_utc]
    merged_assets.extend(today_asset_rows)
    merged_assets.sort(key=lambda r: (str(r.get("date_utc", "")), str(r.get("tag", "")), str(r.get("asset", ""))))

    latest_payload = {
        "repo": repo,
        "snapshot_utc": snapshot_iso,
        "date_utc": date_utc,
        "summary": latest_daily_row,
        "releases": latest_releases_summary,
    }

    markdown = build_markdown_report(
        repo=repo,
        snapshot_utc=snapshot_iso,
        daily_rows=merged_daily,
        latest_releases=latest_releases_summary,
        latest_row=latest_daily_row,
    )

    _atomic_write_csv(daily_path, DAILY_COLUMNS, merged_daily)
    _atomic_write_csv(assets_path, ASSET_COLUMNS, merged_assets)
    _atomic_write_text(latest_json_path, json.dumps(latest_payload, indent=2) + "\n")
    _atomic_write_text(readme_path, markdown)

    if summary_file is not None:
        summary_file.parent.mkdir(parents=True, exist_ok=True)
        with summary_file.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(markdown + "\n")

    return latest_payload


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Snapshot GitHub Release asset download counts into CSV/JSON/Markdown.",
    )
    parser.add_argument(
        "--repo",
        default=os.environ.get("GITHUB_REPOSITORY", "mlgitdev/NewsAlerts"),
        help="GitHub repository in owner/repo format (default: $GITHUB_REPOSITORY or mlgitdev/NewsAlerts)",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        help="Directory where downloads-daily.csv, downloads-assets.csv, downloads-latest.json, and README.md are written",
    )
    parser.add_argument(
        "--summary-file",
        default="",
        help="Optional Markdown file to append the snapshot summary (e.g. $GITHUB_STEP_SUMMARY)",
    )
    parser.add_argument(
        "--date",
        default="",
        help="Optional UTC date override (YYYY-MM-DD) for testing",
    )
    args = parser.parse_args(argv)

    now_utc: Optional[dt.datetime] = None
    if args.date:
        now_utc = dt.datetime.strptime(args.date, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)

    releases_token = _resolve_token(("GITHUB_TOKEN", "GH_TOKEN"), allow_gh_cli=True)
    traffic_token = _resolve_token(("METRICS_TRAFFIC_TOKEN",), allow_gh_cli=False) or releases_token
    summary_path = Path(args.summary_file) if args.summary_file else None

    payload = collect_and_persist_snapshot(
        repo=args.repo,
        output_dir=Path(args.output_dir),
        releases_token=releases_token,
        traffic_token=traffic_token,
        now_utc=now_utc,
        summary_file=summary_path,
    )
    s = payload["summary"]
    print(
        f"[OK] Snapshot {payload['date_utc']} for {payload['repo']}: "
        f"{s['releases_count']} releases, {s['total_downloads']} total downloads "
        f"({_fmt_delta(s['delta_total'])}), {s['binary_downloads']} binaries "
        f"({_fmt_delta(s['delta_binary'])})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
