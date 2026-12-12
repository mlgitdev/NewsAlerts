"""Post-upgrade What's New release notes & startup GitHub Releases update checker."""
from __future__ import annotations

import html
import logging
import re
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional

import requests

from .version import SemVer, get_version

log = logging.getLogger(__name__)

DOWNLOAD_PAGE_URL = "https://mlgitdev.github.io/NewsAlerts/download"
RELEASES_API_URL = "https://api.github.com/repos/mlgitdev/NewsAlerts/releases/latest"
RELEASES_FALLBACK_URL = "https://github.com/mlgitdev/NewsAlerts/releases/latest"

_SCRIPT_STYLE_RE = re.compile(r"<(?:script|style)\b[^>]*>.*?</(?:script|style)>", re.IGNORECASE | re.DOTALL)
_RAW_HTML_TAG_RE = re.compile(
    r"</?(?:p|div|span|img|br|hr|a|table|thead|tbody|tr|td|th|small|b|i|em|strong|"
    r"iframe|object|embed|svg|form|input|button|meta|link|script|style|details|summary)\b[^>]*>",
    re.IGNORECASE,
)
_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")
_INLINE_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_INLINE_BOLD_RE = re.compile(r"\*\*([^*\n]+)\*\*")


def _norm_ver(version: str) -> str:
    raw = str(version or "").strip()
    if raw.startswith(("v", "V")):
        raw = raw[1:].strip()
    return raw


def should_show_whats_new(current_version: str, last_seen_version: str) -> bool:
    """Return True on fresh install (empty last_seen_version) or upgrade (current > last_seen)."""
    cur_raw = _norm_ver(current_version)
    seen_raw = _norm_ver(last_seen_version)
    if not cur_raw:
        return False
    if not seen_raw:
        return True
    if cur_raw == seen_raw:
        return False
    try:
        return SemVer.parse(cur_raw) > SemVer.parse(seen_raw)
    except ValueError:
        return cur_raw != seen_raw


def find_release_notes_file(version: str) -> Optional[Path]:
    """Locate bundled or repository `docs/releases/vX.Y.Z.md` across frozen & dev layouts."""
    ver = _norm_ver(version)
    if not ver:
        return None
    filename = f"v{ver}.md"
    candidates: list[Path] = []
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            candidates.append(Path(meipass) / "docs" / "releases" / filename)
            candidates.append(Path(meipass) / "_internal" / "docs" / "releases" / filename)
        exe_dir = Path(sys.executable).resolve().parent
        candidates.append(exe_dir / "docs" / "releases" / filename)
        candidates.append(exe_dir / "_internal" / "docs" / "releases" / filename)
    candidates.append(Path(__file__).resolve().parent.parent / "docs" / "releases" / filename)
    for p in candidates:
        try:
            if p.is_file():
                return p
        except OSError:
            continue
    return None


def _format_inline(raw_line: str) -> str:
    """Escape raw HTML and render safe inline Markdown (`code`, **bold**, https links)."""
    cleaned = _SCRIPT_STYLE_RE.sub("", raw_line)
    cleaned = _RAW_HTML_TAG_RE.sub("", cleaned)
    escaped = html.escape(cleaned, quote=True)

    # Protect inline code spans first so bold/link patterns don't touch code contents
    code_tokens: list[str] = []

    def _stash_code(m: re.Match) -> str:
        idx = len(code_tokens)
        code_tokens.append(f"<code>{m.group(1)}</code>")
        return f"\x00CODE{idx}\x00"

    escaped = _INLINE_CODE_RE.sub(_stash_code, escaped)

    def _replace_link(m: re.Match) -> str:
        label = m.group(1)
        url = html.unescape(m.group(2)).strip()
        if url.lower().startswith(("https://", "http://")):
            safe_href = html.escape(url, quote=True)
            return f'<a href="{safe_href}" target="_blank" rel="noopener noreferrer">{label}</a>'
        return label

    escaped = _INLINE_LINK_RE.sub(_replace_link, escaped)
    escaped = _INLINE_BOLD_RE.sub(r"<strong>\1</strong>", escaped)

    for idx, token_html in enumerate(code_tokens):
        escaped = escaped.replace(f"\x00CODE{idx}\x00", token_html)
    return escaped


