# Antigravity Academic Workflow Suite

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Changelog](https://img.shields.io/badge/See-CHANGELOG-blue.svg)](CHANGELOG.md)
[![Contributing](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](.github/CONTRIBUTING.md)

> **Production-Grade Academic Agent Harness.** An integrated multi-agent environment for empirical and theoretical academic research — featuring **141 modular skills**, **24 specialized agents**, **38 rule engines**, **19 lifecycle hooks**, and native **WRDS MCP server** integration.

A ready-to-fork foundation for AI-assisted academic research. You describe what you want — from empirical econometric estimation, SEC EDGAR filing extraction, and WRDS database queries to Lean 4 theorem proving, Cochrane-style paper writing, and 7-pass adversarial peer review — and Antigravity plans the approach, orchestrates specialized agents, verifies quality gates, and presents journal-ready deliverables.

---

## Quick Start (5–10 minutes, plus ~30 min for first-time installs)

> **Before you start:** Antigravity + git are the minimum. To run the included `HelloWorld` demos end-to-end you also need XeLaTeX (Beamer sample) and Quarto (Quarto sample). R and the GitHub CLI are recommended. Python 3 is used by internal validation scripts and is pre-installed on macOS/Linux. Full list in [Prerequisites](#prerequisites) below. Fastest path: clone the repo, open it in Antigravity, and run `/onboard` — it runs `./scripts/validate-setup.sh` automatically and reports what is missing for your chosen stack.
>
> **Only need Python/R/markdown?** You don't need XeLaTeX or Quarto. The agents, rules, skills, and orchestration patterns work for any text/code artifact. Skip the `HelloWorld` demos and head straight to `/data-analysis`, `/review-paper`, `/lit-review`, or `/review-r`.
>
> **Session 2 onwards:** [MEMORY.md](MEMORY.md) (committed) collects generic `[LEARN]` entries shared across sessions; `.agents/state/personal-memory.md` (gitignored) is for machine-specific notes.

### 1. Fork & Clone

```bash
# Fork this repo on GitHub (click "Fork" on the repo page), then:
git clone https://github.com/YOUR_USERNAME/antigravity-academic-suite.git my-project
cd my-project
```

Replace `YOUR_USERNAME` with your GitHub username. *(Recommended on GitHub: enable branch protection on `main` requiring pull requests and the `backtest` CI check so server-side rules back up the local `git-guardrails` and `pr-merge-guard` hooks.)*

### 2. Start Antigravity and Run `/onboard` (or Paste the Starter Prompt)

```bash
antigravity
```

**Using VS Code?** Open the Antigravity panel instead — everything works the same.

> **Avoid prompt fatigue.** Out of the box, Antigravity's default **Auto** permission preset (paired with its terminal sandbox) handles routine workspace reads, edits, and sandboxed commands without constant prompting, while this repository's committed `.agents/hooks.json` guards (`git-guardrails`, `secret-file-guard`, `dirty-tree-guard`, `root-of-trust-guard`, `issue-guard`, `pr-merge-guard`) block destructive git, direct `main` commits/pushes, and plaintext secret reads automatically.

Then run the interactive onboarding wizard:

```text
/onboard
```

`/onboard` walks you through a short structured + conversational interview (project archetype, discipline, active toolchain, notation/knowledge base seed, git hooks, and optional `/discover-features` routine digests) and updates `GEMINI.md`, `.agents/agents/domain-reviewer.md`, and `.agents/rules/knowledge-base-template.md` automatically.

Prefer a free-form prompt instead? Paste this starter prompt, filling in your project details:

> I am starting to work on **[PROJECT NAME]** in this repo. **[Describe your project in 2–3 sentences.]** I've set up the Antigravity academic workflow... Please read the configuration files and adapt them for my project. Enter plan mode and start.

**What this does:** Antigravity reads all the configuration files, fills in your project name, institution, and preferences, then enters contractor mode — planning, implementing, and (within the skill you invoke) running the review + verify loop. You approve the plan, invoke a skill, and the skill handles the rest within its scope.

> **Heavily adapting GEMINI.md for a non-academic project?** Antigravity's built-in `/init` command will re-derive a `GEMINI.md` from your codebase as a starting point. The pre-shipped GEMINI.md in this template already covers the academic setup — you only need `/init` if your fork diverges substantially (e.g., a Python/ML project that doesn't use LaTeX or Quarto).

### 3. Verify Your Setup

Before starting your research or teaching project, confirm your environment works (optional if you already ran `/onboard`):

```bash
./scripts/validate-setup.sh        # Checks XeLaTeX, Quarto, Python, R, git, etc.
```

If you plan to build Beamer or Quarto slides, you can also test the sample decks inside Antigravity:

```text
/compile-latex HelloWorld          # Compiles Slides/HelloWorld.tex to PDF
/deploy HelloWorld                 # Renders Quarto/HelloWorld.qmd to HTML
```

If both succeed (or if you don't need slide demos), delete `Slides/HelloWorld.tex` and `Quarto/HelloWorld.qmd` — or let `/onboard` remove them for you — and start on your real work.

### 4. Staying Up to Date (Fork Maintainers)

Forks automatically check upstream `GangPan94/antigravity-academic-suite` every 7 days on session startup (via `.agents/hooks/upstream-update-check.py`) and remind you once a day when newer template updates are available. Run `/sync-upstream --check` anytime to inspect updates, or `/sync-upstream` for a guided branch merge that preserves your customized `GEMINI.md`, `domain-reviewer.md`, `Preambles/header.tex`, `Quarto/theme-template.scss`, research/slide directories, and `/manage-skills` archives.

---

## How It Works

### Goal-first, gate-enforced

You don't craft a perfect prompt — you **state a goal and let the work loop toward it under gates**. Specialist agents do the labor; enforcing gates decide when it's good enough; you adjudicate the disagreements they surface. Three things make that trustworthy:

- **Real gates, not reminders.** A version-controlled pre-commit hook (run `./scripts/install-hooks.sh` once) runs the surface-sync + quality (≥80) checks on *every* commit — bypassing the skill no longer bypasses the review. A `git-guardrails` hook blocks destructive git (`reset --hard`, `clean -f`, `push --force`, `add -A`), and `dirty-tree-guard` blocks merges/pulls/rebases over uncommitted tracked changes; the review runtime re-checks any reviewer-introduced "fatal" finding before it counts.
- **A real orchestration runtime.** Reviews fan out to forked specialist agents, reduce over a shared finding schema, judge with a hallucination gate, and loop until dry — see [`orchestrator-protocol.md`](.agents/rules/orchestrator-protocol.md).
- **Ground truth as a process.** A mismatch isn't always a failure: a defensible, *named* alternative is recorded as `EXPLAINED` and carried into your response-to-referees, while genuine errors stay fail-closed.

This is **not** an autonomous daemon — the loop is always you- or skill-initiated, and you stay the auditor. Scheduled [Routines](.agents/references/scheduled-routines.md) handle recurring chores (nightly reproducibility, weekly lit-delta, inbox triage) and notify only when they find something.

### Contractor Mode

You describe a task. For complex or ambiguous requests, Antigravity first creates a requirements specification with MUST/SHOULD/MAY priorities and clarity status (CLEAR/ASSUMED/BLOCKED). You approve the spec, then Antigravity plans the approach and invokes the right skill (e.g. `/create-lecture`, `/qa-quarto`, `/review-paper --adversarial`). That skill implements the orchestrator runtime internally — implement, verify, review, fix, re-verify, score — and returns a summary when the work meets quality standards. Say "just do it" and it runs the full loop; commits still require an explicit `/commit` (which the pre-commit hook then gates).

### Specialized Agents

Instead of one general-purpose reviewer, 24 focused agents each check one dimension. A representative sample:

- **proofreader** — grammar/typos
- **slide-auditor** — visual layout
- **pedagogy-reviewer** — teaching quality
- **r-reviewer** — R code quality
- **domain-reviewer** — field-specific correctness, slides (template — customize for your field)
- **domain-referee** / **methods-referee** / **editor** — manuscript peer-review pipeline (`/review-paper --peer`)

Each is better at its narrow task than a generalist would be. The `/slide-excellence` skill runs the slide-review agents in parallel; `/review-paper --peer` runs the paper-review pipeline. The same pattern extends to any academic artifact — manuscripts, data pipelines, proposals.

### Adversarial QA

Two agents work in opposition: the **critic** reads both Beamer and Quarto and produces harsh findings. The **fixer** implements exactly what the critic found. They **loop until dry** — converging when a round surfaces no new issue (a 5-round cap is the fallback, not the primary stop). This catches errors that single-pass review misses.

### Quality Review

Every artifact gets a score (0–100). Scores below threshold halt the workflow and surface the findings — the user decides whether to fix or explicitly override:

- **80** — commit threshold
- **90** — PR threshold
- **95** — excellence (aspirational)

> **Framing honesty:** Thresholds are advisory at the harness level — the `/commit` skill runs quality checks and halts on failure. In addition, running `./scripts/install-hooks.sh` once installs a real pre-commit hook (`.githooks/pre-commit`) that runs the surface-sync + quality (≥80) gates on *every* commit, so bypassing the skill no longer bypasses the review. Opt out per-commit with `SKIP_QUALITY_GATE=1` or `git commit --no-verify`.

### Context Survival

Plans, specifications, and session logs survive auto-compression and session boundaries. The PreCompact hook saves a context snapshot before Antigravity's auto-compression triggers, ensuring critical decisions are never lost. MEMORY.md accumulates learning across sessions, so patterns discovered in one session inform future work.

For *forced* compression (long pipelines, mid-plan handoffs), `/compress-session` distils the conversation into a structured note — decisions, next actions, and **discarded-as-noise** — instead of letting auto-compaction truncate. `/promote-memory` periodically harvests generic learnings from gitignored personal-memory.md to committed MEMORY.md via a five-critic council.

### Verification Discipline

Multiple complementary verification layers run before submission:

- **`/verify-claims`** — Chain-of-Verification with a forked verifier that cannot self-confirm because it has never seen the draft. Includes HIGH/MED/LOW-WARN severity tiers; HIGH-WARN (fabricated citation, numerical contradiction) gate-refuses `/commit`.
- **`/audit-reproducibility`** — every numeric claim in the manuscript is cross-checked against the R or Stata script output that produced it, backed by `passport.yaml` (a per-paper YAML state file with PASS/FAIL/STALE/UNVERIFIED status per claim).
- **`/humanize`** — detect AI-voice tells (boilerplate transitions, hedging stacking, sycophancy) before submission. Read-only by design; auto-rewriting degrades quality.
- **`/review-paper --variance N`** — runs N referees with sampled dispositions and reports a **decision distribution**, not a point estimate. Motivated by AgentReview (ACL 2024) finding 37% of decisions vary purely from disposition sampling.

---

## The Guide

For a comprehensive walkthrough, read the **[full guide](https://gangpan94.github.io/antigravity-guide/)**.

It covers:
1. **Introduction: Why Agentic AI Matters for Scholars** — moving beyond chatbots, the AI tool ladder, fundamental agentic concepts, and the human scholar's role
2. **Getting Started** — desktop harness setup, project creation, importing established academic setups, companion tools, the starter prompt, and spec-first workflow
3. **Under the Hood: LLM Mechanics & Deterministic Grounding** — autoregressive next-token prediction, statelessness, Chain of Thought, tool grounding, and model selection
4. **The Context Window & Memory Architecture** — working memory, attention dilution, context pollution, the three-tier memory hierarchy, rule budgets, context caching, and multi-agent isolation
5. **The System Components** — `GEMINI.md`, path-scoped rules, skills, MCP servers & plugins, specialized agents, multi-model cost optimization, settings, permissions, and context survival
6. **The System in Action** — the runtime agentic loop, adversarial critic–fixer loops, Orchestrator mode vs. skill protocol, native multimodal vision, and the 80/90/95 quality gates
7. **Workflow Patterns** — meta-patterns (plan-first, orchestrator), slide creation & translation, replication-first coding, research pipelines, preregistration, and big-data out-of-core pipelines (SEC EDGAR, DuckDB, Polars)
8. **Collaborating and Integrating Research with GitHub** — managing verification debt, bounded commits and pull requests, GitHub Issues as shared memory, local LaTeX integration, and mixed-team handoffs
9. **Customizing for Your Domain** — adapting knowledge bases, domain reviewers, theme palettes, and creating domain-specific skills
- **Appendices** — *Academic AI Ecosystem & Acknowledgments* (curated directory of community setups and migration tools) and *File & Skill Reference* (complete inventory of agents, skills, rules, hooks, and troubleshooting FAQ)

### 2026 Features

The guide covers Antigravity's latest capabilities:

- **Model lineup** — Powered by Google's latest Gemini models (`Orchestrator (Carbon)`, `Gemini Neon (High)`, and `Gemini Helium (Medium)`), optimized for long-context academic reasoning (up to 1M+ tokens), multimodal analysis, and high-performance code/LaTeX execution.
- **Effort levels** — Configurable thinking effort levels (`low` / `medium` / `high`) to balance execution speed versus deep analytical reasoning during long research sessions.
- **`/goal <verifiable condition>`** — keep working across turns until a fast model confirms the condition holds. Pairs with `/commit` quality gates for verified-end-state runs.
- **`antigravity agents` dashboard** — single screen for parallel review work (`/review-paper --peer`, `/slide-excellence`).
- **Cost-Conscious Composition** — prompt-cache TTL (5-min default on API keys; **1-hour automatic on Antigravity subscriptions**), 70/20/10 model routing (`Gemini Helium (Medium)` / `Gemini Neon (High)` / `Orchestrator (Carbon)`), `/cost` + `/usage` monitoring.
- **Skill frontmatter** — `effort`, `context: fork`, `agent`, `hooks`, `disable-model-invocation`, `disallowed-tools` (the *actual* tool restriction — `allowed-tools` only pre-approves), `paths` (glob-scoped auto-activation), and dynamic content (`$ARGUMENTS`, `!command` syntax)
- **Permission modes** — Normal, Auto-accept, Plan, Auto (classifier-gated sandbox and approval mode), Bypass
- **Hook handler types** — command, prompt, and HTTP handlers with 20+ hook events; hooks see `effort.level` and `$ANTIGRAVITY_EFFORT`
- **Advanced agent configuration** — model, maxTurns, isolation, tool restrictions; `model-routing.md` rule codifies per-agent tier
- **Worktree base ref** — `worktree.baseRef` setting controls `fresh` (default; remote default-branch) vs `head` (local HEAD) for new worktrees
- **Built-in slash commands** — `/plan`, `/goal`, `/compact`, `/schedule`, `/browser`, `/learn`, `/boost`
- **Plugins** — `/discover-plugins` for third-party extensions

---

## Use Cases

| Academic Task | How This Workflow Helps |
|---------------|----------------------|
| Lecture slides (Beamer/Quarto) | Full creation, translation, multi-agent review, deployment |
| Research papers | Literature review, manuscript review, simulated peer review (`/review-paper --peer [journal]`), reviewer-disposition variance reporting (`--variance N`) |
| Data analysis | End-to-end R pipelines (`/data-analysis`) or Stata pipelines via `stata-mcp` (`/stata-replication`), replication verification, publication-ready output |
| Monte Carlo simulations | Reproducible simulation studies (`/simulation-study`) — parameterized DGP, estimator grid, bias/RMSE/coverage/size/power with Monte Carlo SEs, dedicated `sim-reviewer` review pass |
| Package development | R package release gate (`/r-package-check`) — `devtools::document()` + tests + `R CMD check --as-cran` + CRAN-policy triage + `r-package-reviewer` (Stata / Python checks on the roadmap) |
| Replication packages | AEA-compliant packaging, reproducibility audit trails, `passport.yaml` claims provenance |
| Presentations | Rhetoric of decks principles, visual audit, cognitive load review |
| Research proposals | Structured drafting with adversarial critique |
| Preregistration | OSF / AsPredicted / AEA RCT Registry-ready document (`/preregister --style`) — full workflow in Pattern 16 |
| Manuscript submission discipline | `/humanize` (detect AI voice), `/verify-claims` HIGH-WARN gate (block fabricated citations), reviewer-disposition variance |

**Disciplines preloaded:** Economics (top-5 journal profiles, R conventions) and Political Science (APSR / AJPS / JOP profiles, formal-theory + survey-experiment paper types, conjoint/`cjoint` conventions). Forkers extend for psych / sociology / public-health via journal profiles + paper types + discipline cards.

### One repo, many project types

This workflow is designed as a **single hub for an entire research program** — not one paper at a time. The same `GEMINI.md`, rules, agents, and quality gates serve courses and lectures, papers and referee reports, data analysis and replication packages, **Monte Carlo simulation studies** (`/simulation-study` + `sim-reviewer`), and the **R package release gate** (`/r-package-check` + `r-package-reviewer`). *On the roadmap:* Stata / Python package checks (SSC / PyPI) and personal-productivity workflows.

---

## What's Included

<details>
<summary><strong>24 agents, 141 skills, 38 rules, 19 hooks</strong> (click to expand)</summary>

### Agents (`.agents/agents/`)

<!-- surface-sync-table: agents -->
| Agent | What It Does |
|-------|-------------|
| `proofreader` | Grammar, typos, overflow, consistency review |
| `slide-auditor` | Visual layout audit (overflow, font consistency, spacing) |
| `pedagogy-reviewer` | 13-pattern pedagogical review (narrative arc, notation density, pacing) |
| `r-reviewer` | R code quality, reproducibility, and domain correctness |
| `tikz-reviewer` | Merciless TikZ diagram visual critique |
| `beamer-translator` | Beamer-to-Quarto translation specialist |
| `quarto-critic` | Adversarial QA comparing Quarto against Beamer benchmark |
| `quarto-fixer` | Implements fixes from the critic agent |
| `verifier` | End-to-end task completion verification |
| `domain-reviewer` | **Template** for your field-specific substance reviewer |
| `claim-verifier` | Chain-of-Verification fact-checker in a forked context |
| `editor` | Journal editor for `/review-paper --peer` (desk review + referee selection + synthesis) |
| `domain-referee` | Disposition-primed substance referee for `--peer` mode |
| `methods-referee` | Paper-type-aware methodology referee (6 paper types) |
| `humanize-auditor` | Read-only AI-voice auditor invoked by `/humanize` |
| `promote-memory-council` | Five-critic council for `[LEARN]` promotion to MEMORY.md |
| `sim-reviewer` | Monte Carlo simulation reviewer — DGP/estimand match, Monte Carlo SE, coverage-vs-truth, claims↔tables parity |
| `r-package-reviewer` | R package-source reviewer — DESCRIPTION/NAMESPACE hygiene, roxygen completeness, testthat coverage, CRAN-policy red flags |
| `project-coordinator` | Spawns, steers, and coordinates theoretical co-math workstreams |
| `literature-reviewer` | Conducts verified literature reviews and fetches papers |
| `prover` | Drafts mathematical proofs under strict no-handwaving constraints |
| `coder` | Implements computational experiments and golden value verification |
| `lean-prover` | Formalizes results and theorems in Lean 4 |
| `paper-reviewer` | Gates workstream completion through adversarial correctness review |

### Skills (`.agents/skills/`)

<!-- surface-sync-table: skills -->
| Skill | What It Does |
|-------|-------------|
| `/academic-letter-architect` | Use when writing recommendation letters, reference letters, or award nominations for students, postdocs,... |
| `/academic-paper-writer` | Draft economics papers with proper structure and academic style |
| `/adjudicate-review` | Turn an incoming set of findings — from an AI reviewer, a referee report, a code review, a linter, or a... |
| `/aeon` | This skill should be used for time series machine learning tasks including classification, regression,... |
| `/api-data-fetcher` | Fetch economic data from FRED, World Bank, and other APIs |
| `/audit-reproducibility` | Enforce the replication-protocol.md rule by cross-checking numeric claims in a manuscript against the... |
| `/beamer-presentation` | Create academic presentations in Beamer with professional themes |
| `/blast-radius` | Before and after changing anything shared — a function's return value, a signature, a schema, a label set,... |
| `/capture-environment` | Snapshot the computational environment for a replication package — detects the analysis stack (R / Stata /... |
| `/career-document-architect` | Use when writing or reviewing career documents including research statements, teaching statements,... |
| `/challenge` | Stress-test a finding against the choices you did not make. Enumerates the discrete forks a competent... |
| `/checkpoint` | Save a structured state snapshot before stopping or handing off. Captures the active plan, recent... |
| `/citation-management` | Comprehensive citation management for academic research. Search Google Scholar and PubMed for papers,... |
| `/co-math-init` | Initialize a new AI co-mathematician research project. Use when the user wants to start a new math... |
| `/co-math-status` | Render a compact status view of an AI co-mathematician research project — goals, active workstreams,... |
| `/coauthor-brief` | Generate a co-author / collaborator handoff brief for a multi-author, multi-machine project — summarizing... |
| `/codex-math` | OpenAI Codex (gpt-5.5) as an adversarial mathematical co-processor — verify, write, and explore modes for... |
| `/commit` | Commit the current work — runs the quality, consistency and passport gates, branches off main if needed,... |
| `/compile-latex` | Compile a Beamer LaTeX slide deck with XeLaTeX (3 passes + bibtex). Use when user says "compile", "build... |
| `/compress-session` | Distill the current conversation into a structured note (decisions made, open questions, file pointers... |
| `/context-status` | Show current context status and session health. Use to check how much context has been used, whether... |
| `/create-lecture` | Create a new Beamer lecture `.tex` from source papers and materials, with notation consistency checks and... |
| `/credible-claims` | Research-brief + claim-record discipline for delegated or AI-assisted research work. Use when starting any... |
| `/dask` | Distributed computing for larger-than-RAM pandas/NumPy workflows. Use when you need to scale existing... |
| `/data-analysis` | End-to-end R data analysis pipeline — exploration → cleaning → regression → publication-ready tables and... |
| `/data-management-plan` | Draft a funder-compliant Data Management Plan (NSF DMP, NIH DMS Policy 2023, ERC, Horizon Europe) by... |
| `/datacommons-client` | Work with Data Commons, a platform providing programmatic access to public statistical data from global... |
| `/deep-audit` | Comprehensive adversarial audit of a theory, proof, math/econ paper, codebase, or set of claims —... |
| `/deploy` | Render Quarto `.qmd` slides to HTML and sync to `docs/` for GitHub Pages. Use when user says "deploy",... |
| `/devils-advocate` | Adversarial 5-7 question challenge to a deck's pedagogical choices — ordering, prerequisites, cognitive... |
| `/diagnose` | Root-cause a failing or wrong empirical result with a disciplined reproduce → minimise → hypothesise →... |
| `/differential-audit` | Compare two implementations of the same thing — a port (R↔Python↔Stata), a reimplementation, a replication... |
| `/disclosure-check` | Pre-screen analysis outputs (tables, figures, logs) built on restricted or confidential data for... |
| `/discover-features` | Spotlight 2 unexplored or backstage-triggered skills matched to your project stack using a 4-state mastery model... |
| `/doc` | Use when the task involves reading, creating, or editing `.docx` documents, especially when formatting or... |
| `/econ-humanizer` | Remove AI writing patterns from academic economics, finance, and accounting prose. Enforces a clear,... |
| `/econ-humanizer-plus` | Supplements the econ-humanizer skill with a more exhaustive and specific rule set for eliminating... |
| `/econ-referee` | Pre-submission referee report for economics, finance, and accounting papers. Runs source-fidelity,... |
| `/econ-slides` | Turn an economics, finance, or accounting paper into a professional Beamer talk with honest numbers,... |
| `/econ-visualization` | Create publication-quality charts and graphs for economics papers. |
| `/econ-write` | Draft and revise economics, finance, and accounting papers using Cochrane/McCloskey/Shapiro-style craft:... |
| `/econ-writing-plus` | Supplements economic-writing, econ-humanizer, academic-paper-writer, research-grants, and referee-report... |
| `/exploratory-data-analysis` | Perform comprehensive exploratory data analysis on scientific data files across 200+ file formats. This... |
| `/extract-tikz` | Extract TikZ diagrams from Beamer `.tex` source, compile each to a standalone PDF, and convert to SVG with... |
| `/financial-text-nlp` | Measure sentiment and stance in financial and economic text — 10-K/10-Q MD&A, earnings calls, Fed/ECB... |
| `/gemini-math` | Gemini Pro (via Gemini API) as an adversarial mathematical co-processor — verify, write, and explore modes for hard... |
| `/geopandas` | Python library for working with geospatial vector data including shapefiles, GeoJSON, and GeoPackage... |
| `/grant-proposal` | Scaffold a research grant proposal (NSF, NIH, ERC, or foundation) by composing existing primitives — pulls... |
| `/humanize` | Read-only audit of `.tex`, `.qmd`, or `.md` text for AI-voice tells — boilerplate transitions ("Moreover",... |
| `/hypothesis-generation` | Structured hypothesis formulation from observations. Use when you have experimental observations or data... |
| `/interview-me` | Interactive interview that formalizes a fuzzy research idea into a structured spec (RQ, hypotheses,... |
| `/issues` | Keeps a project's to-do list and memory in GitHub issues — files each finding (from a review, an audit, or... |
| `/kinney-three-paragraphs` | Draft, critique, or reverse-engineer short What/Why/How research proposals (Kinney 2019) with Libby boxes, power checks, Stop Signs, and verified references |
| `/latex-econ-model` | Write and typeset economic models in LaTeX with proper notation |
| `/latex-posters` | Create professional research posters in LaTeX using beamerposter, tikzposter, or baposter. Support for... |
| `/latex-tables` | Generate publication-ready regression tables in LaTeX. |
| `/learn` | Extract reusable knowledge from the current session into a persistent skill. Use when you discover... |
| `/lit-review` | Structured literature search + synthesis with citation extraction, thematic clustering, and gap... |
| `/lit-review-assistant` | Search, summarize, and synthesize economics literature |
| `/literature-review` | Conduct comprehensive, systematic literature reviews using multiple academic databases (PubMed, arXiv,... |
| `/manage-skills` | Archive, restore, or permanently delete unused skills to debloat active context while automatically syncing pointers and gates |
| `/market-research-reports` | Generate comprehensive market research reports (50+ pages) in the style of top consulting firms (McKinsey,... |
| `/markitdown` | Convert files and office documents to Markdown. Supports PDF, DOCX, PPTX, XLSX, images (with OCR), audio... |
| `/math-proof` | Write clear, detailed mathematical proofs for academic papers. Use when |
| `/matplotlib` | Low-level plotting library for full customization. Use when you need fine-grained control over every plot... |
| `/networkx` | Comprehensive toolkit for creating, analyzing, and visualizing complex networks and graphs in Python. Use... |
| `/new-diagram` | Scaffold a new TikZ diagram from the snippet gallery with prevention rules pre-applied (explicit node... |
| `/new-skill` | Scaffold a new skill that follows this repo's conventions — interviews for purpose, trigger phrases, and... |
| `/notion-research-documentation` | Research across Notion and synthesize into structured documentation; use when gathering info from multiple... |
| `/onboard` | Interactive repository onboarding and project setup wizard — interviews the user via hybrid multiple-choice... |
| `/openalex-api` | Access and analyze OpenAlex scholarly metadata through the REST API, including works, authors,... |
| `/oracle-review` | Run an external frontier-model referee (Antigravity -> a different vendor's frontier model via the Oracle... |
| `/paper-2-acfin-web` | Convert accounting and finance papers into dissemination assets — interactive project websites, seminar... |
| `/paper-2-web` | This skill should be used when converting academic papers into promotional and presentation formats... |
| `/paper-pdf` | Parse an academic paper PDF into page text, page images, tables, figures, citations, and cross-references... |
| `/pedagogy-review` | Holistic pedagogical review of a lecture deck (`.qmd` or `.tex`). Checks narrative arc, prerequisite... |
| `/peer-review` | Structured manuscript/grant review with checklist-based evaluation. Use when writing formal peer reviews... |
| `/permission-check` | Diagnose why Antigravity is (or isn't) prompting for permission. By default reads only repo-local layers... |
| `/plotly` | Interactive visualization library. Use when you need hover info, zoom, pan, or web-embeddable charts. Best... |
| `/polars` | Fast in-memory DataFrame library for datasets that fit in RAM. Use when pandas is too slow but data still... |
| `/power-analysis` | Compute statistical power, required sample size, and minimum detectable effect (MDE) for a study design,... |
| `/preregister` | Draft a structured preregistration document (OSF, AsPredicted, or AEA RCT Registry style) from a research... |
| `/prompt-audit` | Audit Antigravity instruction files, rules, skills, subagent definitions, and LLM prompts for dated... |
| `/promote-memory` | Review candidate learnings in Antigravity's native auto memory... |
| `/proof-readability` | Improve the readability and exposition of mathematical proofs that are |
| `/proofread` | Read-only proofreading pass over lecture `.tex` or `.qmd` files. Checks grammar, typos, overflow,... |
| `/pyfixest` | Fast high-dimensional fixed-effects regression in Python with pyfixest (fixest-like syntax). Use for... |
| `/pymc-bayesian-modeling` | Bayesian modeling with PyMC. Build hierarchical models, MCMC (NUTS), variational inference, LOO/WAIC... |
| `/python-panel-data` | Panel data analysis with Python using linearmodels and pandas. |
| `/qa-quarto` | Adversarial Quarto-vs-Beamer parity QA. A critic agent compares the Quarto HTML render to the Beamer PDF... |
| `/r-econometrics` | Run IV, DiD, and RDD analyses in R with proper diagnostics |
| `/r-package-check` | Run the full R package release gate — regenerate docs, run the test suite, run R CMD check --as-cran, and... |
| `/replication-package` | Assemble a submission-ready replication package to the AEA Data and Code Availability Standard (DCAS) /... |
| `/research-ideation` | Generate structured research questions, testable hypotheses, and candidate empirical strategies from a... |
| `/research-lookup` | Look up current research information using Perplexity Sonar Pro Search or Sonar Reasoning Pro models... |
| `/respond-to-eval` | Turn student course evaluations (free-text + numeric) into an actionable teaching-improvement plan — the... |
| `/respond-to-referees` | Generate a structured response-to-referees document from a referee report and the revised manuscript. Maps... |
| `/review-paper` | Comprehensive manuscript review with three modes: single-pass (default), --adversarial critic-fixer loop,... |
| `/review-r` | Read-only R code review protocol for `.R` scripts. Checks code quality, reproducibility, domain... |
| `/scaffold-exercises` | Scaffold a graded problem set with sections, problems, worked solutions, and short "why this matters"... |
| `/scholar-evaluation` | Systematically evaluate scholarly work using the ScholarEval framework, providing structured assessment... |
| `/scientific-brainstorming` | Creative research ideation and exploration. Use for open-ended brainstorming sessions, exploring... |
| `/scientific-critical-thinking` | Evaluate scientific claims and evidence quality. Use for assessing experimental design validity,... |
| `/scientific-schematics` | Create publication-quality scientific diagrams using Nano Banana Pro AI with smart iterative refinement.... |
| `/scientific-slides` | Build slide decks and presentations for research talks. Use this for making PowerPoint slides, conference... |
| `/scientific-writing` | Core skill for the deep research and writing tool. Write scientific manuscripts in full paragraphs (never... |
| `/scikit-learn` | Machine learning in Python with scikit-learn. Use when working with supervised learning (classification,... |
| `/seaborn` | Statistical visualization with pandas integration. Use for quick exploration of distributions,... |
| `/sec-edgar` | Pull SEC EDGAR filings, XBRL financials, and Form 3/4/5 insider trades for accounting and finance... |
| `/seven-pass-review` | Mechanize Pattern 15 — the seven-pass adversarial review protocol for academic manuscripts. Spawns 7... |
| `/shap` | Model interpretability and explainability using SHAP (SHapley Additive exPlanations). Use this skill when... |
| `/simpy` | Process-based discrete-event simulation framework in Python. Use this skill when building simulations of... |
| `/simulation-study` | Scaffold and run a reproducible Monte Carlo simulation study in R — a declared assumption regime, a... |
| `/slide-excellence` | Multi-agent comprehensive slide review (visual + pedagogy + proofreading, plus TikZ / parity / substance... |
| `/stata` | Comprehensive Stata reference for writing correct .do files, data management, econometrics, causal... |
| `/stata-c-plugins` | Develop high-performance C/C++ plugins for Stata using the stplugin.h SDK. Use when the user asks to... |
| `/stata-data-cleaning` | Clean and transform messy data in Stata with reproducible workflows |
| `/stata-regression` | Run regression analyses in Stata with publication-ready output tables. |
| `/stata-replication` | End-to-end Stata replication pipeline — scaffolds numbered `.do` files in `scripts/stata/`, executes them... |
| `/statistical-analysis` | Guided statistical analysis with test selection and reporting. Use when you need help choosing appropriate... |
| `/statsmodels` | Statistical models library for Python. Use when you need specific model classes (OLS, GLM, mixed models,... |
| `/submission-disclosures` | Generate the submission-time disclosure block for a manuscript — the AI-use disclosure statement matched... |
| `/syllabus` | Build or restructure a course syllabus from a topic list or reading list — course description +... |
| `/sympy` | Use this skill when working with symbolic mathematics in Python. This skill should be used for symbolic... |
| `/sync-upstream` | Scan GangPan94/antigravity-academic-suite for upstream template updates and guide fork maintainers through a customization-safe sync... |
| `/teach-from-paper` | Turn a research paper into teaching materials — a lecture outline, the 3-5 results worth presenting (with... |
| `/translate-to-quarto` | Translate a Beamer `.tex` lecture to a Quarto RevealJS `.qmd` mirror. Multi-phase: TikZ extraction →... |
| `/triage-inbox` | Triage academic email and calendar (Gmail / Google Calendar via the session's MCP) into a prioritized... |
| `/umap-learn` | UMAP dimensionality reduction. Fast nonlinear manifold learning for 2D/3D visualization, clustering... |
| `/update-memory` | Reminds and assists the user in updating the MEMORY.md file with key decisions, milestones, and context to... |
| `/vaccinate` | Qualify a check before it is allowed to clear anything — prove it can detect the failure it is meant to... |
| `/vaex` | Use this skill for processing and analyzing large tabular datasets (billions of rows) that exceed... |
| `/validate-bib` | Validate bibliography entries against citations in all lecture files. Structural checks (missing/unused... |
| `/venue-templates` | Access comprehensive LaTeX templates, formatting requirements, and submission guidelines for major... |
| `/verify` | Run this repository's gates on the work about to be committed — the backtest suite, and the quality... |
| `/verify-artifact` | Prove that the file you are about to send, publish, or hand off IS the thing you mean — before it leaves... |
| `/verify-claims` | Run Chain-of-Verification (CoVe) on a draft or a block of text with factual claims. Spawns the... |
| `/visual-audit` | Adversarial visual-layout audit of a Quarto `.qmd` or Beamer `.tex` deck. Flags overflow, font... |
| `/voice-profile` | Extract a written voice profile from your own prior papers, then use it to keep new drafts sounding like... |
| `/web-scrape` | Web scraping skill for economists and applied researchers. Use this skill whenever the user wants to... |
| `/wrds` | This skill should be used when the user asks to "query WRDS", "access Compustat", "get CRSP data", "pull... |

### Research Workflow

| Feature | What It Does |
|---------|-------------|
| Exploration folder | Structured `explorations/` sandbox with graduate/archive lifecycle |
| Fast-track workflow | 60/100 quality threshold for rapid prototyping |
| Simplified orchestrator | implement → verify → score → done (no multi-round reviews) |
| Enhanced session logging | Structured tables for changes, decisions, verification |
| Merge-only reporting | Quality reports at merge time only |
| Math line-length exception | Long lines acceptable for documented formulas |
| Workflow quick reference | One-page cheat sheet at `.agents/WORKFLOW_QUICK_REF.md` |

### Rules (`.agents/rules/`)

Rules use path-scoped loading: **always-on** rules load every session; **path-scoped** rules load only when Antigravity works on matching files. Adherence degrades as instruction files grow (keep `GEMINI.md` concise and rules under 24 KB), so less is more.

**Always-on** (no `paths:` frontmatter — load every session):

| Rule | What It Enforces |
|------|-----------------|
| `plan-first-workflow` | Plan mode for non-trivial tasks + context preservation |
| `session-logging` | Three logging triggers: post-plan, incremental, end-of-session |
| `progress-reports` | GitHub as memory — issues as defect memory, `quality_reports/` as work memory, `MEMORY.md` as lesson memory |
| `repo-hygiene` | Scratch must not become main — enforced by `check-repo-hygiene.py` on every commit |
| `prompt-shaping` | Ambient habit — shape informal/ambiguous requests before acting (replaces the retired `/prompt` + `/prompt-only` skills) |

**Path-scoped** (load only when working on matching files):

| Rule | Triggers On | What It Enforces |
|------|------------|-----------------|
| `orchestrator-protocol` | `.agents/skills/`, `.agents/agents/`, orchestration refs | Goal-first review runtime: fan-out → reduce → judge (+ hallucination gate) → loop-until-dry |
| `meta-governance` | top-level docs, `guide/`, `docs/`, `templates/`, `.agents/`, gate scripts | Template vs. working project distinctions — maintainer work only |
| `verification-protocol` | `.tex`, `.qmd`, `docs/` | Task completion checklist |
| `single-source-of-truth` | `Figures/`, `.tex`, `.qmd` | No content duplication; Beamer is authoritative |
| `quality-gates` | `.tex`, `.qmd`, `*.R` | 80/90/95 scoring + tolerance thresholds |
| `r-code-conventions` | `*.R` | R coding standards + math line-length exception |
| `tikz-visual-quality` | `.tex` | TikZ diagram visual standards |
| `beamer-quarto-sync` | `.tex`, `.qmd` | Auto-sync Beamer edits to Quarto |
| `pdf-processing` | `master_supporting_docs/` | Safe large PDF handling |
| `proofreading-protocol` | `.tex`, `.qmd`, `quality_reports/` | Propose-first, then apply with approval |
| `no-pause-beamer` | `.tex` | No overlay commands in Beamer |
| `replication-protocol` | `*.R` | Replicate original results before extending |
| `knowledge-base-template` | `.tex`, `.qmd`, `*.R` | Notation/application registry template |
| `orchestrator-research` | `*.R`, `explorations/` | Simple orchestrator for research (no multi-round reviews) |
| `exploration-folder-protocol` | `explorations/` | Structured sandbox for experimental work |
| `exploration-fast-track` | `explorations/` | Lightweight exploration workflow (60/100 threshold) |
| `tikz-prevention` | `Slides/**`, `Figures/**`, `Preambles/**` | TikZ pre-flight grep checks (P3/P4 collision avoidance) |
| `agent-authored-code` | `**/*.sh`, `**/*.py`, `**/*.R`, `**/*.do` | Dry-run before any bulk edit, resolve paths before `cd`, monitor by PID file not `pgrep`, cover every terminal state |
| `writing-with-ai` | `**/*.tex`, `**/*.qmd`, `**/*.md`, `**/*.Rmd` | Internal vs external-facing documents; why a model cannot make its own output stop reading as model output; the human-readable standard |
| `issue-ledger` | `.github/**` | Which work gets a GitHub issue, the evidence standard — denominator, positive/negative control, explicit non-scope — and the closing comment |
| `tikz-measurement` | `Slides/**`, `Figures/**`, `Preambles/**`, `scripts/**` | Bézier curve depth math + 6-pass collision protocol (from MixtapeTools) |
| `content-invariants` | `.tex`, `.qmd`, `Preambles/`, `scripts/R/**` | Numbered invariants INV-1–INV-12 that critics cite by number |
| `cross-artifact-review` | `master_supporting_docs/`, `.tex`, `.qmd` | Paper ↔ code dependency graph; auto-invokes `/review-r` + `/audit-reproducibility` |
| `post-flight-verification` | Skills generating factual claims | Chain-of-Verification protocol with a fresh-context verifier |
| `summary-parity` | `CHANGELOG.md`, `README.md`, `.qmd`, skill/rule/agent `.md` | Anti-whack-a-mole: re-verify summaries against their bodies |
| `model-routing` | `.agents/agents/**/*.md`, `.agents/skills/**/SKILL.md` | 70/20/10 architect/editor split (`Gemini Helium (Medium)` / `Gemini Neon (High)` / `Orchestrator (Carbon)`) |
| `review-fencing` | `.tex`/`.qmd`, `master_supporting_docs/`, `quality_reports/` audit dirs, `claim-verifier.md` | Reviewer independence is a property of the environment — neutral copy outside the checkout, prior verdicts excluded, own reading first |
| `stata-code-conventions` | `**/*.do`, `scripts/stata/**` | Stata header scaffold, numbered pipeline, esttab, clustering discipline, AEA compliance |
| `simulation-conventions` | `**/*simulation*.R`, `**/*_sim.R`, `explorations/**` | Monte Carlo discipline: DGP/estimand, L'Ecuyer seeding, Monte Carlo SE, coverage-vs-truth, raw-result storage |
| `r-package-conventions` | `R/**`, `tests/**`, `DESCRIPTION`, `NAMESPACE`, `man/**` | R package-source standards: no `library()` in `R/`, roxygen NAMESPACE, Imports/Suggests, testthat 3e, CRAN policy |
| `confidential-data` | `data/**`, `**/*.dta`, `**/restricted/**`, `**/confidential/**` | Restricted/IRB-data protocol: never commit raw data, disclosure clearance before release, restricted-data-safe multi-author git topology |
| `inference-robustness` | `scripts/**/*.R`, `scripts/**/*.do`, `scripts/**/*.py` | Multiple-testing (FWER/Romano-Wolf vs FDR/Anderson sharpened-q, pre-register the family) + specification-curve / leave-one-out / wild-cluster-bootstrap robustness |
| `academic-writing` | `**/*.tex`, `**/*.qmd`, `**/*.md` | Academic writing voice, notation discipline, evidence-hedged claims, and anti-AI-tell constraints |
| `co-math-rigor` | `paper/paper.tex`, `workstreams/**`, `notes/**` | Co-mathematician strict proof rigor, `\unproven` discipline, and numerical sanity checks |

### Templates (`templates/`)

| Template | What It Does |
|----------|-------------|
| `session-log.md` | Structured session logging format |
| `quality-report.md` | Merge-time quality report format |
| `exploration-readme.md` | Exploration project README template |
| `archive-readme.md` | Archive documentation template |
| `requirements-spec.md` | MUST/SHOULD/MAY requirements framework with clarity status |
| `constitutional-governance.md` | Template for defining non-negotiable principles vs. preferences |
| `skill-template.md` | Academic skill creation template with domain-specific examples |
| `decision-record.md` | Architectural decision record (ADR) template |
| `journal-profile-template.md` | Journal profile for `/review-paper --peer` editor calibration |
| `preregistration-template.md` | Preregistration document scaffold (OSF / AsPredicted / AEA RCT) |
| `passport-template.yaml` | Per-paper YAML passport for numeric-claim provenance (used by `/audit-reproducibility`) |
| `response-to-referees.md` | R&R response document scaffold |
| `executor-contract.md` | Dispatchable goal contract for a delegated task — goal, acceptance bar, exact paths, gates it must pass, output contract |
| `screening-rubric.md` | Screening rubric — written before the screen runs, with per-candidate evidence, an adjudication table, and a dispatcher spot-check |
| `PROVENANCE.md` | Oracle provenance manifest — pins reference implementation commit SHA, clean-room boundary, and divergence classification |

</details>

---

## Prerequisites

| Tool | Required For | Install |
|------|-------------|---------|
| [Antigravity](https://antigravity.google/docs/) | Everything | [antigravity.google/docs](https://antigravity.google/docs/) |
| git | Clone + version control | [git-scm.com](https://git-scm.com/downloads) |
| Python 3 (3.9+) | Internal checkers (palette sync, TikZ prevention) | Preinstalled on macOS/Linux; [python.org](https://www.python.org/) for Windows |
| XeLaTeX | LaTeX compilation (Beamer `HelloWorld`, real lectures) | [TeX Live](https://tug.org/texlive/) or [MacTeX](https://tug.org/mactex/) |
| [Quarto](https://quarto.org) | Web slides (Quarto `HelloWorld`, real lectures) | [quarto.org/docs/get-started](https://quarto.org/docs/get-started/) |
| R | Figures and analysis (`/data-analysis`, `scripts/R/` template) | [r-project.org](https://www.r-project.org/) |
| pdf2svg | TikZ → SVG for Quarto (`/extract-tikz`) | `brew install pdf2svg` (macOS), `apt install pdf2svg` (Debian) |
| [gh CLI](https://cli.github.com/) | PR / issue workflow | `brew install gh` (macOS), `apt install gh` (Debian) |

**Minimum to fork this template:** Antigravity + git + Python 3 (Python is already installed on macOS/Linux).

**Minimum to run the included HelloWorld demos end-to-end:** add XeLaTeX (for `/compile-latex HelloWorld`) and Quarto (for `/deploy HelloWorld`).

**Your projects may need more** — R for `scripts/R/` analyses, pdf2svg if you use TikZ extraction, gh CLI if you use the PR-based commit workflow. `./scripts/validate-setup.sh` reports which of these are installed and what each unlocks.

---

## Adapting for Your Field

1. **Fill in the knowledge base** (`.agents/rules/knowledge-base-template.md`) with your notation, applications, and design principles
2. **Customize the domain reviewer** (`.agents/agents/domain-reviewer.md`) with review lenses specific to your field
3. **Update the color palette** — this is a **two-surface contract**: change the HEX values at the top of **both** [`Preambles/header.tex`](Preambles/header.tex) (Beamer/TikZ) **and** [`Quarto/theme-template.scss`](Quarto/theme-template.scss) (Quarto slides) so they agree. Then run `./scripts/check-palette-sync.sh` to verify. Forgetting one surface silently produces mismatched Beamer vs. Quarto renderings. See [`Preambles/README.md`](Preambles/README.md) for the full contract and the TikZ style library.
4. **Add field-specific R pitfalls** to `.agents/rules/r-code-conventions.md`
5. **Fill in the lecture mapping** in `.agents/rules/beamer-quarto-sync.md`
6. **Customize the workflow quick reference** (`.agents/WORKFLOW_QUICK_REF.md`) with your non-negotiables and preferences
7. **Set up the exploration folder** (`explorations/`) for experimental work

---

## Additional Resources

- [Antigravity Documentation](https://antigravity.google/docs/)
- [Rules & Workflows Guide](https://antigravity.google/docs/rules-workflows) — official guidance on workspace rules and `GEMINI.md`

---

## Origin & Integrated Ecosystem Pillars

This setup unifies four canonical academic AI frameworks into a single integrated system:

1. **Foundational Academic Harness (Pedro Sant'Anna / Hugo Sant'Anna)**: The original plan-first workflow, contractor mode, multi-agent review architecture, context survival, and pre-commit quality gate infrastructure ([`claude-code-my-workflow`](https://github.com/pedrohcgs/claude-code-my-workflow)), adapted natively to Google Antigravity. Extracted from **Econ 730: Causal Panel Data** at Emory University, developed by Pedro Sant'Anna.
2. **Barrios Empirical & Financial Suite (John Barrios, UChicago / WUSTL)**: SEC EDGAR filing & Form 3/4/5 parsing, WRDS MCP database server (`wrds`), modern Python empirical stack (`pyfixest`, `polars`, `dask`, `geopandas`), academic PDF & document parsing (`paper-pdf`, `doc`, `markitdown`), John Cochrane writing craft (`econ-humanizer`, `econ-write`), and seminar talks (`econ-slides`) — adapted from [`barrios-skills`](https://github.com/Barrios88/barrios-skills).
3. **Theorist Toolbox (Moran Koren, Ben-Gurion University)**: AI Co-Mathematician framework, multi-agent theorem provers (`prover`, `lean-prover`), `codex-math` reasoning, gap-free `\unproven` LaTeX proof tracking, and proof readability polishing (`proof-readability`) — adapted from [`theorist-toolbox`](https://github.com/korenmor/theorist-toolbox).
4. **Verification & Audit Discipline**: Chain-of-Verification fact-checking (`verify-claims`), statistical disclosure pre-screening (`disclosure-check`), and reproducibility verification (`audit-reproducibility`).

The patterns are domain-agnostic: the same agents, rules, and orchestrator work for any academic project across economics, accounting, finance, and empirical/theoretical research.

---

## Contributing

- **How to contribute:** see [.github/CONTRIBUTING.md](.github/CONTRIBUTING.md). PRs welcome for generalizable improvements; fork-specific work stays in your fork.
- **Change history:** see [CHANGELOG.md](CHANGELOG.md) for internal development notes.

---

## License

MIT License. See [LICENSE](LICENSE).
