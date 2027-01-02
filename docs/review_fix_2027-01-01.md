# Semantos #410 — ACL 2027 loop iteration 1 fix pass (2027-01-01)

<!-- at-a-glance -->
> **What this page gives you:** the loop iteration 1 fix pass (2027-01-01) — the new cited-subset support analysis, wording and typo fixes, the page-budget compressions, and the verification summary.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Base → result | `3470cca` → `paper/main.pdf` **95 pages** | header |
| Changes made | **7** | §1 |
| Tests | ✅ 301 passed (296 + 5 new) | §0 |
| `reproduce_paper.py` | 289 of 306 pass (same 17 pre-existing fails) | §0 |
| Data manifest | 280 files (one new JSON) | §0 |
| Anonymity check | ✅ text, metadata and links clean | §0 |
| Still external | 4 items (re-labeling, confirmatory replication, claim-support precision, theory) | §2 |

**How the 77 full-context claims split, and how many cross-configuration claims have a sufficient cited set** (§1 item 2):

```mermaid
pie showData
    title 77 full-context claims by class
    "cross-configuration" : 41
    "own-configuration" : 24
    "training-table" : 12
```

| Measure | Value |
|---|---|
| Answers citing any rival run | 4 / 50 |
| Cross-configuration claims with a cited set covering every compared configuration | **0 / 41** |
| Training-table claims whose answer cites the table item | 11 / 12 |

```mermaid
flowchart LR
    R["Independent review<br/>of 3470cca"] --> C["7 changes<br/>typos, W3 analysis, W1 wording,<br/>App. AA title, page budget, docs"]
    C --> B["Tectonic rebuild<br/>95 pages"]
    B --> V{"Conclusion ends p.8?"}
    V -- yes --> OK["Verified: pytest 301,<br/>anonymity clean"]
```

---

**Paper:** ACL 2027 / ARR #410, *Cited but Not Correct: Auditing Decisions, Citations and Claims in Evidence-Grounded LLM Advice on a Single-Host Kernel Task* (internal project name *Semantos*; testbed anonymized as `GroundKern` in the PDF).
**Repository:** `leemgs/semantos`, branch `main`.
**Base commit:** `3470ccaa6915ee17d98c5a71f1c37c5343ed48fc` (2027-01-01 00:30 +0900, 95-page rebuild).
**Review acted on:** `reviews/loop-20270101/semantos_iter1.md` (independent ACL 2027 review of `3470cca`, same guideline prompt as 2026-12-31).
**Resulting PDF:** `paper/main.pdf` — **95 pages**, 739,980 bytes, SHA-256 `8a10e1034f6f62a5c6d303bcf638c097094556c4c551fe3382ebccd0dd0f128a` (Tectonic 0.15.0; creationDate `D:20261231172253-00'00'`, UTC).
**Page layout:** Conclusion ends **p. 8** (line 660), Limitations starts **p. 9** (line 661); Ethical considerations p. 12; References from p. 13; Appendix A p. 18; new Appendix O.3 p. 50; Appendix AA p. 88. Main body strictly ≤ 8 pages.
**Strict ethics:** no number, label, citation or outcome was invented. The new cited-subset analysis is recomputed from the committed 77-claim audit file and the ten models' committed `records.json` `cited_ids`; no new model call, no new human/AI label. Every other change is a wording or layout correction that restates existing verified results.

## 0. Verification summary

| Check | Result |
|---|---|
| `python3 -m pytest tests -q` (in `code/`) | **301 passed** (296 at base `3470cca` + 5 tests in new `test_cited_subset_support.py`; 0 failed) |
| `scripts/check_pdf_anonymity.py paper/main.pdf` | **anonymous: text, metadata and links clean** — 95 pages, 93 links, creationDate UTC `D:20261231172253-00'00'`, creator `LaTeX with hyperref` |
| `main.log` | 0 `!` errors, 0 Overfull, 0 undefined refs/citations, 0 `??` in the PDF |
| `scripts/audit_semantos_data.py --check` | **OK** (manifest regenerated: 280 data files, one new `cited-subset-support.json`) |
| `code/evaluation/reproduce_paper.py` | 289 of 306 checks pass — the same 17 pre-existing stale string fails as at base `3470cca` (no new failure) |
| `paper/make_slim_appendix.py --check` | exit 0 |
| Page boundary | Conclusion ends p. 8 (line 660); Limitations starts p. 9 (line 661) |

