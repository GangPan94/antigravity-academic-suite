#!/usr/bin/env python3
"""
Silent-Shell-Write Tripwire for the gate-defining files (PreToolUse, run_command)

Protects this repository's gate-defining files against silent shell overwrites or
deletions via `run_command` (redirections, tee, cp/mv/rm, sed -i, git rm/restore/checkout,
and wrapped `sh/bash -c` destructive commands):
  - .agents/hooks.json
  - .agents/settings.json, .agents/settings.local.json
  - .agents/hooks/
  - .claude/settings.json, .claude/settings.local.json
  - .claude/hooks/
  - .githooks/

Edits via `write_to_file` / `replace_file_content` remain allowed because they
surface as explicit, reviewable file diffs.

Decision protocol (Antigravity PreToolUse):
  exit 0 + JSON {"decision": "deny", "reason": "..."} on stdout.
"""

from __future__ import annotations

import json
import os
import re
import sys

_PROTECTED_TARGET = (
    r"(?:\.(?:agents|claude)/(?:hooks\.json|settings(?:\.local)?\.json|hooks(?:/|\b))|\.githooks(?:/|\b))"
)

PROTECTED_PATHS_RE = re.compile(r"(?:^|[\s'\"=/])" + _PROTECTED_TARGET)

SHELL_WRITE_RE = re.compile(
    r"(?:"
    r"(?:>>?|&>>?|>&|>\|)\s*[^\s;|&]*?" + _PROTECTED_TARGET +
    r"|\b(?:tee|rm|mv|unlink|shred|cp|install|rsync|ln|chmod|truncate)\b[^\n;|&]*?" + _PROTECTED_TARGET +
    r"|\b(?:sed|perl)\s+-[^\n;|&]*?i[^\n;|&]*?" + _PROTECTED_TARGET +
    r"|\bgit\s+(?:[^\n;|&]*?\s+)?(?:rm|mv|restore|checkout|clean)\b[^\n;|&]*?" + _PROTECTED_TARGET +
    r"|\bfind\b[^\n;|&]*?" + _PROTECTED_TARGET + r"[^\n;|&]*?-delete\b"
    r")"
)

WRAPPED_GIT_DENY_RE = re.compile(
    r"\b(?:sh|bash|zsh|dash|ksh|env\s+-S)\b[^\n;|&]*?['\"].*?\bgit\s+(?:reset\s+--hard|clean\s+-[a-z]*f|push\s+(?:--force(?!-with-lease)|-f\b)|add\s+(?:-A|--all|\.(?:\s|['\"]|$)))"
)

_SHELL_C_PAYLOAD_RE = re.compile(
    r"\b(?:sh|bash|zsh|dash|ksh)\b[^\n;|&]*?\s-[a-zA-Z]*c\s+(['\"])(.*?)\1"
)
_ENV_S_PAYLOAD_RE = re.compile(
    r"\benv\s+-[a-zA-Z]*S\s+(['\"])(.*?)\1"
)
_SINGLE_OR_DOUBLE_QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"")


def _strip_quotes(cmd: str) -> str:
    """Replace quoted literals with inert placeholders so documented examples inside echo aren't misread as shell writes."""
    return _SINGLE_OR_DOUBLE_QUOTED.sub("''", cmd)


def _extract_payloads(cmd: str) -> list[str]:
    payloads: list[str] = []
    for pat in (_SHELL_C_PAYLOAD_RE, _ENV_S_PAYLOAD_RE):
        for m in pat.finditer(cmd):
            payloads.append(m.group(2))
    return payloads


def _has_shell_write(cmd: str, depth: int = 0) -> bool:
    norm = re.sub(r"/{2,}", "/", cmd)
    unquoted = _strip_quotes(norm)
    if PROTECTED_PATHS_RE.search(unquoted) and SHELL_WRITE_RE.search(unquoted):
        return True
    # Also check unquoted + lightly unescaped command without stripping quotes around path operands
    # e.g. `rm ".agents/settings.json"` or `tee '.agents/hooks/x.py'` where path itself is quoted.
    if PROTECTED_PATHS_RE.search(norm):
        # Only allow quoted mention when command is clearly non-writing (echo/printf without pipe/tee/redir)
        # Check if an actual writer verb or unquoted redirection appears outside quotes.
        no_redir_in_quotes = _SINGLE_OR_DOUBLE_QUOTED.sub("QUOTED_ARG", norm)
        if re.search(r"(?:>>?|&>>?|>&|>\|)\s*[^\s;|&]*?" + _PROTECTED_TARGET, no_redir_in_quotes):
            return True
        if re.search(
            r"(?:^|[;&|\n])\s*(?:(?:env|sudo|nice|nohup|timeout|time|command|builtin|exec)\s+[^\n;|&]*?)?"
            r"\b(?:tee|rm|mv|unlink|shred|cp|install|rsync|ln|chmod|truncate)\b[^\n;|&]*?" + _PROTECTED_TARGET,
            norm,
        ):
            return True
        if re.search(
            r"(?:^|[;&|\n])\s*(?:(?:env|sudo|nice|nohup|timeout|time|command|builtin|exec)\s+[^\n;|&]*?)?"
            r"\b(?:sed|perl)\s+-[^\n;|&]*?i[^\n;|&]*?" + _PROTECTED_TARGET,
            norm,
        ):
            return True
        if re.search(
            r"(?:^|[;&|\n])\s*(?:(?:env|sudo|nice|nohup|timeout|time|command|builtin|exec)\s+[^\n;|&]*?)?"
            r"\bgit\s+(?:[^\n;|&]*?\s+)?(?:rm|mv|restore|checkout|clean)\b[^\n;|&]*?" + _PROTECTED_TARGET,
            norm,
        ):
            return True
        if re.search(r"\bfind\b[^\n;|&]*?" + _PROTECTED_TARGET + r"[^\n;|&]*?-delete\b", norm):
            return True
    if depth < 2:
        for p in _extract_payloads(norm):
            if _has_shell_write(p, depth + 1):
                return True
    return False


def deny(reason: str) -> None:
    json.dump({
        "decision": "deny",
        "reason": reason,
    }, sys.stdout)


def main() -> int:
    if os.environ.get("ALLOW_ROOT_OF_TRUST_WRITE", "").strip() == "1":
        return 0
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except (json.JSONDecodeError, EOFError, ValueError):
        return 0
    if not isinstance(data, dict):
        return 0

    tool_call = data.get("toolCall", {}) or {}
    tool = tool_call.get("name") or data.get("tool_name", "")
    if tool not in ("run_command", "Bash"):
        return 0

    ti = tool_call.get("args") or data.get("tool_input") or {}
    cmd = (ti.get("CommandLine") or ti.get("command") or "").replace("\r", "")
    if not cmd:
        return 0

    if WRAPPED_GIT_DENY_RE.search(cmd):
        deny(
            "Blocked by root-of-trust-guard (destructive git inside a shell payload): "
            "unwrapped shell payload contains a destructive git command forbidden by git-guardrails."
        )
        return 0

    if _has_shell_write(cmd):
        deny(
            "Blocked by root-of-trust-guard: shell write or deletion targeting gate-defining files "
            "(.agents/hooks.json, .agents/settings*.json, .agents/hooks/, .claude/settings*.json, "
            ".claude/hooks/, .githooks/). "
            "Use write_to_file or replace_file_content instead so the change is reviewable, "
            "or set ALLOW_ROOT_OF_TRUST_WRITE=1 to override."
        )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
