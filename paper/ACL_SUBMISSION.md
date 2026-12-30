# ACL 2027 / ARR submission notes — single-PDF build (rebuilt 2026-12-30, F1 provenance + hardening pass)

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
- Rebuilt `paper/main.pdf`: **102 pages, 729,979 bytes, SHA-256
  `9b8b0670549a726f381df4a4b78277249d65e8ee52804e5124ab4682e5d1e4b3`**.

## What this rebuild contains

- **Single PDF with all appendices A–AA** (no separate appendix PDF needed).
- **F1 provenance correction (2026-12-30)**: the completed 60-item variant blind
  sheet `paper/annotation-variant-blind/variant-blind-60-completed.csv` was
  filled by an AI assistant (Claude, claude.ai chat, 2026-12-20), not a human
  annotator. Every claim that reported it as human/blind-annotator evidence
  (body §5.3/§5.5/§5.6, Tables 6/53, Appendices S.1/S.2/N/U/X/headline/provenance,
  Ethics, Use of AI, Limitations, README/DATA_CARD/ARTIFACTS) now calls it an
  **LLM (Claude) check, not human annotation**; pooled 125-item wording is
  relabelled as 60 LLM-checked + 27 Task B + 38 unseen. The two 42-minute
  non-author returns and the three blind non-author annotators keep their
  existing provenance caveats (self-identified volunteers, unverified
  identities/qualifications, non-author status by author confirmation).
- **W3/W6 abstract tightened** (`005-abstract.tex`): leads with the single-host
  findings and drops the +17.0%/+10.2% table-relative figures; the post-hoc
  second host is labelled exploratory and reported only against the equally
  informed retrieval-mean control (+3.9%, 95% CI −6.0 to +13.8). Abstract word
  count: 170 (≤200).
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
| Body page limit | Conclusion ends p. 8 (line 663); Limitations starts p. 9 (line 664) |
| References | start p. 13; Appendix A starts p. 17 in the same PDF |
| Appendices | A–Z numbered and AA (cross-domain probe) present; all inputs of `110-appendix.tex` |
| Broken references | 0 (`??` count 0; 0 "undefined" in `main.log`) |
| Overfull boxes | 0 in `main.log` (498 underfull, no errors) |
| Table 52/53 | distinct (52 = surface forms; 53 = LLM (Claude) check, not human annotation; 54 = proxy calibration) |
| Bibliography | "Faithful Serum" present; "Faithfulness Serum" absent |
| Anonymity | `scripts/check_pdf_anonymity.py`: clean — 102 pages, 90 links, creator "LaTeX with hyperref", producer "xdvipdfmx (0.1)", creationDate UTC `D:20261229142239-00'00'`; header "Anonymous ACL submission"; empty title/author/subject/keywords |
| SHA-256 | `9b8b0670549a726f381df4a4b78277249d65e8ee52804e5124ab4682e5d1e4b3` |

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
- [ ] Re-check the Responsible NLP checklist and the OpenReview form fields; use
      the synced title/abstract in `paper/arr-submission-form.md`.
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
