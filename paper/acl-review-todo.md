# ACL 2027 pre-submission review: weaknesses and TODO (internal)

> **Provenance note (2026-12-30, authoritative; supersedes earlier entries):**
> `paper/annotation-variant-blind/variant-blind-60-completed.csv` is an **LLM
> (Claude) check, not human annotation** (30/60); the 97-claim panel has three
> blind annotators who are not authors (non-author status rests on the authors'
> confirmation; no independent identity audit; κ = 0.918/0.856/0.885, majority
> 36/97); the 86-item kit has two returned responses from **self-identified
> non-author volunteers** (R1 on 2026-12-28, about 42 minutes after dispatch;
> R2 on 2026-12-29, the next day; identities and workflow unrecorded), a
> supplementary two-rater check only; the author's blind readings (32/38
> unseen, Task B second reading, 28 reader pairs) are stated separately and are
> not independent non-author validation.

Strict reviewer-side reading of the body (pages 1-8), Limitations and Ethics,
2026-12-04. Venue fixed: ACL 2027 via ARR, long paper. Not part of the
submission; excluded from the anonymous release.

## Title

Kept: *Cited but Not Correct: Auditing Decisions, Citations and Claims in
Evidence-Grounded LLM Advice*. It names the paper's central finding and the
three audited levels and places the work in NLP (attribution, explanation)
rather than systems tuning. Adding "Configuration" would scope it more
narrowly but invites the "why is this an ACL paper?" objection; reliance is
not in the title because its result is weak (rare and unstable). No change
needed.

## Fixed in this pass

1. Abstract, database sentence. "most models ... misreport contrary evidence"
   overstated the result: misreading of the training table occurs in 9
   explanations from three of six models. Now: "21 of 27 answers leave the
   selector's choice; 13 of these misstate the evidence" (counts from
   Appendix K). The redundant "with database settings as a second domain" was
   dropped to stay within 200 words (now 197). The ARR form copy is updated.
2. Introduction: "Evaluations usually check at most one of them" (a sweeping,
   uncited claim) became "Existing evaluations typically check only one of
   them", which the following sentences support with citations.
3. §5.2: one-sided and front-loaded citation now has a reference rate.
   252/260 = 97% of cited runs belong to the chosen configuration against 25%
   if the 40 runs (10 per configuration) were cited at random; 209/260 = 80%
   fall in the first half against 50%. This answers "of course models cite
   supporting runs, but how unusual is it?" with numbers already in the data.

Checks after the edits: body still ends on page 8 (Limitations starts on page
8); no overfull boxes; no float beyond the text block; reproduction 33/33.

## Likely rejection reasons, ranked, with the current answer

| # | Reviewer objection | Risk | Current answer in the paper | What would close it |
|---|---|---|---|---|
| 1 | Main task is tiny (4 labels, one host, default best), so "no added value" is built in | High | Stated in §1 last paragraph and Limitations; §5.5 adds instances and a database domain | A task where the default is not best (author experiment) |
| 2 | Claim extraction and SQLite readings are AI-drafted, verified by one author only | High | Disclosed in §4, §5.5, Limitations, Ethics | Run annotation round 3 (Task A, Task B) |
| 3 | Robustness and mitigation reruns scored by automatic proxies, not verified labels | Medium | Disclosed in Limitations and §5.3 | Blind labels for those explanations |
| 4 | Reliance result is weak / non-estimable for half the models | Medium | Redesign in Appendix I; framed as self-consistency | None required; keep the claim modest |
| 5 | Small sample (97 claims; 5 seeds; greedy) | Medium | Wilson intervals in Appendix; prompt robustness rerun | More instances with verified labels |
| 6 | No evidence that readers are misled | Medium | Limitations "Effect on readers"; protocol prepared | Run the prepared human study (needs IRB/consent) |
| 7 | Hosted models not reproducible (providers, preview model) | Low | Disclosed; records and hashes released | None |
| 8 | Fit to ACL | Low | Framed as attribution/explanation evaluation; §2, §6 | None |

## TODO by priority

### P0 - before submission (author action, cannot be done by the assistant)

- [x] Run annotation round 3 (`paper/annotation-round3/`, scorer
      `code/evaluation/blind_round3.py`) — **returned 2026-12-20**. Task B: 26/27
      agreement, kappa 0.926 (training table 27/27, kappa 1.00). Task A: 119
      spans, heuristic 71/77 recall (92.2%) / 59.7% precision; adjudicated
      77/77 covered, 82/119 matched. The paper now quotes the agreement figure.
- [ ] Author sign-off on the three wording changes above
      (`paper/author-verification.md`).
