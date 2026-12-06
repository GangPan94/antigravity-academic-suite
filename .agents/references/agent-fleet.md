# Agent Fleet Manifest

The 24 specialist subagents, what each is for, the model tier it runs at ([`model-routing.md`](../rules/model-routing.md)), and which skill dispatches it. This makes the fleet legible — when a fan-out skill picks a lens, this is the roster it picks from. Reviewers are **read-only** (they report `FINDING`s per [`orchestration-schemas.md`](orchestration-schemas.md)); only the fixer edits files.

> **Keep this in sync** with `.agents/agents/*.md` frontmatter (`model:` / `effort:`) and with `model-routing.md`. The surface-sync gate counts agents; it does not yet diff this table row-for-row, so update it when you add or retier an agent. (It is a `references/` file, so it is not itself counted as an agent.)

## High-judgment tier — `Orchestrator (Carbon)` (`gemini-4-carbon`) tier

A wrong "looks fine" from one of these is expensive (a desk-reject, a hallucinated citation, a biased estimator shipped). Never demote to save cost ([`model-routing.md`](../rules/model-routing.md) anti-pattern). Use `Orchestrator (Carbon)` for session-level orchestration (pairing Gemini 4 Carbon planning with Gemini 4 Hydrogen execution instead of running pure Carbon sessions) and pin subagent frontmatter to `model: pro` (`effort: high` on the four gate agents; `effort: medium` on the specialist reviewers below).

| Agent | Frontmatter | Role | Read/Write | Disposition-aware | Dispatched by |
|---|---|---|---|---|---|
| `editor` | `model: pro`, `effort: high` | Desk review, referee selection, editorial synthesis | read-only | selects referee dispositions | `/review-paper --peer` / `--variance` |
| `domain-referee` | `model: pro`, `effort: high` | Substance referee (contribution, positioning, external validity) | read-only | yes (6-way taxonomy) | `/review-paper --peer` |
| `methods-referee` | `model: pro`, `effort: high` | Methodology referee (paper-type-aware identification/inference) | read-only | yes (6-way taxonomy) | `/review-paper --peer` |
| `claim-verifier` | `model: pro`, `effort: high` | Fresh-context CoVe verifier (citations, numbers, novelty) | read-only | no | `/verify-claims`, post-flight in `/lit-review` · `/research-ideation` · `/respond-to-referees` · `/review-paper --peer`; hallucination gate |
| `domain-reviewer` | `model: pro`, `effort: medium` | Field-specific substance review of a deck or a manuscript section (5 lenses; **template — customize**) | read-only | no | `/slide-excellence`, `/seven-pass-review` (methods lens) |
| `quarto-critic` | `model: pro`, `effort: medium` | Adversarial Beamer↔Quarto parity critic | read-only | no | `/qa-quarto`, `/slide-excellence` (parity) |
| `tikz-reviewer` | `model: pro`, `effort: medium` | Measurement-based TikZ collision/aesthetic audit | read-only | no | `/slide-excellence` (if TikZ), `/extract-tikz`, `/new-diagram` |
| `sim-reviewer` | `model: pro`, `effort: medium` | Monte Carlo review (DGP/estimand, MCSE, coverage-vs-truth) | read-only | no | `/simulation-study` |
| `verifier` | `model: pro`, `effort: medium` | End-to-end compile/render/deploy verification gate | read-only | no | `/commit` |

## Review / critique tier — `Gemini 4 Neon (High)` (`gemini-4-neon-high`) tier, `model: pro`, `effort: high`

