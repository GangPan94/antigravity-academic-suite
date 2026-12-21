# Scheduled & Background Routines

The loop-first half of the workflow: recurring scholarly chores that should run *on a schedule* on your machine and surface only when they find something — not when you remember to run them. In Google Antigravity, persistent recurring tasks run as **Scheduled Automations** (`sidecar.json` background sidecars with `"builtin": "schedule"`, created interactively via `/automation` or `/schedule`), while short waits inside an active conversation use the in-turn `schedule` tool.

> **Local-first by design:** All scheduled automations in this setup run locally on your machine against your local checkout (when your machine is awake and Antigravity is running), so gitignored local state (`.agents/state/`), local R/Stata/Python installations, and DUA-governed local data directories stay on your workstation without being uploaded to a third-party cloud VM.

## Standing routines

| Routine | Interval | What it does | Push when |
|---|---|---|---|
| **Reproducibility drift** | nightly | Re-run `/audit-reproducibility` against the passport (or run `scripts/nightly-repro-check.sh`); diff stale claims | any FAIL (not EXPLAINED) |
| **Literature delta** | weekly | `/lit-review` sweep on your saved topics (`--reuse-conversation` so each run compares against last week's thread) | new directly-relevant work |
| **Feature discovery & upstream scan** | weekly / biweekly (configured during `/onboard`) | `/discover-features --unattended` and `/sync-upstream --check --unattended` in dedicated ongoing threads (`--reuse-conversation`) | new stack-matched skills or upstream template updates |
| **Memory promotion** | monthly (or manual) | Draft five-critic report into `quality_reports/memory_promotion_<date>.md` via `/promote-memory` without auto-editing `MEMORY.md` | candidate learnings ready for your approval |
| **Inbox triage** | daily / weekdays | `/triage-inbox` — referee requests, R&R deadlines, co-author asks against your local tracker | action proposed (always human-gated) |

**User-only skills in unattended prompts:** Skills marked `disable-model-invocation: true` (such as `/triage-inbox` or `/promote-memory`) do not auto-activate from a bare slash name in an unattended prompt. Write the automation prompt explicitly as *"Read `.agents/skills/<name>/SKILL.md` and follow its unattended protocol"* — or let `/onboard` scaffold the automation for you.

**Push-on-failure, silence-on-success.** A nightly job that notifies "all good" every day trains you to ignore it. Scheduled checks notify only on a real finding; a quiet run leaves only its transcript/log entry.

## Event-driven, not just scheduled

The nightly reproducibility job is the *backstop*. The *immediate* signal is the [`claim-reconcile`](../hooks/claim-reconcile.py) lifecycle hook (`PostToolUse` + `PreInvocation`): the moment an analysis script or `output/` artifact is edited via Antigravity file tools, it queues a stale-claim notice and injects a `systemMessage` reminder before the next model call pointing you at `/audit-reproducibility` — so you catch drift during analysis, not the next morning.

## Setting one up

Use Antigravity's built-in `/automation` (or `/schedule`) workflow. Under the hood, Antigravity writes `<configDir>/sidecars/<sidecar-id>/sidecar.json` (typically under `~/.gemini/config/sidecars/`) with `"builtin": "schedule"`, a timezone-prefixed 5-field cron expression (`CRON_TZ=<IANA_zone> <cron>`), and `agentapi new-conversation`:

```json
{
  "builtin": "schedule",
  "args": [
    "CRON_TZ=America/New_York 0 6 * * *",
    "agentapi",
    "new-conversation",
    "--",
    "Read .agents/skills/audit-reproducibility/SKILL.md and check all claims in quality_reports/passports/ against current outputs. If any claim FAILs (not EXPLAINED), summarize affected tables; otherwise finish quietly."
  ],
  "restart_policy": "always",
  "display_name": "Nightly Reproducibility Audit",
  "description": "Every day at 6:00 AM (America/New_York), audits manuscript numeric claims against regenerated outputs.",
  "agent_permissions": {
    "access_grants": [
      "read_file(/absolute/path/to/project)"
    ]
  }
}
```

Key operational rules from Antigravity's automation runtime:
- **Every new automation starts DISABLED:** After creating an automation, you must explicitly review its permissions and click **Enable** on the automation card or in the **Scheduled Tasks / Automations** panel (`sidecar://dashboard`).
- **Fresh conversation vs. ongoing thread:** By default each cron trigger starts a fresh conversation. Pass `"--reuse-conversation"` immediately after the cron string in `args` when runs should accumulate in one thread (e.g., weekly literature delta or feature discovery digests).
- **Zero-token local option:** `scripts/nightly-repro-check.sh` runs the reproducibility check purely as a local shell/R/Stata job via macOS `launchd` or Unix `cron` without spending model tokens on clean nights.

## Guardrails for unattended runs

- **Never point an unattended loop at a submission portal, restricted microdata export, or a co-author's inbox without a human gate.** Automations *propose*; a human *sends*. (`/triage-inbox` never auto-sends; [`git-guardrails.py`](../hooks/git-guardrails.py) blocks destructive git and direct `main` commits/pushes, and [`secret-file-guard.py`](../hooks/secret-file-guard.py) blocks reading `.env*`, `.pgpass`, and private keys.)
- **Say what "done" means, and which stops you want.** In an unattended run a model can stop early with a status summary instead of completing the check. State the completion condition and acceptable stops explicitly in the prompt — e.g. *"continue until every passport claim is checked; stop early only if a required input file is missing, and report which file blocks it"* — while keeping human gates for anything irreversible.
- **Bound the cost.** A nightly passport reconciliation or weekly lit-delta is cheap; a nightly 7-agent `/seven-pass-review` is not — test a single run first and check `/usage`.
- **Least-privilege `agent_permissions.access_grants`.** Scope each automation's `access_grants` in `sidecar.json` strictly to the specific `read_file(...)`, `write_file(...)`, `command(<binary subcommand>)`, or `mcp(<server>/<tool>)` permissions it actually needs — never grant broad wildcards (`command(*)`, `read_file(*)`, `mcp(*)`), and never attach write-capable email/calendar MCP tools to a repo-only check.

## Choosing a scheduling mechanism

Antigravity and your local OS offer **three** complementary ways to schedule recurring or delayed work locally:

| | Scheduled Automations (`/automation`) | In-session `schedule` tool | OS `cron` / `launchd` (`nightly-repro-check.sh`) |
|---|---|---|---|
| Runs on | your machine (Antigravity sidecar) | your machine (active conversation) | your machine (OS scheduler) |
| Requires machine awake | **Yes** | **Yes** | **Yes** |
| Requires open chat session | **No** | **Yes** | **No** |
| Persistent across app restarts | **Yes** (`restart_policy: "always"`) | No (session-scoped unless `IsDaemon: true`) | **Yes** |
| Model tokens on clean runs | 1 turn per run | 1 turn per trigger | **Zero** (pure shell/R/Stata) |
| Permission scoping | per-automation `access_grants` + explicit user **Enable** | inherits active session permissions & hooks | standard OS user permissions |

### What this means for research workflows

- **Nightly reproducibility check on local data** → **OS `cron`/`launchd` (`scripts/nightly-repro-check.sh`)** for zero-token checks, or a **Scheduled Automation** when you want an agent summary of drift.
- **Restricted-use microdata** → Keep strict `read_file(...)` deny grants active in your project permission settings (`confidential-data.md`) so scheduled or interactive agents can execute approved aggregation scripts (if permitted by your DUA) without ever reading raw microdata into model context.
- **Weekly literature delta, monthly `/promote-memory` council, or `/discover-features` digest** → **Scheduled Automations** (with `--reuse-conversation` for ongoing digest threads).
- **Waiting on a background simulation, build, or long calculation inside an active turn** → **In-session `schedule` tool** (`DurationSeconds` timer) or background `run_command` task wakeup (never `sleep` in the shell).

## Push on failure, silence on success

**A nightly job that reports "all good" every day trains you to ignore it.** By the time it reports something real, it has been noise for a month and you skim past it.

Scheduled checks notify **only when a human is needed**:

- **Failure** → surface a notification or summary with the failing gate, the artifact path, and the exact command to reproduce.
- **Success** → record the run in the log/transcript, say nothing.
- **Did not run** → this is a **failure**, not silence. A check that could not run is not a passing check, and a scheduler that fails quietly is indistinguishable from one reporting clean. Alert on a missing input or crashed runner as loudly as on a red gate.

## Cross-references

- Built-in `/automation` skill — interactive 6-step wizard for creating and verifying scheduled sidecars.
- [`.agents/hooks/claim-reconcile.py`](../hooks/claim-reconcile.py) — the event-driven numeric-claim reconciliation hook.
- [`.agents/hooks/secret-file-guard.py`](../hooks/secret-file-guard.py) — blocks built-in file tools from reading `.env*` and local credential files.
- [`.agents/rules/replication-protocol.md`](../rules/replication-protocol.md) — what the reproducibility check verifies.
- [`.agents/rules/confidential-data.md`](../rules/confidential-data.md) — keeping restricted microdata out of model context and transcripts.
