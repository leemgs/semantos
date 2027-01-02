# R5 pass (2027-01-02): coverage feasibility, triage orderings and a database-domain transfer check

<!-- at-a-glance -->
> **What this page gives you:** the R5 pass — whether the 41 mismatched cross-configuration claims *could* have cited a sufficient set within the six-ID cap (yes, 41/41), whether the tier ordering beats simple text orderings (yes, area 0.7332 vs ≤ 0.6918), and how the frozen tier-1 rule transfers to 27 SQLite explanations (12/13 caught, 12/14 clean passed).

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Baseline → result | `9430aed` (98 pp.) → `paper/main.pdf` **100 pages** | header |
| Coverage feasibility | sufficient set of 2 / 3 / 4 IDs for 11 / 5 / 25 claims — **41/41** within the six-ID cap; padding the existing list: **0/41** (see item 1) | What was added #1 |
| Triage orderings | tier ordering area **0.7332**, 21/32 caught at 21 flags; best one-feature ordering 0.6918 (qualifier only); random 0.5065 | #2 |
| SQLite transfer (frozen rule) | sensitivity **92.3%** (12/13) · specificity **85.7%** (12/14) · accuracy 24/27 | #3 |
| Bibliography | 108 entries, **108/108 cited** (Xing 2025 now cited) | #4 |
| New appendix / tables | Appendix AC · Tables 99–101 | header |
| Tests | ✅ 331 passed · `reproduce_paper.py` **320/320** · manifest 284 files | Verification log |
| LaTeX / anonymity | Overfull 0 · undefined 0 · `??` 0 · anonymity clean | Verification log |
| Still external | ⏳ ρ>0 confirmation regime · independent human labels · powered reliance design | Honest limits |

```mermaid
flowchart LR
    C["41 mismatched<br/>cross claims"] --> F["Coverage feasibility<br/>41/41 fit the 6-ID cap"]
    T["77 claims<br/>tier rule"] --> O["Ordering baselines<br/>area 0.7332 vs 0.6918 best"]
    T --> S["SQLite transfer<br/>27 explanations"]
    S --> SR["12/13 caught<br/>12/14 clean passed"]
    F --> AC["Appendix AC<br/>Tables 99-101"]
    O --> AC
    SR --> AC
    AC --> B["Rebuild 100 pp.<br/>331 tests · 320/320"]
```

![Smallest sufficient citation set: 2 IDs for 11 claims, 3 IDs for 5, 4 IDs for 25 — all 41 within the six-ID cap](figures/r5_min_sufficient_set.svg)

<sub>Figure R5.1 — the six-ID cap never forced a mismatch: every claim had a sufficient set of at most four IDs. Source: item 1 below.</sub>

![Catch–workload area: tier ordering 0.7332, qualifier 0.6918, cross class 0.6778, predicate 0.6126, claim words 0.6015, characters 0.5830, random 0.5065, configuration mentions 0.5034, numeric tokens 0.3563](figures/r5_ordering_area.svg)

<sub>Figure R5.2 — the tier ordering is not verbosity or numeric density: every one-feature ordering has a smaller area, and numeric density is worse than random. Source: item 2 below.</sub>

![Misstatements caught at 21 flags: tier 21, qualifier 20.05, cross class 14.34, predicate 12.38, words 9.33, characters 9.00, random 8.73, configuration mentions 9.16, numeric 3.86](figures/r5_caught_at21.svg)

<sub>Figure R5.3 — caught at the same 21-flag budget (exact expectations over tie-breaking). Source: item 2 below.</sub>

![SQLite confusion matrix: 12 caught, 1 missed, 2 false flags, 12 clean passed](figures/r5_sqlite_confusion.svg)

<sub>Figure R5.4 — the frozen tier-1 rule on the 27 SQLite explanation readings (no tuning on SQLite). Source: item 3 below.</sub>

---

