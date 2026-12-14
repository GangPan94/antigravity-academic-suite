#!/usr/bin/env python3
"""
PR Merge Guard Hook (PreToolUse, run_command / Bash)

Requires formal GitHub pull request approval before merging a PR via `gh`:
  - Collaborator / multi-maintainer PRs: `reviewDecision == "APPROVED"` is strictly
    required.
  - Solo-author PRs (where GitHub forbids self-approval): allowed only when the
    authenticated `gh` viewer is the PR author, no reviewer has an active
    `CHANGES_REQUESTED` review, and the PR author has submitted a `COMMENTED`
    formal review (`gh pr review --comment`) pinned to the current `headRefOid`
    containing `FORMAL REVIEW APPROVED` or `SOLO-REVIEW APPROVED`.

No environment-variable bypass. Fails closed if `gh` is missing, times out,
exits non-zero, or returns invalid JSON.

Intercepted (anywhere in a simple command, compound line, $(...), or after a
shell control word — if/then/else, while/until/do, for, { }, !):
  - `gh pr merge [selector]` (except `--help`, `-h`, `--disable-auto`)
      Queries `gh pr view [<selector>] [--repo <o>/<r>] --json number,url,reviewDecision,author,headRefOid,reviews`
      and enforces the policy above.
  - `gh api ... repos/<o>/<r>/pulls/<N>/merge` (when PUT/POST or carrying body flags)
      Checks the same live approval policy via `gh pr view`.
  - `gh api graphql ... mergePullRequest` (inline or in `--input` / `-F @FILE`)
      Denied directly; use `gh pr merge <N>` after obtaining formal approval.

Allowed and silent:
  - `gh pr view/list/review/checkout/create/checks`, `gh pr merge --help/--disable-auto`
  - `GET` requests to `repos/<o>/<r>/pulls/<N>/merge`
  - Quoted mentions, comments, heredoc bodies, non-run_command tools, malformed hook JSON

Decision protocol (Antigravity PreToolUse):
  exit 0 + JSON {"decision": "deny", "reason": "..."} on stdout.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import subprocess
import sys

SEPARATORS = {";", "&&", "||", "|", "|&", "&", "(", ")", "\n"}
WRAPPERS = {"command", "builtin", "exec", "nohup", "time", "env", "sudo"}
RESERVED = {"if", "then", "else", "elif", "while", "until", "do", "{", "!"}
WRAPPER_VALUE_OPTS = {
    "-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U", "-S",
    "--user", "--group", "--chdir", "--unset",
}
GH_GLOBAL_VALUE_FLAGS = {"-R", "--repo", "--hostname"}
PR_MERGE_VALUE_FLAGS = {
    "-b", "--body", "-F", "--body-file", "-t", "--subject",
    "--match-head-commit", "-A", "--author-email",
}
PR_MERGE_ALLOW_FLAGS = {"--help", "-h", "--disable-auto"}
API_BODY_FLAGS = {"-f", "-F", "--field", "--raw-field", "--input"}
GQL_FILE_FLAGS = {"-F", "--field"}
REST_MERGE_ENDPOINT = re.compile(
    r"^/?repos/([^/\s]+)/([^/\s]+)/pulls/(\d+)/merge/?(\?.*)?$"
)
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
HEREDOC_AT = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
MAX_QUERY_FILE = 1_000_000
TIMEOUT_S = 4
VIEWER_TIMEOUT_S = 3
SOLO_APPROVAL_RE = re.compile(r"\b(?:FORMAL REVIEW APPROVED|SOLO-REVIEW APPROVED)\b")

INVISIBLE_RE = re.compile(
    "[\x00-\x1f\x7f-\x9f"
    "\N{ZERO WIDTH SPACE}-\N{RIGHT-TO-LEFT MARK}"
    "\N{LEFT-TO-RIGHT EMBEDDING}-\N{RIGHT-TO-LEFT OVERRIDE}"
    "\N{WORD JOINER}-\N{INVISIBLE PLUS}"
    "\N{LEFT-TO-RIGHT ISOLATE}-\N{POP DIRECTIONAL ISOLATE}"
    "\N{ZERO WIDTH NO-BREAK SPACE}]"
)


def _clean(text: str | None, limit: int = 120) -> str:
    cleaned = " ".join(INVISIBLE_RE.sub("", text or "").split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: max(0, limit - 1)].rstrip() + "…"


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
        elif not in_s and not in_d:
            if c == "#" and (i == 0 or command[i - 1] in " \t\n;&|()"):
                in_comment = True
                i += 1
                continue
            if (
                command.startswith("<<", i)
                and not command.startswith("<<<", i)
                and (i == 0 or command[i - 1] != "<")
            ):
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
    """Split a shell line into the word lists of its simple commands."""
    text = command.replace("$(", " ( ").replace("`", " ; ")
    lex = shlex.shlex(text, posix=True, punctuation_chars=";&|()\n")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    segments: list[list[str]] = []
    cur: list[str] = []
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


def substitutions(text: str) -> list[str]:
    """Bodies of $(...) and `...` the shell would run — including inside double quotes."""
    out: list[str] = []
    i, n, in_s, in_d = 0, len(text), False, False
    while i < n:
        c = text[i]
        if c == "\\" and not in_s:
            i += 2
            continue
        if c == "'" and not in_d:
            in_s = not in_s
        elif c == '"' and not in_s:
            in_d = not in_d
        elif not in_s and text.startswith("$((", i):
            i += 3
            continue
        elif not in_s and text.startswith("$(", i):
            depth, j = 1, i + 2
            while j < n and depth:
                depth += {"(": 1, ")": -1}.get(text[j], 0)
                j += 1
            body = text[i + 2:j - 1]
            out += [body, *substitutions(body)]
            i = j
            continue
        elif not in_s and c == "`":
            j = text.find("`", i + 1)
            if j < 0:
                break
            out.append(text[i + 1:j])
            i = j + 1
            continue
        i += 1
    return out


def strip_prefix(words: list[str]) -> list[str]:
    """Drop leading reserved words, VAR=value assignments and wrappers (env, ...)."""
    i = 0
    while i < len(words):
        w = words[i]
        if w in RESERVED or ASSIGNMENT.match(w):
            i += 1
        elif w == "function":
            i += 2
        elif w in WRAPPERS:
            i += 1
            while i < len(words) and words[i].startswith("-"):
                i += 2 if words[i] in WRAPPER_VALUE_OPTS else 1
        else:
            break
    return words[i:]


def prog(word: str) -> str:
    """The program a command word names: basename on either separator, lower-cased, `.exe` stripped."""
    b = re.split(r"[\\/]", word)[-1].lower()
    return b[:-4] if b.endswith(".exe") else b


def gh_positionals(args: list[str], extra_value_flags: set[str] | None = None) -> list[str]:
    """gh's non-flag words, skipping values of flags that take one."""
    val_flags = set(GH_GLOBAL_VALUE_FLAGS)
    if extra_value_flags:
        val_flags |= extra_value_flags
    out: list[str] = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            out.extend(args[i + 1:])
            break
        if a in val_flags:
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        out.append(a)
        i += 1
    return out


