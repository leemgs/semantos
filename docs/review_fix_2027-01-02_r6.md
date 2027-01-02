# R6 pass (2027-01-02): citation-budget frontier, exact permutation inference, tie-breaking / label-flip robustness and the definition-free operating point

<!-- at-a-glance -->
> **What this page gives you:** the R6 pass — how small a citation budget would have sufficed (four IDs, 41/41), how far the observed answers were from it (0/41 sufficient vs 21.58 expected from a random draw), exact permutation p-values with multiplicity control, how many label flips it takes to change a conclusion, and the definition-free value-error operating point.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Baseline → result | `acd266b` (100 pp.) → `paper/main.pdf` **101 pages** (byte-identical rebuild) | header |
| Budget frontier | 4-ID cap **41/41** · 3-ID 16/41 · 2-ID 11/41; six-ID cap not binding | What was added #1 |
| Allocation shortfall | 94 swaps = **39.2%** of 240 cited slots vs **4** observed rival citations (1.7%) | #1 |
| Random draw vs observed | expected **21.58/41** sufficient (52.6%) vs observed **0/41** | #1 |
| Exact inference | 417 states · trend p **1.32e-11** · area p **1.49e-11** · Holm and BH reject all 6 tests | #2 |
| Robustness | tier ordering 21/32 under every tie-breaking · minimum flips 3 / 7 / 13 / 15 | #3 |
| Value-error endpoint | tier 1: sensitivity 26.7%, PPV 19.0% · tiers 1–2: 73.3%, PPV 26.8% | #4 |
| New appendix / tables | Appendix AD · Tables 102–104 | header |
| Tests | ✅ 338 passed · `reproduce_paper.py` **326/326** · manifest 285 files | Verification log |
| LaTeX / anonymity | Overfull 0 · undefined 0 · LaTeX Warning 0 · `??` 0 · anonymity clean | Verification log |
| Still external | ⏳ pre-registered host/workload confirmation · paid non-author blind labels · powered reliance design | Honest limits |

```mermaid
flowchart LR
    R5["R5: 41/41 feasible<br/>within 6 IDs"] --> B["Budget frontier<br/>4 IDs enough"]
    B --> G["Gap: 94 swaps needed<br/>4 rival cites observed"]
    T["Tier counts 21 / 7 / 4"] --> X["Exact permutation<br/>417 states"]
    X --> M["Holm + BH<br/>6/6 rejected"]
    T --> L["Label-flip distance<br/>3 / 7 / 13 / 15"]
    T --> V["Value-error endpoint<br/>tier 1 catches 4/15"]
    G --> AD["Appendix AD<br/>Tables 102-104"]
    M --> AD
    L --> AD
    V --> AD
```

![Claims with a sufficient list under a citation cap: 2-ID 11, 3-ID 16, 4-ID 41, six-ID 41](figures/r6_budget_frontier.svg)

<sub>Figure R6.1 — budget frontier: a four-ID cap already admits a sufficient list for every claim. Source: item 1 below (six-ID value from R5).</sub>

![Sufficient claims: best four-ID list 41, random six-ID draw expected 21.58, observed answers 0](figures/r6_sufficiency_gap.svg)

<sub>Figure R6.2 — even a uniformly random six-ID draw would have been sufficient for about half of the claims; the observed answers reached none. Source: item 1 below.</sub>

![Sensitivity, specificity and PPV of the tier screen for overstatement (tier 1) and value errors (tier 1, tiers 1–2)](figures/r6_operating_points.svg)

<sub>Figure R6.3 — the tier-1 screen is an overstatement detector; on definition-free value errors it is weak. Source: item 4 below; the tiers 1–2 specificity (32/62 = 51.6%) is derived from TN 32 / FP 30.</sub>

![Minimum label flips to change a conclusion: 3, 7, 13, 15](figures/r6_flip_distance.svg)

<sub>Figure R6.4 — distances in verified-label space, not probabilities that such changes occur. Source: item 3 below.</sub>

---

**Baseline:** `acd266b8770135722c241801917c7a2c53a77334` (100 pages,
780,981 bytes, SHA-256
`03609cf254c46015873082c98580484ce2c38cdd361e3c4e853fea795db68a41`, R5
coverage feasibility + triage baselines + SQLite transfer + 108/108 cited).
**Resulting artifact:** `paper/main.pdf` — **101 pages**, 792,291 bytes,
SHA-256 `4734f808533db3eac236b23b4dfec0ae293fa787ad7c584e118d25e77cc95fec`,
creationDate `D:20270102092320-00'00'` (UTC), built with Tectonic 0.15.0
(`SOURCE_DATE_EPOCH` = parent `acd266b` commit time). Conclusion ends p. 8
(line 660), Limitations starts p. 9 (line 662), Ethics p. 12, References p. 13,
Appendix A p. 19, Appendix AA p. 92, Appendix AB p. 95, Appendix AC p. 98,
Appendix AD p. 100; Tables 1–104 + V.1–V.2 (Tables 102–104 on p. 101);
Figure 4 p. 98.

