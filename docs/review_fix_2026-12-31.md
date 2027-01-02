# Semantos #410 — full mock-review fix pass (2026-12-31)

<!-- at-a-glance -->
> **What this page gives you:** the full mock-review fix pass of 2026-12-31 — layout and table-numbering fixes that cut the PDF from 103 to 95 pages, the W1–W5 text strengthening, the new 77-claim per-labeling table, desk-reject checks and what still needs the authors.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Rebuilt PDF | **95 pages** (was 103) · Conclusion p.8 · Limitations p.9 | header |
| Sparse float pages | **10 → 1** | §0, §1 item 2 |
| Table numbering | continuous 1–95 + V.1–V.2, 0 gaps | §0, §1 item 1 |
| Tests | ✅ 301 passed (300 + 1 new) | §0 |
| `reproduce_paper.py` | 289 pass · 17 pre-existing fails (same as base) | §0, §7 |
| New full-context table | Table 64 — 77 claims under six labelings | §2 W3 |
| Bibliography | 92 entries, unchanged | §1 item 8 |
| Author-only items | 5 | §6 |

```mermaid
xychart-beta
    title "Before and after this pass"
    x-axis [ "PDF pages", "sparse float pages" ]
    y-axis "Count" 0 --> 110
    bar [103, 10]
    line [95, 1]
```

*Bars = before, line = after (values from the header and §0).*

**Full-context 77-claim misstatement counts under different labelings** (new Table 64, §2 W3):

```mermaid
xychart-beta
    title "Misstated full-context claims (of 77) by labeling"
    x-axis [ "verified", "annotator 1", "annotator 2", "annotator 3", "majority", "strictest" ]
    y-axis "Claims" 0 --> 40
    bar [32, 30, 30, 26, 27, 15]
```

| Area | Rows | Outcome mix (산출 from the status columns) |
|---|---:|---|
| §1 Formatting / layout | 8 | 🔧 6 fixed (incl. 10 → 1 and 1 partial) · ⏸️ 1 deferred · ✅ 1 verified |
| §2 W1–W5 | 5 | 🔧 1 fixed · 💪 4 strengthened (new data author-only) |
| §3 Questions | 5 | 🔧 2 fixed · 💪 2 text strengthened · ⏳ 1 author-only |
| §4 Desk items | 8 | ✅ 6 verified · 📄 1 checklist synced · ⏳ 1 author-only |

> [!NOTE]
> No number, label, citation or outcome was invented; Table 64 is recomputed from committed labels by `claim_rate_cis.py --tex-full-context`.

---

**Paper:** ACL 2027 / ARR #410, *Cited but Not Correct: Auditing Decisions, Citations and Claims in Evidence-Grounded LLM Advice on a Single-Host Kernel Task* (internal project name *Semantos*; testbed anonymized as `GroundKern` in the PDF).
**Repository:** `leemgs/semantos`, branch `main`.
**Base commit:** `c33c4dfdddaf88fecb76f667eee467f8cdeaec8e` (Round 3 → Round 4 mock-review hardening).
**Review acted on:** `reviews/acl-ijcai-2026-12-31/semantos_acl2027_review.md` (read in full, all W1–W6, Desk a–i, Q1–Q5 and comments/typos).
**Resulting PDF:** `paper/main.pdf` — **95 pages** (was 103), 737,137 bytes, SHA-256 `08171fdc4cb9557c9874f28fd4e4086edc817ad4a93d7d68bba041c7138f0384` (Tectonic 0.15.0; creationDate `D:20261231152812-00'00'`, UTC).
**Page layout:** Conclusion ends **p. 8** (line 660), Limitations starts **p. 9** (0 bytes before the heading on p. 9); Ethical considerations p. 12; References from p. 13; Appendix A from p. 18; Appendix AA p. 88. Main body strictly ≤ 8 pages.
**Strict ethics:** no number, label, citation or outcome was invented. Every change is a LaTeX/layout correction, a recomputation from committed labels/records, or wording that only restates existing verified results. No new reference was added.