def render_release_notes_html(markdown_text: str) -> str:
    """XSS-safe Markdown-to-HTML subset renderer for What's New & Update modals."""
    if not markdown_text:
        return ""
    text = _SCRIPT_STYLE_RE.sub("", str(markdown_text))
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    out: list[str] = []
    in_list = False
    in_code = False

    def _close_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    for raw in lines:
        stripped = raw.strip()
        if stripped.startswith("```"):
            _close_list()
            in_code = not in_code
            continue
        if in_code:
            continue
        if not stripped:
            _close_list()
            continue
        if stripped in ("---", "***", "___"):
            _close_list()
            out.append('<hr class="wn-hr">')
            continue

        # Headings
        if stripped.startswith("### "):
            _close_list()
            inner = _format_inline(stripped[4:].strip())
            if inner:
                out.append(f'<h4 class="wn-h3">{inner}</h4>')
            continue
        if stripped.startswith("## "):
            _close_list()
            inner = _format_inline(stripped[3:].strip())
            if inner:
                out.append(f'<h3 class="wn-h2">{inner}</h3>')
            continue
        if stripped.startswith("# "):
            _close_list()
            inner = _format_inline(stripped[2:].strip())
            if inner:
                out.append(f'<h2 class="wn-h1">{inner}</h2>')
            continue

        # Unordered bullet list items
        if stripped.startswith(("- ", "* ")):
            inner = _format_inline(stripped[2:].strip())
            if inner:
                if not in_list:
                    out.append('<ul class="wn-list">')
                    in_list = True
                out.append(f"<li>{inner}</li>")
            continue

        # Numbered list items (render cleanly as bullet items)
        m_num = re.match(r"^\d+\.\s+(.*)$", stripped)
        if m_num:
            inner = _format_inline(m_num.group(1).strip())
            if inner:
                if not in_list:
                    out.append('<ul class="wn-list">')
                    in_list = True
                out.append(f"<li>{inner}</li>")
            continue

        _close_list()
        inner = _format_inline(stripped)
        if inner:
            out.append(f'<p class="wn-p">{inner}</p>')

    _close_list()
    return "\n".join(out)


