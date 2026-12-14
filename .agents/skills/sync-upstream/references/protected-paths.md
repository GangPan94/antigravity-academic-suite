# Protected Paths & Customization-Safe Merge Rules

When syncing a fork (or a repository created from the GitHub **Use this template** button) with upstream `GangPan94/antigravity-academic-suite`, changes are classified into four tiers so new template features never overwrite your project customizations.

---

## Tier A — Always-Protected User Setup & Content (`keep-ours` default)

These files hold project identity, field-specific rules, custom palettes, bibliography, or research content:

| Path / Prefix | Why It Is Protected | Default Action |
|---|---|---|
| `GEMINI.md` | Project name, institution, Beamer/Quarto tables, project state | `keep-ours` |
| `MEMORY.md` | Project-specific `[LEARN]` entries | `keep-ours` |
| `Bibliography_base.bib` | Your `.bib` entries | `keep-ours` |
| `voice-profile.md` | Author writing voice profile from `/voice-profile` | `keep-ours` |
| `.agents/agents/domain-reviewer.md` | Discipline-calibrated review lenses (`/onboard`) | `keep-ours` |
| `.agents/rules/knowledge-base-template.md` | Project notation, applications, and `paths:` globs | `keep-ours` |
| `.agents/rules/beamer-quarto-sync.md` | Lecture file mapping | `keep-ours` |
| `.agents/rules/r-code-conventions.md` | Field-specific R conventions | `keep-ours` |
| `.agents/WORKFLOW_QUICK_REF.md` | Personal non-negotiables and quick reference | `keep-ours` |
| `Preambles/header.tex` | Custom Beamer preamble & color palette (two-surface contract) | `keep-ours` |
| `Quarto/theme-template.scss` | Custom Quarto SCSS theme & palette (two-surface contract) | `keep-ours` |
| `.agents/settings.json` | Custom workspace permissions / statusline | `keep-ours` (or `selective-merge`) |
| `.vscode/settings.json` | Local IDE workspace preferences | `keep-ours` |
| `Slides/`, `Quarto/`, `Figures/`, `docs/`, `explorations/`, `master_supporting_docs/`, `data/`, `output/`, `scripts/R/`, `R/`, `man/`, `vignettes/`, `inst/`, `replication_package/` | User manuscripts, decks, figures, data, and analysis outputs | `keep-ours` |
| Any path in `preferences.protected_paths` (`.agents/state/upstream-sync.json`) | User-declared custom files (via `upstream_sync.py protect <path>`) | `keep-ours` |
| Any file with 3-way overlap (`merge-base..HEAD` and `merge-base..upstream/main`) | Modified locally in your fork AND modified upstream | `keep-ours` (review diff) |

> **Local-only files** (your own papers, scripts, custom skills under `.agents/skills/<your-skill>/`, custom agents/rules) do not exist in `upstream/main` and remain untouched automatically.

---

## Tier B — Shared Inventory & Root-of-Trust Contracts (`selective-merge`)

- **`README.md` and `templates/skill-template.md`**: Carry skill/agent/rule/hook counts and the `<!-- surface-sync-table: skills -->` inventory table. If you archived or deleted skills via `/manage-skills`, take upstream prose updates selectively or re-run `python3 .agents/skills/manage-skills/scripts/skill_manager.py --sync-only --project .` after merging so counts and tables stay consistent with your active catalog.
- **Palette contract (`Preambles/header.tex` <-> `Quarto/theme-template.scss`)**: Always verify both files agree with `./scripts/check-palette-sync.sh` after any merge.
- **Root-of-trust files (`.agents/hooks.json`, `.agents/settings.json`, `.agents/settings.local.json`, `.agents/hooks/*`, `.githooks/*`)**:
  `root-of-trust-guard.py` blocks shell writes (`git checkout`, `cp`, `rm`, redirections) targeting these paths. Whenever a root-of-trust file needs restoring or selective merging, inspect with `view_file` and apply edits via `write_to_file` or `replace_file_content`.

---

## Tier C — Pruned Demos & `/manage-skills` Archived Catalog

- **Deleted `HelloWorld` demos (`Slides/HelloWorld.tex`, `Quarto/HelloWorld.qmd`)**: If removed during `/onboard` or manually, upstream updates to demo files are **not** resurrected.
- **Archived or deleted skills**: If `.agents/archive/skills/manifest.json` lists a skill (or a skill directory was deleted locally in your fork), upstream additions or edits under `.agents/skills/<name>/` are flagged `skip_pruned` so they do not silently re-enter active context.

---

## Tier D — Safe Upstream Infrastructure (`take-upstream`)

Unmodified files under `.agents/skills/`, `.agents/agents/`, `.agents/rules/`, `.agents/hooks/`, `.agents/references/`, `scripts/`, `templates/`, and `tests/` that have no local edits are merged cleanly from `upstream/main`.

---

## Forked Repositories vs. "Use This Template" Clones

- **GitHub Fork** (`merge-base HEAD upstream/main` exists): `upstream_sync.py plan` computes exact 3-way diffs (`merge-base..HEAD` vs `merge-base..upstream/main`), isolating every file you customized from every file only upstream touched.
- **"Use this template" Clone** (unrelated git histories): `upstream_sync.py plan` detects `unrelated_histories: true`, falls back to 2-way comparison + placeholder/customization heuristics, and guides a non-destructive branch sync (`--allow-unrelated-histories` with `--no-commit` or selective cherry-pick/checkout) while protecting every Tier A file and auditing against placeholder resurrection.
