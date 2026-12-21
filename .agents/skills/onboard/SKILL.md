---
name: onboard
description: Interactive repository onboarding and project setup wizard — interviews the user via hybrid multiple-choice and conversational questions to customize GEMINI.md, domain-reviewer.md, knowledge-base-template.md, and git hooks for a newly forked or reconfigured project. Use when user says "onboard", "set up my project", "initialize this repo", "customize the template", "first session setup", or runs `/onboard` in Step 2 of Quick Start. NOT for formalizing a single paper's identification strategy (use `/interview-me`) or scaffolding a math proof subdirectory (use `/co-math-init`).
argument-hint: "[project-name] [--check] [--reconfigure]"
allowed-tools: ["view_file", "write_to_file", "replace_file_content", "run_command", "list_dir", "grep_search", "find_by_name", "ask_question"]
disable-model-invocation: true
---

# /onboard — Repository Onboarding & Project Setup Wizard

Turn a fresh fork of the Antigravity Academic Workflow Suite into a tailored research or teaching workspace. Instead of copying and filling in a multi-paragraph starter prompt by hand, `/onboard` runs a **hybrid structured + conversational interview**: it uses `ask_question` for fast multiple-choice selections (archetype, discipline, toolchain, setup options) and follows up with focused open-ended questions for project-specific identity, notation, and house style.

**How `/onboard` differs from other interview skills:**

| Skill | Layer Configured | Primary Deliverable |
|---|---|---|
| **`/onboard`** *(this skill)* | **Repository & Harness (Step 0)** — who you are, what this repo hosts, which tools/disciplines apply, and how Antigravity should collaborate | Customizes `GEMINI.md`, `.agents/rules/knowledge-base-template.md`, `.agents/agents/domain-reviewer.md`, installs `.githooks/pre-commit`, and optionally cleans up `HelloWorld` demo files |
| [`/interview-me`](../interview-me/SKILL.md) | **Scientific Substance (Step 1+)** — research question, hypotheses, data, causal identification strategy | Writes `quality_reports/specs/research_spec_<topic>.md` |
| [`/co-math-init`](../co-math-init/SKILL.md) | **Math Sub-Project Scaffolding** — theorem goals, strict `\unproven` vs pragmatic prover mode | Scaffolds a `<project-name>/` directory with `paper.tex`, `goals.md`, and `.co-math/workstream-registry.json` |
| [`/new-skill`](../new-skill/SKILL.md) | **Skill Authoring** — turning a repeated workflow into a slash command | Writes `.agents/skills/<name>/SKILL.md` |

---

## When to use

