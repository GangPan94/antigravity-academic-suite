# The Kinney framework in more depth

A paraphrased guide to Kinney (2019), "The Kinney Three Paragraphs (and More) for Accounting Ph.D. Students," *Accounting Horizons* 33 (4): 1–14. Use this when the user wants to understand the method, needs a deeper Step II/III analysis, or is running a Scholarly Improv session.

## Contents
1. Purpose and the three steps
2. Stop Signs
3. The X, Y, V, Z regression illustration
4. Step II: the five validity links in detail
5. Step III: effect size, power, and implementation perils
6. The KPS worked illustration
7. Lessons from Kinney's former students
8. Scholarly Improv rules
9. Finding good questions

---

## 1. Purpose and the three steps

Kinney defines research as developing and testing new theories about how the world works, or refuting widely held ones. He pairs his three questions with Maines, Salamon, and Sprinkle's (2006) view that accounting research should produce legitimate, consequential belief revision among informed, skeptical people about accounting issues that matter to them.

The method has three steps, each ending at a Stop Sign:

| Step | Activity | Paragraphs involved | Stop Sign asks |
|---|---|---|---|
| I | Write an informative title and the What / Why / How paragraphs (150–300 words, one double-spaced page at most) | All three | Are the paragraphs complete, sensible, and consistent? Is there a real Why? |
| II | Predictive validity analysis — anticipate the reviewer | What and How | Would a reviewer judge the five validity links reasonable? |
| III | Outcome anticipation — is it a good bet? | Why (via δ) and How (via σ, n) | Is the likely effect detectable and meaningful, and can the study actually be executed? |

Two caveats from Kinney: this is not a one-size-fits-all research plan, and the final paper need not use the exact wording — but it should contain enough that a reader could reconstruct the three answers.

Why the order matters: new researchers jump to How (better regressions, more controls, better participants). Those are good questions, but others can only help with How once they understand What and Why. What is usually the key; Why is a close second and the most commonly neglected.

## 2. Stop Signs

A Stop Sign means "pause and fix," not necessarily "abandon." Suspending a project at a Stop Sign is often the right call — Kinney and Burgstahler parked one paper at Stop Sign 3 for about 18 years, until an SEC chair's call for research on materiality made the Why compelling and new methods made the How stronger; the revived paper (Kinney, Burgstahler, and Martin 2002) was well received.

- **Stop Sign 1** — the three paragraphs don't make sense individually, don't fit together, or there is no convincing Why.
- **Stop Sign 2** — the What/How combination is unlikely to survive a reviewer's predictive-validity judgment.
- **Stop Sign 3** — the likely outcome is a poor bet (low power, trivially small effects, or serious implementation risk).

## 3. The X, Y, V, Z regression illustration

Following Simon and Burstein (1985), classify variables by role and timing. Suppose a binary X₀ = 1 marks a new accounting method adopted at t = 0, V₁ is a prior cause of Y, and Z₀ is a concurrent cause. Then

  Y₁ = a + b·X₀ + c·V₁ + d·Z₀ + e

where b estimates δ (the effect of X), c and d capture "other things," and the standard deviation of e reflects σ. Measuring Y after X (t = 1 vs. t = 0) rules out Y causing X by logic. In an experiment, random assignment of X neutralizes the Vs; an archivist usually has to argue about or model why X took the value it did (link 4v).

In words, δ is the true average change in Y for a one-unit change in X, other things equal; its sign matches the sign of the X–Y correlation.

## 4. Step II: the five validity links in detail

Kinney draws on Runkel and McGrath (1972), Libby (1976, 1981), and Shadish, Cook, and Campbell (2002). Picture a top row with conceptual X → Y, a middle row with operational x → y, and a bottom row of controls (Vs, Zs). Five arrows connect them. Listed in reverse order, a theory is more believable if:

5. **Statistical conclusion validity** — x and y are correlated, other things equal, and the statistics are done right (appropriate estimator, standard errors, sample estimates of δ and σ).
4. **Internal validity** — other-than-X causes of y are ruled out by design: Vs → y, Zs → y, and y → x. Timing helps. Link **4v** asks how X came to be — if some prior V causes both X and Y, the X–Y correlation is confounded. Experiments handle 4v by random assignment; archival studies must model the choice or argue it away.
3. **Construct validity of the effect** — there is reason to believe y measures Y.
2. **Construct validity of the cause** — there is reason to believe x measures X.
1. **External validity** — the conceptual relation generalizes to other persons, times, and settings. Link 1 plays two roles: it states the theory's predicted direction up front, and after links 2–5 are evaluated it asks how far the result can be extended.

