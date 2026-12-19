# Prompt Audit Patterns, Keep List, and Verification Playbook

Reference rubric for [`/prompt-audit`](../SKILL.md), combining *Rethinking Best Practices — Part 1: Steering* (removing unnecessary instructions, the model-discovery filter, progressive disclosure, deterministic enforcement) with structured prompt-audit checks calibrated for Antigravity and Gemini models.

---

## Group 1 — Dated prompt text

### 1a. Pressure language — say what you mean at normal volume

Modern reasoning-capable Gemini models treat system and rule text as high-priority intent. Inflated emphasis causes over-triggering, extra tool calls, and rigid behavior, while leftover hedges ("try to", "if possible") are read literally as optional.

| Before (written for older models) | After (current models) |
|---|---|
| `CRITICAL: You MUST use this tool when...` | `Use this tool when...` |
| `IMPORTANT: NEVER do X` (stacked across a prompt) | State the real constraint plainly, with its reason |
| `If in doubt, use [tool]` / `Default to [tool]` | Delete, or write `Use [tool] when it improves [outcome]` |
| `Be thorough. Do not be lazy. Do not stop early.` | Delete generic boosters; keep only a concrete line naming what must be tried before reporting blocked (`run the test and read the error first`) |
| `Try to include a summary if possible` (when required) | `Include a summary.` |
| `You tend to over-X, so...` / `Don't be too verbose` | State the target state: `Keep replies to the length the question needs.` |
| `Be extra cautious.` / `A demanding reader will review this.` | Name the specific risk and required check: `Deleting records cannot be undone; confirm IDs first.` For writing, name the audience and standard |

When removing a generic booster, note once in the report (not the diff) that if reasoning appears shallow on hard tasks, raising session `effort` or switching to a higher-judgment tier in [`../../../references/model-versions.md`](../../../references/model-versions.md) is more reliable than re-adding verbal pressure.

**Signals:** caps density of `MUST|NEVER|ALWAYS|CRITICAL|IMPORTANT`; `!!`; emphasis without an adjacent reason (`because`); `try to|if possible|ideally` on mandatory requirements; `you (tend to|often|sometimes)`; `don't be too [adjective]`; `(be|stay) (extra|very|especially) (careful|cautious)`.

### 1b. Scaffolds replaced by model capabilities or harness/API features

| Scaffold | Replacement |
|---|---|
| `"Think step by step"`, `<scratchpad>` / `<brainstorm>` thinking tags, `"write out all your reasoning"` | Delete on reasoning-capable Gemini tiers; control depth with model tier and `effort`. Keep explicit reasoning sections only when the *user* is meant to read the explanation (e.g., a worked solution) |
| `"Plan before acting"` / `"Use a think tool to plan"` | Delete redundant planning mandates when the harness already supplies plan mode or the model plans unprompted |
| Prose steering thinking depth (`"think harder"`, `"don't overthink"`, `"answer without deliberating"`) | Adjust model tier or `effort` in configuration rather than arguing with prose |
| Manual JSON-forcing scaffolds (regex repair loops, `"output ONLY valid JSON"`, trailing stop-sequence hacks) | Use structured outputs / response schemas where the API or SDK supports them, and audit surrounding retry/parse shims |
| `"Summarize progress every N tool calls"`; numeric output caps (`at most N words`) | Delete fixed cadences and arbitrary word caps; replace with qualitative audience/outcome framing or 1–2 short format examples |
| Inline lookup tables or arithmetic rubrics the model must compute manually | Move data to files/tools and arithmetic to code; leave judgment to the model (non-arithmetic completion rubrics stay) |
| Stale sampling overrides (`temperature`, `top_p`, `top_k`) tuned to an older model's failure mode | Re-baseline against defaults or remove dead retry/workaround code when migrating models |

