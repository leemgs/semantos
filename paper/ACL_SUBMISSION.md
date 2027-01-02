# ACL 2027 / ARR submission notes — single-PDF build (rebuilt 2027-01-02 after the R8 external out-of-distribution validation on RAGTruth and SciFact; see `docs/review_fix_2027-01-02_r8.md`; prior pass `docs/review_fix_2027-01-02_r7.md`; earlier `docs/review_fix_2027-01-02_r6.md`, `docs/review_fix_2027-01-02_r5.md`)

## Current submission artifact

- `paper/main.pdf` is the **single submission PDF** required by ARR: it contains
  the main text (pp. 1–8; Conclusion ends on p. 8), Limitations (starts p. 9),
  Ethical considerations (p. 12; Use of AI assistants on pp. 12–13) before
  References (start p. 13), then **all appendices A–AF** (Appendix A starts p. 19
  in the same PDF; Appendix AA, the cross-domain probe, starts p. 90; Appendix AB,
  the within-cross tiering, is on p. 95; Appendix AC, coverage feasibility and
  the SQLite transfer check, starts p. 97; Appendix AD, the citation-budget
  frontier, exact permutation inference, tie-breaking / label-flip robustness
  and the definition-free operating point, starts p. 99; Appendix AE, optimal
  citation allocation, refutation witnesses, cost-sensitive triage and
  cross-validation, starts p. 101 with Tables 105–108 on pp. 102–103; Appendix
  AF, external out-of-distribution validation on RAGTruth and SciFact, starts
  p. 103 with Tables 109–112 on pp. 105–106).
  Total: **106 pages** (103 at `2178e92`; 101 at `718f36d`; 100 at `acd266b`; 98 at `9430aed`; 97 before the Round-4 pass; 95 at `d4921dd`).
- `paper/main.tex` already inputs the full `paper/110-appendix.tex` (all
  appendices A–AF); it does **not** use `110-appendix-slim.tex`. The earlier
  split (`paper/appendix_moved/appendix_moved.pdf`, 52 pp.) is legacy
  review-convenience output and must **not** be submitted separately — its
  content is already in `main.pdf`.
- Built with Tectonic 0.15.0 (this environment has no `pdflatex`/`bibtex`):

  ```bash
  cd paper
  TZ=UTC FORCE_SOURCE_DATE=1 SOURCE_DATE_EPOCH=$(date +%s) \
    XDG_CACHE_HOME=/workspace/.cache \
    TECTONIC_CACHE_DIR=/workspace/.cache/Tectonic \
    /workspace/.tools/tectonic --keep-logs main.tex
  ```

  `TECTONIC=/workspace/.tools/tectonic make tectonic` runs the same build.
