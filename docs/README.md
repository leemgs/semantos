# semantos docs

> **What this folder is:** the dated, author-side records of the ACL 2027 / ARR review loop for this submission — mock-review fix passes, a novelty/positioning pass, and three live reference audits. Read it to see what each round checked, what it changed, how the PDF, test suite and bibliography evolved, and what still needs new data.

## At a glance

| Item | Value | Source |
|---|---|---|
| Records | **14** markdown files (9 review-fix passes · 1 mock-review status · 1 novelty pass · 3 reference audits) (산출) | file list below |
| Period covered | **2026-12-31 → 2027-01-02** | file names |
| Latest PDF | **103 pages** · Conclusion p.8 · Limitations p.9 | [`review_fix_2027-01-02_r7.md`](review_fix_2027-01-02_r7.md) |
| Latest tests | ✅ 344 passed · `reproduce_paper.py` 332 / 332 | [`review_fix_2027-01-02_r7.md`](review_fix_2027-01-02_r7.md) |
| Bibliography | **108** entries, 108/108 live-verified, 0 retracted | [`reference_audit_2027-01-02.md`](reference_audit_2027-01-02.md) |
| Latest review status | Soundness 3.5 · Excitement 3.5 · Overall 3.5 (borderline conference) | [`review_fix_2027-01-01_r3.md`](review_fix_2027-01-01_r3.md) |
| Stated blocker to 4.0 | new confirmatory evidence (ρ>0 regime, independent human gate labels, powered reliance design) | [`review_fix_2027-01-01_r4.md`](review_fix_2027-01-01_r4.md) |

> [!NOTE]
> These are working records for the authors, not part of the submission PDF. Every pass states that no label, model call or observation was invented; new numbers are recomputations from committed files.

## Structure map

```mermaid
flowchart TD
    subgraph D1["2026-12-31"]
        RA1["reference_audit_2026-12-31<br/>89 entries, 2 fixes"] --> MR["mock_review_r3_to_r4<br/>Round 3 to Round 4, 103 pp."]
        MR --> RF0["review_fix_2026-12-31<br/>layout fixes, 95 pp."]
    end
    subgraph D2["2027-01-01"]
        L1["review_fix_2027-01-01<br/>loop iteration 1"] --> L2["review_fix_2027-01-01_loop2<br/>loop iteration 2"]
        L2 --> NV["novelty_strengthening<br/>bib 92 to 108"]
        NV --> FN["review_fix_2027-01-01_final<br/>R31 strict audit"]
        FN --> RA2["reference_audit_2027-01-01<br/>108/108, 0 fixes"]
        FN --> R3["review_fix_2027-01-01_r3<br/>readability"]
        R3 --> R4["review_fix_2027-01-01_r4<br/>within-cross tiering, 98 pp."]
    end
    subgraph D3["2027-01-02"]
        RA3["reference_audit_2027-01-02<br/>claim-to-reference alignment"]
        RA3 --> R5["review_fix_2027-01-02_r5<br/>coverage feasibility, SQLite transfer, 100 pp."]
        R5 --> R6["review_fix_2027-01-02_r6<br/>budget, exact inference, robustness, 101 pp."]
        R6 --> R7["review_fix_2027-01-02_r7<br/>allocation, witnesses, triage, cross-validation, 103 pp."]
    end
    RF0 --> L1
    R4 --> RA3
```

**The loop each pass follows** (as the records describe it):

```mermaid
flowchart LR
    R["Mock review / strict audit"] --> C{"Fixable from<br/>committed files?"}
    C -- yes --> E["Edit .tex / recompute<br/>from committed data"]
    C -- no --> A["Author-only list<br/>nothing fabricated"]
    E --> B["Tectonic rebuild"]
    B --> G{"Conclusion ends p.8,<br/>anonymity clean?"}
    G -- no --> T["Compress prose"] --> B
    G -- yes --> V["pytest + reproduce_paper<br/>+ data manifest check"]
    V --> R
```

## Timeline

