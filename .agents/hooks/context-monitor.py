#!/usr/bin/env python3
"""
Context Usage Monitor Hook (PreInvocation)

Monitors approximate context usage and injects progressive reminders:
- At 40%, 55%, 65%: suggest /learn for skill extraction
- At 80%: info-level note (auto-compact approaching)
- At 90%: caution-level note (finish the current task at full quality)

Hook Event: PreInvocation
Output contract: emits JSON on stdout with `injectSteps: [{"systemMessage": {"systemMessage": "..."}}]`
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

LEARN_THRESHOLDS = [40, 55, 65]
THRESHOLD_WARN = 80
THRESHOLD_CRITICAL = 90
THROTTLE_INTERVAL = 60

DEFAULT_CONTEXT_WINDOW_TOKENS = 1_000_000
DEFAULT_MAX_TOOL_CALLS = 400
APPROX_BYTES_PER_TOKEN = 4.0


def _env_int(name: str, default: int) -> int:
    try:
        value = int(os.environ.get(name, "") or default)
        return value if value > 0 else default
    except ValueError:
        return default


def get_session_dir(project_dir: str = "") -> Path:
    if not project_dir:
        d = Path.home() / ".gemini" / "antigravity" / "sessions" / "default"
    else:
        import hashlib
        project_hash = hashlib.md5(project_dir.encode()).hexdigest()[:8]
        d = Path.home() / ".gemini" / "antigravity" / "sessions" / project_hash
    d.mkdir(parents=True, exist_ok=True)
    return d


def read_cache(session_dir: Path) -> dict:
    cache_file = session_dir / "context-monitor-cache.json"
    if not cache_file.exists():
        return {}
    try:
        return json.loads(cache_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, IOError):
        return {}


def save_cache(session_dir: Path, data: dict) -> None:
    cache_file = session_dir / "context-monitor-cache.json"
    try:
        cache_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
    except IOError:
        pass


def estimate_context_percentage(hook_input: dict, session_dir: Path) -> float:
    window = _env_int("ANTIGRAVITY_CONTEXT_WINDOW_TOKENS", DEFAULT_CONTEXT_WINDOW_TOKENS)
    transcript_path = hook_input.get("transcriptPath", "")
    if transcript_path:
        try:
            size_bytes = os.path.getsize(transcript_path)
            approx_tokens = size_bytes / APPROX_BYTES_PER_TOKEN
            return min(approx_tokens / window * 100, 100)
        except OSError:
            pass

    cache = read_cache(session_dir)
    tool_calls = cache.get("tool_calls", 0) + 1
    cache["tool_calls"] = tool_calls
    save_cache(session_dir, cache)
    max_calls = _env_int("ANTIGRAVITY_CONTEXT_MAX_TOOL_CALLS", DEFAULT_MAX_TOOL_CALLS)
    return min((tool_calls / max_calls) * 100, 100)


def is_throttled(percentage: float, session_dir: Path) -> bool:
    cache = read_cache(session_dir)
    last_check = cache.get("last_check_time", 0)
    now = time.time()

    if percentage < THRESHOLD_WARN and (now - last_check) < THROTTLE_INTERVAL:
        return True

    cache["last_check_time"] = now
    save_cache(session_dir, cache)
    return False


def get_shown_thresholds(session_dir: Path) -> dict:
    cache = read_cache(session_dir)
    return {
        "learn": cache.get("shown_learn", []),
        "warn_80": cache.get("shown_warn_80", False),
        "warn_90": cache.get("shown_warn_90", False)
    }


def mark_threshold_shown(session_dir: Path, threshold_type: str, value: int | bool = True) -> None:
    cache = read_cache(session_dir)
    if threshold_type == "learn":
        shown = cache.get("shown_learn", [])
        if value not in shown:
            shown.append(value)
        cache["shown_learn"] = shown
    else:
        cache[f"shown_{threshold_type}"] = value
    save_cache(session_dir, cache)


def emit(msg: str) -> None:
    sys.stderr.write(f"[context-monitor] {msg}\n")
    print(json.dumps({
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": msg
                }
            }
        ]
    }))


def run_context_monitor() -> int:
    try:
        hook_input = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except (json.JSONDecodeError, IOError, ValueError):
        hook_input = {}
    if not isinstance(hook_input, dict):
        hook_input = {}

    workspace_paths = hook_input.get("workspacePaths", [])
    project_dir = workspace_paths[0] if workspace_paths else (os.environ.get("ANTIGRAVITY_PROJECT_DIR", "") or os.getcwd())
    session_dir = get_session_dir(project_dir)

    percentage = estimate_context_percentage(hook_input, session_dir)

    try:
        (session_dir / "context-pct.txt").write_text(f"{percentage:.0f}", encoding="utf-8")
    except Exception:
        pass

    if is_throttled(percentage, session_dir):
        return 0

    shown = get_shown_thresholds(session_dir)

    # Check /learn thresholds (40%, 55%, 65%)
    for threshold in LEARN_THRESHOLDS:
        if percentage >= threshold and threshold not in shown["learn"]:
            emit(
                f"💡 Context ~{percentage:.0f}% (approx) — if a reusable discovery emerged, consider /learn before auto-compaction."
            )
            mark_threshold_shown(session_dir, "learn", threshold)
            return 0

    # Check 90% threshold (critical)
    if percentage >= THRESHOLD_CRITICAL and not shown["warn_90"]:
        emit(
            f"⚠️ Context ~{percentage:.0f}% (approx) — auto-compact approaching. Finish current task at full quality; ensure plan and session logs are saved to disk."
        )
        mark_threshold_shown(session_dir, "warn_90", True)
        return 0

    # Check 80% threshold (info)
    if percentage >= THRESHOLD_WARN and not shown["warn_80"]:
        emit(
            f"💡 Context ~{percentage:.0f}% (approx) — auto-compact approaching; ensure active plan and session logs are on disk."
        )
        mark_threshold_shown(session_dir, "warn_80", True)
        return 0

    return 0


def main() -> int:
    return run_context_monitor()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