## 0. Verification summary

| Check | Result |
|---|---|
| `python3 -m pytest tests -q` (in `code/`) | **301 passed** (300 at base + 1 new test for the full-context table; 0 failed) |
| `scripts/check_pdf_anonymity.py paper/main.pdf` | **anonymous: text, metadata and links clean** — 95 pages, 93 links, creationDate UTC `D:20261231152812-00'00'`, creator `LaTeX with hyperref`; header "Anonymous ACL submission"; title/author/subject empty |
| `main.log` | 0 `!` errors, 0 Overfull, 0 undefined refs/citations, 0 `??` in the PDF |
| Table numbering | continuous **1–95** plus V.1–V.2 in page order (0 gaps, Table 20 restored at p. 31) |
| `scripts/audit_semantos_data.py --check` | **OK** (manifest regenerated for the changed `results/claim-rate-ci/summary.json`) |
| `code/evaluation/reproduce_paper.py` | 289 checks PASS; the 17 FAIL are **identical at the base commit** `c33c4df` (pre-existing stale string assertions from earlier rounds; no new failure) |
| `make_slim_appendix.py --check` (run by pytest) | exit 0 (slim appendix regenerated from the canonical appendix) |
| Sparse float pages (bbox height < 45 % of text block) | **10 → 1** (only p. 93, a single full-width table page; all other pages dense) |

## 1. Formatting / layout items (review §2, §4.5, W6)

| # | Review item | Status | What changed / evidence |
|---|---|---|---|
| 1 | **Table 93 out of order, Table 20 missing** (`\setcounter{table}{92}` … `\setcounter{table}{20}` hack in `paper/110-appendix.tex`) | **Fixed** | All six `\setcounter{table}{…}` commands removed (`92`, `20`, `90`, `91`, `93`, `94`). LaTeX float-caption numbering is now monotonic and gapless: Tables 1–95 plus V.1–V.2 in page order. Table 20 = `reasoning-audit` (p. 31, right after Table 19, no hack). Every `\ref{tab:…}` resolves; the text "Table 20 extends Table 19" now reads correctly. Checked in `main.aux` and by text extraction (no `??`, no duplicate caption numbers). |
| 2 | **Ten float-only sparse/blank appendix pages** (old pp. 76, 78, 79, 82, 89, 91, 97, 100, 101, 103) | **Fixed (10 → 1)** | Root cause: the oversized full-width Table 47 (`tab:regime-comparison`, > 0.7 textheight) had `table*[t]` only, so it could never be placed at the top of a page and blocked the whole `table*` queue; the queued floats were flushed at the end of the document on mostly blank pages. Fix (pure float placement, no content moved out of its section): appendix `table*[t]`/`[h]`/`[htbp]` → `[!tp]`/`[!t]`, single-column `table[t]/[h]` → `[!htbp]`; `tab:gate-boundary` promoted to `table*`; `tab:reliance-3b-local` kept `table*[!t]` (inside its original Appendix Z section). Floats now flow with the text: **103 → 95 pages**, one remaining sparse page (p. 93, single full-width Table 91 page). Double-column ACL appendix format kept (all `table`/`table*` remain within ACL columns). |
| 3 | **Table 3 arithmetic note** (`Local, all variants` row 5+8+4=17 vs Misst 16) | **Fixed** | Table 3 note now reads: "the one partly wrong claim and the four unsupported prior claims are not counted (the partly wrong claim sits in the Wrong column of the local all-variants row, which sums to 16, not 5+8+4; `claim_taxonomy.py`)". |
| 4 | **§5.6 packed into one dense section** | **Partially fixed** | Run-in paragraph headings added in §5.6: "Held-out labels and limits.", "Deployment: flag-only versus repair." (plus the existing "Paraphrase-robust structural layer and its boundary." and "Multiplicity."). Body text within the 8-page budget (Conclusion still ends p. 8). |
| 5 | **Notation density / block-count definitions in Table 91** (Q5) | **Fixed** | Headline-numbers table (now Table 92) caption defines block counts: "the number of the 30 fresh held-out blocks in which the departure's P95 is lower than the comparator named in the same row (the table-only selector for 27/30 and 25/30; the retrieval-mean control for 20/30)". §5.5 now states the same ("lower than the retrieval-mean selector in 20/30 blocks"). |
| 6 | **Figure 1 bold comparison weak in grayscale/extraction** | **Fixed** | The false comparison clause is now `\uline{…}` (non-color cue, ulem) in addition to bold; the Check line says "the bold, underlined comparison (last clause) is false". |
| 7 | **Limitations length/overlap** (4 pages, repeats §5.4–5.6) | **Deferred (not a defect; no new results)** | Limitations is unchanged: it still contains no new methods, analyses or numeric results (ARR 2.c regression test passes). Compressing it into a summary table was judged a presentation preference and was left to avoid touching a section the reviewer called one of the paper's strongest strengths; length itself is not a deduction (review §4.6). |
| 8 | **References** (Alon "Faithful Serum"; new 3 refs; consider 1–2 recent citation-support works) | **Verified (no change)** | Bibliography stays at 92 entries; no reference was added or removed, so no new verification risk. Recent claim-level citation-support/faithfulness work is already cited in Related Work (`Gao2023ALCE`, `Rashkin2023AIS`, `Xing2025EvidenceAttribution`, `Xu2025CiteEval`, `Chu2026ETracer`, `Wallat2025Correctness`, `Saxena2025CitationParadigms`, `Shen2025TrustworthyCitation`, `Arunkumar2026ContentDetermination`, `Ernst2025SentenceAttribution`, `Venktesh2024QuanTemp`, `Aly2024TabVer`, `Chungkham2025ThinkRight`, `Ravichander2025HaloGen`). |

