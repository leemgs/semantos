# ACL 2027 pre-submission review: weaknesses and TODO (internal)

Strict reviewer-side reading of the body (pages 1-8), Limitations and Ethics,
2026-12-04. Venue fixed: ACL 2027 via ARR, long paper. Not part of the
submission; excluded from the anonymous release.

## Title

Kept: *Cited but Not Correct: Auditing Decisions, Citations and Claims in
Evidence-Grounded LLM Advice*. It names the paper's central finding and the
three audited levels and places the work in NLP (attribution, explanation)
rather than systems tuning. Adding "Configuration" would scope it more
narrowly but invites the "why is this an ACL paper?" objection; reliance is
not in the title because its result is weak (rare and unstable). No change
needed.

## Fixed in this pass

1. Abstract, database sentence. "most models ... misreport contrary evidence"
   overstated the result: misreading of the training table occurs in 9
   explanations from three of six models. Now: "21 of 27 answers leave the
   selector's choice; 13 of these misstate the evidence" (counts from
   Appendix K). The redundant "with database settings as a second domain" was
   dropped to stay within 200 words (now 197). The ARR form copy is updated.
2. Introduction: "Evaluations usually check at most one of them" (a sweeping,
   uncited claim) became "Existing evaluations typically check only one of
   them", which the following sentences support with citations.
3. §5.2: one-sided and front-loaded citation now has a reference rate.
   252/260 = 97% of cited runs belong to the chosen configuration against 25%
   if the 40 runs (10 per configuration) were cited at random; 209/260 = 80%
   fall in the first half against 50%. This answers "of course models cite
   supporting runs, but how unusual is it?" with numbers already in the data.

Checks after the edits: body still ends on page 8 (Limitations starts on page
8); no overfull boxes; no float beyond the text block; reproduction 33/33.

## Likely rejection reasons, ranked, with the current answer

| # | Reviewer objection | Risk | Current answer in the paper | What would close it |
|---|---|---|---|---|
| 1 | Main task is tiny (4 labels, one host, default best), so "no added value" is built in | High | Stated in §1 last paragraph and Limitations; §5.5 adds instances and a database domain | A task where the default is not best (author experiment) |
| 2 | Claim extraction and SQLite readings are AI-drafted, verified by one author only | High | Disclosed in §4, §5.5, Limitations, Ethics | Run annotation round 3 (Task A, Task B) |
| 3 | Robustness and mitigation reruns scored by automatic proxies, not verified labels | Medium | Disclosed in Limitations and §5.3 | Blind labels for those explanations |
| 4 | Reliance result is weak / non-estimable for half the models | Medium | Redesign in Appendix I; framed as self-consistency | None required; keep the claim modest |
| 5 | Small sample (97 claims; 5 seeds; greedy) | Medium | Wilson intervals in Appendix; prompt robustness rerun | More instances with verified labels |
| 6 | No evidence that readers are misled | Medium | Limitations "Effect on readers"; protocol prepared | Run the prepared human study (needs IRB/consent) |
| 7 | Hosted models not reproducible (providers, preview model) | Low | Disclosed; records and hashes released | None |
| 8 | Fit to ACL | Low | Framed as attribution/explanation evaluation; §2, §6 | None |

## TODO by priority

### P0 - before submission (author action, cannot be done by the assistant)

- [ ] Run annotation round 3 (`paper/annotation-round3/`, scorer
      `code/evaluation/blind_round3.py`). Task B checks the §5.5/abstract
      database readings; Task A checks claim extraction. If Task B kappa is low,
      weaken the database sentence in the abstract, §1 and §5.5 before
      submission; if it is high, replace "verified by an author" with the
      agreement figure.
- [ ] Author sign-off on the three wording changes above
      (`paper/author-verification.md`).
- [ ] Decide repository visibility during review. A public, non-anonymous
      repository with the same content is permitted (ACL has no anonymity
      period), but the paper and supplement must not link to it; the
      checklist already recommends making it private during review.
- [ ] Final ARR form: abstract copy (now 197 words) and the Responsible NLP
      checklist answers.

### P1 - strengthens acceptance, needs new experiments or annotation

- [ ] Verified (blind) labels for the explanations of the robustness,
      mitigation and further-instance reruns; until then they stay proxy-only.
- [ ] Local models on the further instances and the SQLite task.
- [ ] One task in which the default is not the best choice, so that added
      value is possible to observe (answers objection 1 directly).
- [ ] The prepared between-subjects reader study (objection 6).

### P2 - optional

- [ ] Before the camera-ready, search 2026 work on selective or post-hoc
      citation and add only papers verified against their official records
      (`scripts/check_references.py`).

No result, label or citation was added without data behind it; every number
in the edits above comes from the existing records.
