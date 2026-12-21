#!/usr/bin/env python3
"""
Workstream Completion Guard (PreToolUse)

Prevents marking a co-math workstream as 'complete' without an approval file
showing 'Verdict: APPROVE' in '.co-math/approvals/'.
"""

import json
import os
import sys


def deny(reason: str) -> None:
    json.dump({
        "decision": "deny",
        "reason": reason
    }, sys.stdout)


def main() -> int:
    if not os.path.exists("co-math-config.json"):
        return 0

    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except (json.JSONDecodeError, EOFError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}

    tool_call = data.get("toolCall") if isinstance(data.get("toolCall"), dict) else {}
    ti = tool_call.get("args") if isinstance(tool_call.get("args"), dict) else {}
    fp = ti.get("Path") or ti.get("path") or ti.get("TargetFile") or ""

    workstreams_dir = "workstreams"
    if not os.path.isdir(workstreams_dir):
        return 0

    for ws_dir in os.listdir(workstreams_dir):
        ws_path = os.path.join(workstreams_dir, ws_dir)
        if not os.path.isdir(ws_path):
            continue

        status_file = os.path.join(ws_path, "status.md")
        if not os.path.exists(status_file):
            continue

        try:
            with open(status_file, "r", encoding="utf-8") as f:
                status = f.read().strip().lower()
        except Exception:
            continue

        if "complete" in status:
            ws_id = ws_dir.split("-")[0]
            approvals_dir = os.path.join(".co-math", "approvals")
            has_approval = False

            if os.path.exists(approvals_dir):
                for app_file in os.listdir(approvals_dir):
                    if app_file.startswith(ws_id) and app_file.endswith(".md"):
                        try:
                            with open(os.path.join(approvals_dir, app_file), "r", encoding="utf-8") as af:
                                af_content = af.read()
                            if "Verdict: APPROVE" in af_content:
                                has_approval = True
                                break
                        except Exception:
                            continue

            if not has_approval:
                reason = (
                    f"[Co-Math Error] Workstream '{ws_dir}' cannot be marked complete "
                    f"without a reviewer's approval file showing 'Verdict: APPROVE' in '.co-math/approvals/'."
                )
                sys.stderr.write(f"{reason}\n")
                deny(reason)
                return 0

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
