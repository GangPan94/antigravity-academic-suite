#!/usr/bin/env python3
"""
Issue Guard Hook (PreToolUse, run_command)

Every new GitHub issue has to pass a duplicate check first. The check lives in
scripts/file-issue.py, which searches open and closed issues several ways and
creates the issue only when no candidate is left unreviewed. This guard makes
that the only route Antigravity takes: it denies a command that would create an
issue directly and names the script instead.

Decision protocol (Antigravity PreToolUse):
  exit 0 + JSON {"decision": "deny", "reason": "..."} on stdout.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path

REASON = (
    "Blocked: a new GitHub issue must pass the duplicate check first. Write the body to a "
    "file and run `python3 scripts/file-issue.py --title \"...\" --body-file <file> "
    "[--label ...] [--search \"...\"]`. It searches open and closed issues and creates the "
    "issue only when every candidate it finds has been reviewed (re-run with --checked N,M "
    "once you have judged them distinct). If the problem is already tracked, use "
    "`gh issue comment <N>` (and `gh issue reopen <N>` if it is back) instead. "
    "See .agents/skills/issues/SKILL.md."
)

SEPARATORS = {";", "&&", "||", "|", "|&", "&", "(", ")", "\n"}
WRAPPERS = {"command", "builtin", "exec", "nohup", "time", "env", "sudo"}
RESERVED = {"if", "then", "else", "elif", "while", "until", "do", "{", "!"}
WRAPPER_VALUE_OPTS = {"-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U", "-S",
                      "--user", "--group", "--chdir", "--unset"}
GH_VALUE_FLAGS = {"-R", "--repo", "--hostname"}
API_BODY_FLAGS = {"-f", "-F", "--field", "--raw-field", "--input"}
ISSUES_ENDPOINT = re.compile(r"^/?repos/[^/\s]+/[^/\s]+/issues/?(\?.*)?$")
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
HEREDOC_AT = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
GQL_FILE_FLAGS = {"-F", "--field"}
MAX_QUERY_FILE = 1_000_000


def strip_heredocs(command: str) -> str:
    """Drop heredoc bodies: they are a command's input, not commands."""
    out: list[str] = []
    pending: list[str] = []
    i, n = 0, len(command)
    in_s = in_d = in_comment = False
    while i < n:
        c = command[i]
        if c == "\n":
            out.append(c)
            i += 1
            in_comment = False
            if pending and not in_s and not in_d:
                for delim in pending:
                    while i < n:
                        j = command.find("\n", i)
                        line = command[i:] if j < 0 else command[i:j]
                        i = n if j < 0 else j + 1
                        if line.strip() == delim:
                            break
                pending = []
            continue
        if in_comment:
            i += 1
            continue
        if c == "\\" and not in_s:
            out.append(command[i:i + 2])
            i += 2
            continue
        if c == "'" and not in_d:
            in_s = not in_s
        elif c == '"' and not in_s:
            in_d = not in_d
        elif c == "#" and not in_s and not in_d:
            prev = command[i - 1] if i > 0 else " "
            if prev in " \t\n;|&()":
                in_comment = True
                i += 1
                continue
        elif c == "<" and not in_s and not in_d:
            m = HEREDOC_AT.match(command, i)
            if m:
                pending.append(m.group(2))
                i = m.end()
                continue
        out.append(c)
        i += 1
    return "".join(out)


def substitutions(command: str) -> list[str]:
    """Extract bodies of $(...) and `...` command substitutions."""
    found: list[str] = []
    i, n = 0, len(command)
    in_s = in_d = False
    while i < n:
        c = command[i]
        if c == "\\" and not in_s:
            i += 2
            continue
        if c == "'" and not in_d:
            in_s = not in_s
        elif c == '"' and not in_s:
            in_d = not in_d
        elif not in_s and command.startswith("$(", i):
            depth, j = 1, i + 2
            s = d = False
            while j < n and depth > 0:
                ch = command[j]
                if ch == "\\" and not s:
                    j += 2
                    continue
                if ch == "'" and not d:
                    s = not s
                elif ch == '"' and not s:
                    d = not d
                elif not s and not d:
                    if ch == "(":
                        depth += 1
                    elif ch == ")":
                        depth -= 1
                j += 1
            inner = command[i + 2:j - 1]
            found.append(inner)
            found.extend(substitutions(inner))
            i = j
            continue
        elif not in_s and c == "`":
            j = i + 1
            while j < n:
                if command[j] == "\\":
                    j += 2
                    continue
                if command[j] == "`":
                    break
                j += 1
            inner = command[i + 1:j]
            found.append(inner)
            found.extend(substitutions(inner))
            i = j + 1
            continue
        i += 1
    return found


