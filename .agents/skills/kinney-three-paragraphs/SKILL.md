---
name: kinney-three-paragraphs
description: Draft, critique, or reverse-engineer a short (one-page) research proposal using William Kinney's "three paragraphs" (What / Why / How) from Accounting Horizons 2019, plus his predictive-validity (Libby boxes) and outcome-anticipation "good bet" checks with Stop Signs. Use this whenever the user wants a small or one-page research proposal, a research idea pitch, a "Kinney 3" or "three paragraphs", a What-Why-How abstract, a PhD seminar / dissertation / workshop / doctoral consortium proposal, or wants to know whether an empirical research idea is worth pursuing — especially in accounting, auditing, tax, finance, or other empirical social science — even if Kinney is not named. Also use it to boil a published paper down to its three paragraphs, or to give Kinney-style feedback on a student's draft proposal. For analytical (theory or economic-model) papers, use analytical-three-paragraphs if installed, or /co-math-init + /math-proof. Every proposal ends with a verified reference list.
---

# Kinney Three Paragraphs

Turn a research idea into an informative title plus three short paragraphs that answer three universal questions, then stress-test it the way a reviewer would. Source: Kinney, W. R., Jr. 2019. "The Kinney Three Paragraphs (and More) for Accounting Ph.D. Students." *Accounting Horizons* 33 (4): 1–14 (idea first stated in Kinney 1986, *The Accounting Review*, fn. 18).

The point of the format is to translate what is in the researcher's head into a "universal research language" that any informed reader can evaluate in a minute and then help improve. A good result is short, conceptual first, internally consistent, and honest about whether the idea is a good bet.

## 1. Pick the mode

Infer the mode from the request; don't ask unless it's truly unclear.

| Mode | User provides | You deliver |
|---|---|---|
| **Draft** | An idea, topic, hunch, or rough notes | Title + three paragraphs + verified references + Kinney check |
| **Critique / revise** | Their own draft proposal or abstract | Paragraph-by-paragraph diagnosis, then a revised version with verified references |
| **Reverse-engineer** | A published paper, abstract, or working paper | The paper's three paragraphs (How becomes How + What Found) with verified references, plus a short validity read |
| **Improv prep** | A finished draft | Questions a Scholarly Improv audience would ask (see `.agents/skills/kinney-three-paragraphs/references/framework.md`) |

If the paper's How is a formal model rather than data — a disclosure, contracting, or other economic model — the Libby boxes and power check don't fit. Use `analytical-three-paragraphs` if installed, or `/co-math-init` + `/math-proof` for formal model work.

Before your first draft in a session, read `.agents/skills/kinney-three-paragraphs/references/examples.md` to calibrate length, tone, and level of conceptual abstraction. If the user asks to save the finished proposal to disk, write it under `quality_reports/proposals/` rather than the repository root.

## 2. Gather the essentials — without interrogating

You need: the conceptual cause (X) and effect (Y), the theory or policy premise linking them, who would care, the method (archival, experiment, survey, field), the setting and data, the operational measures, and the main other causes of Y to hold constant.

If the user's idea is vague, do not send a questionnaire. Make reasonable, explicit assumptions, write the draft, and list the assumptions in brackets at the end so the user can correct them. One page fast, then iterate, is the whole spirit of the method. Ask one to three questions first only when you cannot even infer what X or Y is.

If the user starts from a technique or dataset rather than a question ("I want to use machine learning on 10-Ks"), gently move up to a concept: what would that tool let them find out about how the accounting world works? Kinney's students learned that a method in search of a question gets sent back covered in question marks.

Search the literature early, before writing the Why. A quick Crossref or `search_web` check on X → Y and the setting often turns up a study that has already done much of it — and that changes what the proposal can claim is new (see "References" in Section 4).

## 3. Notation (use it to think; show it in the Kinney check)