```mermaid
timeline
    title Review and audit rounds
    2026-12-31 : Reference audit, 89 entries : Round 3 to Round 4 hardening : Full mock-review fix pass
    2027-01-01 : Loop iteration 1 : Loop iteration 2 : Novelty strengthening : R31 final audit + reference audit 108 : Round 3 readability : Round 4 within-cross tiering
    2027-01-02 : Reference audit + claim alignment : R5 coverage feasibility + SQLite transfer : R6 budget frontier + exact inference + robustness : R7 allocation + refutation witnesses + cost triage + cross-validation
```

**PDF, tests and bibliography per round** (values stated in each record; "—" = not stated or not rebuilt):

| Round | `main.pdf` pages | pytest passed | Bib entries | Record |
|---|---:|---:|---:|---|
| Reference audit 12-31 | 102 | — | 89 | [`reference_audit_2026-12-31.md`](reference_audit_2026-12-31.md) |
| Round 3 → 4 hardening | 103 | 295 | 92 | [`mock_review_r3_to_r4_2026-12-31.md`](mock_review_r3_to_r4_2026-12-31.md) |
| Full fix pass 12-31 | 95 | 301 | 92 | [`review_fix_2026-12-31.md`](review_fix_2026-12-31.md) |
| Loop iteration 1 | 95 | 301 | — | [`review_fix_2027-01-01.md`](review_fix_2027-01-01.md) |
| Loop iteration 2 | — (not rebuilt) | — | — | [`review_fix_2027-01-01_loop2.md`](review_fix_2027-01-01_loop2.md) |
| Novelty pass | 97 | 301 | 108 | [`novelty_strengthening_2027-01-01.md`](novelty_strengthening_2027-01-01.md) |
| R31 final audit | 97 | 312 | 108 | [`review_fix_2027-01-01_final.md`](review_fix_2027-01-01_final.md) |
| Round 3 readability | 97 | 312 | — | [`review_fix_2027-01-01_r3.md`](review_fix_2027-01-01_r3.md) |
| Round 4 tiering | 98 | 322 | — | [`review_fix_2027-01-01_r4.md`](review_fix_2027-01-01_r4.md) |
| Reference audit 01-02 | 98 | 322 | 108 | [`reference_audit_2027-01-02.md`](reference_audit_2027-01-02.md) |
| R5 feasibility + SQLite | 100 | 331 | 108 | [`review_fix_2027-01-02_r5.md`](review_fix_2027-01-02_r5.md) |
| R6 budget + exact inference | 101 | 338 | 108 | [`review_fix_2027-01-02_r6.md`](review_fix_2027-01-02_r6.md) |
| R7 allocation + witnesses + triage | 103 | 344 | 108 | [`review_fix_2027-01-02_r7.md`](review_fix_2027-01-02_r7.md) |

```mermaid
xychart-beta
    title "main.pdf pages per rebuilt round"
    x-axis [ "ref 12-31", "R3 to R4", "fix 12-31", "loop 1", "novelty", "R31", "R3", "R4", "ref 01-02", "R5", "R6", "R7" ]
    y-axis "Pages" 90 --> 105
    bar [102, 103, 95, 95, 97, 97, 97, 98, 98, 100, 101, 103]
```

```mermaid
xychart-beta
    title "pytest passed per round"
    x-axis [ "R3 to R4", "fix 12-31", "loop 1", "novelty", "R31", "R3", "R4", "ref 01-02", "R5", "R6", "R7" ]
    y-axis "Tests passed" 280 --> 345
    bar [295, 301, 301, 301, 312, 312, 322, 322, 331, 338, 344]
```

## Document catalog

