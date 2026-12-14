#!/usr/bin/env python3
"""
Deterministic Skill Catalog Manager for /manage-skills.

Supports --status, --archive, --restore, --delete, and --sync-only with
--unmatched, --category, and --dry-run modifiers. Moves archived skills to
.agents/archive/skills/ (reversible, debloating Antigravity's active skill
context) or deletes them permanently, while updating README.md, GEMINI.md,
templates/skill-template.md, relative markdown links, and rule paths:/globs:
so pre-commit gates stay green. Stdlib-only.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import sys
from datetime import date
from pathlib import Path
from urllib.parse import unquote

SKILLS_REL = Path(".agents/skills")
ARCHIVE_REL = Path(".agents/archive/skills")
ARCHIVE_ROOT_REL = Path(".agents/archive")
MANIFEST_REL = ARCHIVE_REL / "manifest.json"
ARCHIVE_README_REL = ARCHIVE_REL / "README.md"
DISCOVERY_STATE_REL = Path(".agents/state/feature-discovery.json")
DISCOVERY_ENGINE_REL = Path(".agents/skills/discover-features/scripts/discovery_engine.py")

HARD_PROTECTED = {"manage-skills"}
UNMATCHED_EXEMPT = {
    "manage-skills",
    "onboard",
    "commit",
    "discover-features",
    "checkpoint",
    "learn",
    "sync-upstream",
}
CORE_WARN = {"onboard", "commit", "discover-features", "checkpoint", "learn", "sync-upstream"}

FM_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"(`{1,2})([^`\n]+?)\1")
LINK_RE = re.compile(
    r'\[([^\]]*)\]\((?:<([^<>\n]*)>|([^)\s<][^)\s]*))(?:\s+(?:"[^"]*"|\'[^\']*\'))?\s*\)'
)
TABLE_MARKER_RE = re.compile(r"<!--\s*surface-sync-table:\s*skills\s*-->")

FALLBACK_SKILL_CATEGORIES: dict[str, set[str]] = {
    "meta-workflow": {
        "checkpoint", "compress-session", "commit", "learn", "promote-memory",
        "issues", "context-status", "permission-check", "new-skill", "coauthor-brief",
        "triage-inbox", "update-memory", "manage-skills", "sync-upstream",
    },
    "slides": {
        "create-lecture", "compile-latex", "proofread", "qa-quarto", "slide-excellence",
        "pedagogy-review", "devils-advocate", "visual-audit", "new-diagram",
        "extract-tikz", "translate-to-quarto", "deploy", "beamer-presentation",
        "econ-slides", "scientific-slides", "slides", "pptx",
    },
    "teaching": {
        "teach-from-paper", "scaffold-exercises", "syllabus", "respond-to-eval",
        "create-lecture", "pedagogy-review", "devils-advocate", "slide-excellence",
    },
    "empirical": {
        "interview-me", "data-analysis", "diagnose", "challenge", "audit-reproducibility",
        "preregister", "power-analysis", "simulation-study", "replication-package",
        "capture-environment", "disclosure-check", "exploratory-data-analysis",
        "statistical-analysis", "research-ideation",
    },
    "r": {
        "data-analysis", "review-r", "r-econometrics", "r-package-check",
        "simulation-study",
    },
    "python": {
        "pyfixest", "python-panel-data", "polars", "dask", "vaex", "scikit-learn",
        "statsmodels", "pymc-bayesian-modeling", "shap", "seaborn", "plotly",
        "matplotlib", "geopandas", "networkx", "umap-learn", "aeon", "simpy",
        "sympy", "financial-text-nlp",
    },
    "stata": {
        "stata", "stata-c-plugins", "stata-data-cleaning", "stata-regression",
        "stata-replication",
    },
    "finance-accounting": {
        "wrds", "sec-edgar", "financial-text-nlp", "pyfixest", "econ-referee",
        "econ-write", "econ-slides", "econ-humanizer", "econ-humanizer-plus",
        "econ-writing-plus", "econ-visualization", "paper-2-acfin-web",
    },
    "writing-review": {
        "review-paper", "humanize", "verify-claims", "validate-bib", "seven-pass-review",
        "econ-write", "econ-humanizer", "econ-humanizer-plus", "econ-writing-plus",
        "econ-referee", "academic-paper-writer", "scientific-writing", "peer-review",
        "respond-to-referees", "submission-disclosures", "voice-profile", "paper-pdf",
        "lit-review", "lit-review-assistant", "literature-review", "grant-proposal",
        "data-management-plan", "citation-management",
    },
    "verification-rigor": {
        "verify-claims", "audit-reproducibility", "blast-radius", "challenge",
        "diagnose", "seven-pass-review", "oracle-review", "differential-audit",
        "credible-claims", "adjudicate-review", "deep-audit", "vaccinate",
        "verify-artifact",
    },
    "theory-math": {
        "math-proof", "co-math-init", "co-math-status", "gemini-math", "codex-math",
        "proof-readability", "latex-econ-model", "sympy", "deep-audit",
    },
    "latex": {
        "compile-latex", "latex-econ-model", "latex-posters", "latex-tables",
        "new-diagram", "extract-tikz", "venue-templates", "validate-bib",
    },
    "quarto": {
        "qa-quarto", "translate-to-quarto", "deploy", "slide-excellence", "visual-audit",
    },
}


def _fallback_stack_tags(profile: dict) -> set[str]:
    tags: set[str] = {"meta-workflow", "writing-review"}
    arch = (profile.get("archetype") or "").lower()
    disc = (profile.get("discipline") or "").lower()
    tc = [str(x).lower() for x in (profile.get("toolchain") or [])]

    if "hub" in arch or not arch:
        tags.update({"empirical", "slides", "verification-rigor"})
    if "empirical" in arch:
        tags.update({"empirical", "verification-rigor"})
    if "course" in arch or "lecture" in arch or "slide" in arch:
        tags.update({"slides", "teaching"})
    if "theor" in arch or "math" in arch:
        tags.update({"theory-math", "verification-rigor"})
    if "package" in arch or "software" in arch:
        tags.update({"r", "verification-rigor"})

    if "finance" in disc or "accounting" in disc or "econ" in disc:
        tags.add("finance-accounting")

    for t in tc:
        if "latex" in t or "beamer" in t:
            tags.update({"latex", "slides"})
        if "quarto" in t or "reveal" in t:
            tags.add("quarto")
        if t == "r" or t.startswith("r ") or "(econometrics" in t:
            tags.add("r")
        if "python" in t:
            tags.add("python")
        if "stata" in t:
            tags.add("stata")
        if "wrds" in t or "edgar" in t:
            tags.add("finance-accounting")
        if "lean" in t:
            tags.add("theory-math")
    return tags


def _load_discovery_helpers(project: Path):
    engine_path = project / DISCOVERY_ENGINE_REL
    if engine_path.is_file():
        try:
            spec = importlib.util.spec_from_file_location("discovery_engine", engine_path)
            if spec and spec.loader:
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                cats = getattr(mod, "SKILL_CATEGORIES", FALLBACK_SKILL_CATEGORIES)
                fn = getattr(mod, "_stack_tags", _fallback_stack_tags)
                return cats, fn
        except Exception:
            pass
    return FALLBACK_SKILL_CATEGORIES, _fallback_stack_tags


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _parse_fm_field(text: str, key: str) -> str:
    m = FM_RE.match(text)
    if not m:
        return ""
    fm = m.group(1)
    km = re.search(rf"^{re.escape(key)}:[ \t]*(.*(?:\n[ \t]+\S.*)*)", fm, re.M)
    if not km:
        return ""
    val = re.sub(r"\s+", " ", km.group(1)).strip()
    if (val.startswith('"') and val.endswith('"')) or (
        val.startswith("'") and val.endswith("'")
    ):
        val = val[1:-1]
    return val.replace('\\"', '"')


def _scan_skills_dir(base: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if not base.is_dir():
        return out
    for skill_md in sorted(base.glob("*/SKILL.md")):
        name = skill_md.parent.name
        desc = _parse_fm_field(_read_text(skill_md), "description")
        out[name] = {
            "name": name,
            "description": desc,
            "dir": skill_md.parent,
            "skill_md": skill_md,
        }
    return out


def _load_profile(project: Path) -> dict | None:
    p = project / DISCOVERY_STATE_REL
    if not p.is_file():
        return None
    try:
        raw = json.loads(_read_text(p))
        prof = raw.get("profile") if isinstance(raw, dict) else None
        if isinstance(prof, dict) and (
            prof.get("archetype") or prof.get("discipline") or prof.get("toolchain")
        ):
            return prof
    except Exception:
        pass
    return None


def _load_manifest(project: Path) -> dict:
    p = project / MANIFEST_REL
    if not p.is_file():
        return {"version": 1, "skills": {}}
    try:
        raw = json.loads(_read_text(p))
        if isinstance(raw, dict) and isinstance(raw.get("skills"), dict):
            return {"version": int(raw.get("version", 1)), "skills": dict(raw["skills"])}
    except Exception:
        pass
    return {"version": 1, "skills": {}}


def _save_manifest(project: Path, manifest: dict) -> None:
    p = project / MANIFEST_REL
    if not manifest.get("skills"):
        if p.is_file():
            p.unlink()
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def _prune_empty_archive_dirs(project: Path) -> None:
    archive_skills = project / ARCHIVE_REL
    if archive_skills.is_dir():
        remaining = [
            x
            for x in archive_skills.iterdir()
            if x.name not in ("README.md", "manifest.json") and not x.name.startswith(".")
        ]
        if not remaining:
            for meta_name in ("README.md", "manifest.json"):
                mp = archive_skills / meta_name
                if mp.is_file():
                    mp.unlink()
            try:
                archive_skills.rmdir()
            except OSError:
                pass
    archive_root = project / ARCHIVE_ROOT_REL
    if archive_root.is_dir():
        try:
            if not any(archive_root.iterdir()):
                archive_root.rmdir()
        except OSError:
            pass


def _write_archive_readme(project: Path, manifest: dict, archived: dict[str, dict]) -> None:
    if not archived:
        return
    lines = [
        "# Archived Skills",
        "",
        "These skills were moved out of `.agents/skills/` via `/manage-skills --archive` to",
        "reduce Antigravity's active skill context footprint while keeping them available for",
        "future reference.",
        "",
        "## Restore Instructions",
        "",
        "- Restore one skill: `/manage-skills --restore <skill>`",
        "- Restore via helper script: `python3 .agents/skills/manage-skills/scripts/skill_manager.py --restore <skill>`",
        "- Restore all archived skills: `/manage-skills --restore all`",
        "",
        "## Archived Inventory",
        "",
        "| Skill | Archived Date | Summary |",
        "|---|---|---|",
    ]
    m_skills = manifest.get("skills", {})
    for name in sorted(archived):
        rec = m_skills.get(name, {})
        adate = rec.get("archived_date", date.today().isoformat())
        desc = archived[name].get("description") or "(no description)"
        summary = desc.replace("|", "\\|")
        if len(summary) > 100:
            summary = summary[:97].rsplit(" ", 1)[0] + "..."
        lines.append(f"| `{name}` | {adate} | {summary} |")
    lines.append("")
    _write_text(project / ARCHIVE_README_REL, "\n".join(lines))


def _code_span_ranges(text: str) -> list[tuple[int, int]]:
    ranges: list[tuple[int, int]] = []
    for m in FENCE_RE.finditer(text):
        ranges.append((m.start(), m.end()))
    for m in INLINE_CODE_RE.finditer(text):
        s, e = m.start(), m.end()
        if not any(rs <= s and e <= re_ for rs, re_ in ranges):
            ranges.append((s, e))
    return ranges


def _inside_ranges(pos: int, end: int, ranges: list[tuple[int, int]]) -> bool:
    return any(rs <= pos and end <= re_ for rs, re_ in ranges)


def _format_summary_row(name: str, desc: str) -> str:
    clean = re.sub(r"\s+", " ", desc).strip().replace("|", "\\|")
    if len(clean) > 108:
        clean = clean[:105].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return f"| `/{name}` | {clean} |"


def _inventory_counts(project: Path) -> dict[str, int]:
    return {
        "skills": len(list((project / ".agents/skills").glob("*/SKILL.md"))),
        "agents": len(list((project / ".agents/agents").glob("*.md"))),
        "rules": len(list((project / ".agents/rules").glob("*.md"))),
        "hooks": (
            len(list((project / ".agents/hooks").glob("*.py")))
            + len(list((project / ".agents/hooks").glob("*.sh")))
        ),
    }


def _update_readme_table_and_counts(
    text: str,
    active: dict[str, dict],
    counts: dict[str, int],
    manifest: dict,
) -> tuple[str, dict[str, str]]:
    """Update README.md skills table + count assertions; return (new_text, removed_rows)."""
    lines = text.splitlines()
    removed_rows: dict[str, str] = {}

    # 1. Enumerative table
    marker_idx = None
    for idx, line in enumerate(lines):
        if TABLE_MARKER_RE.search(line):
            marker_idx = idx
            break

    if marker_idx is not None:
        j = marker_idx + 1
        while j < len(lines) and not lines[j].lstrip().startswith("|"):
            j += 1
        if j + 1 < len(lines) and lines[j].lstrip().startswith("|") and "---" in lines[j + 1]:
            row_start = j + 2
            row_end = row_start
            existing_rows: dict[str, str] = {}
            while row_end < len(lines) and lines[row_end].lstrip().startswith("|"):
                row_line = lines[row_end]
                sm = re.match(r"^\|\s*`?/([a-z0-9-]+)`?\s*\|", row_line.strip())
                if sm:
                    sname = sm.group(1)
                    existing_rows[sname] = row_line
                    if sname not in active:
                        removed_rows[sname] = row_line
                row_end += 1

            m_skills = manifest.get("skills", {})
            new_rows: list[str] = []
            for sname in sorted(active):
                if sname in existing_rows:
                    new_rows.append(existing_rows[sname])
                elif isinstance(m_skills.get(sname), dict) and m_skills[sname].get("readme_row"):
                    new_rows.append(m_skills[sname]["readme_row"])
                else:
                    new_rows.append(_format_summary_row(sname, active[sname]["description"]))
            lines = lines[:row_start] + new_rows + lines[row_end:]

    new_text = "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    new_text = _update_count_assertions(new_text, counts, is_readme=True)
    return new_text, removed_rows


def _update_count_assertions(text: str, counts: dict[str, int], is_readme: bool = False) -> str:
    s = counts["skills"]
    a = counts["agents"]
    r = counts["rules"]
    h = counts["hooks"]

    if is_readme:
        text = re.sub(
            r"(\*\*)\d+(\s+modular\s+skills\*\*)",
            rf"\g<1>{s}\g<2>",
            text,
        )

    # Compound phrasings matching scripts/check-surface-sync.py
    text = re.sub(
        r"\b\d+(\s+agents?,\s+)\d+(\s+skills?,\s+)\d+(\s+rules?,\s+)\d+(\s+hooks?)",
        rf"{a}\g<1>{s}\g<2>{r}\g<3>{h}\g<4>",
        text,
    )
    text = re.sub(
        r"\b\d+(\s+agents?,\s+)\d+(\s+skills?,?\s+and\s+)\d+(\s+rules?)",
        rf"{a}\g<1>{s}\g<2>{r}\g<3>",
        text,
    )
    text = re.sub(
        r"\b\d+(\s+agents?,\s+)\d+(\s+skills?,\s+)\d+(\s+rules?(?!\s*,))",
        rf"{a}\g<1>{s}\g<2>{r}\g<3>",
        text,
    )
    text = re.sub(
        r"\b\d+(\s+skills?,\s+)\d+(\s+specialized\s+agents?,\s+)\d+(\s+rules?)",
        rf"{s}\g<1>{a}\g<2>{r}\g<3>",
        text,
    )
    text = re.sub(
        r"\b\d+(\s+slash\s+commands?\s*\+\s*)\d+(\s+context-aware\s+rules?)",
        rf"{s}\g<1>{r}\g<2>",
        text,
    )

    # Singular phrasings matching scripts/check-surface-sync.py
    text = re.sub(
        r"(this template['’]s\s+)\d+\b",
        rf"\g<1>{s}",
        text,
    )
    text = re.sub(
        r"(\()\d+(\s+skills?\s+for\b)",
        rf"\g<1>{s}\g<2>",
        text,
    )
    text = re.sub(
        r"(guide includes\s+)\d+\b",
        rf"\g<1>{s}",
        text,
    )
    return text


def _update_gemini_quick_ref(
    text: str,
    removed_names: set[str],
) -> tuple[str, dict[str, list[dict[str, str]]]]:
    """Remove archived/deleted skills from GEMINI.md ## Skills Quick Reference."""
    if not removed_names:
        return text, {}
    lines = text.splitlines()
    in_section = False
    edits_by_skill: dict[str, list[dict[str, str]]] = {}

    for idx, line in enumerate(lines):
        if re.match(r"^##\s+Skills Quick Reference\s*$", line):
            in_section = True
            continue
        if in_section and (re.match(r"^##\s+", line) or re.match(r"^---\s*$", line)):
            break
        if not in_section:
            continue

        m_bullet = re.match(r"^(-\s+\*\*[^*]+:\*\*)(.*)$", line)
        if m_bullet:
            prefix = m_bullet.group(1)
            rest = m_bullet.group(2)
            bullet_changed = False
            for sname in sorted(removed_names):
                pat = re.compile(rf"\s*`/{re.escape(sname)}`(?:\s*\(`[^)]*`\))?")
                m_tok = pat.search(rest)
                if m_tok:
                    edits_by_skill.setdefault(sname, []).append(
                        {"line_prefix": prefix, "token": m_tok.group(0).strip()}
                    )
                    rest = pat.sub("", rest)
                    bullet_changed = True
            if bullet_changed:
                rest = re.sub(r" {2,}", " ", rest).rstrip()
                if not rest.strip():
                    rest = " *(none active)*"
                lines[idx] = prefix + rest
        elif line.strip() and not line.strip().startswith("The full table"):
            # Summary prose line (e.g. Stata (`/stata-replication`), R packages ...)
            updated = line
            prose_changed = False
            for sname in sorted(removed_names):
                pat_p = re.compile(rf"(?:,\s*)?`/{re.escape(sname)}`")
                if pat_p.search(updated):
                    updated = pat_p.sub("", updated)
                    prose_changed = True
            if prose_changed:
                updated = re.sub(r"\(\s*\)", "", updated)
                updated = re.sub(r"\s+,", ",", updated)
                updated = re.sub(r",\s*,", ",", updated)
                updated = re.sub(r" {2,}", " ", updated).strip()
                lines[idx] = updated

    return "\n".join(lines) + ("\n" if text.endswith("\n") else ""), edits_by_skill