- **X → Y**: conceptual cause and effect (the What). Abstract constructs, e.g., "auditor economic dependence" → "financial reporting quality."
- **x, y**: operational measures of X and Y in the chosen setting (the How), e.g., non-audit fee ratio, restatements.
- **Vs**: other causes of Y that occur *before* X. **Zs**: other causes of Y *concurrent* with X. "Other things equal" means controlling for Vs and Zs.
- **δ (delta)**: the true effect of X on Y, its sign and magnitude. Importance (Why) usually turns on δ.
- **σ**: noise in Y not explained by X, Vs, Zs. **n**: sample size. **α**: Type I risk (journals effectively set 0.05–0.10). **β**: Type II risk — the chance a true effect goes undetected.

## 4. Step I — Write the title and three paragraphs

The three questions:

1. **What** are you trying to find out, conceptually? (What concepts or theories underlie the idea?)
2. **Why** is an answer important, and to whom?
3. **How** will you find the answer, operationally? (What method and data?)

Kinney's starter stems make a good drafting scaffold, especially for beginners: *"I am trying to find out whether ___." / "It is important to find out because ___." / "I will find out by ___."* Use them to get the content down, then rewrite them away — the finished page follows the voice, tense, and layout rules below.

**Title.** About ten words. It should signal the question and, ideally, the real-world tension. A two-part "Topic: Question?" title works well, as in Kinney's example, "Auditor Independence and Non-Audit Services: Was the U.S. Government Right?"

**What — conceptual, not operational.** Open with the research question itself, posed directly ("Does *X* …?"), with the key constructs in italics. Around it, name the theory or policy premise that predicts X → Y and the predicted direction. Keep databases, regressions, and samples out of this paragraph. Check breadth: word choice sets the size of the contribution — "IFRS adoption" is narrower than "a common set of accounting standards." When stuck, reach for theory: "if all else fails, try theory."

**Why — the most overlooked paragraph.** Readers ask "what's in it for me?" Answer it concretely. A reliable opening is "The answer is important because…", followed by the specific reasons — lettered (a), (b) when there are two or three — and an if-then statement of what follows if the prevailing presumption is wrong. Vary this when it fits the topic better.
- Name the audiences (standard setters, regulators, auditors, investors, managers, boards, researchers) and the decision each would make differently given the answer.
- Tie importance to δ. A result matters if δ is large, if δ is near zero (a feared harm or a costly policy has no effect), or if δ's sign is opposite to what people assume. A Why that holds whichever way the answer comes out is the strongest kind.
- Say what is new — theory, data, or estimation ("that's about all there is") — and why nobody has answered this before (no theory, no data access, no design).
- If no good Why emerges, think beyond the specific accounting mechanics to the broader conceptual, regulatory, or behavioral implication. If there still isn't one, say so honestly rather than inventing importance; that is Stop Sign 1 doing its job.

**How — operational.** Method; setting, sample, and period; the measures x and y and why they capture X and Y; how covariation between x and y is estimated; how "other things equal" is achieved (random assignment, matching, controls for Vs and Zs, timing so Y cannot cause X); and the expected n.

**Voice, tense, and layout.** The finished page should read like Kinney's audit-independence example: about the research, not the researcher.
- **No paragraph labels.** Write three unlabeled paragraphs under the title — no "What," "Why," or "How" headings or bold lead-ins. The order and the opening of each paragraph carry the structure; labels make the page look like a form rather than a proposal.
- **No first person by default.** I, we, my, and our pull attention to the author and pile up fast on a 250-word page. Pose the What as a direct question; open the Why with the answer's importance or with the audience; in the How, make the design the subject — the sample, the design, the matching procedure, the analysis, the test — and vary those subjects so "This study" doesn't become the new tic. Use first person only if the user asks for it.
- **Present tense.** Lay out the design like a blueprint: "The sample includes…", "Each restating firm is matched to…", "A logistic regression relates…". Present tense reads crisper than a string of "will"s and keeps the page about the logic of the design.
- **Still no results.** Present tense must not slide into findings. Avoid finding verbs (finds, shows, documents, reveals, demonstrates) and state expectations as predictions: "theory predicts…", "a positive coefficient would be consistent with…". When describing prior studies, attribute their evidence ("is associated with," "report," "point to") rather than using finding verbs.

