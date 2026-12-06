#!/usr/bin/env python3
import sys
import os
import re

def extract_block(file_path: str, pattern: str) -> str:
    if not os.path.exists(file_path):
        return f"Error: File {file_path} not found."

    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Find all theorem-like environments
    env_regex = re.compile(
        r'\\begin\{(theorem|lemma|proposition|corollary)\}(.*?)\\end\{\1\}',
        re.DOTALL | re.IGNORECASE
    )
    
    # We find all matches with their start positions to find the right one
    env_matches = list(env_regex.finditer(content))
    
    matched_env_body = None
    matched_env_name = None
    matched_start = -1
    matched_end = -1

    for match in env_matches:
        env_name = match.group(1)
        env_body = match.group(0) # Full \begin... \end
        
        # Check if the pattern matches the label or the optional title or text
        # e.g., \label{pattern} or \begin{theorem}[pattern] or pattern in body
        if (f"\\label{{{pattern}}}" in env_body or 
            pattern.lower() in match.group(2).lower() or 
            f"[{pattern.lower()}]" in match.group(0).lower()):
            matched_env_body = env_body
            matched_env_name = env_name
            matched_start = match.start()
            matched_end = match.end()
            break

    if not matched_env_body:
        return f"Error: No theorem-like environment matching '{pattern}' found in {file_path}."

    # Look for a proof environment after the matched environment
    # but before the next theorem environment begins
    next_env_start = len(content)
    # Find the next theorem-like environment start
    for match in env_matches:
        if match.start() > matched_start and match.start() < next_env_start:
            next_env_start = match.start()

    post_content = content[matched_end:next_env_start]
    
    # Find proof environment in post_content
    # e.g., \begin{proof} ... \end{proof}
    proof_regex = re.compile(r'\\begin\{proof\}(.*?)\\end\{proof\}', re.DOTALL | re.IGNORECASE)
    proof_match = proof_regex.search(post_content)
    
    proof_body = ""
    if proof_match:
        proof_body = proof_match.group(0)

    # Search for referenced equations or citations
    # Find all \ref{...} or \eqref{...} in theorem/proof
    combined_text = matched_env_body + "\n" + proof_body
    ref_keys = re.findall(r'\\(?:eq)?ref\{([A-Za-z0-9_:\-]+)\}', combined_text)
    
    ref_contexts = []
    if ref_keys:
        # Find equation definitions for these keys in the whole file
        # e.g. \begin{equation} ... \label{key} ... \end{equation} or similar environments
        for key in set(ref_keys):
            eq_patterns = [
                # standard equation env
                r'\\begin\{(equation|align|gather|multline|eqnarray)\*?\}.*?\\label\{' + re.escape(key) + r'\}.*?\\end\{\1\*?\}',
                # single line equation env
                r'\\\[.*?\\label\{' + re.escape(key) + r'\}.*?\\\]'
            ]
            for pat in eq_patterns:
                eq_regex = re.compile(pat, re.DOTALL)
                eq_match = eq_regex.search(content)
                if eq_match:
                    ref_contexts.append(eq_match.group(0))
                    break

    # Assemble the final extracted block
    result = []
    result.append(f"=== EXTRACTED THEOREM ({matched_env_name.upper()}) ===")
    result.append(matched_env_body)
    
    if proof_body:
        result.append("\n=== EXTRACTED PROOF ===")
        result.append(proof_body)
    else:
        result.append("\n=== NO INLINE PROOF FOUND ===")

    if ref_contexts:
        result.append("\n=== REFERENCED EQUATIONS / CONTEXT ===")
        result.extend(ref_contexts)

    return "\n".join(result)

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 extract_block.py <file_path> <pattern>", file=sys.stderr)
        sys.exit(1)
    
    file_path = sys.argv[1]
    pattern = sys.argv[2]
    print(extract_block(file_path, pattern))
