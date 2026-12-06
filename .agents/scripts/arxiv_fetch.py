#!/usr/bin/env python3
import sys
import os
import re
import datetime
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

def clean_arxiv_id(arg: str) -> str:
    # Handle full URLs like https://arxiv.org/abs/2606.22337 or https://arxiv.org/pdf/2606.22337.pdf
    # or just raw IDs like 2606.22337
    # Use regex to extract the ID pattern (e.g. YYMM.NNNNN or sub/id)
    match = re.search(r'(?:abs|pdf|arxiv\.org/abs|arxiv\.org/pdf|arxiv:)?([0-9]{4}\.[0-9]{4,5}(?:v[0-9]+)?|[a-z\-]+(?:\.[A-Z]{2})?/[0-9]{7}(?:v[0-9]+)?)', arg, re.IGNORECASE)
    if match:
        return match.group(1)
    # If no match, return stripped argument as fallback
    return arg.strip()

def fetch_arxiv_metadata(arxiv_id: str):
    import time
    url = f"http://export.arxiv.org/api/query?id_list={arxiv_id}"
    req = urllib.request.Request(url, headers={"User-Agent": "AntigravityAcademicWorkflow/1.0"})
    
    xml_data = None
    max_retries = 3
    delay = 3
    for attempt in range(max_retries):
        try:
            with urllib.request.urlopen(req) as response:
                xml_data = response.read()
                break
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and attempt < max_retries - 1:
                print(f"arXiv API rate limited (HTTP {e.code}). Retrying in {delay}s...", file=sys.stderr)
                time.sleep(delay)
                delay *= 2
                continue
            else:
                print(f"Error fetching metadata from arXiv API: {e}", file=sys.stderr)
                sys.exit(1)
        except Exception as e:
            print(f"Error fetching metadata from arXiv API: {e}", file=sys.stderr)
            sys.exit(1)
            
    if xml_data is None:
        print("Error: failed to fetch metadata from arXiv after retries.", file=sys.stderr)
        sys.exit(1)
        
    try:
        # Parse XML response
        root = ET.fromstring(xml_data)
        
        # arXiv API uses Atom format namespace
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        entry = root.find('atom:entry', ns)
        if entry is None or entry.find('atom:id', ns) is None:
            print(f"Error: arXiv ID {arxiv_id} not found in query response.", file=sys.stderr)
            sys.exit(1)
            
        title_elem = entry.find('atom:title', ns)
        title = title_elem.text.strip().replace('\n', ' ') if title_elem is not None else "Unknown Title"
        title = re.sub(r'\s+', ' ', title)
        
        summary_elem = entry.find('atom:summary', ns)
        summary = summary_elem.text.strip() if summary_elem is not None else ""
        summary = re.sub(r'\s+', ' ', summary)
        
        published_elem = entry.find('atom:published', ns)
        published = published_elem.text.strip() if published_elem is not None else ""
        
        authors = []
        for author_elem in entry.findall('atom:author', ns):
            name_elem = author_elem.find('atom:name', ns)
            if name_elem is not None:
                authors.append(name_elem.text.strip())
                
        return {
            "title": title,
            "summary": summary,
            "published": published,
            "authors": authors
        }
    except Exception as e:
        print(f"Error parsing arXiv XML response: {e}", file=sys.stderr)
        sys.exit(1)

def download_pdf(arxiv_id: str, dest_path: str):
    pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
    print(f"Downloading PDF from {pdf_url}...", file=sys.stderr)
    try:
        req = urllib.request.Request(pdf_url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req) as response:
            with open(dest_path, "wb") as f:
                f.write(response.read())
        print(f"PDF downloaded successfully to {dest_path}", file=sys.stderr)
    except urllib.error.HTTPError as e:
        # Sometimes arXiv requires v1, v2 suffix or has special rules
        print(f"HTTP Error downloading PDF: {e.code} - {e.reason}", file=sys.stderr)
    except Exception as e:
        print(f"Error downloading PDF: {e}", file=sys.stderr)

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 arxiv_fetch.py <arxiv-id-or-url> [--pdf]", file=sys.stderr)
        sys.exit(1)
        
    raw_arg = sys.argv[1]
    download_requested = "--pdf" in sys.argv
    
    arxiv_id = clean_arxiv_id(raw_arg)
    print(f"Resolved arXiv ID: {arxiv_id}", file=sys.stderr)
    
    metadata = fetch_arxiv_metadata(arxiv_id)
    
    # Generate citekey
    first_author_lastname = "unknown"
    if metadata["authors"]:
        # Extract last word of first author name
        first_author_lastname = metadata["authors"][0].split()[-1].lower()
        # Clean any non-alpha characters from lastname
        first_author_lastname = re.sub(r'[^a-z]', '', first_author_lastname)
        
    year = "2026"
    if metadata["published"]:
        # Parse published year (YYYY)
        match = re.match(r'^(\d{4})', metadata["published"])
        if match:
            year = match.group(1)
            
    clean_id = re.sub(r'[^a-zA-Z0-9]', '', arxiv_id)
    citekey = f"{first_author_lastname}-{year}-arxiv-{clean_id}"
    
    # Create references directory
    ref_dir = os.path.join("references", citekey)
    os.makedirs(ref_dir, exist_ok=True)
    
    # Write note.md
    note_path = os.path.join(ref_dir, "note.md")
    today = datetime.date.today().strftime("%Y-%m-%d")
    authors_str = ", ".join(metadata["authors"])
    
    note_content = f"""# {metadata["title"]}
- Citekey: `{citekey}`
- Authors: {authors_str}
- Published: {metadata["published"]}
- Source: https://arxiv.org/abs/{arxiv_id}
- Verified by literature-reviewer on {today}

## Abstract
{metadata["summary"]}

## Relevance to this workstream
## Key claims used in paper.tex
## Open questions
"""
    
    with open(note_path, "w", encoding="utf-8") as f:
        f.write(note_content)
        
    print(f"Created reference entry at {note_path}", file=sys.stderr)
    
    if download_requested:
        pdf_path = os.path.join(ref_dir, "paper.pdf")
        download_pdf(arxiv_id, pdf_path)
        
    # Output LaTeX cite format to stdout
    print(f"\\cite{{{citekey}}}")

if __name__ == "__main__":
    main()