| Agent | Role | Read/Write | Dispatched by |
|---|---|---|---|
| `r-reviewer` | R code quality, reproducibility, idioms | read-only | `/review-r`, `/slide-excellence` (if R), `/data-analysis` |
| `r-package-reviewer` | R package CRAN-readiness (DESCRIPTION/NAMESPACE/roxygen/testthat/policy) | read-only | `/r-package-check` |
| `slide-auditor` | Visual layout audit (overflow, font, spacing) | read-only | `/slide-excellence` (`/visual-audit` runs the same checks inline) |
| `proofreader` | Grammar, typos, overflow, terminology | read-only | `/proofread`, `/slide-excellence`, `/seven-pass-review` (prose lens) |
| `pedagogy-reviewer` | Narrative arc, prerequisites, worked examples, notation, pacing | read-only | `/pedagogy-review`, `/slide-excellence` |
| `humanize-auditor` | AI-voice tell detection (10 categories) | read-only | `/humanize` |

## Apply / translate tier — `Gemini 4 Neon (Medium)` (`gemini-4-neon-medium`) tier, `model: pro`, `effort: medium`

| Agent | Frontmatter | Role | Read/Write | Dispatched by |
|---|---|---|---|---|
| `beamer-translator` | `model: pro`, `effort: medium` | Beamer→Quarto slide-by-slide translation | **writes** | `/translate-to-quarto` |

*(Note: `quarto-fixer` applies deterministic diffs produced by `quarto-critic`, so it is routed to the mechanical `Gemini 4 Hydrogen (Medium)` tier below.)*

## Mechanical / voting tier — `Gemini 4 Hydrogen (Medium)` (`gemini-4-hydrogen-medium`) tier, `model: flash`, `effort: medium`

Hydrogen is never run below `medium` effort (`low` is disallowed).

| Agent | Frontmatter | Role | Read/Write | Dispatched by |
|---|---|---|---|---|
| `quarto-fixer` | `model: flash`, `effort: medium` | Applies `quarto-critic`'s diffs, re-renders, verifies | **writes** | `/qa-quarto` |
| `promote-memory-council` | `model: flash`, `effort: medium` | Five-critic vote on `[LEARN]` promotion (generality/staleness/redundancy/evidence/format) | read-only | `/promote-memory` |

## Co-math Theoretical Proof tier — `Orchestrator (Carbon)` / `Gemini 4 Neon (High)` (`effort: high`)

| Agent | Frontmatter | Role | Read/Write | Dispatched by |
|---|---|---|---|---|
| `project-coordinator` | `model: pro`, `effort: high` | Spawns, steers, and coordinates theoretical workstreams | read-write | `/co-math-init` |
| `literature-reviewer` | `model: flash`, `effort: medium` | Conducts verified literature reviews and fetches papers (`Gemini 4 Hydrogen (Medium)`) | read-only | `project-coordinator` |
| `prover` | `model: pro`, `effort: high` | Drafts mathematical proofs under strict no-handwaving constraints | read-write | `project-coordinator` |
| `coder` | `model: pro`, `effort: high` | Implements computational experiments and golden value verification | read-write | `project-coordinator` |
| `lean-prover` | `model: pro`, `effort: high` | Formalizes results and theorems in Lean 4 | read-write | `project-coordinator` |
| `paper-reviewer` | `model: pro`, `effort: high` | Gates workstream completion through adversarial correctness review | read-only | `project-coordinator` |

## The referee disposition taxonomy

Only the referees (`domain-referee`, `methods-referee`) and the `editor` that assigns them are disposition-aware. The 6-way taxonomy: **STRUCTURAL · CREDIBILITY · MEASUREMENT · POLICY · THEORY · SKEPTIC**. `--peer` samples 2; `--variance N` samples N (with replacement, ≥1 SKEPTIC when N≥3); `--stress` forces SKEPTIC×2. Dispositions are fixed in the `RUN_CONFIG` before launch (referees are forked and cannot be re-prompted mid-run).

## Cross-references

- [`.agents/rules/model-routing.md`](../rules/model-routing.md) — the tiering rationale + the do-not-demote anti-pattern.
- [`.agents/rules/orchestrator-protocol.md`](../rules/orchestrator-protocol.md) — how the fleet is fanned out, reduced, and judged.
- [`.agents/references/orchestration-schemas.md`](orchestration-schemas.md) — the `FINDING`/`SCORECARD` shape every reviewer returns.