**No new label, model call or observation was made.** Every new number is a
deterministic recomputation or an exact combinatorial expectation from
committed files: the 77 verified full-context claims, the 41 cross-claim rows
of `cited-subset-feasibility.json`, the committed answer citation lists and
the frozen tier rule.

## What was added

| # | Change | Location | Evidence / verification |
|---|---|---|---|
| 1 | **Citation-budget frontier and allocation accounting** (`code/evaluation/cited_subset_audit.py` → `results/model-audit-summary/cited-subset-audit.json`, `budget_frontier`). A sufficient set needs one cited run of the chosen configuration and one of each compared rival (minimum size $m=2,3,4$ for 11/5/25 claims). A four-ID cap already admits a sufficient list for **41/41** (three-ID 16/41, 39.0%; two-ID 11/41, 26.8%), so the six-ID cap was not binding. Relative to the existing list each claim needs 1/2/3 swaps (11/7/23; **94 swaps**, mean 2.29): **39.2% of the 240 cited-ID slots** (39.2–40.2% over the 234–240 slot total) against **4 observed rival-run citations (1.7%)** (two Gemini-3.1-Pro claims citing two `s50000_aone` runs, still missing two of three rivals), a 23.5-fold shortfall. Weaker coverage definitions do not help (any rival 2/41; at least half 0/41). A uniformly random six-ID draw from the same 40-run prompt would have been sufficient with probability 0.701/0.566/0.442 for $m=2/3/4$, an expected **21.58/41 claims (52.6%)** (exact inclusion–exclusion), against the observed 0/41. Coverage-budget statement: given a prompt with a run of every compared configuration, a sufficient list exists iff $k\ge m$ and spends at least $m-1$ of its $k$ slots on rivals (share $\ge(m-1)/k$); one-sided citation has sufficient share zero. | code + JSON; §5.2 sentence; Appendix AD; Table 102 | Deterministic recomputation from committed classes, records and citation lists only. Sufficiency is the structural coverage definition; it does not show that citing rivals would have prevented the errors. |
| 2 | **Exact permutation inference and multiplicity** (`exact_permutation_inference`). Under a uniform placement of the 32 misstated labels over the 77 claims with tier sizes (21, 20, 36) fixed, the tier counts are multivariate hypergeometric (**417 states**): $P(X_1{=}21)=3.23\times10^{-11}$ (exact state $(21,7,4)$: $9.9\times10^{-13}$). The exact two-sided permutation $p$ of the Cochran–Armitage trend (scores 3/2/1; observed 81, null mean 57.77) is **$1.32\times10^{-11}$** against the asymptotic $1.45\times10^{-10}$ ($z=6.41$); the exact permutation $p$ of the catch–workload area (0.7332, null mean 0.5065) is **$1.49\times10^{-11}$**. Holm–Bonferroni and Benjamini–Hochberg over the **six distinct tier-family tests** (four Fisher tests of Appendix AB plus the exact trend and area tests) both reject all six; largest raw $p$ is tier-2 vs. tier-3 Fisher (0.0415). | JSON; §5.2 sentence; Appendix AD | Exact combinatorial enumeration; null distribution reproduces the random-order baseline 0.5065; 417 states sum to probability 1. |
| 3 | **Tie-breaking bounds and label-flip robustness** (`tiebreak_bounds`, `label_flip_perturbation`). For each one-feature ordering of Appendix AC, caught@21 and the normalized area are bounded over **every** tie-breaking inside an equal-score group: the tier ordering is 21/32 under every tie-breaking (it fills tier 1 exactly), its binary member (predicate and qualifier) is the only other ordering that does so; qualifier-only 20–21 (expected 20.05); under unfavourable tie-breaking every other one-feature ordering catches at most 9 (word-length best case 12) (Table 103). Across the five possible single-label flip types, Fisher tier-1 vs. tier-2 $p$ stays $\le5.06\times10^{-5}$, area stays in 0.7182–0.7491 (above the next-best 0.6983) and exact trend $p\le1.77\times10^{-10}$. Minimum flips to a boundary: **3** (relabelling three correct tier-3 claims misstated, counts 21/7/7, area 0.6909 below 0.6983), **7** (tier-1 21→14 misstated, Fisher $p=0.063>0.05$), **13** (all 13 correct tier-2 claims relabelled misstated, rates 21/21 vs. 20/20), **15** (exact trend $p>0.05$). | JSON; §5.2 sentence; Appendix AD; Table 103 | Deterministic enumeration of all count states and of all tie-breakings; no new label. |
| 4 | **Definition-free (value-error) operating point** (`dual_endpoint_operating_points`). Three endpoints on the 77 verified full-context claims: any misstatement (32), overstatement only (17; definition-laden), and definition-free value error (15: wrong value, wrong unit, wrong attribution). Overstatement-only tier 1: sensitivity 100%, specificity 93.3%, PPV 81.0%. Value-error tier 1: TP4/FP17/FN11/TN45 → sensitivity **26.7%** (CP 7.8–55.1), specificity **72.6%** (59.8–83.1), PPV **19.0%** (5.5–41.9); tiers 1–2: TP11/FP30/FN4/TN32 → sensitivity **73.3%** (44.9–92.2), PPV **26.8%** (14.2–42.9) on 53.2% of claims flagged (Table 104). The 17 overstatements split exactly by cue: “consistently” 7, “across all” 6, “significantly” 4; the four wrong-valued tier-1 claims are all DeepSeek-V3.2. | JSON; §5.2 sentence; Appendix AD; Table 104 | Exact Clopper–Pearson 95% intervals; deterministic recomputation of the verified labels. Directly answers the R5 review question about a non-definitional operating point. |
| 5 | **Body integration within the 8-page limit.** §5.2 gains one compact sentence carrying the budget/random-draw numbers, the exact permutation $p$ values and the value-error catch rates (Appendix AD pointer). Text was freed by tightening unpinned prose in §5.2 (four older wording-only edits) and §6/§5.5 (two redundant rhetorical sentences); **no numeric result or pinned phrase changed**. | `paper/050-results.tex`, `paper/060-discussion.tex` | Conclusion ends p. 8 (line 660); Limitations starts p. 9 (line 662); abstract unchanged at 200 words. |
| 6 | **Guide, slim appendix, tests, reproduction, manifest, docs.** Appendix AD added to `110-appendix.tex`; `110-appendix-slim.tex` regenerated; `appendix_moved/guide.tex` (AD row, Tables 1–104) and `appendix_moved.tex` updated; new `code/tests/test_cited_subset_audit.py` (7 tests); `reproduce_paper.py` adds 6 checks; `test_data_audit.py` 284→285; `test_reliance_3b_local.py` table range 1–104; manifest regenerated (285 files); README/ACL_SUBMISSION/docs index updated. | code, data, paper docs | See verification log. |

