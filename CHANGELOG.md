# Changelog

All notable changes to this template are documented here. We follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

If you have forked this template, see **Upgrading Your Fork** below for pulling future infrastructure updates without losing your customizations.

---

## [Unreleased]

### Added & Changed (2026-12-20) — Antigravity-native local harness hardening

- **Default secret-file `PreToolUse` guard (`.agents/hooks/secret-file-guard.py`)** — Blocks built-in file tools (`read_file`, `write_file`, `edit_file`, and IDE file step names) from reading or modifying `.env` / `.env.*` (allowing `.env.example` / `.env.sample` / `.env.template`), `.pgpass`, `.netrc`, `.npmrc`, `.pypirc`, `.aws/credentials`, `.config/gh/hosts.yml`, and SSH/PEM private keys out of the box so plaintext secrets never enter model context or transcripts during unattended runs.
- **Official Antigravity hook schemas & file-tool matchers** — Aligned `.agents/hooks.json` and `.agents/hooks/*.py` strictly with Antigravity's official hook contract (`toolCall` with `write_file`/`edit_file` `Path`/`Content`/`Replacement`/`Edits`, `systemMessage` instead of deprecated `ephemeralMessage`, `conversationId`, `continuationActive`), moved `claim-reconcile.py` delivery to a `PostToolUse` queue → `PreInvocation` `systemMessage` drain (respecting `PostToolUse`'s `overwriteResult`-only schema), wired `session-handoff.py` delivery acknowledgment to `PreInvocation` (`invocationNum == 0`), and dropped leftover Claude Code hook schemas from hooks, `scripts/hook-battery.sh`, and `tests/portability/test_hooks.py`.
- **`main`-branch commit & push protection** — Extended `.agents/hooks/git-guardrails.py` (and wrapped-shell detection in `root-of-trust-guard.py`) to deny direct `git commit` while on `main` and `git push` targeting `main`, and added GitHub `main` branch-protection guidance to `/onboard` and `README.md`.
- **Native Auto mode & local-first automations cleanup** — Removed the inert `.agents/settings.json` file, updated `README.md`, `TROUBLESHOOTING.md`, and `/permission-check` around Antigravity's default **Auto** preset and `~/.gemini/config/` `permissionGrants` (`read_file(...)` / `write_file(...)` / `edit_file(...)`), and rewrote `.agents/references/scheduled-routines.md` and `.agents/rules/confidential-data.md` around Antigravity's local `/automation` sidecars, in-session `schedule` tool, and `<appDataDir>/brain/<conversation-id>/` session storage.

**Inventory at release: 141 skills, 24 agents, 38 rules, 19 hooks, 11 gates** (166 cases, seconds to run).

---

## [1.2.0] — 2026-12-18

### Added

- **Prompt & agent-config audit skill (`/prompt-audit`)** — Added `.agents/skills/prompt-audit/SKILL.md` and `references/patterns-and-rubric.md` combining Steering / discovery-filter principles with a structured 7-step prompt, rule, skill, and subagent audit calibrated for Antigravity and Gemini models.

### Changed

- **Hydrogen → Helium migration & unnumbered display names (2026-12-18)** — Replaced **Gemini 4 Hydrogen (Medium)** (`gemini-4-hydrogen-medium`) with **Gemini Helium (Medium)** (`gemini-helium`, released 2026-12-18; retaining the `>= medium` effort floor with `low`/`minimal` disallowed) and updated display names across the lineup (`Gemini Neon`, `Gemini Carbon`, `Gemini Helium`) to match the Antigravity picker across `model-versions.md`, `check-model-versions.sh`, `model-routing.md`, `agent-fleet.md`, `api_client.py`, `README.md`, `TROUBLESHOOTING.md`, `AGENTS.md`, and skill docs (`checkpoint`, `deep-audit`, `promote-memory`, `prompt-audit`, `stata`). Moved `Gemini 4 Hydrogen` to Prior generations in `model-versions.md` and updated `check-model-versions.sh` to match unnumbered element model names/IDs while flagging stale Hydrogen references as drift.
- **Prompt-audit cleanup & `GEMINI.md` slimming** — Replaced Claude-era model/tool fossils across 10 skills, `promote-memory-council`, and `plan-first-workflow` with Antigravity / Gemini 4 equivalents, and trimmed `GEMINI.md` by ~29% (`Non-Obvious Folders`, condensed `Quality Thresholds & Skills`, accurate `.githooks/pre-commit` summary).

