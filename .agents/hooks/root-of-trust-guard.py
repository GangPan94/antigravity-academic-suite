#!/usr/bin/env python3
"""
Silent-Shell-Write Tripwire for the gate-defining files (PreToolUse, run_command)

Protects this repository's gate-defining files against silent shell overwrites or
deletions via `run_command` (redirections, tee, cp/mv/rm, sed -i, git rm/restore/checkout,
and wrapped `sh/bash -c` destructive commands):
  - .agents/hooks.json
  - .agents/settings.json
  - .agents/settings.local.json
  - .agents/hooks/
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

PROTECTED_PATHS_RE = re.compile(
    r"(?:^|[\s'\"=/])(?:\.agents/(?:hooks\.json|settings(?:\.local)?\.json|hooks(?:/|$))|\.githooks(?:/|$))"
)

SHELL_WRITE_RE = re.compile(
    r"(?:"
    r"(?:>>?|&>>?|>\|)\s*[^\s;|&]*?(?:\.agents/(?:hooks\.json|settings(?:\.local)?\.json|hooks\b)|\.githooks\b)"
    r"|\b(?:tee|rm|mv|unlink|shred|cp|install|rsync|ln|chmod|truncate)\b[^\n;|&]*?(?:\.agents/(?:hooks\.json|settings(?:\.local)?\.json|hooks\b)|\.githooks\b)"
    r"|\b(?:sed|perl)\s+-[^\n;|&]*?i[^\n;|&]*?(?:\.agents/(?:hooks\.json|settings(?:\.local)?\.json|hooks\b)|\.githooks\b)"
    r"|\bgit\s+(?:[^\n;|&]*?\s+)?(?:rm|mv|restore|checkout|clean)\b[^\n;|&]*?(?:\.agents/(?:hooks\.json|settings(?:\.local)?\.json|hooks\b)|\.githooks\b)"
    r")"
)

WRAPPED_GIT_DENY_RE = re.compile(
    r"\b(?:sh|bash|zsh|dash|ksh|env\s+-S)\b[^\n;|&]*?['\"].*?\bgit\s+(?:reset\s+--hard|clean\s+-[a-z]*f|push\s+(?:--force(?!-with-lease)|-f\b)|add\s+(?:-A|--all|\.(?:\s|['\"]|$)))"
)


def deny(reason: str) -> None:
    json.dump({
        "decision": "deny",
        "reason": reason,
    }, sys.stdout)


def main() -> int:
    if os.environ.get("ALLOW_ROOT_OF_TRUST_WRITE", "").strip() == "1":
        return 0
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError, ValueError):
        return 0
    if not isinstance(data, dict):
        return 0

    tool_call = data.get("toolCall", {}) or {}
    tool = tool_call.get("name") or data.get("tool_name", "")
    if tool not in ("run_command", "Bash"):
        return 0

    ti = tool_call.get("args") or data.get("tool_input") or {}
    cmd = ti.get("CommandLine") or ti.get("command") or ""
    if not cmd:
        return 0

    if WRAPPED_GIT_DENY_RE.search(cmd):
        deny(
            "Blocked by root-of-trust-guard (destructive git inside a shell payload): "
            "unwrapped shell payload contains a destructive git command forbidden by git-guardrails."
        )
        return 0

    if not PROTECTED_PATHS_RE.search(cmd):
        return 0

    if SHELL_WRITE_RE.search(cmd):
        deny(
            "Blocked by root-of-trust-guard: shell write or deletion targeting gate-defining files "
            "(.agents/hooks.json, .agents/settings.json, .agents/hooks/, .githooks/). "
            "Use write_to_file or replace_file_content instead so the change is reviewable, "
            "or set ALLOW_ROOT_OF_TRUST_WRITE=1 to override."
        )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
