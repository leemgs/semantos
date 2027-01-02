# R7 pass (2027-01-02): optimal citation allocation, in-prompt refutation witnesses, cost-sensitive triage and cross-validated robustness

<!-- at-a-glance -->
> **What this page gives you:** the R7 pass — the minimum citation allocation that makes every cross claim sufficient (137 IDs), proof that every tier-1 universal claim had an uncited counterexample in its own prompt (21/21, cited 0/21), the cost ratios at which each review policy is optimal, and leave-one-out robustness across models, cue families, classes and SQLite readings.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Baseline → result | `718f36d` (101 pp.) → `paper/main.pdf` **103 pages** (byte-identical rebuild) | header |
| Optimal allocation | **137 IDs** (mean 3.34), 96 rival IDs = 70.1% · saves 103 of 240 slots · minimum edits **94**, gap 0 on 41/41 | What was added #1 |
| Knapsack frontier | 41 IDs → 17/41 · 100 → 31/41 · 137 → 41/41 sufficient | #1 |
| Refutation witnesses | **21/21** tier-1 universal claims have an in-prompt counterexample; cited **0/21**; 0/4 rival citations refute | #2 |
| Cost-optimal policy | any misstatement: tier 1 for 1 ≤ r ≤ 20/7 · tiers 1–2 for 20/7 ≤ r ≤ 9 · value error: tier 1 never optimal | #3 |
| Review workload | catch 21/32 with **21** reviews (random 51, word length 39) | #3 |
| Cross-validation | LOMO tier-1 misstated in **10/10** folds · area 0.7044–0.7524 · cue-family 3/3 · class 3/3 | #4 |
| New appendix / tables | Appendix AE · Tables 105–108 | header |
| Tests | ✅ 344 passed · `reproduce_paper.py` **332/332** · manifest 286 files | Verification log |
| LaTeX / anonymity | Overfull 0 · undefined 0 · LaTeX Warning 0 · `??` 0 · anonymity clean | Verification log |
| Model-level fragility | rival citations only from Gemini-3.1-Pro; tier-1 value errors only DeepSeek-V3.2 | Honest limits |
| Still external | ⏳ pre-registered host/workload confirmation · paid non-author blind labels · powered reliance design | Honest limits |

```mermaid
flowchart LR
    P["Same 40-run prompt<br/>10 runs per configuration"] --> A["Allocation optimizer<br/>137 IDs, 94 edits"]
    P --> W["Refutation witnesses<br/>21/21 present, 0/21 cited"]
    A --> Z["Zero-extra-cost lemma<br/>witness cover stays 137"]
    W --> Z
    K["77 verified claims"] --> C["Cost-sensitive triage<br/>break-even ratios"]
    K --> R["Cross-validated robustness<br/>LOMO, cue family, class, SQLite"]
    Z --> AE["Appendix AE<br/>Tables 105-108"]
    C --> AE
    R --> AE
```

![Citation slots: 240 observed, 137 minimum sufficient, 96 rival IDs within it, 94 minimum edits](figures/r7_allocation.svg)

<sub>Figure R7.1 — a sufficient allocation is smaller than the observed one; the answers spent their slots on the chosen configuration. Source: item 1 below.</sub>

![Knapsack frontier: 17, 31 and 41 sufficient claims at 41, 100 and 137 IDs](figures/r7_knapsack.svg)

<sub>Figure R7.2 — exact 0-1 knapsack frontier of total citation budget vs sufficient claims. Source: item 1 below.</sub>

![Refutation witnesses: 21/21 refutable, 0/21 cite the witness, 0 of 299 records carry a primary witness ID, 0/4 rival citations refute](figures/r7_witness_kpis.svg)

<sub>Figure R7.3 — the counterexample was in the prompt every time and never cited. Source: item 2 below.</sub>

![Cost-optimal policy regions over r for three endpoints](figures/r7_cost_regions.svg)

<sub>Figure R7.4 — read across: as a missed misstatement becomes more costly relative to a review (r grows), the optimal policy widens. Grey = region the record does not state. Source: item 3 below.</sub>

