# AGENTS.md — working in this repository with another coding agent

This repository is configured for Google Antigravity. [`GEMINI.md`](GEMINI.md) and
[`.agents/rules/`](.agents/rules/) hold its instructions, and they apply to you as well. Read
`GEMINI.md` before your first change. This file adds what Antigravity hooks would otherwise
enforce for you. It is written for Codex (the Codex tab of the ChatGPT desktop app, the Codex CLI,
or an IDE extension), Claude Code, and any other agent that reads `AGENTS.md` or the skills in
`.agents/skills/`.

## What Antigravity enforces that you must do by hand

Antigravity enforces safety and hygiene through `.agents/hooks.json` and the guard scripts in
`.agents/hooks/`. If your client does not run `.agents/hooks/`, follow these rules yourself:

1. **No destructive git or direct `main` commits/pushes.** Never run `git reset --hard`,
   `git clean`, `git push --force`, `git add -A` / `git add .`, or `git checkout -- .` /
   `git restore .`, and never commit on `main` or push directly to `main`; work on a feature branch
   and stage files by name. Never discard uncommitted work. Do not merge, rebase or pull while
   tracked files have uncommitted changes: commit first, or stash under a label that says what it
   is.
2. **Keep plaintext secrets out of model context.** Never read, write, or edit `.env` / `.env.*`
   (except `.env.example` / `.env.template`), `.pgpass`, `.netrc`, or SSH/PEM private keys.
3. **Leave the gate files alone.** Do not change `.agents/hooks.json`, `.agents/hooks/`, or
   `.githooks/` unless the user asks. If they ask, make the change an ordinary diff and say so in
   the pull request.
4. **Issues go through the duplicate check.** Never run `gh issue create` or post to the issues
   API directly. Use `python3 scripts/file-issue.py --title "..." --body-file <file>`. It
   searches open and closed issues first, and pins the repository to your `origin`.
5. **Pull requests go to your own repository.** Read `git remote get-url origin` and pass it to
   `gh pr create --repo HOST/OWNER/NAME`. In a fork, a bare `gh pr create` targets the parent
   repository. The template itself, `github.com/GangPan94/antigravity-academic-suite`, accepts pull requests
   from its collaborators only.

## Before every commit

- Work on a branch. Never commit to `main`, and never merge: the user merges.
- Run `./scripts/backtest.sh`. It must pass. Once `./scripts/install-hooks.sh` has been run, the
  git pre-commit hook runs it on every commit, whichever agent commits. Ask the user before you
  run the installer, because it changes the clone's git configuration.
- For a changed `.qmd`, `.tex` or `.R` file, render or compile it and run
  `python3 scripts/quality_score.py <file>`. Nothing below 80 is committed.
- Write commit and pull-request messages that say what is now true, and list every changed
  default a forker would notice.

## Facts

The gates check that the repository agrees with itself. They cannot check that it is true. A
pull request written by an agent passed backtest gates with wrong names of real people, a cited
source that did not exist, and guessed version numbers.

- Every name, affiliation, version number, price, date, count and URL you write must come from
  a source you read in this session. Give the source in the pull request.
- If you cannot check it, leave it out or mark it unverified. Do not infer a person's name from
  a handle, or a version number from a pattern.
- Current Antigravity model versions live only in
  [`.agents/references/model-versions.md`](.agents/references/model-versions.md). Everywhere else
  refers to tiers ("Orchestrator (Carbon)", "Gemini Neon", "Gemini Helium").
- Report what you ran and what it printed. Do not report a check you did not run.

## Scope and placement

Do exactly what was asked (the *Scope Discipline* section of `GEMINI.md`). Files go where
[`.agents/rules/repo-hygiene.md`](.agents/rules/repo-hygiene.md) puts them: nothing new at the
repository root, and no scratch files committed. Before touching data, read
[`.agents/rules/confidential-data.md`](.agents/rules/confidential-data.md): restricted data
never leaves the machine.

## Skills

[`.agents/skills/`](.agents/skills/) holds the workspace's skills directly (type `/name` in
Antigravity, or `$name` / `@` in compatible clients). Where a skill hands a step to a subagent,
invoke that agent cleanly or, if running without subagent isolation, mark any context-sensitive
check *not independently verified* and say so. To change a skill, edit
`.agents/skills/<name>/SKILL.md` and run `./scripts/backtest.sh` to verify surface-sync and skill
integrity.
