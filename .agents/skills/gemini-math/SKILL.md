---
name: gemini-math
description: Gemini 3.5 Pro as an adversarial mathematical co-processor — verify, write, and explore modes for hard proofs, counterexample search, and independent verification. Treat every output as a lead, not a verdict.
---

> **Author:** Moran Koren, Ben-Gurion University of the Negev (korenmor@bgu.ac.il). Part of the [Theorist Toolbox](https://github.com/morankor/theorist-toolbox).

## What this is

Gemini 3.5 Pro as a mathematical co-processor. Gemini runs non-interactively via python script wrappers and returns structured results. Use it for hard proof problems that resist direct attempts.

Scripts are at `.agents/scripts/gemini_math/`. Three modes: verify, write, explore.

## The erratic genius caveat

Gemini is an excellent mathematician but produces a substantial fraction of false positives. It is brilliant and unreliable. Treat every output as a lead, not a verdict.

**Real catches:** concrete counterexamples, dimensional/sign errors, genuine logical gaps, missing existence arguments, incorrect domain specifications.

**False positives:** flagging standard conventions as errors, demanding unnecessary generality, over-interpreting degenerate cases, flagging stated assumptions as "unjustified," missing paper-level context.

**How to tell them apart:**
- A real catch involves a specific counterexample or points to a concrete step that doesn't follow
- A false positive involves a convention mismatch, demands regularity conditions that are standard, or flags something the paper already addresses elsewhere

**Do not accept or reject Gemini output without triaging it yourself.** Read each finding. Check whether the concern is real. If Gemini says a step is wrong, verify the specific algebra. If Gemini says a proof is correct, still check the key steps.

## When to use

- **After a proof attempt fails.** If you tried to prove a result and got stuck, ask Gemini to explore or write the proof. It may find a strategy you missed.
- **After the math auditor flags a gap.** If the auditor identified an unproved load-bearing claim, use Gemini to attempt the proof before weakening the claim.
- **For hard counterexample search.** If you need to know whether a conjecture is true or false, Gemini can systematically explore.
- **For independent verification.** Run Gemini verify on your own proofs as a second opinion.
- **Do not use for routine algebra.** Simple FOCs, envelope conditions, sign checks, and standard derivations belong in the `sympy` skill (faster, deterministic, free). Reach for Gemini only when the problem requires reasoning — proof strategy, counterexample search, existence/uniqueness — not when it's just symbolic computation.

## Reasoning effort

Gemini supports customized reasoning effort levels. **Do not limit effort on hard problems.** The cost of running high effort is small; the cost of missing a proof or counterexample is large.

| Task | Effort | When to use |
|------|--------|-------------|
| Quick sanity check | `low` | Routine sign/dimension check, already confident |
| Standard verification | `medium` | Default. Checking a proof you believe is correct |
| Hard proof, conjecture, or exploration | `high` | **Always use high for:** unproved load-bearing claims, counterexample search, writing proofs for results that resisted direct attempts, anything the math auditor flagged as Critical |

When in doubt, use `high` effort (or `max`). There is no reason to economize on reasoning effort for important results.

## How to prompt Gemini well

Gemini is non-interactive in these scripts — it gets one prompt and returns one response. The quality of its output depends entirely on the quality of your prompt. **Do the prep work before calling any script.**

### For verify and write modes (scripts handle the prompt, but you choose what to extract)

The scripts construct the prompt from extracted content. Your job is to give the right pattern so it extracts the right block. If the proposition references definitions or equations from elsewhere in the paper, the script grabs referenced equations automatically, but it may miss context. When verifying a hard proof:

1. Check that the extracted block includes everything Gemini needs (run `extract_block.py` first to see what it pulls)
2. If critical context is missing, use explore mode instead and construct the full prompt manually

### For explore mode (you write the prompt)

This is where prompt quality matters most. Before calling `explore.py`:

1. **State the exact claim.** Not "check the concavity" but "Prove or disprove: V(τ) is strictly concave in τ for all τ > 0, where x*(τ) is the unique fixed point of x = g(τ, x) with g defined by [equation]."
2. **Define all notation.** Gemini doesn't know your paper. Spell out every variable, its domain, and its economic meaning. "where τ > 0 is the tax rate, x*(τ) is the equilibrium effort level, σ² > 0 is the noise variance, γ ∈ (0,1) is risk aversion."
3. **Say what's been tried and failed.** "Direct computation of V''(τ) via the chain rule produces a rational function whose sign depends on parameter ratios. The Hessian approach doesn't simplify because the implicit function has a non-separable second derivative."
4. **Ask for specific strategies.** "Try: (a) change of variables to make the composition separable, (b) show the composition of concave functions is concave under the monotonicity conditions that hold here, (c) find a counterexample in the region γ > 0.5, σ² < 1."
5. **Demand rigor.** "Prove every step. If you claim a function is concave, compute the second derivative and show it's negative. If you claim a counterexample, give specific parameter values and verify numerically. Do not hand-wave."

### Example: good vs. bad explore prompts

**Bad:** "Is the value function concave?"

**Good:** "Consider V(τ) = u(c*(τ)) - ψ·x*(τ)², where c*(τ) = f(x*(τ)) - τ·x*(τ) and x*(τ) solves the fixed point x = h(τ, x) with h(τ,x) = (1-τ)f'⁻¹(ψx/(1-τ)). All parameters strictly positive, f strictly concave with f(0)=0, f'(0)=∞, f'(∞)=0. Prove or disprove: V is strictly concave in τ on (0,1). If not globally concave, find the tightest sufficient condition. Approaches tried: direct Hessian (doesn't simplify due to implicit function composition), perturbation around τ=0 (works locally). Try: envelope theorem approach, monotone comparative statics, or counterexample search over standard CES production functions."

The difference: the good prompt gives Gemini everything it needs to work independently — definitions, parameter domains, what's been tried, what to try next, and the standard of rigor expected.

### General rules for prompting Gemini

- **Be explicit about rigor.** Say "prove every step" or "show all algebra." Gemini will hand-wave if you let it.
- **Include parameter domains.** Gemini needs to know whether parameters are positive, bounded, in (0,1), etc.
- **State the standard of proof.** "A valid proof must handle all boundary cases" or "a counterexample must give specific numerical parameter values."
- **Ask for multiple strategies when exploring.** Gemini may fail with one approach but succeed with another.
- **Pipe content inline; do not have Gemini read files itself.** On a properly configured host Gemini *can* read files in the workspace, but reading from inside the sandbox is fragile. Paste the content into the prompt yourself.

## Mode 1: Verify a proof

Check whether a proof is correct step by step.

```bash
# Basic usage — extract block by pattern, verify at medium effort
python3 .agents/scripts/gemini_math/verify.py paper/sections/model.tex "Theorem 1"

# Hard proof — use high effort
python3 .agents/scripts/gemini_math/verify.py paper/sections/model.tex "prop:concavity" high

# Custom output directory
python3 .agents/scripts/gemini_math/verify.py paper/sections/model.tex "Lemma 3" high output/gemini_audits
```

The script extracts the proposition + proof + referenced equations automatically. Result saved to `output/gemini_audits/`.

**After running:** Read the output. For each FAIL finding, check whether it's a real error or a false positive. Report only confirmed errors.

## Mode 2: Write a proof

Ask Gemini to write a complete proof of a stated result.

```bash
# From inline theorem statement
python3 .agents/scripts/gemini_math/write.py "Prove: the equilibrium is unique for all parameter values satisfying Assumption 1" high

# From a file containing the theorem
python3 .agents/scripts/gemini_math/write.py theorem_statement.tex high

# From specific lines of a file
python3 .agents/scripts/gemini_math/write.py paper/model.tex:200-210 high
```

Result saved to `output/gemini_proofs/`.

**After running:** Do not blindly paste the proof into the paper. Verify every step. Run Mode 1 (verify) on Gemini's own proof. Gemini may produce a proof that looks complete but has a subtle gap.

## Mode 3: Explore a conjecture

Investigate whether a claim is true, find conditions, construct counterexamples.

```bash
# Plain question
python3 .agents/scripts/gemini_math/explore.py "Is V(τ) globally concave for all γ > 0, or can it have multiple local maxima?" high

# With context file (definitions, notation, setup)
python3 .agents/scripts/gemini_math/explore.py "Under what conditions on risk aversion and noise variance is the equilibrium unique?" paper/model.tex high
```

Result saved to `output/gemini_explorations/`.

**This is the most valuable mode for the pipeline.** When a proof attempt fails and you're unsure whether the result is even true, exploration can:
- Find a counterexample (→ characterize the boundary instead)
- Find a sufficient condition (→ prove under that condition)
- Suggest a proof strategy you haven't tried
- Confirm the result is likely true but hard to prove (→ try harder, or restrict the parameter space)

## Dual audit pattern

For maximum confidence on critical results, run Gemini AND an independent validation agent in parallel:

```bash
# Gemini math audit
python3 .agents/scripts/gemini_math/verify.py paper/model.tex "Proposition 3" high

# Independent verification agent (runs separately as an agent)
```

- Both PASS → high confidence
- Both FAIL on same step → real error
- Disagreement → investigate the specific step manually

## Output locations

| Mode | Default output directory |
|------|------------------------|
| Verify | `output/gemini_audits/` |
| Write | `output/gemini_proofs/` |
| Explore | `output/gemini_explorations/` |

## Runtime behavior and output capture

Hard proofs at `high` effort routinely run 1–5 minutes; do not assume a hang. Gemini reasoning traces are returned as part of the thinking process, and the final answer streams once reasoning completes.

**What gets saved to disk:** only the final markdown answer, in the designated output directories.

**To capture the full session** (including stderr logging and stdout), pipe the script output through `tee`:

```bash
python3 .agents/scripts/gemini_math/verify.py paper/sections/model.tex "Proposition 7" high 2>&1 | tee output/gemini_logs/prop7.log
```

## Sandbox model

When running within the Antigravity sandbox environment:
- **Write access** is restricted to the workspace directory. Scripts default to outputting under the project root (`output/`). Attempts to write to external system paths will fail.
- **Network access** to the Google Gemini API endpoint must be enabled for the scripts to complete execution.
- **Shell + Python available.** Standard utilities (`python3`, `pip`, etc.) are accessible.
- **No external dependencies block.** The Python scripts use standard HTTP requests or the Gemini API SDK, and they pre-extract file content using internal Python libraries rather than running external tools. They work identically regardless of sandbox shell confinement, as long as network access is permitted.

