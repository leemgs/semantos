# Semantos #410 — ACL 2027 final audit pass (2027-01-01, R31)

<!-- at-a-glance -->
> **What this page gives you:** the R31 final audit pass (2027-01-01) — the strict audit of `acca54f`, the two fixable findings, the six changes (triage baselines, second statement set, multiplicity scope, live reference audit), verification and the Round-2 re-review.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Strict audit of `acca54f` | Soundness 3.5 · Excitement 3.5 · Overall 3.5 · Confidence 4 · Reproducibility 4 | §1 |
| Fixable findings acted on | 2 | §1 |
| Changes made | 6 | §2 |
| Tests | ✅ 306 → **312 passed** | §2 item 5, §3 |
| `reproduce_paper.py` | 306 → **311 / 311** | §2 item 5, §3 |
| Reference audit | ✅ 108/108 matched, 0 retracted, 0 corrections | §2 item 6 |
| Rebuilt PDF | **97 pages** · Conclusion p.8 · Limitations p.9 | §3 |
| `aclpubcheck` | ✅ All Clear | §3 |
| Re-review | unchanged — Overall 3.5; 4.0 blocked on new data | §4 |

**Burden: flags per caught misstatement** (§2 item 1; lower is better):

```mermaid
xychart-beta
    title "Flags per caught misstatement"
    x-axis [ "triage screen (41 flags, 28 catches)", "check all 77" ]
    y-axis "Flags per catch" 0 --> 3
    bar [1.46, 2.41]
```

| Baseline on the verified 77 | Result |
|---|---|
| Flag all | TP 32 · FP 45 · sensitivity 100% · specificity 0% |
| Random flagging at 41/77 | expected 17.04 of 32 caught (53.25%) |
| Screen on 21 unlisted statements | sensitivity 100% · specificity 40.0% |
| Pooled 98 statements | sensitivity 89.5% · specificity 63.3% · PPV 60.7% · NPV 90.5% |

```mermaid
flowchart LR
    A["Round 1<br/>strict audit"] --> F["2 findings<br/>no baseline, over-claiming scope"]
    F --> C["6 changes<br/>recomputed from committed files"]
    C --> V["Verify<br/>pytest 312, reproduce 311/311"]
    V --> R2["Round 2 re-review<br/>scores unchanged"]
```

---

**Paper:** ACL 2027 / ARR #410, *Cited but Not Correct: Selective Grounding and
Selector-Relative Value in Evidence-Grounded LLM Advice on a Single-Host Kernel
Task* (internal project name *Semantos*; testbed anonymized as `GroundKern`).
**Repository:** `leemgs/semantos`, branch `main`.
**Base commit:** `acca54f` (2027-01-01 19:32 +0900; 97-page PDF, body p. 1–8).
**Guideline:** `prompt-ACL2027-review-20261224-v2` (ACL 2027 / ARR 2026-10).
**Ethics:** no new label, model call or observation. Every new number is a
recomputation from committed files (`cited_subset_triage.py`). No claim was
inflated; the inconclusive results stay inconclusive.

## 1. Round 1 — strict audit of `acca54f` (before this pass)

Verdict: no desk-reject issue; Soundness 3.5, Excitement 3.5, Overall 3.5
(borderline conference), Confidence 4, Reproducibility 4. Weaknesses kept as
the ceiling: W1 single-host four-label task with ρ = 0 by construction and a
post-hoc second-host regime (not confirmatory); W2 human-validation chain for
the gate rests on an LLM (Claude) check in-sample plus an author blind reading
and two self-identified non-author returns; W3 reliance non-estimable for
5/10 models and 0% power at n = 5; W4 the triage screen is in-sample and
associational (comparative claims are also harder); W5 the propositions are
definitional; W6 body density.

Two small, fixable audit findings were acted on:

1. **Triage operating point had no baseline and no second statement set.**
   Appendix O.3 reported the screen's sensitivity/specificity only on the 77
   audited claims (in-sample) and never said what trivial flagging would do
   or whether the same split holds on statements the audit did not list.
2. **Appendix W scope sentence over-claimed.** It said the audit "recomputes
   every quoted p value", while sensitivity appendices also quote p values
   outside the 39-test family (cited-subset class Fisher test, label-boundary
   Fisher and McNemar tests). A reader could read the family as exhaustive.

