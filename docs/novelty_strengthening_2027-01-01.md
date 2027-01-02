# Semantos #410 — novelty / positioning strengthening (2027-01-01)

<!-- at-a-glance -->
> **What this page gives you:** the 2027-01-01 novelty/positioning pass — six conceptual repositioning moves, the new quantifier–citation triage analysis, 16 verified related-work additions, the rewritten sections and the rebuild.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Base | `bab3734` (Overall 3.5 borderline mock review) | header |
| Positioning moves | **6** | Positioning redesign |
| New analysis | quantifier–citation mismatch triage over 77 claims | New analysis |
| Triage sensitivity / specificity | **87.5%** (Wilson 71.9–95.0) / 71.1% | New analysis |
| Related-work additions | **16** verified, all cited in text | Related work deepened |
| Bibliography | 92 → **108** entries | Related work deepened |
| Abstract | 199 words (≤ 200) | Text rewritten |
| Rebuilt PDF | **97 pages** · Conclusion p.8 · Limitations p.9 | Build |

```mermaid
mindmap
  root((Selective grounding))
    Named failure mode
      quantifier-citation mismatch
      0/41 sufficient
    Joint vs marginal evaluation
      45/50, 50/50, 32/77
    Selector-relative value
      +3.9% under equal information
    Informative missingness
      inconclusive is not null
    Gate as abstention router
      decides 2/40
    Assigned-decision rationalization
      kept 59/59, cited 129/139
```

**Triage confusion counts on the 77 verified claims** (New analysis):

| | Misstated | Not misstated |
|---|---:|---:|
| **Flagged** | TP 28 | FP 13 |
| **Not flagged** | FN 4 | TN 32 |

```mermaid
xychart-beta
    title "Triage screen operating point (%)"
    x-axis [ "sensitivity", "specificity", "PPV", "NPV" ]
    y-axis "Percent" 0 --> 100
    bar [87.5, 71.1, 68.3, 88.9]
```

> [!NOTE]
> The screen is prioritization, not a validated diagnostic: model-cluster bootstrap sensitivity is wide (64–100%), and it does not show rival citations would prevent errors.

---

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

Tectonic 0.15.0 (repository pipeline), full cycle: **97 pages**, 754,309
bytes, SHA-256 `baf5123119fb7da0669ef34b7ef1ac8c94f5729657612956d776b1c3b3190412`;
Conclusion ends p.8 (line 654), Limitations starts p.9 (line 655), 0 overfull
boxes, `??` 0, 0 undefined references/citations, anonymity clean. The
2027-01-01 review-fix pass compressed the body to the 8-page limit, removed
the Table 49 overfull box, completed the Feng 2024/Bansal 2021 page numbers
and the TRUE description, registered the two new result JSON files in the
data manifest (282 files), and restored `pytest` (301 passed) and
`reproduce_paper.py` (306/306). `paper/main.pdf` in this commit is rebuilt
from these sources.

## Remaining ceiling (unchanged, evidence not presentation)

Independent pre-registered confirmatory host/workload (hosted roster
included) for decision value, and paid independent non-author labeling of
unseen-38 / Task B / natural text for the gate. Neither was simulated.