## Honest limits of this addition

- **All four blocks are post-hoc deterministic recomputations** on the same 77
  claims (41 cross claims); no new labels, calls, hosts or observations exist.
  The exact inference changes precision, not the evidence base.
- The **definition-free endpoint shows a real limit**: the tier-1 screen is an
  overstatement detector. On value errors alone it catches 4/15 at PPV 19.0%;
  tiers 1–2 catch 11/15 at 26.8% PPV. Exact verification remains necessary.
- The **coverage-budget lemma is structural**: it says a sufficient list
  existed inside the cap and what share of slots sufficiency costs; it does
  not show that a coverage-respecting allocator would reduce misstatements
  (that needs the pre-registered coverage-enforcing prompt experiment).
- The **label-flip distances** are distances in verified-label space; they
  measure the fragility of the inference to annotation changes, not the
  probability that such changes occur.
- The external-asset blockers to Overall 4.5 (pre-registered independent
  host/workload confirmation with hosted roster, paid independent non-author
  blind labels, powered reliance design) are unchanged. No new data, label or
  call was created.

## Verification log

| Check | Result |
|---|---|
| `cd code && python3 -m pytest -q` | **338 passed** |
| `python3 code/evaluation/reproduce_paper.py` | **326 of 326 checks passed** |
| `python3 scripts/audit_semantos_data.py --check` | OK (manifest **285** files, hygiene clean) |
| `python3 paper/make_slim_appendix.py --check` | exit 0 |
| `cd code/evaluation && python3 cited_subset_audit.py` | exit 0; regenerates the committed JSON exactly |
| Tectonic 0.15.0 build (twice, clean) | **101 pages**, 792,291 bytes, SHA-256 `4734f808533db3eac236b23b4dfec0ae293fa787ad7c584e118d25e77cc95fec` (byte-identical rebuild); creationDate `D:20270102092320-00'00'` (UTC) |
| Page boundary | Conclusion ends p. 8 (line 660); Limitations starts p. 9 (line 662); Ethics p. 12; References p. 13; Appendix A p. 19; AA p. 92; AB p. 95; AC p. 98; AD p. 100; Tables 102–104 p. 101 |
| `main.log` | Overfull `\hbox` **0**; undefined reference/citation **0**; LaTeX Warning **0**; PDF `??` **0** |
| Anonymity | `scripts/check_pdf_anonymity.py`: "101 pages, 109 distinct links, creationDate D:20270102092320-00'00', creator 'LaTeX with hyperref'; anonymous: text, metadata and links clean" |
| Abstract | 200 words (unchanged); `arr-submission-form.md` unchanged |
| Bibliography | 108 entries, 108/108 cited (unchanged) |
| Sparse pages | last page p. 101 columns filled to 88% (right column ends y=610 of 775); no float-only sparse page |