**References — verified, listed at the end.** Every proposal ends with a short reference list of real sources the paragraphs rely on, usually three to eight: the theory behind the What; the rule, standard, or policy behind the Why; the closest prior studies, which the Why must differentiate from; and any key data or method source in the How. Cite each in the text in author-year form — (Dyreng, Hoopes, and Wilde 2016), or Joshi et al. (2020) for four or more authors — and make the list match the citations exactly. In-text citations count toward the word budget, so cite only what carries weight.

Verification is the point of the list. A fabricated or garbled citation discredits the whole proposal, and plausible-looking references that don't exist are a known failure of language models. So:
- **Never list a reference from memory alone.** Confirm with a tool that it exists and that all authors, year, title, journal, volume, issue, pages, and DOI match. Memory gets details like coauthor lists wrong even for well-known papers.
- **Journal articles (Crossref / `search_web`):** Put one reference per line in `/tmp/kinney_refs.txt` (keep temporary files in `/tmp/`, never in the repo root) and run `python3 .agents/skills/kinney-three-paragraphs/scripts/verify_refs.py /tmp/kinney_refs.txt`. Because `verify_refs.py` queries `https://api.crossref.org/works`, it requires outbound network access outside Antigravity's default sandbox (`BypassSandbox: true` when approved by the user). Inside the network-restricted sandbox, use Antigravity's built-in `search_web` tool to verify every author, year, title, journal, volume, issue, pages, DOI, and abstract. Convert printed titles to sentence case, keeping proper nouns.
- **Laws, regulations, standards, regulator releases, books, working papers:** Confirm on the official source — the regulator's or standard setter's site, the official journal, SSRN, the publisher — via `search_web` or `verify_refs.py`, and give the official URL. Include only the fields you actually confirmed (a release number and date you saw, not a page range you remember).
- **Check that each source supports what it is cited for.** Read at least the abstract (Crossref often includes it; otherwise the publisher, SSRN page, or `search_web` snippet). A real paper cited for something it doesn't say is still a bad reference.
- **Search for close prior work.** If a study has already examined this X → Y in this setting, the Why must say what is new relative to it — a different setting, measure, design, or theory. Never claim "evidence is scarce" or "no study has examined" without having searched.
- **Verify user-supplied references too**, and point out discrepancies (wrong year, missing coauthors, wrong pages).
- **If you can't verify a reference, leave it out.** If neither network access (`verify_refs.py`) nor `search_web` is available, say so plainly and label the list "Unverified — check before use"; never present unverified entries as verified.

