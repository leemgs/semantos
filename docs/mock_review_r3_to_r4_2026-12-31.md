# Semantos #410 — Round-3 mock review → Round-4 hardening pass (2026-12-31)

<!-- at-a-glance -->
> **What this page gives you:** the item-by-item Round-3 → Round-4 status (2026-12-31) — what was fixed, strengthened, maintained or left to the authors for each weakness, desk-reject check and question, the exact files changed, and the verification log.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Rebuilt PDF | **103 pages** · Conclusion p.8 · Limitations p.9 | header, §1 |
| Tests | ✅ 295 passed | header, §5 |
| Abstract | 185 words (≤ 200) | §2 W6, §5 |
| Bibliography | 89 → **92** entries (3 live-verified additions) | §2 Desk g |
| Items tracked in §2 | **20** (W1–W6, Desk a–i, comments, new finding, Q1–Q4, repo hygiene) | §2 |
| Still author-only | 5 actions (dual-submission check, re-labeling, text-evidence study, ρ>0 task, annotator compensation) | §4 |

**Status of the 20 tracked items** (primary status of each row in §2; 산출):

```mermaid
pie showData
    title Round-4 status of 20 tracked items
    "Fixed" : 6
    "Maintained" : 6
    "Strengthened" : 3
    "Author-only" : 3
    "Verified" : 2
```

```mermaid
flowchart LR
    R3["Round-3 mock review<br/>W1-W6, Desk a-i, Q1-Q4"] --> T{"Fixable from<br/>the repository?"}
    T -- "defect" --> F["Fixed"]
    T -- "framing only" --> S["Strengthened<br/>with existing evidence"]
    T -- "already done" --> M["Maintained"]
    T -- "needs new data<br/>or portal" --> A["Author-only<br/>nothing fabricated"]
    F --> B["Rebuild 103 pp.<br/>pytest 295 passed"]
    S --> B
```

> [!IMPORTANT]
> Author-only items are the real blockers: the AAAI-27 dual-submission confirmation, independent non-author re-labeling, a blind human-labeled text-evidence study and a ρ>0 / reliance redesign (§4).

---

**Paper:** ACL 2027 / ARR #410, *Cited but Not Correct: Auditing Decisions, Citations and Claims in Evidence-Grounded LLM Advice on a Single-Host Kernel Task* (internal project name *Semantos*; testbed anonymized as `GroundKern` in the PDF).
**Repository:** `leemgs/semantos`, branch `main`.
**Base commit:** `32033c2addae9c4879d720b800107b40cd852a52` (2026-12-31, reference audit).
**Round-3 mock review (external attachment):** `downloads/r3-mock-review-2026-12-31/1a2c9ed3ae12f470_ANGjdJ9G_Review_v3_ACL2027_Truthprint_Semantos_IJCAI2027_VIGIL.md`, Semantos section (lines 246–395) and `410_Semantos` sheet.
**Resulting PDF:** `paper/main.pdf` — **103 pages**, 735,987 bytes, SHA-256 `f1f92d4ec221b29879c84af2cac87f30ebf98f310c637780d9a43ba2d0303e00` (Tectonic 0.15.0; creationDate `D:20261231024955-00'00'`, UTC).
**Page layout (Tectonic):** Conclusion ends on **p. 8**; Limitations starts on **p. 9**; Ethical considerations p. 12; References from p. 13; Appendix A from p. 18; Appendix AA pp. 74–76. Main body strictly ≤ 8 pages.
**Tests:** `cd code && python3 -m pytest tests -q` → **295 passed** (after installing test-only Python packages `scikit-learn`, `fastapi`, `httpx` into the sandbox; no repo dependency file changed).

## 1. Page-count note (pdfLaTeX vs Tectonic)

The Round-3 review built the pre-edit sources with pdfLaTeX (TeX Live 2023) and reported 101 pages, with the Conclusion ending on p. 8 (and Limitations starting on p. 8); the committed Tectonic build of the same sources was 102 pages with Conclusion p. 8 and Limitations p. 9. This sandbox has no pdflatex/bibtex (Tectonic 0.15.0 only), so the pass verifies the Tectonic build: after the edits the PDF is 103 pages (+1 page from the new Limitations "External validity" paragraph; the body is unchanged in page span). Both the reviewer's pdfLaTeX build and this Tectonic build keep the main body (everything before Limitations) within 8 pages, ending on p. 8.

## 2. Itemized Round-3 → Round-4 status