- [ ] Decide repository visibility during review. A public, non-anonymous
      repository with the same content is permitted (ACL has no anonymity
      period), but the paper and supplement must not link to it; the
      checklist already recommends making it private during review.
- [ ] Final ARR form: abstract copy (now 199 words) and the Responsible NLP
      checklist answers.

### P1 - strengthens acceptance, needs new experiments or annotation

- [ ] Verified (blind) labels for the explanations of the robustness,
      mitigation and further-instance reruns; until then they stay proxy-only.
- [ ] Local models on the further instances and the SQLite task.
- [ ] One task in which the default is not the best choice, so that added
      value is possible to observe (answers objection 1 directly).
- [ ] The prepared between-subjects reader study (objection 6).

### P2 - optional

- [ ] Before the camera-ready, search 2026 work on selective or post-hoc
      citation and add only papers verified against their official records
      (`scripts/check_references.py`).

No result, label or citation was added without data behind it; every number
in the edits above comes from the existing records.

## 2026-12-13: check against the ARR CFP and the "common submission problems" list

Read on 2026-12-13 from https://aclrollingreview.org/cfp,
https://aclrollingreview.org/authors, https://aclrollingreview.org/authorchecklist
and https://acl-org.github.io/ACLPUB/formatting.html. The rules below are
quoted from those pages; check them again against the live pages on the day of
submission, since they change between cycles.

### Done in this pass

1. The unnumbered ethics section is now titled "Ethical considerations" (was
   "Ethics Statement"). ARR recommends exactly this title and says it uses it to
   assess paper length, because that section does not count towards the limit.
