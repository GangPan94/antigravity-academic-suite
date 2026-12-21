---
name: permission-check
description: Diagnose why Antigravity is (or isn't) prompting for permission. By default reads only repo-local layers (workspace `.agents/hooks.json` guards and `.vscode/settings.json`). Host-global layers (`~/.gemini/config/` and `~/.gemini/antigravity-cli/settings.json`) are read ONLY when the user explicitly confirms — those files may contain unrelated paths or secrets. Use when user says "why is it asking me to approve?", "permission check", "why am I getting prompts?", "auto mode isn't working", "check my permissions". Read-only diagnostic.
---

# Permission Check

## Purpose

Surface the full permission picture across every layer Google Antigravity honors, so the user can see at a glance why prompts or blocks are (or aren't) firing.

## How Antigravity Evaluates Permissions

Antigravity combines **permission presets**, **declarative `permissionGrants`**, **terminal sandboxing**, and **workspace `PreToolUse` hooks**:

1. **Workspace `PreToolUse` hooks** — `<repo>/.agents/hooks.json` (committed). Runs `git-guardrails.py`, `secret-file-guard.py`, `dirty-tree-guard.py`, `root-of-trust-guard.py`, `issue-guard.py`, `pr-merge-guard.py`, etc. Any `{"decision": "deny"}` blocks immediately; `"ask"` / `"force_ask"` triggers confirmation.
2. **Project-level Permission Grants & Policies** — `~/.gemini/config/projects/<project-id>.json` (configured in **App Settings > Projects > [Project]** or CLI `/permissions`). Overrides global policies for the active project (`permissionGrants`, file/internet access policy, sandbox mode, auto-execution policy).
3. **Global Permission Grants & Policies** — `~/.gemini/config/config.json` (`userSettings.globalPermissionGrants.{allow, ask, deny}`, tool execution policy, terminal sandbox, non-workspace file access, internet access).
4. **CLI User Settings** — `~/.gemini/antigravity-cli/settings.json` (`enableTerminalSandbox`, `toolPermission`, and CLI rules managed via `/config` or `/permissions` in `agy`).
5. **IDE / Workspace Preferences** — `<repo>/.vscode/settings.json` (when running via VS Code / IDE extension).
6. **Live In-Session Preset** — Out of the box, users can simply run the default **Auto** preset (sandboxed commands + classifier-gated approvals), or toggle `Request Review` / `Turbo` in-session.

### Official `permissionGrants` Precedence & Syntax

- **Strict evaluation order (`Deny > Ask > Allow`):** Any matching `deny` rule blocks immediately — even under `Auto` or `Turbo` presets and even if a narrower `allow` rule exists.
- **Resource syntax (`action(target)`):**
  - `read_file(<path-or-glob>)` — controls reading files/directories. **Denying `read_file` on a path automatically denies `write_file` and `edit_file` on that path too.**
  - `write_file(<path-or-glob>)` / `edit_file(<path-or-glob>)` — controls creating, overwriting, or patching files (granting write/edit implies `read_file`).
  - `command(<binary-or-prefix>)` — controls terminal execution (e.g., `command(git status)`).
  - `execute_url(<url-or-host>)` — controls browser/URL access.
  - `mcp(<server>/<tool>)` — controls MCP tool calls.

## Privacy Contract

Host-global configuration files (`~/.gemini/config/config.json`, `~/.gemini/config/projects/*.json`, `~/.gemini/antigravity-cli/settings.json`) may contain:
- Paths to unrelated projects and workspaces
- Credentials, account identifiers, or plugin secrets
- Organization-wide policies

This skill enforces defense-in-depth: **Phase A runs automatically and reads only repo-local files.** Phase B reads `~/.gemini/` files **only after the user explicitly confirms** — never silently — and prints only permission/sandbox policy keys while redacting everything else.

## Protocol

### Phase A: Repo-Local Layers (Auto-Runs)

Inspect repo-local files immediately — they live inside the workspace and do not cross the host privacy boundary:

1. Read `<repo>/.agents/hooks.json` and list active `PreToolUse` guard hooks and their tool matchers (for example, `secret-file-guard.py` blocking `.env*`/keys on `read_file|write_file|edit_file`, `git-guardrails.py` blocking destructive git and direct `main` commits/pushes, `pr-merge-guard.py` gating `gh pr merge`).
2. Check if `<repo>/.vscode/settings.json` exists and note any workspace permission keys.
3. Check if a legacy `<repo>/.agents/settings.json` or `<repo>/.agents/settings.local.json` exists in an older fork and flag it as **inert** — Antigravity's `.agents/` customization loader discovers `hooks.json`, `rules/`, `skills/`, `agents/`, and `plugins/`, not `.agents/settings.json`.

If the user's question is already answered by Phase A (for instance, a tool call was blocked by `secret-file-guard` or `git-guardrails`, or they put rules in an inert `.agents/settings.json`), stop here and report the exact fix.

### Phase B: Host-Global Layers (Requires Explicit User Confirmation)

If Phase A does not explain the prompt or denial, ask the user before reading host files:

> "To check your active Antigravity permission grants and sandbox preset, I need to inspect:
> - `~/.gemini/config/config.json` and matching project config under `~/.gemini/config/projects/`
> - `~/.gemini/antigravity-cli/settings.json` (if using `agy` CLI)
>
> These files may contain unrelated workspace paths or settings. I will extract only permission, tool-policy, and sandbox keys and redact everything else. Proceed?"

Only after the user confirms, inspect those files (if present) and extract **only**:
- Global / Project `permissionGrants` / `globalPermissionGrants` (`allow`, `ask`, `deny`)
- `toolPermission` / auto-execution policy, `enableTerminalSandbox` / sandbox mode, non-workspace file access policy, and internet access policy.

Never print raw file contents; replace all other keys with `(other keys redacted)`.

### Step 3: Diagnose Common Causes

Explicitly check for and explain:
1. **Terminal sandbox boundary (`BypassSandbox` prompt):** Commands inside the workspace run auto-sandboxed, while commands requiring network access, port binding, or writes to `.git/` or paths outside the workspace require confirmation to run outside the sandbox.
2. **Protected paths (`.git/`, `.agents/`, `.vscode/`, shell rc files):** Writes to harness/git configuration directories may prompt for review even when routine workspace edits run unattended under the default **Auto** preset.
3. **Rule precedence (`Deny > Ask > Allow`):** A broad `ask` or `deny` grant (e.g., `command(git)`) overrides a narrower `allow` grant, and `read_file(...)` deny rules block `write_file`/`edit_file` automatically.
4. **Command shape breaking prefix auto-approval:** Shell command substitutions (`$(...)`), `eval`, or leading variable expansions prevent prefix-matched `command(...)` grants from auto-approving follow-up invocations.
5. **PreToolUse hook denial vs. permission prompt:** A `PreToolUse` hook returning `{"decision": "deny"}` (`git-guardrails`, `secret-file-guard`, `dirty-tree-guard`, `root-of-trust-guard`, `issue-guard`, `pr-merge-guard`) is a deterministic guardrail, not a missing permission grant.

## Output Format

```text
=== REPO-LOCAL GUARDRAILS (Phase A) ===

.agents/hooks.json PreToolUse guards:
  - git-guardrails      (run_command, write_file, edit_file, ...)
  - secret-file-guard   (read_file, write_file, edit_file, ...)
  - dirty-tree-guard    (run_command)
  - root-of-trust-guard (run_command)
  - issue-guard         (run_command)
  - pr-merge-guard      (run_command)
.vscode/settings.json:  present / not present

=== HOST PERMISSION GRANTS (Phase B — if confirmed) ===

CLI settings (~/.gemini/antigravity-cli/settings.json): ...
Global grants (~/.gemini/config/config.json):           allow=[...], ask=[...], deny=[...]
Project grants (~/.gemini/config/projects/<id>.json):   allow=[...], ask=[...], deny=[...]

=== DIAGNOSIS ===

<Exact reason the prompt or block occurred, and the minimal fix — e.g., use the default Auto preset, add a project `read_file(...)` / `command(...)` grant via `/permissions` or App Settings > Permissions, or switch off `main` onto a feature branch.>
```

## Notes

- Read-only diagnostic: never modify `.agents/hooks.json` or `~/.gemini/` configuration files from this skill.
