# Reviewer-accept TODO: weakness review of the current submission (internal)

Strict reviewer-side read of `leemgs/semantos` at `687ac47` (paper: 8-page body +
Limitations + Ethical considerations + appendices), 2026-12-17, written after the
ACL/ARR compliance pass of the same day. This file is **not** part of the
submission and is excluded from the anonymous release
(`scripts/make_anonymous_release.py`, `REVIEWER_ACCEPT_TODO.md`).

Purpose: separate what this repository can still fix **without new data** (done
below, and listed under "Fixed in this pass") from what needs **new API calls,
new measurements or author decisions** (P0/P1/P2). No number, label or citation
was invented; every figure quoted here comes from the saved logs under
`code/evaluation/results/` and is re-checked by
`python3 code/evaluation/reproduce_paper.py` (46 of 46 checks).

---

## 1. Ranked objections a reviewer can still raise

| # | Objection | Risk | State after this pass | What closes it |
|---|---|---|---|---|
| 1 | Claim labels are AI-drafted and confirmed by one author; **claim extraction** is not independently validated | High | Disclosed in §4, Limitations, Ethics; two blind annotators (κ 0.918, 0.856), majority = verified for 97/97 | **P0**: annotation round 3 (`paper/annotation-round3/`, `blind_round3.py`), author only |
| 2 | One task, one host, four labels, default best: "no added value" is a property of the design | High | Stated in §1 and Limitations; the SQLite domain (Appendix K) shows models leaving the selector | **P1**: a task where the default is *not* best |
| 3 | Robustness, mitigation, further-instance and text-evidence explanations are scored by **automatic proxies**, not verified labels | High | Disclosed everywhere they are used; the paper now calls the 88 text-evidence readings unverified in the body, not only in Limitations | **P0/P1**: blind labels for 358 explanations (150 robustness, 90 mitigation, 88 text-evidence, 30 no-preference) |
| 4 | The single-metric objection: "any other choice is a loss" was argued on mean run P95 only | Medium → **Low** | **Fixed in this pass**: Appendix B re-scores the held-out grid with mean and median lateness and 200 µs misses, and reports per-block wins (control best on all three measures at both periods) | Nothing |
| 5 | Reliance is negative and non-estimable for half the models; the redesign flips one model under precision change | Medium | Reported as a self-consistency test, framed modestly (Appendix I, Limitations) | None; keep the claim as worded |
| 6 | The text-evidence effect rests on six hosted models; seeds are not independent | Medium | Reported as a model-level count (5/2/0 of six) with the reason no seed-level test is run; a no-preference control isolates the recommendation | **P1**: more models (each added model is 15 calls over 3 formats) |
| 7 | No head-to-head with a published LLM tuner (GPTuner, LambdaTune, AutoOS) | Medium | Related work only; §2 says comparisons are against an equally informed selector and matched-budget optimizers | **P1**: reimplementation, or author decision to drop the objection in a rebuttal |
| 8 | No evidence that readers are misled | Medium | Limitations "Effect on readers"; the between-subjects protocol and materials ship with the supplement | **P1**: run the study (IRB/consent) |
| 9 | Hosted models are not reproducible bit for bit (providers, preview models) | Low | Disclosed; records, providers and hashes released | Nothing |
| 10 | Fit to ACL (a systems testbed in an NLP venue) | Low | Framed as attribution/explanation evaluation (§2, §6); §3 keeps the runtime to one section | Nothing |

---

## 2. P0 — blocking for submission, author only (no assistant can do these)

- [ ] **Annotation round 3** — `paper/annotation-round3/` + `code/evaluation/blind_round3.py`.
      Task B checks the database readings quoted in the abstract and §5.5; Task A
      checks claim extraction. If Task B κ is low, weaken the database sentence
      in the abstract, §1 and §5.5 *before* submission; if high, replace
      "verified by an author" with the agreement figure.
- [ ] **Sign-off** on the wording changes listed in `paper/author-verification.md`
      (now including the five items of the 2026-12-16 evening/night passes and
      the metric-sensitivity paragraph of this pass).
- [ ] **Blind labels for the 358 proxy-scored explanations** (or an explicit
      decision to submit them as proxy-only). Export files already exist in each
      result directory (`explanations-for-review.csv`).