Format the list in the AAA style of *The Accounting Review* and *Accounting Horizons* (the journal that published Kinney's paper), alphabetical by first author, unless the user asks for APA or another style:

> Kinney, W. R., Jr., Z.-V. Palmrose, and S. Scholz. 2004. Auditor independence, non-audit services, and restatements: Was the U.S. government right? *Journal of Accounting Research* 42 (3): 561–588. https://doi.org/10.1111/j.1475-679x.2004.t01-1-00141.x

**Rules for the set:**
- **150–300 words** for the three paragraphs combined, in-text citations included (title and reference list excluded) — half to one double-spaced page. Cut background, literature reviews, and how-I-got-the-idea stories; essentials only.
- **Run the style check before answering:** pipe the draft via stdin or save it to `/tmp/kinney_draft.md` (never write scratch files to the repo root) and run `python3 .agents/skills/kinney-three-paragraphs/scripts/style_check.py /tmp/kinney_draft.md`. It runs cleanly inside Antigravity's default sandbox using Python stdlib only, counts words, flags paragraph labels, first person, future tense, and finding verbs, and cross-checks in-text citations against the reference list. Report its word count — eyeballed counts are often off by 10% or more — and fix anything it flags.
- **What → Why → How order.** Avoid "Research Jeopardy" (opening with the empirical answer, then back-filling a concept, then a vague "important implications"). It leaves the reader to reconstruct the question and its importance.
- **Internal consistency.** The x and y in How must plausibly measure the X and Y in What; the audience in Why must care about the δ that How estimates. Read the three as a set before you finish.
- Write in plain, flowing prose with no bullets inside the paragraphs.

## 5. Step II — Predictive validity check (the "Libby boxes")

Anticipate what a reviewer will say by checking five links between the conceptual row (X → Y), the operational row (x → y), and the controls (Vs, Zs):

1. **External validity** — does the conceptual X → Y plausibly generalize to other people, times, and settings? (What)
2. **Construct validity of the cause** — does x reasonably measure X? (What + How)
3. **Construct validity of the effect** — does y reasonably measure Y? (What + How)
4. **Internal validity** — are other causes ruled out: Vs → y, Zs → y, and reverse causality y → x? Also ask **4v**: how did X get there? In archival work X is rarely assigned at random, so selection into X can drive both X and Y. (How)
5. **Statistical conclusion validity** — will the statistics be done right, with a sensible estimate of δ and σ? (How)

Rate each link Strong / Reasonable / Weak with one sentence and, for anything Weak, a concrete fix. If links 2–4 are weak with no fix in sight, raise **Stop Sign 2**.

## 6. Step III — Outcome anticipation: is it a good bet?

Run a "let's think this through" moment before anyone spends a year on implementation.

- **Effect size and power.** Guess a plausible δ (most likely value, or the smallest reasonable one), σ, and n, then estimate β at α = 0.05. Run `python3 .agents/skills/kinney-three-paragraphs/scripts/power_check.py` inside the standard sandbox for a ballpark (it handles group differences, correlations, and regression slopes, and reports minimum detectable effects). Kinney's rule of thumb: when β is well above about 0.60, the project is usually not a good bet. Accounting typically faces small δ (how the accounting is done is often second-order), large σ (first-order business and behavioral forces), and small n — which is why careful Vs and Zs matter.
- **Huge n.** With n above roughly 25,000, almost anything is statistically significant. Plan to report economic magnitude and compare the confidence interval to the smallest δ that would matter in practice.
- **Every outcome should mean something.** Consider δ > 0, δ < 0, and "can't tell." If only one outcome is publishable or useful, flag the risk.
- **Implementation perils.** Data access (what's in it for the data holders? the Why paragraph often supplies the answer), achieved n smaller than promised (even zero), σ larger than expected, and being scooped (reduced by differentiating the What and How).

Raise **Stop Sign 3** if the project looks like a poor bet; say what would change that (a larger setting, a stronger manipulation, a better-matched design, a different Y).

## 7. Output format

### Draft mode (default)

```
# [Informative title]

[First paragraph, no label: the research question posed directly, key constructs in italics; theory and predicted direction]

[Second paragraph, no label: why the answer matters and to whom; how importance depends on δ; what's new]

[Third paragraph, no label: design as the subject, present tense; setting, x and y, estimation, other-things-equal, n]

## References

[AAA-style entries, alphabetical, every one verified and cited in the text]

*Word count: N (three paragraphs incl. citations; title and references excluded)*

---

## Kinney check

**Libby boxes** — a compact table: Conceptual X | Conceptual Y | Operational x | Operational y | Vs | Zs

**Predictive validity** — a table of the five links (plus 4v when archival): rating + one-line note/fix

**Outcome anticipation** — plausible δ, σ, n, ballpark β (show the power_check command if you ran it); top implementation perils

**Stop Signs** — 1, 2, 3: Pass / Caution / Stop, one line each

**Reference check** — one line per reference: how it was verified (Crossref record, official site, or `search_web`) and anything corrected; then what the prior-work search turned up and how the Why differentiates from it

**Assumptions to confirm** — bracketed list of anything you inferred

**Three questions a Scholarly Improv audience would ask**
```

Keep the Kinney check tight — the proposal is the deliverable and the check is a diagnostic. If the user asks for just the paragraphs, give just the paragraphs.

### Critique mode

1. **Overall read** — one or two sentences: does it make sense as a set?
2. **Paragraph-by-paragraph diagnosis** — for What, Why, How: what's present, what's missing, Kinney-style pointed questions ("Who would decide differently if δ = 0?"). Flag Research Jeopardy ordering, results-in-a-proposal, operational language in What, vague Why, missing Vs/Zs, and word count outside 150–300. Also flag voice and layout: paragraph labels, first-person pile-ups, and strings of "will" (run `python3 .agents/skills/kinney-three-paragraphs/scripts/style_check.py` on the user's draft for the counts).
3. **Consistency check** — do x, y match X, Y? Does Why care about what How estimates?
4. **References** — verify every reference the draft cites and report errors; note claims that need a citation; search for close prior work the draft doesn't acknowledge.
5. **Revised version** in the draft format above (unlabeled, no first person, present tense, verified references), with a short note on what changed and why. If the user's own draft deliberately uses first person, ask before converting it.

Be direct, as Kinney was, but constructive. Writing the three paragraphs sometimes reveals that an idea should be dropped; saying so early is a kindness, not a failure.

### Reverse-engineer mode

Produce the title and three paragraphs as the authors could have written them ex ante. For a completed paper, use **What, Why, How + What Found**: keep How brief and add one or two sentences of findings at its end, in present tense ("The results show…" is fine here because the paper is finished; run `style_check.py` with `--completed`). The voice and layout rules still apply. The reference list includes the paper itself plus anything the paragraphs cite, all verified. Then add a short predictive-validity read (five links) and note any limitations the paper leaves open (often unquantified δ or an unmodeled 4v selection story).

## 8. Common failure modes to watch for

- **Premature How** — polishing the regression or participant pool before the What and Why are settled.
- **Method in search of a question** — starting from a technique rather than a concept.
- **Vague Why** — "important implications for regulators" without naming the regulator or the decision.
- **Jumbled order** — paragraphs out of What-Why-How order tend to drop the conceptual link and the importance argument.
- **Second-order X** — X's effect on Y is likely swamped by first-order drivers, so δ is tiny relative to σ.
- **Constructs too narrow** — a single standard, firm, or event when the theory applies more broadly.
- **Author-centered prose** — "I am trying… I will… we will…" and labeled paragraphs; the starter stems left in place instead of rewritten.
- **Unverified or invented citations** — references written from memory, with wrong coauthors, years, or pages, or cited for claims the source doesn't make.
- **Novelty by assumption** — "no prior study examines…" without a search; the closest prior study left unmentioned.

## Reference files

- `.agents/skills/kinney-three-paragraphs/references/framework.md` — fuller explanation of the three steps, Stop Signs, the regression illustration of X/V/Z, the KPS (Kinney, Palmrose, and Scholz 2004) worked illustration, lessons from Kinney's former students, and the Scholarly Improv rules. Read it when the user asks about the framework itself, wants deeper Step II/III analysis, or is preparing a Scholarly Improv session.
- `.agents/skills/kinney-three-paragraphs/references/examples.md` — original worked examples (archival, experimental, and a critique-and-revise example). Read before your first draft.
- `.agents/skills/kinney-three-paragraphs/scripts/power_check.py` — ballpark power / β, n needed, and minimum detectable effect (stdlib-only; sandbox-safe). Run `python3 .agents/skills/kinney-three-paragraphs/scripts/power_check.py --help`.
- `.agents/skills/kinney-three-paragraphs/scripts/style_check.py` — word count plus flags for paragraph labels, first person, future tense, and finding verbs, and a citation-vs-reference-list cross-check (stdlib-only; sandbox-safe). Run it on every draft via stdin or a `/tmp/` file before answering.
- `.agents/skills/kinney-three-paragraphs/scripts/verify_refs.py` — checks journal references against Crossref (all authors, year, title, volume, pages, DOI), prints AAA-style entries, and fetches URLs for non-DOI sources (requires network access outside the sandbox; otherwise fall back to `search_web`). Run on every reference list before answering.
