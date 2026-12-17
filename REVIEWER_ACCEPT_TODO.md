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
`python3 code/evaluation/reproduce_paper.py` (43 of 43 checks).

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
      (abstract now 198 words; hosted-call total now 1,065).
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