def _iter_repo_markdown_files(project: Path) -> list[Path]:
    files: list[Path] = []
    for p in sorted(project.glob("*.md")):
        if p.name != "CHANGELOG.md":
            files.append(p)
    for sub in (".agents", "templates", ".github"):
        base = project / sub
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*.md")):
            rel = p.relative_to(project).as_posix()
            if rel.startswith(".agents/archive/"):
                continue
            files.append(p)
    return files


def _rewrite_broken_skill_links(
    project: Path,
    active: dict[str, dict],
    archived: dict[str, dict],
    target_delete: set[str],
    dry_run: bool,
) -> tuple[dict[str, list[dict[str, str]]], list[str]]:
    """Rewrite relative markdown links pointing into missing/archived skills."""
    rewritten_by_skill: dict[str, list[dict[str, str]]] = {}
    changed_files: list[str] = []

    for md in _iter_repo_markdown_files(project):
        orig_text = _read_text(md)
        code_ranges = _code_span_ranges(orig_text)
        replacements: list[tuple[int, int, str]] = []
        rel_md = md.relative_to(project).as_posix()

        for m in LINK_RE.finditer(orig_text):
            if _inside_ranges(m.start(), m.end(), code_ranges):
                continue
            target = m.group(2) if m.group(2) is not None else m.group(3)
            if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path_part = unquote(target.partition("#")[0])
            if not path_part:
                continue
            resolved = Path(os.path.normpath(md.parent / path_part))
            try:
                rel_target = resolved.relative_to(project).as_posix()
            except ValueError:
                continue
            sm = re.match(r"^\.agents/skills/([a-z0-9-]+)(?:/|$)", rel_target)
            if not sm:
                continue
            sname = sm.group(1)
            if sname in active:
                continue
            status = "removed" if sname in target_delete or sname not in archived else "archived"
            label = m.group(1)
            if "`" in label:
                rep = f"{label} *({status})*"
            else:
                rep = f"`{label}` *({status})*"
            replacements.append((m.start(), m.end(), rep))
            if sname in archived:
                rewritten_by_skill.setdefault(sname, []).append(
                    {"file": rel_md, "original": m.group(0), "replacement": rep}
                )

        if replacements:
            out = orig_text
            for s, e, rep in reversed(replacements):
                out = out[:s] + rep + out[e:]
            if out != orig_text:
                changed_files.append(rel_md)
                if not dry_run:
                    _write_text(md, out)

    return rewritten_by_skill, changed_files


