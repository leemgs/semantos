# ARR submission form — draft fields (target venue: ACL 2027)

Plain-text versions of the fields asked for on OpenReview, taken from the
current paper. Target: the ARR cycle feeding ACL 2027, then commitment to ACL
2027 after reviews. Paste them into the form; the chosen area and keywords are
suggestions.

## Title

Cited but Not Correct: Auditing Decisions, Citations and Claims in Evidence-Grounded LLM Advice

## Abstract (198 words, plain text; synced with `paper/005-abstract.tex`)

LLMs recommend actions citing prompt evidence, promising a good action, true claims, and a decision resting on what is cited. We audit these promises with an equally informed non-LLM selector on the same evidence, matched deletion, claim checks and held-out outcomes. On Linux kernel configuration advice, ten LLMs (7B to frontier), a single-host, four-label, default-best task, the promises come apart: without evidence nine mostly choose worse, with it nine reproduce the selector's optimum; citations are valid but one-sided (252/260 cited runs of the chosen configuration); 41/97 audited claims misstate the evidence under AI-drafted, single-author-verified primary labels (independent non-author blind annotators give 35–38/97; the expanded 47/118, 39.8%, adds 21 rule-checked, not human-labeled statements, a sensitivity bound). In a SQLite conflict task (hosted), 21/27 answers follow the runs (10/30 with prose logs) and 13/21 misstate the evidence. Matched-deletion reliance is non-estimable for 5/10 models, with 0% power at n=5 (25–157 pairs/model need 80% power): inconclusive, not null. A deterministic gate flags checkable claim errors for human review: agrees with 57/60 in-sample blind labels (κ=0.90$) and 32/38 unseen labels (κ=0.65$; an author's blind reading; 0 independent non-author responses to the 86-item kit), over-flags 11/216 constructed true statements, misses natural paraphrases (0/24).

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