- [ ] **Designated service contributor** for the ARR cycle and **complete
      OpenReview profiles** for every author (desk-reject rule; see
      `paper/acl-review-todo.md`).
- [ ] **ARR form + Responsible NLP checklist** from
      `paper/arr-submission-form.md` and `paper/responsible-nlp-checklist.md`
      (abstract now 196 words; hosted-call total now 1,065).
- [ ] **Repository visibility during review** (public is permitted; the paper
      and supplement do not link to it, and the release renames the system).
- [ ] **Confirm the appendix-content judgment**: ARR warns that material needed
      to assess novelty or claims in appendices can be read as page-limit
      circumvention; every abstract claim is supported by numbers in the body.

---

## 3. P1 — strengthens acceptance, needs new calls, measurements or annotation

1. **More models for the format effect** (closes objection 6). Design: the three
   text-evidence variants × 5 seeds × *k* new hosted models, same prompt, schema
   and cap; pre-register that the report is a count of models following the runs.
   Cost at the observed rate (93 calls = 0.45 USD): 15 calls per model per
   variant set, ≈ 0.07–0.10 USD each; 4 models ≈ 0.4 USD.
2. Misstatement labels for the robustness (150) and mitigation (90) explanations,
   so the mitigation effect can be stated with verified labels rather than two
   proxies. Annotation work, no API cost; the reading sheets already exist.
3. Local models on the three further instances and the SQLite task (currently
   hosted only). Local inference only: the 4-bit runs cost about 3.2 CPU-hours
   for 100 calls, so 4 models × 7 variants × 4 evidence sets ≈ 8–10 CPU-hours.
4. A task **where the default is not best** (closes objection 2). Cheapest
   version already within reach: an instance of the I1 type, where the training
   table's choice is lowest in only 5 of 10 blocks and the competitor's single
   best run is lower; extend it to a workload family in which the table mean and
   the test grid disagree in the other direction, and run the six hosted models.
5. A head-to-head with one published tuner (objection 7): reimplement its
   suggestion loop on the frozen evidence, or state explicitly in the rebuttal
   that the audit targets rationale quality, not tuner efficiency.
6. Reader study (objection 8): protocol, consent template, stimuli and analysis
   are in `paper/human-study/`; needs IRB/consent and participants.

---

## 4. P2 — optional, camera-ready

- Search 2026 work on selective or post-hoc citation and add only papers whose
  record is verified (`scripts/check_references.py`); `reference-check.md` lists
  the 68 checked entries as of 2026-12-16.
- If space allows, enlarge the 8 pt tables (Tables 2–4 region) toward 9 pt — the
  body currently ends exactly at the bottom of page 8, so this needs text cuts.
- Shorten Appendix A (the runtime the audit never evaluates) if an AC asks for
  more room for results.
- Keep the tracked `main.pdf` rebuilt with a fixed `SOURCE_DATE_EPOCH`
  (`paper/README.txt` records the value used) so the binary stays reproducible.

---

## 5. Fixed in this pass (2026-12-17), with verification

1. **Metric sensitivity of the main result (new, from existing logs).**
   `code/evaluation/metric_sensitivity.py` re-scores the saved held-out grid and
   asserts its P95 column against `analysis.json` before writing anything
   (`179.7` / `155.7 µs`, `13/400` misses reproduce exactly). New Table 7 in
   Appendix B and one clause in §5.1: the control is best on mean lateness
   (92.1 vs 124.6 µs), on median lateness (77.3 vs 79.0 µs) and on 200 µs misses
   (13/400 vs 41/400 = 3.2 % vs 10.2 %) at 5 ms, and best in 9/9/9 and 8/8/10
   blocks at 5 and 8 ms; at 8 ms `s50000_aone` wins 2 of 10 blocks on P95 but
   none on misses. Closes objection 4 without new data.
2. **PDF metadata leaked the authors' time zone.** The build stamped
   `creationDate D:…+09'00'` (KST) into the document info. `paper/Makefile` now
   exports `TZ=UTC`, `FORCE_SOURCE_DATE=1` and a `SOURCE_DATE_EPOCH`, so the PDF
   carries `D:20261217132834Z`; two consecutive builds are byte-identical
   (md5 `15fc0c48…`). No name, affiliation, e-mail or repository URL appears in
   text, metadata or links (70 links, all public documentation/venue/proceedings).
