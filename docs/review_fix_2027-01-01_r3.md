# Semantos #410 — ACL 2027 Round-3 readability / main-body self-containment pass (2027-01-01)

<!-- at-a-glance -->
> **What this page gives you:** the Round-3 readability / main-body self-containment pass (2027-01-01) — five changes that move already-verified numbers into the abstract and §5.2/§5.6, the $0 analyses that were inspected but not promoted, and the verification record.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Base | `69e7a7b` (97-page PDF) | header |
| Changes | **5** (abstract · §5.2 triage · §5.6 multiplicity · prose tightening · metadata sync) | §1 |
| New numbers | none — all committed in Round 2 | header |
| Extra analyses inspected, not promoted | 3 (hosted-only triage, per-model confusion, keyword baseline) | §2 |
| Tests | ✅ 312 passed | §3 |
| `reproduce_paper.py` | ✅ 311 / 311 | §3 |
| Rebuilt PDF | **97 pages** · Conclusion p.8 · Limitations p.9 | §3 |
| `aclpubcheck` | ✅ All Clear | §3 |
| Review status | Soundness 3.5 · Excitement 3.5 · Overall 3.5 — unchanged | §4 |

**Re-cuts inspected in §2 but not promoted** (post-hoc, no new information; the keyword baseline is worse than the citation-subset class split):

```mermaid
xychart-beta
    title "Inspected re-cuts: sensitivity and specificity (%)"
    x-axis [ "keyword baseline sens.", "keyword baseline spec.", "hosted-only triage sens.", "hosted-only triage spec." ]
    y-axis "Percent" 0 --> 100
    bar [71.9, 55.6, 92.0, 70.5]
```

```mermaid
flowchart LR
    V["Verified in Round 2<br/>cited-subset-triage.json"] --> A["Abstract<br/>1.46 vs 2.41 flags per catch"]
    V --> S2["Section 5.2<br/>baselines + 21-statement check"]
    V --> S6["Section 5.6<br/>p values descriptive, unadjusted"]
    A --> P["Prose tightened<br/>8-page body kept"]
    S2 --> P
    S6 --> P
```

---

**Paper:** ACL 2027 / ARR #410, *Cited but Not Correct: Selective Grounding and
Selector-Relative Value in Evidence-Grounded LLM Advice on a Single-Host Kernel
Task* (internal project name *Semantos*; testbed anonymized as `GroundKern`).
**Repository:** `leemgs/semantos`, branch `main`.
**Base commit:** `69e7a7b` (2027-01-01; 97-page PDF, body p. 1–8).
**Guideline:** `prompt-ACL2027-review-20261224-v2` (ACL 2027 / ARR 2026-10).
**Ethics:** no new label, model call or observation. Every number added to the
main body was already committed and verified in Round 2
(`code/evaluation/results/model-audit-summary/cited-subset-triage.json`). No
claim was inflated; the inconclusive results stay inconclusive (W1 regret CI
crossing zero, W2 author-reading κ = 0.22, W3 n = 5 power 0%).

## 1. What changed (before `69e7a7b` → after)