def _update_rule_frontmatter(
    project: Path,
    inactive_names: set[str],
    archived_names: set[str],
    dry_run: bool,
) -> tuple[dict[str, list[dict[str, str]]], list[str]]:
    removed_by_skill: dict[str, list[dict[str, str]]] = {}
    changed_files: list[str] = []
    rules_dir = project / ".agents/rules"
    if not rules_dir.is_dir() or not inactive_names:
        return removed_by_skill, changed_files

    for rule_md in sorted(rules_dir.glob("*.md")):
        orig = _read_text(rule_md)
        m = FM_RE.match(orig)
        if not m:
            continue
        fm_lines = m.group(1).splitlines()
        new_fm_lines: list[str] = []
        changed = False
        rel_rule = rule_md.relative_to(project).as_posix()

        for line in fm_lines:
            matched_skill = None
            for sname in inactive_names:
                if f".agents/skills/{sname}/SKILL.md" in line and re.match(r"^\s*-\s+", line):
                    matched_skill = sname
                    break
            if matched_skill is not None:
                changed = True
                if matched_skill in archived_names:
                    removed_by_skill.setdefault(matched_skill, []).append(
                        {"file": rel_rule, "line": line}
                    )
                continue
            new_fm_lines.append(line)

        if changed:
            new_text = "---\n" + "\n".join(new_fm_lines) + "\n---\n" + orig[m.end():]
            changed_files.append(rel_rule)
            if not dry_run:
                _write_text(rule_md, new_text)

    return removed_by_skill, changed_files


