# Project Memory

Corrections and reusable learnings that persist across sessions.
When a mistake is corrected or a pattern is established, append a `[LEARN:category]` entry below.

> **Two-tier memory:** `MEMORY.md` (committed) holds project-wide patterns shared across collaborators and machines; `.agents/state/personal-memory.md` (gitignored) holds local machine notes.

---

## Core Workflow Patterns

[LEARN:workflow] Spec-then-plan reduces rework on complex tasks (>1 hour or >3 files): clarify requirements first via `ask_question`, save the spec in `quality_reports/specs/YYYY-MM-DD_description.md`, get approval, then draft and execute the plan.

[LEARN:workflow] Plans, specs, and session logs live on disk (not only in conversation) so decisions survive context compaction and session boundaries.

[LEARN:workflow] Context survival before compression: update `MEMORY.md` with `[LEARN]` entries, ensure the session log is current, save active plans to disk, and document open questions.

## Antigravity Customization Standards

[LEARN:antigravity-agents] Custom agent YAML frontmatter in `.agents/agents/*.md` requires valid YAML list syntax (`- tool_name`) for `tools:`. Comma-separated scalar strings cause silent parser failures.

[LEARN:antigravity-spec] Project customization layout:
- Lifecycle hooks live in `.agents/hooks/` and are registered in `.agents/hooks.json`.
- Project-scoped MCP servers live in `.agents/plugins/<plugin_name>/mcp_config.json` (alongside `plugin.json`), reading credentials from `${env:VAR}` rather than hardcoded secrets.
- Canonical skills live at `.agents/skills/<skill-name>/SKILL.md` (uppercase `SKILL.md` required for cross-platform Linux/CI discovery) with `name` and `description` in frontmatter.
- Rules live in `.agents/rules/*.md` (keep individual rules concise and under 24 KB).

## Verification Architecture

[LEARN:pattern] Independent verification beats single-pass self-review:
1. **Critic-fixer loop** (`/qa-quarto`, `/review-paper --adversarial`) — adversarial role separation until no new issues surface.
2. **Cross-artifact review** (`/review-paper` + `/review-r` + `/audit-reproducibility`) — verifies manuscript numbers against code and generated outputs.
3. **Post-flight verification / CoVe** (`/verify-claims` + `claim-verifier`) — checks factual claims and citations in a fresh isolated context that never saw the draft.

[LEARN:safety] Never commit raw/restricted data, local paths (`/Users/...`, `/home/...`), or credentials (`WRDS_PASSWORD`, API keys). Keep `quality_reports/diagnoses/` and `.agents/state/` gitignored.

---

<!-- Append new [LEARN:category] entries below. Most recent at bottom. -->
