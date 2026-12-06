#!/usr/bin/env python3
"""
Context Restoration Hook (PreInvocation)

Fires on PreInvocation (especially at session start / resumption) to restore context.
Reads saved state, active plan, and recent session logs, and injects context into the model's prompt.

Hook Event: PreInvocation
Output contract: emits JSON on stdout with `injectSteps: [{"ephemeralMessage": "..."}]`
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from datetime import datetime


def get_session_dir(project_dir: str = "") -> Path:
    if not project_dir:
        return Path.home() / ".gemini" / "antigravity" / "sessions" / "default"

    import hashlib
    project_hash = hashlib.md5(project_dir.encode()).hexdigest()[:8]
    session_dir = Path.home() / ".gemini" / "antigravity" / "sessions" / project_hash
    session_dir.mkdir(parents=True, exist_ok=True)
    return session_dir


def read_pre_compact_state(session_dir: Path) -> dict | None:
    state_file = session_dir / "pre-compact-state.json"
    if not state_file.exists():
        return None
    try:
        state = json.loads(state_file.read_text())
        state_file.unlink()  # Clean up after restore
        return state
    except (json.JSONDecodeError, IOError):
        return None


def find_active_plan(project_dir: str) -> dict | None:
    plans_dir = Path(project_dir) / "quality_reports" / "plans"
    if not plans_dir.exists():
        return None

    plan_files = sorted(plans_dir.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True)
    if not plan_files:
        return None

    latest_plan = plan_files[0]
    try:
        content = latest_plan.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None

    status = "unknown"
    if "COMPLETED" in content.upper():
        status = "completed"
    elif "APPROVED" in content.upper():
        status = "in_progress"
    elif "DRAFT" in content.upper():
        status = "draft"

    current_task = None
    for line in content.splitlines():
        if "- [ ]" in line:
            current_task = line.replace("- [ ]", "").strip()
            break

    return {
        "plan_path": str(latest_plan),
        "plan_name": latest_plan.name,
        "status": status,
        "current_task": current_task
    }


def find_recent_session_log(project_dir: str) -> dict | None:
    logs_dir = Path(project_dir) / "quality_reports" / "session_logs"
    if not logs_dir.exists():
        return None

    log_files = sorted(logs_dir.glob("*.md"), key=lambda f: f.stat().st_mtime, reverse=True)
    if not log_files:
        return None

    return {
        "log_path": str(log_files[0]),
        "log_name": log_files[0].name
    }


def format_restoration_message(
    pre_compact_state: dict | None,
    plan_info: dict | None,
    session_log: dict | None
) -> str:
    lines = ["[Context Restored]", ""]

    if pre_compact_state:
        lines.append("Previous State Snapshot:")
        if pre_compact_state.get("plan_path"):
            lines.append(f"  Plan: {pre_compact_state['plan_path']}")
        if pre_compact_state.get("current_task"):
            lines.append(f"  Task: {pre_compact_state['current_task']}")
        if pre_compact_state.get("decisions"):
            lines.append("  Recent decisions:")
            for decision in pre_compact_state["decisions"][-3:]:
                lines.append(f"    - {decision}")
        lines.append("")

    if plan_info and plan_info.get("status") != "completed":
        lines.append("Active Plan:")
        lines.append(f"  File: {plan_info['plan_name']}")
        lines.append(f"  Status: {plan_info['status']}")
        if plan_info.get("current_task"):
            lines.append(f"  Next task: {plan_info['current_task']}")
        lines.append("")

    if session_log:
        lines.append(f"Recent Session Log: {session_log['log_name']}")
        lines.append("")

    return "\n".join(lines).strip()


def main() -> int:
    try:
        hook_input = json.load(sys.stdin)
    except (json.JSONDecodeError, IOError):
        hook_input = {}

    workspace_paths = hook_input.get("workspacePaths", [])
    project_dir = workspace_paths[0] if workspace_paths else (os.environ.get("ANTIGRAVITY_PROJECT_DIR", "") or os.getcwd())
    if not project_dir or not Path(project_dir).is_dir():
        return 0

    session_dir = get_session_dir(project_dir)
    invocation_num = hook_input.get("invocationNum", 1)

    pre_compact_state = read_pre_compact_state(session_dir)
    plan_info = find_active_plan(project_dir)
    session_log = find_recent_session_log(project_dir)

    # Only inject on invocation 1 (first step of turn/session) or if pre_compact_state was waiting
    if invocation_num == 1 or pre_compact_state:
        if pre_compact_state or (plan_info and plan_info.get("status") != "completed") or session_log:
            message = format_restoration_message(pre_compact_state, plan_info, session_log)
            if message:
                print(json.dumps({
                    "injectSteps": [
                        {
                            "ephemeralMessage": message
                        }
                    ]
                }))

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
