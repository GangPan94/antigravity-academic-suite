#!/usr/bin/env python3
"""
Numeric-Claim Reconciliation Hook (PostToolUse)

Fires on write_to_file / replace_file_content / Write / Edit to:
  - scripts/**/*.{R,do,py,jl}        (analysis code)      — vertical link
  - output/**                        (regenerated outputs) — vertical link
    (and scripts/**/_outputs/**)
  - *.{tex,qmd,md,Rmd,typ,ipynb}     (display artifacts)   — horizontal link
when a passport (quality_reports/passports/*.yaml) exists. It counts the
passport claims whose `source_file`/`output_file` mentions the changed
file and the claims that declare the changed file as one of several displays
in `location:` / `appears_in:`, then emits Antigravity `injectSteps` JSON.
Throttled to once per changed file per session.

PostToolUse output: exit 0 + JSON {"injectSteps": [{"ephemeralMessage": "..."}]} on stdout.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

WATCH = re.compile(r"(^|/)scripts/.*\.(R|do|py|jl)$|(^|/)output/|(^|/)scripts/.*/_outputs/",
                   re.IGNORECASE)
DISPLAY = re.compile(r"\.(tex|qmd|md|rmd|typ|ipynb)$", re.IGNORECASE)
THROTTLE_S = 300


def _fold(s: str) -> str:
    """A path spelling as a case-insensitive disk compares it: NFC, case-folded."""
    return unicodedata.normalize("NFC", s).casefold()


def scan_passport(text: str, changed: str):
    """Claim ids in one passport that reference `changed`, split by role."""
    blocks: list[dict] = []
    cur = None
    changed_f = _fold(changed)
    for ln in text.splitlines():
        m = re.match(r"\s*-\s*id:\s*(\S+)", ln)
        if m:
            cur = {"id": m.group(1).strip().strip("\"'"), "prov": False, "displays": set()}
            blocks.append(cur)
            continue
        if cur is None:
            continue
        if "source_file" in ln or "output_file" in ln:
            if changed_f in _fold(ln):
                cur["prov"] = True
            continue
        m = re.match(r"\s*-?\s*(?:path|location):\s*(.+)", ln)
        if m:
            val = re.sub(r"\s+#.*$", "", m.group(1)).strip().strip("\"'")
            cur["displays"].add(val.split(":")[0].strip())

    prov = [b["id"] for b in blocks if b["prov"]]
    cn = _fold(os.path.normpath(changed))
    disp = [b["id"] for b in blocks
            if len(b["displays"]) > 1
            and any(_fold(os.path.normpath(d)) == cn for d in b["displays"])]
    return prov, disp


def state_dir(project_dir: str = "") -> Path:
    pd = project_dir or os.environ.get("ANTIGRAVITY_PROJECT_DIR", "") or os.environ.get("CLAUDE_PROJECT_DIR", "")
    h = hashlib.md5(pd.encode()).hexdigest()[:8] if pd else "default"
    d = Path.home() / ".gemini" / "antigravity" / "sessions" / h
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> int:
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace"))
    except (json.JSONDecodeError, EOFError, ValueError):
        return 0
    if not isinstance(data, dict):
        return 0

    tool_call = data.get("toolCall", {}) or {}
    ti = tool_call.get("args") or data.get("tool_input", {}) or {}
    fp = ti.get("TargetFile") or ti.get("file_path") or ti.get("path", "") or ""
    fp_n = fp.replace("\\", "/")
    if not fp or not (WATCH.search(fp_n) or DISPLAY.search(fp_n)):
        return 0

    workspace_paths = data.get("workspacePaths") or []
    project_dir = (
        (workspace_paths[0] if workspace_paths else "")
        or os.environ.get("ANTIGRAVITY_PROJECT_DIR", "")
        or os.environ.get("CLAUDE_PROJECT_DIR", "")
        or data.get("cwd", "")
        or os.getcwd()
    )
    if not project_dir:
        return 0
    passports = sorted((Path(project_dir) / "quality_reports" / "passports").glob("*.yaml"))
    if not passports:
        return 0

    try:
        fparts = Path(fp).resolve().parts
        pparts = Path(project_dir).resolve().parts
        if len(fparts) <= len(pparts) or any(
                _fold(a) != _fold(b) for a, b in zip(fparts, pparts)):
            raise ValueError("outside the project")
        changed = Path(*fparts[len(pparts):]).as_posix()
    except Exception:
        changed = Path(fp).name

    key = _fold(changed)
    st_path = state_dir(project_dir) / "claim-reconcile-state.json"
    try:
        st = json.loads(st_path.read_text(encoding="utf-8"))
    except Exception:
        st = {}
    now = time.time()
    if now - st.get(key, 0) < THROTTLE_S:
        return 0
    st[key] = now
    try:
        st_path.write_text(json.dumps(st), encoding="utf-8")
    except Exception:
        pass

    prov_where, disp_where = [], []
    prov_total = disp_total = 0
    for p in passports:
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        prov, disp = scan_passport(text, changed)
        if prov:
            prov_where.append(f"{p.name} ({len(prov)})")
            prov_total += len(prov)
        if disp:
            disp_where.append(f"{p.name} ({len(disp)})")
            disp_total += len(disp)
    if not (prov_total or disp_total):
        return 0

    lines, context = [], []
    if prov_total:
        lines.append(f"{prov_total} passport claim(s) may be STALE [{', '.join(prov_where)}]")
        context.append(
            f"A tracked analysis input ({changed}) was just modified. {prov_total} numeric "
            f"claim(s) recorded in {', '.join(prov_where)} depend on it and are now potentially "
            f"stale. Before presenting or committing those numbers, run /audit-reproducibility "
            f"to re-verify them against the regenerated outputs."
        )
    if disp_total:
        lines.append(
            f"{disp_total} claim(s) display a number here whose other displays may now "
            f"disagree [{', '.join(disp_where)}]"
        )
        context.append(
            f"({changed}) is a declared display for {disp_total} passport claim(s) in "
            f"{', '.join(disp_where)}. The same number appears in other artifacts (paper, "
            f"supplement, deck) that were NOT edited, so they may now show a different value. "
            f"Run /audit-reproducibility for the horizontal check — every declared display of a "
            f"claim must agree at the coarser of the two display precisions."
        )
    msg = f"⟳ {changed} changed — " + "; ".join(lines) + ". Run /audit-reproducibility."
    json.dump({
        "injectSteps": [
            {
                "ephemeralMessage": f"{msg}\n\n{' '.join(context)}"
            }
        ]
    }, sys.stdout)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)  # fail open