def simple_commands(text: str) -> list[list[str]]:
    """Split shell text into simple commands (lists of words)."""
    cleaned_lines = []
    for line in text.splitlines():
        s = line.lstrip()
        if not s.startswith("#"):
            cleaned_lines.append(line)
    text = "\n".join(cleaned_lines)
    lex = shlex.shlex(text, posix=True, punctuation_chars=";&|()")
    lex.whitespace_split = False
    tokens = list(lex)
    segments: list[list[str]] = []
    cur: list[str] = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if t in SEPARATORS or set(t) <= set(";&|()"):
            if cur:
                segments.append(cur)
                cur = []
            i += 1
            continue
        if not cur and t == "for" and i + 2 < len(tokens) and tokens[i + 2] == "in":
            i += 3
            while i < len(tokens) and tokens[i] not in SEPARATORS and not (set(tokens[i]) <= set(";&|()")):
                i += 1
            continue
        if not cur and len(tokens) > i + 1 and tokens[i + 1] == "()":
            i += 2
            continue
        cur.append(t)
        i += 1
    if cur:
        segments.append(cur)
    return segments


def strip_prefix(words: list[str]) -> list[str]:
    """Strip shell reserved words, env assignments, and wrapper commands."""
    i = 0
    while i < len(words):
        w = words[i]
        if w in RESERVED or ASSIGNMENT.match(w):
            i += 1
            continue
        if os.path.basename(w) in WRAPPERS:
            i += 1
            while i < len(words):
                opt = words[i]
                if opt == "--":
                    i += 1
                    break
                if ASSIGNMENT.match(opt):
                    i += 1
                    continue
                if opt in WRAPPER_VALUE_OPTS:
                    i += 2
                    continue
                if opt.startswith("-"):
                    i += 1
                    continue
                break
            continue
        break
    return words[i:]


def gh_positionals(args: list[str]) -> list[str]:
    """Return positional arguments to `gh`, skipping global value-taking flags."""
    pos: list[str] = []
    i = 0
    while i < len(args):
        a = args[i]
        if a in GH_VALUE_FLAGS:
            i += 2
            continue
        if any(a.startswith(f + "=") for f in GH_VALUE_FLAGS):
            i += 1
            continue
        if not a.startswith("-"):
            pos.append(a)
        i += 1
    return pos


def file_mentions_create(path: str, cwd: str) -> bool:
    if path == "-":
        return True
    p = Path(path) if os.path.isabs(path) else Path(cwd) / path
    try:
        if p.stat().st_size > MAX_QUERY_FILE:
            return True
        return "createIssue" in p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return True


def graphql_files_create(args: list[str], cwd: str) -> bool:
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--input" and i + 1 < len(args):
            if file_mentions_create(args[i + 1], cwd):
                return True
            i += 2
            continue
        if a.startswith("--input="):
            if file_mentions_create(a.split("=", 1)[1], cwd):
                return True
            i += 1
            continue
        val = None
        if a in GQL_FILE_FLAGS and i + 1 < len(args):
            val = args[i + 1]
            i += 2
        elif any(a.startswith(f + "=") for f in GQL_FILE_FLAGS if f.startswith("--")):
            val = a.split("=", 1)[1]
            i += 1
        elif a.startswith("-F") and len(a) > 2:
            val = a[2:]
            i += 1
        else:
            i += 1
            continue
        if val and "=@" in val:
            if file_mentions_create(val.split("=@", 1)[1], cwd):
                return True
    return False


def creates_issue(words: list[str], cwd: str) -> bool:
    words = strip_prefix(words)
    if not words or os.path.basename(words[0]) != "gh":
        return False
    args = words[1:]
    pos = gh_positionals(args)
    if len(pos) >= 2 and pos[0] == "issue" and pos[1] in ("create", "new"):
        return True
    if pos and pos[0] == "api":
        joined = " ".join(args)
        if len(pos) >= 2 and pos[1] == "graphql":
            return "createIssue" in joined or graphql_files_create(args, cwd)
        method = None
        for i, a in enumerate(args):
            if a in ("-X", "--method") and i + 1 < len(args):
                method = args[i + 1].upper()
            elif a.startswith("--method="):
                method = a.split("=", 1)[1].upper()
            elif a.startswith("-X") and len(a) > 2:
                method = a[2:].upper()
        has_body = any(a in API_BODY_FLAGS or any(a.startswith(f + "=") for f in API_BODY_FLAGS
                                                   if f.startswith("--"))
                       for a in args)
        is_post = method == "POST" or (method is None and has_body)
        return is_post and any(ISSUES_ENDPOINT.match(p) for p in pos[1:])
    return False


def deny(reason: str) -> None:
    json.dump({
        "decision": "deny",
        "reason": reason,
    }, sys.stdout)


def main() -> int:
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
    command = ti.get("CommandLine") or ti.get("command") or ""
    if "gh" not in command:
        return 0

    try:
        text = strip_heredocs(command)
        segments = [seg for t in [text, *substitutions(text)] for seg in simple_commands(t)]
    except ValueError:
        return 0

    workspace_paths = data.get("workspacePaths") or []
    cwd = ti.get("Cwd") or (workspace_paths[0] if workspace_paths else None) or data.get("cwd") or os.getcwd()
    if any(creates_issue(seg, cwd) for seg in segments):
        deny(REASON)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