## 2. W1–W5 scientific/ethical strengthening (text only, no fabricated data)

| # | Review weakness | Status | What changed / evidence |
|---|---|---|---|
| W1 | Decision-level headline trivial (ρ = 0) or a single amended, underpowered regime | **Strengthened / author-only for new experiments** | Abstract/Conclusion/§5.5 already called the second host "exploratory, post-hoc", "1/24 candidates after six failed pre-registered probes (≤7.48 %)" and "unestablished beyond aggregation". §5.5 now adds explicitly that no selection-adjusted interval is computed ("post-hoc, one candidate, with no selection-adjusted interval (`reviewer_sensitivity.py`)") and defines the 20/30 blocks against the retrieval-mean control. A pre-registered confirmatory replication on independent hosts/workloads remains **author-only**. |
| W2 | Thin human-validation chain; gate out-of-sample and domain transfer | **Strengthened / author-only for new labels** | §5.6 now states the domain boundary in the body: the three-domain probe replicates the numeric families (TPR 88.5 %, FPR 3.8 %) but is silent on 46/46 domain-native false claims, and on 40 official-documentation claims it flags 1/20 false and 1/20 true (κ = 0). It adds: "Outside its grammar the gate is silent rather than abstaining: 'no flag' is not 'verified'; unparsed claims need abstain or human review." The same limit is kept in Discussion ("silent outside their grammar, not abstaining … 'no flag' is not 'verified'"). Abstract unchanged. Pre-registered paid independent non-author labels, an abstain-on-unknown-grammar gate extension and domain lexicons remain **author-only**. |
| W3 | Numbers fragile to label boundary; missing full-context (77-claim) per-labeling estimates (Q1) | **Fixed** | (a) New **Table 64** (appendix, §"Label-Boundary Sensitivity Across Definitions", p. 70): 77 full-context claims under six labelings — verified 32/77 (41.6 %, Wilson 31.2–52.7, model-cluster CR1 31.2–51.9, cluster bootstrap 32.1–55.6; sentence-cluster CR1 25.6–57.5), blind annotators 30/30/26, majority 27/77 (35.1 %), strictest 15/77 (19.5 %, Wilson 12.2–29.7, CR1 9.9–29.0), models with ≥ 1 misstated full-context claim 10/10 → 6/10 under strictest. Computed by `claim_rate_cis.py --tex-full-context` from the same committed labels (new `sets.n77_full` in `results/claim-rate-ci/summary.json`); sanity counts are asserted in code and in `test_claim_rate_cis.py`. (b) §5.3 body sentence now reports the 77-claim counts ("32, 30/30/26, majority 27, strictest 15 of 77; Table 64") and says "models with a misstated full-context claim fall from 10/10 to 6/10 under the strictest rung". (c) The appendix subsection includes a "Full-context (77-claim) per-labeling estimates" paragraph. |
| W4 | "Valid citations" is schema compliance; citation–claim support is not measured | **Strengthened** | §5.2 first sentence now reads: "Citation validity is schema-enforced (Appendix C), not empirical, and does not measure citation–claim support: …". §5.3 already says "Valid citations establish provenance, not correctness … no per-citation score sees them (Proposition 4)". Per-citation claim-support precision/coverage measurement itself (a new annotation study) remains **author-only**. |
| W5 | Theoretical novelty secondary | **Strengthened** | §4 now labels Propositions 2, 4 and 5 "definitional decompositions (observations, not theorems)". Extending them to a general selector/evidence model remains **author-only**. |

