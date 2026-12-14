#!/usr/bin/env python3
"""
Deterministic Upstream Update Scanner & Customization-Safe Fork Sync Engine.

Supports:
  - init:         seed `.agents/state/upstream-sync.json`
  - status:       offline report of remotes, cached checks, and local customizations
  - setup-remote: configure `upstream` remote safely (refuses self-remote unless --force)
  - check:        non-mutating ls-remote scan + optional gh api commit summary
  - plan:         3-way (or 2-way template) classification of upstream changes
  - audit-diff:   post-merge regression audit (protected files, placeholders, pruned items)
  - snooze:       snooze reminder until today + N days
  - dismiss:      dismiss reminder for current or specified upstream SHA
  - protect:      add a path to preferences.protected_paths
  - record-sync:  update last_sync metadata and clear snooze/dismiss

Stdlib-only, Python 3.9+, explicit UTF-8 I/O, atomic os.replace state writes,
and GIT_* environment scrubbing so parent git hooks cannot redirect queries.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

STATE_REL = Path(".agents/state/upstream-sync.json")
MANIFEST_REL = Path(".agents/archive/skills/manifest.json")

DEFAULT_UPSTREAM_URL = "https://github.com/GangPan94/antigravity-academic-suite.git"
DEFAULT_UPSTREAM_SLUG = "github.com/gangpan94/antigravity-academic-suite"
DEFAULT_REMOTE_NAME = "upstream"
DEFAULT_BRANCH = "main"

ALWAYS_PROTECT_SETUP = {
    "GEMINI.md",
    "MEMORY.md",
    "Bibliography_base.bib",
    "voice-profile.md",
    ".agents/agents/domain-reviewer.md",
    ".agents/rules/knowledge-base-template.md",
    ".agents/rules/beamer-quarto-sync.md",
    ".agents/rules/r-code-conventions.md",
    ".agents/WORKFLOW_QUICK_REF.md",
    "Preambles/header.tex",
    "Quarto/theme-template.scss",
    ".agents/settings.json",
    ".vscode/settings.json",
}

USER_CONTENT_PREFIXES = (
    "Slides/",
    "Quarto/",
    "Figures/",
    "docs/",
    "explorations/",
    "master_supporting_docs/",
    "data/",
    "output/",
    "scripts/R/",
    "R/",
    "man/",
    "vignettes/",
    "inst/",
    "replication_package/",
)

SHARED_INVENTORY_FILES = {
    "README.md",
    "templates/skill-template.md",
}

DEMO_FILES = {
    "Slides/HelloWorld.tex",
    "Quarto/HelloWorld.qmd",
}

ROOT_OF_TRUST_EXACT = {
    ".agents/hooks.json",
    ".agents/settings.json",
    ".agents/settings.local.json",
}
ROOT_OF_TRUST_PREFIXES = (
    ".agents/hooks/",
    ".githooks/",
)

PLACEHOLDER_CHECKS = {
    "GEMINI.md": ["[YOUR PROJECT NAME]", "[YOUR INSTITUTION]"],
    ".agents/agents/domain-reviewer.md": ["AUTO-DETECT-TEMPLATE-MARKER"],
    ".agents/rules/knowledge-base-template.md": ["[YOUR COURSE NAME]"],
}

INVISIBLE_RE = re.compile(
    "[\x00-\x1f\x7f-\x9f"
    "\N{ZERO WIDTH SPACE}-\N{RIGHT-TO-LEFT MARK}"
    "\N{LEFT-TO-RIGHT EMBEDDING}-\N{RIGHT-TO-LEFT OVERRIDE}"
    "\N{WORD JOINER}-\N{INVISIBLE PLUS}"
    "\N{LEFT-TO-RIGHT ISOLATE}-\N{POP DIRECTIONAL ISOLATE}"
    "\N{ZERO WIDTH NO-BREAK SPACE}]"
)

SKILL_PATH_RE = re.compile(r"^\.agents/skills/([^/]+)/")


def clean_text(text: str | None, limit: int = 160) -> str:
    cleaned = " ".join(INVISIBLE_RE.sub("", text or "").split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: max(0, limit - 1)].rstrip() + "…"


def _git_env() -> dict[str, str]:
    env = {
        k: v
        for k, v in os.environ.items()
        if not (k.startswith("GIT_") and k != "GIT_EXEC_PATH")
    }
    env["GIT_TERMINAL_PROMPT"] = "0"
    env.setdefault("LC_ALL", "C")
    return env


def _run_git(
    project: Path,
    args: list[str],
    *,
    timeout: float = 10.0,
    text: bool = True,
) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(project), *args],
        env=_git_env(),
        capture_output=True,
        text=text,
        encoding="utf-8" if text else None,
        errors="replace" if text else None,
        timeout=timeout,
    )


def normalize_repo_slug(url: str | None) -> str:
    if not url:
        return ""
    u = url.strip()
    if u.startswith(("http://", "https://", "ssh://", "git://")):
        parsed = urlparse(u)
        host = (parsed.hostname or "").lower()
        path = parsed.path.strip("/")
    elif ":" in u and not u.startswith("/") and not re.match(r"^[A-Za-z]:[/\\]", u):
        # SCP-style git@github.com:owner/repo.git
        host_part, _, path_part = u.partition(":")
        host = host_part.split("@")[-1].lower()
        path = path_part.strip("/")
    else:
        return ""
    if path.endswith(".git"):
        path = path[:-4]
    if not host or not path:
        return ""
    return f"{host}/{path.lower()}"


def is_canonical_url(url: str | None) -> bool:
    return normalize_repo_slug(url) == DEFAULT_UPSTREAM_SLUG


def _norm_rel(path: str) -> str:
    norm = path.replace("\\", "/").strip()
    while norm.startswith("./"):
        norm = norm[2:]
    return norm.lstrip("/")


def is_root_of_trust(path: str) -> bool:
    norm = _norm_rel(path)
    if norm in ROOT_OF_TRUST_EXACT:
        return True
    return any(norm.startswith(p) for p in ROOT_OF_TRUST_PREFIXES)


def _default_state() -> dict:
    return {
        "version": 1,
        "upstream": {
            "remote": DEFAULT_REMOTE_NAME,
            "url": DEFAULT_UPSTREAM_URL,
            "branch": DEFAULT_BRANCH,
        },
        "preferences": {
            "enabled": True,
            "check_interval_days": 7,
            "cadence": "weekly-session-start",
            "protected_paths": [],
        },
        "last_check": {
            "checked_at": None,
            "status": None,
            "upstream_sha": None,
            "local_head": None,
            "behind_count": None,
            "latest_tag": None,
            "recent_subjects": [],
            "error": None,
        },
        "last_reminded_date": None,
        "snoozed_until": None,
        "dismissed_sha": None,
        "last_sync": {
            "synced_at": None,
            "from_head": None,
            "upstream_sha": None,
            "branch": None,
            "preserved_paths": [],
        },
    }


def _load_state(project: Path) -> dict:
    p = project / STATE_REL
    st = _default_state()
    if not p.is_file():
        return st
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return st
    except Exception:
        return st
    if isinstance(raw.get("upstream"), dict):
        st["upstream"].update(raw["upstream"])
    if isinstance(raw.get("preferences"), dict):
        st["preferences"].update(raw["preferences"])
    if isinstance(raw.get("last_check"), dict):
        st["last_check"].update(raw["last_check"])
    if isinstance(raw.get("last_sync"), dict):
        st["last_sync"].update(raw["last_sync"])
    for k in ("last_reminded_date", "snoozed_until", "dismissed_sha"):
        if k in raw:
            st[k] = raw[k]
    return st


def _save_state(project: Path, state: dict) -> None:
    p = project / STATE_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def _get_remotes(project: Path) -> dict[str, str]:
    try:
        r = _run_git(project, ["remote", "-v"], timeout=5.0)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if r.returncode != 0:
        return {}
    remotes: dict[str, str] = {}
    for line in r.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0] not in remotes:
            remotes[parts[0]] = parts[1]
    return remotes


def _is_git_repo(project: Path) -> bool:
    try:
        r = _run_git(project, ["rev-parse", "--is-inside-work-tree"], timeout=3.0)
        return r.returncode == 0 and r.stdout.strip() == "true"
    except (OSError, subprocess.TimeoutExpired):
        return False


def _git_head(project: Path) -> str | None:
    try:
        r = _run_git(project, ["rev-parse", "HEAD"], timeout=3.0)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def _current_branch(project: Path) -> str | None:
    try:
        r = _run_git(project, ["symbolic-ref", "--short", "HEAD"], timeout=3.0)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def _resolve_upstream_target(
    project: Path, state: dict, *, allow_canonical_force: bool = False
) -> tuple[str, str, str, bool]:
    """Return (remote_name, url, branch, is_canonical_origin_only)."""
    remotes = _get_remotes(project)
    up_cfg = state["upstream"]
    remote_name = up_cfg.get("remote") or DEFAULT_REMOTE_NAME
    branch = up_cfg.get("branch") or DEFAULT_BRANCH
    env_url = os.environ.get("ANTIGRAVITY_UPSTREAM_URL", "").strip()
    if env_url:
        return remote_name, env_url, branch, False

    origin_url = remotes.get("origin", "")
    if remote_name in remotes:
        url = remotes[remote_name]
        return remote_name, url, branch, False

    if origin_url and is_canonical_url(origin_url) and not allow_canonical_force:
        return remote_name, up_cfg.get("url") or DEFAULT_UPSTREAM_URL, branch, True

    return remote_name, up_cfg.get("url") or DEFAULT_UPSTREAM_URL, branch, False


def _load_archived_skills(project: Path) -> set[str]:
    mp = project / MANIFEST_REL
    if not mp.is_file():
        return set()
    try:
        raw = json.loads(mp.read_text(encoding="utf-8"))
    except Exception:
        return set()
    if isinstance(raw, dict):
        archived = raw.get("archived")
        if isinstance(archived, dict):
            return set(archived.keys())
        if isinstance(archived, list):
            names: set[str] = set()
            for item in archived:
                if isinstance(item, str):
                    names.add(item)
                elif isinstance(item, dict) and item.get("name"):
                    names.add(str(item["name"]))
            return names
        skills = raw.get("skills")
        if isinstance(skills, dict):
            return set(skills.keys())
    return set()


def _detect_customizations(project: Path, state: dict) -> dict:
    customized_setup: list[str] = []
    for rel in sorted(ALWAYS_PROTECT_SETUP):
        fp = project / rel
        if not fp.is_file():
            continue
        markers = PLACEHOLDER_CHECKS.get(rel)
        if markers:
            try:
                txt = fp.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if not all(m in txt for m in markers):
                customized_setup.append(rel)
        elif rel == "Bibliography_base.bib":
            try:
                txt = fp.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            entries = re.findall(r"^\s*@\w+\{([^,\s]+)", txt, re.M)
            if any(e not in ("Example2024_book", "Example2025_article") for e in entries):
                customized_setup.append(rel)
        elif rel == "voice-profile.md":
            customized_setup.append(rel)

    deleted_demos = [rel for rel in sorted(DEMO_FILES) if not (project / rel).exists()]
    archived_skills = sorted(_load_archived_skills(project))
    protected_paths = list(state.get("preferences", {}).get("protected_paths") or [])

    return {
        "customized_setup_files": customized_setup,
        "deleted_demos": deleted_demos,
        "archived_skills": archived_skills,
        "user_protected_paths": protected_paths,
    }


def _enrich_via_local_ref(
    project: Path, ref: str, remote_sha: str, head_sha: str
) -> tuple[int | None, list[str], str | None]:
    try:
        r = _run_git(project, ["rev-parse", ref], timeout=3.0)
        if r.returncode != 0 or r.stdout.strip() != remote_sha:
            return None, [], None
        cnt_r = _run_git(project, ["rev-list", "--count", f"{head_sha}..{ref}"], timeout=4.0)
        behind_count = int(cnt_r.stdout.strip()) if cnt_r.returncode == 0 and cnt_r.stdout.strip().isdigit() else None
        log_r = _run_git(project, ["log", "--format=%h %s", "-n", "5", f"{head_sha}..{ref}"], timeout=4.0)
        subjects = [clean_text(ln, 120) for ln in log_r.stdout.splitlines() if ln.strip()] if log_r.returncode == 0 else []
        tag_r = _run_git(project, ["describe", "--tags", "--abbrev=0", ref], timeout=3.0)
        tag = clean_text(tag_r.stdout.strip(), 40) if tag_r.returncode == 0 and tag_r.stdout.strip() else None
        return behind_count, subjects, tag
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None, [], None


def _enrich_via_gh(
    url: str, head_sha: str, remote_sha: str, branch: str, timeout: float
) -> tuple[int | None, list[str], str | None]:
    slug = normalize_repo_slug(url)
    if not slug.startswith("github.com/") or not shutil.which("gh"):
        return None, [], None
    owner_repo = slug[len("github.com/"):]
    behind_count = None
    subjects: list[str] = []
    latest_tag = None
    try:
        cmp_r = subprocess.run(
            ["gh", "api", f"repos/{owner_repo}/compare/{head_sha}...{remote_sha}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        if cmp_r.returncode == 0 and cmp_r.stdout.strip():
            payload = json.loads(cmp_r.stdout)
            if isinstance(payload, dict):
                ac = payload.get("ahead_by")
                if isinstance(ac, int):
                    behind_count = ac
                commits = payload.get("commits") or []
                for c in commits[-5:][::-1]:
                    if isinstance(c, dict):
                        sha7 = clean_text(str(c.get("sha") or "")[:7], 7)
                        msg = str(((c.get("commit") or {}).get("message")) or "").splitlines()[0] if ((c.get("commit") or {}).get("message")) else ""
                        if msg:
                            subjects.append(clean_text(f"{sha7} {msg}", 120))
    except Exception:
        pass

    try:
        rel_r = subprocess.run(
            ["gh", "api", f"repos/{owner_repo}/releases/latest"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        if rel_r.returncode == 0 and rel_r.stdout.strip():
            rel_obj = json.loads(rel_r.stdout)
            if isinstance(rel_obj, dict) and rel_obj.get("tag_name"):
                latest_tag = clean_text(str(rel_obj["tag_name"]), 40)
    except Exception:
        pass

    return behind_count, subjects, latest_tag


def cmd_init(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    state = _load_state(project)
    if args.url:
        state["upstream"]["url"] = args.url
    if args.branch:
        state["upstream"]["branch"] = args.branch
    if args.interval_days is not None:
        state["preferences"]["check_interval_days"] = max(1, int(args.interval_days))
    if args.cadence:
        state["preferences"]["cadence"] = args.cadence
    state["preferences"]["enabled"] = not bool(args.disabled)
    _save_state(project, state)
    print(json.dumps({"status": "initialized", "state_file": str(STATE_REL), "state": state}, indent=2))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    state = _load_state(project)
    remotes = _get_remotes(project)
    remote_name, url, branch, is_canon = _resolve_upstream_target(project, state)
    custom = _detect_customizations(project, state)
    out = {
        "is_git_repo": _is_git_repo(project),
        "head": _git_head(project),
        "branch": _current_branch(project),
        "is_canonical_template_origin": is_canon,
        "remotes": remotes,
        "effective_upstream": {
            "remote": remote_name,
            "url": url,
            "branch": branch,
            "remote_configured": remote_name in remotes,
        },
        "preferences": state["preferences"],
        "last_check": state["last_check"],
        "last_reminded_date": state.get("last_reminded_date"),
        "snoozed_until": state.get("snoozed_until"),
        "dismissed_sha": state.get("dismissed_sha"),
        "last_sync": state.get("last_sync"),
        "detected_customizations": custom,
    }
    print(json.dumps(out, indent=2))
    return 0


def cmd_setup_remote(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    if not _is_git_repo(project):
        print(json.dumps({"error": "Not a git repository"}), file=sys.stderr)
        return 1
    state = _load_state(project)
    remote = args.remote or state["upstream"].get("remote") or DEFAULT_REMOTE_NAME
    url = args.url or state["upstream"].get("url") or DEFAULT_UPSTREAM_URL
    branch = args.branch or state["upstream"].get("branch") or DEFAULT_BRANCH
    remotes = _get_remotes(project)
    origin_url = remotes.get("origin", "")

    if is_canonical_url(origin_url) and is_canonical_url(url) and not args.force:
        out = {
            "status": "skipped_canonical_origin",
            "reason": "origin already points to GangPan94/antigravity-academic-suite; pass --force to add upstream anyway.",
            "remotes": remotes,
        }
        print(json.dumps(out, indent=2))
        return 0

    existing = remotes.get(remote)
    action = "unchanged"
    if existing != url:
        action = "set-url" if existing else "add"
        if not args.dry_run:
            subcmd = ["remote", "set-url", remote, url] if existing else ["remote", "add", remote, url]
            r = _run_git(project, subcmd, timeout=5.0)
            if r.returncode != 0:
                print(json.dumps({"error": r.stderr.strip() or f"git remote {action} failed"}), file=sys.stderr)
                return 1

    if not args.dry_run:
        state["upstream"]["remote"] = remote
        state["upstream"]["url"] = url
        state["upstream"]["branch"] = branch
        _save_state(project, state)

    print(
        json.dumps(
            {
                "status": "dry_run" if args.dry_run else "configured",
                "action": action,
                "remote": remote,
                "url": url,
                "branch": branch,
            },
            indent=2,
        )
    )
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    if not _is_git_repo(project):
        print(json.dumps({"status": "error", "error": "Not a git repository"}), file=sys.stderr)
        return 1

    state = _load_state(project)
    remote_name, url, branch, is_canon = _resolve_upstream_target(
        project, state, allow_canonical_force=bool(args.force)
    )
    head_sha = _git_head(project)
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    if is_canon and not args.force:
        result = {
            "checked_at": now_iso,
            "status": "upstream-origin",
            "upstream_sha": head_sha,
            "local_head": head_sha,
            "behind_count": 0,
            "latest_tag": None,
            "recent_subjects": [],
            "error": None,
        }
        state["last_check"] = result
        _save_state(project, state)
        print(json.dumps({**result, "url": url, "branch": branch, "note": "Canonical upstream repository; pass --force to scan anyway."}, indent=2))
        return 0

    try:
        r = _run_git(project, ["ls-remote", url, f"refs/heads/{branch}"], timeout=float(args.timeout))
    except subprocess.TimeoutExpired:
        err = f"Timed out checking {url} ({args.timeout}s)"
        state["last_check"].update({"checked_at": now_iso, "status": "error", "local_head": head_sha, "error": err})
        _save_state(project, state)
        print(json.dumps({"status": "error", "error": err}, indent=2))
        return 1
    except OSError as exc:
        err = f"git ls-remote failed: {exc}"
        state["last_check"].update({"checked_at": now_iso, "status": "error", "local_head": head_sha, "error": err})
        _save_state(project, state)
        print(json.dumps({"status": "error", "error": err}, indent=2))
        return 1

    if r.returncode != 0 or not r.stdout.strip():
        err = clean_text(r.stderr.strip() or f"No ref refs/heads/{branch} at {url}", 200)
        state["last_check"].update({"checked_at": now_iso, "status": "error", "local_head": head_sha, "error": err})
        _save_state(project, state)
        print(json.dumps({"status": "error", "error": err}, indent=2))
        return 1

    remote_sha = r.stdout.strip().splitlines()[0].split()[0]
    anc = _run_git(project, ["merge-base", "--is-ancestor", remote_sha, "HEAD"], timeout=3.0)
    last_synced_sha = (state.get("last_sync") or {}).get("upstream_sha")

    if anc.returncode == 0 or remote_sha == head_sha or (last_synced_sha and last_synced_sha == remote_sha):
        status = "up_to_date"
        behind_count = 0
        subjects: list[str] = []
        latest_tag = None
    else:
        status = "behind"
        ref = f"{remote_name}/{branch}"
        behind_count, subjects, latest_tag = _enrich_via_local_ref(project, ref, remote_sha, head_sha or "")
        if behind_count is None and head_sha:
            gh_cnt, gh_subj, gh_tag = _enrich_via_gh(url, head_sha, remote_sha, branch, float(args.timeout))
            behind_count = gh_cnt
            subjects = gh_subj
            latest_tag = gh_tag

    last_check = {
        "checked_at": now_iso,
        "status": status,
        "upstream_sha": remote_sha,
        "local_head": head_sha,
        "behind_count": behind_count,
        "latest_tag": latest_tag,
        "recent_subjects": subjects,
        "error": None,
    }
    state["last_check"] = last_check
    _save_state(project, state)

    print(
        json.dumps(
            {
                **last_check,
                "remote": remote_name,
                "url": clean_text(url, 200),
                "branch": branch,
                "snoozed_until": state.get("snoozed_until"),
                "dismissed_sha": state.get("dismissed_sha"),
                "untrusted_remote_metadata": True,
            },
            indent=2,
        )
    )
    return 0


def _bucket_for(path: str) -> str:
    if path.startswith(".agents/skills/"):
        return "skills"
    if path.startswith(".agents/agents/"):
        return "agents"
    if path.startswith(".agents/rules/"):
        return "rules"
    if path.startswith(".agents/hooks/") or path in (".agents/hooks.json", ".githooks/pre-commit"):
        return "hooks"
    if path.startswith(".agents/references/"):
        return "references"
    if path.startswith("scripts/"):
        return "scripts"
    if path.startswith("templates/"):
        return "templates"
    if path.startswith("docs/"):
        return "docs"
    return "other"


def _skill_of(path: str) -> str | None:
    m = SKILL_PATH_RE.match(path)
    return m.group(1) if m else None


def _diff_names(project: Path, a: str, b: str) -> list[tuple[str, str]]:
    r = _run_git(project, ["diff", "--name-status", "-z", a, b], timeout=15.0, text=False)
    if r.returncode != 0:
        return []
    tokens = [t.decode("utf-8", "surrogateescape") for t in r.stdout.split(b"\0") if t]
    out: list[tuple[str, str]] = []
    i = 0
    while i < len(tokens):
        status = tokens[i]
        i += 1
        if status.startswith(("R", "C")) and i + 1 < len(tokens):
            _old_path, new_path = tokens[i], tokens[i + 1]
            i += 2
            out.append((status[0], new_path))
        elif i < len(tokens):
            out.append((status[0], tokens[i]))
            i += 1
    return out


def cmd_plan(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    if not _is_git_repo(project):
        print(json.dumps({"error": "Not a git repository"}), file=sys.stderr)
        return 1

    state = _load_state(project)
    remote_name, url, branch, _ = _resolve_upstream_target(project, state, allow_canonical_force=True)
    ref = args.ref or f"{remote_name}/{branch}"

    if args.fetch:
        remotes = _get_remotes(project)
        target_fetch = remote_name if remote_name in remotes else url
        try:
            fr = _run_git(project, ["fetch", target_fetch, f"refs/heads/{branch}:refs/remotes/{remote_name}/{branch}"], timeout=25.0)
        except subprocess.TimeoutExpired:
            print(json.dumps({"error": f"git fetch timed out for {target_fetch}"}), file=sys.stderr)
            return 1
        if fr.returncode != 0:
            print(json.dumps({"error": fr.stderr.strip() or f"git fetch {target_fetch} failed"}), file=sys.stderr)
            return 1
        ref = f"{remote_name}/{branch}"

    ref_r = _run_git(project, ["rev-parse", ref], timeout=5.0)
    if ref_r.returncode != 0:
        print(json.dumps({"error": f"Target ref '{ref}' not found. Run with --fetch or setup-remote first."}), file=sys.stderr)
        return 1
    upstream_sha = ref_r.stdout.strip()
    head_sha = _git_head(project) or ""

    mb_r = _run_git(project, ["merge-base", "HEAD", ref], timeout=5.0)
    unrelated_histories = mb_r.returncode != 0
    merge_base = mb_r.stdout.strip() if not unrelated_histories else None

    if unrelated_histories:
        upstream_changes = _diff_names(project, "HEAD", ref)
        local_changed_paths: set[str] = set()
        local_deleted_paths: set[str] = set()
    else:
        upstream_changes = _diff_names(project, merge_base, ref)
        local_changes = _diff_names(project, merge_base, "HEAD")
        local_changed_paths = {p for _, p in local_changes}
        local_deleted_paths = {p for st, p in local_changes if st == "D"}

    custom = _detect_customizations(project, state)
    archived_skills = set(custom["archived_skills"])
    user_protected = set(state.get("preferences", {}).get("protected_paths") or [])
    customized_setup_set = set(custom["customized_setup_files"])

    # Local skills currently absent on disk (even if deleted prior to merge-base or in template)
    active_skills_dir = project / ".agents" / "skills"
    existing_skills = {p.name for p in active_skills_dir.iterdir() if p.is_dir()} if active_skills_dir.is_dir() else set()

    protect_customized: list[dict] = []
    skip_pruned: list[dict] = []
    review_shared: list[dict] = []
    safe_update: list[dict] = []

    for change_type, path in sorted(upstream_changes, key=lambda x: x[1]):
        skill_name = _skill_of(path)
        reasons: list[str] = []
        rot = is_root_of_trust(path)

        # Check pruned / archived items first
        if path in DEMO_FILES and not (project / path).exists():
            skip_pruned.append({
                "path": path,
                "change": change_type,
                "reason": "Demo file was deleted locally",
                "recommended_action": "keep-removed",
                "is_root_of_trust": rot,
            })
            continue
        if skill_name and skill_name in archived_skills:
            skip_pruned.append({
                "path": path,
                "change": change_type,
                "reason": f"Skill '{skill_name}' is archived via /manage-skills (manifest.json)",
                "recommended_action": "keep-archived",
                "is_root_of_trust": rot,
            })
            continue
        if skill_name and skill_name not in existing_skills and any(
            dp.startswith(f".agents/skills/{skill_name}/") for dp in local_deleted_paths
        ):
            skip_pruned.append({
                "path": path,
                "change": change_type,
                "reason": f"Skill '{skill_name}' was deleted locally in your fork",
                "recommended_action": "keep-removed",
                "is_root_of_trust": rot,
            })
            continue

        # Check shared inventory files
        if path in SHARED_INVENTORY_FILES:
            if path in local_changed_paths or archived_skills:
                review_shared.append({
                    "path": path,
                    "change": change_type,
                    "reason": "Shared inventory/surface file; re-sync with /manage-skills --sync-only after merge if needed",
                    "recommended_action": "selective-merge",
                    "is_root_of_trust": rot,
                })
                continue

        # Check protected / customized files
        if path in user_protected:
            reasons.append("In preferences.protected_paths")
        if path in ALWAYS_PROTECT_SETUP:
            if path in customized_setup_set or path in local_changed_paths or unrelated_histories:
                reasons.append("Project-customized setup/configuration file")
        if any(path.startswith(pref) for pref in USER_CONTENT_PREFIXES):
            if path in local_changed_paths or (project / path).exists():
                reasons.append("User content/research directory")
        if path in local_changed_paths:
            reasons.append("Modified in both your fork and upstream (3-way overlap)")

        if reasons:
            rec = "selective-merge" if path in {".agents/hooks.json", ".agents/settings.json"} and path in local_changed_paths else "keep-ours"
            protect_customized.append({
                "path": path,
                "change": change_type,
                "reason": "; ".join(dict.fromkeys(reasons)),
                "recommended_action": rec,
                "is_root_of_trust": rot,
            })
        else:
            safe_update.append({
                "path": path,
                "change": change_type,
                "bucket": _bucket_for(path),
                "is_root_of_trust": rot,
            })

    # Local-only files in fork (will naturally survive merge untouched)
    upstream_ls = _run_git(project, ["ls-tree", "-r", "--name-only", "-z", ref], timeout=10.0, text=False)
    upstream_tree = (
        {t.decode("utf-8", "surrogateescape") for t in upstream_ls.stdout.split(b"\0") if t}
        if upstream_ls.returncode == 0
        else set()
    )
    local_ls = _run_git(project, ["ls-files", "-z"], timeout=10.0, text=False)
    local_tree = (
        {t.decode("utf-8", "surrogateescape") for t in local_ls.stdout.split(b"\0") if t}
        if local_ls.returncode == 0
        else set()
    )
    local_only = sorted(local_tree - upstream_tree)
    local_only_skills = sorted({s for p in local_only for s in [_skill_of(p)] if s})

    bucket_counts: dict[str, int] = {}
    for item in safe_update:
        b = item["bucket"]
        bucket_counts[b] = bucket_counts.get(b, 0) + 1

    behind_count, subjects, latest_tag = _enrich_via_local_ref(project, ref, upstream_sha, head_sha)

    out = {
        "ref": ref,
        "local_head": head_sha,
        "upstream_sha": upstream_sha,
        "merge_base": merge_base,
        "unrelated_histories": unrelated_histories,
        "behind_count": behind_count,
        "latest_tag": latest_tag,
        "recent_subjects": subjects,
        "summary": {
            "total_upstream_changes": len(upstream_changes),
            "protect_customized": len(protect_customized),
            "skip_pruned": len(skip_pruned),
            "review_shared": len(review_shared),
            "safe_update": len(safe_update),
            "safe_update_by_bucket": bucket_counts,
            "local_only_preserved_count": len(local_only),
            "local_only_skills": local_only_skills,
        },
        "protect_customized": protect_customized,
        "skip_pruned": skip_pruned,
        "review_shared": review_shared,
        "safe_update": safe_update,
        "local_only_preserved_sample": local_only[:30],
    }
    print(json.dumps(out, indent=2))
    return 0


def _git_show_bytes(project: Path, rev: str, path: str) -> bytes | None:
    r = _run_git(project, ["show", f"{rev}:{path}"], timeout=5.0, text=False)
    return r.stdout if r.returncode == 0 else None


def cmd_audit_diff(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    if not _is_git_repo(project):
        print(json.dumps({"error": "Not a git repository"}), file=sys.stderr)
        return 2
    base = args.base
    protected = [p.strip() for p in (args.protected or "").split(",") if p.strip()]
    failures: list[dict] = []

    # 1. Protected paths match base:<path> byte-for-byte
    for rel in protected:
        base_bytes = _git_show_bytes(project, base, rel)
        cur_path = project / rel
        if base_bytes is None:
            continue
        if not cur_path.is_file():
            failures.append({
                "check": "protected-path-deleted",
                "path": rel,
                "detail": f"Protected file existed at {base} but is missing in working tree.",
            })
            continue
        cur_bytes = cur_path.read_bytes()
        if cur_bytes != base_bytes:
            failures.append({
                "check": "protected-path-modified",
                "path": rel,
                "detail": f"Protected file differs from {base}:{rel} (customization may have been overwritten).",
            })

    # 2. Template placeholder resurrection
    for rel, markers in PLACEHOLDER_CHECKS.items():
        base_bytes = _git_show_bytes(project, base, rel)
        cur_path = project / rel
        if base_bytes is None or not cur_path.is_file():
            continue
        base_txt = base_bytes.decode("utf-8", "replace")
        cur_txt = cur_path.read_text(encoding="utf-8", errors="replace")
        for m in markers:
            if m not in base_txt and m in cur_txt:
                failures.append({
                    "check": "placeholder-resurrected",
                    "path": rel,
                    "detail": f"Template placeholder '{m}' was absent at {base} but reappeared.",
                })

    # 3. Deleted HelloWorld demo resurrection
    for rel in sorted(DEMO_FILES):
        base_bytes = _git_show_bytes(project, base, rel)
        if base_bytes is None and (project / rel).exists():
            failures.append({
                "check": "deleted-demo-resurrected",
                "path": rel,
                "detail": f"Demo file '{rel}' was absent at {base} but reappeared.",
            })

    # 4. Archived skill resurrection
    for skill in sorted(_load_archived_skills(project)):
        sdir = project / ".agents" / "skills" / skill
        if sdir.exists():
            failures.append({
                "check": "archived-skill-resurrected",
                "path": f".agents/skills/{skill}/",
                "detail": f"Archived skill '{skill}' (in manifest.json) reappeared under .agents/skills/.",
            })

    ok = len(failures) == 0
    print(
        json.dumps(
            {
                "ok": ok,
                "base": base,
                "protected_checked": len(protected),
                "failures": failures,
            },
            indent=2,
        )
    )
    return 0 if ok else 1


def cmd_snooze(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    state = _load_state(project)
    days = max(1, int(args.days))
    until = (date.today() + timedelta(days=days)).isoformat()
    state["snoozed_until"] = until
    _save_state(project, state)
    print(json.dumps({"status": "snoozed", "snoozed_until": until, "days": days}, indent=2))
    return 0


def cmd_dismiss(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    state = _load_state(project)
    sha = args.sha or (state.get("last_check") or {}).get("upstream_sha")
    if not sha:
        print(json.dumps({"error": "No upstream SHA provided or cached; run check first or pass --sha."}), file=sys.stderr)
        return 1
    state["dismissed_sha"] = sha
    _save_state(project, state)
    print(json.dumps({"status": "dismissed", "dismissed_sha": sha}, indent=2))
    return 0


def cmd_protect(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    state = _load_state(project)
    p = _norm_rel(args.path)
    plist = list(state["preferences"].get("protected_paths") or [])
    if p not in plist:
        plist.append(p)
    state["preferences"]["protected_paths"] = plist
    _save_state(project, state)
    print(json.dumps({"status": "protected", "path": p, "protected_paths": plist}, indent=2))
    return 0


def cmd_record_sync(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    state = _load_state(project)
    preserved = [p.strip() for p in (args.preserved or "").split(",") if p.strip()]
    now_iso = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    state["last_sync"] = {
        "synced_at": now_iso,
        "from_head": args.from_head,
        "upstream_sha": args.upstream_sha,
        "branch": args.branch,
        "preserved_paths": preserved,
    }
    state["snoozed_until"] = None
    state["dismissed_sha"] = None
    state["last_check"].update({
        "checked_at": now_iso,
        "status": "up_to_date",
        "upstream_sha": args.upstream_sha,
        "behind_count": 0,
        "error": None,
    })
    _save_state(project, state)
    print(json.dumps({"status": "recorded", "last_sync": state["last_sync"]}, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Upstream Update Scanner & Fork Sync Engine")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init")
    p_init.add_argument("--project", default=".")
    p_init.add_argument("--url", default=None)
    p_init.add_argument("--branch", default=None)
    p_init.add_argument("--interval-days", type=int, default=None)
    p_init.add_argument("--cadence", default=None)
    p_init.add_argument("--disabled", action="store_true")

    p_st = sub.add_parser("status")
    p_st.add_argument("--project", default=".")

    p_sr = sub.add_parser("setup-remote")
    p_sr.add_argument("--project", default=".")
    p_sr.add_argument("--url", default=None)
    p_sr.add_argument("--remote", default=None)
    p_sr.add_argument("--branch", default=None)
    p_sr.add_argument("--dry-run", action="store_true")
    p_sr.add_argument("--force", action="store_true")

    p_ck = sub.add_parser("check")
    p_ck.add_argument("--project", default=".")
    p_ck.add_argument("--force", action="store_true")
    p_ck.add_argument("--timeout", type=float, default=4.0)

    p_pl = sub.add_parser("plan")
    p_pl.add_argument("--project", default=".")
    p_pl.add_argument("--fetch", action="store_true")
    p_pl.add_argument("--ref", default=None)

    p_au = sub.add_parser("audit-diff")
    p_au.add_argument("--project", default=".")
    p_au.add_argument("--base", required=True)
    p_au.add_argument("--protected", default="")

    p_sn = sub.add_parser("snooze")
    p_sn.add_argument("--project", default=".")
    p_sn.add_argument("--days", type=int, default=14)

    p_dm = sub.add_parser("dismiss")
    p_dm.add_argument("--project", default=".")
    p_dm.add_argument("--sha", default=None)

    p_pr = sub.add_parser("protect")
    p_pr.add_argument("path")
    p_pr.add_argument("--project", default=".")

    p_rs = sub.add_parser("record-sync")
    p_rs.add_argument("--project", default=".")
    p_rs.add_argument("--from-head", required=True)
    p_rs.add_argument("--upstream-sha", required=True)
    p_rs.add_argument("--branch", default=DEFAULT_BRANCH)
    p_rs.add_argument("--preserved", default="")

    return ap


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args()
    dispatch = {
        "init": cmd_init,
        "status": cmd_status,
        "setup-remote": cmd_setup_remote,
        "check": cmd_check,
        "plan": cmd_plan,
        "audit-diff": cmd_audit_diff,
        "snooze": cmd_snooze,
        "dismiss": cmd_dismiss,
        "protect": cmd_protect,
        "record-sync": cmd_record_sync,
    }
    return dispatch[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
