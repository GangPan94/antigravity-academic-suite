#!/usr/bin/env python3
import sys
import os
import re
import hashlib
from api_client import call_gemini

def sanitize_filename(name: str) -> str:
    return re.sub(r'[^a-zA-Z0-9_\-]', '_', name)[:50]

def main():
    if len(sys.argv) < 2:
        print("Usage: python3 explore.py <question> [<context_file>] [<effort_level>] [<output_dir>]", file=sys.stderr)
        sys.exit(1)

    question = sys.argv[1]
    
    # Check if second arg is a file or effort level
    context_file = None
    effort = "high"
    output_dir = "output/gemini_explorations"
    
    args = sys.argv[2:]
    if args:
        if os.path.exists(args[0]):
            context_file = args[0]
            args = args[1:]
    
    if args:
        effort = args[0]
        args = args[1:]
        
    if args:
        output_dir = args[0]

    context_content = ""
    if context_file:
        try:
            with open(context_file, "r", encoding="utf-8") as f:
                context_content = f.read()
            print(f"Loaded context from: {context_file}")
        except Exception as e:
            print(f"Warning: failed to read context file {context_file}: {e}", file=sys.stderr)

    prompt = f"""You are a creative, rigorous mathematical explorer and co-investigator. Your task is to investigate a conjecture or research question.

Conjecture/Question:
{question}
"""

    if context_content:
        prompt += f"""
Here is additional mathematical context from the project ({context_file}):
{context_content}
"""

    prompt += """
Please explore this conjecture comprehensively. Provide:
1. Analysis of the claim: Is it likely true, false, or dependent on parameter ranges?
2. Potential proof strategies: Outline step-by-step approaches to proving the claim.
3. Counterexample search: Systematically test boundary conditions, degenerate cases, or parameter ranges where the claim might fail. If you propose a counterexample, specify concrete numerical values.
4. Sufficient/necessary conditions: If the claim is not globally true, find the tightest assumptions under which it holds.
5. Next steps: What specific symbolic algebra, simulations, or lemmas should be attempted next?

Provide your exploration notes with the following structure:
# Conjecture Exploration

## Conjecture / Research Question
[State the question clearly]

## Executive Summary
[Your high-level assessment of the conjecture (e.g., Likely True / Disproven / Conditional)]

## Verification & Analytical Strategies
[Proposed proof approaches]

## Counterexample Analysis
[Regions of failure, boundary conditions, or numerical checks]

## Recommended Assumptions / Scope
[Conditions required to restore correctness]

## Actionable Next Steps
[Next tasks for the prover, coder, or literature reviewer]
"""

    print(f"Exploring conjecture using Gemini (effort: {effort})...")
    response = call_gemini(prompt, effort=effort)

    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Generate unique filename
    question_hash = hashlib.md5(question.encode("utf-8")).hexdigest()[:8]
    sanitized_q = sanitize_filename(question)
    filename = f"explore_{sanitized_q}_{question_hash}.md" if sanitized_q else f"explore_{question_hash}.md"
    output_file = os.path.join(output_dir, filename)

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(response)

    print(f"Conjecture exploration completed!")
    print(f"Results saved to: {output_file}")

if __name__ == "__main__":
    main()