## 3. Author questions (review §4.4)

| Q | Answer in this pass |
|---|---|
| Q1 Full-context (77-claim) per-labeling estimates | **Fixed** — new Table 64 + §5.3 sentence + appendix paragraph (see W3). |
| Q2 Gate operating domain; "no flag" vs "verified"; independent re-labeling | **Text strengthened** — §5.6 + Discussion now state the gate is silent (not abstaining) outside its grammar and that unparsed claims must be routed to abstain or human review; the 40-claim κ = 0 boundary and 46/46 domain-native misses are in the body. Independent paid re-labeling is **author-only**. |
| Q3 Selection bias of W100-j7 | **Text strengthened** — "no selection-adjusted interval is computed" is now explicit; a selection-adjusted / pre-registered confirmatory replication is **author-only**. |
| Q4 Human labels for textual evidence | **Author-only** — Limitations already states "We have no blind human-labeled text-evidence result"; unchanged (no labels invented). |
| Q5 Provenance, block-count definitions | **Fixed** — Table 92 caption and §5.5 define the 27/30, 25/30 and 20/30 block counts; release/licence text unchanged (p. 12). |

## 4. Desk / requirement items (review §2)

| # | Item | Status | Evidence |
|---|---|---|---|
| Desk a | Main body ≤ 8 pages | **Verified** | 95-page PDF; Conclusion ends p. 8 (line 660), Limitations heading p. 9 with 0 bytes before it; body text unchanged in span. |
| Desk b | Anonymity (double-blind) | **Verified** | `check_pdf_anonymity.py` clean (text, metadata, links; UTC creation date; 93 links; blank title/author/subject; header "Anonymous ACL submission"). |
| Desk c | Limitations present, no new methods/results | **Verified** | `paper/090-limitations.tex` untouched; pytest ARR 2.c no-numeric-result test passes. |
| Desk d | Appendix double-column format | **Verified** | All appendix floats remain ACL `table`/`table*`; float re-placement only (item 2 above). |
| Desk e | Responsible NLP checklist | **Checklist doc synced (portal submission author-only)** | `paper/responsible-nlp-checklist.md` final-format block updated to 95 pages and the new Table 64/Table 20 numbering; whether the OpenReview form was submitted is portal-side (**author-only**). |
| Desk f | Ethics / generative-AI disclosure | **Verified (no change)** | `paper/085-ethics.tex` untouched; LLM (Claude) check vs human annotation wording intact. |
| Desk g | Hallucinated citations | **Verified (no new risk)** | No reference added/removed (92 entries); all in-text citations untouched. |
| Desk h/i | Resubmission form / Sustainable Reviewing | **Author-only** | Portal-side, unchanged. |