def extract_repo_flag(args: list[str]) -> str | None:
    for i, a in enumerate(args):
        if a in ("-R", "--repo") and i + 1 < len(args):
            return args[i + 1]
        if a.startswith("--repo="):
            return a.split("=", 1)[1]
        if a.startswith("-R") and not a.startswith("--") and len(a) > 2:
            return a[2:]
    return None


def graphql_files_merge(args: list[str], cwd: str) -> bool:
    """True when a query file the command reads holds mergePullRequest — or cannot be read."""
    paths: list[str] = []
    for i, a in enumerate(args):
        if a == "--input" and i + 1 < len(args):
            paths.append(args[i + 1])
        elif a.startswith("--input="):
            paths.append(a.split("=", 1)[1])
        elif a in GQL_FILE_FLAGS and i + 1 < len(args) and "=@" in args[i + 1]:
            paths.append(args[i + 1].split("=@", 1)[1])
        elif a.startswith("-F") and not a.startswith("--") and "=@" in a[2:]:
            paths.append(a[2:].split("=@", 1)[1])
        elif a.startswith("--field=") and "=@" in a[len("--field="):]:
            paths.append(a[len("--field="):].split("=@", 1)[1])
    for p in paths:
        if p == "-":
            return True
        full = os.path.join(cwd, os.path.expanduser(p))
        try:
            with open(full, encoding="utf-8", errors="replace") as f:
                if "mergePullRequest" in f.read(MAX_QUERY_FILE):
                    return True
        except OSError:
            return True
    return False


