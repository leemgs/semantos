# ACL 2027 / ARR submission notes — single-PDF build (rebuilt 2026-12-30, R2→R3 provenance alignment + sentence-hardening pass)

## Current submission artifact

- `paper/main.pdf` is the **single submission PDF** required by ARR: it contains
  the main text (pp. 1–8; Conclusion ends on p. 8), Limitations (starts p. 9)
  and Ethical considerations (pp. 11–12) before References (start p. 13), then
  **all appendices A–AA** (Appendix A starts p. 17, in the same PDF; Appendix AA,
  the cross-domain probe, is on pp. 73–75). Total: **102 pages**.
- `paper/main.tex` already inputs the full `paper/110-appendix.tex` (all
  appendices A–AA); it does **not** use `110-appendix-slim.tex`. The earlier
  split (`paper/appendix_moved/appendix_moved.pdf`, 52 pp.) is legacy
  review-convenience output and must **not** be submitted separately — its
  content is already in `main.pdf`.
- Built with Tectonic 0.15.0 (this environment has no `pdflatex`/`bibtex`):

  ```bash
  cd paper
  TZ=UTC SOURCE_DATE_EPOCH=1798554159 \
    XDG_CACHE_HOME=/workspace/.cache \
    TECTONIC_CACHE_DIR=/workspace/.cache/Tectonic \
    /workspace/.tools/tectonic --keep-logs main.tex
  ```

  `TECTONIC=/workspace/.tools/tectonic make tectonic` runs the same build.
- Rebuilt `paper/main.pdf`: **102 pages, 730,349 bytes, SHA-256
  `1df2529a08900cbcff7e92b048ce3e78ecb666106e83cc6724049e5ecebde7dc`**.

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
- **W3/W6 abstract tightened** (`005-abstract.tex`): leads with the single-host
  findings and drops the +17.0%/+10.2% table-relative figures; the post-hoc
  second host is labelled exploratory and reported only against the equally
  informed retrieval-mean control (+3.9%, 95% CI −6.0 to +13.8). Abstract word
  count: 166 (≤200).
- **Sentence-level hardening (W1–W5)**: scope limited to the single-host,
  four-label kernel task; ρ=0 zero added value framed as a tautological
  ceiling by construction; reliance kept inconclusive (never "no reliance");
  anchoring caveat added with the blind non-author majority as the independent
  check; §5.6 gate out-of-sample sources clarified (LLM-checked in-sample,
  author blind reading out-of-sample, two self-identified non-author returns).
- **Editorial (W6/review)**: Table 2 caption legend for A/B/C/D and n/e; hosted
  model run dates (2026-09-27; local 2026-09-26--27) in §4; misstated vs.
  overstated re-defined next to Table 3; third-annotator S06 extra flag and
  single-author repair reading stated in §5.6; table titles updated to
  LLM-checked where needed.
- **Table 52/53 collision gone**: Table 52 (surface forms), Table 53 (LLM
  (Claude) check of the 60-item sample, not human annotation) and Table 54
  (proxy calibration) are distinct captions; Appendix V keeps its regular
  tables at 69–70 and W at 71–72; V.1/V.2 remain.
- **Alon et al. (2026)** title reads **"Faithful Serum"**; "Faithfulness Serum"
  no longer occurs in the PDF.
- **`arr-submission-form.md`**: title synced with `000-title.tex`; plain-text
  abstract synced with the new `005-abstract.tex`; AAAI-27 dual-submission
  check status noted (forum `VpqIKVYuDM` still linked, no withdrawal/decision
  confirmation stored in the repo — authors must confirm before uploading).
- **Page limit kept**: prose-only trims in `050-results.tex`,
  `060-discussion.tex` and `010-introduction.tex` (no numbers, claims or data
  changed) keep the Conclusion ending on p. 8 and Limitations starting at the
  top of p. 9.
- `scripts/check_pdf_anonymity.py` now recognises Tectonic's
  `xdvipdfmx` producer string and `-00'00'` UTC offset as anonymous/UTC.

## Verification (2026-12-30)

| Check | Result |
|---|---|
| Total pages | 102 |
| Body page limit | Conclusion ends p. 8; Limitations starts p. 9 |
| References | start p. 13; Appendix A starts p. 17 in the same PDF |
| Appendices | A–Z numbered and AA (cross-domain probe) present; all inputs of `110-appendix.tex` |
| Broken references | 0 (`??` count 0; 0 "undefined" in `main.log`) |
| Overfull boxes | 0 in `main.log` (499 underfull, no errors) |
| Table 52/53 | distinct (52 = surface forms; 53 = LLM (Claude) check, not human annotation; 54 = proxy calibration) |
| Bibliography | "Faithful Serum" present; "Faithfulness Serum" absent |
| Anonymity | `scripts/check_pdf_anonymity.py`: clean — 102 pages, 90 links, creator "LaTeX with hyperref", producer "xdvipdfmx (0.1)", creationDate UTC `D:20261229142239-00'00'`; header "Anonymous ACL submission"; empty title/author/subject/keywords |
| SHA-256 | `1df2529a08900cbcff7e92b048ce3e78ecb666106e83cc6724049e5ecebde7dc` |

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
  now synced word for word with `005-abstract.tex` (166 words).
- **No change** to any number, count, label, citation or statistical result;
  no new annotation or verification evidence was claimed.

## Before final upload (author-side checklist)

- [x] Single PDF includes all appendices A–AA; do not submit `appendix_moved.pdf`
      separately.
- [x] Rebuild carries the F1 LLM (Claude) provenance correction, the tightened
      abstract, the W1–W5 hardening, the editorial fixes, the Table 52/53 fix,
      Alon et al. "Faithful Serum" and the clarified abstract κ wording.
- [ ] **AAAI-27 dual-submission check (author-side, unconfirmed):** the ARR
      #410 record links the AAAI-27 OpenReview forum `VpqIKVYuDM` as an existing
      preprint, and the forum still appears on the author profile; no withdrawal
      or decision confirmation is in this repository. Confirm before upload that
      the AAAI-27 submission is no longer under review (withdrawn or decided).
- [x] Re-check the Responsible NLP checklist and the OpenReview form fields; use
      the synced title/abstract in `paper/arr-submission-form.md` (done
      2026-12-30: checklist rewritten and synced; abstract word-for-word synced,
      166 words).
- [ ] (Open limits, not source edits) Independent non-author labels for the
      unseen / Task B / repair items; an independent pre-registered test of
      decision value on another host, workload or larger label set;
      citation–claim support precision/recall.
- [ ] Upload only `paper/main.pdf` as the paper PDF (plus, if desired, the
      anonymized supplementary ZIP for code/data).

## Legacy files

`paper/110-appendix-slim.tex` is still generated by `make_slim_appendix.py` for
review convenience and is not used by `main.tex`. `paper/appendix_moved/` and
its `appendix_moved.pdf` (52 pp.) are legacy review-convenience files; do not
submit them as the appendix.
