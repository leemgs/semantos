# ACL 2027 / ARR submission notes — single-PDF build (rebuilt 2027-01-01 after the Round-4 within-cross tiering pass; see `docs/review_fix_2027-01-01_r4.md` and `docs/novelty_strengthening_2027-01-01.md`)

## Current submission artifact

- `paper/main.pdf` is the **single submission PDF** required by ARR: it contains
  the main text (pp. 1–8; Conclusion ends on p. 8), Limitations (starts p. 9),
  Ethical considerations (p. 12; Use of AI assistants on pp. 12–13) before
  References (start p. 13), then **all appendices A–AA** (Appendix A starts p. 19
  in the same PDF; Appendix AA, the cross-domain probe, is on p. 92; Appendix AB,
  the within-cross tiering, is on p. 95).
  Total: **98 pages** (97 before the Round-4 pass; 95 at `d4921dd`; 103 before the float re-flow).
- `paper/main.tex` already inputs the full `paper/110-appendix.tex` (all
  appendices A–AA); it does **not** use `110-appendix-slim.tex`. The earlier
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
- Rebuilt `paper/main.pdf`: **98 pages, 767,946 bytes, SHA-256
  `0ba95f9689cf9353b4811c66b7472fde546c145d8db8650abb645a0ec498056b`**
  (creationDate `D:20270101134320-00'00'`, UTC; built from `b7ef5f3` + the
  2027-01-01 Round-4 within-cross tiering pass (Appendix AB: tier decomposition 21/21 vs 7/20 vs 4/36, rule/class variants, workload--catch Figure 4, Tables 97--98; abstract and §5.2 updated; `docs/review_fix_2027-01-01_r4.md`) over the earlier
  2027-01-01 Round-3 readability pass (Appendix O.3 triage baselines/burden and 21-statement consistency check surfaced in §5.2, Appendix W sensitivity scope in §5.6, 1.46-vs-2.41 flags-per-catch in the abstract; `docs/review_fix_2027-01-01_r3.md`) over the earlier 2027-01-01 final audit pass (cited-subset triage baselines/expanded-set
  consistency check, Appendix W scope sentence, §5.2 verified-gap wording;
  `docs/review_fix_2027-01-01_final.md`) over the earlier 2027-01-01 fixes: body compressed to 8 pages, Tectonic rebuild,
  Table 49 overfull removed, reference page numbers and TRUE wording fixed,
  data manifest/tests restored to green).
- **Page-count note:** the Round-3 mock reviewer built the pre-edit sources with
  pdfLaTeX (TeX Live 2023) and got 101 pages (Conclusion ended p. 8) versus 102
  pages with Tectonic (Conclusion p. 8, Limitations p. 9). This sandbox has only
  Tectonic. The 2026-12-31 review-fix pass re-flowed the appendix floats (one
  oversized `table*[t]` had blocked the float queue) and removed the table
  counter hacks: the Tectonic build is now 98 pages, Conclusion ends p. 8
  (line 653), Limitations starts p. 9 (line 655), and Tables are continuous
  1–98 plus V.1–V.2 (Table 20 restored).

## What this rebuild contains

- **Single PDF with all appendices A–AA** (no separate appendix PDF needed).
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

## Verification (2027-01-01, Tectonic 0.15.0)

| Check | Result |
|---|---|
| Total pages | 98 |
| Body page limit | Conclusion ends p. 8; Limitations starts p. 9 |
| References | start p. 13; Appendix A starts p. 19 in the same PDF |
| Appendices | A–Z numbered, AA (cross-domain probe) and AB (within-cross tiering) present (Appendix A p. 19, AA p. 92, AB p. 95); all inputs of `110-appendix.tex` |
| Broken references | 0 (`??` count 0; 0 "undefined" in `main.log`) |
| Overfull boxes | 0 in `main.log` |
| Table numbering | continuous 1–98 + V.1–V.2 in page order; Table 20 restored (`tab:reasoning-audit`, p. 31); Table 64 = full-context 77-claim label-boundary table (p. 70); Table 97 = within-cross tiering and operating points, Table 98 = rule/class variants (p. 97–98); Figure 4 = workload–catch curve (p. 98) |
| Sparse float pages | 10 → 1 (only p. 93, a single full-width table page) |
| Table 93 provenance (formerly Table 92) | verified (Rater: A author; N non-author, author-confirmed / self-identified; L LLM (Claude) check, not human) |
| Bibliography | 108 entries; "Faithful Serum" present; "Faithfulness Serum" absent |
| Abstract | 200 whitespace-separated words (≤ 200) |
| Anonymity | `scripts/check_pdf_anonymity.py`: clean — 98 pages, 108 links, creator "LaTeX with hyperref", producer "xdvipdfmx (0.1)", creationDate UTC `D:20270101134320-00'00'`; header "Anonymous ACL submission"; empty title/author/subject/keywords |
| Tests | `cd code && python3 -m pytest tests -q` → 322 passed; `audit_semantos_data.py --check` OK (283 files); `reproduce_paper.py` 315 of 315 checks passed |
| SHA-256 | `0ba95f9689cf9353b4811c66b7472fde546c145d8db8650abb645a0ec498056b` |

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

- [x] Single PDF includes all appendices A–AA; do not submit `appendix_moved.pdf`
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