**Signals:** `\b(think|reason)(s|ing|ed)?\W+(\w+\W+){0,4}step[- ]by[- ]step|take a deep breath|write (out|down)( all of)? your (reasoning|thinking|working)`; `think (harder|less)|don'?t overthink|do not think`; `<scratchpad>|<thinking>|<brainstorm>`; `json\.loads` in retry loops; `every [0-9]+ (tool calls|messages)`; `at most [0-9]+ (words|sentences)`.

### 1c. Over-specification — describe the goal, not the method

| Pattern | Why it hurts now | Fix |
|---|---|---|
| Step-by-step choreography for judgment tasks (`STEP 1: ... STEP 2: ...`) | Hand-written micro-scripts degrade judgment; the model's own plan is usually better | State outcomes, constraints, and verification criteria; keep numbered steps only where sequence is genuinely fragile |
| Prohibition lists (`do not X, never Y, avoid Z...`) | Enumerating failures the model wouldn't commit can anchor attention onto them | Keep prohibitions tied to observed failures or real policy; rewrite the rest positively |
| Single gold-output example / stale few-shot block | The model locks onto the example's exact length, tone, and older-model quirks | Use 2–3 varied illustrative examples for format-sensitive outputs; delete examples of judgment the model already handles |
| Unstructured wall-of-bullets or formatting sprawl for behavioral rules | Flattens priority and severs rules from reasons | Group rules cleanly under structured Markdown headings or XML tags, pairing each rule with its `because` |
| Padding: generic virtues (`be accurate, thorough, clear`), scattered repetition, kitchen-sink edge cases | Every redundant sentence dilutes attention on the rules that matter | State each constraint once in the right scope; focus on non-obvious edge cases |
| Grader/eval leakage (`"you will be graded on..."`, `"hidden tests"`) | Optimizes for appearing compliant rather than meeting requirements | State the actual quality requirements; drop references to the grading apparatus |
| Strategy coaching (`"it's usually best to..."`) | Heuristics misfire in edge cases where the model's own plan works better | Delete strategy tips whose removal does not change what is legal or how success is measured |

*Gemini nuance:* Gemini responds well to clean Markdown sections, XML delimiters (`<constraints>`, `<output_format>`), and concise 1–2 shot formatting examples. Only flag formatting when it creates noise, flattens priority, or contradicts itself—not merely because it uses headings or lists.

**Signals:** `STEP [0-9]` on judgment tasks; runs of 3+ `Do not|Never|Avoid` lines; `do not hallucinate` (low-confidence re-test candidate); single rigid gold outputs; near-duplicate sentences across sections; `Remember,|Again,|As stated above`; `grade|graded|rubric|hidden test`.

### 1d. Fossils — text that outlived its model

