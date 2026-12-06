# Feature Discovery Catalog Tiers & Stack Mapping

Used by `scripts/discovery_engine.py` and `/discover-features` to prioritize unexplored or backstage-triggered skills for a user's `/onboard` profile. Every skill in `.agents/skills/*/SKILL.md` is discovered dynamically on disk; unlisted skills default to **Tier 3** (`general` / domain utility).

---

## Adoption Tiers

### Tier 1 — High-Leverage Core
Core workflow, quality, verification, and flagship domain skills with the highest immediate payoff:

- **Meta / Workflow:** `checkpoint`, `compress-session`, `commit`, `learn`, `promote-memory`, `issues`, `context-status`, `permission-check`
- **Research Design & Literature:** `interview-me`, `lit-review`, `research-ideation`
- **Empirical / Analysis:** `data-analysis`, `diagnose`, `challenge`, `review-r`, `audit-reproducibility`, `r-package-check`
- **Writing & Peer Review:** `review-paper`, `humanize`, `verify-claims`, `validate-bib`, `blast-radius`
- **Slides & Teaching:** `create-lecture`, `compile-latex`, `proofread`, `qa-quarto`, `slide-excellence`
- **Theory / Math:** `math-proof`

### Tier 2 — Specialized & Intermediate
Deeper adversarial review, econometrics/finance craft, dissemination, and verification tools:

- **Verification & Rigor:** `seven-pass-review`, `oracle-review`, `differential-audit`, `credible-claims`, `adjudicate-review`, `deep-audit`, `vaccinate`, `verify-artifact`
- **Empirical & Replication:** `preregister`, `power-analysis`, `simulation-study`, `replication-package`, `capture-environment`, `disclosure-check`, `r-econometrics`, `pyfixest`, `stata-replication`, `wrds`, `sec-edgar`
- **Economics / Finance Writing & Slides:** `econ-write`, `econ-humanizer`, `econ-referee`, `econ-slides`, `econ-visualization`, `respond-to-referees`, `submission-disclosures`, `voice-profile`, `paper-pdf`, `paper-2-acfin-web`
- **Slides, Diagrams & Teaching:** `pedagogy-review`, `devils-advocate`, `visual-audit`, `new-diagram`, `extract-tikz`, `translate-to-quarto`, `deploy`, `teach-from-paper`, `scaffold-exercises`, `syllabus`, `respond-to-eval`
- **Theory & Math:** `co-math-init`, `co-math-status`, `gemini-math`, `codex-math`, `proof-readability`, `latex-econ-model`
- **Grants & Collaboration:** `grant-proposal`, `data-management-plan`, `coauthor-brief`, `triage-inbox`

### Tier 3 — Domain Libraries & Utilities
Everything else in `.agents/skills/` (Python data/ML stack such as `polars`, `dask`, `pymc-bayesian-modeling`, `scikit-learn`, `shap`, `statsmodels`, `seaborn`, `plotly`, `matplotlib`, `geopandas`, `networkx`, `umap-learn`, `aeon`, `sympy`; Stata modules; document toolkits `doc`, `docx`, `pdf`, `pptx`, `xlsx`, `markitdown`; API/web tools `openalex-api`, `api-data-fetcher`, `datacommons-client`, `research-lookup`, `web-scrape`; career/other templates).

---

## Onboarding Archetype & Toolchain Mapping

- **Multi-Project Research Hub** → `meta-workflow`, `research-design`, `writing-review`, `verification-rigor`, plus active toolchain categories.
- **Empirical Research Paper** → `empirical`, `writing-review`, `verification-rigor`, `meta-workflow`, plus active languages (`r` / `python` / `stata` / `finance-accounting`).
- **Course & Lecture Slides** → `slides`, `teaching`, `writing-review`, `meta-workflow`.
- **Theoretical / Mathematical Paper** → `theory-math`, `writing-review`, `verification-rigor`, `meta-workflow`.
- **Statistical Software / R Package Development** → `r`, `verification-rigor`, `meta-workflow`, `empirical`.

Toolchain selections from `/onboard` add matching tags directly (`LaTeX / Beamer` → `slides` + `latex`, `Quarto / RevealJS` → `quarto`, `R` → `r`, `Python` → `python`, `Stata` → `stata`, `WRDS / SEC EDGAR` → `finance-accounting`, `Lean 4` → `theory-math`).

---

## Companion Agents & Rules (Surfaced Inline)

When spotlighting a skill below, mention its key backstage companions inline so users see how the layers connect:

- `review-paper` → agents `editor`, `domain-referee`, `methods-referee`
- `seven-pass-review` → 7 fresh-context passes + `adjudicate-review`
- `qa-quarto` → agents `quarto-critic`, `quarto-fixer` + `scripts/slide-qa.py`
- `slide-excellence` → agents `slide-auditor`, `pedagogy-reviewer`, `proofreader`
- `verify-claims` → agent `claim-verifier` (Chain-of-Verification)
- `humanize` → agent `humanize-auditor` + rule `.agents/rules/writing-with-ai.md`
- `new-diagram` → agent `tikz-reviewer`
- `review-r` → agent `r-reviewer`
- `simulation-study` → agent `sim-reviewer`
- `r-package-check` → agent `r-package-reviewer`
- `co-math-init` → agents `project-coordinator`, `prover`, `coder`, `literature-reviewer`, `lean-prover` + `.agents/hooks/paper-tex-guard.py`
- `audit-reproducibility` → hook `.agents/hooks/claim-reconcile.py`
- `promote-memory` → agent `promote-memory-council` + rule `.agents/rules/meta-governance.md`
- `checkpoint` / `compress-session` → hook `.agents/hooks/session-handoff.py`
