# Round-4 pass (2027-01-01): within-cross tiering of the triage screen

<!-- at-a-glance -->
> **What this page gives you:** the Round-4 pass (2027-01-01) — a post-hoc within-cross tiering of the triage screen, its graded operating point and sensitivity variants, the new Appendix AB, and the honest limits.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Base → result | `b7ef5f3` (97 pp.) → **98 pages** | header |
| New labels / model calls | ❌ none (deterministic recomputation) | header |
| Changes | **7** | What was added |
| Tier 1 precision | **21/21** misstated (100%, CP 83.9–100) | What was added #1 |
| Tier 1 alone | 21 flags catch 21/32 · **1.00 flag per catch** | What was added #2 |
| New appendix content | Appendix AB · Tables 97–98 · Figure 4 | What was added #5 |
| Tests | ✅ **322 passed** (10 new) | Verification log |
| `reproduce_paper.py` | ✅ 315 / 315 | Verification log |
| Honest limits listed | 6 | Honest limits |

**Misstated share by tier** (verified labels, What was added #1):

```mermaid
xychart-beta
    title "Misstated share by tier (%)"
    x-axis [ "tier 1 (21/21)", "tier 2 (7/20)", "tier 3 (4/36)" ]
    y-axis "Misstated (%)" 0 --> 100
    bar [100, 35.0, 11.1]
```

**Workload vs. catch** (What was added #2): more flags catch more, at a rising cost per catch.

| Flag set | Flags | Misstatements caught (of 32) | Flags per catch |
|---|---:|---:|---:|
| Tier 1 only | 21 | 21 | 1.00 |
| Tier 1 + 2 | 41 | 28 | 1.46 |
| All 77 | 77 | 32 | 2.41 |

```mermaid
flowchart TD
    C["41 cross-configuration claims"] --> R{"comparative predicate AND<br/>universal/regularity/significance qualifier?"}
    R -- yes --> T1["Tier 1<br/>quantified ranking, 21"]
    R -- no --> T2["Tier 2<br/>other cross claims, 20"]
    N["36 non-cross claims"] --> T3["Tier 3, 36"]
```

> [!WARNING]
> The tier rule is exploratory and post-hoc; tier-1 precision is partly definitional, and under the strictest rung tier 1 (4/21) falls below tier 2 (7/20).

---

**Baseline:** `b7ef5f3` (97 pages; Round-3 readability pass).
**Resulting artifact:** `paper/main.pdf` — **98 pages**, 767,946 bytes, SHA-256
`0ba95f9689cf9353b4811c66b7472fde546c145d8db8650abb645a0ec498056b`,
creationDate `D:20270101134320-00'00'` (UTC), built with Tectonic 0.15.0
(`SOURCE_DATE_EPOCH` = parent commit time). Conclusion ends p. 8 (line 653),
Limitations starts p. 9 (line 655), Ethics p. 12, References p. 13,
Appendix A p. 19, Appendix AA p. 92, Appendix AB p. 95; Tables 1–98 + V.1–V.2
continuous; Figure 4 p. 98.

**No new label, model call or observation was made.** Every new number is a
deterministic recomputation from the committed 77 full-context claims
(`cited-subset-support.json`), the three blind annotator sheets, and the 21
rule-checked unlisted statements (`claim-boundary.json`). The rule is
exploratory and post-hoc; this is stated in the paper.

## What was added

| # | Change | Location | Evidence / verification |
|---|---|---|---|
| 1 | **New deterministic analysis `code/evaluation/cited_subset_tiers.py`** → `results/model-audit-summary/cited-subset-tiers.json`. It splits the 41 cross-configuration claims with one text rule into tier 1 (quantified ranking: comparative predicate AND universal/regularity/significance qualifier) and tier 2 (other cross claims), with tier 3 the 36 non-cross claims. | code + JSON | Verified labels: tier 1 21/21 misstated (100%, exact Clopper–Pearson 83.9–100; 17 overstated, 4 wrong), tier 2 7/20 (35.0%, 15.4–59.2), tier 3 4/36 (11.1%, 3.1–26.1); Fisher tier1 vs tier2 p=4.4×10⁻⁶, tier2 vs tier3 p=0.042; Cochran–Armitage z=6.41, p=1.45×10⁻¹⁰. Blind majority tier 1 16/21 (76.2%), tier 2 7/20, tier 3 4/36; strictest rung tier 1 4/21 (19.0%) — reported honestly. Tier-1 claims lie in 8 of 10 models, all misstated. |
| 2 | **Graded operating point and workload–catch curve.** Tier 1 alone: 21 flags (27% of claims) catch 21/32 misstatements (65.6%, CP 46.8–81.4), PPV 100% (83.9–100), specificity 100%, 1.00 flag per catch, no false flags; tier 1+2 = 41 flags, 28/32, 1.46 per catch; all 77 = 2.41 per catch. Normalized catch–workload area 0.73 against 0.50 for random order and 1.00 for checking all. Model-cluster bootstrap (20,000 resamples): tier-1 precision 100% in every resample, sensitivity 43.8–88.9% (leave-one-model-out 57.7–72.7%). | JSON; Table 97; Figure 4 (TikZ) | Recomputed from the committed classes/verdicts only. |
| 3 | **Rule and class-definition sensitivity.** Six tier-rule variants keep tier-1 precision at 91.3–100% (base 21/21; +bare "all"/"across" 23 flags/21 misstated; without "significantly" 20/20; quantifier-only 22/21); comparative predicate alone 30 flags/23 misstated (76.7%), named rival configuration only 34/22 (64.7%); sensitivity 62.5–71.9%. Five class-definition variants are all subsets of the cross claims and stay 0-sufficient (base 41→28, comparative predicate 30→23, rival-value only 11→5, quantified ranking 21→21, named-configuration 34→22; Fisher p≤0.023 vs non-cross 4/36). | JSON; Table 98 | Deterministic recomputation. |
| 4 | **Consistency check on the 21 unlisted statements** (rule verdicts, not human labels): the tier rule flags 9, containing all 6 overstated statements plus 3 supported quantified statements (66.7%); the other 12 are supported. Pooled 77+21: tier 1 27/30 (90.0%, 73.5–97.9) vs tier 2 7/32 (21.9%) vs tier 3 4/36 (11.1%). | JSON; Appendix AB | `claim-boundary.json` extra_catalog. |
| 5 | **Appendix AB** ("Within-Cross Tiering of the Triage Screen"), appended after Appendix AA so existing table/figure numbers do not shift: Table 97 (tiers + operating points), Table 98 (rule/class variants), Figure 4 (workload–catch curve). Guide range updated to Tables 1–98 + V.1–V.2; slim appendix regenerated. | `paper/110-appendix.tex`, `paper/110-appendix-slim.tex`, `paper/appendix_moved/guide.tex`, `appendix_moved/appendix_moved.tex` | Tectonic build: 98 pages, 0 overfull, 0 undefined, 0 `??`. |
| 6 | **Abstract and §5.2 updated within the 8-page body.** Abstract (200 words exactly): "quantified rankings are 21/21 misstated versus 7/20 other comparisons and 4/36 own/table claims (1.00 flag per catch; blind non-author majority: 85.2%)". §5.2: "Within the 41, a post-hoc text rule isolates 21 quantified rankings, all misstated (17 overstated, 4 wrong; exact 95% CI 84–100), against 7/20 other comparisons and 4/36 non-cross; they alone catch 21/32 at 1.00 flag per catch with no false flags (Table 97; Appendix AB)." Body prose tightened to hold Conclusion on p. 8; the associational caveat and "does not show that citing rival runs would have prevented the errors" wording retained. | `paper/005-abstract.tex`, `paper/050-results.tex` | Build boundary checked. |
| 7 | **Tests and reproduction.** New `code/tests/test_cited_subset_tiers.py` (10 tests); reproduce_paper.py adds 4 checks (JSON regeneration, tiering numbers, variants/extra-21, body/appendix/abstract text). Data manifest regenerated (283 files). | code | `pytest` 322 passed; `reproduce_paper.py` 315/315; `audit_semantos_data.py --check` OK; `make_slim_appendix.py --check` exit 0. |

## Honest limits of this addition

- The tier rule is **exploratory and post-hoc**, chosen after the class split
  existed, and not pre-registered.
- Overstatement is defined as a quantifier outrunning the evidence, so tier-1
  precision is partly definitional. Its non-definitional content is the four
  wrong-valued quantified claims in tier 1 and the 13 correct claims in tier 2.
- Under the strictest rung (overstatements excluded) tier 1 falls to 4/21
  below tier 2's 7/20; this is stated in Appendix AB.
- The tiering is associational: tier-1 claims both quantify over all rivals
  and lack rival citations; it does not separate harder claim type from
  unsupported-by-citations, and does not show that citing rivals would have
  prevented the errors.
- The 21-statement set carries rule verdicts, not human labels; it is a
  consistency check, not a second validation.
- The external-asset blockers to Overall 4.0 remain unchanged: a pre-registered
  ρ>0 confirmation regime with hosted models, independent paid non-author human
  labels, and a powered reliance design.

## Verification log

| Check | Result |
|---|---|
| `cd code && python3 -m pytest -q` | **322 passed** |
| `python3 code/evaluation/reproduce_paper.py` | **315 of 315 checks passed** |
| `python3 scripts/audit_semantos_data.py --check` | OK (manifest 283 files, hygiene clean) |
| `python3 paper/make_slim_appendix.py --check` | exit 0 |
| Tectonic 0.15.0 build | **98 pages**, 767,946 bytes, SHA-256 `0ba95f9689cf9353b4811c66b7472fde546c145d8db8650abb645a0ec498056b`, creationDate `D:20270101134320-00'00'` (UTC) |
| Page boundary | Conclusion p. 8 (line 653) end; Limitations p. 9 (line 655) start; Ethics p. 12; References p. 13; Appendix A p. 19; Appendix AA p. 92; Appendix AB p. 95 |
| `main.log` | Overfull `\hbox` **0**; undefined reference/citation **0**; PDF `??` **0** |
| Anonymity | `scripts/check_pdf_anonymity.py`: "anonymous: text, metadata and links clean" (98 pages, 108 links) |
| `aclpubcheck` | not installed in this sandbox (`pip install aclpubcheck` unavailable); manual log/anonymity/format checks above used instead |
