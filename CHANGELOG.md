# Changelog

All notable changes to this template are documented here. We follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

If you have forked this template, see **Upgrading Your Fork** below for pulling future infrastructure updates without losing your customizations.

---

## [Unreleased]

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

If you forked this repo and want to pull future updates:

```bash
git remote add upstream https://github.com/GangPan94/antigravity-academic-suite.git
git fetch upstream
git merge upstream/main           # or: git rebase upstream/main
```

Files you likely customized — `GEMINI.md`, `Bibliography_base.bib`, `Quarto/theme-template.scss`, your files in `Slides/` and `Quarto/`, and `.agents/agents/domain-reviewer.md` — may produce merge conflicts. Resolve those in favor of your customizations and pull only the infrastructure improvements.
