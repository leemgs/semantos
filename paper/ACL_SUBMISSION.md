# ACL 2027 / ARR submission notes — single-PDF requirement and merge checklist

## ARR requirement (read first)

- ARR's author guidance ("Authors Beware: Common Submission Problems") requires
  Limitations, Ethical considerations, References and **all appendices to be
  inside the single paper PDF**. A separate appendix PDF is not allowed;
  reviewers are not required to read supplementary files.
- The current repository has a split build kept for review convenience:
  `main.pdf` (48 pages as tracked) is built from `110-appendix-slim.tex`
  (the kept appendices only), and `appendix_moved/appendix_moved.pdf`
  (53 pages) holds appendices B, M, N, O, S, T, U, X, Y and Z.
- **Merge before final upload.** The full-length single source of truth is
  `paper/110-appendix.tex` (all appendices A–AA, with the same letters and
  table numbers). Point `main.tex` at `110-appendix.tex` in place of
  `110-appendix-slim.tex`, rebuild, and submit only that single PDF. Do not
  leave appendix content only in a separate `appendix_moved.pdf` inside the
  supplementary ZIP.

## Source-level fixes in this commit (need a LaTeX rebuild to appear in the PDFs)

- `paper/110-appendix.tex` + `paper/appendix_moved/manifest.json`: fixed the
  Table 52 / Table 53 numbering collision. Kept appendix V was not receiving
  its counter reset because the manifest key still said
  "One Returned Response" while the section title is now
  "Two Returned Responses". With the key fixed the reset applies, and a
  compensating `\addtocounter{table}{-1}` after the V.2 table keeps V's two
  regular tables at 69–70 and W at 71–72 (full-length numbering), matching
  `appendix_moved.pdf` (S5 = 51–54, T = 55–56, U = 57–68, X = 73–76,
  Y = 77–79, Z = 80–90). `110-appendix-slim.tex` was regenerated with
  `python3 make_slim_appendix.py` and `--check` passes. The tracked PDFs still
  show the old 52/53 numbers until rebuilt.
- `paper/reference-data.bib` (and its `appendix_moved/reference-data.bib`
  copy): the Alon et al. 2026 title is `Faithful Serum` (the tracked `main.pdf`
  still displays the old `Faithfulness Serum` typo because it predates the
  fix; rebuild to pick it up).
- `paper/030-testbed.tex`: the main-text pointer to the appendix decision-path
  figure now reads "Appendix Figure 2" instead of an unexplained "Figure 2".
- `paper/005-abstract.tex` and main-body framing edits: ρ=0 zero added value
  framed as a tautological ceiling by construction; W100-j7 calibrated as a
  post-failure pre-locked amendment (1/24 candidates, n=5 answers/model, no
  human labels, CI crossing zero vs retrieval-mean); reliance power limitations
  foregrounded; valid citation IDs labelled schema-enforced (Appendix C);
  Propositions 2, 4 and 5 framed as definitional decompositions; §5.6/§6
  distinguish single-reader author checks and the unverified rapid-return
  2-rater kit from independent expert validation, and note that the
  432-statement/24-paraphrase benchmark was built after the paraphrase family
  was known.
- `paper/README.txt`, `README.md`, and `paper/arr-submission-form.md` updated
  to point here and to sync the plain-text abstract.

## Environment constraint

- `pdflatex`/`bibtex` are **not installed** in the environment where these
  source edits were made, so **no PDF binary was rebuilt in this commit**.
  The tracked `main.pdf` and `appendix_moved/appendix_moved.pdf` still reflect
  the previous build.
- Rebuild commands:
  - `cd paper && make` (or `pdflatex main && bibtex main && pdflatex main && pdflatex main`)
  - `cd paper/appendix_moved && pdflatex appendix_moved && bibtex appendix_moved && pdflatex appendix_moved && pdflatex appendix_moved` (only if the split build is kept for review)
- After rebuilding, run `make check` (overfull boxes, undefined references,
  PDF anonymity) and manually confirm: the body ends on page 8 (Limitations
  starts on page 9); V's regular tables are 69–70 and W is 71–72 (no 52/53
  collision with the moved appendix); the reference list reads "Faithful
  Serum".

## Before final upload (author-side checklist)

- [ ] Merge `110-appendix.tex` into the single `main.tex` build; rebuild and
      verify page count and cross-references.
- [ ] Remove / do not submit the separate `appendix_moved.pdf`.
- [ ] Rebuild PDFs so the bibliography typo and table-number fixes appear.
- [ ] Re-check the Responsible NLP checklist and OpenReview form fields; the
      plain-text abstract in `paper/arr-submission-form.md` mirrors
      `paper/005-abstract.tex`.
- [ ] (Open limits, not source edits) Independent non-author labels for the
      unseen / Task B / repair items; an independent pre-registered test of
      decision value on another host, workload or larger label set;
      citation–claim support precision/recall.