def _update_archived_placeholders_to_removed(
    project: Path,
    deleted_from_archive: set[str],
    manifest: dict,
    dry_run: bool,
) -> list[str]:
    changed_files: list[str] = []
    m_skills = manifest.get("skills", {})
    for sname in sorted(deleted_from_archive):
        rec = m_skills.get(sname)
        if not isinstance(rec, dict):
            continue
        for entry in rec.get("rewritten_links", []):
            rel_f = entry.get("file")
            rep = entry.get("replacement", "")
            if not rel_f or "*(archived)*" not in rep:
                continue
            fpath = project / rel_f
            if not fpath.is_file():
                continue
            orig = _read_text(fpath)
            new_rep = rep.replace("*(archived)*", "*(removed)*")
            if rep in orig:
                updated = orig.replace(rep, new_rep)
                changed_files.append(rel_f)
                if not dry_run:
                    _write_text(fpath, updated)
    return changed_files


def _sync_surfaces(
    project: Path,
    manifest: dict,
    archived_names: set[str],
    deleted_names: set[str],
    dry_run: bool,
) -> dict:
    active = _scan_skills_dir(project / SKILLS_REL)
    archived = _scan_skills_dir(project / ARCHIVE_REL)
    counts = _inventory_counts(project)
    changed_files: list[str] = []

    # 1. README.md
    removed_rows: dict[str, str] = {}
    readme_p = project / "README.md"
    if readme_p.is_file():
        orig = _read_text(readme_p)
        updated, removed_rows = _update_readme_table_and_counts(orig, active, counts, manifest)
        if updated != orig:
            changed_files.append("README.md")
            if not dry_run:
                _write_text(readme_p, updated)

    # 2. GEMINI.md
    gemini_edits_by_skill: dict[str, list[dict[str, str]]] = {}
    gemini_p = project / "GEMINI.md"
    if gemini_p.is_file():
        orig = _read_text(gemini_p)
        updated = _update_count_assertions(orig, counts)
        inactive = set(archived) | deleted_names
        updated, gemini_edits_by_skill = _update_gemini_quick_ref(updated, inactive)
        if updated != orig:
            changed_files.append("GEMINI.md")
            if not dry_run:
                _write_text(gemini_p, updated)

    # 3. Other count-gated surfaces (if present)
    for rel_s in ("templates/skill-template.md", "docs/workflow-guide.html", "docs/index.html"):
        sp = project / rel_s
        if sp.is_file():
            orig = _read_text(sp)
            updated = _update_count_assertions(orig, counts)
            if updated != orig:
                changed_files.append(rel_s)
                if not dry_run:
                    _write_text(sp, updated)

    # 4. Relative markdown links
    rewritten_links_by_skill, link_files = _rewrite_broken_skill_links(
        project, active, archived, deleted_names, dry_run=dry_run
    )
    changed_files.extend(link_files)

    # 5. Rule paths:/globs: frontmatter
    rule_edits_by_skill, rule_files = _update_rule_frontmatter(
        project, set(archived) | deleted_names, set(archived), dry_run=dry_run
    )
    changed_files.extend(rule_files)

    # 6. Persist manifest metadata for newly/currently archived skills
    if not dry_run:
        m_skills = manifest.setdefault("skills", {})
        for sname in sorted(archived):
            rec = m_skills.setdefault(sname, {"archived_date": date.today().isoformat()})
            if sname in removed_rows and not rec.get("readme_row"):
                rec["readme_row"] = removed_rows[sname]
            if sname in rewritten_links_by_skill:
                existing = rec.setdefault("rewritten_links", [])
                for item in rewritten_links_by_skill[sname]:
                    if item not in existing:
                        existing.append(item)
            if sname in rule_edits_by_skill:
                existing_r = rec.setdefault("removed_rule_paths", [])
                for item in rule_edits_by_skill[sname]:
                    if item not in existing_r:
                        existing_r.append(item)
            if sname in gemini_edits_by_skill:
                existing_g = rec.setdefault("gemini_edits", [])
                for item in gemini_edits_by_skill[sname]:
                    if item not in existing_g:
                        existing_g.append(item)
        _save_manifest(project, manifest)
        if archived:
            _write_archive_readme(project, manifest, archived)
            changed_files.append(ARCHIVE_README_REL.as_posix())
            changed_files.append(MANIFEST_REL.as_posix())
        else:
            _prune_empty_archive_dirs(project)

    # Non-fatal advisory if CHANGELOG.md current release header claims a different count
    changelog_advisory = None
    cl_p = project / "CHANGELOG.md"
    if cl_p.is_file():
        cl_text = _read_text(cl_p)
        m_rel = re.search(r"^\*\*Inventory at release:\s*(\d+)\s+skills,", cl_text, re.M)
        if m_rel and int(m_rel.group(1)) != counts["skills"]:
            changelog_advisory = (
                f"CHANGELOG.md top Inventory line still states {m_rel.group(1)} skills "
                f"(left untouched; active on disk is {counts['skills']})."
            )

    dedup_files = list(dict.fromkeys(changed_files))
    return {
        "counts": counts,
        "updated_files": dedup_files,
        "changelog_advisory": changelog_advisory,
    }


