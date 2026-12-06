#!/usr/bin/env python3
import sys
import os
import re
import hashlib
import time
from api_client import call_gemini

def sanitize_filename(name: str) -> str:
    return re.sub(r'[^a-zA-Z0-9_\-]', '_', name)[:50]

def parse_file_input(input_str: str) -> str:
    # Check if input matches file path with optional line range like file.tex:200-210
    match = re.match(r'^([^:]+)(?::(\d+)-(\d+))?$', input_str)
    if not match:
        return ""

    file_path = match.group(1)
    if not os.path.exists(file_path):
        return ""

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        
        start_line = int(match.group(2)) if match.group(2) else 1
        end_line = int(match.group(3)) if match.group(3) else len(lines)
        
        # 1-indexed lines
        start_idx = max(0, start_line - 1)
        end_idx = min(len(lines), end_line)
        
        return "".join(lines[start_idx:end_idx])
    except Exception as e:
        print(f"Warning: failed to read file input {input_str}: {e}", file=sys.stderr)
        return ""

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 write.py <prompt_or_file> [<effort_level>] [<output_dir>]", file=sys.stderr)
        sys.exit(1)

    input_arg = sys.argv[1]
    effort = sys.argv[2] if len(sys.argv) > 2 else "high"
    output_dir = sys.argv[3] if len(sys.argv) > 3 else "output/gemini_proofs"

    # Try reading as file input
    content = parse_file_input(input_arg)
    
    if content:
        print(f"Read input from file: {input_arg}")
        prompt_prefix = f"Theorem/claim statement from {input_arg}:"
    else:
        content = input_arg
        prompt_prefix = "Theorem/claim statement:"

    prompt = f"""You are an elite, rigorous academic mathematician. Your task is to write a complete, gap-free, and detailed proof for the following claim.

{prompt_prefix}
{content}

Ensure your proof adheres to the strictest standards:
1. State all assumptions and define all notation.
2. Sign every term, verify every inequality, and compute all necessary derivatives explicitly.
3. Do not use shortcuts like "it is obvious," "clearly," or "without loss of generality" unless you provide the explicit steps to justify it.
4. Handle all boundary cases, boundary conditions, and singular cases.
5. Structure your proof with clear lemma/step subdivisions if the argument is complex.

Provide the response in clean LaTeX/Markdown format:
# Proof Draft

## Theorem/Claim Statement
[State the exact claim clearly]

## Notation & Assumptions
[Define all variables, parameters, and their domains]

## Proof
[The detailed step-by-step mathematical proof]

## Verification Notes
[Mention any specific algebraic steps or conditions that you verified during drafting]
"""

    print(f"Generating proof using Gemini (effort: {effort})...")
    response = call_gemini(prompt, effort=effort)

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate unique filename based on prompt hash or content
    content_hash = hashlib.md5(content.encode("utf-8")).hexdigest()[:8]
    sanitized_prompt = sanitize_filename(content)
    filename = f"proof_{sanitized_prompt}_{content_hash}.md" if sanitized_prompt else f"proof_{content_hash}.md"
    output_file = os.path.join(output_dir, filename)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(response)

    print(f"Proof written successfully!")
    print(f"Results saved to: {output_file}")

if __name__ == "__main__":
    main()
