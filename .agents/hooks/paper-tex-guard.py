#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import sys


def deny(reason: str) -> None:
    json.dump({
        "decision": "deny",
        "reason": reason
    }, sys.stdout)


def check_content(content: str) -> str | None:
    env_start_pattern = re.compile(r"\\begin\{(theorem|lemma|proposition|corollary)\}", re.IGNORECASE)
    matches = list(env_start_pattern.finditer(content))

    for i, match in enumerate(matches):
        start_pos = match.start()
        env_name = match.group(1)

        end_pattern = re.compile(r"\\end\{" + re.escape(env_name) + r"\}", re.IGNORECASE)
        end_match = end_pattern.search(content, pos=start_pos)
        if not end_match:
            continue

        if i + 1 < len(matches):
            next_start = matches[i + 1].start()
            search_window = content[start_pos:next_start]
        else:
            search_window = content[start_pos:]

        has_proof = r"\begin{proof}" in search_window or r"\proof" in search_window
        has_leanproved = r"\leanproved" in search_window
        has_unproven = r"\unproven" in search_window

        if not (has_proof or has_leanproved or has_unproven):
            return (
                f"[Strict Mode Error] Theorem-like environment '{env_name}' starting at char {start_pos} "
                f"has no proof, \\leanproved{{...}}, or \\unproven{{...}} block. "
                f"To resolve, either write a proof, use Lean verification, or wrap in \\unproven{{}}."
            )
    return None


def main() -> int:
    if not os.path.exists("co-math-config.json"):
        return 0

    try:
        with open("co-math-config.json", "r", encoding="utf-8") as f:
            config = json.load(f)
    except Exception as e:
        sys.stderr.write(f"Warning: could not parse co-math-config.json: {e}\n")
        return 0

    if not config.get("strict_mode", True):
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

    if fp and not str(fp).replace("\\", "/").endswith("paper.tex"):
        return 0

    proposed = ti.get("Content") or ti.get("content") or ti.get("CodeContent")
    if isinstance(proposed, str):
        content = proposed
    else:
        paper_path = "paper.tex"
        if not os.path.exists(paper_path):
            return 0
        try:
            with open(paper_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception:
            return 0

    err = check_content(content)
    if err:
        sys.stderr.write(f"{err}\n")
        deny(err)
        return 0

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
