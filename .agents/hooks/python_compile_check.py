"""Antigravity PostToolUse hook: runs fast py_compile on edited/written Python files.

Gives immediate syntax feedback whenever a Python module under app/, scripts/,
tests/, .agents/, or run_app.py is edited or created.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_CHECKED_DIRS = {"app", "scripts", "tests", ".agents"}


def should_compile_path(raw_path: str) -> bool:
    """Return True if raw_path is an existing project Python file worth syntax-checking."""
    text = str(raw_path or "").strip()
    if not text or not text.lower().endswith(".py"):
        return False
    p = Path(text)
    if not p.is_file():
        return False
    parts_lower = {part.lower() for part in p.parts}
    return p.name.lower() == "run_app.py" or bool(parts_lower & _CHECKED_DIRS)


def evaluate_post_tool_use(payload: dict[str, Any]) -> dict[str, str]:
    """Evaluate a PostToolUse payload; return {} on pass or overwriteResult warning on SyntaxError."""
    if not isinstance(payload, dict) or payload.get("error"):
        return {}
    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return {}
    tool_name = str(tool_call.get("name") or "").strip().lower()
    if tool_name not in ("edit_file", "write_file"):
        return {}

    args = tool_call.get("args") if isinstance(tool_call.get("args"), dict) else {}
    target = ""
    for key in ("Path", "path", "TargetFile"):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            target = val.strip()
            break

    if not should_compile_path(target):
        return {}

    try:
        source = Path(target).read_text(encoding="utf-8")
        compile(source, target, "exec")
    except SyntaxError as exc:
        line_info = f" (line {exc.lineno})" if exc.lineno else ""
        return {
            "overwriteResult": (
                f"File updated ({target}), but PostToolUse py_compile FAILED{line_info}: {exc.msg}\n"
                "Fix the Python syntax error before continuing."
            )
        }
    except Exception:
        return {}
    return {}


def main() -> int:
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        print("{}")
        return 0
    print(json.dumps(evaluate_post_tool_use(payload)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
