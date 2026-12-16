# Reference check (2026-10-14)

All 67 entries of `reference-data.bib` (66 cited) were compared with their
official records by `scripts/check_references.py`: title, author surnames, year,
pages and venue against the ACL Anthology BibTeX (19 entries), Crossref (DOIs),
the arXiv API (preprints and model reports), OpenReview (ICLR, ICML and NeurIPS
papers linked through arXiv) and publisher landing pages (NeurIPS, PMLR, model
cards, kernel documentation). Every entry exists and every cited venue was
confirmed.

## Corrections made

| Entry | Problem | Fix |
|---|---|---|
| Herodotou2020Survey | year 2020; ACM CSUR 53(2) is the March 2021 issue (online April 2020) | year 2021 |
| Lin2025TuneAgent | "(first released as OS-R1)" inside the title | official arXiv title; the earlier name moved to the note |
| Ji2023HallucinationSurvey | no volume or pages; arXiv link | ACM CSUR 55(12):1-38, DOI link |
| Rashkin2023AIS | no pages; arXiv link | Computational Linguistics 49(4):777-840, Anthology link |
| Gao2023ALCE, Min2023FActScore | no pages; arXiv links | EMNLP 2023 pages 6465-6488 and 12076-12100, Anthology links |
| Shi2023Distracted, Mohri2024ConformalFactuality | no volume or pages; arXiv links | PMLR 202:31210-31227 and 235:36029-36047, PMLR links |
| Gibbs2021ACI | no pages | 1660-1672 (NeurIPS proceedings record) |
| Turpin2023Unfaithful | no volume | volume 36 |
| Snoek2012BO, Geifman2017Selective | page numbers not in the official NeurIPS records | pages removed; Geifman link updated to the current proceedings page |

## Flags checked and left as they are

- VanAken2017OtterTune, Bohnet2022AttributedQA: name particles ("Van Aken",
  "Baldini Soares") match the records.
- Qwen2024Qwen25, DeepSeek2025V32: cited with the team author, as the reports
  ask.
- Wang2023SelfConsistency, Kuhn2023SemanticUncertainty (ICLR 2023),
  Chen2020TabFact (ICLR 2020), Quach2024ConformalLM (ICLR 2024): confirmed on
  OpenReview by hand; the script's search returned the CoRR copy first.
- Herodotou2020Survey pages "43:1--43:37": ACM's article-number form of
  Crossref's 1-37.

## Re-run 2026-10-20 (pre-submission)

`refcheck.py` was run against the official records (ACL Anthology, Crossref,
arXiv, OpenReview and landing pages) for all 67 bib entries, 66 of them cited.
57 cited entries match exactly. The 9 flagged entries are the cases already
resolved above: name particles (Van Aken, Baldini Soares), team authors (Qwen,
DeepSeek-AI), ACM article-number pages (Herodotou), and ICLR papers whose
accepted OpenReview record the API search does not return (Wang 2023, Kuhn
2023, Chen 2020, Quach 2024; confirmed earlier on the venue pages). No new
discrepancy was found. LinuxVM is not cited, so it does not appear in the
bibliography.

## Added 2026-10-23

- Wallat2025Correctness: Crossref record 10.1145/3731120.3744592 (ICTIR 2025,
  pages 22-32; arXiv 2412.18004). Title, year and pages match; the only flag is
  the "de Rijke" surname particle.

## Re-run 2026-10-23 (final pre-submission)

All 68 bib entries (67 cited) were checked against their official records.
57 cited entries match exactly. The 10 flagged entries are the cases already
resolved above, and no new discrepancy was found:
- name particles: Van Aken, Baldini Soares, de Rijke;
- team authors: Qwen, DeepSeek-AI;
- ACM article-number pages: Herodotou;
- ICLR papers whose accepted record the OpenReview API search misses: Wang
  2023, Kuhn 2023, Chen 2020, Quach 2024.

## Re-run 2026-10-25 (after the restructure)

The cited set is unchanged (67 entries). The re-run gives the same result: 57
cited entries match exactly, and the same 10 known, resolved flags appear. No
new discrepancy.

## Re-run 2026-10-25 (second)

Same result as the previous run: 57 cited entries match exactly, and the same
10 known, resolved flags appear (identical details). No new discrepancy.

## Re-run 2026-12-04

All 67 cited entries were checked again against their official records. 58
match exactly; Wallat2025Correctness now matches including the "de Rijke"
particle. The 9 flags are the known, resolved cases (name particles Van Aken
and Baldini Soares; team authors Qwen and DeepSeek-AI; Herodotou's ACM
article-number pages; the ICLR papers Wang 2023, Kuhn 2023, Chen 2020 and
Quach 2024 whose accepted record the API search misses). No new discrepancy.

## Re-run 2026-12-13

All 68 bib entries (67 cited; LinuxVM is not cited) were checked again against
the ACL Anthology, Crossref, arXiv, OpenReview and publisher pages with
`scripts/check_references.py`. 58 match exactly (including the uncited one) and
the 10 flagged entries are the known, resolved cases: name particles (Van Aken,
Baldini Soares, de Rijke), team authors (Qwen, DeepSeek-AI), ACM article-number
pages (Herodotou), and ICLR papers whose accepted record the OpenReview API
search misses (Wang 2023, Kuhn 2023, Chen 2020, Quach 2024). No new discrepancy.
ARR lists fabricated citations as a desk-reject reason, so this check is kept
in the pre-submission routine.


## Re-run 2026-12-16 (commit cc089f8)
`scripts/check_references.py paper/reference-data.bib`: 68 entries, 56 OK, 12 flagged. No missing or wrong record.
- Benign, as before: name particles (Van Aken, Baldini Soares, de Rijke in Wallat2025), team authors (Qwen2024Qwen25, DeepSeek2025V32), ACM page format (Herodotou2020Survey: 43:1-43:37 vs 1-37), four ICLR papers that the OpenReview search does not return (Wang2023SelfConsistency, Kuhn2023SemanticUncertainty, Chen2020TabFact, and Quach2024ConformalLM, whose OpenReview venue is listed as CoRR 2023).
- Crossref returned 429 (rate limit) for Barber2023Beyond, Bifet2007ADWIN and VanAken2017OtterTune in this run. Looked up by DOI directly afterwards: title, authors, pages, venue and year all match the bib entries.

## Final check 2026-12-16 (before merging to main)

Independent pass over `reference-data.bib` at commit d9e1e3b, complementary to the
run recorded above:

- Structure: 68 entries, 67 cited (`LinuxVM` is not cited), no duplicate keys, no
  duplicate titles, required fields present for every entry type, and every entry
  carries a URL in `note={\refurl{...}}`.
- Cross-references: `pdflatex` + `bibtex` resolve all 67 cited keys with no
  undefined citation or reference.
- Links: of the 68 URLs, 59 answered HTTP 200 to a direct request. The other 9 are
  `doi.org` links whose publishers reject automated HEAD requests (403), so each
  DOI was resolved through `api.crossref.org` instead: all 12 DOI references in the
  bib resolve, with titles and years matching the entries (including
  Herodotou2020Survey = 2021 and Wallat2025Correctness = 2025). No dead or invented
  reference was found.