| # | Change | Where |
|---|---|---|
| 1 | Abstract: adds the triage operating win already reported in Appendix O.3 — mismatch flags 53% of claims, captures 87.5% of misstatements at **1.46 flags per catch against 2.41 for checking all** (blind non-author majority 85.2% unchanged). Abstract stays at 200 words; wording tightened ("A citation promises the evidence shown is what matters"; "matched deletion and exact claim checks" kept). | `paper/005-abstract.tex` |
| 2 | §5.2 triage sentence: surfaces the Appendix O.3 operating point in the main body — trivial baselines (**flag-all 100%/0% sensitivity/specificity; random flagging at the same rate ≈17/32 caught**), **burden 1.46 vs 2.41 flags per caught misstatement**, and the **21 unlisted blind-extracted statements** consistency check (**6/6 rule-checked overstatements caught at 40.0% specificity; pooled 98: 89.5%/63.3%**), labelled rule-checked and not human labels. The associational caveat is unchanged. | `paper/050-results.tex` §5.2 |
| 3 | §5.6 Multiplicity: surfaces the Appendix W scope clarification — the sensitivity p values (cited-subset class, label-boundary) are descriptive and unadjusted, outside the 15/39-test families. | `paper/050-results.tex` §5.6 |
| 4 | Prose tightening to keep the 8-page body while adding (1)–(3): "in a setting built to leave nowhere to hide" removed; structural-layer sentence joined; redundant scale parenthetical removed in Discussion ("17–50% per hosted model" is visible per model in Table 3); stale-source sentence and equal-model rates of the 400-character subset left to Appendices C/X; "Natural-text accuracy remains provisional" removed (Limitations and the held-out sentence carry it); "57 of 60" → "57/60"; "both shares exceed chance under a model-cluster bootstrap" → "both exceed chance in a model-cluster bootstrap". | `paper/010-introduction.tex`, `050-results.tex`, `060-discussion.tex` |
| 5 | Metadata sync: `paper/main.pdf` rebuilt (97 pages, 755,534 bytes, SHA-256 `b3460c4694f67166a91512af097a27a92885edc25be57c3707c18083142fed9b`, creationDate `D:20270101113303-00'00'`), `paper/arr-submission-form.md` abstract synced word for word, hashes/line boundaries/abstract word count updated in `paper/README.txt`, `paper/ACL_SUBMISSION.md`, `paper/arr-submission-form.md`. | docs |

No headline number, citation, table, figure or appendix label changed. The
abstract/body/conclusion stay consistent (45/50, 50/50, 252/260, 0/41,
28/41 vs 4/36, 129/139, +3.9% CI −6.0 to +13.8, 2/40).

## 2. $0 deterministic analysis inspection

Checked committed artifacts for further deterministic breakdowns beyond
Round 2's triage summary: hosted-only triage (sensitivity 23/25 = 92.0%,
specificity 31/44 = 70.5%; local 5/7, 1/1), per-model confusion counts, and a
surface quantifier-cue keyword baseline on the 77 claim texts (sensitivity
71.9%, specificity 55.6% — worse than the citation-subset class split). None
was promoted to the paper: they are post-hoc re-cuts without new information,
and the page budget is fully used. The useful, already-committed operating
point (baselines, burden, 21-statement consistency check) is what was moved
into the main body (§5.2).

## 3. Verification

| Check | Result |
|---|---|
| `cd code && python3 -m pytest -q` | **312 passed** |
| `python3 code/evaluation/reproduce_paper.py` | **311 of 311 checks passed** |
| `python3 scripts/audit_semantos_data.py --check` | OK (manifest unchanged, 282 files) |
| `python3 paper/make_slim_appendix.py --check` | exit 0 |
| Tectonic 0.15.0 build (`paper/main.pdf`) | **97 pages**, 755,534 bytes, SHA-256 `b3460c4694f67166a91512af097a27a92885edc25be57c3707c18083142fed9b` |
| Page layout | Conclusion ends p. 8 (line 656); Limitations starts p. 9 (line 657); Ethics p. 12; References p. 13; Appendix AA p. 92 |
| `paper/main.log` | 0 Overfull; 0 undefined references/citations; 0 `??` in PDF |
| `scripts/check_pdf_anonymity.py paper/main.pdf` | "anonymous: text, metadata and links clean" (97 pages, 108 links) |
| `PYTHONPATH=/workspace/aclpubcheck python3 -m aclpubcheck --paper_type long` on a `[final]` Tectonic build | **All Clear!** |

## 4. Review status

Round 3 is a Clarity / main-body self-containment pass: Soundness 3.5,
Excitement 3.5, Overall 3.5 (borderline conference), Confidence 4,
Reproducibility 4 — unchanged. 4.0 remains blocked on new confirmatory
evidence (pre-registered ρ > 0 regime with hosted models, independent human
gate labels, powered reliance design), which is external to the repository and
was not fabricated.
