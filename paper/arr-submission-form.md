# ARR submission form — draft fields (target venue: ACL 2027)

Plain-text versions of the fields asked for on OpenReview, taken from the
current paper. Target: the ARR cycle feeding ACL 2027, then commitment to ACL
2027 after reviews. Paste them into the form; the chosen area and keywords are
suggestions.

## Title

Cited but Not Correct: Auditing Decisions, Citations and Claims in Evidence-Grounded LLM Advice on a Single-Host Kernel Task

## Abstract (≤200 words, plain text; synced with `paper/005-abstract.tex`)

We audit ten LLMs on a four-label kernel task with a non-LLM selector, matched deletion and exact claim checks. With evidence 45/50 calls (26/27 distinct answers) choose the optimum; all cite schema-valid IDs, but 252/260 cited runs favor the chosen label. Full-context misstatements affect 32/77 claims (blind non-author majority 27/77); across variants and labelings, 22–41/97. On the held-out-optimal grid (ρ=0), zero added value is a tautological ceiling by construction, not an empirical finding. After six failed probes (≤7.48%), a post-failure pre-locked amendment yields 1/24 second-host candidates (W100-j7) at 21.6% table-selector regret; open-weight models gain +17.0%, K-EXAONE +10.2%. Against retrieval-mean controls, gains are +3.9% (95% CI −6.0 to +13.8, crossing zero) and zero (exploratory, 5 answers/model, no labels). Reliance is inconclusive: five non-estimable models, 0% power, an 84-template substitute failing the pre-registered rule. A claim-graph layer closes the constructed paraphrase gap (0/24 to 24/24; 11/216 over-flags to zero), but natural-rationale agreement is provisional. Two supplementary non-author returns agree with the gate on 34/38 and 33/37 unseen explanations (gate κ=0.77 each; between-return κ=0.82).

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
current cycle's call for papers in case it asks about this.

## Software / data upload

Upload the zip built by
`python3 scripts/make_anonymous_release.py --out <dir> --zip` from the final
commit as supplementary software and data.