def _restore_recorded_references(project: Path, manifest: dict, targets: list[str], dry_run: bool) -> list[str]:
    changed_files: list[str] = []
    m_skills = manifest.get("skills", {})
    for sname in targets:
        rec = m_skills.get(sname)
        if not isinstance(rec, dict):
            continue

        # 1. Restore markdown links
        for item in rec.get("rewritten_links", []):
            rel_f = item.get("file")
            orig_link = item.get("original")
            rep = item.get("replacement")
            if not rel_f or not orig_link or not rep:
                continue
            fpath = project / rel_f
            if not fpath.is_file():
                continue
            content = _read_text(fpath)
            if rep in content:
                updated = content.replace(rep, orig_link)
                if updated != content:
                    changed_files.append(rel_f)
                    if not dry_run:
                        _write_text(fpath, updated)

        # 2. Restore rule paths:/globs:
        for item in rec.get("removed_rule_paths", []):
            rel_f = item.get("file")
            line_to_restore = item.get("line")
            if not rel_f or not line_to_restore:
                continue
            fpath = project / rel_f
            if not fpath.is_file():
                continue
            content = _read_text(fpath)
            m = FM_RE.match(content)
            if not m or line_to_restore in m.group(1):
                continue
            fm_lines = m.group(1).splitlines()
            inserted = False
            new_fm: list[str] = []
            for ln in fm_lines:
                new_fm.append(ln)
                if not inserted and re.match(r"^(?:paths|globs):\s*$", ln):
                    new_fm.append(line_to_restore)
                    inserted = True
            if inserted:
                updated = "---\n" + "\n".join(new_fm) + "\n---\n" + content[m.end():]
                changed_files.append(rel_f)
                if not dry_run:
                    _write_text(fpath, updated)

        # 3. Restore GEMINI.md quick reference tokens
        gemini_p = project / "GEMINI.md"
        if gemini_p.is_file() and rec.get("gemini_edits"):
            g_content = _read_text(gemini_p)
            g_lines = g_content.splitlines()
            g_changed = False
            for g_item in rec["gemini_edits"]:
                prefix = g_item.get("line_prefix", "")
                token = g_item.get("token", "")
                if not prefix or not token:
                    continue
                for idx, gln in enumerate(g_lines):
                    if gln.startswith(prefix) and f"`/{sname}`" not in gln:
                        base = gln.replace(" *(none active)*", "")
                        g_lines[idx] = f"{base} {token}"
                        g_changed = True
                        break
            if g_changed:
                changed_files.append("GEMINI.md")
                if not dry_run:
                    _write_text(
                        gemini_p,
                        "\n".join(g_lines) + ("\n" if g_content.endswith("\n") else ""),
                    )

        if not dry_run:
            m_skills.pop(sname, None)

    return changed_files