![Reviews needed: catch 21 of 32 with 21 (tier), 39 (word length), 51 (random); catch 28 of 32 with 41, 50, 68](figures/r7_review_budget.svg)

<sub>Figure R7.5 — review workload for the same catch target. Source: item 3 (Workload) below.</sub>

![Catch–workload area ranges: leave-one-model-out 0.7044–0.7524, cue family 0.7337–0.7365, class 0.6311–0.7290; full data 0.7332](figures/r7_area_robustness.svg)

<sub>Figure R7.6 — cross-validated area ranges against the full-data value (dashed line, from R5). Source: item 4 below.</sub>

---

**Baseline:** `718f36dd577c24a3cacf4935a9d71fa174d6d29d` (R6 was 101 pages, 792,291 bytes, SHA-256
`4734f808533db3eac236b23b4dfec0ae293fa787ad7c584e118d25e77cc95fec`).
**Resulting artifact:** `paper/main.pdf` — **103 pages**, **807,197 bytes**,
SHA-256
`34b99fa12254a331c8f2e25227571c8deeb0c0a9162df8c1c30ce031d3078113`,
creationDate `D:20270102112646-00'00'` (UTC), built with Tectonic 0.15.0
(`SOURCE_DATE_EPOCH` = parent `718f36d` commit time 1798889206). Conclusion
ends p. 8 (line 663), Limitations starts p. 9 (line 664), Ethics p. 12,
References p. 13, Appendix A p. 19, Appendix AA p. 92, Appendix AB p. 95,
Appendix AC p. 98, Appendix AD p. 100, Appendix AE p. 101; Tables 1–108 +
V.1–V.2 (Tables 105–108 on pp. 102–103); Figure 4 p. 98.

**No new label, model call or observation was made.** Every new number is a
deterministic recomputation, an exact combinatorial value or an exact
enumeration from committed files: the 77 verified claims, the 41 cross-claim
rows, the committed cited lists and the identical 40-run prompt evidence.

## What was added