## 1. Changes made after loop iteration 1

| # | Review item | What changed / evidence |
|---|---|---|
| 1 | **Typo: duplicated "Appendix X: Appendix X"** (loop-1 §2, §4.5, W6; `paper/050-results.tex` line 48) | Removed the literal `: Appendix~X` after `\ref{app:disagreement}`. PDF now reads "Appendix X" once. |
| 2 | **W3/Q1: citation–claim support not measured** (loop-1 W3, §4.5) | New deterministic analysis `code/evaluation/cited_subset_support.py` → `code/evaluation/results/model-audit-summary/cited-subset-support.json`. Reads the 77 full-context claims (`claim-audit.json`) and the ten models' five full-variant answers (`records.json`, `answer.cited_ids`, `answer.config`); no new label. Deterministic text rules split the 77 claims into **12 training-table**, **24 own-configuration**, **41 cross-configuration**. All 50 answers cite ≥1 chosen-configuration run; only **4/50 answers** (Gemini-3.1-Pro, 4 of its 5 seeds) cite any rival run, always two `s50000_aone` runs and never an `s1000000` run. Therefore **0/41** cross-configuration claims has a cited retrieval set covering every compared configuration (39 in the nine explanations citing no rival run; the 2 Gemini-3.1-Pro claims cite 1 of 3 rivals in 4/5 seeds). Of the 12 training-table claims, 11 lie in explanations whose answers cite the training-table item; 1 (Nemotron-3-Ultra-550B, a correct claim) cites only chosen-configuration runs and no table item. Reported in **§5.2 (body sentence, p. 4)** and **Appendix O.3** (new subsection, p. 50); new `code/tests/test_cited_subset_support.py` pins the counts. |
| 3 | **W1/Q3: selection-adjusted interval wording** (loop-1 W1, Q2) | §5.5 now states that no selection-adjusted interval across the 24 candidates is reported and that **the 30 confirmatory blocks are fresh (Appendix Z), not the selection blocks** — matching Appendix Z ("Thirty fresh W100 held-out blocks … no block used before") and the recorded `probe_lock.json` / `phase2.json` timeline. |
| 4 | **Appendix AA navigation** (loop-1 §2 minor) | The unnumbered cross-domain section title now reads "Cross-Domain Generalization Probe of the Deterministic Gate (Appendix AA)" so the body's "Appendix AA" reference is findable in the PDF heading. |
| 5 | **Typo: missing space after period** `).A three-domain probe` in §5.6 (found in loop-1 source check) | Fixed to `). A three-domain probe`. |
| 6 | **Body page budget after additions** (Conclusion must stay on p. 8) | Three redundant restatements were compressed to absorb the new §5.2 sentence and §5.5 clause: §5.6 deployment parenthetical (the full 125-item breakdown remains in Appendix U.3), and two Discussion restatements whose numbers remain in §5.6 and the abstract (§6 "Out of sample…" and a duplicated "format shifts change departures" clause). Three test assertions that pinned the removed Discussion wording were updated to check the compressed wording plus the surviving Appendix/Results numbers; manifest count 279 → 280 in `test_data_audit.py`. |
| 7 | **Docs** | `paper/README.txt`, `paper/ACL_SUBMISSION.md`, `paper/arr-submission-form.md`: page count unchanged (95), new size/SHA-256/creationDate and loop-1 note. |

## 2. What remains external / author-only (unchanged from loop 1)

- Independent non-author or paid re-labeling of unseen-38, Task B, natural-text explanations and repaired pairs (W2).
- A pre-registered confirmatory replication on independent hosts/workloads including the hosted roster (W1); the hosted 3B reliance run.
- Per-citation claim-support precision (human labels) beyond the cited-subset sufficiency reported here (W3).
- Theory extension beyond definitional observations (W5). Limitations length (W6) is a presentation preference and was left unchanged.
