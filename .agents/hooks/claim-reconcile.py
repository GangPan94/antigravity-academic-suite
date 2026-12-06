#!/usr/bin/env python3
"""
Numeric-Claim Reconciliation Hook (PostToolUse)

Fires on write_to_file / replace_file_content to:
  - scripts/**/*.{R,do,py,jl}        (analysis code)
  - scripts/**/_outputs/**           (regenerated outputs)
when a passport (quality_reports/passports/*.yaml) exists. It counts the
passport claims whose `source_file`/`output_file` mentions the changed
file and logs a notification. Throttled to once per changed file per session.

PostToolUse output: exit 0 + JSON {} on stdout.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import hashlib
from pathlib import Path

WATCH = re.compile(r"(^|/)scripts/.*\.(R|r|do|py|jl)$|(^|/)scripts/.*/_outputs/")
THROTTLE_S = 300


def get_state_dir(project_dir: str) -> Path:
    h = hashlib.md5(project_dir.encode()).hexdigest()[:8] if project_dir else "default"
    d = Path.home() / ".gemini" / "antigravity" / "sessions" / h
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError):
        return 0

    tool_call = data.get("toolCall", {}) or {}
    ti = tool_call.get("args") or data.get("tool_input", {}) or {}
    fp = ti.get("TargetFile") or ti.get("file_path") or ti.get("path", "")
    if not fp or not WATCH.search(fp):
        return 0

    workspace_paths = data.get("workspacePaths", [])
    project_dir = workspace_paths[0] if workspace_paths else (os.environ.get("ANTIGRAVITY_PROJECT_DIR", "") or data.get("cwd", "") or os.getcwd())
    if not project_dir:
        return 0

    passports = sorted((Path(project_dir) / "quality_reports" / "passports").glob("*.yaml"))
    if not passports:
        return 0

    try:
        changed = str(Path(fp).resolve().relative_to(Path(project_dir).resolve()))
    except Exception:
        changed = Path(fp).name

    st_path = get_state_dir(project_dir) / "claim-reconcile-state.json"
    try:
        st = json.loads(st_path.read_text())
    except Exception:
        st = {}
    now = time.time()
    if now - st.get(changed, 0) < THROTTLE_S:
        return 0
    st[changed] = now
    try:
        st_path.write_text(json.dumps(st))
    except Exception:
        pass

    affected = []
    for p in passports:
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        hits = sum(1 for ln in text.splitlines()
                   if ("source_file" in ln or "output_file" in ln) and changed in ln)
        if hits:
            affected.append((p.name, hits))
    if not affected:
        return 0

    total = sum(h for _, h in affected)
    where = ", ".join(f"{name} ({h})" for name, h in affected)
    msg = (f"⟳ {changed} changed — {total} passport claim(s) may be STALE [{where}]. "
           f"Run /audit-reproducibility before relying on the affected tables.")
    sys.stderr.write(f"[claim-reconcile] {msg}\n")

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)  # fail open