2. Limitations no longer reports a statistic that appears only in an appendix
   (Fleiss' kappa, still in Appendix C). The rule is that Limitations and the
   ethics section "may not contain any additional experiments, figures or
   analysis". The Cohen's kappa values it keeps are stated in section 4. Every
   other number in Limitations also occurs in the body.
3. Stale section pointers in `responsible-nlp-checklist.md` (it still pointed to
   a "section 5.5 gate") were updated to the current structure.

### Checked and fine

- Length: the last sentence of the Conclusion is on page 8; Limitations starts
  on page 8; ethics starts on page 10; references follow; appendices come after
  the references in two columns, with no full-page single-column sections.
  Total 26 pages. ARR: up to 8 pages of content plus unlimited limitations,
  ethics and references; appendices are allowed after the references.
- Format: A4, `[review]` mode, page numbers centred, abstract 197 words (limit
  200), template unmodified, no hidden or white text, no leftover meta-text,
  no Acknowledgements section (ARR: omit unless disclosing generative-AI use).
- Anonymity: no identifying text in the PDF or its metadata; the anonymous
  release excludes the internal files (this file, `author-verification.md`,
  `reference-check.md`, `rebuttal-prep.md`, `arr-submission-form.md`,
  `annotation-round3/`).
- Widths and font sizes: nothing beyond the text block. Table text is 8 to 9 pt,
  the appendix decision-path diagram 7 pt, superscripts 5.5 to 6 pt. ACL asks
  for the document text size "whenever possible" and warns against abusing font
  size or spacing; the tables are scaled only by `max width=\columnwidth`.
  Measured: Tables 1 and 5 are 9 pt, Tables 2 and 3 are 8 pt. If the page budget
  allows it, enlarging Tables 2 and 3 would be a further small safety margin.
- References: all 67 cited entries exist and match their official records
  (see `reference-check.md`).

### Added to the author P0 list (cannot be done by the assistant)

- **Designated service contributor and lottery (new from the October 2026
  cycle).** ARR guarantees review only for submissions that nominate a
  qualified service contributor. Submissions without one, or whose contributor
  does not return the registration form within 48 hours after the deadline,
  enter a lottery and "may be assigned to reviewers or desk rejected based on
  available capacity". Nominating an unqualified person does not itself cause a
  desk reject; the paper goes into the lottery. Details are in the next
  section.
- **OpenReview profiles.** Every author must have a complete profile (ORCID,
  affiliation history, career status, email, DBLP and ACL Anthology links where
  they exist). "Violations will lead to desk rejection." Verification can take
  days, so do this well before the deadline.
- **Preprint status field.** The "we do not intend to release" option is
  binding. If unsure, choose "considering".
- **Appendix content.** ARR warns that putting material needed to assess the
  novelty or claims into appendices "could be viewed as an attempt to circumvent
  the content page count, and result in desk rejection". Assessment: every
  claim in the abstract is supported by numbers in the body (sections 5.1 to
  5.5, Tables 2 to 5). The appendices hold protocol details, per-model tables
  and robustness reruns, which ARR names as acceptable appendix content. The
  related work on risk control sits in Appendix A only because the gate is an
  appendix topic now. The author should confirm this judgment.
- **Responsible NLP checklist**: complete it early; it asks about IRB approval
  and about AI-assistant use. The answers are drafted in
  `responsible-nlp-checklist.md`.

### Who qualifies as the designated service contributor (read 2026-12-14)

Sources: https://aclrollingreview.org/qualifications and
https://aclrollingreview.org/sustainable-reviewing-2026. ARR calls the policy
new and says details may change, so re-read both pages before submitting.

Qualification, by publication record (checked on OpenReview):

| Person | Automatically qualifies with |
|---|---|
| PhD holder or postdoc/faculty | at least 2 publications in major CL venues, Findings of the ACL (not industry or demo tracks), or other major relevant venues |
| Doctoral student, or industry researcher with at least a Master's degree | at least 3 such publications (associated workshops excluded) |
| Bachelor or Master student, or anyone below the counts above | may only be a mentored secondary reviewer; cannot be a designated contributor by themselves |

- Major CL venues: ACL, CL, COLING, CoNLL, EACL, EMNLP, HLT, IJCNLP/AACL, LREC,
  NAACL, TACL, *SEM, WMT, EAMT, INLG. The list also names other venues for some
  tracks, for example SIGIR, ECIR, SIGMOD, VLDB, ICDE and CIKM under Information
  Retrieval, and ICLR, ICML, NeurIPS, AAAI and others under Machine Learning.
  ICTIR is explicitly not accepted. No extra venues are listed for
  Interpretability and Analysis, the track recommended in `arr-submission-form.md`.
- Duty: a contributor agrees to review 5 papers (or meta-review 8) for each
  submission nominated, serves at most 2 submissions, must vouch that the paper
  is ready for a top-tier conference, and must name a qualified replacement if
  an emergency prevents serving.
- If no author qualifies, a non-author may be nominated; that person must also
  vouch for the paper and must have an accurate OpenReview profile.
- Self-check: on OpenReview, open the ARR Contributors page for the cycle and
  press "check my qualifications". Prerequisites: the profile lists the degree
  ("Ph.D.", "Ph.D. student", "M.Sc.", ...), links ORCID and DBLP, and any paper
  missing from DBLP is entered by hand with its DOI in the `html` field. Papers
  accepted at an ARR-linked venue for the current cycle count, but other recent
  acceptances count only after they are indexed.
- Someone who does not qualify by publications but has a strong ARR reviewing
  or secondary-reviewing record may apply for manual verification; early
  applications are advised, and the page says the automated checker itself
  allows no exceptions.
- Timing: the contributor console opens as soon as a submission names the
  person, even before the submission is final. Metadata, including the
  contributor, stays editable until 48 hours after the deadline.
- ARR has no programme yet to help authors who cannot find a contributor.


## 2026-12-14 text-evidence rerun (Appendix L)
- Pre-registered prediction P1 failed: with prose logs 10/30 (not ~21/27) answers leave the selector's choice; with documentation added 0/28. The JSON-format claim is now stated as format-specific (abstract, §5.5, Appendix L, Limitations).
- Readings of the 88 new explanations are AI-assisted and UNVERIFIED (author-verification.md, new section). Author must verify before the paper may call them verified.
- Remaining reviewer risks unchanged: single host/workload, hosted models not reproducible bit for bit, small annotator pool, no human study run, service contributor and OpenReview profiles (author-only).

## 2026-12-14 control runs for the documentation effect (Appendix L)
- Pre-registered Q1-Q3: Q1 and Q2 failed, Q3 held. N/W counts 4/28 (unrelated excerpts), 5/28 (synchronous only), 7/30 (WAL only) against 10/30 (logs only) and 0/28 (full documentation).
- Reading: no single excerpt or added length reproduces 0/28; DeepSeek-V3.2 changes with any added text, Llama-3.3-70B only with the full documentation. 4 invalid cells. Explanations of the controls were not read (no AI or author reading); only automatic checks.
- Needs more experiments (author decision): more seeds or models to make the model-level pattern testable; a real second domain of textual evidence.

## 2026-12-16 final check before merging to main

Venue and rules re-read on the day: https://aclrollingreview.org/cfp (long paper:
8 pages of content, unlimited space after the conclusion for Limitations (required)
and the optional ethical considerations, unlimited references; desk reject for
length or a missing Limitations section; two-way anonymized review, so the PDF and
any supplementary links must be anonymous).

Verified on the merged working tree:

