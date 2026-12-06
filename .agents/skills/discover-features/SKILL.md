---
name: discover-features
description: Spotlight 2 unexplored or backstage-triggered skills matched to your project stack using a 4-state mastery model (unseen, backstage, sampled, mastered). Use on-demand or on a schedule from /onboard to solidify background automation and discover hidden workflows.
argument-hint: "[--all] [--status] [--mark <skill>] [--dismiss <skill>] [--snooze <skill>] [--unattended]"
allowed-tools: ["view_file", "run_command"]
---

# `/discover-features` — Personalized Feature Discovery Digest

Surface high-leverage skills from this repository that you either have not explored yet (`unseen`) or that Antigravity triggered behind the scenes (`backstage`) or only briefly sampled (`sampled`), matched to your `/onboard` profile and live workspace files.

---

## Mastery Model

Usage is tracked passively by `.agents/hooks/skill-usage-tracker.py` (`Stop` hook) plus workspace artifact inspection in `.agents/state/feature-discovery.json` (gitignored):

| State | Definition | Digest Behavior |
|---|---|---|
| `unseen` | 0 explicit and 0 backstage triggers | Eligible for **Slot 1** (new discovery matched to stack) |
| `backstage` | Triggered in transcript or inferred from artifacts without `/skill` | Prioritized for **Slot 2** ("make visible" spotlight) |
| `sampled` | Invoked explicitly 1–2 times | Eligible for **Slot 2** "go deeper" tip after a 30-day cooldown |
| `mastered` | Invoked explicitly 3+ times, or marked `got it` / `--mark` | Retired from reminders |
| `dismissed` | Marked `--dismiss` or `skip <skill>` | Retired from reminders |

---

## Workflow

### 1. Handle Direct Management Flags First

- If `--status` was passed: run `python3 .agents/skills/discover-features/scripts/discovery_engine.py status --project .` and present a concise breakdown of `unseen`, `backstage`, `sampled`, `mastered`, and `dismissed` skills.
- If `--mark <skill>` was passed: run `python3 .agents/skills/discover-features/scripts/discovery_engine.py mark <skill> --project .` and confirm retirement.
- If `--dismiss <skill>` was passed: run `python3 .agents/skills/discover-features/scripts/discovery_engine.py dismiss <skill> --project .` and confirm dismissal.
- If `--snooze <skill>` was passed: run `python3 .agents/skills/discover-features/scripts/discovery_engine.py snooze <skill> --days 30 --project .` and confirm the 30-day snooze.
- If the user replied conversationally in an existing digest thread (e.g., `got it <skill>`, `remind later <skill>`, `skip <skill>`, `skip <category>`), run the matching engine command (`mark`, `snooze`, `dismiss`, or `exclude-category`) and confirm concisely.

### 2. Generate the Digest (Default, `--all`, or `--unattended`)

1. Run the deterministic selector:
   ```bash
   python3 .agents/skills/discover-features/scripts/discovery_engine.py recommend --project . --record
   ```
   *(Pass `--all` if the user requested `--all`.)*
2. If `exhausted: true`:
   - Report that all stack-matched skills have been explored or mastered.
   - Suggest running `/discover-features --all` to explore the rest of the catalog, or pausing the automation in the Automations dashboard.
   - In `--unattended` mode, do not ask interactive questions; print the short completion note and stop.
3. For each of the returned `recommendations` (normally 2: Slot 1 `unseen`, Slot 2 `backstage` / `go_deeper` / 2nd `unseen`), inspect the header/usage section of its `SKILL.md` (path given in JSON) with `view_file` if you need an exact starter command or flag detail. Consult [references/catalog-tiers.md](references/catalog-tiers.md) for companion agents/rules if helpful.
4. Output a compact **~25–35 line digest**:

```markdown
## Feature Discovery Digest (YYYY-MM-DD)
Stack progress: X mastered · Y sampled · Z backstage · W unseen

### 1. Unseen Spotlight: `/<skill-name>` *(Slot 1)*
- **What it does:** <1–2 crisp sentences + why it fits this repo right now, citing real workspace files from `workspace_evidence` if present>.
- **Companions:** <companion agents/rules inline, if any>
- **Try it:** `/<skill-name> <concrete-starter-or-flag>`

### 2. Solidify Spotlight: `/<skill-name>` *(Backstage / Go Deeper)*
- **Why it surfaced:** <If `backstage`: "Antigravity used this behind the scenes on <last_backstage>." If `go_deeper`: "You used `/<skill-name>` <explicit_count>x — try unused flag `<unused_flags[0]>` to unlock deeper mode.">
- **What to know:** <1–2 sentences on what it actually checks or unlocks>.
- **Try it:** `/<skill-name> <starter-or-flag>`

---
Reply `got it <skill>` (retire), `remind later <skill>` (30 days), `skip <skill>` / `skip <category>`, or run `/discover-features --status`.
```

5. **Unattended discipline (`--unattended`):** Never call `ask_question`, never edit tracked repository files, and output only the digest (or exhaustion note).

---

## Flags

- `--all` — Include the full catalog across all disciplines/toolchains rather than filtering to your `/onboard` stack.
- `--status` — Show counts and lists of `unseen`, `backstage`, `sampled`, `mastered`, and `dismissed` skills without recording a new digest.
- `--mark` — Manually mark `<skill>` as mastered (`got it`) so it is retired from future reminders.
- `--dismiss` — Permanently hide `<skill>` from future digests.
- `--snooze` — Snooze `<skill>` for 30 days before it can be spotlighted again.
- `--unattended` — Run in scheduled background mode (non-interactive; never prompts or modifies tracked files).

## Cross-References

- [`.agents/skills/onboard/SKILL.md`](../onboard/SKILL.md) — Configures the `/discover-features` schedule and seeds `.agents/state/feature-discovery.json`.
- [`references/catalog-tiers.md`](references/catalog-tiers.md) — Tier 1/2/3 groupings, archetype/toolchain mapping, and companion agents/rules.
- [`scripts/discovery_engine.py`](scripts/discovery_engine.py) — Deterministic selector, artifact fallback, and state mutator.
- [`.agents/hooks/skill-usage-tracker.py`](../../hooks/skill-usage-tracker.py) — Passive `Stop` hook separating explicit `/skill` runs from backstage triggers.