| # | Change | Location | Evidence / verification |
|---|---|---|---|
| 1 | **Optimal citation allocation and minimum-edit theorem** (`code/evaluation/cited_subset_r7.py` → `results/model-audit-summary/cited-subset-r7.json`, `allocation_optimizer`). Minimum-cardinality sufficient allocation = **137 IDs** (mean 3.34; size 2/3/4 for 11/5/25 claims), 96 rival IDs = **70.1%** of its slots, saving **103 of the 240** observed slots (42.9%). Minimum-edit theorem: with cap $K\ge m$, chosen configuration cited and a prompt run per compared configuration, minimum single-slot edits = $u=(m-1)-c$ missing rival configurations; lower bound = greedy = **94**, optimality gap 0 on 41/41. Exact 0-1 knapsack frontier: 41 IDs → 17/41 sufficient (14/28 misstated), 100 → 31/41 (28/28), 137 → 41/41. Selectors: recency (first six retrieval IDs) already covers all four configurations (41/41 sufficient, 0 witness); random six-ID draw expected 21.58 sufficient, 14.85 missing configurations, 6.13 witness; observed 0/41 at 94 edits; optimal witness-aware 137 IDs, 41/41, 21/21. | code + JSON; §5.2 clause; Appendix AE; Table 105 | Deterministic recomputation from committed classes, cited lists and prompt runs only. |
| 2 | **In-prompt refutation witnesses** (`refutation_witnesses`). Every full prompt carries the same 40 retrieval runs (10 per configuration, blocks 0–9; verified identical across all full records). All **21/21 tier-1 universal claims** have at least one run in the prompt that contradicts the claim: 19 assert the chosen configuration lowest, yet it is lowest in only 8/10 paired blocks (counterexample blocks **6** and **8**: 109.519 vs 97.457 us; 87.387 vs 85.033 us); one asserts both `s1000000` configurations above 800 us but `retrieval-3-8-s1000000_aall` is 748.404 us; one puts the stated maximum 183.217 below every rival run while six `s50000_aone` runs are below it. Strongest single witness: `retrieval-3-8-s50000_aone` (20 claims) or `retrieval-3-8-s1000000_aall` (1). Observed capture **0/21**; none of the three primary witness IDs occurs in all **299** committed records; the four observed rival citations (two Gemini-3.1-Pro claims) are blocks **4** and **7** where the chosen configuration still wins (93.049 vs 170.306; 82.488 vs 89.789) → **0/4 refute**. Zero-extra-cost lemma: all 21 witness runs belong to a compared rival configuration, so the minimum witness-covering allocation stays **137 IDs**, covering 21/21. | code + JSON; §5.2 clause; Appendix AE; Table 106 | Deterministic from committed prompt runs and cited lists; no new label. |
| 3 | **Cost-sensitive triage decision theory** (`cost_sensitive_triage`). Cost $r\cdot\mathrm{FN}+\mathrm{flagged}$ with $r=c_{\mathrm{FN}}/c_{\mathrm{R}}$. Exact optimal regions on the 77 verified claims: any misstatement — none for $r\le1$, tier 1 for $1\le r\le20/7$, tiers 1–2 for $20/7\le r\le9$, all for $r\ge9$; overstatement only — tier 1 optimal for $r\ge21/17$ and dominates all; definition-free value-error endpoint — none for $r\le41/11$, tiers 1–2 for $41/11\le r\le9$, all for $r\ge9$, with **tier 1 never cost-optimal**. Auto-pass misstatement risk 11/56 = 19.6% (CP 10.2–32.4) at tier 1 and 4/36 = 11.1% (CP 3.1–26.1) at tiers 1–2 (one-sided upper 90%: 28.1% / 21.0%; 80%: 25.5% / 18.0%); marginal yield of tiers 1–2 over tier 1: 7/20 = 35.0% (CP 15.4–59.2). Workload: tier order catches 21/32 with 21 reviews vs 51 random / 39 word-length; 28/32 with 41 vs 68 / 50; dominates every one-feature ordering for budgets 1–51. | code + JSON; Appendix AE; Table 107 | Exact arithmetic on committed counts; exact Clopper–Pearson intervals. |
| 4 | **Cross-validated robustness** (`robustness_crossval`). Leave-one-model-out (10 folds): every tier-1 claim stays misstated (rate 1.00 in 10/10 folds; fold sizes 15–21 claims), Fisher $p\le8.16\times10^{-4}$, exact trend $p\le1.77\times10^{-8}$, area 0.7044–0.7524, missing rival configurations 65–91, rival citations 0 or 4, value-error tier-1 sensitivity 0.0–0.40. Leave-one-cue-family-out (3 folds: "consistently" 7 overstated claims, "across all" 6, "significantly" 4): tier-1 all misstated in 3/3 folds, Fisher $p\le4.38\times10^{-4}$, trend $p\le9.83\times10^{-8}$, area 0.7337–0.7365. Leave-one-class-out (3 folds): tier-1 all misstated in 3/3 folds, Fisher $=4.4\times10^{-6}$, trend $\le4.4\times10^{-6}$, area 0.6311–0.7290. SQLite leave-one-out (27 readings): sensitivity 91.7–100%, specificity 84.6–92.3%, PPV 84.6–92.3%. Model-level fragility reported: dropping Gemini-3.1-Pro leaves 0 observed rival citations; dropping DeepSeek-V3.2 leaves 0 tier-1 value errors (0/11 caught). | code + JSON; Appendix AE; Table 108 | Exact permutation recomputation per fold; exact LOO over the committed SQLite count cells. |
| 5 | **Body integration within the 8-page limit.** §5.2 R6 sentence extended with one clause: "a minimum sufficient list uses 137 of 240 cited IDs and 0/21 universal claims cite the in-prompt counterexample run (Appendix~\ref{app:budget}; Appendix~\ref{app:r7})"; pressure freed by trimming "the existing list"/"of citations" in the feasibility sentence. Conclusion ends p. 8 (line 663); Limitations starts p. 9 (line 664); abstract unchanged at 200 words. **W4 Xing 2025 fix**: "All score the cited set" → "Xing et al. evaluate explanation attribution via citation masking and recovery" (length-neutral rewrap; no page-boundary change). | `paper/050-results.tex`, `paper/015-background_related.tex` | Page boundary and warning checks below. |
| 6 | **Guide, slim appendix, tests, reproduction, manifest, docs.** Appendix AE added to `110-appendix.tex`; `110-appendix-slim.tex` regenerated; `appendix_moved/guide.tex` (AE row, Tables 1–108) and `appendix_moved.tex` updated; new `code/tests/test_cited_subset_r7.py` (6 tests); `reproduce_paper.py` adds 6 checks; `test_data_audit.py` 285→286; `test_reliance_3b_local.py` table range 1–108; manifest regenerated (286 files); README/ACL_SUBMISSION/docs index updated. | code, data, paper docs | See verification log. |