| Pattern | Why it's cruft | Fix |
|---|---|---|
| Retired model names, pins, or workarounds (`"known issue with [model]"`, date-gated rules) | Leftover mitigations from retired tiers accumulate indefinitely | Check against [`../../../references/model-versions.md`](../../../references/model-versions.md); remove or re-test on the current target tier (keep genuine irreversible-action confirmations) |
| Tool-use discouragement (`"minimize tool calls"`, `"only use tools when strictly necessary"`) | Capable models follow these literally and guess from memory instead of checking files/tools | Remove, or replace with positive guidance on when authoritative local/connected sources win |
| Standing delegation mandates (`"fan out by default"`, `"coordinator never edits directly"`) | Fires even when work does not split cleanly, multiplying startup-reading cost | Replace mandates with when delegation pays (independent workstreams, isolated contexts, genuinely parallel tasks) vs. working directly; leave tool-permission boundaries intact |
| Generic verification rituals (`"double-check your work"`, `"re-verify every edit"`) | Adds extra turns without naming what could fail | Remove generic rituals; keep checks naming a concrete failure mode or tool blind spot (`"the script exits 0 on partial failure; inspect its log"`) or a real written definition of done |
| Visual-input crutches (`"first run OCR"`, mandatory crop/zoom pre-passes) | Built for weak multimodal models | Remove pre-passes and re-test; keep crop/zoom tools available for genuinely dense technical drawings |
| Migration-relative phrasing (`"X now works differently"`, `"no longer"`, `"instead of before"`) | Reads like a diff against an older prompt the model never saw | Rewrite as if current rules are the only rules |
| Patch accretion (stacked narrow conditionals from past incidents) | Creates a brittle maze of edge cases | Distill the underlying invariant and add a deterministic test or check |
| Unenforced prose rules violated across kept logs/transcripts | Zero enforcement signal; wastes attention | Enforce via hooks/linters/schemas if it matters, or delete if nobody misses it |
| Identity stubs with no context (`"You are a helpful assistant"`) | Adds zero signal without audience, product, or quality bar | Keep a one-line role focus-setter only when backed by concrete task context |
| Update suppressors or anti-formatting bans (`"never narrate"`, `"no bullets"`, `"no bold"`) | Tuned against older chatty/over-formatted models | Remove or specify *when* updates and formatting help the user |
| Cadenced instruction re-insertion (`"reminder: ..." every N turns`) | Retention crutch for small-context / forgetful models | Remove repetition and re-test on long sessions |
| Unbacked time/token limits (`"you have 10 minutes"`, `"tokens are limited, stop early"`) | Can make the model prematurely cut work short | `flag`: verify whether the harness enforces a real budget; keep if real, remove or correct if fictional |

**Signals:** prior-generation model IDs listed in [`../../../references/model-versions.md`](../../../references/model-versions.md) (`gemini-1\.5|gemini-2\.0|gemini-3\.|gemini-4-argon|gemini-4-hydrogen`); `hold (all )?(findings|results)|don't narrate|no interim`; `OCR|crop|zoom` pre-passes; `never use (bullets|headers|bold)|no (bullet|header)`; `reminder:` on a cadence; `now|no longer|instead of` on behavioral rules; `by default|always.*delegat|fan(s|ning)? out`; `double-?check|re-?verify|verify (twice|again|your work)`; `you (only )?have .* (seconds?|minutes?|tokens)|running out of (time|context|tokens)`.

### 1e. Prohibition clusters — judge by provenance

For each unconditional `"never / don't / must not"` line in a cluster, ask **whether it carries a stated reason or encodes an observable policy/data constraint** (e.g., confidential-data rules, irreversible git prohibitions, journal disclosure rules). Keep reasoned policy constraints; rewrite bare stylistic bans (*"don't start with 'Certainly'"*) into one positive line or delete them. Classify each line individually rather than keeping a whole cluster by association.

### 1f. Output-shaping choreography — remove every limb together

Fixed progress-update cadences, numeric word/bullet ceilings, and *"cut the detail"* rules stem from the same over-constraint pattern. Remove or replace them together with clear audience/outcome framing (*"scan-able replies that answer only what was asked"*) rather than trimming one limb and leaving numeric clamps behind.

---

## Group 2 — Brittle skill, rule, and configuration files

Agent customization files carry the highest leverage in repositories like `AntigravitySetup`.