3. **Repeatable anonymity gate.** New `scripts/check_pdf_anonymity.py` scans the
   built PDF's text, info dictionary and links and fails on author identifiers,
   a non-UTC date or an identifying URL; `make check` now runs it, and
   `make pubcheck` runs the official aclpubcheck on a `[final]` build.
   Both scripts are excluded from the anonymous release (they list the patterns).
4. **Number audit of the submission artefacts.**
   - Ethics compute: "about 1,038 hosted calls" omitted the 30 no-preference
     calls and the item itself; now "about 1,065" with the item listed, matching
     the itemisation in Appendix B (150+152+95+40+60+200+90+65+93+90+30 = 1,065)
     and `responsible-nlp-checklist.md` (was 1,068).
   - Abstract length was documented as 197 words in three places; measured 198.
5. **Cross-artefact consistency after the new table.** Appendix table numbers
   shift by one from Table 7 onward; `ARTIFACTS.md` (10→11 … 18,19,20→19,20,21),
   `paper/responsible-nlp-checklist.md` (full-width tables 11,12→12,13) and
   `paper/rebuttal-prep.md` (Table 9→10) were updated; `ARTIFACTS.md` now
   expects `43 of 43 checks passed`.
6. **Verification of the whole chain after the edits** (below).

---

## 6. Verification record (2026-12-17, this pass)

- Build: `pdflatex` + `bibtex`, TeX Live 2026, cross-references stable after two
  passes; 29 pages; **0 overfull boxes**; no undefined citation or reference.
- Layout: body (Conclusion) ends on **page 8**; Limitations starts p9; Ethical
  considerations p10; references pp11–14; appendix from p14.
- `aclpubcheck` on a `[final]` build of the same sources: **All Clear!**
- `code/evaluation/reproduce_paper.py`: **43 of 43** checks pass.
- `pytest code/tests`: 39 passed; `pytest code/reproduce`: 5 passed.
- Anonymous release: builds and scans clean (`make missing`: none; see the run
  output in the commit message body).
- Citations independently recounted from `model-audit-*/records.json`: 285
  citations over 50 full-context answers = 25 table + 260 retrieval, 0 graph,
  matching §5.2 exactly.

---

## 7. Best Paper perspective: diagnosis and the 2026-12-18 pass

