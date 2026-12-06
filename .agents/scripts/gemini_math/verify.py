#!/usr/bin/env python3
import sys
import os
import re
from api_client import call_gemini
from extract_block import extract_block

def sanitize_filename(name: str) -> str:
    # Remove characters not allowed in filenames
    return re.sub(r'[^a-zA-Z0-9_\-]', '_', name)

def main():
    if len(sys.argv) < 3:
        print("Usage: python3 verify.py <file_path> <pattern> [<effort_level>] [<output_dir>]", file=sys.stderr)
        sys.exit(1)

    file_path = sys.argv[1]
    pattern = sys.argv[2]
    effort = sys.argv[3] if len(sys.argv) > 3 else "medium"
    output_dir = sys.argv[4] if len(sys.argv) > 4 else "output/gemini_audits"

    # Extract block content
    block_content = extract_block(file_path, pattern)
    if block_content.startswith("Error:"):
        print(block_content, file=sys.stderr)
        sys.exit(1)

    # Prompt design for adversarial verification
    prompt = f"""You are a rigorous, adversarial mathematical referee. Your task is to verify the following mathematical claim and its proof.
Treat every step with extreme skepticism. Do not accept hand-waving or statements like "clearly," "it is obvious that," or "without loss of generality" unless they are fully justified.

Look for:
1. Gaps in logic or missing cases.
2. Sign errors, dimensional mismatches, or algebraic mistakes.
3. Incorrect domain specifications for parameters or variables.
4. Failure of existence or uniqueness conditions.
5. Overgeneralization from specific examples.

Here is the extracted theorem, proof, and relevant equation context:
{block_content}

Provide your critique with the following structure:
# Adversarial Verification Audit: {pattern}

## Verdict
[PASS / FAIL / PARTIAL PASS (Gaps detected)]

## Summary of Findings
[Brief high-level overview of the correctness of the proof]

## Detailed Analysis
[Line-by-line or step-by-step audit, highlighting any specific algebra/logic checked]

## Gaps & Concerns
[List specific counterexamples, gaps, or questionable assumptions. Label each as CRITICAL, WARNING, or INFO]
"""

    print(f"Verifying '{pattern}' using Gemini (effort: {effort})...")
    response = call_gemini(prompt, effort=effort)

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    sanitized = sanitize_filename(pattern)
    output_file = os.path.join(output_dir, f"audit_{sanitized}.md")
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(response)

    print(f"Audit completed successfully!")
    print(f"Results saved to: {output_file}")

if __name__ == "__main__":
    main()