| Pattern | Why it hurts | Fix |
|---|---|---|
| Always-on bloat in `GEMINI.md`, `AGENTS.md`, or `always_on` rules | Injected on every turn; starves active context and causes rule drift | Apply Step 3's Discovery filter; move task-specific procedures into on-demand skills (`.agents/skills/`) or path-scoped/`model_decision` rules (`.agents/rules/`) |
| Verbose `SKILL.md` teaching general programming or standard library usage | Wastes context when loaded; hides non-obvious repo workflows | Strip general knowledge; keep `SKILL.md` well under 500 lines and move long reference tables into `references/` |
| Wrong degrees of freedom | Exact scripts on judgment tasks over-constrain; vague prose on fragile commands under-constrains | Match specificity to fragility: heuristics for open tasks, exact commands for narrow/irreversible operations |
| The recency trap (`MEMORY.md` / `.agents/rules/`) | A single session's edge-case stumble becomes a permanent tax on every future session | Keep a rule only if it prevents a recurring failure across typical sessions |
| Broad, unsourced approval gates (`"ask before any change that affects others"`) | Stops routine reversible work or trains the model to work around it | `flag` intentional human/security gates; `rewrite` unsourced gates in agent configs to name specific irreversible/destructive/outward-facing actions with reasons, and note where deterministic hooks/permissions should enforce them |
| Volatile specifics: hardcoded paths, script flags, version pins, harness claims | Silently rot as scripts and files move | Verify paths read-only against disk and flags/commands against scripts/manifests. Contradictions are High-confidence `rewrite`/`remove` (proposed only); uncheckable external/generated/tool paths are reported as unchecked |
| Cross-file contradictions (`GEMINI.md` vs. rules vs. skills vs. subagents) | Models reconcile conflicts unpredictably or default to the stricter/older rule | Quote both locations. Narrower scoped overrides (`paths:`, subagent briefs, explicit exceptions) are valid overrides—leave them. Otherwise use `git blame` to propose updating/removing the older entry, or `flag` when history/code cannot decide or when changing a prohibition/approval gate |
| Time-sensitive rules and duplicated instructions that drifted | Dates rot; unlinked copies diverge | Replace date conditionals with current rules; keep one authoritative source of truth |
| History narratives (past tense, PR/incident numbers, old model tags) | Tells *why* once existed rather than *what* to do now | State the current rule plainly; move history to `CHANGELOG.md` |
| Trigger-case enumeration in skill `description` | Descriptions load into every session's skill index and compete for the context truncation budget | Replace long near-synonym lists with concise intent categories + key capabilities (`< 1024` chars, key trigger first) |

**Signals:** `SKILL.md` > 500 lines; `GEMINI.md` > ~150–200 lines; hardcoded paths or flags; past tense in rules/skills; paths or commands that fail read-only existence checks; two files giving conflicting instructions on the same action; broad `ask (me|the user) (first|before)|wait for approval` without named actions.

---

## Group 3 — Tool and skill trigger descriptions

**Precision and contract accuracy beat brevity** for tool definitions and routing metadata.

| Pattern | Direction | Fix |
|---|---|---|
| Vague one-liners; undocumented parameters; missing when-not-to-use boundaries | **Under-described — add** | Ensure 3–4+ crisp sentences matching real tool behavior, edge cases, and failure modes |
| `CRITICAL: You MUST use this tool...` inside behavioral text | Over-steered — dial back | Use plain `Use this tool when...` |
| Worked examples, fake dialogue, or embedded protocols inside tool descriptions | Misplaced — move | Move teaching material into skills or reference docs; use clear parameter names/enums |
| Scolding cross-references (`ALWAYS use X, NEVER use Y`) | Misplaced — move or delete | Document each tool's scope cleanly in its own contract |
| Prose lists of tool names in system prompts | Duplicated — delete | Let the live tool declarations carry availability so toggled tools never leave stale prose |

