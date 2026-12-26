"""Local pre-PR secret & Gitleaks-parity leak guard tests.

Catches real credentials, forbidden committed secret files, and high-entropy or
live-prefix synthetic key literals (e.g. Gitleaks `generic-api-key` triggers)
locally during `unittest` BEFORE pushing or opening a GitHub PR.
"""
from __future__ import annotations

import math
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_BINARY_SUFFIXES = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".icns", ".bmp",
    ".woff", ".woff2", ".ttf", ".otf", ".eot", ".wav", ".mp3", ".ogg",
    ".pdf", ".zip", ".gz", ".tar", ".dmg", ".exe", ".dll", ".so", ".dylib",
    ".pyc", ".pyo",
}

_FORBIDDEN_FILE_PATTERNS = (
    re.compile(r"(?:^|/)keys\.toml$", re.IGNORECASE),
    re.compile(r"(?:^|/)secrets\.toml$", re.IGNORECASE),
    re.compile(r"\.secrets\.toml$", re.IGNORECASE),
    re.compile(r"(?:^|/)secrets/", re.IGNORECASE),
    re.compile(r"(?:^|/)\.env(?:\.[^./]+)?$", re.IGNORECASE),
    re.compile(r"\.(?:pem|p12|pfx)$", re.IGNORECASE),
)

# High-confidence secret token prefixes (constructed safely so this file never triggers Gitleaks)
_DIRECT_TOKEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("alphai-or-stripe-live-key", re.compile(r"\b[as]k" + r"_live_[A-Za-z0-9_-]{6,}\b")),
    ("alphai-or-stripe-test-key", re.compile(r"\b[as]k" + r"_test_[A-Za-z0-9_-]{12,}\b")),
    ("github-pat-classic", re.compile(r"\bgh[pousr]" + r"_[A-Za-z0-9]{20,}\b")),
    ("github-pat-fine-grained", re.compile(r"\bgithub" + r"_pat_[A-Za-z0-9_]{20,}\b")),
    ("aws-access-key-id", re.compile(r"\bAKIA" + r"[0-9A-Z]{16}\b")),
    ("google-api-key", re.compile(r"\bAIza" + r"[0-9A-Za-z_-]{35}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]" + r"-[0-9A-Za-z-]{10,}\b")),
    ("telegram-bot-token", re.compile(r"\b[0-9]{8,10}:AA" + r"[A-Za-z0-9_-]{33}\b")),
    ("private-key-header", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
)

# Mirrors Gitleaks `generic-api-key` assignment checks on secret-named keys/kwargs
_GENERIC_ASSIGN_RE = re.compile(
    r"""(?i)\b(?:api_key_override|api_key|secret_key|access_token|auth_token|bot_token|signing_token|private_key)\b"""
    r"""\s*[:=]\s*(['"])([A-Za-z0-9_./+=-]{12,})\1"""
)

_SAFE_PLACEHOLDER_SUBSTRINGS = (
    "your_", "example", "placeholder", "replace_me", "changeme", "redacted",
    "dummy", "sample", "xxxxxxxx", "00000000", "abcdef",
)


def _shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    counts: dict[str, int] = {}
    for ch in text:
        counts[ch] = counts.get(ch, 0) + 1
    n = float(len(text))
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def scan_text_for_secret_leaks(text: str, rel_path: str = "<memory>") -> list[str]:
    """Return human-readable leak findings matching Gitleaks-style rules."""
    findings: list[str] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for rule_name, pat in _DIRECT_TOKEN_PATTERNS:
            if pat.search(line):
                findings.append(f"{rel_path}:{lineno}: matched `{rule_name}`")
        for m in _GENERIC_ASSIGN_RE.finditer(line):
            val = m.group(2)
            low = val.lower()
            if any(tok in low for tok in _SAFE_PLACEHOLDER_SUBSTRINGS):
                continue
            has_alpha = any(c.isalpha() for c in val)
            has_digit = any(c.isdigit() for c in val)
            ent = _shannon_entropy(val)
            if has_alpha and has_digit and ent >= 3.5:
                findings.append(
                    f"{rel_path}:{lineno}: high-entropy generic secret assignment "
                    f"(len={len(val)}, entropy={ent:.2f}) — use split low-entropy fixture like "
                    '`_SYNTH_KEY = "test-key-" + "0000" + "-7777"` for unit tests'
                )
    return findings


def _git_tracked_files() -> list[str]:
    proc = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z"],
        capture_output=True,
        check=True,
    )
    return [p for p in proc.stdout.decode("utf-8", errors="replace").split("\0") if p]


class TestSecretLeakGuard(unittest.TestCase):
    def test_no_forbidden_secret_files_tracked(self):
        tracked = _git_tracked_files()
        violations: list[str] = []
        for rel in tracked:
            norm = rel.replace("\\", "/")
            if norm.endswith(".example"):
                continue
            for pat in _FORBIDDEN_FILE_PATTERNS:
                if pat.search(norm):
                    violations.append(norm)
                    break
        self.assertEqual(
            violations,
            [],
            f"Forbidden secret files tracked in git: {violations}",
        )

    def test_no_tracked_files_contain_gitleaks_secret_patterns(self):
        tracked = _git_tracked_files()
        all_findings: list[str] = []
        for rel in tracked:
            p = ROOT / rel
            if not p.is_file() or p.suffix.lower() in _BINARY_SUFFIXES:
                continue
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            all_findings.extend(scan_text_for_secret_leaks(content, rel))
        self.assertEqual(
            all_findings,
            [],
            "Local pre-PR secret/Gitleaks guard found potential leaks:\n  "
            + "\n  ".join(all_findings),
        )

    def test_scanner_catches_pr196_live_prefix_fixture_and_high_entropy_keys(self):
        # Construct synthetic test vectors dynamically so this file stays Gitleaks-clean
        bad_alphai = 'svc = AlphAIService(api_key_override="' + "ak_" + "live_" + "test_12345" + '")'
        bad_ghp = 'token = "' + "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4" + '"'
        bad_aws = 'key = "' + "AKIA" + "IOSFODNN7EXAMPLE" + '"'
        bad_generic = 'api_key = "' + "Qz9xM4kL2pW8vR7nT3yB" + '"'

        self.assertTrue(scan_text_for_secret_leaks(bad_alphai, "t.py"))
        self.assertTrue(scan_text_for_secret_leaks(bad_ghp, "t.py"))
        self.assertTrue(scan_text_for_secret_leaks(bad_aws, "t.py"))
        self.assertTrue(scan_text_for_secret_leaks(bad_generic, "t.py"))

    def test_scanner_allows_split_low_entropy_synth_key_and_examples(self):
        safe_code = (
            '_SYNTH_KEY = "test-news-key-" + "0000" + "-7777"\n'
            'svc = AlphAIService(api_key_override=_SYNTH_KEY)\n'
            'api_key = "YOUR_ALPHAI_API_KEY_HERE"\n'
            'secret_key = ""\n'
        )
        self.assertEqual(scan_text_for_secret_leaks(safe_code, "safe.py"), [])


if __name__ == "__main__":
    unittest.main()