**Baseline:** `9430aed` (98 pages, 767,868 bytes, SHA-256
`1878f350a90342b7a16f2f98ffd7ca9a11cbf7bdee3ade2bb667c58825c122fa`, R4
within-cross tiering + 2027-01-02 live reference audit).
**Resulting artifact:** `paper/main.pdf` — **100 pages**, 780,981 bytes,
SHA-256 `03609cf254c46015873082c98580484ce2c38cdd361e3c4e853fea795db68a41`,
creationDate `D:20270102025507-00'00'` (UTC), built with Tectonic 0.15.0
(`SOURCE_DATE_EPOCH` = parent `9430aed` commit time). Conclusion ends p. 8
(line 660), Limitations starts p. 9 (line 662), Ethics p. 12, References p. 13,
Appendix A p. 19, Appendix AA p. 92, Appendix AB p. 95, Appendix AC p. 98;
Tables 1–101 + V.1–V.2 (Tables 99–101 on pp. 99–100); Figure 4 p. 98.

**No new label, model call or observation was made.** Every new number is a
deterministic recomputation or an exact expectation from committed files:
the 77 full-context claims, ten model-audit records, the released source
sentences, and the 27 SQLite explanation readings.

## What was added

| # | Change | Location | Evidence / verification |
|---|---|---|---|
| 1 | **Coverage feasibility of the 41 mismatches** (`code/evaluation/cited_subset_feasibility.py` → `results/model-audit-summary/cited-subset-feasibility.json`). Each claim is joined to its answer records through the released source sentence. The 102 candidate answer records (seed repeats included; one prompt shape) carry 40 retrieval items, exactly ten runs of each configuration. For every claim the compared set (chosen + each rival named by the claim) needs one run per configuration: the smallest sufficient set is 2, 3 or 4 IDs for 11, 5 and 25 claims, within the six-ID cap for **41/41**. Claims compare 1/2/3 rivals (11/5/25) and miss 1/2/3 of them (11/7/23; 94 missing configurations). Answers cite 4–6 IDs; 39/41 cite no rival run, and the two Gemini-3.1-Pro answers citing a rival cite only `s50000_aone`, still missing two compared configurations. Padding the existing citation list (1–3 extra IDs) would exceed the cap in **0/41**; a sufficient list requires replacing some chosen-configuration runs. | code + JSON; §5.2; Appendix AC; Table 99 | Recomputed from committed records only. Structural coverage definition of §5.2; does not show that citing rivals would have prevented the error. |
| 2 | **Triage ordering baselines and complexity by tier.** The tier ordering (area 0.7332; 21/32 caught at 21 flags) is compared with one-feature orderings of the same 77 claims: cross class 0.6778 (14.34/32 at 21 flags), qualifier only 0.6918 (20.05), predicate only 0.6126 (12.38), claim words 0.6015 (9.33), characters 0.5830 (9.00), configuration mentions 0.5034 (9.16), numeric tokens 0.3563 (3.86), random order 0.5065 (8.73). Caught counts are exact expectations over uniform tie-breaking inside equal-score groups. Tier-1 claims average 7.76 words and 1.29 numeric tokens against 5.95/2.50 (tier 2) and 7.19/3.33 (tier 3), so numeric density does not explain the tier-1 error rate. | JSON; §5.2; Appendix AC; Table 100 | Deterministic recomputation; the ordering is post-hoc and partly definitional, and still cannot separate harder claim type from unsupportedness. |
| 3 | **Database-domain transfer check of the frozen tier-1 rule.** The same sentence rule (comparative predicate AND qualifier; no tuning on SQLite) applied to the 27 SQLite explanations in `results/domain-sqlite/explanations-read.csv` flags 14: it catches 12 of 13 misstated readings (sensitivity 92.3%, Wilson 66.7–98.6) and passes 12 of 14 clean readings (specificity 85.7%, 60.1–96.0; PPV 85.7%; accuracy 24/27, 88.9%). On the 21 run-following answers specificity is 6/8 (75.0%); all 6 table-keeping answers pass. The two strict false positives are hedged statements the reader passed; the one strict false negative is a table misreport phrased “across both training and retrieval evidence”. Adding only SQLite qualifier wording (`across multiple`, `among all`, `across both`, `all configs`) catches 13/13 but flags 7/14 clean readings (specificity 50.0%, PPV 65.0%), reported as a sensitivity side by side with the frozen rule. | JSON; §5.2; Appendix AC; Table 101 | Explanation-level author-verified readings (one blind non-author agreed on misstatement in 26/27), not claim-level blind labels; n=27, one second domain; a transfer check, not a second validation. |
| 4 | **Bibliography 108/108 cited.** `Xing2025EvidenceAttribution` (NAACL 2025, live-verified in the 2027-01-02 audit) is now cited in Related Work's attribution paragraph; the previously uncited entry is gone (no bibliography edits). | `paper/015-background_related.tex` | Test and reproduce check that every bib key is cited. |
| 5 | **Guide/slim synchronization.** Appendix guide/table range updated to Tables 1–101 + V.1–V.2 with Appendix AB and AC rows; `110-appendix-slim.tex` regenerated (`make_slim_appendix.py --check` exit 0); `appendix_moved/appendix_moved.tex` range updated. | `paper/appendix_moved/guide.tex`, `paper/110-appendix-slim.tex`, `paper/appendix_moved/appendix_moved.tex` | Slim check passes. |
| 6 | **Tests, reproduction, manifest, docs.** New `code/tests/test_cited_subset_feasibility.py` (9 tests); `reproduce_paper.py` adds 5 checks (JSON regeneration, feasibility, baselines, SQLite, body/appendix text); manifest regenerated (284 files); `test_data_audit.py` counts updated; `test_reliance_3b_local.py` table range updated; README, ACL_SUBMISSION and docs index updated. | code, data, paper docs | See verification log. |