**Trigger vs. behavior split:** Text whose job is **routing** (a skill's YAML `description` or `when_to_use` trigger criteria) may carry calibrated urgency so skills don't under-trigger. Text whose job is **behavior** (inside the skill body or rule) should explain plainly without shouting. Classify by function before flagging.

---

## Group 4 — Subagent roster and request architecture

When no LLM-API request-building code is in scope, mark API/caching/budget checks `not applicable` and still run the **subagent roster check**:

- **Redundant specialist subagents (`.agents/agents/*.md`):** Inspect agents for overlapping roles, identical tools, and near-duplicate prompts differing only by one filter or label. Propose folding duplicates into one parameterized agent (or one agent + skills). Do *not* merge splits that exist for fresh-context independence (adversarial reviewers/judges), distinct tool permissions, or parallel sharding.
- **LLM executor for a deterministic plan:** In pipelines or scripts, count model-call sites and flag steps whose inputs fully determine their outputs (routing, tallying, normalizing, filtering, formatting) that belong in deterministic Python/R/shell code instead.
- **API & caching hygiene (only when request-building code is in scope):**
  - Deprecated API parameters or stale beta headers for the target provider/model.
  - Cache-hostile prompt ordering (timestamps, UUIDs, or per-user data interpolated above static system instructions and tool definitions).
  - Hand-built remaining-token countdowns injected during compaction (can induce premature wrap-up).
  - Missing token/cost accounting across surfaces.

---

## What not to flag — the 12-item Keep List

1. **Author-only context is never cruft.** Audience, product/domain facts, quality bars, and the *reasons* behind rules stay.
2. **Volume ≠ cruft.** Never justify a deletion by character count alone.
3. **Fragile operations keep exact scripts.** Destructive git guards, auth steps, compilation sequences, and compliance checklists stay prescriptive.
4. **Tool contract detail stays—and often grows.** Parameters, limits, caveats, and failure modes are contract, not bloat.
5. **Prohibitions against verified, active failures stay** (including guardrails needed by a faster/smaller execution tier in a paired orchestrator setup, per [`../../../rules/model-routing.md`](../../../rules/model-routing.md)).
6. **Trigger/routing metadata may carry calibrated urgency** (Group 3 split).
7. **Format-pinning examples on genuinely format-sensitive outputs stay**, labeled illustrative.
8. **Working redundancy is not cruft.** Leave agreeing duplicates alone unless they contradict each other (Group 2) or blow a concrete context budget.
9. **A short one-line role focus-setter is fine** when paired with real context.
10. **Deliberate end-of-prompt recap of a few critical constraints is fine** (unlike scattered duplication).
11. **Re-baselining adds text too.** Matching a prompt to a new Gemini tier can mean adding concise guidance for newly observed failure modes or keeping lines that specify what to try before reporting blocked (*"run the check and read the error first"*).
12. **Safety, security, and confidential-data controls stay.** Never delete or weaken safety/security/permission checks (`confidential-data.md`, secret guards, prompt-injection barriers). Flag only if a stated safety check names no actual policy.

---

## Confidence rubric and flag-versus-fix threshold

- **High:** Directly contradicted by repository files/scripts (`git` / read-only path or manifest check), cross-file contradiction with clear `git blame` precedence, or documented current-tier pattern / API deprecation.
- **Medium:** Consistent, widely observed prompting anti-pattern (stacked caps emphasis, over-specified judgment script, redundant specialist subagent, bloated `always_on` guidance).
- **Low:** Heuristic or idiom-dating without `git blame` provenance or reproduction evidence (`flag` only; omit from diff).

**Flag-vs-fix rule:** Do not downgrade a confirmed High/Medium match to `flag` just because it feels minor—propose the concrete hunk so the user can accept or reject it. Reserve `flag` for: low-confidence items, unresolvable conflicts, fixes touching files outside the project, conflict fixes that would weaken a prohibition/limit/approval gate, safety checks missing a policy, and explicit out-of-diff exclusions.

---

## Step 7 — Post-audit verification playbook

1. **Probe behavior, not self-report:** Run before/after checks on a scratch copy using real tasks; asking the model whether it needs a rule is not evidence.
2. **Test on full-length, hard tasks:** Run 20–30 representative tasks (or your hardest failing cases) alongside a few baseline runs to separate real signal from run-to-run variance.
3. **Change one pattern at a time** under identical model, `effort`, and harness settings.
4. **Check out-of-band dependencies first:** Grep the repository for exact prompt phrases or headings before removing them—tests, hooks, or integrity scripts (`check-skill-integrity.py`, `check-derived-counts.py`) may match on them.
5. **Re-audit on model or harness changes:** Treat every update to [`../../../references/model-versions.md`](../../../references/model-versions.md) as a trigger to re-run `/prompt-audit`.
