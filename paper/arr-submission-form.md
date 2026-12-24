# ARR submission form — draft fields (target venue: ACL 2027)

Plain-text versions of the fields asked for on OpenReview, taken from the
current paper. Target: the ARR cycle feeding ACL 2027, then commitment to ACL
2027 after reviews. Paste them into the form; the chosen area and keywords are
suggestions.

## Title

Cited but Not Correct: Auditing Decisions, Citations and Claims in Evidence-Grounded LLM Advice

## Abstract (199 words, plain text; synced with `paper/005-abstract.tex`)

LLMs recommend actions citing evidence, promising a good action, true claims and reliance on what is cited. We audit them with an equally informed non-LLM selector, matched deletion, claim checks and held-out outcomes. On a single-host, four-label, default-best kernel task, ten LLMs (7B to frontier) show the promises come apart: with evidence nine reproduce the selector's optimum (45/50) and all 50 cite valid IDs, yet citations are one-sided (252/260) and 41/97 audited claims misstate the evidence under AI-drafted, author-verified labels (independent blind annotators give 35–38/97). In a SQLite conflict task, 21/27 follow the runs and 13/21 misstate them. Extending Proposition 2 to selector error ε>0, positive value requires measured selector regret ρ>0; across seven regimes every modal departure has a 95% upper bound of +6.1%. Reliance is bounded: 5/10 models are non-estimable (they cite the single table item), and 5/24 seeds are 1/13 units and 1/5 models (CP 0.5–71.6%). A deterministic gate with a structural claim-graph layer closes the constructed paraphrase gap (0/24 to 24/24) and over-flags (11/216 to 0) out-of-fold, yet on human-labelled rationales is non-inferior to the literal gate (57/60, κ=0.90; 26/27; 32/38 unseen is an author's blind reading) and abstains on natural paraphrases outside its grammar.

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
