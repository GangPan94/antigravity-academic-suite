#!/usr/bin/env python3
"""Verify every relative markdown link and anchor in the repo resolves.

Catches: links to files that don't exist, anchors that don't match a heading,
and references to skills/agents/rules that were renamed or removed.
Code spans and fenced blocks are stripped first (docs show example syntax).
"""
import re, os, sys, glob, subprocess, unicodedata
from urllib.parse import unquote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NFC = lambda s: unicodedata.normalize("NFC", s)
try:
    sys.stdout.reconfigure(errors="replace")
except (AttributeError, ValueError):
    pass

def tracked(*opts):
    try:
        r = subprocess.run(["git", "-C", ROOT, "ls-files", "-z", *opts], capture_output=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if r.returncode != 0:
        return None
    return {f for f in r.stdout.decode("utf-8", "surrogateescape").split("\0") if f} or None

TRACKED = tracked()
TRACKED_NFC = {NFC(f) for f in TRACKED or ()}
TRACKED_DIRS = {"."}
for t in TRACKED or ():
    parts = t.split("/")
    TRACKED_DIRS.update("/".join(parts[:i]) for i in range(1, len(parts)))
FOLDED = {p.lower(): p for p in (TRACKED or set()) | TRACKED_DIRS}
FOLDED_NFC = {NFC(p).lower(): p for p in (TRACKED or set()) | TRACKED_DIRS}

def relp(p):
    return os.path.relpath(p, ROOT).replace(os.sep, "/")

def resolves(full):
    if TRACKED is None:
        return os.path.exists(full)
    try:
        r = relp(full)
    except ValueError:
        return False
    return r in TRACKED or r in TRACKED_DIRS

def unresolved(full):
    if TRACKED is not None:
        try:
            r = relp(full)
        except ValueError:
            return "missing file"
        if r == ".." or r.startswith("../"):
            return "outside the repository"
        if r.lower() in FOLDED:
            return f"letter case differs from the tracked {FOLDED[r.lower()]}"
        if NFC(r).lower() in FOLDED_NFC:
            return f"Unicode form or letter case differs from the tracked {FOLDED_NFC[NFC(r).lower()]}"
        if os.path.exists(full):
            return "not tracked by git (git add it; a clone and GitHub do not have it)"
    return "missing file"

SCAN = []
for pat in ["*.md", ".agents/**/*.md", "templates/**/*.md", ".github/**/*.md", "guide/*.qmd"]:
    SCAN += glob.glob(os.path.join(glob.escape(ROOT), pat), recursive=True)
if not SCAN:
    print(f"check-links: no markdown found under {ROOT} — nothing was checked", file=sys.stderr)
    sys.exit(2)
UNTRACKED_NFC = {NFC(f) for f in (tracked("--others", "--exclude-standard") or set())} if TRACKED is not None else set()
SCAN_ACTIVE = {f for f in SCAN if not relp(f).startswith(".agents/archive/")}
UNSCANNED = sorted(NFC(relp(f)) for f in SCAN_ACTIVE if NFC(relp(f)) in UNTRACKED_NFC)
SCAN = sorted(f for f in SCAN_ACTIVE if TRACKED is None or NFC(relp(f)) in TRACKED_NFC)

def strip_code(t):
    t = re.sub(r'```.*?```', lambda m: "\n"*m.group(0).count("\n"), t, flags=re.S)
    t = re.sub(r'```.*?```', lambda m: '\n' * m.group(0).count('\n'), t, flags=re.S)
    t = re.sub(r'(`{1,2})([^`\n]+?)\1', lambda m: ' ' * len(m.group(0)), t)
    return t

def slug(h):
    """GitHub's heading-anchor algorithm."""
    s = h.strip().lower()
    s = re.sub(r'[`*\[\]()]', '', s)
    s = re.sub(r'[^\w\s-]', '', s)
    return s.replace(' ', '-').strip('-')

anchors = {}
def anchors_for(path):
    if path in anchors: return anchors[path]
    a = set()
    try: t = open(path, encoding="utf-8-sig", errors="ignore").read()
    except Exception: anchors[path] = a; return a
    for m in re.finditer(r'^#{1,6}\s+(.*?)\s*$', t, re.M):
        head = m.group(1)
        explicit = re.search(r'\{#([\w:-]+)\}', head)
        if explicit: a.add(explicit.group(1))
        a.add(slug(re.sub(r'\{#[\w:-]+\}', '', head)))
    anchors[path] = a
    return a

LINK = re.compile(r'\[[^\]]*\]\((?:<([^<>\n]*)>|([^)\s<][^)\s]*))(?:\s+(?:"[^"]*"|\'[^\']*\'))?\s*\)')
bad = []
for f in SCAN:
    text = strip_code(open(f, encoding="utf-8-sig", errors="ignore").read())
    base = os.path.dirname(f)
    for i, line in enumerate(text.split("\n"), 1):
        for m in LINK.finditer(line):
            target = m.group(1) if m.group(1) is not None else m.group(2)
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            path, _, anc = target.partition("#")
            path, anc = unquote(path), unquote(anc)
            if not path:
                if anc and f.endswith((".md", ".qmd")) and anc not in anchors_for(f):
                    bad.append((f, i, target, "same-document anchor not found"))
                continue
            full = os.path.normpath(os.path.join(base, path))
            if not resolves(full):
                bad.append((f, i, target, unresolved(full)))
            elif anc and full.endswith((".md", ".qmd")):
                if anc not in anchors_for(full):
                    bad.append((f, i, target, "anchor not found"))

def note_unscanned():
    if UNSCANNED:
        more = f", and {len(UNSCANNED) - 5} more" if len(UNSCANNED) > 5 else ""
        print(f"check-links: {len(UNSCANNED)} untracked markdown file(s) not scanned "
              f"(git add to check them): {', '.join(UNSCANNED[:5])}{more}")

if bad:
    print(f"check-links: {len(bad)} broken reference(s)\n")
    for f, i, t, why in bad:
        print(f"  {relp(f)}:{i}  ->  {t}   [{why}]")
    note_unscanned()
    sys.exit(1)
print(f"check-links: all relative links and anchors resolve ({len(SCAN)} files scanned)")
note_unscanned()
sys.exit(0)
