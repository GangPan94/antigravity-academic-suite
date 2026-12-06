# Contributing to Antigravity Academic Workflow Suite

Thanks for contributing. This template is built from self-contained modules with strict verification discipline so improvements carry smoothly across forks.

---

## Repository Layout

| Contribution Type | Location | Format |
|---|---|---|
| **Skill** (reusable playbook / slash command) | `.agents/skills/<name>/SKILL.md` | Folder containing `SKILL.md` plus optional `references/`, `scripts/`, `templates/`. |
| **Agent** (specialized subagent) | `.agents/agents/<name>.md` | Single Markdown file with YAML frontmatter. |
| **Rule** (always-on or path-scoped constraint) | `.agents/rules/<name>.md` | Single Markdown file (keep under 24 KB). |
| **Hook** (lifecycle guard or notice) | `.agents/hooks/` + `.agents/hooks.json` | Executable Python/shell script registered in `.agents/hooks.json`. |
| **Template** | `templates/` | Reusable scaffold (`.md`, `.yaml`, `.tex`). |

---

## Core Standard: Ground Claims and Verify Changes

- Every skill must encode concrete, actionable steps and clear scope boundaries (*when to use* and *what it does not do*).
- Agents must fail honestly when evidence or verification is missing rather than guessing or hand-waving.
- Analysis scripts and numeric outputs must remain reproducible without hardcoded personal paths (`/Users/...`, `/home/...`, `C:\Users\...`).

---

## Adding a Skill

Create `.agents/skills/<name>/SKILL.md` (exact uppercase `SKILL.md` filename is required for Linux/CI discovery).

**Required frontmatter:**

```yaml
---
name: your-skill-name           # kebab-case, matches the folder
description: One or two sentences. Lead with WHEN to use it and trigger
  phrases, because Antigravity selects skills from this field.
---
```

Keep the body under 500 lines where practical (split detailed tables or references into `references/`).

**Checklist:**
- [ ] Frontmatter has `name` and `description`.
- [ ] Folder name matches `name` and uses uppercase `SKILL.md`.
- [ ] Added a row to the `<!-- surface-sync-table: skills -->` table in `README.md` and updated the count summary.
- [ ] External dependencies (CLI tools, packages) are explicitly documented.

---

## Adding an Agent

Create `.agents/agents/<name>.md`.

**Required frontmatter (Antigravity requires a YAML sequence for `tools:` — never a comma-separated scalar string):**

```yaml
---
name: your-agent-name
description: What the agent checks or builds, and when to invoke it.
tools:
  - view_file
  - grep_search
  - find_by_name
  - list_dir
model: flash        # pro | flash | inherit
effort: high        # medium | high
mainAgent: true
subagent: true
---
```

**Checklist:**
- [ ] `tools:` uses YAML list syntax (`- tool_name`).
- [ ] `model:` uses `pro`, `flash`, or `inherit`, and `effort:` respects the tier floor (`>= medium`).
- [ ] Added a row to the `<!-- surface-sync-table: agents -->` table in `README.md` and updated the count summary.

---

## Verification Before Opening a Pull Request

Run these checks from the repository root:

```bash
./scripts/validate-setup.sh
./scripts/check-surface-sync.sh
python3 scripts/check-links.py
python3 scripts/check-staleness.py
python3 scripts/check-repo-hygiene.py
./scripts/check-palette-sync.sh
```

By contributing, you agree that your contributions are licensed under the repository's [MIT License](../LICENSE).