- Rebuilt `paper/main.pdf`: **106 pages, 825,521 bytes, SHA-256
  `b202951be4950efdf04cc997d581d2bd26ad86ebf3b0264dd25044a5558a862a`**
  (creationDate `D:20270102121610-00'00'`, UTC; built from `2178e92` + the
  2027-01-02 R8 pass (Appendix AF, Tables 109–112: external out-of-distribution
  validation on two public human-annotated corpora — RAGTruth (ParticleMedia,
  MIT, commit c103204; 17,790 responses, 14,289 human-labelled spans): the
  deterministic numeric consistency gate flags 5,444 responses (30.6%) at
  59.0% precision (CP 57.6–60.3) against a 43.1% base rate (OR 2.54), recall
  41.9%; lexical coverage risk score AUROC 0.788 (0.783–0.795), test split
  0.809; the frozen tier-1 cue rule fires on 136 responses (0.76%) at 44.9%
  precision (p = 0.73) and cue counts sit at chance (AUROC 0.491–0.499); 5,066
  of 5,324 Evident Conflict spans (95.2%) carry an annotator quote of the
  contradicting prompt text (`Original:`); SciFact (allenai, CC BY-NC 2.0;
  1,109 labelled claims, 5,183 abstracts): frozen tier-1 fires on 1 claim, the
  extended comparative family flags 307 claims at 30.6% CONTRADICT against
  21.4% base (OR 2.03, p = 6.1e-6), numeric claims are less often contradicted
  (17.1%, OR 0.64) and more often NEI (41.9%, OR 1.37), low lexical coverage
  predicts NEI at AUROC 0.849 (0.823–0.872), and 416/1,109 claims cite
  abstracts without evidence; Holm over 8 pre-specified tests rejects all 8
  (max adjusted p = 0.042) with two anti-screening rejections reported;
  derived tables only (no raw text) committed under results/external-r8;
  `docs/review_fix_2027-01-02_r8.md`) over the
  2027-01-02 R7 pass (Appendix AE: optimal citation allocation — minimum
  sufficient allocation 137 IDs (mean 3.34; 96 rival IDs = 70.1% of its
  slots), minimum-edit theorem 94 edits with zero gap on 41/41, exact
  knapsack frontier 41/100/137 -> 17/31/41, random draw expected 21.58
  sufficient / 14.85 missing / 6.13 witness; in-prompt refutation witnesses
  — 21/21 tier-1 universal claims have a contradicting prompt run, 0/21
  cited, 0 primary witness IDs in 299 records, four observed rival citations
  in blocks 4 and 7 refuting 0, zero-extra-cost witness covering stays 137
  IDs; cost-sensitive triage — break-evens any 1, 20/7, 9; overstatement
  21/17; value error 41/11 and 9 with tier 1 never optimal; auto-pass risk
  11/56 and 4/36 with CP bounds; marginal yield 7/20 = 35.0%; catch-21 review
  budgets 21 vs 51 random / 39 word length; cross-validation — LOMO 10/10
  tier-1 all misstated, Fisher <= 8.16e-4, trend <= 1.77e-8, area
  0.7044–0.7524; cue-family 3/3; class 3/3; SQLite LOO; Tables 105–108);
  §5.2 clause on 137 IDs and 0/21 witness capture; Xing 2025 sentence
  expanded; `docs/review_fix_2027-01-02_r7.md`) over the
  2027-01-02 R6 pass (Appendix AD: citation-budget frontier — four-ID cap
  suffices for 41/41, 94 swaps = 39.2% of 240 cited-ID slots against 4
  observed rival citations (1.7%), random six-ID draw expected sufficient for
  21.58/41; exact permutation inference — 417 hypergeometric states,
  $P(X_1{=}21)=3.23\times10^{-11}$, Cochran–Armitage exact $p=1.32\times10^{-11}$,
  area $p=1.49\times10^{-11}$, Holm/BH reject all six tier tests;
  tie-breaking and label-flip robustness — tier order 21/32 under every
  tie-breaking, min flips 3/7/13/15; definition-free value-error endpoint
  — tier 1 catches 4/15 at PPV 19.0%, tiers 1–2 11/15; Tables 102–104;
  `docs/review_fix_2027-01-02_r6.md`) over the
  2027-01-02 R5 pass (Appendix AC, Tables 99–101), the 2027-01-02 live
  reference audit (`4906716`; 108/108 entries re-verified live, one
  misattribution fixed) and the 2027-01-01 Round-4 within-cross tiering pass
  (Appendix AB, Tables 97–98, Figure 4) over the earlier 2027-01-01 Round-3
  readability pass, final audit pass and first round-1 review repair.
- **Page-count note:** the Tectonic build is now 106 pages, Conclusion ends p. 8
  (line 660), Limitations starts p. 9 (line 661), and Tables are continuous
  1–112 plus V.1–V.2 (Table 20 restored).

## What this rebuild contains

- **Single PDF with all appendices A–AF** (no separate appendix PDF needed).
- **F1 provenance correction (2026-12-30)**: the completed 60-item variant blind
  sheet `paper/annotation-variant-blind/variant-blind-60-completed.csv` was
  filled by an AI assistant (Claude, claude.ai chat, 2026-12-20), not a human
  annotator. Every claim that reported it as human/blind-annotator evidence
  (body §5.3/§5.5/§5.6, Tables 6/53, Appendices S.1/S.2/N/U/X/headline/provenance,
  Ethics, Use of AI, Limitations, README/DATA_CARD/ARTIFACTS) now calls it an
  **LLM (Claude) check, not human annotation**; pooled 125-item wording is
  relabelled as 60 LLM-checked + 27 Task B + 38 unseen. The two 86-item kit
  returns (R1 about 42 minutes after dispatch, R2 the next day; self-identified
  non-author volunteers, identities and workflow unrecorded) and the three
  blind non-author annotators (non-author status by author confirmation, no
  independent identity audit) are described with those exact caveats.