def _resolve_targets(
    raw_names: list[str],
    use_unmatched: bool,
    categories: list[str],
    active: dict[str, dict],
    archived: dict[str, dict],
    skill_cats: dict[str, set[str]],
    stack_tags: set[str] | None,
    mode: str,
) -> tuple[list[str], list[str], str | None]:
    """Return (resolved_targets, warnings, error_msg)."""
    warnings: list[str] = []
    targets: list[str] = []

    for raw in raw_names:
        for part in raw.split(","):
            s = part.strip().lstrip("/")
            if s:
                targets.append(s)

    if categories:
        for raw_c in categories:
            for c in raw_c.split(","):
                cat = c.strip()
                if not cat:
                    continue
                if cat not in skill_cats:
                    valid = ", ".join(sorted(skill_cats))
                    return [], warnings, f"Unknown category '{cat}'. Valid categories: {valid}"
                for sname in sorted(skill_cats[cat]):
                    if sname in active and sname not in HARD_PROTECTED:
                        targets.append(sname)

    if use_unmatched:
        if stack_tags is None:
            return (
                [],
                warnings,
                "No /onboard stack profile found in .agents/state/feature-discovery.json. "
                "Run /onboard first or pass explicit skill names / --category <cat>.",
            )
        for sname in sorted(active):
            if sname in UNMATCHED_EXEMPT:
                continue
            cats = {c for c, members in skill_cats.items() if sname in members}
            if not cats or not (cats & stack_tags):
                targets.append(sname)

    # Deduplicate preserving order
    targets = list(dict.fromkeys(targets))

    if mode == "restore":
        if targets == ["all"]:
            targets = sorted(archived)
        missing = [t for t in targets if t not in archived]
        if missing:
            return [], warnings, f"Not found in .agents/archive/skills/: {', '.join(missing)}"
        return targets, warnings, None

    # mode in ("archive", "delete")
    blocked = [t for t in targets if t in HARD_PROTECTED]
    if blocked:
        return [], warnings, f"Refusing to {mode} protected skill(s): {', '.join(blocked)}"

    pool = set(active) | (set(archived) if mode == "delete" else set())
    missing = [t for t in targets if t not in pool]
    if missing:
        hint = (
            " (already archived)"
            if mode == "archive" and all(t in archived for t in missing)
            else ""
        )
        return [], warnings, f"Skill(s) not found{hint}: {', '.join(missing)}"

    warn_hits = [t for t in targets if t in CORE_WARN]
    if warn_hits:
        warnings.append(
            f"Core workflow skill(s) included in {mode}: {', '.join(warn_hits)}"
        )
    return targets, warnings, None