**Inventory at release: 141 skills, 24 agents, 38 rules, 18 hooks, 11 gates** (144 cases, seconds to run).

---

## [1.1.3] — 2026-12-14

### Added

- **Periodic upstream update scanning & guided fork sync (`/sync-upstream`)** — Added `/sync-upstream` (`.agents/skills/sync-upstream/SKILL.md` + `scripts/upstream_sync.py` + `references/protected-paths.md`) and the passive `SessionStart` hook `.agents/hooks/upstream-update-check.py` (wired in `.agents/hooks.json`) to periodically scan `GangPan94/antigravity-academic-suite`, remind fork maintainers once per day when updates exist, and walk them through a customization-safe branch sync preserving `GEMINI.md`, `domain-reviewer.md`, `Preambles/header.tex`, `Quarto/theme-template.scss`, user content, and `/manage-skills` archives. Integrated `/sync-upstream` reminder cadence into `/onboard` (Question 7) and `/discover-features`.
- **PR merge approval guard (`.agents/hooks/pr-merge-guard.py`)** — Added `PreToolUse` gate wired in `.agents/hooks.json` requiring formal GitHub review approval (`reviewDecision == APPROVED`) before `gh pr merge` or REST/GraphQL PR merge calls proceed, with a commit-pinned solo-author review fallback (`COMMENTED` review on current `headRefOid` containing `FORMAL REVIEW APPROVED` when `viewer == author` and no active `CHANGES_REQUESTED`, failing closed on unverified state).

**Inventory at release: 140 skills, 24 agents, 38 rules, 18 hooks, 11 gates** (144 cases, seconds to run).

---

## [1.1.1] — 2026-12-08

### Added

- **Skill catalog management (`/manage-skills`) & `/onboard` guardrail** — Added `/manage-skills` (`.agents/skills/manage-skills/SKILL.md` + `scripts/skill_manager.py`) to archive unused skills to `.agents/archive/skills/` (reversible, debloating active skill context), restore, or permanently delete them while automatically updating `README.md`, `GEMINI.md`, relative links, counts, and rule `paths:`. Added a non-deletion guardrail and post-onboarding catalog advisory to `/onboard`, and updated `check-links.py`, `check-skill-integrity.py`, and `check-staleness.py` to skip `.agents/archive/`.

**Inventory at release: 139 skills, 24 agents, 38 rules, 16 hooks, 11 gates** (144 cases, seconds to run).

---

## [1.1.0] — 2026-12-08

### Added

- **Dirty-tree history guard & verification gate** — Added `.agents/hooks/dirty-tree-guard.py` (refusing `git merge`/`pull`/`rebase` over uncommitted tracked changes; override `ALLOW_DIRTY_MERGE=1`) and `/verify` skill (`.agents/skills/verify/SKILL.md`).
- **Beamer QA, data inventory & portability suite** — Added `scripts/beamer-qa.py`, `scripts/data-inventory.py`, `scripts/portability-tests.py` (`tests/portability/`) as the 11th gate in `scripts/backtest.sh`, `AGENTS.md`, `templates/triangulation-ledger.md`, and `templates/mcp.example.json`.

### Changed & Fixed

