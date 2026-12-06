#!/usr/bin/env python3
"""
Session-Log Auto-Writer Hook (Stop)

A Stop hook that writes the session log.
On each Stop, when the working tree has changed since the last auto-entry,
it appends a structured entry to today's session log
(quality_reports/session_logs/YYYY-MM-DD_auto.md, created if absent):
  - timestamp
  - changed files (git status --porcelain, capped)
  - active plan + status (most recent non-completed plan)
  - compile-completion note: any Slides/*.tex or Quarto/*.qmd newer than
    its compiled output (.pdf / .html). Set ANTIGRAVITY_COMPILE_GATE=block to
    ask Antigravity to compile before stopping.

Protocol (Antigravity Stop):
  exit 0 + JSON {"decision": "continue", "reason": "..."} to keep working, or exit 0 / {} to stop.
"""

from __future__ import annotations

import json
import os
import sys
import hashlib
import re
import subprocess
from pathlib import Path
from datetime import datetime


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
            capture_output=True, text=True, timeout=5,
        )
        return out.stdout if out.returncode == 0 else ""
    except Exception:
        return ""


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


def main() -> int:
    try:
        hook_input = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError):
        hook_input = {}

    workspace_paths = hook_input.get("workspacePaths", [])
    project_dir = ""
    if workspace_paths and isinstance(workspace_paths, list):
        project_dir = workspace_paths[0]
    if not project_dir:
        project_dir = os.environ.get("ANTIGRAVITY_PROJECT_DIR", "") or os.getcwd()

    if not project_dir or not Path(project_dir).is_dir():
        return 0

    status = _git(project_dir, "status", "--porcelain")
    if not status.strip():
        return 0  # nothing changed

    state_path = get_state_dir(project_dir) / "session-log-state.json"
    status_hash = hashlib.md5(status.encode()).hexdigest()
    try:
        prev = json.loads(state_path.read_text()).get("last_hash")
    except Exception:
        prev = None
    if status_hash == prev:
        return 0  # already logged

    logs = Path(project_dir) / "quality_reports" / "session_logs"
    logs.mkdir(parents=True, exist_ok=True)
    today = datetime.now().strftime("%Y-%m-%d")
    log_file = logs / f"{today}_auto.md"
    new_file = not log_file.exists()

    changed = [ln for ln in status.splitlines() if ln.strip()][:30]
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
        state_path.write_text(json.dumps({"last_hash": status_hash}))
    except Exception:
        pass

    sys.stderr.write(f"[session-log] appended {len(changed)} change(s) to {log_file.name}\n")

    # Opt-in compile gate: turn the uncompiled note into a continue decision.
    if flagged and os.environ.get("ANTIGRAVITY_COMPILE_GATE", "") == "block":
        reason = ("Uncompiled artifacts before stop: " + "; ".join(flagged) +
                  ". Run /compile-latex or /deploy, or set ANTIGRAVITY_COMPILE_GATE= to disable this gate.")
        json.dump({"decision": "continue", "reason": reason}, sys.stdout)

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)  # fail open
