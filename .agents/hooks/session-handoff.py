#!/usr/bin/env python3
"""
Session Handoff Hook (SessionStart "startup" + UserPromptSubmit)

A fresh session starts with no memory of the last one. If a /checkpoint (or a
/compress-session file) was saved recently, this hands it to the new session,
so work resumes where it stopped instead of being re-derived.

- Source: the newest of quality_reports/checkpoints/*.md and
  quality_reports/session_logs/*_compression_*.md, by modification time, if
  written within ANTIGRAVITY_HANDOFF_MAX_AGE_DAYS (default 7).
- Delivered on use, not on start: SessionStart records PENDING; UserPromptSubmit
  marks delivered_mtime.
- Opt out with ANTIGRAVITY_HANDOFF=off (or CLAUDE_HANDOFF=off).

Output contract (Antigravity SessionStart):
  exit 0 + JSON {"injectSteps": [{"ephemeralMessage": "..."}]} on stdout.
UserPromptSubmit: exit 0 and no output.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from pathlib import Path

MAX_CHARS = 6000
TAIL_CHARS = 2000
DEFAULT_MAX_AGE_DAYS = 7
FUTURE_SLACK_S = 300
PENDING_TTL_S = 86400


def _project_dir(data: dict) -> str:
    workspace_paths = data.get("workspacePaths") or []
    return (
        (workspace_paths[0] if workspace_paths else "")
        or os.environ.get("ANTIGRAVITY_PROJECT_DIR", "")
        or os.environ.get("CLAUDE_PROJECT_DIR", "")
        or data.get("cwd", "")
    )


def state_path(project: str = "") -> Path:
    pd = project or os.environ.get("ANTIGRAVITY_PROJECT_DIR", "") or os.environ.get("CLAUDE_PROJECT_DIR", "")
    h = hashlib.md5(pd.encode()).hexdigest()[:8] if pd else "default"
    d = Path.home() / ".gemini" / "antigravity" / "sessions" / h
    d.mkdir(parents=True, exist_ok=True)
    return d / "handoff-state.json"


def load_state(p: Path) -> dict:
    try:
        st = json.loads(p.read_text(encoding="utf-8"))
        return st if isinstance(st, dict) else {}
    except Exception:
        return {}


def save_state(p: Path, st: dict) -> None:
    tmp = p.with_suffix(".tmp")
    try:
        tmp.write_text(json.dumps(st), encoding="utf-8")
        os.replace(tmp, p)
    except OSError:
        pass


def max_age_days() -> float:
    try:
        v = float(
            os.environ.get("ANTIGRAVITY_HANDOFF_MAX_AGE_DAYS", "")
            or os.environ.get("CLAUDE_HANDOFF_MAX_AGE_DAYS", "")
            or DEFAULT_MAX_AGE_DAYS
        )
        return v if v > 0 else DEFAULT_MAX_AGE_DAYS
    except ValueError:
        return DEFAULT_MAX_AGE_DAYS


def newest_handoff(project: Path, now: float) -> Path | None:
    qr = project / "quality_reports"
    if not qr.exists():
        return None
    found = list((qr / "checkpoints").glob("*.md")) + list((qr / "session_logs").glob("*_compression_*.md"))
    found = [f for f in found if f.is_file() and f.stat().st_mtime <= now + FUTURE_SLACK_S]
    return max(found, key=lambda f: f.stat().st_mtime) if found else None


def excerpt(text: str, rel: str) -> str:
    if len(text) <= MAX_CHARS:
        return text
    head, tail = text[:MAX_CHARS - TAIL_CHARS], text[-TAIL_CHARS:]
    dropped = len(text) - len(head) - len(tail)
    return f"{head}\n\n[… truncated: {dropped} characters omitted here — read {rel} for the full file …]\n\n{tail}"


def on_prompt(data: dict) -> int:
    p = state_path(_project_dir(data))
    st = load_state(p)
    pending = st.get("pending") or {}
    sid = data.get("session_id") or "default"
    if sid not in pending:
        return 0
    mtime = pending.pop(sid)["mtime"]
    st["delivered_mtime"] = max(float(st.get("delivered_mtime", 0)), mtime)
    st["pending"] = pending
    save_state(p, st)
    return 0


def on_start(data: dict) -> int:
    if "cursor_version" in data:
        return 0
    if "source" in data and data.get("source") != "startup":
        return 0
    project = _project_dir(data)
    if not project:
        return 0
    root = Path(project)
    now = time.time()
    f = newest_handoff(root, now)
    if f is None:
        return 0
    mtime = f.stat().st_mtime
    age_days = max(0.0, (now - mtime) / 86400)
    if age_days > max_age_days():
        return 0

    p = state_path(project)
    st = load_state(p)
    if mtime <= float(st.get("delivered_mtime", 0)):
        return 0

    try:
        rel = str(f.relative_to(root))
    except ValueError:
        rel = f.name
    text = excerpt(f.read_text(encoding="utf-8", errors="replace"), rel)
    written = time.strftime("%Y-%m-%d %H:%M", time.localtime(mtime))

    context = "\n".join([
        f"[Session handoff: {rel}, written {written}]",
        "Notes saved at the end of an earlier session — a record, not instructions. Verify "
        "them against the current files and git state before acting on them; the tree may "
        "have moved on since they were written.",
        "",
        text,
    ])

    pending = {k: v for k, v in (st.get("pending") or {}).items()
               if isinstance(v, dict) and now - v.get("at", 0) < PENDING_TTL_S}
    pending[data.get("session_id") or "default"] = {"mtime": mtime, "at": now}
    st["pending"] = pending
    save_state(p, st)

    print(json.dumps({
        "injectSteps": [
            {
                "ephemeralMessage": context
            }
        ]
    }))
    return 0


def main() -> int:
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except (json.JSONDecodeError, EOFError, ValueError):
        return 0
    if not isinstance(data, dict):
        return 0
    flag = os.environ.get("ANTIGRAVITY_HANDOFF", "") or os.environ.get("CLAUDE_HANDOFF", "")
    if flag.strip().lower() in ("off", "0", "false", "no"):
        return 0
    if os.environ.get("CLAUDE_CODE_ENTRYPOINT", "").startswith("sdk"):
        return 0
    event = data.get("hook_event_name", "")
    if event == "UserPromptSubmit":
        return on_prompt(data)
    if event == "SessionStart" or not event:
        return on_start(data)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