The Why paragraph is not part of predictive validity itself; it bears on importance, which runs through δ (Step III).

Questions a reviewer would ask, by link:
- (1) Would this hold in other countries, industries, periods, or for other kinds of decision makers? Is there an alternative theory that predicts the same correlation?
- (2/3) Is this proxy the one critics and practitioners would accept? Are there better or multiple proxies? Is the measure noisy or biased in a direction that matters?
- (4) What else changed at the same time? What determined who got the treatment? Could y drive x?
- (5) Is n enough? Are the errors clustered or correlated? Is significance being confused with importance?

## 5. Step III: effect size, power, and implementation perils

**Effect size matters.** The most common reason a study fails to deliver on Why is that δ turns out to be indistinguishable from zero. Statistical outcomes depend on the estimates of δ and σ, on n, and on α. The researcher cares most about β, the chance that a true effect consistent with the theory goes undetected: for an assumed δ = δ*, β = f(δ*, σ, n, α). Choose δ* as the most likely value, conservatively as the smallest reasonable value, or work backward to find how large δ would need to be for a moderate β. Kinney reports that for many proposals this rough calculation gives β well above 0.60, which is usually not a good bet.

An illustration from Kinney's seminar: a first-year student proposed a sound theory predicting a stock-price effect of a financial reporting interaction. Kinney guessed the true δ was small, σ (from market returns) large, and n small, so significance was unlikely. Years later the student reported that the completed study "didn't work." The lesson — think through β before investing — became a standard topic in Kinney's methods seminar.

**Significant but unimportant.** With very large n (say over 25,000, common when archival data are pooled over decades or jurisdictions, or with large online experimental pools), the lower confidence limit on δ can clear zero while the upper limit sits below the smallest δ anyone would consider material. Report economic magnitude, not just stars (Ziliak and McCloskey 2008).

**The accounting researcher's predicament.** α is set by editors, n is usually limited, nature sets δ (often small, because accounting method is frequently a second-order influence), and σ is large (because information, money, and self-interested players generate big first-order effects). Thoughtful identification of Vs and Zs is the main lever for reducing σ.

**Implementation pitfalls.**
- The achieved σ may be larger, or n smaller, than expected — n can even be zero if promised data never arrive.
- Data access: if you need cooperation from firms or agencies, make clear what is in it for them. The Why paragraph often supplies the answer.
- Getting scooped: usually a small risk if the What and How are differentiated and the Why is clear.

## 6. The KPS worked illustration

Kinney, Palmrose, and Scholz (2004), "Auditor Independence, Non-Audit Services, and Restatements: Was the U.S. Government Right?" (*Journal of Accounting Research*), anchors the paper's examples. A paraphrased summary:

- **Context.** Around 2000, regulators argued that large non-audit services (NAS) fees make audit firms economically dependent on clients and therefore lax. Fee disclosure was mandated starting in 2000 and certain services were banned by the Sarbanes-Oxley Act in 2002.
- **What (X → Y).** Does audit-firm economic dependence on NAS fees from a client cause poorer client financial reporting quality?
- **Why.** Whether certain audit-firm services should be banned or restricted — of direct interest to regulators, auditors, and public companies. Any of three outcomes (positive, negative, or no association) would inform the policy.
- **How.** Obtain confidential fees by service category (audit-related, financial information systems design and implementation, internal audit, tax, and unspecified) directly from the largest audit firms — before 2000 no public or standardized fee data existed — and relate them to subsequent restatements of SEC filings. Match each restating firm-year to a non-restating firm by year, industry, audit firm, and closest revenue (controlling Vs), and include an acquisitions indicator (a Z).
- **Step II read.** Strong construct validity on both sides for the policy question: restatements were the only large-sample public indicator of material misstatement, and fee magnitudes were precisely what critics pointed to — a senior SEC official had essentially predicted the positive correlation. Limited external validity beyond auditing-like three-party relationships, and the dependence concept and rival theories were not elaborated.
- **Why solved How.** The audit firms agreed to supply confidential data because they too wanted the answer and only an independent team could produce it. A strong Why removed the data-access obstacle.
- **Outcome.** In 432 matched pairs, no consistent association for systems-design or internal-audit fees, some positive association for unspecified services, and consistently negative association for tax fees, driven mainly by larger registrants. A short synopsis was presented to the SEC staff, and tax services were left off the list of banned services.
- **Limitations in retrospect.** KPS did not quantify δ (change in restatement probability per fee dollar), so statistical significance may have been overemphasized relative to economic importance, and it did not model link 4v (why clients choose to buy NAS from their auditor).
- **From proposal to paper.** A What / Why / How proposal becomes a What / Why / What Found paper: the final sentences of How are replaced by the findings.

