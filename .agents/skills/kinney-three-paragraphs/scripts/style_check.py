#!/usr/bin/env python3
"""Style check for a Kinney three-paragraph proposal.

Counts words and flags the habits the skill's voice, tense, and layout rules
rule out: paragraph labels ("What." / "**Why:**"), first-person pronouns,
future tense ("will"), finding verbs in a proposal ("we find", "results show"),
and a sentence opener repeated three or more times ("This study ...").
It also cross-checks author-year citations in the paragraphs against the
"References" list: every citation needs an entry and every entry a citation.
(It does not check that references exist - run verify_refs.py for that.)

Input: a file path, or text on stdin. Markdown is fine. A "#" heading is
treated as the title. The text is split on "---" rules and the first section
with at least three paragraphs is checked, so the full draft-mode output (with
its Kinney check) can be checked as is. With no "#" heading, four blocks are
read as title + three paragraphs. The reference list, under a "References"
heading, is excluded from the word count.

Exit status is 0 when nothing is flagged and 1 otherwise. Flags are prompts
to look, not verdicts: print context is included so false positives (e.g.,
"PCAOB Part I findings") can be judged and ignored.

Examples:
  python3 style_check.py draft.md
  pbpaste | python3 style_check.py
  python3 style_check.py paper_summary.md --completed   # allow finding verbs
"""

import argparse
import re
import sys
import unicodedata
from collections import Counter

FIRST_PERSON = {"i", "me", "my", "mine", "myself", "we", "us", "our", "ours", "ourselves"}
FUTURE = {"will", "shall", "won't"}
FINDING = {
    "find", "finds", "found", "show", "shows", "showed", "shown",
    "document", "documents", "documented", "reveal", "reveals", "revealed",
    "demonstrate", "demonstrates", "demonstrated", "observe", "observes", "observed",
}
LABEL_RE = re.compile(
    r"^\s*(?:#+\s*)?(?:\*\*|__|\*|_)?\s*(what|why|how)\s*(?:\*\*|__|\*|_)?\s*([.:—–-]|$)",
    re.IGNORECASE,
)
WORD_RE = re.compile(r"[A-Za-z][A-Za-z'’]*")
REF_HEAD_RE = re.compile(
    r"^(?:#+\s*|\*\*)?\s*(references|bibliography|works cited|literature cited)\s*:?\s*(?:\*\*)?\s*:?\s*$",
    re.IGNORECASE,
)


def strip_md(text):
    return re.sub(r"[*_`]", "", text)


def parse_section(lines):
    """Return (title, paragraphs, label_line_paras, reference_entries) for one section."""
    title, blocks, cur, refs, in_refs = None, [], [], [], False
    for line in lines + [""]:
        s = line.strip()
        if REF_HEAD_RE.match(s):
            in_refs = True
            continue
        if in_refs:
            if s.startswith("#"):
                in_refs = False
            elif re.match(r"^\*?word count", s, re.IGNORECASE):
                continue
            elif s:
                s = re.sub(r"^(?:>\s*|[-*]\s+|\d+[.)]\s+)", "", s)
                if refs and (line[:1].isspace() or s[:1].islower()):
                    refs[-1] += " " + s  # wrapped continuation line
                else:
                    refs.append(s)
                continue
            else:
                continue
        if s.startswith("#"):
            if title is None:
                title = s.lstrip("#").strip()
            continue
        if re.match(r"^\*?word count", s, re.IGNORECASE):
            continue
        if s:
            cur.append(s)
        elif cur:
            blocks.append(cur)
            cur = []
    if title is None and len(blocks) == 4:
        title, blocks = " ".join(blocks[0]), blocks[1:]
    # A label may sit on its own line ("**What**") above the paragraph text.
    label_only = [i + 1 for i, b in enumerate(blocks)
                  if len(b) > 1 and LABEL_RE.match(b[0]) and len(b[0].split()) <= 2]
    paras = [" ".join(b[1:] if (i + 1) in label_only else b) for i, b in enumerate(blocks)]
    return title, paras, label_only, refs


def split_blocks(raw):
    """Return (title, paragraphs, label_line_paras, reference_entries) for the proposal.

    Sections are split on '---' rules; the first section with at least three
    paragraphs is the proposal (so a preamble or a trailing Kinney check is skipped).
    """
    sections, cur = [], []
    for line in raw.splitlines():
        if line.strip() == "---":
            sections.append(cur)
            cur = []
        else:
            cur.append(line)
    sections.append(cur)
    parsed = [parse_section(s) for s in sections
              if not any(re.match(r"^#+\s*kinney check", l.strip(), re.IGNORECASE) for l in s)]
    if not parsed:
        return None, [], [], []
    chosen = next((sec for sec in parsed if len(sec[1]) >= 3), None)
    chosen = chosen or max(parsed, key=lambda sec: len(sec[1]))
    if not chosen[3]:  # reference list placed in a later section
        later = next((sec[3] for sec in parsed if sec[3]), [])
        chosen = chosen[:3] + (later,)
    return chosen


def citations(text):
    """(lead name, year, as written) for author-year citations in the text."""
    out = []
    for inner in re.findall(r"\(([^()]*)\)", text):
        for part in inner.split(";"):
            m = re.search(r"^(.*?)\b((?:19|20)\d{2})[a-z]?\b", part.strip())
            if m:
                names = re.sub(r"^(?:e\.g\.|see|cf\.)[,\s]*", "", m.group(1).strip(" ,"), flags=re.I)
                lead = re.match(r"([A-Z][\w'’&.-]*)", names)
                if lead and not re.search(r"\d", names):
                    out.append((lead.group(1), m.group(2), part.strip()))
    narrative = re.finditer(
        r"([A-Z][\w'’-]+(?:(?:,\s*|\s+and\s+|,\s*and\s+)[A-Z][\w'’-]+)*(?:\s+et\s+al\.)?)"
        r"\s+\(((?:19|20)\d{2})[a-z]?\)", text)
    for m in narrative:
        out.append((m.group(1).split()[0].strip(","), m.group(2), m.group(0)))
    return out