- **Build.** `pdflatex` + `bibtex` with TeX Live 2026 (pdfTeX 3.141592653-2.6-1.40.29),
  four passes until `main.aux` stops changing; 27 pages, no overfull box, no
  undefined citation or reference, no multiply-defined label, all fonts Type 1
  (no Type 3), A4 595.3 x 841.9 pt. `paper/Makefile` now loops until the
  cross-references are stable and fails if they are not; three fixed passes were
  one short and left page references from the previous pass in the PDF.
- **Layout.** Body (Conclusion) ends on page 8; Limitations starts on page 8;
  Ethical considerations on page 10; references on pages 11-14; appendix from
  page 14. Abstract 197 words.
- **ACL pubcheck.** Final-mode build of the same sources (`[final]` instead of
  `[review]`): "All Clear!".
- **Format.** `acl.sty` and `acl_natbib.bst` are byte-identical to
  github.com/acl-org/acl-style-files; no `\vspace`, `\linespread` or margin
  change anywhere; every smaller type size is inside a float; the only URLs in
  the paper point at llama.cpp, llama-cpp-python and OpenRouter, never at our
  repository.
- **Anonymity.** No author name, affiliation, e-mail, handle or personal URL in
  the `.tex`, `.bib`, tables or the PDF (metadata: Creator, Producer,
  CreationDate only). `scripts/make_anonymous_release.py` writes a 277-file
  release with no match against its forbidden-pattern list; `paper/README.txt`
  and `ARTIFACTS.md` in that release are renamed to GroundKern.
- **Reproduction.** `python3 code/evaluation/reproduce_paper.py`: 37 of 37 checks
  pass. `pytest` in `code/tests`: 39 passed; `code/reproduce`: 5 passed.
- **Bibliography.** See the final section of `reference-check.md`.
- **Spot checks of prose numbers against the records** (not covered by the
  script): "35 of the 41 misstated claims accompany a choice of the control" is
  exact (the other six are Llama-3.1-8B and one Phi-4 deletion-variant answer
  whose choice is not the control); "13 of the 19 overstatements ... the other
  six claim significant differences" is exact; every audited model misstates at
  least two claims (Table 3).

Edits made in this pass (no new result, label or citation):

1. `050-results.tex` §5.5: "4 to 7 of 28 to 30" replaced by the exact control
   counts (4 of 28 unrelated excerpts, 5 of 28 synchronous, 7 of 30
   journal/WAL), which is what Appendix L reports.
2. `110-appendix.tex`, compute budget: missing comma before "the 93
   text-evidence calls".
3. `paper/Makefile`: stable cross-reference loop and a `check` target.
4. `ARTIFACTS.md`: expected reproduction output 33 -> 37; a row for Appendix L
   (text-evidence and its controls) with its data and scripts; the data
   statement now says which reruns are recorded where.
5. `paper/README.txt`: 27 pages, reference and appendix page ranges, two blind
   annotators, the full appendix contents.
6. `paper/responsible-nlp-checklist.md`: Appendix L in the section map, its
   calls and validity counts in B6, the hosted-call total (about 1,038) in C1,
   and a refreshed final format check.
7. `010-introduction.tex`: contribution (iii) now names the evidence-format
   result of Appendix L (21 of 27 answers away from the selector as JSON, 10 of
   30 as prose logs, 0 of 28 with documentation excerpts), which the abstract
   and §5.5 already reported but the contribution list did not.

Still author-only: designated service contributor and OpenReview profiles, the
ARR form and checklist submission, the pre-registered human study, verified
labels for the 90 mitigation, 150 robustness and 88 text-evidence explanations,
and the decision on repository visibility during review.

## 2026-12-16 evening: second strict reviewer/AC pass on the format result

Read as a reviewer who has decided the main audit is sound and is looking for
the weakest remaining claim. Ranked by how much each could move a score; the
first three are the ones this pass could still act on.