- **Round-3 → Round-4 hardening (2026-12-31)** (detail:
  `docs/mock_review_r3_to_r4_2026-12-31.md`):
  - Abstract rewritten (185 words ≤ 200): gate provenance now explicit —
    "57/60 in-sample against an LLM (Claude) check (not human annotation), and
    32/38 unseen against an author's blind reading (κ=0.65)", followed by the
    exact two-return sentence; the 84-template reliance detail and "not an
    empirical finding" wording were dropped from the abstract; the exploratory
    post-hoc second-host sentence is retained only against the equally informed
    retrieval-mean control (+3.9%, 95% CI −6.0 to +13.8).
  - §5.6 gate-validation sentence rewritten: gate validation rests on an LLM
    (Claude) check in-sample and, out of sample, on an author's blind reading,
    one author-confirmed blind non-author annotator (SQLite Task B) and the two
    self-identified returns — *not* independent non-author re-labeling and not
    expert validation.
  - Limitations: new **"External validity"** paragraph (framing only, no digits)
    stating there is no blind human-labeled text-evidence result (Appendix M
    readings are AI-assisted and unverified; only a small subset falls in the
    stratified LLM check), the concrete conditions for a confirmatory
    textual-evidence study, and the partial probes (SQLite, text-evidence
    controls, second host, K-EXAONE arm, additional model families).
  - **Three new live-verified references** in §2 (numerical claim verification):
    `Venktesh2024QuanTemp` (QuanTemp, SIGIR 2024, DOI 10.1145/3626772.3657874),
    `Aly2024TabVer` (TabVer, TACL 12:1648–1671, 2024, DOI 10.1162/tacl_a_00722),
    `Chungkham2025ThinkRight` (Findings of EMNLP 2025, pp. 24345–24363,
    2025.findings-emnlp.1322). Bibliography: 89 → 92 entries; both bib copies
    remain byte-identical.
  - Table 2 caption now carries hosted/local run dates (local 2026-09-26--27,
    hosted 2026-09-27); appendix captions for the SQLite Task B labels read
    "author-confirmed blind non-author labels" (canonical + `appendix_moved`
    S7/S8/S10).
  - `(Appendix~\ref{app:boundary})` restored on the 47/118 sentence; prose
    trimmed elsewhere so the Conclusion still ends on p. 8 and Limitations
    starts on p. 9.
- **W3/W6 abstract tightening (2026-12-30)**: leads with the single-host
  findings and drops the +17.0%/+10.2% table-relative figures; the post-hoc
  second host is labelled exploratory and reported only against the equally
  informed retrieval-mean control.
