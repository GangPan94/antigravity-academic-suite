#!/usr/bin/env python3
"""
Session-Log Auto-Writer Hook (Stop)

On each Stop, when the working tree has changed since the last auto-entry,
appends a structured entry to today's session log
(quality_reports/session_logs/YYYY-MM-DD_auto.md, created if absent).

Optional opt-in blocking gates (both guarded by `continuationActive`):
  - `ANTIGRAVITY_COMPILE_GATE=block`: refuse stop when Slides/*.tex or Quarto/*.qmd
    is newer than its compiled artifact.
  - `ANTIGRAVITY_STOP_CHECK=<cmd>`: run a fast binary check command (5s timeout
    to stay under `.agents/hooks.json`'s 10s hook budget, fail-open on timeout)
    and refuse stop when it exits non-zero. Runs on any dirty working tree
    regardless of whether the git status path list changed since the last stop.

Protocol (Antigravity Stop):
  exit 0 + JSON {"decision": "continue", "reason": "..."} to keep working, or exit 0 / {} to stop.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def get_state_dir(project_dir: str) -> Path:
    if not project_dir:
        d = Path.home() / ".gemini" / "antigravity" / "sessions" / "default"
    else:
        h = hashlib.md5(project_dir.encode()).hexdigest()[:8]
        d = Path.home() / ".gemini" / "antigravity" / "sessions" / h
    d.mkdir(parents=True, exist_ok=True)
    return d


def _git(project_dir: str, *args: str) -> str:
    try:
        out = subprocess.run(
            ["git", "-C", project_dir, *args],
            capture_output=True, timeout=5,
        )
        return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else ""
    except Exception:
        return ""


def _porcelain_entries(status: str) -> list[str]:
    """`git status --porcelain -z` as one readable line per entry."""
    fields, entries, i = status.split("\0"), [], 0
    while i < len(fields):
        f = fields[i]
        i += 1
        if not f.strip():
            continue
        if f[:1] in "RC" or f[1:2] in "RC":
            if i < len(fields):
                f = f"{f} <- {fields[i]}"
                i += 1
        entries.append(f)
    return entries


def active_plan(project_dir: str) -> str | None:
    plans = Path(project_dir) / "quality_reports" / "plans"
    if not plans.is_dir():
        return None
    files = sorted(plans.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True)
    for p in files[:3]:
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        m = re.search(r"^\s*\**\s*status\s*\**\s*:\s*\**\s*"
                      r"(draft|approved|completed|implemented|in[ -]?progress)",
                      text, re.IGNORECASE | re.MULTILINE)
        v = m.group(1).lower() if m else "in-progress"
        if v.startswith(("completed", "implemented")):
            continue
        status = "APPROVED" if v.startswith("approved") else ("DRAFT" if v.startswith("draft") else "in-progress")
        return f"{p.name} ({status})"
    return None


def uncompiled(project_dir: str) -> list[str]:
    """Slides/*.tex newer than its .pdf, Quarto/*.qmd newer than its .html."""
    flagged: list[str] = []
    root = Path(project_dir)
    for src, out_ext in ((root / "Slides", ".pdf"), (root / "Quarto", ".html")):
        if not src.is_dir():
            continue
        for f in src.glob("*.tex" if out_ext == ".pdf" else "*.qmd"):
            out = f.with_suffix(out_ext)
            try:
                if not out.exists() or f.stat().st_mtime > out.stat().st_mtime:
                    flagged.append(f"{f.relative_to(root)} → no fresh {out_ext}")
            except Exception:
                continue
    return flagged


def run_stop_check(project_dir: str, cmd: str) -> str | None:
    """Run opt-in ANTIGRAVITY_STOP_CHECK; return a concise failure reason or None."""
    try:
        r = subprocess.run(
            cmd,
            shell=True,
            cwd=project_dir,
            capture_output=True,
            timeout=5,
        )
    except subprocess.TimeoutExpired:
        sys.stderr.write("[session-log] ANTIGRAVITY_STOP_CHECK timed out after 5s; allowing stop\n")
        return None
    except OSError as exc:
        sys.stderr.write(f"[session-log] ANTIGRAVITY_STOP_CHECK failed to start: {exc}\n")
        return None
    if r.returncode == 0:
        return None
    err = r.stderr.decode("utf-8", "replace").strip()
    std = r.stdout.decode("utf-8", "replace").strip()
    out = err if err else std
    if len(out) > 400:
        out = out[-400:]
    detail = f": {out}" if out else ""
    return (
        f"ANTIGRAVITY_STOP_CHECK failed (exit {r.returncode}){detail}. "
        "Fix the check or unset ANTIGRAVITY_STOP_CHECK to disable this gate."
    )


def main() -> int:
    try:
        hook_input = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except (ValueError, EOFError):
        hook_input = {}
    if not isinstance(hook_input, dict):
        hook_input = {}

    if hook_input.get("continuationActive", False):
        return 0

    workspace_paths = hook_input.get("workspacePaths") or []
    project_dir = (
        (workspace_paths[0] if workspace_paths else "")
        or os.environ.get("ANTIGRAVITY_PROJECT_DIR", "")
        or hook_input.get("cwd", "")
        or os.getcwd()
    )
    if not project_dir or not Path(project_dir).is_dir():
        return 0

    status = _git(project_dir, "-c", "core.quotepath=off", "status", "--porcelain", "-z")
    if not status.strip("\0 \n"):
        return 0

    reasons: list[str] = []
    state_path = get_state_dir(project_dir) / "session-log-state.json"
    status_hash = hashlib.md5(status.encode()).hexdigest()
    try:
        prev = json.loads(state_path.read_text(encoding="utf-8")).get("last_hash")
    except Exception:
        prev = None

    if status_hash != prev:
        logs = Path(project_dir) / "quality_reports" / "session_logs"
        logs.mkdir(parents=True, exist_ok=True)
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = logs / f"{today}_auto.md"
        new_file = not log_file.exists()

        changed = _porcelain_entries(status)[:30]
        plan = active_plan(project_dir)
        flagged = uncompiled(project_dir)

        lines = []
        if new_file:
            lines.append(f"# Session Log — {today} (auto)\n")
            lines.append("_Auto-written by the Stop hook on each meaningful change-set. "
                         "Narrative notes welcome alongside._\n")
        lines.append(f"\n## {datetime.now().strftime('%H:%M')} — {len(changed)} file(s) touched")
        if plan:
            lines.append(f"\n**Active plan:** {plan}")
        lines.append("\n**Changed:**")
        lines.extend(f"- `{ln.strip()}`" for ln in changed)
        if flagged:
            lines.append("\n**Uncompiled artifacts:**")
            lines.extend(f"- {x}" for x in flagged)
        lines.append("")

        try:
            with open(log_file, "a", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        except Exception:
            return 0

        try:
            state_path.write_text(json.dumps({"last_hash": status_hash}), encoding="utf-8")
        except Exception:
            pass

        sys.stderr.write(f"[session-log] appended {len(changed)} change(s) to {log_file.name}\n")

        compile_gate = os.environ.get("ANTIGRAVITY_COMPILE_GATE", "")
        if flagged and compile_gate == "block":
            reasons.append(
                "Uncompiled artifacts before stop: " + "; ".join(flagged) +
                ". Run /compile-latex or /deploy, or set ANTIGRAVITY_COMPILE_GATE= to disable this gate."
            )

    stop_check = os.environ.get("ANTIGRAVITY_STOP_CHECK", "").strip()
    if stop_check:
        check_reason = run_stop_check(project_dir, stop_check)
        if check_reason:
            reasons.append(check_reason)

    if reasons:
        json.dump({"decision": "continue", "reason": " | ".join(reasons)}, sys.stdout)

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