def _get_gh_viewer(cwd: str) -> tuple[str | None, str | None]:
    """Return (viewer_login, error_reason) via `gh api user --jq .login`."""
    try:
        r = subprocess.run(
            ["gh", "api", "user", "--jq", ".login"],
            cwd=cwd if os.path.isdir(cwd) else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=VIEWER_TIMEOUT_S,
        )
    except subprocess.TimeoutExpired:
        return None, f"`gh api user` timed out after {VIEWER_TIMEOUT_S}s"
    except OSError as exc:
        return None, f"failed to run `gh api user` ({exc})"
    if r.returncode != 0:
        err = _clean(r.stderr.strip() or r.stdout.strip() or f"exit {r.returncode}", 120)
        return None, f"`gh api user` failed ({err})"
    login = (r.stdout or "").strip().splitlines()[0].strip() if (r.stdout or "").strip() else ""
    if not login:
        return None, "`gh api user` returned an empty login"
    return login, None


def _has_active_changes_requested(reviews: list) -> bool:
    latest_by_reviewer: dict[str, str] = {}
    for rev in reviews:
        if not isinstance(rev, dict):
            continue
        state = str(rev.get("state") or "").upper()
        if state not in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            continue
        login = str((rev.get("author") or {}).get("login") or "").strip().lower()
        if login:
            latest_by_reviewer[login] = state
    return "CHANGES_REQUESTED" in latest_by_reviewer.values()


def _has_solo_author_approval(info: dict) -> str | None:
    """Return PR author login if a commit-pinned solo-author approval comment exists, else None."""
    pr_author = str((info.get("author") or {}).get("login") or "").strip()
    head_oid = str(info.get("headRefOid") or "").strip()
    reviews = info.get("reviews")
    if not pr_author or not head_oid or not isinstance(reviews, list):
        return None
    if _has_active_changes_requested(reviews):
        return None
    for rev in reviews:
        if not isinstance(rev, dict):
            continue
        rev_author = str((rev.get("author") or {}).get("login") or "").strip()
        rev_state = str(rev.get("state") or "").upper()
        rev_commit = str((rev.get("commit") or {}).get("oid") or "").strip()
        rev_body = str(rev.get("body") or "")
        if (
            rev_author.lower() == pr_author.lower()
            and rev_state == "COMMENTED"
            and rev_commit == head_oid
            and SOLO_APPROVAL_RE.search(rev_body)
        ):
            return pr_author
    return None


def check_pr_approved(selector: str | None, repo: str | None, cwd: str) -> str | None:
    """Return None if PR has formal approval (or commit-pinned solo-author approval), else denial."""
    if not shutil.which("gh"):
        return (
            "Blocked by pr-merge-guard: `gh` CLI was not found on PATH, so formal "
            "GitHub PR review approval cannot be verified."
        )
    cmd = ["gh", "pr", "view"]
    if selector:
        cmd.append(selector)
    if repo:
        cmd.extend(["--repo", repo])
    cmd.extend(["--json", "number,url,reviewDecision,author,headRefOid,reviews"])

    try:
        r = subprocess.run(
            cmd,
            cwd=cwd if os.path.isdir(cwd) else None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_S,
        )
    except subprocess.TimeoutExpired:
        return (
            f"Blocked by pr-merge-guard: `gh pr view` timed out after {TIMEOUT_S}s, "
            "so formal GitHub PR review approval could not be verified."
        )
    except OSError as exc:
        return (
            f"Blocked by pr-merge-guard: failed to run `gh pr view` ({exc}), "
            "so formal GitHub PR review approval could not be verified."
        )

    if r.returncode != 0:
        err = _clean(r.stderr.strip() or r.stdout.strip() or f"exit {r.returncode}", 160)
        return (
            f"Blocked by pr-merge-guard: unable to verify PR approval via `gh pr view` ({err}). "
            "Merging requires a verified formal GitHub review."
        )

    try:
        info = json.loads(r.stdout or "{}")
    except ValueError:
        return (
            "Blocked by pr-merge-guard: `gh pr view` returned invalid JSON, "
            "so formal GitHub PR review approval could not be verified."
        )

    if not isinstance(info, dict):
        return (
            "Blocked by pr-merge-guard: unexpected `gh pr view` output; "
            "cannot verify PR approval."
        )

    decision = info.get("reviewDecision")
    if decision == "APPROVED":
        return None

    pr_num = info.get("number")
    pr_ref = f"PR #{pr_num}" if pr_num is not None else (f"PR {selector}" if selector else "current branch PR")
    pr_url = _clean(str(info.get("url") or ""), 120)
    url_note = f" ({pr_url})" if pr_url else ""
    status_label = _clean(str(decision or "NONE"), 40)

    if decision != "CHANGES_REQUESTED":
        candidate_author = _has_solo_author_approval(info)
        if candidate_author:
            viewer, viewer_err = _get_gh_viewer(cwd)
            if viewer_err:
                return (
                    f"Blocked by pr-merge-guard: {pr_ref}{url_note} has a solo-author review candidate, "
                    f"but {viewer_err} so author identity could not be verified."
                )
            if viewer and viewer.lower() == candidate_author.lower():
                return None

    return (
        f"Blocked by pr-merge-guard: {pr_ref}{url_note} has reviewDecision={status_label!r}, "
        "not 'APPROVED'. Collaborator PRs require `gh pr review <N> --approve`; "
        "solo-author PRs (with no active CHANGES_REQUESTED) require a commit-pinned review comment on HEAD: "
        "`gh pr review <N> --comment --body \"FORMAL REVIEW APPROVED: <notes>\"`."
    )