def cmd_status(project: Path) -> int:
    active = _scan_skills_dir(project / SKILLS_REL)
    archived = _scan_skills_dir(project / ARCHIVE_REL)
    skill_cats, stack_fn = _load_discovery_helpers(project)
    profile = _load_profile(project)
    stack_tags = stack_fn(profile) if profile else None

    matched: list[str] = []
    unmatched: list[str] = []
    if stack_tags is not None:
        for sname in sorted(active):
            cats = {c for c, members in skill_cats.items() if sname in members}
            if cats & stack_tags:
                matched.append(sname)
            elif sname not in UNMATCHED_EXEMPT:
                unmatched.append(sname)
            else:
                matched.append(sname)

    cat_summary = {
        c: len([s for s in members if s in active])
        for c, members in sorted(skill_cats.items())
    }
    print(
        json.dumps(
            {
                "active_count": len(active),
                "archived_count": len(archived),
                "active_skills": sorted(active),
                "archived_skills": sorted(archived),
                "profile": profile,
                "matched_count": len(matched) if stack_tags is not None else None,
                "unmatched_count": len(unmatched) if stack_tags is not None else None,
                "unmatched_skills": unmatched if stack_tags is not None else None,
                "categories": cat_summary,
            },
            indent=2,
        )
    )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Manage active and archived skills cleanly")
    ap.add_argument("--project", default=".", help="Repository root path")
    mode_grp = ap.add_mutually_exclusive_group(required=True)
    mode_grp.add_argument("--status", action="store_true")
    mode_grp.add_argument("--archive", nargs="*", metavar="SKILL")
    mode_grp.add_argument("--restore", nargs="*", metavar="SKILL")
    mode_grp.add_argument("--delete", nargs="*", metavar="SKILL")
    mode_grp.add_argument("--sync-only", action="store_true")
    ap.add_argument("--unmatched", action="store_true")
    ap.add_argument("--category", action="append", default=[])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    project = Path(args.project).resolve()
    if args.status:
        return cmd_status(project)

    active = _scan_skills_dir(project / SKILLS_REL)
    archived = _scan_skills_dir(project / ARCHIVE_REL)
    manifest = _load_manifest(project)
    skill_cats, stack_fn = _load_discovery_helpers(project)
    profile = _load_profile(project)
    stack_tags = stack_fn(profile) if profile else None

    if args.sync_only:
        sync_res = _sync_surfaces(
            project, manifest, set(archived), set(), dry_run=args.dry_run
        )
        print(
            json.dumps(
                {
                    "action": "sync-only",
                    "dry_run": args.dry_run,
                    **sync_res,
                },
                indent=2,
            )
        )
        return 0

    if args.archive is not None:
        mode = "archive"
        raw_names = args.archive
    elif args.restore is not None:
        mode = "restore"
        raw_names = args.restore
    else:
        mode = "delete"
        raw_names = args.delete

    targets, warnings, err = _resolve_targets(
        raw_names,
        args.unmatched,
        args.category,
        active,
        archived,
        skill_cats,
        stack_tags,
        mode,
    )
    if err:
        print(json.dumps({"error": err}, indent=2), file=sys.stderr)
        return 1
    if not targets:
        print(
            json.dumps(
                {
                    "action": mode,
                    "dry_run": args.dry_run,
                    "targets": [],
                    "message": "No matching skills to process.",
                },
                indent=2,
            )
        )
        return 0

    if mode == "archive":
        sim_active = {k: v for k, v in active.items() if k not in targets}
        sim_archived = dict(archived)
        for t in targets:
            sim_archived[t] = active[t]
        if not args.dry_run:
            (project / ARCHIVE_REL).mkdir(parents=True, exist_ok=True)
            for t in targets:
                shutil.move(str(active[t]["dir"]), str(project / ARCHIVE_REL / t))
            sync_res = _sync_surfaces(
                project, manifest, set(sim_archived), set(), dry_run=False
            )
        else:
            # Dry-run preview: compute affected surfaces without touching disk
            sync_res = _dry_run_preview(
                project, manifest, sim_active, sim_archived, set()
            )
        print(
            json.dumps(
                {
                    "action": "archive",
                    "dry_run": args.dry_run,
                    "targets": targets,
                    "warnings": warnings,
                    **sync_res,
                },
                indent=2,
            )
        )
        return 0

    if mode == "restore":
        sim_active = dict(active)
        for t in targets:
            sim_active[t] = archived[t]
        sim_archived = {k: v for k, v in archived.items() if k not in targets}
        restored_files = _restore_recorded_references(
            project, manifest, targets, dry_run=args.dry_run
        )
        if not args.dry_run:
            for t in targets:
                shutil.move(str(archived[t]["dir"]), str(project / SKILLS_REL / t))
            sync_res = _sync_surfaces(
                project, manifest, set(sim_archived), set(), dry_run=False
            )
        else:
            sync_res = _dry_run_preview(
                project, manifest, sim_active, sim_archived, set()
            )
        sync_res["updated_files"] = list(
            dict.fromkeys(restored_files + sync_res["updated_files"])
        )
        print(
            json.dumps(
                {
                    "action": "restore",
                    "dry_run": args.dry_run,
                    "targets": targets,
                    "warnings": warnings,
                    **sync_res,
                },
                indent=2,
            )
        )
        return 0

    # mode == "delete"
    delete_set = set(targets)
    deleted_from_archive = delete_set & set(archived)
    sim_active = {k: v for k, v in active.items() if k not in delete_set}
    sim_archived = {k: v for k, v in archived.items() if k not in delete_set}

    placeholder_files = _update_archived_placeholders_to_removed(
        project, deleted_from_archive, manifest, dry_run=args.dry_run
    )
    if not args.dry_run:
        for t in targets:
            if t in active:
                shutil.rmtree(active[t]["dir"])
            if t in archived:
                shutil.rmtree(archived[t]["dir"])
            manifest.get("skills", {}).pop(t, None)
        sync_res = _sync_surfaces(
            project, manifest, set(sim_archived), delete_set, dry_run=False
        )
    else:
        sync_res = _dry_run_preview(
            project, manifest, sim_active, sim_archived, delete_set
        )
    sync_res["updated_files"] = list(
        dict.fromkeys(placeholder_files + sync_res["updated_files"])
    )
    print(
        json.dumps(
            {
                "action": "delete",
                "dry_run": args.dry_run,
                "targets": targets,
                "warnings": warnings,
                **sync_res,
            },
            indent=2,
        )
    )
    return 0


