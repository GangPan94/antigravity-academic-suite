#!/usr/bin/env python3
"""Verify references against Crossref before listing them in a proposal.

Each reference (one per line, or blank-line-separated blocks) is checked:
  - with a DOI: the DOI is looked up on Crossref and the metadata is compared
    with the citation text (first author, year, title words, volume, pages);
  - without a DOI: Crossref's bibliographic search finds the best match, which
    is compared the same way;
  - a URL with no DOI (laws, standards, regulator releases): the page is
    fetched and its HTTP status and <title> are printed. Its content still
    has to be confirmed by reading it.

Status per reference:
  VERIFIED   a Crossref record matches the citation on every field present
  CHECK      a record was found but some fields differ (listed) - fix or drop
  NOT FOUND  no matching record - do not list the reference as verified
  URL OK / URL FAIL   for non-DOI web sources

For every Crossref match the script prints an AAA-style entry (the style of
The Accounting Review and Accounting Horizons) built from the metadata.
Convert the article title to sentence case, keeping proper nouns, before use.

Crossref is free and needs no key. Set CROSSREF_MAILTO to an email address to
use Crossref's "polite" pool (optional). If the network is unavailable the
script says so; then verify with web search instead, or mark the references
unverified.

Examples:
  python3 verify_refs.py refs.txt
  python3 verify_refs.py --doi 10.2308/accr-51359
  printf 'Ball, R., and P. Brown. 1968. An empirical evaluation of accounting income numbers.' | python3 verify_refs.py
"""

import argparse
import html
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.crossref.org/works"
DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"<>]+", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s\"<>]+")
YEAR_RE = re.compile(r"\b(1[89]\d{2}|20\d{2})[a-z]?\b")
STOP = {"the", "and", "for", "from", "with", "into", "that", "this", "does", "are",
        "was", "were", "its", "their", "evidence", "on", "of", "in", "an", "a", "to"}