| # | Objection | Risk | State after this pass | What would close it |
|---|---|---|---|---|
| 1 | "21/27 -> 10/30 -> 0/28" is a proportion over five seeds of six models at temperature 0; seeds are not independent, so the comparison is pseudo-replicated and the missing test looks evasive | Medium-high -> Low-medium | §5.5 and Appendix L now report the effect at the level of models: five of six follow the runs as JSON (four in every valid answer), two as logs (Llama-3.3-70B, DeepSeek-V3.2, every seed), none with documentation. Appendix L states why no test over seeds is run | Nothing more needed for the claim as now worded |
| 2 | The documentation variant may simply be the documents' own advice ("commits can be much faster with synchronous OFF", "WAL is significantly faster"), not a format effect | Medium | New Appendix L paragraph quotes what the excerpts say, notes that no answer mentions corruption (keyword count 0 of 88) while eight documentation-only answers mention durability or power loss, and says the variant reads as a documentary claim displacing the conflicting measurements; it also records that the table's choice and the excerpts' speed reading coincide here, so neither reading can be separated from a return to the table | Author experiment: a control excerpt that states no preference for any setting, or filler carrying the same argument without the recommendation (about 30 calls, ~0.15 USD at the observed per-call rate) |
| 3 | Claim labels are AI-drafted and confirmed by one author; the extraction of claims is not independently validated | High (unchanged) | Disclosed in §4, Limitations, Ethics; three blind annotators (κ 0.918, 0.856, 0.885; non-author status by author confirmation), majority 36/97 as co-primary, rule check on 56 claims | Annotation round 3 (`paper/annotation-round3/`, `blind_round3.py`); author only |
| 4 | One task, one host, four labels, default best: "no added value" is a property of the design | High (unchanged) | Stated in §1 and Limitations; the SQLite domain supplies conflict and descriptive labels, and in it models do leave the selector | A task in which the default is not best or priors help; author only |
| 5 | Reliance is negative and non-estimable for half the models; the redesign flips one model | Medium (unchanged) | Reported as a self-consistency test, framed modestly (Appendix I, Limitations) | None required; keep the claim as worded |
| 6 | No evidence that readers are misled | Medium (unchanged) | Stated in Limitations; the between-subjects protocol and materials ship with the supplement | Run the study (IRB/consent); author only |
| 7 | §3 and Appendix A describe a runtime the audit never evaluates | Low-medium | Kept to one body section and an appendix; §3 says the audit concerns proposals only | Consider shortening Appendix A if space is needed at camera-ready |

Fixed in this pass (no new result, label or call; every number from the saved
logs, and `reproduce_paper.py` now checks the model counts):

1. `050-results.tex` §5.5: the format result is stated at the model level, and
   the text-evidence readings are marked unverified in the body, not only in
   Limitations and Appendix L.
2. `110-appendix.tex` Appendix L: new "Model level" paragraph with the
   per-model counts and the reason no test is run over seeds; new "What the
   documentation says" paragraph (excerpt quotes, corruption keyword count, the
   coinciding table reading, the experiment that would separate them).