- **Root-of-trust protection & hook hardening** — Extended `.agents/hooks/root-of-trust-guard.py` to protect `.claude/` alongside `.agents/` and `.githooks/`, hardened session, compaction, issue, and claim-reconcile hooks plus `.githooks/pre-commit` for UTF-8 and dual Antigravity/Claude payloads, trimmed `scripts/hook-battery.sh` to 144 active cases, enforced `origin` fork safety in `scripts/file-issue.py`, `/issues`, and `/commit`, and updated `quality_reports/qualification/LEDGER.md`, rules, and references.
- **Portability & spec-conformance checks** — Demoted `> 500`-line skill checks in `scripts/check-spec-conformance.py` to portability advisories and updated `scripts/check-derived-counts.py` to skip absent surfaces cleanly in downstream forks.

**Inventory at release: 138 skills, 24 agents, 38 rules, 16 hooks, 11 gates** (144 cases, seconds to run).

---

## [1.0.1] — 2026-12-07

### Fixed

- **Strict YAML frontmatter compatibility** — Quoted the `description:` frontmatter field (escaping internal quotes, wording unchanged) in 6 skills (`diagnose`, `econ-write`, `oracle-review`, `promote-memory`, `review-paper`, `translate-to-quarto`) whose unquoted colons (`: `) failed strict YAML parsers such as Claude Code.

---

## [1.0.0] — 2026-12-06

### Initial Public Release (`antigravity-academic-suite`)

- **Core academic harness** — Multi-agent environment for Google Antigravity featuring **137 modular skills**, **24 specialized agents**, **38 rules**, and **15 lifecycle hooks** configured natively via `.agents/hooks.json` and `GEMINI.md`.
- **Interactive onboarding & discovery** — Added `/onboard` wizard (with optional Office-format guidance) and `/discover-features` mastery tracker, plus Antigravity-native `./scripts/validate-setup.sh`.
- **Research, writing & review pipelines** — Research proposal framing (`/kinney-three-paragraphs`), literature synthesis (`/lit-review`), Cochrane-style paper drafting (`/econ-write`), Beamer/Quarto slide creation and parity QA (`/create-lecture`, `/translate-to-quarto`, `/qa-quarto`, `/slide-excellence`), simulated peer review (`/review-paper --peer`), Chain-of-Verification fact-checking (`/verify-claims`), reproducibility auditing (`/audit-reproducibility`), and Monte Carlo / R package gates (`/simulation-study`, `/r-package-check`).
- **Financial & mathematical toolkits** — Bundled WRDS MCP server (`mcp/wrds-mcp/` + `.agents/plugins/wrds-tools/`), SEC EDGAR skills (`/sec-edgar`), modern Python empirical stack (`pyfixest`, `polars`, `dask`), and AI Co-Mathematician proof workflows (`/co-math-init`, `/codex-math`, `/gemini-math`).
- **Verification gates & licensing hygiene** — Surface-sync, link, staleness, repo-hygiene, and palette-sync CI gates (`./scripts/check-surface-sync.sh`, `scripts/check-links.py`, `scripts/check-staleness.py`, `scripts/check-repo-hygiene.py`, `./scripts/check-palette-sync.sh`), plus `THIRD_PARTY_NOTICES.md` retaining upstream MIT and Apache 2.0 attributions.

---

## Upgrading Your Fork

If you forked this repo and want to pull updates safely without overwriting your customized setup (`GEMINI.md`, `domain-reviewer.md`, `Preambles/header.tex`, `Quarto/theme-template.scss`, `Slides/`, or `/manage-skills` archives), run:

```text
/sync-upstream
```

Or run the underlying git commands manually:

```bash
git remote add upstream https://github.com/GangPan94/antigravity-academic-suite.git
git fetch upstream
git merge upstream/main           # or: git rebase upstream/main
```

Files you likely customized — `GEMINI.md`, `Bibliography_base.bib`, `Quarto/theme-template.scss`, your files in `Slides/` and `Quarto/`, and `.agents/agents/domain-reviewer.md` — may produce merge conflicts. Resolve those in favor of your customizations and pull only the infrastructure improvements.