Written after a strict "ACL Accept + Best Paper candidate" read of the paper
at `fd598c9`. The five ACL Best Paper commonalities (ACL Awards Policy wording:
"particularly fascinating, controversial, surprising, impressive, and/or
potentially field-changing"; top 0.25-0.6% of reviews) were checked one by one.

| Best Paper commonality | Before this pass | After this pass | Still capped by |
|---|---|---|---|
| 1. A sharp, memorable thesis rather than a method | "Cited but not correct: the three promises come apart"; abstract quoted the counts but did not name the pattern | Abstract opens with the thesis ("the three promises fail independently"); the pattern is named **selective grounding** in §5.2, §6 and the Conclusion; the answer-level facts (45/50 optimal but 41 of the 45 one-sided; 32/77 full-context claims misstated; 10/10 models) are stated in the introduction | Author-only: a task where the default is not best (P1 #4) to show when an LLM *does* add value |
| 2. Formal definitions tied to controlled mechanisms and ablations | A protocol table and the ablation/deletion experiments, but no formal definition or proposition; the link between "evidence is sufficient" and "what remains to audit is the rationale" was implicit | §4 formal view defines decision value, claim correctness and citation-specific reliance delta; Proposition 2 (Sufficiency bound) with proof in Appendix M; the held-out optimality under P95 and three other lateness summaries is tied to it; the ablation is quoted against the citation distribution ("removing 40 of 42 items changes no choice, while those 40 runs receive 260 of 285 citations") and the citation counts are tested exactly (binomial p = 9.0e-139; 7.0e-24) | No new theory of *why* the model misstates beyond the checkable-error result; a mechanistic account of internal computation is not claimed |
| 3. General, reproducible artifact | `reproduce_paper.py` 43 checks, anonymous release, one-command reproduction | New `promise_audit.py` (answer-level decomposition, Wilson re-derivation, exact binomial and block sign tests, JSON + LaTeX table); 46 of 46 reproduction checks; Appendix M Table 22 | Verified blind labels for the 358 proxy-scored explanations, annotation round 3: author-only (P0) |
| 4. First-page hook and honest Limitations | Abstract and intro on page 1; Figure 1 on page 2; Limitations very detailed | Figure 1 now opens the right column of page 1 with a verdict banner ("decision optimal; citations valid, but one-sided; claim false"); abstract 196 words; the Limitations section is unchanged and still states every scope limit | Human reader study (P1, IRB/consent) cannot be run offline |
| 5. Exact ACL format, anonymity, aclpubcheck | 43/43, All Clear, UTC metadata, anonymity gate | Re-verified after the edits: 29 pages; body ends on page 8; 0 overfull; aclpubcheck All Clear; anonymity clean; pytest 39 + 5 | None |

### 7.1 New executions in this pass (saved data only, no API calls)

`code/evaluation/promise_audit.py` (reproduces the JSON
`results/model-audit-summary/promise-audit.json` and the paper table):

- **Decision**: 45 of 50 full-context answers choose the held-out optimal
  configuration; 9 of 10 models do so in every seed.
- **Citation**: 50/50 cite only valid supplied IDs; 46/50 cite only runs of the
  chosen configuration (4 Gemini-3.1-Pro answers cite a competing run); 41 of
  the 45 optimal answers are one-sided; 252/260 retrieval citations are of the
  chosen configuration (exact binomial against 25%: p = 9.0e-139); 209/260 are
  in the first half (against 50%: p = 7.0e-24).
- **Claim**: the 27 distinct full-context explanations contain 77 claims, 32
  misstated (7/8 local, 25/69 hosted); all 10 models have at least one
  misstated full-context claim; the 9 models whose answers are always optimal
  are among them.
- **Ablation**: removing all 40 retrieval items or the graph item leaves every
  seed-matched choice unchanged (50/50); those 40 retrieval runs still receive
  260 of the 285 citations.
- **Other checks**: Wilson intervals re-derived (42% [33-52%], 57% [39-73%],
  36% [26-48%], 97% [94-98%], 80% [75-85%]); block sign tests for the control
  against `s50000_aone` on the held-out grid: 9/10 blocks at 5 ms (p = 0.021),
  8/10 at 8 ms (p = 0.109); the paired interval remains the primary summary.

### 7.2 Left undefended here (cannot be produced offline)

No number, label or citation was generated without data. The following remain
as listed in Sections 2-3 and are unchanged:

- **P0 author-only**: annotation round 3 (`paper/annotation-round3/`); author
  sign-off (`paper/author-verification.md`, now with the 2026-12-18 items);
  blind labels for the 358 proxy-scored explanations; ARR form and checklist;
  service contributor and OpenReview profiles; repository visibility during
  review.
- **P1 new measurements**: more hosted models for the text-evidence effect; a
  task where the default is not best; a published-tuner head-to-head; the
  pre-registered human reader study (IRB/consent required). These need new API
  calls, human participants or both and were deliberately not simulated.
- **P2 camera-ready**: optional 2026 citation search; enlarging 8 pt tables.

### 7.3 Verification record (2026-12-18, this pass)

- Build: TeX Live 2026, `pdflatex` + `bibtex`; cross-references stable; 29
  pages; **0 overfull boxes**; no undefined citation or reference.
- Layout: Conclusion ends on **page 8**; Limitations starts p9; Ethical
  considerations p10; references pp11-14; appendix from p14; Appendix M
  (Table 22) on p29; Figure 1 on page 1 (top right column).
- `aclpubcheck` on a `[final]` build of the same sources: **All Clear!**
- `code/evaluation/reproduce_paper.py`: **46 of 46** checks pass (3 new checks
  for promise_audit and its exact tests).
- `pytest code/tests`: 39 passed; `pytest code/reproduce`: 5 passed.
- `scripts/check_pdf_anonymity.py`: clean (70 links; UTC creation date
  `D:20261217133038Z`, `SOURCE_DATE_EPOCH=1797514238`).
- Abstract: 196 words (ACL limit 200).
- Anonymous release (`scripts/make_anonymous_release.py --zip` from this commit):
  288 files, no forbidden match.