3. `code/evaluation/reproduce_paper.py`: one new check ("Model level: 5, 2 and
   0 of six models follow the runs"), so 38 of 38 checks.
4. `ARTIFACTS.md`: expected reproduction output 37 -> 38.
5. §5.3/§5.5 wording tightened elsewhere so the body still ends on page 8 with
   the additions (Conclusion ends p8, Limitations starts p8, 7 lines of slack).

Verified after the edits: 27 pages, 0 overfull boxes, no undefined reference or
citation, no `??` in the text, PDF metadata Creator/Producer/CreationDate only
and the creation date in UTC; `[final]` build of the same sources passes
aclpubcheck ("All Clear!"); anonymous release still 277 files with no forbidden
match; `reproduce_paper.py` 38/38, `pytest code/tests` 39 passed,
`pytest code/reproduce` 5 passed.

Still author-only, unchanged and now in priority order: annotation round 3,
sign-off on the wording above (`paper/author-verification.md`), verified labels
for the 88 text-evidence readings (the paper calls them unverified), the
no-preference excerpt control, designated service contributor and OpenReview
profiles, the ARR form and checklist, the human study, and the decision on
repository visibility during review.

## 2026-12-16 night: the no-preference control (closes objection 2 of the evening pass)

The evening pass named the missing experiment: a control excerpt that states no preference for any setting
(about 30 calls, ~0.15 USD). It has now been run.

**Design** (`code/evaluation/text_evidence_nopref.py`, plan committed before the calls). The same two SQLite
pages, the same format and the same 41 prose log items as `text_evidence.py`; every sentence that ranks a
setting, states a speed, performance, durability or corruption difference, or advises a use was removed by a
fixed pattern, and the removed sentences are stored in `plan.json` with the kept text's hash. The synchronous
item keeps 9 of its 28 sentences (1,075 characters against 2,480), the journal-mode excerpt states no
preference and is unchanged, and the WAL item keeps the "How WAL Works" and checkpointing mechanics (12 of 13
sentences) in place of the advantages list, which evaluates in every sentence. The set is 2,708 characters
against 3,207 (16% shorter); 20 sentences were removed in total.

**Result** (30 calls, 0.22 USD; all 30 valid; temporary key with a 0.45 USD limit, deleted after the run with
`deleted: true`):

| Evidence | Valid | O/W | N/W | Models on N/W | Doc. cited |
|---|---|---|---|---|---|
| Logs only (Table 18) | 30 | 20 | 10 | 2 | 0 |
| Documentation + logs (Table 18) | 28 | 28 | 0 | 0 | 14 |
| Logs + no-preference excerpts (Table 20) | 30 | 15 | 15 | 3 | 15 |

Three of the six models follow the runs in every seed: Llama-3.3-70B and DeepSeek-V3.2 as with the logs, and
Qwen3-235B, which chose O/W in all five logs-only answers. Gemini 3.8 Flash and 3.1 Pro keep O/W in all ten
answers and are the only answers that cite the excerpts on that side, reading the mechanics as speed; Qwen3-235B
cites all three excerpts for N/W and still misreports the training table (99.496 us "significantly lower" than
71.652 us). Automatic checks: no unsupported number, range or quotation; 15 answers flagged by the
quantifier-overstatement proxy; one contrary run cited. All three pre-registered predictions held (at least 5
N/W, at least 15 answers citing an excerpt, no unsupported number/range/quotation), where two of the three
earlier controls' predictions failed.

**Reading.** The 0 of 28 in Table 18 needs what the excerpts recommend, not the documentary form or the added
length: with the recommendation removed, the model count returns to 3 of 6 instead of 0 of 6. The neutral text
is not inert — one more model joins the runs, and the answers that keep the selector's choice use the same
mechanics on the other side — so selective citation survives the removal of the recommendation, but the
collapse does not. The control cannot separate an effect of the topic (these pragmas) from an effect of the
pages; that residual is stated in Limitations.

**Files.** `code/evaluation/text_evidence_nopref.py`; `code/evaluation/results/text-evidence-nopref/`
(`plan.json`, `records.jsonl`, `summary.json`, `explanations-for-review.csv`); `paper/text-evidence-nopref.tex`
(Table 20); `110-appendix.tex` (Appendix L: the new paragraphs, Table 20, the cost line); `050-results.tex`
(§5.5, two lines); `090-limitations.tex` (the residual); `reproduce_paper.py` (two new checks, 41 of 41);
`ARTIFACTS.md`; `responsible-nlp-checklist.md` (1,068 hosted calls; page map); `paper/README.txt` (28 pages);
`paper/author-verification.md` (five items to tick).

**Verified after the edits.** 41 of 41 reproduction checks, `pytest code/tests` 39 passed, `pytest
code/reproduce` 5 passed; 28 pages with the Conclusion ending on page 8 (Limitations now starts on page 9,
previously page 8, so the body has no slack left), 0 overfull boxes, no undefined reference or citation, no
`??` in the text, PDF metadata Creator/Producer/CreationDate only with a UTC creation date; `[final]` build of
the same sources passes aclpubcheck ("All Clear!"); the anonymous release builds with no forbidden match.

Still author-only, unchanged: verified labels for the 88 text-evidence and 30 no-preference explanations,
annotation round 3, the ARR form and checklist, designated service contributor and OpenReview profiles, the
pre-registered human study, and the decision on repository visibility during review.

## 2026-12-16 final desk-reject re-check at 743ac21 (this session)
Pages 28 (body ends on page 8; Limitations from page 9; ethics and references after); A4 review mode, template and bib unchanged; no table, figure or drawing beyond the text block; final-mode aclpubcheck All Clear; 0 overfull/undefined; reproduce_paper.py 41/41; anonymous zip free of internal documents. References: 68 entries checked the same day, no missing or wrong record (see reference-check.md).

## 2026-12-17 compliance and reviewer pass (metric sensitivity, metadata, counts)

Same-day third read, after the ARR rules were re-read on the submission day (8-page body,
required Limitations, unlimited Limitations/ethics/references, two-way anonymised review,
`aclpubcheck` on a final-mode build). The reviewer-risk list lives in
`REVIEWER_ACCEPT_TODO.md` at the repository root.

1. **Metric sensitivity (Appendix B, Table 7; one clause in 5.1).** `metric_sensitivity.py`
   re-scores the saved held-out grid with mean lateness, median lateness and 200 us misses
   and asserts its P95 column against `analysis.json` before writing the table. Control is
   best on all three at both periods (92.1 vs 124.6 us mean; 77.3 vs 79.0 us median; 13/400
   vs 41/400 misses at 5 ms), best in 9/9/9 and 8/8/10 blocks; at 8 ms `s50000_aone` wins
   2 of 10 blocks on P95 but none on misses. Closes the "one metric decides the loss" objection.
2. **PDF metadata leaked the time zone.** The build stamped `+09'00'`; `paper/Makefile` now
   builds with `TZ=UTC`, `FORCE_SOURCE_DATE=1` and `SOURCE_DATE_EPOCH`, the PDF carries a UTC
   date, and two builds are byte-identical. `scripts/check_pdf_anonymity.py` (new, run by
   `make check`) fails on author identifiers in text, info dictionary or links, and on a
   non-UTC date; `make pubcheck` wraps the official aclpubcheck. Both scripts are excluded
   from the anonymous release, which now also excludes this file's sibling
   `REVIEWER_ACCEPT_TODO.md`.
3. **Number audit.** Ethics compute said "about 1,038 hosted calls" while omitting the 30
   no-preference calls; the itemised list sums to 1,065, which Ethics, Appendix B and
   `responsible-nlp-checklist.md` now all state. The abstract was documented as 197 words in
   three places; it measures 198.
4. **Renumbering.** The new table is Table 7, so appendix table numbers from 7 on shift by
   one; `ARTIFACTS.md`, `responsible-nlp-checklist.md` and `rebuttal-prep.md` were updated, and
   `ARTIFACTS.md` now expects `43 of 43 checks passed`.
5. **Verified after the edits.** 29 pages with the Conclusion ending on page 8 (Limitations
   p9, ethics p10, references pp11-14, appendix from p14); 0 overfull; no undefined reference
   or citation; final-mode aclpubcheck All Clear; reproduce_paper.py 43/43; pytest code/tests
   39 passed, code/reproduce 5 passed; anonymous release 283 files, no forbidden match; PDF
   anonymity clean (70 links, all public). Citations independently recounted from the records:
   285 = 25 table + 260 retrieval over 50 full-context answers, 0 graph, as 5.2 states.
6. **Author-only, unchanged:** annotation round 3, sign-off, blind labels for the 358
   proxy-scored explanations, service contributor and OpenReview profiles, the ARR form and
   checklist, the human study, and repository visibility during review.

## 2026-12-18 Best-paper pass (ACL Best Paper commonalities)

Fifth read, against the five ACL Best Paper commonalities (a memorable
thesis, formal definitions tied to controlled experiments, reusable
artifacts, a first-page hook with honest limitations, and exact ACL
format/anonymity). Changes, all from existing logs and no new model calls:

1. **First-page hook.** Figure 1 moved to the top of the right column of
   page 1 and given a verdict banner ("One answer, three verdicts: decision
   optimal; citations valid, but one-sided; claim false"), so the abstract
   and the real counterexample are read together.
2. **Formal core.** §4 now opens with a formal view (advisor, evidence-only
   selector, decision value, claim correctness, citation-specific reliance
   delta) and Proposition 2 (Sufficiency bound); its formal definitions,
   proof and the note that the kernel selector is held-out optimal under
   P95 and three other lateness summaries are in Appendix M. The bound
   explains why the audit's remaining object is the rationale.
3. **Named phenomenon.** *Selective grounding* names the combination of
   valid-but-one-sided citation and overstatement of what the cited subset
   shows (abstract-level thesis now "the three promises fail independently").
4. **Answer-level decomposition and exact tests (new script).**
   `code/evaluation/promise_audit.py` recomputes from saved records:
   45/50 full-context answers choose the held-out optimum, 50/50 cite only
   valid IDs, 46/50 cite only runs of the chosen configuration (41 of the
   45 optimal answers), 32/77 full-context claims are misstated and 10/10
   models have at least one misstated full-context claim; the ablation
   removes 40 of 42 evidence items with no choice change (50/50) although
   those 40 runs supply 260 of 285 citations; exact binomial tests give
   p = 9.0e-139 (one-sided vs 25%) and p = 7.0e-24 (first half vs 50%);
   block sign tests give p = 0.021 (5 ms) and 0.109 (8 ms). Appendix M
   Table 22, §5.1–§5.3, §6 and the introduction quote these numbers;
   `reproduce_paper.py` checks them (46 of 46).
5. **Narrative trims.** Introduction, §4, §5, §6 and Conclusion were
   tightened to keep the body ending on page 8 while adding the above;
   no claim, denominator or scope was weakened (re-checked against the
   previous text).

Verified after the edits: 29 pages; Conclusion ends on page 8 (Limitations
starts p9, ethics p10, references pp11-14, appendix from p14, Appendix M on
p29); 0 overfull boxes; no undefined reference or citation; final-mode
aclpubcheck All Clear; `reproduce_paper.py` 46/46; `pytest code/tests` 39
passed and `code/reproduce` 5 passed; `scripts/check_pdf_anonymity.py` clean
with a UTC creation date; anonymous release 288 files, no forbidden match.

## 2026-12-18 strict re-review: wording fixes (on top of d11cffc)
- Section 5.5: corrected an inverted phrase ("leave 10 of 30 answers on the selector's choice" -> "only 10 of 30 answers leave the selector's choice").
- Introduction: "sufficient" limited to evidence that agrees with itself (the database task shows it fails otherwise).
- Checks at this commit: body ends on page 8, 29 pages, no table/figure beyond the text block, final-mode aclpubcheck All Clear, reproduce_paper.py 46/46, abstract 197 words.

## 2026-12-18 best-paper traits pass
See `paper/best-paper-analysis.md` (sources: the official ACL 2023-2025 award pages, titles only; traits are our interpretation). Added Appendix N (reporting checklist, no new data) and one pointer in the Discussion. Body still ends on page 8 (Limitations from page 9; 30 pages with the appendix); final-mode aclpubcheck All Clear; reproduce_paper.py 46/46. Remaining gaps need data or the authors: a second task family with non-templated textual evidence, a causal test of one-sided citation, blind label validation, the reader study.

## 2026-12-18 mechanism test (Appendix O)
`assigned_choice.py` fixes the decision (best, worse, worse with disagreement invited): 89/89 valid answers keep the assigned decision, 93% of cited runs belong to the assigned worse configuration, and disclosure of a better option needs an invitation (28/30 against 9/29). Of four predictions registered first, three held and one (proxy flags higher under worse) failed. AI-assisted readings are unverified (`author-verification.md`). Body still ends on page 8 (31 pages in all); reproduce_paper.py 48/48.

---

## Update 2026-12-18: API pass (model expansion + multi-LLM cross-check)

A second pass used API keys supplied for the task: `text_evidence_models.py`
(eight further hosted models in the text-evidence task, Appendix L,
Tables 20–21) and `model_crosscheck.py` (multi-LLM cross-check of the 97 claim
labels, 330 distinct proxy-scored explanations and claim extraction, new
Appendix M, Tables 24–26). The former Appendix M is now Appendix N (promises), and the reporting
checklist and assigned-decision appendix that were N and O are now O and P;
`reproduce_paper.py` runs 58 of 58 checks, hosted calls total about 2,647,
the PDF is 32 pages with the Conclusion ending on page 8, 0 overfull boxes,
final-mode aclpubcheck All Clear, anonymity clean. Details, numbers and
remaining limits: `REVIEWER_ACCEPT_TODO.md` §8.


---

## Update 2026-12-20: annotation Round 3 returned

`paper/annotation-round3/taskA-claims.csv` (119 spans), `taskB-sqlite.csv` (27 readings)
and `paper/fourth-annotator-labels.csv` (a further blind annotator on the same
97-claim sheet) were returned. Claim-label kappas are now 0.918, 0.856, 0.885
(Fleiss 0.859 over verified + three blind; strict majority = verified 91/91,
6 ties all include verified); Task B agreement 26/27 (kappa 0.926; table
27/27, kappa 1.00); Task A adjudication 77/77 audited claims covered
(`taskA-adjudication.csv`). `blind-round3.json` holds the summary;
`reproduce_paper.py` 78/78; body still ends on page 8. The third blind
annotator's non-author status and public release consent (labels, Task A, Task B)
were confirmed by the authors on 2026-12-20; the Task A reconciliation sign-off
remains open (see `paper/author-verification.md`).

---

## Update 2026-12-20 (third pass): completed 60-item blind variant-explanation audit

> **Provenance correction (2026-12-30):** `variant-blind-60-completed.csv` was
> filled by an AI assistant (Claude, claude.ai chat, 2026-12-20), not by a human
> annotator. The paper now reports it only as an LLM (Claude) check of the
> blinded sheet, not as human annotation or human inter-rater agreement.

`paper/annotation-variant-blind/variant-blind-60-completed.csv` was returned and
scored by `score_variant_blind.py`: 60/60 labeled (30 yes, 30 no), 30 of 60
misstated (50.0%, Wilson 37.7–62.3%, post-stratified 50.4%). Agreement with the
automatic proxy is 40/60 (66.7%, κ 0.33; TP14/FP4/FN16/TN26) and with
Gemini-3.1-Flash-Lite 48/60 (80.0%, κ 0.60). Results are in Appendix S.1
(Table 37), §5.3, Limitations, and `annotation-variant-blind/RESULTS.md`;
`reproduce_paper.py` 103/103, `pytest` 68 passed, 48 pages, Conclusion ends on
page 8, `aclpubcheck` [final] All Clear.
