# ARR submission form — draft fields (target venue: ACL 2027)

Plain-text versions of the fields asked for on OpenReview, taken from the
current paper. Target: the ARR cycle feeding ACL 2027, then commitment to ACL
2027 after reviews. Paste them into the form; the chosen area and keywords are
suggestions.

## Title

Cited but Not Correct: Selective Grounding and Selector-Relative Value in Evidence-Grounded LLM Advice on a Single-Host Kernel Task

## Abstract (≤200 words, plain text; synced with `paper/005-abstract.tex`)

A citation promises the evidence shown matters. On a single-host, four-label kernel task we audit that promise jointly—decision, cited subset and claim—for ten LLMs, with an equally informed non-LLM selector, matched deletion and exact checks. The promises come apart: 45/50 full-context answers choose the optimum and all 50 cite schema-valid IDs, yet 252/260 cited runs favor the chosen label (selective grounding). Comparative claims quantify over configurations citations never cover (0/41 cited sets sufficient)—a quantifier–citation mismatch—and misstate at 28/41 (68.3%) against 4/36 (11.1%); all 17 overstatements are comparative. As a triage screen, mismatch flags 53% of claims and captures 87.5% of misstatements; quantified rankings are 21/21 misstated versus 7/20 other comparisons and 4/36 own/table claims (1.00 flag per catch; blind non-author majority: 85.2%). Citations rationalize assigned worse decisions (kept 59/59; cited 129/139). Decision value is selector-relative: at held-out-optimal ρ=0 zero added value is tautological; in a post-hoc second-host regime the gain over an equally informed retrieval-mean control is +3.9% (95% CI −6.0 to +13.8)—inconclusive, as is reliance (five models non-estimable). A deterministic gate verifies rationales without touching actions, abstaining outside its grammar (decides 2/40 documentation claims). Authorize by the selector; verify claims against full evidence; a valid citation list certifies neither.

## TL;DR

Valid citations can selectively ground a correct decision while the rationale
misstates exactly the comparisons its citations cannot support; decision value
must be measured against an equally informed selector, and rationales verified
separately from actions.

## Keywords

Use these, in this order (the first ones drive reviewer matching toward
attribution and faithfulness expertise rather than systems):

attribution evaluation; citation faithfulness; selective grounding;
quantifier–citation mismatch; explanation faithfulness;
claim verification; data-to-text factual accuracy; grounded generation;
LLM evaluation; decision support

## Area (recommended)

**Primary: Interpretability and Analysis of Models for NLP.** The paper's
findings are about model rationales: whether cited evidence is represented
correctly (claim level), which evidence is selected (citation level) and
whether decisions depend on it (reliance level). Reviewers in this area know
faithfulness and attribution work (AIS, ALCE, deletion-based tests), which is
the comparison the paper invites.

Fallback if the cycle has no such area or it is over-subscribed: Resources
and Evaluation (emphasize the audit protocol, the released per-claim
annotations with three-rater agreement, and the reproduction script).

Avoid NLP Applications: it invites reviewers who judge the configuration task
itself, where the paper deliberately makes no performance claim.

Check the exact area names against the current ARR cycle's list before
submitting; names change between cycles.

## Contribution types (check the matching boxes)

- Model analysis & interpretability
- Data analysis / evaluation methodology
- Software and data: provided as supplementary material (anonymized zip)

## Languages studied

English

## Paper type

Long paper (8 pages + unlimited references, Limitations, Ethical considerations and
appendix).

## Previous submission

The ARR form asks only about earlier ARR submissions. The work was previously
submitted to AAAI-27 under a different, systems-oriented framing; ARR does not
require reporting submissions to non-ARR venues. **[Author check]** Check the
current cycle's call for papers in case it asks about this. **AAAI-27
dual-submission check status (2026-12-30):** the ARR #410 record links the
AAAI-27 OpenReview forum `VpqIKVYuDM` as an existing preprint, and that forum
still appears on the author's OpenReview profile; no withdrawal or decision
confirmation is stored in this repository. Before submitting, confirm that
the AAAI-27 submission is no longer under review (withdrawn or decided), since
concurrent formal review of the same manuscript would be a dual submission.

## Software / data upload

Upload the zip built by
`python3 scripts/make_anonymous_release.py --out <dir> --zip` from the final
commit as supplementary software and data.

## Submission artifact (rebuilt 2027-01-01, Round-4 within-cross tiering pass)

- File: `paper/main.pdf` (single submission PDF, all appendices A–AA).
- Pages: 98 (Conclusion ends p. 8 line 653; Limitations starts p. 9 line 655;
  Ethical considerations p. 12; References from p. 13; Appendix A from p. 19;
  Appendix AA p. 92; Appendix AB p. 95).
- Size / SHA-256: 767,946 bytes /
  `0ba95f9689cf9353b4811c66b7472fde546c145d8db8650abb645a0ec498056b`.
- Abstract above is synced word for word with `paper/005-abstract.tex`
  (200 whitespace-separated words, ≤200).
- Page-count note: the Round-3 reviewer's pdfLaTeX (TeX Live 2023) build of the
  pre-edit sources had 101 pages with the Conclusion ending p. 8; the Tectonic
  0.15.0 build after the 2026-12-31 float re-flow and table-counter fix was
  95 pages, and the 2027-01-01 novelty/page-limit repair (body compressed,
  Table 49 overfull removed) was 97 pages; the 2027-01-01 Round-4 pass adds
  Appendix AB (within-cross tiering, Tables 97–98, Figure 4) and is 98 pages
  with Conclusion p. 8 / Limitations p. 9 (Tables 1–98 + V.1–V.2, continuous).
