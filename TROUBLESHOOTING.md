# Troubleshooting

Top failure modes newcomers hit, with the fix. If you're stuck somewhere else, run `./scripts/validate-setup.sh` — it reports exactly what's missing.

## Environment / setup

### `antigravity: command not found`

Antigravity isn't installed. Install it from [antigravity.google/docs](https://antigravity.google/docs/) (or your OS's package manager). Then re-run `./scripts/validate-setup.sh`.

### `xelatex: command not found`

No TeX Live on the system. Install MacTeX (macOS) or TeX Live (Linux/Windows). Until you do, `compile-latex` and `extract-tikz` are disabled; `deploy` (Quarto) still works.

### `quarto: command not found`

Install Quarto from [quarto.org/docs/get-started](https://quarto.org/docs/get-started/). Until you do, `deploy` and `qa-quarto` are disabled; Beamer workflows still work.

### `pdf2svg: command not found`

Required by `extract-tikz`. `brew install pdf2svg` (macOS) / `apt install pdf2svg` (Debian/Ubuntu) / `dnf install pdf2svg` (Fedora).

### `stata-replication` halts at "stata-mcp not registered"

The Stata pipeline skill needs the [`stata-mcp`](https://github.com/SepineTam/stata-mcp) MCP server. Install once per user:

```bash
antigravity mcp add stata-mcp --scope user -- uvx stata-mcp
```

`uvx` is the `uv` package runner (`brew install uv` if missing). The MCP server requires a local Stata installation — it's a bridge, not a replacement. Once installed, restart your Antigravity session so the MCP server registers.

Verify with `antigravity mcp list` — `stata-mcp` should appear with status `connected`. The skill also halts if Stata itself is not on `PATH`; the install instructions documented in [`stata-replication`](.agents/skills/stata-replication/SKILL.md) Phase 0 cover both pre-flight checks.

### Gemini keeps asking permission for every tool

Out of the box, Antigravity's **Auto** permission preset (paired with the built-in terminal sandbox) handles routine workspace reads, edits, and sandboxed commands automatically while still prompting for network access, `.git/` mutations, or out-of-workspace paths:

- **In the Antigravity App:** Open **Settings > Permissions** (or **Settings > Projects > [Your Project]**) and select the **Auto** preset (recommended default).
- **In the Antigravity CLI (`agy`):** Run `/permissions` to inspect or add `allow` / `deny` grants, or `/config` to check `toolPermission` and `enableTerminalSandbox` in `~/.gemini/antigravity-cli/settings.json`.

Meanwhile, this repository's committed `.agents/hooks.json` guards (`git-guardrails`, `secret-file-guard`, `dirty-tree-guard`, `root-of-trust-guard`, `issue-guard`, `pr-merge-guard`) block destructive actions deterministically even during unattended Auto runs.

## Models and API

### Model configuration and environment variables

If you want to configure the model used by Antigravity or individual agents:

- **Check `ANTIGRAVITY_MODEL` env:** `echo $ANTIGRAVITY_MODEL` — you can set this in your environment to override the default model (e.g., `Orchestrator (Carbon)` / `gemini-4-carbon`, `Gemini Neon (High)` / `gemini-4-neon-high`, or `Gemini Helium (Medium)` / `gemini-helium`).
- **Check App / CLI settings:** verify your active model in the Antigravity model selector or `~/.gemini/antigravity-cli/settings.json`.
- **Check agent frontmatter:** `grep -rn "model:" .agents/agents/` — agents can pin specific tier tokens (`pro`, `flash`, or `inherit`) plus `effort:` (`high` or `medium`; never below `medium` for Helium).
- **Check CI:** any GitHub Actions or other CI that calls `antigravity -p` with `--model`.

Recommended models: `Gemini Helium (Medium)` (`gemini-helium`, never below `medium` effort) as the fast, cost-efficient mechanical tier model, `Gemini Neon (High)` (`gemini-4-neon-high`) for review and critique, and `Orchestrator (Carbon)` (`gemini-4-carbon`) for high-judgment reasoning, auditing, and complex analysis (saving ~24% quota and running faster than pure Carbon sessions).

### `/coarse-review` and other `antigravity -p` skills credit pools

If you run headless subprocess calls (`antigravity -p`), make sure you have sufficient API quota/credits in your Google AI Studio or enterprise billing account. If a background agent or skill fails with a quota or credit exhaustion error even though your interactive session works, check your Google API billing settings. See [Google's documentation](https://ai.google.dev/) for current credit and quota details.

## Compilation / rendering

### `Undefined citation` in Beamer

The `.bib` key isn't in `Bibliography_base.bib`. Run `validate-bib` to cross-check citations against the bib file. The 3-pass XeLaTeX + bibtex sequence in `compile-latex` resolves keys that exist; it can't invent them.

### `Overfull \hbox` warnings

Text exceeds the slide's printable width. Either shorten the offending content, wrap it in a `text width=...` node (for TikZ), or switch to `\resizebox`. `visual-audit` flags these; `proofread` does too.

### Quarto render fails with `No valid input files`

You likely invoked `quarto render` from the wrong cwd. Run it from the repo root. `deploy` handles this automatically.

### HelloWorld.tex fails to compile

`./scripts/validate-setup.sh` first. If XeLaTeX is installed, re-fork a clean copy — you may have edited the sample deck without realizing it. HelloWorld is intentionally minimal and should always compile on a fresh clone.

### `extract-tikz` halts at prevention pre-check

Good — the pre-check caught a P3 (bare `scale=`) or P4 (missing directional keyword on an edge label) violation. Fix the offending line in the Beamer source and re-run. See `.agents/rules/tikz-prevention.md`.

### Slide QA "could not run" (exit 2)

`scripts/slide-qa.py` measures a rendered Quarto deck in headless Chrome, and exit 2 means it measured nothing — the skills then fall back to reading the source. The message names the cause:

- **Playwright missing.** A Homebrew or system Python refuses a plain `pip install`, so install it once in a virtual environment and point the skills at it: `python3 -m venv ~/.venvs/slide-qa && ~/.venvs/slide-qa/bin/pip install playwright`, then `export SLIDE_QA_PYTHON=~/.venvs/slide-qa/bin/python` (add the export to your shell profile). `./scripts/validate-setup.sh` checks it.
- **No browser.** It uses your installed Google Chrome; without one, run `$SLIDE_QA_PYTHON -m playwright install chromium`.
- **Stale render.** The `.qmd` is newer than its `.html` — re-render first, or the numbers describe the old deck.
- **"Math was not typeset"** in a report (not an exit 2): MathJax or KaTeX never loaded, usually offline, so formulas were measured as raw TeX.

## Git / hooks / CI

### Hook script permission denied

`chmod +x .agents/hooks/*.py .agents/hooks/*.sh`. `./scripts/validate-setup.sh` also reports non-executable hooks.

### Pre-compact hook didn't save the plan

The PreCompact hook (`.agents/hooks/pre-compact.py`) writes state to `~/.agents/sessions/<hash>/`. If the state isn't there after compaction:

- Check the hook's exit code: `echo '{}' | python3 .agents/hooks/pre-compact.py` should exit 0.
- Check permissions on `~/.agents/sessions/`.
- Check the session hash matches — compaction logs the hash.

### A handoff appears when a session starts

`session-handoff.py` hands a fresh session the newest `/checkpoint` or `/compress-session` file written in the last 7 days, labelled as notes to verify. It counts as used once a turn runs in that session, so it appears once. To skip it, set `ANTIGRAVITY_HANDOFF=off` in your shell environment; to change the window, set `ANTIGRAVITY_HANDOFF_MAX_AGE_DAYS`.

### `commit` fails with `quality_score.py` below threshold

The script detected issues in changed files. Either fix them (recommended) or re-run `commit` and explicitly tell Gemini **"commit anyway"** or **"skip quality gate"** with a reason — the override is logged in the commit message. (There is no `--skip-quality-gate` CLI flag; the override is a natural-language signal to the skill.)

## Palette / theming

### Beamer and Quarto renderings use different colors

The palette contract broke. Run `./scripts/check-palette-sync.sh` — it reports which color names are missing from one surface. Fix HEX values in **both** `Preambles/header.tex` and `Quarto/theme-template.scss` to match. See `Preambles/README.md` for the full contract.

## R / data analysis

### `here::here()` resolves to the wrong directory

`here` needs a project root marker (`.here`, `.git`, `DESCRIPTION`, or `.Rproj`). If you see wrong paths, create an empty `.here` file at the repo root.

### `sessionInfo.txt` not updated after analysis changes

You ran `03_analyze.R` directly instead of `00_run_all.R`. Re-run `00_run_all.R` (e.g. via the `data-analysis` skill or your usual pipeline runner) — that entrypoint writes the session snapshot as its last step.

## Permissions & sandboxing

### "Prompts still fire under Auto mode"

Antigravity evaluates permissions in strict **`Deny > Ask > Allow`** order across workspace `PreToolUse` hooks (`.agents/hooks.json`), project-level grants (`~/.gemini/config/projects/<project-id>.json`), global grants (`~/.gemini/config/config.json`), and CLI settings (`~/.gemini/antigravity-cli/settings.json`). Run `/permission-check` to inspect which layer or sandbox boundary triggered the prompt (for example, a command requiring network or `.git/` write access outside the terminal sandbox, or an `ask` rule overriding a narrower `allow` rule).

### Keep restricted data off the model

Every file the agent reads is sent to the model provider. Out of the box, `.agents/hooks/secret-file-guard.py` blocks file tools from reading or editing `.env*`, `.pgpass`, and private keys. For research data, [`confidential-data.md`](.agents/rules/confidential-data.md) requires that restricted microdata never leaves the machine, and **Antigravity `deny` grants hold in every permission preset (including Auto and Turbo)**. Add project-level `deny` rules via `/permissions` in `agy` or **Settings > Projects > [Your Project] > Permission Grants** (stored in `~/.gemini/config/projects/<project-id>.json` or globally in `~/.gemini/config/config.json`) naming the paths your data-use agreement covers:

```json
{
  "permissionGrants": {
    "deny": [
      "read_file(**/restricted/**)",
      "read_file(**/confidential/**)",
      "write_file(**/restricted/**)",
      "write_file(**/confidential/**)",
      "edit_file(**/restricted/**)",
      "edit_file(**/confidential/**)"
    ]
  }
}
```

*(In Antigravity's permission engine, denying `read_file` on a path automatically blocks `write_file` and `edit_file` on that path as well; listing all three makes the intent explicit.)* Start from the patterns `confidential-data.md` loads on (`data/**`, `**/raw/**`, `**/*.dta`, `**/*.sav`, `**/restricted/**`, `**/confidential/**`) and keep the ones your data-use agreement covers — denying all of `data/**` also blocks public data you may want the agent to read. Pair deny rules with the rule's discipline (the agent writes code that runs *on* the data; it does not read the data) and with `/disclosure-check` before anything built on the data leaves the machine.

### `permission-check` asks before reading `~/.gemini/`

That's intentional. Host-global config (`~/.gemini/config/` and `~/.gemini/antigravity-cli/settings.json`) can contain unrelated workspace paths and settings. Phase A (repo-local `.agents/hooks.json` and `.vscode/settings.json`) is automatic; Phase B (host-global, with key redaction) requires explicit confirmation. See [SECURITY.md](.github/SECURITY.md) for privacy boundaries.

### Bypass mode still prompts on edits to `.agents/`, `.git/`, `.vscode/`

This is **not a bug.** Per Google Antigravity's [documentation](https://antigravity.google/docs/), a small set of paths are *protected* and never auto-approved without explicit confirmation or classifier approval:

- Directories: `.git`, `.vscode`, `.idea`, `.husky`, `.agents` (carve-outs: `.agents/skills`, `.agents/agents`, `.agents/rules` may still prompt depending on your active policy).
- Files: `.gitconfig`, `.gitmodules`, shell rc files (`.bashrc`, `.zshrc`, `.profile`), `.mcp.json`.

So edits to `.agents/references/`, `.agents/rules/`, `.agents/hooks/`, `.agents/scripts/` may prompt under bypass. Where available, Antigravity's **auto** permission mode routes protected-path writes through a classifier rather than an interactive prompt; toggle visibility in the VSCode mode dropdown by setting `allowDangerouslySkipPermissions: true` in `.vscode/settings.json` and reloading the window.

If you're stuck on bypass and hitting protected-path prompts, two workarounds:

1. **Edit through `run_command`** — `python3 -c '...'` or `python3 << EOF ... EOF` heredoc patterns can write batch updates cleanly without repetitive single-file prompts.
2. **Move customization content out of `.agents/`** when possible — keep field-customization content under `templates/` or root-level documentation that's not protected.

### `.vscode/settings.json` — `antigravity.allowDangerouslySkipPermissions` is the wrong key

The Antigravity VSCode extension expects **`allowDangerouslySkipPermissions: true`** (no `antigravity.` prefix). The prefixed form `antigravity.allowDangerouslySkipPermissions` is silently ignored, leaving the protected-paths gate active even with broad CLI bypass. Fix: drop the `antigravity.` prefix on that one key (`antigravity.initialPermissionMode` keeps its prefix). Reload the VSCode window after editing `.vscode/settings.json` for the change to register.

## Peer-review pipeline

### `review-paper --peer AER` fails with "journal not found"

The target must be in [`.agents/references/journal-profiles.md`](.agents/references/journal-profiles.md). Ships with AER / QJE / JPE / ECMA / ReStud. To add your field's journal, copy [`templates/journal-profile-template.md`](templates/journal-profile-template.md) into `journal-profiles.md` and fill in the 7 schema sections (focus, bar, domain adjustments, methods adjustments, typical concerns, referee-pool weights, optional table format).

### Referees return near-identical reports

They weren't dispositioned. The editor agent should select **two different** dispositions from the 6-way taxonomy (STRUCTURAL / CREDIBILITY / MEASUREMENT / POLICY / THEORY / SKEPTIC). If reports are clones, the editor collapsed selection — usually because the paper is narrow enough that only one taxonomy applies. Try `--peer <journal> --stress` to force adversarial disposition pairing.

### R&R follow-up loses prior round context

Use `--r2` / `--r3` to continue a prior review. The editor agent reloads the previous `quality_reports/peer_review_*/decision.md` and classifies each revision (addressed / partially / deferred / disagreement). If the prior decision file is missing or renamed, the chain breaks — start fresh with `--peer`.

## Surface-sync gate

### `commit` fails at Step 0b with "count drift detected"

`scripts/check-surface-sync.sh` detected a count mismatch (skills / agents / rules / hooks) across docs. The script reports which surface has the stale number. Fix every surface the script flags, then re-run. **Do not bypass** — the gate exists because manual `replace_all` has missed sibling phrasings three times (PRs #70/#76/#78 in v1.5.x).

### Adding a new skill / agent / rule breaks the gate

Expected. The gate counts `.agents/skills/` on disk vs prose assertions. After adding a skill, update the counts in `README.md`, `GEMINI.md` (if mentioned), and `templates/skill-template.md`. The script tells you which are stale.

## Pre-Flight Reports

### Skill halts at "Pre-Flight Report failed — inputs not readable"

The skill couldn't read one of its required inputs (dataset, journal profile, notation registry, `r-code-conventions.md`, etc.). Check the file path in the error, confirm permissions, and confirm that fresh forks have the expected file (e.g., `create-lecture` has a fresh-fork fallback for the notation registry; other skills do not). Do NOT edit the skill to skip Pre-Flight — the point is to catch hallucinated variable names and missing conventions before real work starts.

### Pre-Flight passes but the agent hallucinates anyway

Open an issue with the Pre-Flight Report attached. Either the input schema was incomplete, or the agent ignored the report. Both are bugs worth filing.

## Decision records

### Where do I save an ADR?

`quality_reports/decisions/YYYY-MM-DD_short-description.md` using [`templates/decision-record.md`](templates/decision-record.md). The directory is gitignored like `plans/` and `specs/` — commit only if you want the record visible to others. (Most forkers keep decisions local.)

## Post-Flight Verification / Chain-of-Verification

### `verify-claims` times out or errors

The forked `claim-verifier` agent is conservative by design: it won't mark a claim as verified unless it has evidence. If it times out or errors mid-run, the skill surfaces a warning block instead of silently shipping the draft (fail-closed, like Pre-Flight). The draft is returned as **provisional** — treat it as unverified. Next steps:

- **Retry** with a narrower source scope. `verify-claims --source <specific-paper.pdf>` is faster and more reliable than letting the agent guess.
- **Switch from search_web to direct fetch.** If the agent is timing out on web searches, download the PDF to `master_supporting_docs/` and pass it as `--source`.
- **Downgrade to warning-only** with `--no-fail-closed` if you are actively reading the source yourself and just want a report.

### Verifier says "cannot-verify" on a claim you believe is correct

This is the verifier being honest, not stubborn. It means:

- The source material is inaccessible (paywalled, broken URL, restricted dataset codebook not public).
- The claim is worded in a way that doesn't map to a specific verifiable question (e.g., "this is a promising direction" is an opinion, not a factual claim).
- The evidence exists but in a venue the agent can't reach (conference proceedings behind a login wall, working paper not on arXiv).

Resolution: supply a canonical source (DOI / arXiv / repo path), or accept the `cannot-verify` flag in the final output and manually confirm yourself.

### Integration skill (e.g., `lit-review`) hangs at Post-Flight step

If the invoking skill doesn't return after launching `claim-verifier`, check:

1. `invoke_subagent` tool is available to the invoking skill.
2. The agent's `allowed-tools` include what it needs (`read_url_content`, `search_web`, `view_file`).
3. Network access: search_web + read_url_content require internet; on an offline fork they must be disabled or the verifier gated behind a check.

If blocked, bypass with `--no-verify` for the current run. File an issue if the hang persists.

### Opting out of Post-Flight

Every affected skill accepts `--no-verify` to skip the Post-Flight step. Use when:

- You are iterating rapidly and verifying yourself.
- You have already fact-checked the sources manually.
- CoVe's extra ~2× token cost is blocking a tight budget.

Do **not** opt out when:

- Producing a deliverable for external readers (literature review for a committee, R&R response for an editor, grant-proposal lit survey).
- The draft contains >5 citations you haven't personally verified.
- `lit-review` just returned results — the most common hallucination vector in the whole template.

## `check-skill-integrity` failures

The surface-sync gate now chains `check-skill-integrity.py` after the count-sync check. It runs four mechanical parity checks (frontmatter↔body tools, argument-hint↔body flags, internal anchor resolution, rule↔skill keyword parity) and reports P0/P1/P2 findings per file.

### P0: body invokes tool X but frontmatter allowed-tools is [...]

The skill's Steps/Workflow section says to use a tool (typically `invoke_subagent` to spawn an agent, or `write_to_file`/`replace_file_content`) but the frontmatter `allowed-tools` array doesn't list it. Runtime behavior: the skill will hit a tool-permission error or silently skip the step. Fix: add the missing tool to `allowed-tools`.

### P1: anchor `#foo` not found in path/to/file.md

An internal markdown link `[text](path#anchor)` targets a heading that doesn't exist. Either the heading was renamed, the anchor slug was hand-typed and doesn't match the GitHub-flavored-markdown transform of the heading, or the link target file is wrong. Fix: either update the anchor to match an existing heading, or add the missing heading.

### P2: body documents `--foo` as option flag but argument-hint is '...'

A flag is described in the skill's body (in a table, a list, or with opt-out language) but doesn't appear in the one-line `argument-hint`. Users won't discover the flag from the hint. Fix: append the flag to `argument-hint` (or remove it from the body if it's not a real option).

### P0: rule foo.md lists this skill in paths: but the skill body contains none of [...]

A rule's `paths:` claims the skill follows the rule's protocol, but the skill body doesn't mention the protocol's keywords. Either add the protocol to the skill (preferred) or remove the skill from the rule's `paths:`. The keyword map lives in `scripts/check-skill-integrity.py` under `RULE_KEYWORDS` — new rules need an entry there.

### False positives and regex tuning

If a finding looks wrong (e.g., a shell command flag being treated as a skill flag, or an example link being treated as a real link), the regex in `scripts/check-skill-integrity.py` needs tuning. Shared helper: `strip_code()` blanks out inline code spans and fenced code blocks. For new classes of false positive, add an exclusion to the relevant check and document it inline.

## Scheduling autonomous work

### `schedule` timer or cron dies when my session closes

By design. A one-shot timer or recurring cron scheduled via the `schedule` tool runs in the background. However, if the Antigravity terminal session is closed or terminated (e.g., if you close the terminal, your system goes to sleep, or the session is exited), the background tasks will stop.

For **background work within an active workspace**, the `schedule` tool is perfect. For anything that must run on a strict, persistent server, ensure the workspace environment remains active or run the task as a cron job on your host system (e.g., via standard system `cron` or `launchd`). See `.agents/references/audit-pet-peeves.md` entry 17 for detail on using the `schedule` tool.

### PreCompact keeps blocking even after I approved the plan

You probably have `ANTIGRAVITY_PRECOMPACT_BLOCK_ON_DRAFT=1` set in your environment. The hook blocks compaction at most **once** per DRAFT plan — subsequent compactions of the same plan proceed normally. If it's blocking repeatedly, either the plan's status line hasn't been updated from DRAFT to APPROVED/IN_PROGRESS (check the plan file header), or you've got a different DRAFT plan every time (the hook tracks by plan path). Unset the env var to disable the guard entirely: `unset ANTIGRAVITY_PRECOMPACT_BLOCK_ON_DRAFT`.

## Still stuck?

- Read the [guide's troubleshooting section](https://gangpan94.github.io/antigravity-guide/chapters/11-appendix.html#troubleshooting) for longer-form recovery scenarios.
- Open an issue at <https://github.com/GangPan94/antigravity-academic-suite/issues> — the bug-report template asks for the environment details we need to help.
