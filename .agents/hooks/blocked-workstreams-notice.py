#!/usr/bin/env python3
import os
import sys

def main():
    workstreams_dir = "workstreams"
    if not os.path.isdir(workstreams_dir):
        return 0

    blocked_workstreams = []

    for ws_dir in os.listdir(workstreams_dir):
        ws_path = os.path.join(workstreams_dir, ws_dir)
        if not os.path.isdir(ws_path):
            continue

        status_file = os.path.join(ws_path, "status.md")
        if not os.path.exists(status_file):
            continue

        with open(status_file, "r") as f:
            status = f.read().strip().lower()

        if "blocked" in status:
            blocked_workstreams.append(ws_dir)

    if blocked_workstreams:
        print("\n[Co-Math Notice] The following workstream(s) are currently BLOCKED and need user steering:", file=sys.stderr)
        for ws in blocked_workstreams:
            print(f"  - {ws} (see {workstreams_dir}/{ws}/report.md)", file=sys.stderr)
        print("", file=sys.stderr)

    return 0

if __name__ == "__main__":
    sys.exit(main())
