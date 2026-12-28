# ARR submission form — draft fields (target venue: ACL 2027)

Plain-text versions of the fields asked for on OpenReview, taken from the
current paper. Target: the ARR cycle feeding ACL 2027, then commitment to ACL
2027 after reviews. Paste them into the form; the chosen area and keywords are
suggestions.

## Title

Cited but Not Correct: Auditing Decisions, Citations and Claims in Evidence-Grounded LLM Advice

## Abstract (200 words, plain text; synced with `paper/005-abstract.tex`)

LLMs recommend actions citing evidence, promising a good action, true claims and reliance. We audit ten LLMs (7B to frontier) on a single-host, four-label, default-best kernel task with an equally informed selector, matched deletion, claim checks and held-out replay: with evidence nine of ten models reproduce the selector's optimum (45/50) with valid citations; citations are one-sided (252/260) and 41/97 audited claims (full-context 32/77) misstate evidence under AI-drafted, author-verified labels (blind annotators 35–38/97; 22/97=22.7% excluding overstatements). In SQLite conflict, 21/27 follow the runs, 13/21 misstating them. With ε>0, positive value requires selector regret ρ>0: seven regimes bound modal departures at +6.1% (95%); after six pre-registered probes reached ≤7.48%, a pre-locked amendment's widened grid yields a second-host conflict at ρ=21.6% (95% CI 18.0–25.3) on 30 fresh blocks and +17.0% (+11.5 to +22.5) for departing to sync_off_wal. Reliance: 5/10 models non-estimable; 5/24 seeds = 1/13 units, 1/5 (Clopper–Pearson 0.5–71.6%). A deterministic gate with a structural claim-graph layer closes the paraphrase gap (0/24 to 24/24) and over-flags (11/216 to 0); on human-labelled rationales the layer alone agrees on 54/60 blind (κ=0.80, 3 abstain) and 33/38 unseen, its two-tier router matches the literal gate (57/60, κ=0.90; 32/38 unseen, an author's blind reading), and abstains outside its grammar.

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