- **First session after forking or cloning** the template (replaces or complements Step 2's copy-paste Starter Prompt in `README.md`).
- **Auditing setup completeness** via `--check` to verify no `[BRACKETED PLACEHOLDERS]` or uncustomized template markers remain.
- **Reconfiguring an existing project** via `--reconfigure` when adding a new course, onboarding a new paper, or switching primary toolchains.

## What this skill does NOT do

- Does **not** design an empirical identification strategy or write a research specification — hand off to [`/interview-me`](../interview-me/SKILL.md) once repo setup finishes.
- Does **not** scaffold a co-mathematician proof subdirectory — hand off to [`/co-math-init`](../co-math-init/SKILL.md) if the user selects a theoretical/math project.
- Does **not** install system binaries (XeLaTeX, Quarto, R, Stata) without permission — it runs `./scripts/validate-setup.sh` to report what is present or missing for the user's chosen stack.
- Does **not** archive, move, or delete skills, agents, rules, or hooks under `.agents/`. Onboarding keeps all skills intact and uses `/discover-features` to filter recommendations to your stack — if you later want to archive unused skills for future reference or delete them to debloat Antigravity's active skill context (with automatic pointer and pre-commit gate updates), run [`/manage-skills`](../manage-skills/SKILL.md).

---

## Phases

### Phase 0 — Silent Pre-Flight Scan

Before asking the user anything, inspect the repository state:

1. **Read [`GEMINI.md`](../../../GEMINI.md)** and check which `[BRACKETED PLACEHOLDERS]` (such as `[YOUR PROJECT NAME]`, `[YOUR INSTITUTION]`, `[your-env]`, `[.your-class]`, `HelloWorld`) are still present.
2. **Check template markers** in [`.agents/agents/domain-reviewer.md`](../../agents/domain-reviewer.md) (`AUTO-DETECT-TEMPLATE-MARKER`) and [`.agents/rules/knowledge-base-template.md`](../../rules/knowledge-base-template.md) (`[YOUR COURSE NAME]`).
3. **Check environment & hooks**: run `./scripts/validate-setup.sh` (or inspect available binaries) and check whether `.git/hooks/pre-commit` or `core.hooksPath` is already wired up. Also note whether `.agents/state/feature-discovery.json` is initialized and whether an `upstream` git remote or `.agents/state/upstream-sync.json` is configured (read-only).
4. **If `--check` was passed**: print a structured **Onboarding Readiness Report** (placeholders remaining, template markers remaining, toolchain availability, git hook status, feature-discovery ledger status) and exit 0 without modifying any files.
5. **If `GEMINI.md` is already customized and `--reconfigure` was NOT passed**: note what is already configured and ask whether the user wants to run in `--reconfigure` mode or only fill in remaining gaps.

---

### Phase 1 — Round 1: Structured Multiple-Choice Interview (`ask_question`)

Call `ask_question` in a single batch with 7 structured questions to establish the project's architecture:

1. **Project Archetype** (`is_multi_select: false`):
   - *"(Recommended) Multi-Project Research Hub (papers, data analysis, and slides in one repo)"*
   - *"Empirical Research Paper (R / Stata / Python + manuscript)"*
   - *"Course & Lecture Slides (Beamer .tex + Quarto .qmd)"*
   - *"Theoretical / Mathematical Research Paper (proofs, models, or Lean 4)"*
   - *"Statistical Software / R Package Development"*
2. **Primary Discipline** (`is_multi_select: false`):
   - *"(Recommended) Economics / Econometrics"*
   - *"Finance / Accounting"*
   - *"Political Science / Public Policy"*
   - *"Biomedical / Life Sciences"*
   - *"Other Quantitative / Social Science"*
3. **Active Toolchain** (`is_multi_select: true`):
   - *"(Recommended) LaTeX / Beamer (manuscripts & slides)"*
   - *"Quarto / RevealJS (HTML slides & web publishing)"*
   - *"R (econometrics, tidyverse, fixest, simulations)"*
   - *"Python (pandas, polars, pyfixest, ML, NLP)"*
   - *"Stata (reghdfe, do-files, replication)"*
   - *"WRDS / SEC EDGAR (financial & corporate databases)"*
   - *"Lean 4 / Formal Verification"*
   - *"Office documents (.docx / .pptx / .xlsx / PDFs — evaluate built-in Antigravity support or optional skills)"*
4. **Setup & Hygiene Actions** (`is_multi_select: true`):
   - *"(Recommended) Install git pre-commit quality gates (./scripts/install-hooks.sh)"*
   - *"(Recommended) Customize domain-reviewer.md lenses for my discipline"*
   - *"Seed knowledge-base-template.md with my initial notation and datasets"*
   - *"Remove HelloWorld sample files (Slides/HelloWorld.tex, Quarto/HelloWorld.qmd)"*
5. **Memory Promotion Cadence (`/promote-memory`)** (`is_multi_select: false`):
   - *"(Recommended) Monthly morning (1st of each month at 9:00 AM — best for laptops; drafts the five-critic report unattended for your approval)"*
   - *"Monthly overnight (1st of each month at 2:00 AM — best for always-on desktops; report ready in the morning)"*
   - *"Custom schedule (e.g., biweekly, quarterly, or a different day/time — I'll specify next)"*
   - *"Manual only (I'll run `/promote-memory` myself after major milestones)"*
6. **Feature Discovery Digest (`/discover-features`)** (`is_multi_select: false`):
   - *"(Recommended) Weekly Monday morning (Mondays at 9:00 AM — spotlights 2 unexplored or backstage-triggered skills matched to your stack in one ongoing thread)"*
   - *"Biweekly (1st & 15th at 9:00 AM — lighter cadence, 2 skills matched to your stack in one ongoing thread)"*
   - *"Custom schedule (e.g., daily for the first month, or a different day/time — I'll specify next)"*
   - *"Manual only (no routine job — I'll run `/discover-features` myself whenever I want)"*
7. **Upstream Update Reminders (`/sync-upstream`)** (`is_multi_select: false`):
   - *"(Recommended) Weekly SessionStart check (passive — checks upstream every 7 days and reminds you only when updates exist)"*
   - *"Scheduled automation + SessionStart (biweekly Monday 9:00 AM digest in one thread + weekly SessionStart reminder)"*
   - *"Manual only (disable automatic reminders; I'll run /sync-upstream myself)"*

---

### Phase 2 — Round 2: Conversational Follow-Up (Plain Text)

Based on the user's Round 1 selections and the Phase 0 scan, ask **2 to 4 concise open-ended questions** directly in your text response (do NOT use `ask_question` for free-text inputs):

1. **Project Identity**:
   - *"What is the **Project / Course Name** (if not already given in `$ARGUMENTS`) and your **Institution**?"*
   - *"In 2–3 sentences, what are you building or researching in this repository, and who is the target audience (or target journals / course level)?"*
2. **Artifact & State Table Seed** *(tailored to Archetype)*:
   - *If Course / Lecture Slides*: *"What are the first 1–3 lectures or topics you plan to build, and do you have custom Beamer box environments or Quarto CSS classes (or should we keep the template defaults)?"*
   - *If Empirical / Theory Paper or Research Hub*: *"What is the working title (or short slug) of your primary paper/workstream, and are there key datasets, estimands, or core notation conventions we should record in the knowledge base right now?"*
3. **Collaboration Cadence**:
   - *"For our first few sessions, do you prefer **frequent check-ins** (reviewing specs and intermediate batches together) or **autonomous contractor mode** (running the full implement-verify-review loop after plan approval)?"*
4. **Custom `/promote-memory` Schedule** *(only if "Custom schedule" was selected in Round 1)*:
   - *"What schedule cadence and day/time do you prefer for `/promote-memory` (default is 9:00 AM or 2:00 AM on the 1st of each month)?"*
5. **Custom `/discover-features` Schedule** *(only if "Custom schedule" was selected for Feature Discovery in Round 1)*:
   - *"What cadence, day/time, and batch size (default 2 skills) do you prefer for `/discover-features`?"*

Wait for the user's reply before proceeding to Phase 3. If the user provides everything in one message, proceed directly.

---

### Phase 3 — Configuration Plan & Confirmation

Synthesize the gathered answers + Phase 0 environment findings into a compact **Onboarding Plan** and present it to the user for confirmation before touching disk:

- **Files to update**:
  - [`GEMINI.md`](../../../GEMINI.md) — Project name, institution, folder structure notes, Beamer/Quarto environment table (pruning `(example — delete)` rows or adapting to non-slide projects), and `Current Project State` table.
  - [`.agents/agents/domain-reviewer.md`](../../agents/domain-reviewer.md) *(if selected)* — Replace the generic persona and 5 review lenses with discipline-calibrated checks (e.g., Econometrica/AER causal inference checks, JF/JAR/TAR accounting & finance checks, or APSR/AJPS political science checks; see [`.agents/references/discipline-cards.md`](../../references/discipline-cards.md) and [`.agents/references/journal-profiles.md`](../../references/journal-profiles.md)) and remove `AUTO-DETECT-TEMPLATE-MARKER`.
  - [`.agents/rules/knowledge-base-template.md`](../../rules/knowledge-base-template.md) *(if selected)* — Populate `[YOUR COURSE NAME]` / project header, initial notation conventions, and empirical applications/datasets, and adjust `paths:` frontmatter globs if the project uses Python/Stata instead of R.
  - [`MEMORY.md`](../../../MEMORY.md) — Record initial collaboration cadence, chosen `/promote-memory` cadence, chosen `/discover-features` cadence, and project-wide preferences under a dated session entry.
- **Optional Office Document Tooling** *(only if "Office documents..." was selected in Round 1)*:
  - Note first that **Google Antigravity natively reads PDFs and common document formats**, and the suite already includes open-source `/paper-pdf`, `/markitdown`, `/doc`, `/scientific-slides`, `/econ-slides`, and `/beamer-presentation` — so extra Office skills may be unnecessary.
  - If the user still wants dedicated `.docx`/`.pptx`/`.xlsx`/`.pdf` manipulation skills, guide them to install them optionally for personal use on their own machine (e.g., via Antigravity's plugin/skill marketplace, Python packages `python-docx`/`python-pptx`/`openpyxl`/`pypdf`, or upstream skill repositories — omitted from this public template due to upstream license restrictions).
- **Commands / Cleanup to execute**:
  - Run `./scripts/install-hooks.sh` *(if selected)*.
  - Remove `Slides/HelloWorld.tex` and `Quarto/HelloWorld.qmd` *(if selected)*.
  - Seed `.agents/state/feature-discovery.json` via `python3 .agents/skills/discover-features/scripts/discovery_engine.py init` with the user's archetype, discipline, toolchain, cadence, and batch size.
  - Seed `.agents/state/upstream-sync.json` via `python3 .agents/skills/sync-upstream/scripts/upstream_sync.py init` (and configure the `upstream` remote via `upstream_sync.py setup-remote` for forks).
  - Create the local scheduled automation (`monthly-promote-memory` via the built-in `/automation` workflow — `0 9 1 * *` for monthly morning, `0 2 1 * *` for monthly overnight, or the user's custom cron, in their detected IANA timezone — instructing the agent to read `.agents/skills/promote-memory/SKILL.md`, run the five-critic council unattended, and draft `quality_reports/memory_promotion_<date>.md` without auto-modifying `MEMORY.md`, and pointing the user to enable it in the Automations dashboard) *(if Monthly morning, Monthly overnight, or Custom schedule was selected)*.
  - Create the local scheduled automation (`feature-discovery-digest` via the built-in `/automation` workflow — `0 9 * * 1` for Weekly Monday 9:00 AM, `0 9 1,15 * *` for Biweekly, or the user's custom cron, in their detected IANA timezone — passing `--reuse-conversation` so every digest appends to one ongoing thread, instructing the agent to read `.agents/skills/discover-features/SKILL.md` and run `/discover-features --unattended` without interactive prompts or tracked edits, and pointing the user to enable it in `[Open Automations Dashboard](sidecar://dashboard)` with an optional test run for `agent_permissions`) *(if Weekly, Biweekly, or Custom schedule was selected)*.
  - Create the local scheduled automation (`upstream-update-scan` via the built-in `/automation` workflow — `0 9 1,15 * *` in their detected IANA timezone — passing `--reuse-conversation`, instructing the agent to read `.agents/skills/sync-upstream/SKILL.md` and run `/sync-upstream --check --unattended` without prompts or tracked edits, and pointing the user to enable it in `[Open Automations Dashboard](sidecar://dashboard)`) *(if "Scheduled automation + SessionStart" was selected)*.
  - Report any missing tools from `./scripts/validate-setup.sh` that are required by the user's **Active Toolchain** (ignoring missing tools the user did not select, e.g., not warning about Quarto if the user is doing Stata/LaTeX-only research).
- **Skill Catalog (advisory — no skills deleted):** All installed skills remain in `.agents/skills/` during onboarding (stack-filtered by `/discover-features`). After onboarding, you can optionally run `/manage-skills` to `--archive` unused skills into `.agents/archive/skills/` (reversible, frees active skill context budget) or `--delete` them permanently with automatic pointer/gate sync.

Wait for a "yes" / approval before executing Phase 4.

---

### Phase 4 — Apply, Verify & Handoff

1. **Apply file edits** to `GEMINI.md`, `.agents/agents/domain-reviewer.md`, `.agents/rules/knowledge-base-template.md`, and `MEMORY.md` as approved.
2. **Run approved setup actions** (`./scripts/install-hooks.sh`, removing `HelloWorld` demo files if requested, seeding `.agents/state/feature-discovery.json` via `discovery_engine.py init`, seeding `.agents/state/upstream-sync.json` via `upstream_sync.py init` + `setup-remote`, and creating any chosen `/promote-memory`, `/discover-features`, and `/sync-upstream` local automations via the built-in `/automation` workflow without enabling them automatically — direct the user to enable them in the Automations dashboard).
3. **Post-edit verification**:
   - Grep `GEMINI.md` for `[YOUR PROJECT NAME]`, `[YOUR INSTITUTION]`, `[your-env]`, `[.your-class]`, and `(example — delete)` to confirm zero unreplaced placeholders remain.
   - Run `./scripts/check-surface-sync.sh` to ensure edits to `GEMINI.md` did not break any surface assertions.
4. **Tailored Handoff**: Conclude with a summary of what was configured and recommend the exact next command based on the user's archetype:
   - **Empirical Paper** → *"Run `/interview-me` to formalize your research question, hypotheses, and identification strategy into a spec, or `/data-analysis` to start exploring data."*
   - **Theoretical / Math Paper** → *"Run `/co-math-init` to scaffold your working paper directory and proof workstream registry."*
   - **Course / Lecture Slides** → *"Run `/syllabus` to structure your course outline or `/create-lecture` to build Lecture 1."*
   - **R Package** → *"Run `/r-package-check` to baseline your package structure against CRAN gates."*
   - **Multi-Project Hub** → List the top 3 relevant entry-point skills for their chosen stack.

   **GitHub branch protection (recommended):** On your GitHub repository, protect `main` (require pull requests before merging + require the `backtest` CI status check) so GitHub enforces the same `main`-branch boundary on the server that `git-guardrails.py` and `pr-merge-guard.py` enforce locally.

   **Optional catalog debloat:** If you want to trim skills outside your stack so Antigravity loads a smaller active catalog, run `/manage-skills --status` to review unmatched skills, then `/manage-skills --archive --unmatched --dry-run` (reversible) or `/manage-skills --delete` (permanent) — both keep `GEMINI.md`, `README.md`, links, and pre-commit gates in sync.

---

## Output / Report Format

At completion, output a concise summary table:

```markdown
## Onboarding Complete: [Project Name] ([Institution])

| Component | Status | Details |
|---|---|---|
| `GEMINI.md` | Updated | Placeholders filled; project state table initialized |
| `domain-reviewer.md` | Customized / Skipped | Calibrated for [Discipline] (`AUTO-DETECT-TEMPLATE-MARKER` removed) |
| `knowledge-base-template.md` | Seeded / Skipped | Initialized for [Project / Course Name] |
| Git Pre-Commit Hooks | Installed / Skipped | `.githooks/pre-commit` active |
| Memory Promotion | Monthly / Custom / Manual | Local automation created (enable in Automations dashboard) or manual-only |
| Feature Discovery | Weekly / Biweekly / Custom / Manual | `feature-discovery.json` seeded; `feature-discovery-digest` automation created (enable in Automations dashboard) or manual-only |
| Upstream Sync | Weekly SessionStart / Scheduled + SessionStart / Manual | `upstream-sync.json` seeded (and `upstream` remote configured if forked) |
| Skill Catalog | Preserved | All skills kept active (stack-filtered by `/discover-features`); run `/manage-skills` anytime to archive or debloat |
| Toolchain Check | Verified | [List active tools ready; note any missing required tools] |

**Recommended Next Step:** Run `/<next-skill>` to begin.
```

## Exit Behavior

- **Full onboarding complete:** all approved files updated, zero leftover placeholders in `GEMINI.md`, `check-surface-sync.sh` green → exit 0 with the summary table and handoff recommendation.
- **`--check` mode:** read-only report printed, no files modified → exit 0.
- **User aborts at Phase 3 confirmation:** write nothing → exit 0.

## Flags

- `--check` — Run a read-only audit of `GEMINI.md`, `domain-reviewer.md`, `knowledge-base-template.md`, git hooks, and `./scripts/validate-setup.sh` to report what still needs onboarding without modifying any files.
- `--reconfigure` — Force the full onboarding interview even if `GEMINI.md` has already been customized, allowing the user to switch disciplines, add new project rows, or recalibrate `domain-reviewer.md`.

## Cross-References

- [`GEMINI.md`](../../../GEMINI.md) — The primary project configuration file customized by this skill.
- [`.agents/agents/domain-reviewer.md`](../../agents/domain-reviewer.md) — Template substantive reviewer calibrated during onboarding.
- [`.agents/rules/knowledge-base-template.md`](../../rules/knowledge-base-template.md) — Notation, symbol, and application registry seeded during onboarding.
- [`.agents/skills/interview-me/SKILL.md`](../interview-me/SKILL.md) — Next-step skill for formalizing an empirical paper's research question and identification strategy.
- [`.agents/skills/co-math-init/SKILL.md`](../co-math-init/SKILL.md) — Next-step skill for initializing a theoretical/mathematical proof project.
- [`.agents/skills/promote-memory/SKILL.md`](../promote-memory/SKILL.md) — Five-critic memory promotion council whose cadence is configured during onboarding.
- [`.agents/skills/discover-features/SKILL.md`](../discover-features/SKILL.md) — Personalized feature discovery digest whose cadence and stack profile are configured during onboarding.
- [`.agents/skills/sync-upstream/SKILL.md`](../sync-upstream/SKILL.md) — Periodic upstream update scanner and customization-safe fork sync whose reminder cadence is configured during onboarding.
- [`.agents/skills/manage-skills/SKILL.md`](../manage-skills/SKILL.md) — Optional post-onboarding skill archiving, restoration, and deletion with automatic pointer and surface-sync updates.
- [`.agents/references/discipline-cards.md`](../../references/discipline-cards.md) — Field-specific defaults used when calibrating `domain-reviewer.md`.