- **Sentence-level hardening (W1–W5, 2026-12-30)**: scope limited to the
  single-host, four-label kernel task; ρ=0 zero added value framed as a
  tautological ceiling by construction; reliance kept inconclusive (never "no
  reliance"); anchoring caveat added with the blind non-author majority as the
  independent check; §5.6 gate out-of-sample sources clarified.
- **Editorial (W6/review, 2026-12-30)**: Table 2 caption legend for A/B/C/D and
  n/e; hosted model run dates (2026-09-27; local 2026-09-26--27) in §4;
  misstated vs. overstated re-defined next to Table 3; third-annotator S06
  extra flag and single-author repair reading stated in §5.6; table titles
  updated to LLM-checked where needed.
- **Table 52/53 collision gone**: Table 52 (surface forms), Table 53 (LLM
  (Claude) check of the 60-item sample, not human annotation) and Table 54
  (proxy calibration) are distinct captions; Appendix V keeps its regular
  tables at 69–70 and W at 71–72; V.1/V.2 remain. Table 92 is the provenance
  table.
- **Alon et al. (2026)** title reads **"Faithful Serum"**; "Faithfulness Serum"
  no longer occurs in the PDF.
- **`arr-submission-form.md`**: title synced with `000-title.tex`; plain-text
  abstract synced word for word with `005-abstract.tex` (185 words); AAAI-27
  dual-submission check status noted (forum `VpqIKVYuDM` still linked, no
  withdrawal/decision confirmation stored in the repo — authors must confirm
  before uploading).
- `scripts/check_pdf_anonymity.py` recognises Tectonic's `xdvipdfmx` producer
  string and `-00'00'` UTC offset as anonymous/UTC.

## Verification (2027-01-02, Tectonic 0.15.0)

| Check | Result |
|---|---|
| Total pages | 106 |
| Body page limit | Conclusion ends p. 8; Limitations starts p. 9 |
| References | start p. 13; Appendix A starts p. 19 in the same PDF |
| Appendices | A–Z numbered, AA (cross-domain probe), AB (within-cross tiering), AC (coverage feasibility / SQLite transfer), AD (budget frontier / exact inference / robustness), AE (optimal allocation / refutation witnesses / cost-sensitive triage / cross-validation) and AF (external out-of-distribution validation on RAGTruth and SciFact) present (Appendix A p. 19, AA p. 90, AB p. 95, AC p. 97, AD p. 99, AE p. 101, AF p. 103); all inputs of `110-appendix.tex` |
| Broken references | 0 (`??` count 0; 0 "undefined" in `main.log`) |
| Overfull boxes | 0 in `main.log` |
| Table numbering | continuous 1–112 + V.1–V.2 in page order; Table 20 restored (`tab:reasoning-audit`, p. 31); Table 64 = full-context 77-claim label-boundary table (p. 70); Table 97 = within-cross tiering and operating points (p. 97), Table 98 = rule/class variants (p. 98), Table 99 = coverage feasibility (p. 99), Table 100 = triage ordering baselines (p. 100), Table 101 = SQLite transfer check (p. 100), Table 102 = citation-budget frontier (p. 101), Table 103 = tie-breaking bounds (p. 101), Table 104 = dual-endpoint operating points (p. 101), Table 105 = optimal allocation and selector comparison (p. 102), Table 106 = refutation witnesses (p. 102), Table 107 = cost-sensitive triage (p. 103), Table 108 = cross-validation robustness (p. 103), Table 109 = external corpora and provenance (p. 105), Table 110 = RAGTruth response-level screening (p. 105), Table 111 = RAGTruth continuous scores and span-level structure (p. 105), Table 112 = SciFact claim-level screening (p. 106); Figure 4 = workload–catch curve (p. 98) |
| Sparse float pages | 10 → 1 (only p. 93, a single full-width table page) |
| Table 93 provenance (formerly Table 92) | verified (Rater: A author; N non-author, author-confirmed / self-identified; L LLM (Claude) check, not human) |
| Bibliography | 109 entries (prior 108 audited live + SciFact `Wadden2020SciFact` checked against ACL Anthology 2020.emnlp-main.609 in R8); "Faithful Serum" present; "Faithfulness Serum" absent |
| Abstract | 200 whitespace-separated words (≤ 200) |
| Anonymity | `scripts/check_pdf_anonymity.py`: clean — 106 pages, 110 links, creator "LaTeX with hyperref", producer "xdvipdfmx (0.1)", creationDate UTC `D:20270102121610-00'00'`; header "Anonymous ACL submission"; empty title/author/subject/keywords |
| Tests | `cd code && python3 -m pytest tests -q` → 351 passed; `audit_semantos_data.py --check` OK (290 files); `reproduce_paper.py` 337 of 337 checks passed |
| SHA-256 | `b202951be4950efdf04cc997d581d2bd26ad86ebf3b0264dd25044a5558a862a` |

## Round-2 review → Round-3 pass (2026-12-30, R2→R3 provenance alignment)

Applied the Round-2 mock review of #410 (lines 243–392) and the full
human-annotation provenance audit without any invented number, label or
reviewer evidence:

- **Human-annotation provenance audit (paper + repo records):**
  - `paper/responsible-nlp-checklist.md` rewritten: the 60-item variant sample
    is an **LLM (Claude) check, not human annotation**; the 97-claim panel's
    three blind non-author annotators have **non-author status by author
    confirmation** (no independent identity audit; κ = 0.918/0.856/0.885,
    majority 36/97); the 86-item kit has **two returned responses (R1, R2) from
    self-identified non-author volunteers** (R1 about 42 minutes after dispatch
    on 2026-12-28, R2 on 2026-12-29; identities and workflow unrecorded); the
    SQLite Task B first blind annotator (26/27, κ = 0.93) and the author's blind
    readings (32/38 unseen, κ = 0.65; Task B second reading 19/27) are stated
    separately. Appendix guide updated to A–AA; stale "0 responses" and
    human-annotation phrasing removed; formats/table numbers synced.
  - `paper/author-verification.md`: authoritative provenance summary block
    added; superseded "60-item blind human-annotation sheet" entries marked as
    LLM (Claude) check; stale appendix letters (SQLite L, textual evidence M,
    cross-check N, assigned decision Q) and "human positives" wording fixed.
  - Paper text: `005-abstract.tex` (self-identified returns),
    `010-introduction.tex` ("the promises come apart" instead of the general
    "fail independently"), `050-results.tex` (Task B blind annotator named),
    `085-ethics.tex` (author confirmation for non-author status; kit returns),
    `090-limitations.tex` (Task B annotator wording), and `110-appendix.tex`:
    Appendix V retitled "Pre-Registered Non-Author Human-Evaluation Protocol
    (Two Returned Responses)", both kit returns called self-identified
    non-author volunteers with identities/qualifications/workflow unrecorded,
    rubric, table captions and the Table 92 provenance caption updated,
    Appendix C adds the author-confirmation caveat for the three annotators,
    and Appendix X/Table 92 wording aligned.
  - Repo records aligned: `README.md`, `DATA_CARD.md`, `ARTIFACTS.md`,
    `paper/README.txt`, `code/evaluation/README.md`,
    `paper/annotation-nonauthor-kit/RESULTS.md` (scorer header regenerated),
    `paper/annotation-variant-blind/RESULTS.md` (LLM reviewer wording),
    `paper/acl-review-todo.md`, `paper/best-paper-analysis.md`,
    `paper/rebuttal-prep.md`, `REVIEWER_ACCEPT_TODO.md` provenance banners;
    `scripts/audit_semantos_data.py` check phrase updated; `110-appendix-slim.tex`
    regenerated.
- **Sentence-level hardening (W1/W6 residual density):** removed the
  over-general "promises fail independently" claim in §1; kept single-host
  four-label scope, ρ=0 ceiling, reliance inconclusive, anchoring caveat and
  the W5 gate-source separation intact; `arr-submission-form.md` abstract is
  now synced word for word with `005-abstract.tex`.
- **No change** to any number, count, label, citation or statistical result;
  no new annotation or verification evidence was claimed.

## Before final upload (author-side checklist)

- [x] Single PDF includes all appendices A–AF; do not submit `appendix_moved.pdf`
      separately.
- [x] Rebuild carries the F1 LLM (Claude) provenance correction, the Round-4
      hardening (abstract gate provenance, §5.6 provenance sentence, Limitations
      "External validity" paragraph, 3 verified numerical-claim-verification
      references, Table 2 run dates).
- [ ] **AAAI-27 dual-submission check (author-side, unconfirmed):** the ARR
      #410 record links the AAAI-27 OpenReview forum `VpqIKVYuDM` as an existing
      preprint, and the forum still appears on the author profile; no withdrawal
      or decision confirmation is in this repository. Confirm before upload that
      the AAAI-27 submission is no longer under review (withdrawn or decided).
- [x] Re-check the Responsible NLP checklist and the OpenReview form fields; use
      the synced title/abstract in `paper/arr-submission-form.md` (done
      2026-12-31: checklist gate-provenance/abstract/format answers synced;
      abstract synced word for word, 185 words).
- [ ] (Open limits, not source edits) Independent non-author labels for the
      in-sample 60, unseen / Task B / repair items; an independent pre-registered
      test of decision value on another host, workload or larger label set;
      a blind human-labeled textual-evidence task; citation–claim support
      precision/recall; a compensation plan for future annotators.
- [ ] Upload only `paper/main.pdf` as the paper PDF (plus, if desired, the
      anonymized supplementary ZIP for code/data).

## Legacy files

`paper/110-appendix-slim.tex` is still generated by `make_slim_appendix.py` for
review convenience and is not used by `main.tex`. `paper/appendix_moved/` and
its `appendix_moved.pdf` (52 pp.) are legacy review-convenience files; do not
submit them as the appendix.
