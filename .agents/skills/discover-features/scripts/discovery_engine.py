#!/usr/bin/env python3
"""
Deterministic Feature Discovery Engine for /discover-features and /onboard.

Maintains `.agents/state/feature-discovery.json` using a 4-state mastery model
(`unseen`, `backstage`, `sampled`, `mastered`, plus `dismissed`) and selects a
compact 2-slot recommendation payload from live `.agents/skills/*/SKILL.md`
files on disk. Stdlib-only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path

STATE_REL = Path(".agents/state/feature-discovery.json")
COOLDOWN_DAYS = 30
AUTO_MASTER_EXPLICIT = 3

EXCLUDED_SELF = {"discover-features", "onboard"}

TIER_1 = {
    "checkpoint", "compress-session", "commit", "learn", "promote-memory",
    "issues", "context-status", "permission-check", "interview-me", "lit-review",
    "research-ideation", "data-analysis", "diagnose", "challenge", "review-r",
    "audit-reproducibility", "r-package-check", "review-paper", "humanize",
    "verify-claims", "validate-bib", "blast-radius", "create-lecture",
    "compile-latex", "proofread", "qa-quarto", "slide-excellence", "math-proof",
    "sync-upstream",
}

TIER_2 = {
    "seven-pass-review", "oracle-review", "differential-audit", "credible-claims",
    "adjudicate-review", "deep-audit", "vaccinate", "verify-artifact",
    "preregister", "power-analysis", "simulation-study", "replication-package",
    "capture-environment", "disclosure-check", "r-econometrics", "pyfixest",
    "stata-replication", "wrds", "sec-edgar", "econ-write", "econ-humanizer",
    "econ-referee", "econ-slides", "econ-visualization", "respond-to-referees",
    "submission-disclosures", "voice-profile", "paper-pdf", "paper-2-acfin-web",
    "pedagogy-review", "devils-advocate", "visual-audit", "new-diagram",
    "extract-tikz", "translate-to-quarto", "deploy", "teach-from-paper",
    "scaffold-exercises", "syllabus", "respond-to-eval", "co-math-init",
    "co-math-status", "gemini-math", "codex-math", "proof-readability",
    "latex-econ-model", "grant-proposal", "data-management-plan",
    "coauthor-brief", "triage-inbox", "manage-skills",
}

SKILL_CATEGORIES: dict[str, set[str]] = {
    "meta-workflow": {
        "checkpoint", "compress-session", "commit", "learn", "promote-memory",
        "issues", "context-status", "permission-check", "new-skill", "coauthor-brief",
        "triage-inbox", "update-memory", "manage-skills", "sync-upstream",
    },
    "slides": {
        "create-lecture", "compile-latex", "proofread", "qa-quarto", "slide-excellence",
        "pedagogy-review", "devils-advocate", "visual-audit", "new-diagram",
        "extract-tikz", "translate-to-quarto", "deploy", "beamer-presentation",
        "econ-slides", "scientific-slides",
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

COMPANIONS: dict[str, str] = {
    "review-paper": "agents: editor, domain-referee, methods-referee",
    "seven-pass-review": "spawns 7 fresh-context passes; pair with /adjudicate-review",
    "qa-quarto": "agents: quarto-critic, quarto-fixer + scripts/slide-qa.py",
    "slide-excellence": "agents: slide-auditor, pedagogy-reviewer, proofreader",
    "verify-claims": "agent: claim-verifier (Chain-of-Verification)",
    "humanize": "agent: humanize-auditor + rule writing-with-ai.md",
    "new-diagram": "agent: tikz-reviewer",
    "review-r": "agent: r-reviewer",
    "simulation-study": "agent: sim-reviewer",
    "r-package-check": "agent: r-package-reviewer",
    "co-math-init": "agents: project-coordinator, prover, coder, literature-reviewer, lean-prover",
    "audit-reproducibility": "hook: claim-reconcile.py",
    "promote-memory": "agent: promote-memory-council + rule meta-governance.md",
    "checkpoint": "hook: session-handoff.py",
    "compress-session": "hook: session-handoff.py",
    "sync-upstream": "hook: upstream-update-check.py",
}

FM_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
FLAG_RE = re.compile(r"--[a-z][a-z0-9-]*\b(?!=)")
SLASH_RE = re.compile(r"(?<![A-Za-z0-9_./:-])/([a-z0-9]+(?:-[a-z0-9]+)*)")


def _default_state() -> dict:
    return {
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


def _load_state(project: Path) -> dict:
    p = project / STATE_REL
    if not p.is_file():
        return _default_state()
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return _default_state()
    except Exception:
        return _default_state()
    st = _default_state()
    if isinstance(raw.get("profile"), dict):
        st["profile"].update(raw["profile"])
    if isinstance(raw.get("preferences"), dict):
        st["preferences"].update(raw["preferences"])
    if isinstance(raw.get("skills"), dict):
        st["skills"] = dict(raw["skills"])
    if isinstance(raw.get("suggested"), dict):
        st["suggested"] = dict(raw["suggested"])
    return st


def _save_state(project: Path, state: dict) -> None:
    p = project / STATE_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def _parse_fm_field(fm: str, key: str) -> str:
    m = re.search(rf"^{re.escape(key)}:[ \t]*(.*(?:\n[ \t]+\S.*)*)", fm, re.M)
    if not m:
        return ""
    val = re.sub(r"\s+", " ", m.group(1)).strip()
    if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
        val = val[1:-1]
    return val


def _load_skills_catalog(project: Path) -> dict[str, dict]:
    skills_dir = project / ".agents" / "skills"
    catalog: dict[str, dict] = {}
    if not skills_dir.is_dir():
        return catalog
    for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
        name = skill_md.parent.name
        try:
            text = skill_md.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        m = FM_RE.match(text)
        fm = m.group(1) if m else ""
        desc = _parse_fm_field(fm, "description")
        hint = _parse_fm_field(fm, "argument-hint")
        flags = list(dict.fromkeys(FLAG_RE.findall(hint)))
        tier = 1 if name in TIER_1 else (2 if name in TIER_2 else 3)
        cats = [c for c, members in SKILL_CATEGORIES.items() if name in members] or ["general"]
        catalog[name] = {
            "name": name,
            "description": desc,
            "argument_hint": hint,
            "hint_flags": flags,
            "tier": tier,
            "categories": cats,
            "companion": COMPANIONS.get(name),
            "path": f".agents/skills/{name}/SKILL.md",
        }
    return catalog


def _ensure_rec(skills_map: dict, name: str, today: str) -> dict:
    raw = skills_map.get(name)
    if not isinstance(raw, dict):
        raw = {}
    return {
        "explicit_count": int(raw.get("explicit_count", 0) or 0),
        "backstage_count": int(raw.get("backstage_count", 0) or 0),
        "flags_used": list(raw.get("flags_used", []) or []),
        "first_seen": raw.get("first_seen") or today,
        "last_seen": raw.get("last_seen") or today,
        "last_explicit": raw.get("last_explicit"),
        "last_backstage": raw.get("last_backstage"),
        "mastered_manual": bool(raw.get("mastered_manual", False)),
        "dismissed": bool(raw.get("dismissed", False)),
        "snoozed_until": raw.get("snoozed_until"),
    }


def _apply_artifact_fallback(project: Path, state: dict, catalog: dict[str, dict], today: str) -> None:
    """Infer backstage skill triggers from workspace artifacts without promoting to explicit."""
    implied: set[str] = set()
    qr = project / "quality_reports"
    artifact_checks = [
        (qr / "specs", "*.md", "interview-me"),
        (qr / "checkpoints", "*.md", "checkpoint"),
        (qr / "passports", "*.yaml", "audit-reproducibility"),
        (qr / "preregistrations", "*.md", "preregister"),
        (qr / "diagnoses", "*.md", "diagnose"),
        (qr / "audits", "*.md", "deep-audit"),
        (qr, "memory_promotion_*.md", "promote-memory"),
    ]
    for folder, pat, skill in artifact_checks:
        if folder.is_dir() and any(folder.glob(pat)):
            implied.add(skill)

    if (project / ".co-math").is_dir():
        implied.add("co-math-init")

    docs_dir = project / "docs"
    if docs_dir.is_dir():
        for html in docs_dir.glob("*.html"):
            if html.name not in ("index.html", "workflow-guide.html"):
                implied.add("deploy")
                break

    for log_file in list((qr / "session_logs").glob("*.md"))[:15] if (qr / "session_logs").is_dir() else []:
        try:
            txt = log_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for m in SLASH_RE.finditer(txt):
            if m.group(1) in catalog:
                implied.add(m.group(1))

    mem_file = project / "MEMORY.md"
    if mem_file.is_file():
        try:
            txt = mem_file.read_text(encoding="utf-8", errors="replace")
            for m in SLASH_RE.finditer(txt):
                if m.group(1) in catalog:
                    implied.add(m.group(1))
        except OSError:
            pass

    skills_map = state["skills"]
    for skill in implied:
        if skill not in catalog or skill in EXCLUDED_SELF:
            continue
        rec = _ensure_rec(skills_map, skill, today)
        if rec["backstage_count"] == 0 and rec["explicit_count"] == 0:
            rec["backstage_count"] = 1
            rec["last_backstage"] = rec["last_backstage"] or today
            skills_map[skill] = rec


def _skill_state(rec: dict | None) -> str:
    if not rec:
        return "unseen"
    if rec.get("dismissed"):
        return "dismissed"
    explicit = int(rec.get("explicit_count", 0) or 0)
    backstage = int(rec.get("backstage_count", 0) or 0)
    if rec.get("mastered_manual") or explicit >= AUTO_MASTER_EXPLICIT:
        return "mastered"
    if 1 <= explicit < AUTO_MASTER_EXPLICIT:
        return "sampled"
    if explicit == 0 and backstage >= 1:
        return "backstage"
    return "unseen"


def _stack_tags(profile: dict) -> set[str]:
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


def _workspace_signals(project: Path) -> dict[str, list[str]]:
    """Detect concrete files in the repo to boost relevant skills and cite real paths."""
    signals: dict[str, list[str]] = {}

    def _collect(key: str, paths: list[Path]) -> None:
        rels = []
        for p in paths:
            if p.is_file():
                try:
                    rels.append(str(p.relative_to(project)))
                except ValueError:
                    rels.append(p.name)
            if len(rels) >= 3:
                break
        if rels:
            signals[key] = rels

    tex_slides = [p for p in (project / "Slides").glob("*.tex")] if (project / "Slides").is_dir() else []
    qmd_slides = [p for p in (project / "Quarto").glob("*.qmd")] if (project / "Quarto").is_dir() else []
    r_scripts = [p for p in (project / "scripts").rglob("*.R")] if (project / "scripts").is_dir() else []
    py_scripts = [
        p for p in (project / "scripts").rglob("*.py")
        if "discover-features" not in str(p)
    ] if (project / "scripts").is_dir() else []
    do_files = list(project.glob("**/*.do"))[:5]
    bib_files = list(project.glob("*.bib"))
    paper_tex = [p for p in project.glob("*.tex")] + list((project / "manuscript").glob("*.tex") if (project / "manuscript").is_dir() else [])

    _collect("slides_tex", tex_slides)
    _collect("quarto_qmd", qmd_slides)
    _collect("r_scripts", r_scripts)
    _collect("py_scripts", py_scripts)
    _collect("stata_do", do_files)
    _collect("bib", bib_files)
    _collect("paper_tex", paper_tex)
    return signals


def _context_boost(skill: str, cats: list[str], signals: dict[str, list[str]]) -> tuple[int, list[str]]:
    boost = 0
    evidence: list[str] = []
    if "slides_tex" in signals and ("slides" in cats or "latex" in cats):
        boost += 2
        evidence.extend(signals["slides_tex"])
    if "quarto_qmd" in signals and ("quarto" in cats or skill in {"qa-quarto", "deploy", "slide-excellence"}):
        boost += 2
        evidence.extend(signals["quarto_qmd"])
    if "r_scripts" in signals and ("r" in cats or skill in {"data-analysis", "review-r", "challenge", "audit-reproducibility"}):
        boost += 2
        evidence.extend(signals["r_scripts"])
    if "py_scripts" in signals and "python" in cats:
        boost += 1
        evidence.extend(signals["py_scripts"])
    if "stata_do" in signals and "stata" in cats:
        boost += 2
        evidence.extend(signals["stata_do"])
    if "bib" in signals and skill == "validate-bib":
        boost += 2
        evidence.extend(signals["bib"])
    if "paper_tex" in signals and ("writing-review" in cats or "theory-math" in cats):
        boost += 2
        evidence.extend(signals["paper_tex"])
    # Deduplicate evidence preserving order
    seen: list[str] = []
    for e in evidence:
        if e not in seen:
            seen.append(e)
    return boost, seen[:2]


def _days_since(iso_date: str | None, today_d: date) -> int | None:
    if not iso_date:
        return None
    try:
        return (today_d - date.fromisoformat(iso_date)).days
    except ValueError:
        return None


def _last_suggested(suggested: dict, name: str) -> str | None:
    entry = suggested.get(name)
    if isinstance(entry, dict) and entry.get("dates"):
        return str(entry["dates"][-1])
    return None


def _is_snoozed(rec: dict | None, today_d: date) -> bool:
    if not rec or not rec.get("snoozed_until"):
        return False
    try:
        return date.fromisoformat(str(rec["snoozed_until"])) > today_d
    except ValueError:
        return False


def cmd_init(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    state = _load_state(project)
    toolchain = [t.strip() for t in (args.toolchain or "").split(",") if t.strip()]
    state["profile"] = {
        "archetype": args.archetype,
        "discipline": args.discipline,
        "toolchain": toolchain,
    }
    state["preferences"]["cadence"] = args.cadence
    state["preferences"]["batch_size"] = args.batch_size

    today = date.today().isoformat()
    rec = _ensure_rec(state["skills"], "onboard", today)
    if rec["explicit_count"] < 1:
        rec["explicit_count"] = 1
    rec["last_explicit"] = today
    rec["last_seen"] = today
    state["skills"]["onboard"] = rec

    _save_state(project, state)
    print(json.dumps({
        "status": "initialized",
        "ledger": str(STATE_REL),
        "profile": state["profile"],
        "preferences": state["preferences"],
    }, indent=2))
    return 0


def cmd_recommend(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    today_d = date.today()
    today = today_d.isoformat()
    state = _load_state(project)
    catalog = _load_skills_catalog(project)
    _apply_artifact_fallback(project, state, catalog, today)

    profile = state["profile"]
    prefs = state["preferences"]
    excluded_cats = set(prefs.get("excluded_categories") or [])
    stack_tags = _stack_tags(profile)
    use_all = bool(args.all) or prefs.get("focus_mode") == "full-catalog"
    signals = _workspace_signals(project)
    suggested = state["suggested"]
    skills_map = state["skills"]

    counts = {"unseen": 0, "backstage": 0, "sampled": 0, "mastered": 0, "dismissed": 0}
    stack_counts = {"unseen": 0, "backstage": 0, "sampled": 0, "mastered": 0, "dismissed": 0}
    pool: list[dict] = []

    for name, meta in catalog.items():
        if name in EXCLUDED_SELF:
            continue
        rec = skills_map.get(name)
        st_label = _skill_state(rec)
        counts[st_label] += 1

        in_stack = bool(set(meta["categories"]) & stack_tags)
        if in_stack:
            stack_counts[st_label] += 1

        if st_label in ("mastered", "dismissed"):
            continue
        if set(meta["categories"]) & excluded_cats:
            continue
        if _is_snoozed(rec, today_d):
            continue
        if not use_all and not in_stack:
            continue

        boost, evidence = _context_boost(name, meta["categories"], signals)
        last_sug = _last_suggested(suggested, name)
        days_sug = _days_since(last_sug, today_d)
        days_exp = _days_since((rec or {}).get("last_explicit"), today_d)
        days_back = _days_since((rec or {}).get("last_backstage"), today_d)
        unused_flags = [
            f for f in meta["hint_flags"]
            if f not in set((rec or {}).get("flags_used") or [])
        ]

        pool.append({
            **meta,
            "state": st_label,
            "in_stack": in_stack,
            "explicit_count": int((rec or {}).get("explicit_count", 0) or 0),
            "backstage_count": int((rec or {}).get("backstage_count", 0) or 0),
            "last_backstage": (rec or {}).get("last_backstage"),
            "last_explicit": (rec or {}).get("last_explicit"),
            "unused_flags": unused_flags,
            "context_boost": boost,
            "workspace_evidence": evidence,
            "days_since_suggested": days_sug,
            "days_since_explicit": days_exp,
            "days_since_backstage": days_back,
        })

    def _cooldown_ok(item: dict) -> bool:
        ds = item["days_since_suggested"]
        return ds is None or ds >= COOLDOWN_DAYS

    unseen_pool = sorted(
        [x for x in pool if x["state"] == "unseen" and _cooldown_ok(x)],
        key=lambda x: (x["tier"], -x["context_boost"], x["name"]),
    )
    backstage_pool = sorted(
        [x for x in pool if x["state"] == "backstage" and _cooldown_ok(x)],
        key=lambda x: (
            x["days_since_backstage"] if x["days_since_backstage"] is not None else 9999,
            x["tier"],
            -x["context_boost"],
            x["name"],
        ),
    )
    sampled_pool = sorted(
        [
            x for x in pool
            if x["state"] == "sampled"
            and _cooldown_ok(x)
            and (x["days_since_explicit"] is None or x["days_since_explicit"] >= COOLDOWN_DAYS)
        ],
        key=lambda x: (
            0 if x["unused_flags"] else 1,
            x["tier"],
            -(x["days_since_explicit"] or 0),
            x["name"],
        ),
    )

    batch = max(1, int(args.batch or prefs.get("batch_size") or 2))
    selected: list[dict] = []
    chosen_names: set[str] = set()

    # Slot 1: Unseen skill
    if unseen_pool:
        first = dict(unseen_pool[0])
        first["slot"] = "unseen"
        selected.append(first)
        chosen_names.add(first["name"])

    # Slot 2: Solidify (backstage -> sampled past cooldown -> 2nd unseen)
    if len(selected) < batch:
        second: dict | None = None
        if backstage_pool:
            second = dict(backstage_pool[0])
            second["slot"] = "backstage"
        elif sampled_pool:
            second = dict(sampled_pool[0])
            second["slot"] = "go_deeper"
        else:
            slot1_cats = set(selected[0]["categories"]) if selected else set()
            rem = [x for x in unseen_pool if x["name"] not in chosen_names]
            diff_cat = [x for x in rem if not (set(x["categories"]) & slot1_cats)]
            pick = diff_cat[0] if diff_cat else (rem[0] if rem else None)
            if pick:
                second = dict(pick)
                second["slot"] = "unseen"
        if second:
            selected.append(second)
            chosen_names.add(second["name"])

    # Fill remaining if batch > 2
    if len(selected) < batch:
        for candidate in unseen_pool + backstage_pool + sampled_pool:
            if len(selected) >= batch:
                break
            if candidate["name"] not in chosen_names:
                c = dict(candidate)
                c["slot"] = "unseen" if c["state"] == "unseen" else ("backstage" if c["state"] == "backstage" else "go_deeper")
                selected.append(c)
                chosen_names.add(c["name"])

    if args.record and selected:
        for item in selected:
            s_rec = suggested.get(item["name"])
            if not isinstance(s_rec, dict):
                s_rec = {"dates": [], "last_slot": item["slot"]}
            dates = list(s_rec.get("dates") or [])
            if today not in dates:
                dates.append(today)
            s_rec["dates"] = dates
            s_rec["last_slot"] = item["slot"]
            suggested[item["name"]] = s_rec
        _save_state(project, state)
    else:
        # Persist any inferred artifact fallback updates cleanly
        _save_state(project, state)

    out = {
        "date": today,
        "scope": "all" if use_all else "stack-matched",
        "profile": profile,
        "stack_counts": stack_counts,
        "catalog_counts": counts,
        "exhausted": len(selected) == 0,
        "remaining_all_unseen": counts["unseen"],
        "recommendations": selected,
    }
    print(json.dumps(out, indent=2))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    today = date.today().isoformat()
    state = _load_state(project)
    catalog = _load_skills_catalog(project)
    _apply_artifact_fallback(project, state, catalog, today)
    _save_state(project, state)

    stack_tags = _stack_tags(state["profile"])
    counts = {"unseen": 0, "backstage": 0, "sampled": 0, "mastered": 0, "dismissed": 0}
    stack_counts = {"unseen": 0, "backstage": 0, "sampled": 0, "mastered": 0, "dismissed": 0}
    backstage_list: list[str] = []
    sampled_list: list[str] = []
    mastered_list: list[str] = []

    for name, meta in catalog.items():
        if name in EXCLUDED_SELF:
            continue
        rec = state["skills"].get(name)
        st = _skill_state(rec)
        counts[st] += 1
        if set(meta["categories"]) & stack_tags:
            stack_counts[st] += 1
        if st == "backstage":
            backstage_list.append(name)
        elif st == "sampled":
            sampled_list.append(name)
        elif st == "mastered":
            mastered_list.append(name)

    print(json.dumps({
        "profile": state["profile"],
        "preferences": state["preferences"],
        "stack_counts": stack_counts,
        "catalog_counts": counts,
        "backstage_skills": backstage_list,
        "sampled_skills": sampled_list,
        "mastered_skills": mastered_list,
    }, indent=2))
    return 0


def _mutate_skill(args: argparse.Namespace, action: str) -> int:
    project = Path(args.project).resolve()
    catalog = _load_skills_catalog(project)
    if args.skill not in catalog:
        print(json.dumps({"error": f"unknown skill: {args.skill}"}), file=sys.stderr)
        return 1
    today_d = date.today()
    today = today_d.isoformat()
    state = _load_state(project)
    rec = _ensure_rec(state["skills"], args.skill, today)
    if action == "mark":
        rec["mastered_manual"] = True
        rec["dismissed"] = False
        rec["snoozed_until"] = None
    elif action == "dismiss":
        rec["dismissed"] = True
    elif action == "snooze":
        days = int(getattr(args, "days", COOLDOWN_DAYS) or COOLDOWN_DAYS)
        rec["snoozed_until"] = (today_d + timedelta(days=days)).isoformat()
    elif action == "reset":
        rec["mastered_manual"] = False
        rec["dismissed"] = False
        rec["snoozed_until"] = None
    state["skills"][args.skill] = rec
    _save_state(project, state)
    print(json.dumps({"skill": args.skill, "action": action, "state": _skill_state(rec), "record": rec}, indent=2))
    return 0


def cmd_exclude_category(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    state = _load_state(project)
    cats = list(state["preferences"].get("excluded_categories") or [])
    if args.category not in cats:
        cats.append(args.category)
    state["preferences"]["excluded_categories"] = cats
    _save_state(project, state)
    print(json.dumps({"excluded_categories": cats}, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Feature Discovery Engine")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--project", default=".")
    p_init.add_argument("--archetype", required=True)
    p_init.add_argument("--discipline", required=True)
    p_init.add_argument("--toolchain", default="")
    p_init.add_argument("--cadence", default="weekly")
    p_init.add_argument("--batch-size", type=int, default=2)

    p_rec = sub.add_parser("recommend")
    p_rec.add_argument("--project", default=".")
    p_rec.add_argument("--all", action="store_true")
    p_rec.add_argument("--batch", type=int, default=0)
    p_rec.add_argument("--record", action="store_true")

    p_st = sub.add_parser("status")
    p_st.add_argument("--project", default=".")

    for act in ("mark", "dismiss", "reset"):
        pa = sub.add_parser(act)
        pa.add_argument("skill")
        pa.add_argument("--project", default=".")

    p_sn = sub.add_parser("snooze")
    p_sn.add_argument("skill")
    p_sn.add_argument("--days", type=int, default=COOLDOWN_DAYS)
    p_sn.add_argument("--project", default=".")

    p_ex = sub.add_parser("exclude-category")
    p_ex.add_argument("category")
    p_ex.add_argument("--project", default=".")

    args = ap.parse_args()
    if args.cmd == "init":
        return cmd_init(args)
    if args.cmd == "recommend":
        return cmd_recommend(args)
    if args.cmd == "status":
        return cmd_status(args)
    if args.cmd in ("mark", "dismiss", "snooze", "reset"):
        return _mutate_skill(args, args.cmd)
    if args.cmd == "exclude-category":
        return cmd_exclude_category(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())
