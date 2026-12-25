"""Antigravity PreToolUse hook: mechanically blocks reads/writes/commands touching secret files.

Enforces NewsAlerts AGENTS.md Rule 1 (Never Commit, Read, or Request Secrets):
blocks access to keys.toml, secrets.toml, signpath.secrets.toml, *.secrets.toml,
secrets/*, and .env files while explicitly permitting committed *.example templates.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import PurePosixPath
from typing import Any

_SAFE_TEMPLATE_SUFFIXES = (".example", ".sample", ".template")

_BLOCKED_BASENAMES = {
    "keys.toml",
    "secrets.toml",
    "signpath.secrets.toml",
    ".env",
}

_CMD_READ_SECRET_RE = re.compile(
    r"(?:^|[;&|(\s])(?:cat|type|get-content|gc|select-string|grep|egrep|fgrep|rg|findstr|head|tail|more|less|sed|awk)\b"
    r"[^\r\n|;]*?"
    r"(?:keys\.toml|secrets\.toml|signpath\.secrets\.toml|[a-z0-9_.-]+\.secrets\.toml|(?<![a-z0-9_.-])\.env(?:\.[a-z0-9_-]+)?|[/\\]secrets[/\\])"
    r"(?!\.(?:example|sample|template)\b)",
    re.IGNORECASE,
)

_CMD_PYTHON_OPEN_SECRET_RE = re.compile(
    r"(?:open|Path)\s*\([^)\r\n]*?(?:keys\.toml|secrets\.toml|signpath\.secrets\.toml|[a-z0-9_.-]+\.secrets\.toml|[/\\]secrets[/\\])"
    r"(?!\.(?:example|sample|template)\b)",
    re.IGNORECASE,
)


def is_secret_path(raw_path: str) -> bool:
    """Return True if raw_path points to a forbidden secret file (excluding *.example templates)."""
    norm = str(raw_path or "").strip().replace("\\", "/")
    if not norm:
        return False
    lower = norm.lower()
    pure = PurePosixPath(lower)
    name = pure.name

    if any(name.endswith(sfx) for sfx in _SAFE_TEMPLATE_SUFFIXES):
        return False
    if name in _BLOCKED_BASENAMES:
        return True
    if name.endswith(".secrets.toml"):
        return True
    if name.startswith(".env."):
        return True
    if "secrets" in pure.parts[:-1]:
        return True
    return False


def is_secret_reading_command(command: str) -> bool:
    """Return True if a shell command attempts to read, print, or grep a non-example secret file."""
    cmd = str(command or "").strip()
    if not cmd:
        return False
    return bool(_CMD_READ_SECRET_RE.search(cmd) or _CMD_PYTHON_OPEN_SECRET_RE.search(cmd))


def evaluate_pre_tool_use(payload: dict[str, Any]) -> dict[str, str]:
    """Evaluate a PreToolUse hook payload and return an Antigravity camelCase decision dict."""
    tool_call = payload.get("toolCall") if isinstance(payload, dict) else None
    if not isinstance(tool_call, dict):
        return {"decision": "allow"}

    tool_name = str(tool_call.get("name") or "").strip().lower()
    args = tool_call.get("args") if isinstance(tool_call.get("args"), dict) else {}

    if tool_name in ("read_file", "edit_file", "write_file", "view_file"):
        for key in ("Path", "path", "AbsolutePath", "TargetFile"):
            val = args.get(key)
            if isinstance(val, str) and is_secret_path(val):
                return {
                    "decision": "deny",
                    "reason": (
                        "Blocked by NewsAlerts secret-file-guard hook: direct access to secret files "
                        "(keys.toml, secrets.toml, *.secrets.toml, secrets/*, .env) is forbidden. "
                        "Reference committed *.example templates or GitHub Actions secret names instead."
                    ),
                }

    if tool_name == "run_command":
        cmd = str(args.get("CommandLine") or args.get("command") or "")
        if is_secret_reading_command(cmd):
            return {
                "decision": "deny",
                "reason": (
                    "Blocked by NewsAlerts secret-file-guard hook: shell commands may not read, print, "
                    "or grep secret files (keys.toml, *.secrets.toml, secrets/*, .env). "
                    "Use committed *.example templates instead."
                ),
            }

    return {"decision": "allow"}


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return 0
    result = evaluate_pre_tool_use(payload)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