def ref_key(entry):
    """(author segment, year) of a reference entry: the text before its first year."""
    m = re.search(r"\b((?:19|20)\d{2})[a-z]?\b", entry)
    return (norm_ascii(entry[:m.start()]), m.group(1)) if m else (norm_ascii(entry), None)


def norm_ascii(s):
    s = unicodedata.normalize("NFKD", strip_md(s))
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def context(words, i, span=4):
    lo, hi = max(0, i - span), min(len(words), i + span + 1)
    return " ".join(words[lo:hi])


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("file", nargs="?", help="proposal file (default: stdin)")
    p.add_argument("--completed", action="store_true",
                   help="completed-paper summary: allow finding verbs")
    p.add_argument("--no-refs", action="store_true",
                   help="skip the reference-list checks (e.g., paragraphs-only output)")
    p.add_argument("--min-words", type=int, default=150)
    p.add_argument("--max-words", type=int, default=300)
    a = p.parse_args()

    raw = open(a.file, encoding="utf-8").read() if a.file else sys.stdin.read()
    title, paras, label_only, refs = split_blocks(raw)
    flags = 0

    print(f"Title: {strip_md(title) if title else '(none found)'}")
    if len(paras) != 3:
        print(f"FLAG paragraphs: found {len(paras)}, expected 3")
        flags += 1

    inline = [i + 1 for i, para in enumerate(paras) if LABEL_RE.match(para)]
    labels = sorted(set(inline) | set(label_only))
    if labels:
        print(f"FLAG labels: paragraph(s) {labels} start with a What/Why/How label - remove it")
        flags += 1

    counts, fp_hits, fut_hits, find_hits, openers = [], [], [], [], Counter()
    for n, para in enumerate(paras, 1):
        text = strip_md(LABEL_RE.sub("", para, count=1) if n in inline else para)
        counts.append(len(text.split()))
        words = text.split()
        for i, w in enumerate(words):
            tok = WORD_RE.search(w)
            if not tok:
                continue
            t = tok.group(0)
            base = re.split(r"['’]", t)[0]
            low = base.lower()
            is_pronoun = (base == "I") or (low in FIRST_PERSON - {"i"} and base != "US")
            if is_pronoun:
                fp_hits.append((n, context(words, i)))
            if low in FUTURE or t.lower().endswith(("'ll", "’ll")):
                fut_hits.append((n, context(words, i)))
            if t.lower() in FINDING:
                find_hits.append((n, context(words, i)))
        for sent in re.split(r"(?<=[.?!])\s+", text):
            ws = sent.split()
            if len(ws) >= 2:
                openers[" ".join(ws[:2]).lower()] += 1

    total = sum(counts)
    in_range = a.min_words <= total <= a.max_words
    print(f"Words: {total} (paragraphs: {', '.join(map(str, counts))}) - "
          f"{'OK' if in_range else f'outside {a.min_words}-{a.max_words}'}")
    flags += not in_range

    def report(name, hits, advice):
        nonlocal flags
        if not hits:
            print(f"OK {name}: none")
            return
        flags += 1
        print(f"FLAG {name}: {len(hits)} - {advice}")
        for n, ctx in hits:
            print(f"    para {n}: ...{ctx}...")

    report("first person", fp_hits, "make the question or the design the subject")
    report("future tense", fut_hits, "describe the design in present tense")
    if a.completed:
        print("-- finding verbs allowed (--completed)")
    else:
        report("finding verbs", find_hits, "a proposal states predictions, not results")

    repeats = {k: v for k, v in openers.items() if v >= 3}
    if repeats:
        flags += 1
        for k, v in repeats.items():
            print(f"FLAG repeated opener: '{k} ...' starts {v} sentences - vary the subject")
    else:
        print("OK repeated openers: none")

    if not a.no_refs:
        if not refs:
            flags += 1
            print("FLAG references: no 'References' section found - add a verified reference list")
        else:
            keys = [ref_key(r) for r in refs]
            cites = citations(" ".join(strip_md(p) for p in paras))
            used, missing = set(), []
            for lead, year, written in cites:
                hits = [i for i, (auth, yr) in enumerate(keys)
                        if yr == year and norm_ascii(lead) in auth]
                if hits:
                    used.update(hits)
                else:
                    missing.append(written)
            uncited = [refs[i] for i in range(len(refs)) if i not in used]
            print(f"References: {len(refs)} entries, {len(cites)} in-text citations")
            if missing:
                flags += 1
                print(f"FLAG citations with no matching reference entry: {len(missing)}")
                for w in missing:
                    print(f"    {w}")
            if uncited:
                flags += 1
                print(f"FLAG reference entries never cited in the text: {len(uncited)}")
                for r in uncited:
                    print(f"    {strip_md(r)[:110]}")
            if not missing and not uncited:
                print("OK citations and reference list match (existence still needs verify_refs.py)")

    print("RESULT: clean" if not flags else f"RESULT: {flags} item(s) to review")
    sys.exit(1 if flags else 0)


if __name__ == "__main__":
    main()
