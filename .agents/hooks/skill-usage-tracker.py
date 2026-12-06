#!/usr/bin/env python3
"""
Skill Usage Tracker Hook (Stop)

Passively tracks skill usage in `.agents/state/feature-discovery.json` while
separating explicit user invocations (`/skill-name`) from backstage triggers
(`.agents/skills/<name>/SKILL.md` read in transcript without an explicit slash
command). Never promotes backstage triggers to `mastered`, never interrupts
turns, and always fails open (exit 0, no stdout).

Opt out with ANTIGRAVITY_FEATURE_TRACKER=off.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

SLASH_SKILL_RE = re.compile(r"(?<![A-Za-z0-9_./:-])/([a-z0-9]+(?:-[a-z0-9]+)*)")
FLAG_TOKEN_RE = re.compile(r"--[a-z][a-z0-9-]*\b(?!=)")
SKILL_MD_RE = re.compile(r"\.agents/skills/([a-z0-9]+(?:-[a-z0-9]+)*)/SKILL\.md")

MAX_BACKSTAGE_PER_TURN = 8
MAX_TRANSCRIPT_READ_BYTES = 2 * 1024 * 1024  # 2 MB cap per delta read

DEFAULT_STATE = {
    "version": 1,
    "profile": {"archetype": None, "discipline": None, "toolchain": []},
    "preferences": {
        "cadence": "weekly",
        "batch_size": 2,
        "focus_mode": "stack-matched",
        "excluded_categories": [],
    },
    "skills": {},
    "suggested": {},
}


def _session_dir(project_dir: str) -> Path:
    h = hashlib.md5(project_dir.encode("utf-8")).hexdigest()[:8] if project_dir else "default"
    d = Path.home() / ".gemini" / "antigravity" / "sessions" / h
    d.mkdir(parents=True, exist_ok=True)
    return d


def _load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_json_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass


def _valid_skills(project_root: Path) -> set[str]:
    skills_dir = project_root / ".agents" / "skills"
    if not skills_dir.is_dir():
        return set()
    valid: set[str] = set()
    try:
        for entry in skills_dir.iterdir():
            if entry.is_dir() and (entry / "SKILL.md").is_file():
                valid.add(entry.name)
    except OSError:
        return set()
    return valid


def _extract_explicit(user_input: str, valid_skills: set[str]) -> dict[str, list[str]]:
    """Return {skill_name: [flags_used]} for slash commands in user_input."""
    found: dict[str, list[str]] = {}
    if not user_input:
        return found
    for m in SLASH_SKILL_RE.finditer(user_input):
        name = m.group(1)
        if name not in valid_skills:
            continue
        rest = user_input[m.end():].split("\n", 1)[0]
        # Stop scanning flags if another slash command starts on the same line.
        next_slash = SLASH_SKILL_RE.search(rest)
        if next_slash:
            rest = rest[:next_slash.start()]
        flags = list(dict.fromkeys(FLAG_TOKEN_RE.findall(rest)))
        existing = found.setdefault(name, [])
        for fl in flags:
            if fl not in existing:
                existing.append(fl)
    return found


def _read_transcript_delta(transcript_path: str, conv_id: str, session_dir: Path) -> str:
    if not transcript_path:
        return ""
    tp = Path(transcript_path)
    if not tp.is_file():
        return ""
    offsets_path = session_dir / "skill-tracker-offsets.json"
    offsets = _load_json(offsets_path)
    key = conv_id or str(tp)
    prev_offset = offsets.get(key, 0)
    if not isinstance(prev_offset, int) or prev_offset < 0:
        prev_offset = 0

    try:
        size = tp.stat().st_size
        if size < prev_offset:
            prev_offset = 0
        if size == prev_offset:
            return ""
        read_start = max(prev_offset, size - MAX_TRANSCRIPT_READ_BYTES)
        with tp.open("rb") as fh:
            fh.seek(read_start)
            chunk = fh.read(size - read_start)
        offsets[key] = size
        _save_json_atomic(offsets_path, offsets)
        return chunk.decode("utf-8", errors="replace")
    except OSError:
        return ""


def _ensure_skill_entry(skills_map: dict, name: str, today: str) -> dict:
    entry = skills_map.get(name)
    if not isinstance(entry, dict):
        entry = {}
    return {
        "explicit_count": int(entry.get("explicit_count", 0) or 0),
        "backstage_count": int(entry.get("backstage_count", 0) or 0),
        "flags_used": list(entry.get("flags_used", []) or []),
        "first_seen": entry.get("first_seen") or today,
        "last_seen": today,
        "last_explicit": entry.get("last_explicit"),
        "last_backstage": entry.get("last_backstage"),
        "mastered_manual": bool(entry.get("mastered_manual", False)),
        "dismissed": bool(entry.get("dismissed", False)),
        "snoozed_until": entry.get("snoozed_until"),
    }


def _merge_state(existing: dict) -> dict:
    state = {
        "version": existing.get("version", 1),
        "profile": dict(DEFAULT_STATE["profile"]),
        "preferences": dict(DEFAULT_STATE["preferences"]),
        "skills": {},
        "suggested": {},
    }
    if isinstance(existing.get("profile"), dict):
        state["profile"].update(existing["profile"])
    if isinstance(existing.get("preferences"), dict):
        state["preferences"].update(existing["preferences"])
    if isinstance(existing.get("skills"), dict):
        state["skills"] = dict(existing["skills"])
    if isinstance(existing.get("suggested"), dict):
        state["suggested"] = dict(existing["suggested"])
    return state


def _resolve_project_root(payload: dict) -> Path | None:
    """Resolve the project root across single-root or multi-root workspaces."""
    candidates: list[Path] = []
    workspace_paths = payload.get("workspacePaths")
    if isinstance(workspace_paths, list):
        for wp in workspace_paths:
            if isinstance(wp, str) and wp.strip():
                candidates.append(Path(wp))
    env_dir = os.environ.get("ANTIGRAVITY_PROJECT_DIR", "").strip()
    if env_dir:
        candidates.append(Path(env_dir))
    cwd = payload.get("cwd")
    if isinstance(cwd, str) and cwd.strip():
        candidates.append(Path(cwd))

    valid: list[Path] = [c for c in candidates if (c / ".agents" / "skills").is_dir()]
    if not valid:
        return None

    own_repo = Path(__file__).resolve().parents[2]
    for c in valid:
        try:
            if c.resolve() == own_repo:
                return c
        except OSError:
            continue
    return valid[0]


def main() -> int:
    flag = os.environ.get("ANTIGRAVITY_FEATURE_TRACKER", "")
    if flag.strip().lower() in ("off", "0", "false", "no"):
        return 0

    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, EOFError, ValueError):
        return 0
    if not isinstance(payload, dict):
        return 0

    root = _resolve_project_root(payload)
    if root is None:
        return 0

    valid_skills = _valid_skills(root)
    if not valid_skills:
        return 0

    user_input = payload.get("lastUserInput") or ""
    if not isinstance(user_input, str):
        user_input = ""
    explicit = _extract_explicit(user_input, valid_skills)

    # Self-tracking guard: discovery digest runs never mark inspected skills as backstage.
    skip_backstage = (
        "discover-features" in explicit
        or "feature-discovery-digest" in user_input
        or "--unattended" in user_input
    )

    conv_id = str(payload.get("conversationId") or "")
    transcript_path = str(payload.get("transcriptPath") or payload.get("transcript_path") or "")
    session_dir = _session_dir(str(root))
    delta = _read_transcript_delta(transcript_path, conv_id, session_dir)

    backstage: set[str] = set()
    if delta and not skip_backstage:
        candidates = {
            m.group(1)
            for m in SKILL_MD_RE.finditer(delta)
            if m.group(1) in valid_skills
        }
        candidates -= set(explicit.keys())
        candidates.discard("discover-features")
        if len(candidates) <= MAX_BACKSTAGE_PER_TURN:
            backstage = candidates

    if not explicit and not backstage:
        return 0

    today = date.today().isoformat()
    ledger_path = root / ".agents" / "state" / "feature-discovery.json"
    state = _merge_state(_load_json(ledger_path))
    skills_map = state["skills"]

    for name, flags in explicit.items():
        rec = _ensure_skill_entry(skills_map, name, today)
        rec["explicit_count"] += 1
        rec["last_explicit"] = today
        rec["last_seen"] = today
        for fl in flags:
            if fl not in rec["flags_used"]:
                rec["flags_used"].append(fl)
        skills_map[name] = rec

    for name in sorted(backstage):
        rec = _ensure_skill_entry(skills_map, name, today)
        rec["backstage_count"] += 1
        rec["last_backstage"] = today
        rec["last_seen"] = today
        skills_map[name] = rec

    _save_json_atomic(ledger_path, state)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