## 5. Exact files changed

- `paper/110-appendix.tex` — removed all six `\setcounter{table}{…}` hacks; appendix float specs updated (`table*` → `[!tp]`/`[!t]`, `table` → `[!htbp]`; `tab:gate-boundary` → `table*`); new Table 64 block (`tab:label-boundary-full-context`) + "Full-context (77-claim) per-labeling estimates" paragraph; Table 92 (headline numbers) caption block-count definition.
- `paper/label-boundary-full-context.tex` — **new**, generated by `code/evaluation/claim_rate_cis.py --tex-full-context`.
- `paper/110-appendix-slim.tex` — regenerated (`make_slim_appendix.py`).
- `paper/appendix_moved/S10_second_host_conflict_reliance.tex` — synced with the canonical Appendix Z section (float-spec change only).
- `paper/050-results.tex` — §5.2 schema-compliance/support sentence; Table 3 note; §5.3 77-claim sentence; §5.4 wording; §5.5 selection-adjusted interval and 20/30 block definition; §5.6 paragraph headings + abstain/"no flag" sentence + trimmed prose to keep the Conclusion on p. 8.
- `paper/040-protocol.tex` — "definitional decompositions (observations, not theorems)".
- `paper/060-discussion.tex` — small prose trims to keep the p. 8/p. 9 boundary.
- `paper/010-introduction.tex` — Figure 1 false clause underlined (`\uline`), Check line says "bold, underlined comparison".
- `code/evaluation/claim_rate_cis.py` — added the full-context 77-claim set (`sets.n77_full`: verified, 3 blind annotators, majority, strictest) with model/explanation/sentence cluster CIs and `write_full_context_tex`; CLI flag `--tex-full-context`.
- `code/evaluation/results/claim-rate-ci/summary.json` — regenerated (adds `n77_full`; n97/n118 unchanged).
- `code/tests/test_claim_rate_cis.py` — new test for the 77-claim counts/intervals; table-regeneration covers the new tex.
- `data/MANIFEST_SHA256.csv`, `data/dataset_audit.json` — regenerated (`audit_semantos_data.py --write`) for the changed summary.
- Docs: `paper/ACL_SUBMISSION.md`, `paper/README.txt`, `paper/responsible-nlp-checklist.md`, `paper/arr-submission-form.md`, `README.md`, `docs/reference_audit_2026-12-31.md` (page count 103 → 95 / current-version pointers), this file.
- `paper/main.pdf` — rebuilt: 95 pages, 737,137 bytes, SHA-256 `08171fdc4cb9557c9874f28fd4e4086edc817ad4a93d7d68bba041c7138f0384`.

## 6. What still requires the authors (nothing fabricated)

1. **Independent non-author (paid, pre-registered) labeling** of the unseen-38, Task B and natural-text explanations; expert validation.
2. **A pre-registered confirmatory second-host replication** (independent hosts/workloads, hosted roster, selection-adjusted interval, fixed pass rule).
3. **Gate abstention outside its grammar** (abstain/needs-review mode) and **domain lexicons/grammars** for natural documentation.
4. **Per-citation claim-support precision/coverage** annotation and **blind human-labeled text-evidence** study.
5. **OpenReview portal actions**: submit/attach the rebuilt `main.pdf`, confirm the Responsible NLP checklist in the form, and the AAAI-27 dual-submission / Sustainable Reviewing checks (unchanged from the previous pass).

## 7. Known, pre-existing repository quirks (not introduced here)

- `code/evaluation/reproduce_paper.py` has 17 failing string assertions at the base commit `c33c4df` (stale expected phrases from earlier rounds, e.g. old abstract wording). The same 17 fail after this pass; no new check fails. They were left untouched to keep this pass scoped to the review; fixing them would mean updating stale regression strings only.
- `paper/appendix_moved/` (legacy slim appendix and `guide.tex` hard-coded label numbers) is not used by `main.tex`; it is kept as legacy review-convenience material and its label bridge still carries the older numbering.