def norm(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.lower()


def tokens(s):
    return [t for t in re.findall(r"[a-z0-9]+", norm(s)) if len(t) > 2 and t not in STOP]


def user_agent():
    mail = os.environ.get("CROSSREF_MAILTO", "").strip()
    return "kinney-three-paragraphs-skill/1.3" + (f" (mailto:{mail})" if mail else "")


def _ssl_context():
    """Combine env CA overrides with public root CAs (fixes macOS + SSL_CERT_FILE)."""
    ctx = ssl.create_default_context()
    for cafile in ("/etc/ssl/cert.pem",):
        if os.path.exists(cafile):
            try:
                ctx.load_verify_locations(cafile=cafile)
            except OSError:
                pass
    try:
        import certifi
        ctx.load_verify_locations(cafile=certifi.where())
    except (ImportError, OSError):
        pass
    return ctx


def _curl_get(url, accept):
    """Fallback HTTPS GET via curl when macOS LibreSSL rejects proxy/chain CAs."""
    res = subprocess.run(
        [
            "curl", "-sSL", "--max-time", "25",
            "-A", user_agent(),
            "-H", f"Accept: {accept}",
            "-w", "\n%{http_code}\n%{url_effective}",
            url,
        ],
        capture_output=True,
        check=False,
    )
    if res.returncode != 0:
        msg = res.stderr.decode("utf-8", "replace").strip() or f"curl exit {res.returncode}"
        raise urllib.error.URLError(msg)
    body, code_b, final_b = res.stdout.rsplit(b"\n", 2)
    status = int(code_b)
    final_url = final_b.decode("utf-8", "replace")
    if status >= 400:
        raise urllib.error.HTTPError(final_url, status, f"HTTP {status}", {}, None)
    return status, body, final_url


def get(url, accept="application/json", tries=5):
    """GET with retries: Crossref rate-limits bursts with HTTP 429."""
    req = urllib.request.Request(url, headers={"User-Agent": user_agent(), "Accept": accept})
    ctx = _ssl_context()
    for attempt in range(tries):
        try:
            try:
                with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
                    return r.status, r.read(), r.geturl()
            except urllib.error.URLError as e:
                if isinstance(e.reason, ssl.SSLError) and shutil.which("curl"):
                    return _curl_get(url, accept)
                raise
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or attempt == tries - 1:
                raise
            wait = e.headers.get("Retry-After")
            time.sleep(float(wait) if wait and wait.isdigit() else 2 ** (attempt + 1))


def crossref_doi(doi):
    try:
        _, body, _ = get(f"{API}/{urllib.parse.quote(doi, safe='/')}")
        return json.loads(body)["message"]
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def crossref_search(text, rows=3):
    q = urllib.parse.urlencode({"query.bibliographic": text[:500], "rows": rows})
    _, body, _ = get(f"{API}?{q}")
    return json.loads(body)["message"].get("items", [])


HYPHENS = dict.fromkeys(map(ord, "‐‑‒­"), "-")


def clean_title(t):
    t = html.unescape(re.sub(r"<[^>]+>", "", t)).translate(HYPHENS)
    return re.sub(r"\s+", " ", t).strip().rstrip("*†‡ ")  # drop footnote marks


def family_name(a):
    fam = (a.get("family") or a.get("name") or "").translate(HYPHENS).strip()
    return fam.title() if fam.isupper() and len(fam) > 3 else fam


SUFFIXES = {"jr", "jr.", "sr", "sr.", "ii", "iii", "iv"}


def persons(m):
    """Crossref authors, cleaned of two record quirks.

    An organization listed alongside people (a publisher named as an author) is
    dropped, and a suffix stored as the family name ("James C. Dyer" / "IV") is
    moved back to the suffix.
    """
    authors = m.get("author", [])
    if any(a.get("family") for a in authors):
        authors = [a for a in authors if a.get("family")]
    out = []
    for a in authors:
        fam, giv = (a.get("family") or "").strip(), (a.get("given") or "").split()
        if fam.lower() in SUFFIXES and len(giv) >= 2:
            a = dict(a, family=giv[-1], given=" ".join(giv[:-1]), suffix=fam)
        out.append(a)
    return out


def year_of(m):
    for key in ("published-print", "issued", "published-online", "created"):
        parts = (m.get(key) or {}).get("date-parts") or [[None]]
        if parts[0] and parts[0][0]:
            return parts[0][0]
    return None


def online_year(m):
    parts = (m.get("published-online") or {}).get("date-parts") or [[None]]
    return parts[0][0] if parts[0] else None


def initials(given):
    out = []
    for word in given.translate(HYPHENS).replace(".", ". ").split():
        if word.lower().strip(",") in {"jr.", "jr", "iii", "ii"}:
            continue
        out.append("-".join(p[0].upper() + "." for p in word.split("-") if p))
    return " ".join(out)


def aaa_authors(authors):
    names = []
    for i, a in enumerate(authors):
        fam, giv = family_name(a), (a.get("given") or "").strip()
        if not a.get("family"):
            names.append(fam)
            continue
        ini = initials(giv)
        suf = (a.get("suffix") or "").strip().rstrip(".").lower()
        suffix = {"jr": ", Jr.", "sr": ", Sr.", "ii": " II", "iii": " III", "iv": " IV"}.get(suf, "")
        if i == 0:
            names.append(f"{fam}, {ini}{suffix if suffix.startswith(',') else ',' + suffix if suffix else ''}")
        else:
            names.append(f"{ini} {fam}{suffix}".strip())
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + ", and " + names[-1]


def aaa_entry(m):
    title = clean_title((m.get("title") or [""])[0])
    journal = clean_title((m.get("container-title") or [""])[0])
    vol, iss, pages = m.get("volume"), m.get("issue"), m.get("page")
    loc = ""
    if journal:
        loc = f" *{journal}*"
        if vol:
            loc += f" {vol}"
        if iss:
            loc += f" ({iss})"
        if pages:
            loc += f": {pages.replace('-', '–')}"
        loc += "."
    authors = aaa_authors(persons(m))
    authors = authors if authors.endswith(".") else authors + "."
    end = title[-1:] if title else ""
    title_part = title if end in "?!." else title + "."
    return f"{authors} {year_of(m)}. {title_part}{loc} https://doi.org/{m.get('DOI', '')}"


def compare(text, m):
    """Return a list of mismatches between citation text and Crossref record.

    Issues that mean "this is not the same work" start with "title",
    "first author", "no authors", or "no year"; the rest are fixable details.
    """
    issues = []
    t_norm = norm(text)
    title = clean_title((m.get("title") or [""])[0])
    title_toks = tokens(title)
    text_toks = set(tokens(text))
    if not title_toks:
        issues.append("title missing from the Crossref record")
    else:
        hits = sum(t in text_toks for t in title_toks)
        overlap = hits / len(title_toks)
        if overlap < 0.8 or hits < min(2, len(title_toks)):
            issues.append(f"title words match only {overlap:.0%} (record: '{title}')")
    fams = [f for f in (family_name(a) for a in persons(m)) if f]
    if not fams:
        issues.append("no authors in the Crossref record - confirm the work some other way")
    elif norm(fams[0]) not in t_norm:
        issues.append(f"first author '{fams[0]}' not in citation")
    else:
        missing = [f for f in fams[1:] if norm(f) not in t_norm]
        if missing:
            issues.append(f"authors missing from citation: {', '.join(missing)} "
                          f"(record lists {len(fams)}: {', '.join(fams)})")
    yr = year_of(m)
    years = {int(y) for y in YEAR_RE.findall(text)}
    if not years:
        issues.append("no year in citation")
    elif yr and yr not in years:
        oy = online_year(m)
        extra = f" (online {oy})" if oy and oy != yr else ""
        issues.append(f"year: citation has {sorted(years)}, record has {yr}{extra}")
    vol = m.get("volume")
    if vol and re.search(r"\b\d{1,3}\s*\(\d", text) and not re.search(rf"\b{re.escape(vol)}\s*\(", text):
        issues.append(f"volume: record has {vol}")
    pages = (m.get("page") or "").replace("–", "-")
    first_page = pages.split("-")[0] if pages else ""
    if first_page and re.search(r"\d+\s*[-–]\s*\d+", text) and first_page not in text:
        issues.append(f"pages: record has {pages}")
    return issues


def check_url(url):
    """Return (status, note) for a non-DOI source's URL."""
    hint = " - some sites block scripts; confirm with web search/fetch or in a browser"
    try:
        status, body, final = get(url, accept="text/html,*/*")
        if status != 200 or not body:
            return "URL FAIL", f"HTTP {status}, empty response from {url}{hint}"
        m = re.search(rb"<title[^>]*>(.*?)</title>", body, re.IGNORECASE | re.DOTALL)
        title = clean_title(m.group(1).decode("utf-8", "replace")) if m else "(no <title>; e.g., a PDF)"
        return "URL OK", f"{final}\n    page title: {title[:160]}\n    (reachable - still confirm the content)"
    except urllib.error.HTTPError as e:
        return "URL FAIL", f"HTTP {e.code} from {url}{hint}"
    except Exception as e:  # network, TLS, timeout
        return "URL FAIL", f"{type(e).__name__} for {url}{hint}"


def split_refs(raw):
    blocks = [b.strip() for b in re.split(r"\n\s*\n", raw) if b.strip()]
    if len(blocks) == 1 and raw.count("\n") > 0:
        blocks = [l.strip() for l in raw.splitlines() if l.strip()]
    return [re.sub(r"\s+", " ", re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", b)) for b in blocks]


def verify(text):
    doi_m = DOI_RE.search(text)
    if doi_m:
        doi = doi_m.group(0).rstrip(".,;)]")
        rec = crossref_doi(doi)
        if rec is None:
            return "NOT FOUND", [f"DOI {doi} is not in Crossref"], None
        if len(text.replace(doi_m.group(0), "").replace("doi:", "").strip()) < 10:
            return "FOUND", ["DOI only - nothing to compare; use the record below"], rec
        issues = compare(text, rec)
        return ("VERIFIED" if not issues else "CHECK"), issues, rec
    url_m = URL_RE.search(text)
    if url_m:
        status, note = check_url(url_m.group(0).rstrip(".,;)]"))
        return status, [note], None
    if not YEAR_RE.search(text) or len(tokens(text)) < 4:
        return "NOT FOUND", ["not a citation (needs authors, year, and title) - nothing to search"], None
    items = crossref_search(text)
    best, best_issues = None, None
    for it in items:
        iss = compare(text, it)
        if best is None or len(iss) < len(best_issues):
            best, best_issues = it, iss
    if best is None:
        return "NOT FOUND", ["no Crossref match"], None
    fatal = ("title", "first author", "no authors", "no year")
    if any(i.startswith(fatal) for i in best_issues):
        t = clean_title((best.get("title") or [""])[0])
        return "NOT FOUND", ["closest Crossref record does not match:"] + best_issues + [
            f"closest record: '{t}' https://doi.org/{best.get('DOI', '')} - do not substitute it"], None
    return ("VERIFIED" if not best_issues else "CHECK"), best_issues, best


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file", nargs="?", help="references file (default: stdin)")
    p.add_argument("--doi", action="append", default=[], help="look up a DOI directly (repeatable)")
    a = p.parse_args()

    refs = [f"doi:{d}" for d in a.doi]
    if a.file or not a.doi:
        raw = open(a.file, encoding="utf-8").read() if a.file else sys.stdin.read()
        refs += split_refs(raw)
    if not refs:
        p.error("no references given")

    counts = {}
    for n, ref in enumerate(refs, 1):
        print(f"[{n}] {ref[:140]}{'...' if len(ref) > 140 else ''}")
        try:
            status, notes, rec = verify(ref)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            print(f"    NETWORK ERROR ({e}) - could not verify; use web search, or mark as unverified\n")
            counts["NETWORK ERROR"] = counts.get("NETWORK ERROR", 0) + 1
            continue
        counts[status] = counts.get(status, 0) + 1
        print(f"    {status}")
        for note in notes:
            print(f"    - {note}")
        if rec is not None:
            print(f"    AAA: {aaa_entry(rec)}")
        print()
        time.sleep(1.0)  # stay under Crossref's public rate limit
    print("Summary: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    sys.exit(0 if set(counts) <= {"VERIFIED", "FOUND", "URL OK"} else 1)


if __name__ == "__main__":
    main()
