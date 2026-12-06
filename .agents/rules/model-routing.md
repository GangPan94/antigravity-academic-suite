---
paths:
  - ".agents/agents/**/*.md"
  - ".agents/skills/**/SKILL.md"
---

# Per-Agent Model Routing (architect/editor split)

**Match model tier to the cognitive demand of the work.** Reserve `Orchestrator (Carbon)` (`gemini-4-carbon`) for high-judgment and reasoning work; default review/critique to `Gemini 4 Neon (High)` (`gemini-4-neon-high`); route mechanical work to `Gemini 4 Hydrogen (Medium)` (`gemini-4-hydrogen-medium`). **Never use `Gemini 4 Hydrogen (Medium)` below `medium` effort.**

## The 70/20/10 routing pattern

| Share | Tier | Model ID (`swarm` / CLI) | Subagent Frontmatter | Use for |
|---:|---|---|---|---|
| ~70% | **Gemini 4 Hydrogen (Medium)** | `gemini-4-hydrogen-medium` | `model: flash`, `effort: medium` | Mechanical work — file renames, citation-format conversion, TikZ extraction, bib validation, proofread-fix application (`quarto-fixer`, `promote-memory-council`, `literature-reviewer`), simple grep / file lookups |
| ~20% | **Gemini 4 Neon (High)** | `gemini-4-neon-high` *(or `gemini-4-neon-medium`)* | `model: pro`, `effort: high` *(or `medium`)* | Review, critique, and translation — `r-reviewer`, `r-package-reviewer`, `slide-auditor`, `proofreader`, `pedagogy-reviewer`, `humanize-auditor`, `beamer-translator`, `coder`, `lean-prover` |
| ~10% | **Orchestrator (Carbon)** | `gemini-4-carbon` *(direct subagent fallback: `gemini-4-neon-high`)* | `model: pro`, `effort: high` *(or `medium`)* | High-judgment work — `editor`, `methods-referee`, `domain-referee`, `claim-verifier`, `quarto-critic`, `tikz-reviewer`, `domain-reviewer`, `sim-reviewer`, `verifier`, `project-coordinator`, `prover`, `paper-reviewer` |

Set per-agent via `model:` and `effort:` in the agent's YAML frontmatter (using Antigravity's subagent tier tokens `pro` / `flash` / `inherit`):

```yaml
---
name: editor
model: pro
effort: high
---
```

Set per-skill via `model:` or inherit default. For native `swarm` workers, pass the explicit model ID (`gemini-4-neon-high`, `gemini-4-hydrogen-medium`) or omit `model` to inherit the active session model (e.g., `Orchestrator (Carbon)`).

## Why Orchestrator (Carbon) instead of pure Carbon sessions (and the Hydrogen >= Medium floor)

- **Why `Orchestrator (Carbon)` over pure Carbon sessions:** Pure `Gemini 4 Carbon` sessions burn more quota and run slower than paired execution. `Orchestrator (Carbon)` (`gemini-4-carbon` planner + `Gemini 4 Hydrogen` executor) routes high-judgment read-only planning and gate decisions through Carbon while delegating execution turns to Hydrogen, achieving near-Carbon quality with ~24% less quota and ~19% faster completion. For direct subagent fan-outs where Orchestrator pairing is not used, `Gemini 4 Neon (High)` (`gemini-4-neon-high`) provides sustainable **daily-reset** high reasoning. <!-- model-allow -->
- **Hydrogen effort floor (`>= medium`):** Never drop `Gemini 4 Hydrogen (Medium)` below `medium` effort (`gemini-4-hydrogen-low` / `Gemini 4 Hydrogen (Low)` is disallowed). `Gemini 4 Hydrogen (Medium)` is the strict floor so mechanical edits, literature extraction, and council votes stay reliable without quality regressions. <!-- model-allow -->

## The effort axis (the first cost lever)

Model tier is the second cost lever; **effort is the first.** Every model runs at an effort level (`low / medium / high / xhigh`), and lowering effort on Pro/Neon is cheaper than dropping a tier — reach for it first (while respecting the `>= medium` floor on Hydrogen).

- **`Orchestrator (Carbon)` / `Gemini 4 Neon (High)` defaults to `high`** effort for deep reasoning and complex judgment.
- **Mechanical work (Hydrogen tier)** → **`medium` (strict floor)** or `high`; never `low`.
- **Review and judgment (Neon tier)** → `high` (default) or `medium` (apply/translate).
- **The hardest runs** (deep refactors, the toughest `/review-paper --peer`, hard proofs) → `xhigh` (supported on Neon and Hydrogen).

## Routing recipe per task type

### Mechanical (`Gemini 4 Hydrogen (Medium)`)

- **TikZ → SVG extraction** (`extract-tikz`'s execution agent).
- **Bib formatting / citation rewrites** (`validate-bib`'s mechanical fix path).
- **Quarto fixer applying critic's diff** (`quarto-fixer` — separate from `quarto-critic`).
- **Promote-memory five-critic council** (`promote-memory-council`).
- **Literature scanning & citation lookup** (`literature-reviewer`).
- **Proofread fix application** (when the fix is "replace X with Y" mechanically).
- **File rename / search-and-replace operations.**

### Review / critique (`Gemini 4 Neon (High)` / `Gemini 4 Neon (Medium)`)

- **R code & package review** (`r-reviewer`, `r-package-reviewer`).
- **Slide layout audit** (`slide-auditor`).
- **Proofread & pedagogy inspection** (`proofreader`, `pedagogy-reviewer`).
- **AI-voice audit** (`humanize-auditor`).
- **Beamer ↔ Quarto translation** (`beamer-translator`, at `medium` effort).
- **Computational experiments & formalization** (`coder`, `lean-prover`).

### High-judgment (`Orchestrator (Carbon)`)

- **Editor for `/review-paper --peer`** (`editor`).
- **Both referee agents** (`domain-referee`, `methods-referee`).
- **Claim verifier in fresh-context mode** (`claim-verifier`).
- **Quarto critic** (`quarto-critic`) — adversarial parity QA.
- **TikZ reviewer** (`tikz-reviewer`) — spatial reasoning and layout validation.
- **Domain & simulation reviewers** (`domain-reviewer`, `sim-reviewer`).
- **Verifier** (`verifier`) when gating non-trivial commits.
- **Co-math orchestration, proving & gating** (`project-coordinator`, `prover`, `paper-reviewer`).

## Cross-references

- [`.agents/rules/cross-artifact-review.md`](cross-artifact-review.md) — paper ↔ code dependency graph.
- [`.agents/rules/post-flight-verification.md`](post-flight-verification.md) — CoVe / forked verifier.