Status vocabulary: **Fixed** = concrete defect corrected; **Strengthened** = claim/disclosure/framing sharpened using only existing verified evidence; **Maintained** = already addressed in Round 3, unchanged or only cosmetically touched; **Author-only** = cannot be done from the repository without a new human study / new data / author confirmation, and nothing was fabricated.

| # | Round-3 item (status there) | R4 status | What actually changed / evidence |
|---|---|---|---|
| W1 | Task scope very narrow; no blind human-labeled text-evidence result (unresolved; Q1) | **Strengthened** (+ **Author-only** for new data) | New Limitations paragraph **"External validity"**: (i) states the general claims are methodological (valid decision/citation list does not certify a rationale; per-citation support cannot see uncited refuting evidence); (ii) states explicitly **"We have no blind human-labeled text-evidence result"** — Appendix M (text evidence) explanations were read by an AI assistant without author verification, only a small subset falls in the stratified LLM (Claude) check, the rest carry automatic checks only; (iii) lists the concrete conditions a confirmatory textual-evidence study would need (claims checkable against supplied text, frozen prompt/evidence, blind non-author labels on a pre-registered claim sample with author-confirmed non-author status, selector with positive regret, same-kind uncited control present by design, held-out outcomes); (iv) names the existing partial external probes (SQLite domain, text-evidence/format controls, second-host conflict, K-EXAONE arm, additional model families) as probes, not replication. No new number or label was invented. A blind human-labeled textual-evidence task remains author-only. |
| W2 | Decision value fixed by construction (ρ=0) (resolved in R3) | **Maintained** | §5.1 and abstract keep "tautological ceiling by construction"; abstract no longer adds "not an empirical finding" (tightened wording only). |
| W3 | Post-hoc second host; abstract led with +17.0%/+10.2% (resolved in R3) | **Maintained** (+ **Strengthened** abstract focus) | Abstract continues to report the exploratory post-hoc second host only against the equally informed retrieval-mean control (+3.9%, 95% CI −6.0 to +13.8, crossing zero) and never quotes +17.0%/+10.2% (those stay in §5.5/Conclusion with the baseline-change explanation). Abstract no longer mentions the 84-template reliance substitute (now stated in §5.4 only) and now carries the gate's exact provenance. |
| W4 | Reliance inconclusive (5/10 non-estimable, 0% power; unresolved) | **Maintained** (+ **Author-only**) | Paper unchanged on this point and still says inconclusive, not null (0% power, 25–157 pairs needed for 80% power, 84-template substitute fails the pre-registered rule). A redesign guaranteeing a same-kind uncited control and the hosted 3×84×3 run remain unexecuted; no result was fabricated. |
| W5 | Independence of claim labels and gate validation; gate's in-sample 60 is an LLM (Claude) check, out-of-sample is author reading + unverified 2 returns (public disclosure improved in R3, evidence unchanged) | **Strengthened** (provenance clarity) | (a) §5.6 final sentence rewritten: the old "single-source (LLM check in-sample, author out-of-sample)" wording was imprecise; it now reads **"Gate validation therefore rests on an LLM (Claude) check in-sample and, out of sample, on an author's blind reading, one author-confirmed blind non-author annotator (SQLite Task B) and the two self-identified returns—not independent non-author re-labeling and not expert validation"**; (b) abstract now states the gate's provenance explicitly: "57/60 in-sample against an LLM (Claude) check (not human annotation), and 32/38 unseen against an author's blind reading (κ=0.65)", followed by the existing exact sentence on the two supplementary self-identified non-author returns; (c) appendix captions in the rule-ablation ladder and gate-baseline tables now call the SQLite Task B labels "author-confirmed blind non-author labels" instead of "independent non-author labels" (mirrored in `paper/appendix_moved/S7`, `S8`, `S10`); (d) checklist D answers aligned and the stray "confirmed by the user" wording corrected to "confirmed by the authors" (see below). **Author-only:** independent non-author re-labeling of the 60 in-sample items and of the unseen items, and expert validation. |
| W6 | Crowded main text; abstract drifts from the title's single-host scope; mixed denominators | **Partially strengthened** | Abstract (185 words ≤ 200) now states gate provenance and drops the 84-template detail; it still retains the exploratory second-host sentence, labelled post-hoc and bounded to the equally informed control. Body prose trimmed (condensed 400-character-limit sentence and rule-gate description; removed one non-core sentence on the four no-evidence prior claims, whose count remains in the Table 3 note; shortened redundant clauses) to make room for the new citations and provenance sentence while keeping **Conclusion ending p. 8 / Limitations p. 9**. All equal-model values (56.6%/54.4% and 58.7%/56.3%) remain in §5.3. |
| Desk a | Main body ≤ 8 pages; pdfLaTeX vs Tectonic page-count difference | **Verified** | Tectonic: 103 pages, Conclusion ends p. 8, Limitations starts p. 9 (0 bytes before the Limitations heading on p. 9). Round-3 pdfLaTeX build (pre-edit) also ended the Conclusion on p. 8. See §1. |
| Desk b | Anonymity | **Verified** | `scripts/check_pdf_anonymity.py paper/main.pdf`: "anonymous: text, metadata and links clean" — 103 pages, 93 links, creator `LaTeX with hyperref`, producer `xdvipdfmx (0.1)`, creationDate UTC `D:20261231024955-00'00'`; header "Anonymous ACL submission". |
| Desk c | Limitations must contain no new results/numeric findings | **Fixed / verified** | The new "External validity" paragraph is framing only and deliberately contains no digits, no `%`, no κ (regression test `test_limitations_introduces_no_numeric_results` passes). The two Limitations items flagged in R3 as body-absent (third annotator's S06 flag; repair reader evaluation by one author) were already moved to §5.6 in R3 and remain there. |
| Desk e | Responsible NLP checklist alignment ("align human-annotation answers with the repo's new wording") | **Fixed** | `paper/responsible-nlp-checklist.md`: added gate-validation provenance bullet in D (in-sample 60 = LLM (Claude) check; out-of-sample = author blind reading + author-confirmed blind non-author Task B annotator + two self-identified non-author kit returns; no independent non-author re-labeling of in-sample 60); A1 adds the no-blind-human text-evidence result; D3 fixes "confirmed by the user" → "confirmed by the authors"; final format block updated (103 pages, abstract 185 words, Ethics p.12, references p.13, Appendix A p.18). Table 92 provenance caption verified. Root `README.md` example count updated (295 passed) and page count 103. |
| Desk g | Citation audit (89 refs verified in R3; comment: check numerical claim verification work beyond table fact-checking) | **Fixed** | Added three live-verified references in §2 (Related Work, claim-level accuracy paragraph): `Venktesh2024QuanTemp` (QuanTemp, SIGIR 2024, pp. 650–660, DOI 10.1145/3626772.3657874 — Crossref checked), `Aly2024TabVer` (TabVer, TACL 12:1648–1671, 2024, DOI 10.1162/tacl_a_00722 — ACL Anthology `2024.tacl-1.89` checked), `Chungkham2025ThinkRight` (Think Right, Not More, Findings of EMNLP 2025, pp. 24345–24363, `2025.findings-emnlp.1322` checked). Both bib files (`paper/reference-data.bib`, `paper/appendix_moved/reference-data.bib`) stay byte-identical (test-enforced); bibliography count 89 → 92. |
| Desk h | ARR resubmission form / AAAI-27 dual-submission status (`VpqIKVYuDM`) | **Author-only** (no fabrication) | No withdrawal/decision confirmation exists in the repo and none was invented. `paper/arr-submission-form.md` keeps the explicit author check: confirm the AAAI-27 submission is withdrawn or decided before upload. ARR Sustainable Reviewing contributor designation / OpenReview profile also remains an author-side portal action. |
| Desk i | Sustainable Reviewing Policy | **Author-only** | Portal-side; cannot be verified from the repo. |
| Comments | Table 2 A–D/n-e legend (done in R3); hosted-model run dates in a main-text table; misstated/overstated definitions next to Table 3 (done in R3); numerical claim verification refs | **Fixed** | Table 2 caption now states "Runs: local 2026-09-26--27, hosted 2026-09-27." (matches Appendix Table 88); Table 3 note + §5.3 re-define misstated/overstated; the 3 new refs above added. |
| New finding | OpenReview checklist human-annotation answers vs repo wording | **Fixed** | See Desk e. |
| Q1 | Blind human-labeled misstatement rate on a textual-evidence task? | **Author-only** (stated in Limitations) | Answer still no; now said explicitly in Limitations "External validity". No fabricated labels. |
| Q2 | Why lead with +17.0% in the abstract? | **Maintained** | The abstract does not report +17.0%/+10.2% (only the equally informed control comparison +3.9% with its interval); unchanged. |
| Q3 | Anchoring to AI-drafted labels | **Maintained** | §4 sentence (author verification changed no draft label; three blind non-author annotators are the independent check; majority 36/97 co-primary) remains. |
| Q4 | Power with a same-kind uncited control by design | **Maintained** | §5.4/Appendix I power numbers (25–157 pairs for 80% power at the realized effects) remain; no new calculation claimed. |
| Repo hygiene | (not in R3) stale regression expectations | **Fixed** | Five stale test assertions/text comparisons were aligned with the current paper wording (test_r13 Task B sentence, test_r3 robustness phrase list, test_novelty reliance-units/41/97 phrases) and the legacy `appendix_moved` captions S7/S8/S10 synced with the canonical appendix; full pytest 295 passed. |

## 3. Exact files changed (paper/sources)

- `paper/005-abstract.tex` — rewritten (185 words): exact gate provenance; 84-template detail removed from abstract; "not an empirical finding" removed from the ρ=0 clause; all locked honesty phrases kept (`27/77 by blind non-author majority`, `45/50 calls (26/27 distinct answers)`, `1/24 candidates after six failed pre-registered probes`, `7.48%`, exact two-return sentence).
- `paper/015-background_related.tex` — added the three numerical-claim-verification citations.
- `paper/050-results.tex` — Table 2 caption run dates; `(Appendix~\ref{app:boundary})` restored on the 47/118 sentence; §5.6 gate-validation sentence rewritten; condensed 400-char sentence/rule-gate list; repaired sentence trims while keeping equal-model rates; §5.6 "Quoted p values…" note removed (appendix covers it).
- `paper/090-limitations.tex` — new `\paragraph{External validity.}` paragraph (no digits; untested statement per ARR 2.c).
- `paper/010-introduction.tex`, `paper/060-discussion.tex` — small prose trims to keep the Conclusion ending on p. 8 (no numbers removed; "tautological ceiling" retained).
- `paper/reference-data.bib` + `paper/appendix_moved/reference-data.bib` — three new verified entries (identical files).
- `paper/110-appendix.tex` (+ `appendix_moved/S7`, `S8`, `S10`) — Task B captions now "author-confirmed blind non-author"; `110-appendix-slim.tex` regenerated/checked (`make_slim_appendix.py --check` exit 0).
- `code/tests/test_r13_consistency.py`, `test_r3_robustness.py`, `test_novelty_audits.py` — stale expectations updated to the current wording (facts re-checked, no weakened assertions).
- Docs: `paper/ACL_SUBMISSION.md`, `paper/arr-submission-form.md`, `paper/responsible-nlp-checklist.md`, `paper/author-verification.md`, `paper/README.txt`, `README.md`, `docs/reference_audit_2026-12-31.md` (addendum), this file.
- `paper/main.pdf` — rebuilt (103 pp., 735,987 bytes, SHA-256 `f1f92d4ec221b29879c84af2cac87f30ebf98f310c637780d9a43ba2d0303e00`).

## 4. What still requires the authors (cannot be done from the repo, nothing fabricated)

1. **AAAI-27 dual-submission check** — confirm forum `VpqIKVYuDM` is withdrawn or decided before the ARR deadline; also confirm the ARR Sustainable Reviewing contributor designation and the OpenReview profile are in place (portal-side; Desk Reject risk if missing).
2. **Independent non-author re-labeling** of the 60 in-sample gate items and of the 38 unseen items (and an expert validation) to replace the LLM (Claude) check + author blind reading.
3. **A blind human-labeled textual-evidence study** (logs/manuals) with the protocol's transfer conditions (answers Q1/W1).
4. **A pre-designed ρ>0 main task** and a **reliance redesign** where a same-kind uncited control always exists, plus the pre-registered hosted 3×84×3 reliance run (W2/W4).
5. A compensation plan for future annotators (R3 ethical suggestion; current annotators were unpaid volunteers).

## 5. Verification log

- Build: `cd paper && TZ=UTC FORCE_SOURCE_DATE=1 SOURCE_DATE_EPOCH=<now> XDG_CACHE_HOME=/workspace/.cache TECTONIC_CACHE_DIR=/workspace/.cache/Tectonic /workspace/.tools/tectonic --keep-logs main.tex` → exit 0.
- `main.log`: 0 Overfull `\hbox`; 0 "undefined" (citations/references); 0 `??` and 0 `[?]` in the PDF text.
- `scripts/check_pdf_anonymity.py paper/main.pdf` → anonymous: text, metadata and links clean.
- Page check (PyMuPDF): 103 pp.; Conclusion heading p. 8, text ends p. 8; Limitations heading p. 9 with 0 preceding bytes on p. 9; Ethics p. 12; References p. 13; Appendix A p. 18.
- Abstract word count (repo test logic): 185 ≤ 200.
- `cd code && python3 -m pytest tests -q` → 295 passed.
- `python3 paper/make_slim_appendix.py --check` → exit 0.
