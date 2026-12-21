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
    - git commit while on `main`  (must create & switch to a feature branch first)
    - git push targeting `main`   (work lands on `main` only via PR review)

  write_file / edit_file / write_to_file / replace_file_content / multi_replace_file_content:
    - warn on hardcoded machine paths (/Users/<u>, /home/<u>, C:\\Users\\) in
      .R / .qmd / .do / .py files. Set ANTIGRAVITY_STRICT_PATHS=1 to hard-deny.

Escape hatch for intentional main-branch commits/pushes: ALLOW_MAIN_BRANCH=1.

Decision protocol (Antigravity PreToolUse):
  exit 0 + JSON {"decision": "deny", "reason": "..."} on stdout.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

# Optional git GLOBAL options
_GO = (r"(?:-C\s+\S+\s+|-c\s+\S+\s+|--git-dir(?:=\S+\s+|\s+\S+\s+)|"
       r"--work-tree(?:=\S+\s+|\s+\S+\s+)|--no-pager\s+|--paginate\s+|-p\s+)*")

# (compiled pattern, human reason, safe alternative)
GIT_DENY = [
    (re.compile(r"\bgit(?:\.exe)?\s+" + _GO + r"reset\s+--hard\b", re.IGNORECASE),
     "git reset --hard discards uncommitted work irrecoverably.",
     "Use `git stash` (recoverable) or reset specific paths."),
    (re.compile(r"\bgit(?:\.exe)?\s+" + _GO + r"clean\b.*(--force\b|(?<![\w-])-[a-z]*f)", re.IGNORECASE),
     "git clean -f/--force deletes UNTRACKED files — including data not yet committed.",
     "Inspect with `git clean -n` first; delete specific paths by hand."),
    (re.compile(r"\bgit(?:\.exe)?\s+" + _GO + r"push\b.*(--force(?![\w-])|(?<!-)\s-f\b)", re.IGNORECASE),
     "git push --force clobbers remote history.",
     "Use `git push --force-with-lease` if you truly must rewrite a branch."),
    (re.compile(r"\bgit(?:\.exe)?\s+" + _GO + r"add\s+(?:--\s+)?(-A\b|--all\b|\.(?:\s|$)|:/)", re.IGNORECASE),
     "Blanket staging (git add -A / . / -- . / :/) can stage data, secrets, or local state. "
     "The /commit skill forbids it.",
     "Stage specific files: `git add path/to/file ...`."),
    (re.compile(r"\bgit(?:\.exe)?\s+" + _GO + r"(checkout|restore)\s+(--\s+)?\.(?:\s|$)", re.IGNORECASE),
     "Mass discard of working-tree changes is irreversible.",
     "Discard specific files, or `git stash` to keep them recoverable."),
]

HARDCODED_PATH = re.compile(r"(/Users/[^/\s'\")]+|/home/[^/\s'\")]+|[A-Za-z]:\\\\Users\\\\[^\\\s'\"]+)")
CODE_EXT = {".R", ".r", ".qmd", ".do", ".py", ".Rmd", ".wls"}
FILE_EDIT_TOOLS = {
    "write_file",
    "edit_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
}

SEPARATORS = {";", "&&", "||", "|", "|&", "&", "(", ")", "\n"}
WRAPPERS = {"command", "builtin", "exec", "nohup", "time", "env", "sudo", "timeout", "nice"}
RESERVED = {"if", "then", "else", "elif", "while", "until", "do", "{", "!"}
WRAPPER_VALUE_OPTS = {"-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U", "-S",
                      "--user", "--group", "--chdir", "--unset"}
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
HEREDOC_AT = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
PUSH_VALUE_FLAGS = {"--repo", "--receive-pack", "--exec", "-o", "--push-option"}
COMMIT_NON_MUTATING_FLAGS = {"--help", "-h", "--dry-run", "--short", "--branch", "--porcelain"}
PUSH_NON_MUTATING_FLAGS = {"--help", "-h", "--dry-run", "-n"}


def deny(reason: str) -> None:
    json.dump({"decision": "deny", "reason": reason}, sys.stdout)


def strip_heredocs(command: str) -> str:
    """Drop heredoc bodies so commit message prose cannot look like executed git commands."""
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
        elif not in_s and not in_d:
            if c == "#" and (i == 0 or command[i - 1] in " \t\n;&|()"):
                in_comment = True
                i += 1
                continue
            if command.startswith("<<", i) and not command.startswith("<<<", i) \
                    and (i == 0 or command[i - 1] != "<"):
                m = HEREDOC_AT.match(command, i)
                if m:
                    pending.append(m.group(2))
                    out.append(m.group(0))
                    i = m.end()
                    continue
        out.append(c)
        i += 1
    return "".join(out)


