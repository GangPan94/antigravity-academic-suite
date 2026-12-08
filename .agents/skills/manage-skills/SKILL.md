---
name: manage-skills
description: "Archive, restore, or permanently delete unused skills to debloat Antigravity's active skill context while automatically updating GEMINI.md, README.md tables and counts, relative cross-references, and rule paths so pre-commit gates stay green. Use when the user wants to prune, archive, restore, or audit their active skill catalog after /onboard."
argument-hint: "[--status] [--archive <skills...>] [--restore <skills...>] [--delete <skills...>] [--unmatched] [--category <cat>] [--dry-run] [--sync-only]"
allowed-tools: ["view_file", "write_to_file", "replace_file_content", "run_command", "list_dir", "grep_search", "ask_question"]
disable-model-invocation: true
---

# `/manage-skills` — Skill Catalog Archiving & Debloating

Keep Antigravity's active skill catalog focused on your actual project without breaking repository links or pre-commit quality gates.

**Archive vs. Delete:**
- **Archive (`--archive`)** moves selected skill directories out of `.agents/skills/` into `.agents/archive/skills/` (with a `manifest.json` and `README.md`). Because Antigravity only auto-discovers `.agents/skills/*/SKILL.md`, archiving **immediately removes those skills from active context** while remaining **100% reversible** via `--restore`.
- **Delete (`--delete`)** permanently removes selected skill directories from disk (from `.agents/skills/` or `.agents/archive/skills/`).
- Both actions automatically update `README.md` (table + counts), `GEMINI.md` (`Skills Quick Reference` + counts), `templates/skill-template.md`, relative markdown links across the repo, and rule `paths:` / `globs:` frontmatter so `./scripts/check-surface-sync.sh` and `scripts/check-links.py` stay green.

## What this skill does NOT do

- Does **not** modify `.agents/hooks/`, `.agents/settings.json`, or historical entries in `CHANGELOG.md`.
- Does **not** archive or delete `manage-skills` itself (protected).
- Does **not** run destructive mutations without first previewing with `--dry-run` and getting user confirmation.

---

## Workflow

### 1. Inspect Current Catalog (`--status` or no arguments)

Run the deterministic inventory check:

```bash
python3 .agents/skills/manage-skills/scripts/skill_manager.py --status --project .
```

Present a compact summary showing:
- Active skill count vs. archived skill count
- If `.agents/state/feature-discovery.json` has an `/onboard` profile: matched vs. unmatched counts and categories
- Otherwise: available categories and counts (noting that `--unmatched` requires `/onboard` first, or the user can pick categories / explicit skill names)

If `/manage-skills` was invoked with **no arguments**, call `ask_question` (`is_multi_select: false`) to ask what the user wants to do:
- *"(Recommended) Archive unmatched skills into .agents/archive/skills/ (reversible — frees active context)"*
- *"Archive a specific category or named skills"*
- *"Restore previously archived skills"*
- *"Permanently delete unused skills"*
- *"Keep all skills active as-is"*

### 2. Preview Changes (`--dry-run` — Mandatory Before Mutating)

Always run `skill_manager.py` with `--dry-run` first so the user sees the exact target list, warnings (if any core workflow skills are named), and files whose pointers/counts will be updated:

```bash
python3 .agents/skills/manage-skills/scripts/skill_manager.py --archive <skills...> --dry-run --project .
```

Wait for explicit user confirmation before proceeding whenever `--delete`, `--archive --unmatched`, or `--archive --category` affects multiple skills.

### 3. Execute the Approved Action

Run `skill_manager.py` with the confirmed mode:

- **Archive:** `python3 .agents/skills/manage-skills/scripts/skill_manager.py --archive <skills...> --project .` (or `--unmatched` / `--category <cat>`)
- **Restore:** `python3 .agents/skills/manage-skills/scripts/skill_manager.py --restore <skills...> --project .` (use `all` to restore every archived skill)
- **Delete:** `python3 .agents/skills/manage-skills/scripts/skill_manager.py --delete <skills...> --project .`
- **Sync pointers only:** `python3 .agents/skills/manage-skills/scripts/skill_manager.py --sync-only --project .`

### 4. Verify Gates

Run the consistency checks after any mutation:

```bash
./scripts/check-surface-sync.sh
python3 scripts/check-links.py
```

If `check-links.py` notes newly created untracked files (such as `.agents/archive/skills/README.md` or restored `SKILL.md` files), remind the user that staging them with `git add` includes them in tracked-file link checks. Report a concise summary of what moved/updated and any `changelog_advisory` returned by the script.

---

## Flags

- `--status` — Report active, archived, stack-matched, and unmatched skill counts and categories without modifying files.
- `--archive` — Move named skills (or `--unmatched` / `--category` selections) to `.agents/archive/skills/` and update all pointers and counts.
- `--restore` — Move archived skills (or `all`) back to `.agents/skills/` and restore their saved links, rule paths, and table entries.
- `--delete` — Permanently delete named skills (or `--unmatched` / `--category` selections) from disk and update all pointers and counts.
- `--unmatched` — Target active skills outside your `/onboard` stack profile in `.agents/state/feature-discovery.json` (core workflow skills are exempt).
- `--category` — Target active skills belonging to a named category (e.g., `stata`, `quarto`, `slides`, `python`, `r`).
- `--dry-run` — Preview target skills and affected files without modifying anything on disk.
- `--sync-only` — Re-sync `README.md`, `GEMINI.md`, relative links, and counts to match the current `.agents/skills/` directory without moving or deleting skills.

## Cross-References

- [`../onboard/SKILL.md`](../onboard/SKILL.md) — Configures your project stack profile and advises on post-onboarding skill management.
- [`../discover-features/SKILL.md`](../discover-features/SKILL.md) — Filters feature spotlights to your active stack without removing skills.
- [`scripts/skill_manager.py`](scripts/skill_manager.py) — Deterministic archive/restore/delete and pointer-synchronization engine.
- [`../../../GEMINI.md`](../../../GEMINI.md) — Project configuration and `Skills Quick Reference` kept in sync by this skill.