## Honest limits of this addition

- The feasibility analysis is **structural**: sufficiency means one cited run
  per compared configuration (the paper's definition), not that the cited
  evidence would make the claim true. It shows the prompt and six-ID cap did
  not force the mismatch; it does not test whether citing rivals would have
  prevented the error.
- The ordering baselines are **post-hoc text rules** on the same 77 claims;
  tier-1 precision remains partly definitional (overstatement is a quantifier
  outrunning the evidence). They show the tier ordering is not verbosity or
  numeric density, not that the tier rule is a validated diagnostic.
- The SQLite probe uses **explanation-level** readings (author-verified; one
  blind non-author agreed on misstatement in 26/27), maps any reading issue to
  “misstated”, is small (n=27) and covers one database workload; the rule was
  fixed on the kernel claims. It is a transfer check, not a second validation.
- The external-asset blockers to Overall 4.0 remain unchanged: a pre-registered
  ρ>0 confirmation regime with hosted models, independent paid non-author human
  labels, and a powered reliance design. No new data, label or call was created.

## Verification log

| Check | Result |
|---|---|
| `cd code && python3 -m pytest -q` | **331 passed** |
| `python3 code/evaluation/reproduce_paper.py` | **320 of 320 checks passed** |
| `python3 scripts/audit_semantos_data.py --check` | OK (manifest 284 files, hygiene clean) |
| `python3 paper/make_slim_appendix.py --check` | exit 0 |
| Tectonic 0.15.0 build | **100 pages**, 780,981 bytes, SHA-256 `03609cf254c46015873082c98580484ce2c38cdd361e3c4e853fea795db68a41`, creationDate `D:20270102025507-00'00'` (UTC) |
| Page boundary | Conclusion ends p. 8 (line 660); Limitations starts p. 9 (line 662); Ethics p. 12; References p. 13; Appendix A p. 19; AA p. 92; AB p. 95; AC p. 98; Tables 99–101 on pp. 99–100 |
| `main.log` | Overfull `\hbox` **0**; undefined reference/citation **0**; PDF `??` **0** |
| Anonymity | `scripts/check_pdf_anonymity.py`: "anonymous: text, metadata and links clean" (100 pages, 109 links, UTC date) |
| Bibliography | 108 entries, 108/108 cited; Xing2025EvidenceAttribution now cited (live ACL Anthology record: NAACL 2025 Long, pp. 5475–5496) |