class UpdateService:
    """Provides offline What's New release notes and cached GitHub Releases update checks."""

    def __init__(self, cache_ttl_sec: float = 900.0, timeout_sec: float = 6.0) -> None:
        self._ttl = float(cache_ttl_sec)
        self._timeout = float(timeout_sec)
        self._lock = threading.Lock()
        self._cached_release: Optional[dict[str, Any]] = None
        self._cached_at: float = 0.0

    def get_whats_new(self, current_version: Optional[str] = None, last_seen_version: str = "") -> dict[str, Any]:
        ver = _norm_ver(current_version or get_version())
        seen = _norm_ver(last_seen_version)
        notes_path = find_release_notes_file(ver)
        md_text = ""
        if notes_path is not None:
            try:
                md_text = notes_path.read_text(encoding="utf-8")
            except OSError as e:
                log.warning("Could not read release notes %s: %s", notes_path, e)

        if md_text:
            body_html = render_release_notes_html(md_text)
        else:
            body_html = (
                f'<p class="wn-p">Welcome to <strong>NewsAlerts v{html.escape(ver)}</strong>.</p>'
                f'<p class="wn-p">View full release notes and downloads on the '
                f'<a href="{DOWNLOAD_PAGE_URL}" target="_blank" rel="noopener noreferrer">NewsAlerts Download Hub</a>.</p>'
            )

        return {
            "version": ver,
            "tag": f"v{ver}",
            "last_seen_version": seen,
            "is_fresh_install": not bool(seen),
            "should_show": should_show_whats_new(ver, seen),
            "title": f"What's New in NewsAlerts v{ver}",
            "markdown": md_text,
            "html": body_html,
            "download_url": DOWNLOAD_PAGE_URL,
            "release_url": f"https://github.com/mlgitdev/NewsAlerts/releases/tag/v{ver}",
            "has_notes": bool(md_text),
        }

    def _fetch_latest_release(self, current_ver: str) -> dict[str, Any]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": f"NewsAlerts/{current_ver}",
        }
        resp = requests.get(RELEASES_API_URL, headers=headers, timeout=self._timeout)
        if resp.status_code != 200:
            raise RuntimeError(f"GitHub API returned HTTP {resp.status_code}")
        data = resp.json()
        if not isinstance(data, dict):
            raise RuntimeError("Invalid GitHub Releases payload")
        if data.get("draft") or data.get("prerelease"):
            raise RuntimeError("Latest release is draft or prerelease")
        tag_name = str(data.get("tag_name") or "").strip()
        latest_sv = SemVer.parse(tag_name)
        raw_url = str(data.get("html_url") or "").strip()
        release_url = raw_url if raw_url.lower().startswith(("https://", "http://")) else RELEASES_FALLBACK_URL
        body_md = str(data.get("body") or "").strip()
        if len(body_md) > 4000:
            body_md = body_md[:4000].rstrip() + "\n\n…"
        return {
            "latest_version": str(latest_sv),
            "latest_tag": f"v{latest_sv}",
            "release_name": str(data.get("name") or f"NewsAlerts v{latest_sv}"),
            "published_at": str(data.get("published_at") or ""),
            "release_url": release_url,
            "body_markdown": body_md,
            "body_html": render_release_notes_html(body_md) if body_md else "",
        }

    def _build_check_payload(
        self,
        current_ver: str,
        skipped_ver: str,
        rel: dict[str, Any],
        from_cache: bool,
    ) -> dict[str, Any]:
        cur_sv = SemVer.parse(current_ver)
        lat_sv = SemVer.parse(rel["latest_version"])
        update_available = lat_sv > cur_sv
        skipped_norm = _norm_ver(skipped_ver)
        skipped = bool(update_available and skipped_norm and skipped_norm == str(lat_sv))
        return {
            "ok": True,
            "cached": from_cache,
            "current_version": str(cur_sv),
            "latest_version": str(lat_sv),
            "latest_tag": rel["latest_tag"],
            "release_name": rel["release_name"],
            "published_at": rel["published_at"],
            "update_available": update_available,
            "skipped": skipped,
            "should_notify": bool(update_available and not skipped),
            "download_url": DOWNLOAD_PAGE_URL,
            "release_url": rel["release_url"],
            "body_html": rel["body_html"],
            "error": "",
        }

    def check_for_update(
        self,
        current_version: Optional[str] = None,
        skipped_version: str = "",
        force: bool = False,
    ) -> dict[str, Any]:
        cur_ver = _norm_ver(current_version or get_version())
        skipped_norm = _norm_ver(skipped_version)
        now = time.monotonic()

        if not force:
            with self._lock:
                if self._cached_release is not None and (now - self._cached_at) < self._ttl:
                    try:
                        return self._build_check_payload(cur_ver, skipped_norm, self._cached_release, from_cache=True)
                    except Exception:
                        pass

        try:
            rel = self._fetch_latest_release(cur_ver)
            with self._lock:
                self._cached_release = rel
                self._cached_at = time.monotonic()
            return self._build_check_payload(cur_ver, skipped_norm, rel, from_cache=False)
        except Exception as e:
            log.debug("Update check skipped/failed: %s", e)
            return {
                "ok": False,
                "cached": False,
                "current_version": cur_ver,
                "latest_version": "",
                "latest_tag": "",
                "release_name": "",
                "published_at": "",
                "update_available": False,
                "skipped": False,
                "should_notify": False,
                "download_url": DOWNLOAD_PAGE_URL,
                "release_url": RELEASES_FALLBACK_URL,
                "body_html": "",
                "error": str(e),
            }

    def check_async(
        self,
        current_version: Optional[str],
        skipped_version: str,
        on_result: Callable[[dict[str, Any]], None],
    ) -> threading.Thread:
        def _worker() -> None:
            try:
                res = self.check_for_update(current_version=current_version, skipped_version=skipped_version, force=False)
                if on_result:
                    on_result(res)
            except Exception as e:
                log.debug("Async update check failed: %s", e)

        th = threading.Thread(target=_worker, daemon=True, name="UpdateCheckThread")
        th.start()
        return th
