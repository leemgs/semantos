# Semantos #410 — novelty / positioning strengthening (2027-01-01)

**Base:** `leemgs/semantos` main `bab3734` (Overall 3.5 borderline mock review).
**Request:** strengthen novelty, originality and approach 4–6x in intensity;
deeper related-work analysis; forceful sentences without exaggeration.
**Ethics:** no new label, call or observation. The only new numbers are
recomputed from committed files by `code/evaluation/cited_subset_triage.py`.
Inconclusive stays inconclusive (strong-control +3.9%, reliance); the
association caveat on cited-subset class is kept everywhere it is used.
Affiliation: SKKU only (`leemgs@g.skku.edu`); the anonymous PDF carries no
author/affiliation and no Samsung Electronics mention.

## Positioning redesign (what changed conceptually)

1. **From audit report to named failure mode.** Title, abstract, intro and
   contributions now lead with *selective grounding* and the
   *quantifier–citation mismatch*: a comparative claim quantifies over
   configurations its cited subset never covers (0/41 sufficient), so
   support is impossible by construction, not merely absent. This is the
   decisive difference from per-citation attribution scoring, which is
   invariant to the uncited remainder (Prop. per-citation).
2. **Joint vs marginal evaluation.** Decision accuracy, citation validity
   and claim support are framed as marginals of one joint object; each can
   pass while the joint object fails (45/50, 50/50, 32/77). Gating on one
   marginal certifies a promise nobody checked.
3. **Selector-relative value / information parity.** Decision value is a
   property of (model, selector information, regret regime rho). The
   +17.0/+10.2% table-relative gains shrinking to +3.9% (CI crossing zero)
   under an equally informed retrieval-mean selector is presented as the
   finding: a baseline denied the runs manufactures LLM value from
   aggregation.
4. **Estimability selected by the behavior under audit.** Deletion
   non-estimability for half the models is reframed from a weakness to a
   methodological result: missingness is informative; inconclusive ≠ null.
5. **Gate as abstention router.** Coverage–risk operating point stated
   (decides 2/40 documentation claims), explicitly without a conformal
   guarantee the calibration cannot support; silence ≠ abstention.
6. **Assigned-decision rationalization promoted** from appendix detail to
   headline evidence (kept 59/59; its runs cited 129/139): citations can
   rationalize a decision they did not produce.

## New analysis (actual run, committed data only)

`cited_subset_triage.py` → `cited-subset-triage.json`: quantifier–citation
mismatch as a triage screen over the 77 full-context claims.
Verified TP28/FP13/FN4/TN32; sensitivity 87.5% (Wilson 71.9–95.0),
specificity 71.1%, PPV 68.3%, NPV 88.9%, LR+ 3.03; blind majority
sensitivity 85.2%; strictest 73.3%. Verdict decomposition: cross
13 correct / 17 overstated / 11 wrong; own 22/0/2; table 10 + 1 wrong
attribution + 1 wrong unit — all 17 overstatements are comparative.
Model-cluster bootstrap intervals are wide (sensitivity 64–100%) and are
reported as such in Appendix O.3; the screen is prioritization, not a
validated diagnostic, and does not show rival citations would prevent
errors.

## Related work deepened (16 verified additions, all cited in text)

LLM-as-judge limits (Zheng et al. 2023; Panickssery et al. 2024),
attribution error types and corpora (Yue et al. 2023 AttrScore; Niu et al.
2024 RAGTruth; Honovich et al. 2022 TRUE), factored self-verification vs
intrinsic self-correction (Dhuliawala et al. 2024 CoVe; Asai et al. 2024
Self-RAG; Huang et al. 2024), selective prediction / abstention / deferral /
conformal (Kamath et al. 2020; Feng et al. 2024; Mozannar & Sontag 2020;
Angelopoulos & Bates 2023), human–AI overreliance and interpretable rules
(Bansal et al. 2021; Vasconcelos et al. 2023; Rudin 2019), parametric vs
retrieved trust (Mallen et al. 2023). Each is used for a specific contrast
(what that line cannot see), not as a citation dump. Bibliography
92 → 108 entries; every addition checked against proceedings/publisher
record (DOI or proceedings URL in the entry).

## Text rewritten

Title (selective grounding + selector-relative value; scope retained),
abstract (199 words, ARR ≤200), introduction, related work, protocol
citations paragraph (sufficiency/mismatch definition), Results §5.2
(triage + decomposition), discussion, conclusion, Appendix O.3 (triage
paragraph), ARR form (title/abstract/TL;DR/keywords synced). Results
detail paragraphs compressed to hold the page budget; no headline number
removed, detail remains in the appendix.

## Build

TinyTeX pdflatex + bibtex, full cycle: 96 pages, Conclusion ends p.8,
Limitations starts p.9, 0 undefined references/citations. Local snapshot
lacks `paper/figures/gate_replay.pdf` (not fetched), so that appendix
figure renders as a draft box locally; the file exists on main.
**PDF not pushed:** snapshot push is UTF-8 only, so `paper/main.pdf` on
main remains the older build and is stale relative to the pushed .tex.
Rebuild (with figures present) and verify p.8/p.9 before OpenReview
replacement; OpenReview title/abstract must be updated to match.

## Remaining ceiling (unchanged, evidence not presentation)

Independent pre-registered confirmatory host/workload (hosted roster
included) for decision value, and paid independent non-author labeling of
unseen-38 / Task B / natural text for the gate. Neither was simulated.
