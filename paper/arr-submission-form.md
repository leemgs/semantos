# ARR submission form — draft fields (target venue: ACL 2027)

Plain-text versions of the fields asked for on OpenReview, taken from the
current paper. Target: the ARR cycle feeding ACL 2027, then commitment to ACL
2027 after reviews. Paste them into the form; the chosen area and keywords are
suggestions.

## Title

Cited but Not Correct: Auditing Decisions, Citations and Claims in Evidence-Grounded LLM Advice on a Single-Host Kernel Task

## Abstract (≤200 words, plain text; synced with `paper/005-abstract.tex`)

On a single-host, four-label kernel task, we audit ten LLMs with an equally informed non-LLM selector, matched deletion and exact claim checks. With evidence, 45/50 calls (26/27 distinct answers) choose the optimum and all cite schema-valid IDs, but 252/260 cited runs favor the chosen label. Full-context misstatements affect 32/77 claims (27/77 by blind non-author majority); across label definitions, 22–41/97. On the held-out-optimal grid (ρ=0), zero added value is a tautological ceiling by construction. Reliance is inconclusive: five models non-estimable and 0% power. In an exploratory, post-hoc second-host regime (1/24 candidates after six failed pre-registered probes, ≤7.48%), departures exceed the two-block table but not an equally informed retrieval-mean control: +3.9% (95% CI −6.0 to +13.8, crossing zero). A deterministic gate flags claim–evidence errors without changing the decision: 57/60 in-sample against an LLM (Claude) check (not human annotation), and 32/38 unseen against an author's blind reading (κ=0.65). Its claim-graph layer closes the constructed paraphrase gap (0/24 to 24/24; 11/216 over-flags to zero), though natural-rationale agreement is provisional. Two supplementary self-identified non-author returns agree with the gate on 34/38 and 33/37 unseen explanations (gate κ=0.77 each; between-return κ=0.82).

## TL;DR

LLM configuration advice that cites valid evidence is no better than a selector
that reads the same evidence, cites it one-sidedly, and misstates it in 41 of
97 audited claims; we propose an audit protocol that measures these gaps.

## Keywords

Use these, in this order (the first ones drive reviewer matching toward
attribution and faithfulness expertise rather than systems):

attribution evaluation; citation faithfulness; explanation faithfulness;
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

## Submission artifact (rebuilt 2027-01-01, loop-1 pass)

- File: `paper/main.pdf` (single submission PDF, all appendices A–AA).
- Pages: 95 (Conclusion ends p. 8; Limitations starts p. 9; Ethical
  considerations p. 12; References from p. 13; Appendix A from p. 18;
  new Appendix O.3 p. 50; Appendix AA p. 88).
- Size / SHA-256: 739,980 bytes /
  `8a10e1034f6f62a5c6d303bcf638c097094556c4c551fe3382ebccd0dd0f128a`.
- Abstract above is synced word for word with `paper/005-abstract.tex`
  (185 whitespace-separated words, ≤200).
- Page-count note: the Round-3 reviewer's pdfLaTeX (TeX Live 2023) build of the
  pre-edit sources had 101 pages with the Conclusion ending p. 8; the Tectonic
  build after the 2026-12-31 float re-flow and table-counter fix is 95 pages
  and keeps Conclusion p. 8 / Limitations p. 9 (Tables 1–95 + V.1–V.2,
  continuous; the 2027-01-01 loop-1 text edits keep the same 95-page layout).