def _dry_run_preview(
    project: Path,
    manifest: dict,
    sim_active: dict[str, dict],
    sim_archived: dict[str, dict],
    deleted_names: set[str],
) -> dict:
    """Compute exact surface/link/rule changes for --dry-run without modifying disk."""
    counts = _inventory_counts(project)
    counts["skills"] = len(sim_active)
    changed_files: list[str] = []

    readme_p = project / "README.md"
    if readme_p.is_file():
        orig = _read_text(readme_p)
        upd, _ = _update_readme_table_and_counts(orig, sim_active, counts, manifest)
        if upd != orig:
            changed_files.append("README.md")

    gemini_p = project / "GEMINI.md"
    if gemini_p.is_file():
        orig = _read_text(gemini_p)
        upd = _update_count_assertions(orig, counts)
        upd, _ = _update_gemini_quick_ref(upd, set(sim_archived) | deleted_names)
        if upd != orig:
            changed_files.append("GEMINI.md")

    for rel_s in ("templates/skill-template.md", "docs/workflow-guide.html", "docs/index.html"):
        sp = project / rel_s
        if sp.is_file():
            orig = _read_text(sp)
            if _update_count_assertions(orig, counts) != orig:
                changed_files.append(rel_s)

    _, link_files = _rewrite_broken_skill_links(
        project, sim_active, sim_archived, deleted_names, dry_run=True
    )
    changed_files.extend(link_files)
    _, rule_files = _update_rule_frontmatter(
        project, set(sim_archived) | deleted_names, set(sim_archived), dry_run=True
    )
    changed_files.extend(rule_files)
    if sim_archived:
        changed_files.append(ARCHIVE_README_REL.as_posix())
        changed_files.append(MANIFEST_REL.as_posix())

    return {
        "counts": counts,
        "updated_files": list(dict.fromkeys(changed_files)),
    }


if __name__ == "__main__":
    sys.exit(main())
