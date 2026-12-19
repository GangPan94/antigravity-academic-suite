# GEMINI.md -- Academic Project Development with Antigravity

<!-- HOW TO USE: Replace [BRACKETED PLACEHOLDERS] with your project info.
     Customize Beamer environments and CSS classes for your theme.
     Keep this file under ~150 lines — Antigravity loads it every session.
     See the full guide at https://gangpan94.github.io/antigravity-guide/. -->

**Project:** [YOUR PROJECT NAME]
**Institution:** [YOUR INSTITUTION]
**Branch:** main

---

## Scope Discipline

**Do exactly what was asked — nothing adjacent.** Do not add README files, build scripts,
`.gitignore` edits, helper utilities, or extra tooling that was not requested. If an addition
looks valuable, **list it as a suggestion at the end** and let the user decide.

**Before adding anything not named in the request, ask.** One line is cheaper than a revert.

---

## Core Principles

- **Plan first** -- enter plan mode before non-trivial tasks; save plans to `quality_reports/plans/`
- **Verify after** -- when a task changes a `.tex`, `.qmd`, or `.R` file, compile or render it and confirm the output before reporting done
- **Single source of truth** -- Beamer `.tex` is authoritative; Quarto `.qmd` derives from it
- **Quality gates** -- nothing ships below 80/100
- **Durable memory** -- save reusable `[LEARN:category] wrong → right` lessons to [MEMORY.md](MEMORY.md), work records to [quality_reports/](quality_reports/), and tracked defects/decisions to GitHub issues per [`issue-ledger.md`](.agents/rules/issue-ledger.md).

**How we verify** — the references and rules that carry the verification discipline:

- [`verification-ladder.md`](.agents/references/verification-ladder.md) — the seven rungs, from *qualify the checker* to the external oracle, and how the review loop converges.
- [`external-oracle-process.md`](.agents/references/external-oracle-process.md) — running an independent frontier-model referee and adjudicating what it returns.
- [`provenance-and-ground-truth.md`](.agents/references/provenance-and-ground-truth.md) — naming and pinning your oracles, classifying divergence, and the clean-room boundary.
- [`review-fencing.md`](.agents/rules/review-fencing.md) — reviewer independence is a property of the environment, not an instruction: a neutral copy outside the checkout, prior verdicts withheld, and the answer keys the repo already commits fenced off.
- [`release-engineering.md`](.agents/references/release-engineering.md) — shipping research software: message and silent-resolution censuses, frozen feature matrices for ports, hash-claimed inherited tests, and downstream consumers pinned by commit SHA.

**How we write** — [`writing-with-ai.md`](.agents/rules/writing-with-ai.md): internal vs external-facing documents, why a model cannot make its own output stop reading as model output, and the human-readable standard for anything with your name on it.

**Theory work** — [`theory-proving.md`](.agents/references/theory-proving.md): proof contracts, portfolio search with isolated explorers, counterexample-hunting your own lemmas, adversarial audits, and the rule that an AI-generated proof is a claim, not a theorem.

**The laws** — [`research-agent-laws.md`](.agents/references/research-agent-laws.md): 21 laws for running agents on research infrastructure, each paid for by a real incident.

Nothing clears work until it has a row in [`quality_reports/qualification/LEDGER.md`](quality_reports/qualification/LEDGER.md) — run [`/vaccinate`](.agents/skills/vaccinate/SKILL.md) to put one there.

---

## Non-Obvious Folders

- `Preambles/header.tex` & `Bibliography_base.bib` — shared LaTeX preamble and centralized bibliography.
- `docs/` — auto-generated GitHub Pages output; `output/` — code-generated tables, figures, and logs.
- `explorations/` — scratch research sandbox (never treated as main); `quality_reports/` — plans, session logs, merge reports, and qualification ledger.
- `master_supporting_docs/` — reference papers and source decks.

---

## Commands

```bash
# LaTeX (3-pass, XeLaTeX only)
cd Slides && TEXINPUTS=../Preambles:$TEXINPUTS xelatex -interaction=nonstopmode file.tex
BIBINPUTS=..:$BIBINPUTS bibtex file
TEXINPUTS=../Preambles:$TEXINPUTS xelatex -interaction=nonstopmode file.tex
TEXINPUTS=../Preambles:$TEXINPUTS xelatex -interaction=nonstopmode file.tex

# Deploy Quarto to GitHub Pages
./scripts/sync_to_docs.sh LectureN

# Quality score
python3 scripts/quality_score.py Quarto/file.qmd

# Palette sync (LaTeX ↔ SCSS)
./scripts/check-palette-sync.sh

# Surface-count sync & skill integrity
./scripts/check-surface-sync.sh

# Backtest: full repo consistency suite
./scripts/backtest.sh
```

**Palette contract:** color names in `Preambles/header.tex` must match SCSS variables in `Quarto/theme-template.scss`. See [`Preambles/README.md`](Preambles/README.md).

---

## Quality Thresholds & Skills

- **Scores (advisory):** `80` commit, `90` PR, `95` excellence (see `.agents/rules/quality-gates.md`). Enforced by `/commit` and — once `./scripts/install-hooks.sh` is run — by `.githooks/pre-commit`, which runs `./scripts/backtest.sh` plus the ≥80 quality gate on every commit (bypass sparingly with `SKIP_QUALITY_GATE=1` or `--no-verify`).
- **Skills index:** The complete catalog of workspace skills lives in [README.md](README.md#skills-agentsskills); invoke any skill by `/<name>` or inspect active skills with `/skills`.

---

<!-- CUSTOMIZE: Replace placeholder rows ([your-env], [.your-class]) with your own.
     Delete the rows marked "(example — delete)" once you've added yours. -->

## Beamer Custom Environments

| Environment | Effect | Use Case |
| --- | --- | --- |
| `[your-env]` | [Description] | [When to use] |
| `keybox` | Gold background box | Key points *(example — delete)* |
| `definitionbox[Title]` | Blue-bordered titled box | Formal definitions *(example — delete)* |

## Quarto CSS Classes

| Class | Effect | Use Case |
| --- | --- | --- |
| `[.your-class]` | [Description] | [When to use] |
| `.smaller` | 85% font | Dense content *(example — delete)* |
| `.positive` | Green bold | Good annotations *(example — delete)* |

---

## Current Project State

| Lecture | Beamer | Quarto | Key Content |
| --- | --- | --- | --- |
| HelloWorld *(sample — delete when ready)* | `HelloWorld.tex` | `HelloWorld.qmd` | Minimal deck to verify setup |
| 1: [Topic] | `Lecture01_Topic.tex` | `Lecture1_Topic.qmd` | [Brief description] |