## Honest limits of this addition

- **All four blocks are post-hoc deterministic recomputations** on the same 77
  claims, 41 cross claims, 40 prompt runs and 27 SQLite readings; no new
  labels, calls, hosts or observations exist. No causal claim is made: the
  witness analysis shows a contradicting run was present and uncited, not
  that citing it would have fixed the answer; the cost model assumes full
  capture on review and empirical rates are estimated on n=77.
- **The recency baseline is sufficient for 41/41 claims** by structural
  coverage (the first six prompt IDs cover all four configurations), which
  is why coverage alone is a weak target; the refutation-witness column is
  the meaningful content-aware measure.
- **The minimum-edit theorem is structural** (one edit adds at most one new
  rival configuration); it does not say a coverage-respecting allocator
  reduces misstatements.
- **Model-level fragility persists**: the only four observed rival citations
  come from two Gemini-3.1-Pro claims, and all four tier-1 value errors are
  DeepSeek-V3.2; the LOMO ranges above state this openly.
- The external-asset blockers to Overall 4.5 (pre-registered independent
  host/workload confirmation with hosted roster, paid independent non-author
  blind labels, powered reliance design) are unchanged.

## Verification log

| Check | Result |
|---|---|
| `cd code && python3 -m pytest -q` | **344 passed** |
| `python3 code/evaluation/reproduce_paper.py` | **332 of 332 checks passed** |
| `python3 scripts/audit_semantos_data.py --check` | OK (manifest **286** files, hygiene clean) |
| `python3 paper/make_slim_appendix.py --check` | exit 0 |
| `cd code/evaluation && python3 cited_subset_r7.py` | exit 0; regenerates the committed JSON exactly |
| Tectonic 0.15.0 build (twice, clean) | **103 pages**, 807,197 bytes, SHA-256 `34b99fa12254a331c8f2e25227571c8deeb0c0a9162df8c1c30ce031d3078113` (byte-identical rebuild); creationDate `D:20270102112646-00'00'` (UTC) |
| Page boundary | Conclusion ends p. 8 (line 663); Limitations starts p. 9 (line 664); Ethics p. 12; References p. 13; Appendix A p. 19; AA p. 92; AB p. 95; AC p. 98; AD p. 100; AE p. 101; Tables 105–108 pp. 102–103 |
| `main.log` | Overfull `\hbox` **0**; undefined reference/citation **0**; LaTeX Warning **0**; PDF `??` **0** |
| Anonymity | `scripts/check_pdf_anonymity.py`: "103 pages, 109 distinct links, creationDate D:20270102112646-00'00', creator 'LaTeX with hyperref'; anonymous: text, metadata and links clean" |
| Abstract | 200 words (unchanged) |
| Bibliography | 108 entries, 108/108 cited (unchanged) |
| Table numbering | continuous 1–108 + V.1–V.2; Tables 105–108 in Appendix AE |
| Last page | p. 103 left column filled to y=775.5 / 841.9, right column ends y=459.9; no float-only sparse page |