### How Kinney's one-page KPS example reads (Figure 2)

The voice and layout of the paper's example, described rather than quoted:

- **Title.** Two parts: the topic, a colon, then a pointed question naming the controversy. About ten words.
- **No labels.** Three plain paragraphs under the title; nothing marks them as What, Why, or How.
- **First paragraph.** A single sentence that poses the research question directly. No "I" or "we." The two constructs (dependence, financial reporting quality) are in italics.
- **Second paragraph.** Opens by saying the answer is important because of two lettered reasons — the law already presumes the answer, and companies are acting on that presumption — then states, if-then, the costs that follow if the presumption is false. Present tense, no first person.
- **Third paragraph.** The only place the authors appear: a few "We will…" sentences describing the matched-sample design, the confidential fee categories, and a logistic regression, ending with which coefficient sign would be consistent with the theory.
- **Length.** About 216 words of text plus the title — half a double-spaced page.

The skill's house style keeps the first two paragraphs as they are and goes one step further in the third: present tense with the design as the subject, no first person. That is a deliberate choice for crisper one-page pitches, not Kinney's rule. If a user wants Kinney's exact register, "We will…" in the third paragraph is faithful to the original.

## 7. Lessons from Kinney's former students

Paraphrased from the first-hand accounts in Section V of the paper:

- **Peers can help** (Lundholm). A first-semester student who tried to attach a fashionable statistical technique to any accounting question went through several rounds of question-marked drafts before getting "okay, do it." Because the format is universal, classmates with different methods and areas could all help.
- **Order matters — avoid Research Jeopardy** (Burgstahler). An abstract written in 3-1-2 order (finding, then theory, then vague importance) dropped the conceptual link and the importance argument; re-sorting into What-Why-How and filling the gaps produced a clear introduction. Generic Research Jeopardy reads: "I regress operational y on operational x and find a positive correlation; this is consistent with theory T; it has important [unstated] implications."
- **You can help yourself** (Vera-Muñoz). Practising the single-page proposal trained concision, and later asking "how would Kinney react?" made self-editing possible.
- **Read it and stop** (Carver). In an improv session, reading only the one page and then fielding questions from an expert audience reshaped a dissertation idea on the fly into a more focused, more publishable one.
- **Early feedback on importance** (Keune). Fifteen minutes of consortium feedback suggested the study's X had only a second-order effect on its Y; the authors changed the research question, which led to publication.
- **Words set the contribution** (De Simone). Months of revision showed how swapping a few words (a specific standard vs. any common standard) changed the breadth of the question. The bullet version of the three paragraphs became the first slide of every talk — and writing it is often enough to decide to keep looking for a better idea.
- **Write it before taking it to faculty** (Lester). Trying to write the three paragraphs killed several ideas quickly, especially when importance or contribution couldn't be stated succinctly. For surviving ideas it signalled preparation and drew more detailed feedback; iterated, it grew into the introduction and front end of the dissertation.

## 8. Scholarly Improv rules (Appendix A, paraphrased)

A 15–25 minute exercise students can run without faculty.

- **Presenter:** write an informative title and the three paragraphs on one page (12-point, double-spaced, normal margins) and share it. Read it aloud — then stop. No backstory, no "let me give some background." Let the audience find where the page needs work.
- **Audience:** give a big-picture reality check. Does the proposal make sense overall? Is What / Why / How complete, internally consistent, and clearly written? Do your own readings or experience suggest concepts, variables, or considerations the presenter missed? Speak up.
- **Limits:** no handouts or slides. About 20 minutes per presenter; a timekeeper calls time at 25.

When the user wants improv prep, generate 5–8 audience questions spanning: conceptual clarity of X and Y, alternative theories, who cares and why, construct validity of x and y, Vs/Zs and selection (4v), data access and n, and what each possible outcome would mean.

## 9. Finding good questions

- **Fish in new fields.** Monitor changes in the accounting environment — new standards, regulations, enforcement, data sources — along with new theories and methods. Following the work of bodies such as the FASB, SEC, PCAOB, IASB, AICPA, GAO, and IFAC surfaces new and sometimes important problems.
- **Study Ball and Brown.** Ball and Brown's (2014) retrospective on their 1968 paper shows the full arc: importing theory from another field, inventing measures with good construct validity, believing in the idea enough to doubt a null result, surviving an initial rejection, and leaving open questions about δ and σ for later scholars.
- **Write it down.** Success depends on explaining new ideas about how and why the accounting world works, in writing. The three paragraphs are an economical way to start.