def simple_commands(command: str) -> list[list[str]]:
    text = command.replace("$(", " ( ").replace("`", " ; ")
    lex = shlex.shlex(text, posix=True, punctuation_chars=";&|()\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    segments, cur = [], []
    for tok in lex:
        if tok in SEPARATORS or set(tok) <= set(";&|()\n"):
            if cur:
                segments.append(cur)
            cur = []
        else:
            cur.append(tok)
    if cur:
        segments.append(cur)
    return segments


def strip_prefix(words: list[str]) -> list[str]:
    i = 0
    while i < len(words):
        w = words[i]
        if w in RESERVED or ASSIGNMENT.match(w):
            i += 1
        elif w == "function":
            i += 2
        elif re.split(r"[\\/]", w)[-1] in WRAPPERS:
            base = re.split(r"[\\/]", w)[-1]
            i += 1
            while i < len(words) and (
                words[i].startswith("-")
                or ASSIGNMENT.match(words[i])
                or (base == "timeout" and re.fullmatch(r"[\d.]+[smhd]?", words[i]))
            ):
                i += 2 if words[i] in WRAPPER_VALUE_OPTS else 1
        else:
            break
    return words[i:]


def prog(word: str) -> str:
    b = re.split(r"[\\/]", word)[-1].lower()
    return b[:-4] if b.endswith(".exe") else b


def current_branch(repo_dir: str) -> str | None:
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_") or k == "GIT_EXEC_PATH"}
    try:
        r = subprocess.run(
            ["git", "symbolic-ref", "--quiet", "--short", "HEAD"],
            cwd=repo_dir,
            env=env,
            capture_output=True,
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8", "replace").strip() or None


def _is_main_ref(ref: str) -> bool:
    r = ref.lstrip("+").strip()
    return r in ("main", "refs/heads/main")


def check_main_branch_guard(command: str, base_cwd: str) -> str | None:
    if os.environ.get("ALLOW_MAIN_BRANCH", "").strip() == "1":
        return None
    if "git" not in command.lower():
        return None
    try:
        segments = simple_commands(command)
    except ValueError:
        return None

    effective_cwd = base_cwd
    for seg in segments:
        words = strip_prefix(seg)
        if not words:
            continue
        if words[0] == "cd" and len(words) >= 2 and not words[1].startswith("-"):
            effective_cwd = os.path.normpath(os.path.join(effective_cwd, os.path.expanduser(words[1])))
            continue
        if prog(words[0]) != "git":
            continue

        repo_cwd = effective_cwd
        i = 1
        while i < len(words) and words[i].startswith("-"):
            flag = words[i]
            if flag == "-C" and i + 1 < len(words):
                repo_cwd = os.path.normpath(os.path.join(repo_cwd, os.path.expanduser(words[i + 1])))
                i += 2
            elif flag.startswith("-C") and len(flag) > 2:
                repo_cwd = os.path.normpath(os.path.join(repo_cwd, os.path.expanduser(flag[2:])))
                i += 1
            elif flag in ("-c", "--git-dir", "--work-tree", "--namespace") and i + 1 < len(words):
                i += 2
            else:
                i += 1

        if i >= len(words):
            continue
        subcmd = words[i]
        sub_args = words[i + 1 :]

        if subcmd == "commit":
            if COMMIT_NON_MUTATING_FLAGS & set(sub_args):
                continue
            if current_branch(repo_cwd) == "main":
                return (
                    "Blocked by git-guardrails: direct commits on 'main' are forbidden. "
                    "Create and switch to a feature branch in its own step first "
                    "(`git checkout -b <branch-name>`), verify HEAD, then commit. "
                    "(Override: ALLOW_MAIN_BRANCH=1 or run in your terminal outside Antigravity.)"
                )

        elif subcmd == "push":
            if PUSH_NON_MUTATING_FLAGS & set(sub_args):
                continue
            pos: list[str] = []
            j = 0
            delete_flag = False
            while j < len(sub_args):
                a = sub_args[j]
                if a == "--":
                    pos.extend(sub_args[j + 1 :])
                    break
                if a in ("-d", "--delete"):
                    delete_flag = True
                    j += 1
                elif a in PUSH_VALUE_FLAGS and j + 1 < len(sub_args):
                    j += 2
                elif a.startswith("-"):
                    j += 1
                else:
                    pos.append(a)
                    j += 1

            refspecs = pos[1:] if len(pos) >= 2 else []
            if not refspecs:
                if current_branch(repo_cwd) == "main":
                    return (
                        "Blocked by git-guardrails: pushing directly from 'main' is forbidden. "
                        "Push a feature branch (`git push -u origin <branch-name>`) and merge via PR. "
                        "(Override: ALLOW_MAIN_BRANCH=1 or run in your terminal outside Antigravity.)"
                    )
            else:
                for rs in refspecs:
                    spec = rs.lstrip("+")
                    if ":" in spec:
                        src, dst = spec.split(":", 1)
                        if _is_main_ref(dst):
                            return (
                                f"Blocked by git-guardrails: pushing refspec '{rs}' directly to 'main' is forbidden. "
                                "Push to a feature branch and open a pull request instead. "
                                "(Override: ALLOW_MAIN_BRANCH=1 or run in your terminal outside Antigravity.)"
                            )
                    else:
                        if _is_main_ref(spec):
                            verb = "deleting" if delete_flag else "pushing directly to"
                            return (
                                f"Blocked by git-guardrails: {verb} 'main' is forbidden. "
                                "Push a feature branch and merge via pull request instead. "
                                "(Override: ALLOW_MAIN_BRANCH=1 or run in your terminal outside Antigravity.)"
                            )
                        if spec == "HEAD" and current_branch(repo_cwd) == "main":
                            return (
                                "Blocked by git-guardrails: pushing 'HEAD' while on 'main' targets 'main' directly. "
                                "Switch to a feature branch first and open a pull request. "
                                "(Override: ALLOW_MAIN_BRANCH=1 or run in your terminal outside Antigravity.)"
                            )
    return None


def main() -> int:
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except (json.JSONDecodeError, EOFError, ValueError):
        return 0
    if not isinstance(data, dict):
        return 0

    tool_call = data.get("toolCall")
    if not isinstance(tool_call, dict):
        return 0
    tool = tool_call.get("name") or ""
    ti = tool_call.get("args") if isinstance(tool_call.get("args"), dict) else {}

    if tool == "run_command":
        cmd = (ti.get("CommandLine") or "").replace("\r", "")
        stripped = strip_heredocs(cmd)
        for pat, reason, alt in GIT_DENY:
            if pat.search(stripped):
                deny(f"Blocked by git-guardrails: {reason} {alt} "
                     f"(override: run it in a terminal yourself, outside Antigravity.)")
                return 0
        workspace_paths = data.get("workspacePaths") or []
        base_cwd = (
            ti.get("Cwd")
            or (workspace_paths[0] if workspace_paths else "")
            or data.get("cwd")
            or os.environ.get("ANTIGRAVITY_PROJECT_DIR")
            or os.getcwd()
        )
        main_deny = check_main_branch_guard(stripped, str(base_cwd))
        if main_deny:
            deny(main_deny)
            return 0
        return 0

    if tool in FILE_EDIT_TOOLS:
        fp = ti.get("Path") or ti.get("path") or ti.get("TargetFile") or ""
        if Path(fp).suffix not in CODE_EXT:
            return 0

        candidates: list[str] = []
        for k in ("Content", "content", "Replacement", "CodeContent", "ReplacementContent"):
            v = ti.get(k)
            if isinstance(v, str):
                candidates.append(v)

        for chunk in (ti.get("Edits") or ti.get("ReplacementChunks") or []):
            if isinstance(chunk, dict):
                for ck in ("Replacement", "ReplacementContent"):
                    v = chunk.get(ck)
                    if isinstance(v, str):
                        candidates.append(v)

        hits = []
        for c in candidates:
            hits.extend(HARDCODED_PATH.findall(c))

        if hits:
            sample = ", ".join(sorted(set(hits))[:3])
            msg = (
                f"Hardcoded machine path(s) in {Path(fp).name}: {sample}. "
                f"Use project-relative paths (`here::here()` in R, `Path(__file__)` in Python, "
                f"relative paths from repo root in Stata) — hardcoded paths break co-authors and "
                f"replication packages, and in restricted-data environments leak directory usernames."
            )
            if os.environ.get("ANTIGRAVITY_STRICT_PATHS") == "1":
                deny("Blocked by git-guardrails (ANTIGRAVITY_STRICT_PATHS=1): " + msg)
            else:
                sys.stderr.write(f"[git-guardrails WARNING] {msg}\n")
        return 0

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)  # fail-open on unexpected hook errors — don't brick the session