def merge_deny_reason(words: list[str], cwd: str) -> str | None:
    words = strip_prefix(words)
    if not words or prog(words[0]) != "gh":
        return None
    args = words[1:]
    pos = gh_positionals(args, PR_MERGE_VALUE_FLAGS)

    if len(pos) >= 2 and pos[0] == "pr" and pos[1] == "merge":
        if any(a in PR_MERGE_ALLOW_FLAGS for a in args):
            return None
        selector = pos[2] if len(pos) >= 3 else None
        repo = extract_repo_flag(args)
        return check_pr_approved(selector, repo, cwd)

    if pos and pos[0] == "api":
        api_pos = gh_positionals(args)
        if len(api_pos) >= 2 and api_pos[1] == "graphql":
            joined = " ".join(args)
            if "mergePullRequest" in joined or graphql_files_merge(args, cwd):
                return (
                    "Blocked by pr-merge-guard: GraphQL `mergePullRequest` mutations bypass "
                    "formal review checks. Obtain formal GitHub `APPROVED` review and use `gh pr merge`."
                )
            return None

        method = None
        for i, a in enumerate(args):
            if a in ("-X", "--method") and i + 1 < len(args):
                method = args[i + 1].upper()
            elif a.startswith("--method="):
                method = a.split("=", 1)[1].upper()
            elif a.startswith("-X") and len(a) > 2:
                method = a[2:].upper()
        has_body = any(
            a in API_BODY_FLAGS
            or any(a.startswith(f + "=") for f in API_BODY_FLAGS if f.startswith("--"))
            for a in args
        )
        is_mutating = (method in ("PUT", "POST", "PATCH")) or (method is None and has_body)
        if is_mutating:
            for p in api_pos[1:]:
                m = REST_MERGE_ENDPOINT.match(p)
                if m:
                    owner, repo_name, pr_num = m.group(1), m.group(2), m.group(3)
                    repo = None if ("{" in owner or "{" in repo_name) else f"{owner}/{repo_name}"
                    return check_pr_approved(pr_num, repo, cwd)

    return None


def deny(reason: str) -> None:
    json.dump({"decision": "deny", "reason": reason}, sys.stdout)


def main() -> int:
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
    command = (ti.get("CommandLine") or ti.get("command") or "").replace("\r", "")
    if "gh" not in command.lower():
        return 0
    try:
        text = strip_heredocs(command)
        segments = [seg for t in [text, *substitutions(text)] for seg in simple_commands(t)]
    except ValueError:
        return 0

    workspace_paths = data.get("workspacePaths") or []
    cwd = (
        ti.get("Cwd")
        or (workspace_paths[0] if workspace_paths else "")
        or data.get("cwd")
        or os.getcwd()
    )
    effective_cwd = cwd
    for seg in segments:
        stripped = strip_prefix(seg)
        if stripped and stripped[0] == "cd" and len(stripped) >= 2 and not stripped[1].startswith("-"):
            effective_cwd = os.path.normpath(os.path.join(effective_cwd, os.path.expanduser(stripped[1])))
            continue
        reason = merge_deny_reason(seg, effective_cwd)
        if reason:
            deny(reason)
            return 0
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
