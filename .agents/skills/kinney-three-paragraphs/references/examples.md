# Worked examples

Original illustrations written for this skill (not taken from Kinney's paper). Use them to calibrate length, tone, voice, citation density, and the conceptual-then-operational move — not as templates to copy. Each proposal's three paragraphs fall within 150–300 words (citations included) and follow the skill's voice rules: unlabeled paragraphs, no first person, present tense, key constructs in italics.

Every reference below was verified in October 2026 — journal articles against Crossref (all authors, year, title, volume, pages, DOI) with abstracts read, and regulatory sources against the issuing body's documents or official listings. The examples also show what verification is for: in three of the four topics, the search for references turned up a close prior study, and the second paragraph was rewritten to say what is new relative to it. Treat these references as illustrations, not as a reading list to reuse without checking.

## Contents
1. Archival example — public tax transparency (full draft-mode output)
2. Experimental example — critical audit matters (proposal + notes)
3. Critique-and-revise example — a Research Jeopardy draft

---

## Example 1 — Archival (draft mode, full output)

**User prompt:** "I want to study whether public country-by-country tax reporting makes multinationals avoid less tax. Can you write a Kinney three-paragraph proposal?"

# Public Country-by-Country Reporting Beyond Banks: Does Tax Transparency Discipline Multinationals?

Does *public disclosure* of where a multinational earns its profits and pays its taxes reduce its *tax avoidance*? Reputational-cost theories predict that making the gap between reported profits and real activity visible to the public, not only to tax authorities, raises the expected cost of profit shifting; public scrutiny of subsidiary locations is associated with higher tax expense for U.K. firms (Dyreng, Hoopes, and Wilde 2016).

The answer is important because (a) the European Union now requires multinationals with consolidated revenue above €750 million to publish country-by-country tax reports (EU 2021), and (b) companies argue that the disclosures impose proprietary costs. Evidence from the earlier bank-only mandate is mixed: exposed banks raised their tax expense (Overesch and Wolff 2021), but there is no robust evidence of a change in consolidated effective tax rates (Joshi et al. 2020). Banks are regulated and hold few mobile intangibles, so whether public disclosure disciplines industrial and technology multinationals remains open. If it does not, the mandate imposes costs without changing tax behavior.

Above the €750 million threshold, public reporting and the global minimum tax (EU 2022) both take effect around 2024, so the design compares multinationals publishing country-by-country data for the first time with those already publishing it voluntarily under the GRI 207 standard (GRI 2019). Both groups face the minimum tax, but only the first faces new public scrutiny. Tax avoidance is measured by cash effective tax rates and the share of subsidiaries in tax havens. Matching on industry, size, profitability, and pre-period tax rates addresses prior causes of tax behavior. The sample covers about 1,000 multinationals over 2019–2027.

## References

Dyreng, S. D., J. L. Hoopes, and J. H. Wilde. 2016. Public pressure and corporate tax behavior. *Journal of Accounting Research* 54 (1): 147–186. https://doi.org/10.1111/1475-679x.12101

European Union (EU). 2021. Directive (EU) 2021/2101 of the European Parliament and of the Council of 24 November 2021 amending Directive 2013/34/EU as regards disclosure of income tax information by certain undertakings and branches. *Official Journal of the European Union* L 429. https://eur-lex.europa.eu/eli/dir/2021/2101/oj

European Union (EU). 2022. Council Directive (EU) 2022/2523 of 14 December 2022 on ensuring a global minimum level of taxation for multinational enterprise groups and large-scale domestic groups in the Union. *Official Journal of the European Union* L 328. https://eur-lex.europa.eu/eli/dir/2022/2523/oj

Global Reporting Initiative (GRI). 2019. *GRI 207: Tax 2019*. https://www.globalreporting.org/publications/documents/english/gri-207-tax-2019/

Joshi, P., E. Outslay, A. Persson, T. Shevlin, and A. Venkat. 2020. Does public country-by-country reporting deter tax avoidance and income shifting? Evidence from the European banking industry. *Contemporary Accounting Research* 37 (4): 2357–2397. https://doi.org/10.1111/1911-3846.12601

Overesch, M., and H. Wolff. 2021. Financial transparency to the rescue: Effects of public country-by-country reporting in the European Union banking sector on tax avoidance. *Contemporary Accounting Research* 38 (3): 1616–1642. https://doi.org/10.1111/1911-3846.12669

*Word count: 266 (three paragraphs incl. citations; title and references excluded)*

---

## Kinney check

**Libby boxes**

| Conceptual X | Conceptual Y | Operational x | Operational y | Vs | Zs |
|---|---|---|---|---|---|
| Public tax transparency | Tax avoidance | First-time public CbCR discloser × post-2024 | Cash ETR; share of haven subsidiaries | Industry, size, profitability, pre-period ETR, prior voluntary disclosure | Global minimum tax (differenced out), statutory rate changes |

**Predictive validity**

| Link | Rating | Note / fix |
|---|---|---|
| 1 External | Reasonable | Extends bank evidence to all large multinationals; still EU-specific. |
| 2 Construct (cause) | Strong | The mandate creates a clear change in public disclosure for first-time disclosers. |
| 3 Construct (effect) | Reasonable | Cash ETRs move for many reasons; haven-subsidiary share adds a profit-shifting measure. |
| 4 Internal | Reasonable | Same-threshold minimum tax is the main threat; comparing two above-threshold groups differences it out. |
| 4v Selection | Weak | Voluntary GRI 207 disclosers chose transparency and may already avoid less. Fix: match on pre-period avoidance, test parallel pre-trends, and examine firms that start voluntary reporting late. |
| 5 Statistical | Reasonable | Cluster by firm; first public reports arrive with a lag, so the post-period is short. |

**Outcome anticipation.** Assume δ ≈ 1.5 points of cash ETR, σ ≈ 6 points, 70% first-time disclosers, n ≈ 1,000 firms:
`python3 scripts/power_check.py slope --delta 1.5 --sigma 6 --n 1000 --share-treated 0.7` → power ≈ 0.98; minimum detectable δ ≈ 1.0 point (β ≈ 0.22 at δ = 1.0). Perils: first reports for calendar-year firms appear only in 2026, so post-period data are thin; identifying voluntary GRI 207 reporters requires hand collection.

**Stop Signs.** 1 Pass — question is clear and the Why differentiates from the bank studies. 2 Caution — selection into voluntary disclosure (4v). 3 Pass with caution — powered for moderate effects, but the post-period is short.

**Reference check.**
- Dyreng, Hoopes, and Wilde 2016; Joshi et al. 2020; Overesch and Wolff 2021 — Crossref records match on all fields; abstracts read. The draft first listed Joshi et al. with three authors; Crossref lists five, corrected.
- EU 2021 and EU 2022 — titles, dates, Official Journal numbers, the €750 million threshold, and 2024 application dates confirmed through official listings and practitioner summaries (EUR-Lex blocks automated fetches); page ranges omitted because they were not confirmed.
- GRI 2019 — confirmed on the GRI site; disclosure 207-4 is country-by-country reporting.
- Prior-work search: the two bank studies cover the 2014 bank mandate; a Crossref search found no study of the 2021 all-industry directive's effect on tax behavior, so the Why says what extending beyond banks adds.

**Assumptions to confirm.** [All-industry 2021 mandate rather than banks] [Voluntary GRI 207 reporters as the control group] [Cash ETR and haven subsidiaries as outcomes]

**Three questions a Scholarly Improv audience would ask**
1. Why would public disclosure matter if tax authorities already see the data — who imposes the reputational cost?
2. Are voluntary GRI 207 reporters a credible control group, given they chose transparency?
3. With first reports arriving in 2026, is the post-period long enough to see a change?

**Why this works.** The first paragraph is entirely conceptual and opens with the question itself. The second names the decision and the audiences, and — because the reference search found the bank studies — says exactly what is new. The third maps x and y onto X and Y and handles the same-threshold minimum tax head-on. Citations do work in each paragraph; none is decoration.

---

## Example 2 — Experiment (proposal + notes)

**User prompt:** "draft a 3-paragraph proposal: do CAMs reduce auditor liability? I'd run an online experiment with jurors"

# Stale Warnings? Repeated Critical Audit Matters and Perceived Auditor Negligence

Does repeating the same *critical audit matter* year after year weaken its power to shift blame when a misstatement later emerges in that area? Attribution theory predicts that a specific warning makes a misstatement more foreseeable to investors and lowers *perceived auditor negligence*. A warning repeated unchanged for years may instead read as boilerplate, or as a sign that the auditor saw a persistent risk and did too little.

The answer is important because (a) auditors of large accelerated filers have reported critical audit matters (CAMs) since 2019 (PCAOB 2017), so a CAM can now appear in a company's report year after year, and (b) experiments that link CAMs to lower auditor liability present a single year's report (Brasel et al. 2016; Kachelmeier et al. 2020), while other work points to higher liability under precise standards (Gimbar, Hansen, and Ozlanski 2016). Boilerplate audit-report language is associated with less informative disclosure (Chang, Chi, and Stone 2026). If repetition erases the forewarning effect, auditors gain from refreshing CAM language; if not, standardized CAMs carry no extra liability cost.

A between-subjects experiment with jury-eligible U.S. adults manipulates CAM history (first-year CAM vs. the same CAM repeated verbatim for five years) and CAM wording (client-specific vs. boilerplate), with a no-CAM control; every condition ends with a misstatement discovered in the CAM area. Participants read an audit-failure case, judge auditor negligence (verdict and 0–10 likelihood), and recommend damages. Random assignment neutralizes prior differences among participants, and identical case facts hold other information constant. Manipulation checks verify that participants noticed the CAM's history. The planned sample is about 500 participants.

## References

Brasel, K., M. M. Doxey, J. H. Grenier, and A. Reffett. 2016. Risk disclosure preceding negative outcomes: The effects of reporting critical audit matters on judgments of auditor liability. *The Accounting Review* 91 (5): 1345–1362. https://doi.org/10.2308/accr-51380

Chang, Y.-T., W. Chi, and D. N. Stone. 2026. Does audit partner industry expertise reduce boilerplate language in key audit matter (KAM) reporting? *Accounting Horizons* 40 (3): 59–83. https://doi.org/10.2308/horizons-2023-117

Gimbar, C., B. Hansen, and M. E. Ozlanski. 2016. The effects of critical audit matter paragraphs and accounting standard precision on auditor liability. *The Accounting Review* 91 (6): 1629–1646. https://doi.org/10.2308/accr-51382

Kachelmeier, S. J., D. Rimkus, J. J. Schmidt, and K. Valentine. 2020. The forewarning effect of critical audit matter disclosures involving measurement uncertainty. *Contemporary Accounting Research* 37 (4): 2186–2212. https://doi.org/10.1111/1911-3846.12583

Public Company Accounting Oversight Board (PCAOB). 2017. *The Auditor's Report on an Audit of Financial Statements When the Auditor Expresses an Unqualified Opinion and Related Amendments to PCAOB Standards*. PCAOB Release No. 2017-001. Washington, DC: PCAOB. https://assets.pcaobus.org/pcaob-dev/docs/default-source/rulemaking/docket034/2017-001-auditors-report-final-rule.pdf

*Word count: 264*

**Notes.**
- The user's original idea (CAM vs. no CAM, misstatement in or outside the CAM area, mock jurors) is close to Brasel et al. (2016). The reference search surfaced that, so the proposal moves to a question those single-year experiments could not ask: what happens once CAMs repeat.
- The first paragraph states two rival predictions, which strengthens the second: either sign of δ changes what auditors should do with CAM language.
- Reference check: the three experiments' abstracts describe single-report manipulations (foreseeability, standard precision, measurement uncertainty); none mentions multi-year CAM history. The PCAOB release's title, number, and date were confirmed on the release itself, and the 2019 effective date for large accelerated filers through PCAOB and practitioner sources. A Crossref search found no experiment on repeated CAMs, but a fuller search (SSRN, Google Scholar) belongs on the to-do list before investing.
- Power: four cells of about 125 detect d ≈ 0.32 at 80% power (`power_check.py diff --d 0.3 --n 125` gives β ≈ 0.23 at d = 0.3). A repetition effect may be smaller than a CAM-vs.-no-CAM effect, so note the risk in the Kinney check.

---

## Example 3 — Critique and revise

**User's draft:**

> **Textual Analysis of 10-K Risk Factors**
>
> Using a sample of 45,000 firm-years from 2006–2022 and a machine-learning measure of risk factor tone, I find that firms with more negative risk factor tone have significantly lower future stock returns (t = 3.1). This is consistent with investors underreacting to textual information. These findings have important implications for investors, regulators, and researchers.

**Overall read.** There is a real idea here, but it is written as Research Jeopardy — finding first, theory second, an unstated "important implications" last — and it reports results, so it's a summary of a regression rather than a proposal.

**Paragraph-by-paragraph diagnosis**
- **What (missing).** The only concepts are operational: a tone measure and returns. What is the conceptual X — downside risk information? information that is costly to process? What theory predicts slow price adjustment, and why to words specifically?
- **Why (vague).** Which regulator, and what decision? Would investors trade differently? What does the machine-learning measure capture that earlier measures couldn't?
- **How (thin).** What controls rule out that negative tone simply reflects bad fundamentals that are later revealed (a V that drives both x and y)? Is "tone" new information or boilerplate repeated from last year?
- **References (none).** The draft cites nothing. A quick search turns up Cohen, Malloy, and Nguyen (2020), which already links changes in 10-K language to future returns and reports no announcement effect. The revision has to say what is new relative to that paper.
- **Voice.** "I find" is both first person and a result. A proposal makes the question and the design the subjects and states predictions, not findings.
- **Title.** Names a technique, not a question.
- **Large n.** With 45,000 firm-years a t of 3.1 can correspond to a trivially small effect. What drift would be economically meaningful?
- **Length.** About 60 words — well under the 150-word floor; the missing pieces are What and Why.

**Consistency check.** Without a conceptual X and Y there is nothing for x and y to measure, so construct validity cannot yet be judged.

**Revised version**

# Risk Disclosed in Words: Do Investors Underreact to 10-K Risk Factors?

Do investors with limited attention underprice *risk information disclosed in narrative form* rather than in numbers? Limited-attention theory predicts that how information is presented affects how fully *prices* reflect it (Hirshleifer and Teoh 2003), so new downside risk described in words should be reflected in prices gradually rather than when it is disclosed.

The answer is important because (a) the SEC's 2020 amendments to the risk factor rules aim to make these disclosures more readable and less repetitive (SEC 2020), and (b) investors appear inattentive to year-over-year changes in 10-K language (Cohen, Malloy, and Nguyen 2020), yet similarity-based change measures cannot tell whether a change adds risk or merely rewords boilerplate. If prices absorb new risk content slowly, the form of narrative disclosure affects market efficiency; if prices respond fully at filing, concern about unread risk factors is overstated. A language-model measure can separate new risk content from rewording.

The sample includes 10-K filings from 2006–2022, about 45,000 firm-years. A language-model measure captures the new downside-risk content of each filing's risk factors relative to the prior year, with a similarity-based change measure as a benchmark, and returns in the filing window and over the following twelve months capture price adjustment. Controls for known return predictors and concurrent fundamental news (earnings surprises, analyst revisions, size, book-to-market, and momentum) separate disclosure from performance, and a split on investor attention tests the mechanism. Given the large sample, the analysis reports the economic magnitude of any drift, not only its significance.

## References

Cohen, L., C. Malloy, and Q. Nguyen. 2020. Lazy prices. *The Journal of Finance* 75 (3): 1371–1415. https://doi.org/10.1111/jofi.12885

Hirshleifer, D., and S. H. Teoh. 2003. Limited attention, information disclosure, and financial reporting. *Journal of Accounting and Economics* 36 (1–3): 337–386. https://doi.org/10.1016/j.jacceco.2003.10.002

Securities and Exchange Commission (SEC). 2020. *Modernization of Regulation S-K Items 101, 103, and 105*. Release Nos. 33-10825; 34-89670. Washington, DC: SEC. https://www.sec.gov/files/rules/final/2020/33-10825.pdf

*Word count: 247*

**What changed.** Reordered into What-Why-How; replaced results with a plan; opened with the research question and named the concept (costly-to-process risk information) and theory (limited attention); gave the second paragraph a specific rule change and two meaningful outcomes; positioned the study against Cohen, Malloy, and Nguyen (2020) — the closest prior work, found while verifying references — by distinguishing new risk content from mere textual change; added controls for fundamental news (the main internal-validity threat); flagged economic magnitude for the large n; removed first person and wrote the design in present tense; added three verified references (Crossref for the two articles; the SEC release's title, numbers, and stated aims checked on the release itself).
