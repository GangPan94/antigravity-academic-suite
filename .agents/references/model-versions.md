<!-- CURRENT: Orchestrator (Carbon) | gemini-4-carbon | Gemini Neon (High) | gemini-4-neon-high | Gemini Neon (Medium) | gemini-4-neon-medium | Gemini Helium (Medium) | gemini-helium -->

# Current Model Versions (single source of truth)

**Last verified against Google/Gemini docs:** 2026-12-18

This file is the **one place** that names current Gemini model point versions. Everything else in the template should either refer to tiers abstractly ("newest Flash", "the Pro tier") or point here. `scripts/check-model-versions.sh` flags any **superseded** version that is presented as **current** in the template's user-facing surfaces.

The machine-readable `<!-- CURRENT: ... -->` marker at the top is parsed by the checker — keep it in sync with the table.

| Tier | Current version | Model ID | Notes |
|------|-----------------|----------|-------|
| High-judgment (flagship) | **Orchestrator (Carbon)** | `gemini-4-carbon` | Pairs Gemini Carbon (read-only planner/judgment) with Gemini Helium (fast executor); delivers near-Carbon quality with ~24% less quota and ~19% faster completion than pure Carbon sessions |
| Review/critique (workhorse) | **Gemini Neon (High)** | `gemini-4-neon-high` | Mid-tier powerhouse (1M context, daily quota reset); supports `medium`, `high`, and `xhigh` effort (`Orchestrator (Neon)` / `gemini-pro-orchestrator-neon` available for paired sessions) |
| Mechanical (fast) | **Gemini Helium (Medium)** | `gemini-helium` | High-speed 1M-context agentic workhorse (released 2026-12-18, >40% fewer output tokens and up to 2× faster coding turns than Hydrogen at the same price point); supports `minimal`, `low`, `medium`, `high`, and `xhigh` effort — **never run below `medium` effort** (`low`/`minimal` disallowed) |

## Prior generations

It is fine to mention older versions in **historical** contexts (CHANGELOG entries) or in explicit **"prior generation" / comparison** lines (e.g. comparing new point versions). They must **not** be presented as the current / newest / default model.

- **Gemini 4 Hydrogen / Gemini Hydrogen** (`gemini-4-hydrogen`, `gemini-4-hydrogen-*`) — prior-generation fast execution tier (succeeded by Gemini Helium on 2026-12-18).
- **Gemini 4 Argon / Orchestrator (Argon)** (`gemini-4-argon-*`, `gemini-pro-orchestrator-g1-pro`) — prior-generation Argon tier, scheduled to retire on 2026-11-30 (succeeded by Gemini Carbon / Orchestrator (Carbon)).
- **gemini-3.8-flash** — prior generation lightweight Flash model (succeeded by Gemini 4 Hydrogen, now Gemini Helium).
- **gemini-3.7-flash** and **gemini-3.5-flash** — prior generation Gemini 3.x Flash models.
- **gemini-3.1-pro** — prior generation Gemini 3.x Pro model (succeeded by Gemini Neon / Carbon).
- **gemini-1.5-pro**, **gemini-1.5-flash**, and **gemini-2.0-flash-exp** — legacy Gemini generation models.

The checker allows a line to mention an older version when it carries a marker such as `prior generation`, `retire`, `migrat`, `deprecat`, `or later`, `historical`, a comparison, or an inline `<!-- model-allow -->` comment.

## Update protocol (when Google/Gemini ships a new model)

1. Update the table **and** the `<!-- CURRENT: ... -->` marker above, plus the "Last verified" date.
2. Run `./scripts/check-model-versions.sh` and fix every current-state surface it flags.
3. **Manually grep for superlatives** — `grep -rniE "newest|most capable" README.md GEMINI.md guide/ docs/index.html .agents/rules/` — and re-verify each hit.
4. Add a "Changed — model refresh" entry to `CHANGELOG.md`; leave historical CHANGELOG entries intact.