## 2. Changes made

| # | Change | Evidence |
|---|---|---|
| 1 | `cited_subset_triage.py` gains deterministic baselines on the verified 77: flag-all (TP 32, FP 45; sensitivity 100%, specificity 0%), random flagging at the screen's own 41/77 rate (expected 17.04 of 32 caught, 53.25%), and burden (41 flags / 28 catches = 1.46 flags per caught misstatement vs 2.41 for checking all 77). | new keys `trivial_baselines_verified` in `code/evaluation/results/model-audit-summary/cited-subset-triage.json` |
| 2 | Same script applies the comparative-vs-own split to the 21 unlisted statements recovered by the blind extraction (`claim-boundary.json`, programmatic verdicts — not human labels): 15 flagged (ranking/significance/regularity/variability), all 6 rule-checked overstatements caught, 9 supported flagged, 6 quantity statements all supported (sensitivity 100%, specificity 40.0%); pooled with the 77 claims: 98 statements, sensitivity 89.5%, specificity 63.3%, PPV 60.7%, NPV 90.5%. Stated as a consistency check on a second statement set, not a validation. | new key `expanded_extra21`; Appendix O.3 (p. 53) |
| 3 | Appendix W (p. 80): one sentence scoping the family — sensitivity appendices also quote p values (cited-subset class Fisher in Appendix O.3; label-boundary Fisher/McNemar in Appendix U.2) that are post-hoc sensitivity analyses reported descriptively and are not adjusted there. | no number changed; 39-test family and its Holm/BH results unchanged |
| 4 | §5.2 wording: the `+57` points gap is labelled the **verified** gap (68.3% − 11.1%) so the model-cluster bootstrap interval is not read as the blind-majority contrast. | `050-results.tex` line 24; no page change |
| 5 | New `code/tests/test_cited_subset_triage.py` (11 assertions incl. committed-JSON reproducibility for `cited_subset_misstatement.evaluate()` and `cited_subset_triage.evaluate()`, the headline operating point, baselines and expanded set); `cited_subset_misstatement.py` exposes `evaluate()`; `reproduce_paper.py` gains 5 checks. | pytest 306 → **312 passed**; reproduce 306 → **311/311** |
| 6 | Live reference audit of all 108 entries (16 added on 2027-01-01 re-verified): 108/108 titles matched to live Crossref/arXiv/ACL Anthology/official pages, 0 retracted, 0 duplicates, 0 corrections. | `docs/reference_audit_2027-01-01.md` |

No body number was changed; no abstract change; no citation added or removed.

## 3. Verification (after the pass)

| Check | Result |
|---|---|
| `cd code && python3 -m pytest -q` | **312 passed** |
| `python3 code/evaluation/reproduce_paper.py` | **311 of 311 checks passed** |
| `python3 scripts/audit_semantos_data.py --check` | OK — manifest regenerated (282 files), hygiene clean |
| `python3 paper/make_slim_appendix.py --check` | exit 0 |
| Tectonic 0.15.0 build (`paper/main.pdf`) | **97 pages**, 755,328 bytes, SHA-256 `718dff73dd715ed20d23424013df29b83b022c1023052690ea903a1b3c5b1a63`, creationDate `D:20270101113112-00'00'` (UTC) |
| Page layout | Conclusion ends p. 8 (line 654); Limitations starts p. 9 (line 655); Ethics p. 12; References p. 13; Appendices A–AA from p. 19 |
| `main.log` | 0 Overfull `\hbox`; 0 undefined references/citations; 0 `??` in the PDF |
| `scripts/check_pdf_anonymity.py paper/main.pdf` | "anonymous: text, metadata and links clean" (97 pages, 108 links) |
| `aclpubcheck --paper_type long` on a `[final]` Tectonic build | **All Clear!** |

## 4. Round 2 — re-review of the rebuilt PDF

No score change was warranted by these additions alone: the fixes tighten the
operating point and the multiplicity scope and pin the new analyses with
tests, but the three evidence-level blockers (W1 confirmatory positive-regret
regime; W2 independent human gate validation; W3 reliance power) are external
to the repository and were not fabricated. Soundness 3.5, Excitement 3.5,
Overall 3.5, Confidence 4, Reproducibility 4 → 4.0 remains blocked on new
data.