| Document | What it holds (1 line) | Date | Read when |
|---|---|---|---|
| [`reference_audit_2026-12-31.md`](reference_audit_2026-12-31.md) | Live check of 89 entries; 2 corrections; addendum 89 → 92 | 2026-12-31 | you check the original bibliography audit |
| [`mock_review_r3_to_r4_2026-12-31.md`](mock_review_r3_to_r4_2026-12-31.md) | Item-by-item Round-3 → Round-4 status (Fixed / Strengthened / Maintained / Author-only) | 2026-12-31 | you need the status of each Round-3 point |
| [`review_fix_2026-12-31.md`](review_fix_2026-12-31.md) | Table numbering + float fixes (103 → 95 pp.), W1–W5 text, new 77-claim Table 64 | 2026-12-31 | you ask why the PDF shrank or how labels shift numbers |
| [`review_fix_2027-01-01.md`](review_fix_2027-01-01.md) | Loop iteration 1: cited-subset support (0/41 sufficient), typos, page budget | 2027-01-01 | you need the cited-subset sufficiency result |
| [`review_fix_2027-01-01_loop2.md`](review_fix_2027-01-01_loop2.md) | Loop iteration 2: cited-subset class × misstatement (28/41 vs 4/36), honest ceiling | 2027-01-01 | you ask whether citation scope links to errors |
| [`novelty_strengthening_2027-01-01.md`](novelty_strengthening_2027-01-01.md) | Six positioning moves, triage screen, 16 related-work additions | 2027-01-01 | you review novelty and related work |
| [`review_fix_2027-01-01_final.md`](review_fix_2027-01-01_final.md) | R31 strict audit: triage baselines, 21-statement set, multiplicity scope | 2027-01-01 | you check the triage operating point |
| [`reference_audit_2027-01-01.md`](reference_audit_2027-01-01.md) | Live re-check of 108 entries, 16 new ones individually | 2027-01-01 | you check the 16 added references |
| [`review_fix_2027-01-01_r3.md`](review_fix_2027-01-01_r3.md) | Readability pass: verified numbers moved into abstract and §5.2/§5.6 | 2027-01-01 | you compare abstract and body wording |
| [`review_fix_2027-01-01_r4.md`](review_fix_2027-01-01_r4.md) | Within-cross tiering (tier 1 21/21), Appendix AB, Tables 97–98, Figure 4 | 2027-01-01 | you need the latest analysis |
| [`reference_audit_2027-01-02.md`](reference_audit_2027-01-02.md) | 108/108 live + claim-to-reference alignment; 1 misattribution fixed | 2027-01-02 | you need the latest bibliography state |
| [`review_fix_2027-01-02_r5.md`](review_fix_2027-01-02_r5.md) | Coverage feasibility of the 41 mismatches, triage ordering baselines, SQLite transfer check; Appendix AC, Tables 99–101 | 2027-01-02 | you need the R5 analysis |
| [`review_fix_2027-01-02_r6.md`](review_fix_2027-01-02_r6.md) | Citation-budget frontier, exact permutation inference + multiplicity, tie-breaking / label-flip robustness, definition-free operating point; Appendix AD, Tables 102–104 | 2027-01-02 | you need the R6 analysis |
| [`review_fix_2027-01-02_r7.md`](review_fix_2027-01-02_r7.md) | Optimal citation allocation + minimum-edit theorem, in-prompt refutation witnesses (0/21 cited), cost-sensitive triage break-evens, leave-one-model/cue-family/class-out robustness; Appendix AE, Tables 105–108 | 2027-01-02 | you need the latest analysis |

## Where to start

1. **Latest state in 2 minutes** → the *At a glance* blocks of [`review_fix_2027-01-02_r7.md`](review_fix_2027-01-02_r7.md) and [`reference_audit_2027-01-02.md`](reference_audit_2027-01-02.md).
2. **Review history** → [`mock_review_r3_to_r4_2026-12-31.md`](mock_review_r3_to_r4_2026-12-31.md) → [`review_fix_2026-12-31.md`](review_fix_2026-12-31.md) → the 2027-01-01 passes in the structure-map order.
3. **Citations** → read the three reference audits in date order; the 2027-01-02 one adds the claim-alignment layer.
4. **What still needs the authors** → the *author-only* / *honest ceiling* sections (for example §4 of the Round 3 → 4 record and §6 of the 2026-12-31 fix pass).
