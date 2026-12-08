#!/usr/bin/env python3
"""
Git & Path Guardrails Hook (PreToolUse)

Blocks operations that are destructive or that the template's conventions forbid
before they run.

Checks:
  run_command:
    - git reset --hard            (silently discards work)
    - git clean -f / -fd / -fdx   (deletes UNTRACKED files — incl. data)
    - git push --force / -f       (clobbers remote history; --force-with-lease allowed)
    - git add -A / --all / git add . (blanket staging forbidden)
    - git checkout -- . / git restore . (mass discard of working changes)

  write_to_file / replace_file_content / multi_replace_file_content:
    - warn on hardcoded machine paths (/Users/<u>, /home/<u>, C:\\Users\\) in
      .R / .qmd / .do / .py files. Set ANTIGRAVITY_STRICT_PATHS=1 to hard-deny.

Decision protocol (Antigravity PreToolUse):
  exit 0 + JSON {"decision": "deny", "reason": "..."} on stdout.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

# Optional git GLOBAL options
_GO = (r"(?:-C\s+\S+\s+|-c\s+\S+\s+|--git-dir(?:=\S+\s+|\s+\S+\s+)|"
       r"--work-tree(?:=\S+\s+|\s+\S+\s+)|--no-pager\s+|--paginate\s+|-p\s+)*")

# (compiled pattern, human reason, safe alternative)
GIT_DENY = [
    (re.compile(r"\bgit\s+" + _GO + r"reset\s+--hard\b"),
     "git reset --hard discards uncommitted work irrecoverably.",
     "Use `git stash` (recoverable) or reset specific paths."),
    (re.compile(r"\bgit\s+" + _GO + r"clean\b.*(--force\b|(?<![\w-])-[a-z]*f)"),
     "git clean -f/--force deletes UNTRACKED files — including data not yet committed.",
     "Inspect with `git clean -n` first; delete specific paths by hand."),
    (re.compile(r"\bgit\s+" + _GO + r"push\b.*(--force(?![\w-])|(?<!-)\s-f\b)"),
     "git push --force clobbers remote history.",
     "Use `git push --force-with-lease` if you truly must rewrite a branch."),
    (re.compile(r"\bgit\s+" + _GO + r"add\s+(?:--\s+)?(-A\b|--all\b|\.(?:\s|$)|:/)"),
     "Blanket staging (git add -A / . / -- . / :/) can stage data, secrets, or settings.local.json. "
     "The /commit skill forbids it.",
     "Stage specific files: `git add path/to/file ...`."),
    (re.compile(r"\bgit\s+" + _GO + r"(checkout|restore)\s+(--\s+)?\.(?:\s|$)"),
     "Mass discard of working-tree changes is irreversible.",
     "Discard specific files, or `git stash` to keep them recoverable."),
]

HARDCODED_PATH = re.compile(r"(/Users/[^/\s'\")]+|/home/[^/\s'\")]+|[A-Za-z]:\\\\Users\\\\[^\\\s'\"]+)")
CODE_EXT = {".R", ".r", ".qmd", ".do", ".py", ".Rmd", ".wls"}


def deny(reason: str) -> None:
    json.dump({
        "decision": "deny",
        "reason": reason
    }, sys.stdout)


def main() -> int:
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except (json.JSONDecodeError, EOFError, ValueError):
        return 0
    if not isinstance(data, dict):
        return 0

    tool_call = data.get("toolCall", {}) or {}
    tool = tool_call.get("name") or data.get("tool_name", "")
    ti = tool_call.get("args") or data.get("tool_input", {}) or {}

    if tool in ("run_command", "Bash"):
        cmd = ti.get("CommandLine") or ti.get("command", "") or ""
        for pat, reason, alt in GIT_DENY:
            if pat.search(cmd):
                deny(f"Blocked by git-guardrails: {reason} {alt} "
                     f"(override: run it in a terminal yourself, outside Antigravity.)")
                return 0
        return 0

    if tool in ("write_to_file", "replace_file_content", "multi_replace_file_content", "Write", "Edit", "MultiEdit"):
        fp = ti.get("TargetFile") or ti.get("file_path") or ti.get("path", "") or ""
        if Path(fp).suffix not in CODE_EXT:
            return 0

        candidates = []
        for k in ("CodeContent", "ReplacementContent", "TargetContent", "content", "new_string"):
            v = ti.get(k)
            if isinstance(v, str):
                candidates.append(v)

        for chunk in ti.get("ReplacementChunks", []) or ti.get("edits", []) or []:
            if isinstance(chunk, dict):
                for k in ("ReplacementContent", "TargetContent", "new_string"):
                    v = chunk.get(k)
                    if isinstance(v, str):
                        candidates.append(v)

        for content in candidates:
            m = HARDCODED_PATH.search(content)
            if m:
                msg = (f"Hardcoded machine path '{m.group(0)}' in {Path(fp).name} "
                       f"breaks replication packages. Use here::here(), relative paths, "
                       f"or a config variable.")
                if os.environ.get("ANTIGRAVITY_STRICT_PATHS", "") == "1" or os.environ.get("CLAUDE_STRICT_PATHS", "") == "1":
                    deny(f"Blocked (ANTIGRAVITY_STRICT_PATHS=1): {msg}")
                else:
                    sys.stderr.write(f"[git-guardrails] WARNING: {msg}\n")
                break
        return 0

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)  # fail open
