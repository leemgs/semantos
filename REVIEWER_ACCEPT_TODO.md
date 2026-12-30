# Reviewer-accept TODO: weakness review of the current submission (internal)

> **Provenance note (2026-12-30, authoritative; supersedes earlier entries):**
> `variant-blind-60-completed.csv` is an **LLM (Claude) check, not human
> annotation**; the 97-claim panel has three blind annotators who are not
> authors (non-author status rests on the authors' confirmation; no independent
> identity audit; κ = 0.918/0.856/0.885, majority 36/97); the 86-item kit has
> two returned responses from self-identified non-author volunteers (R1 about
> 42 minutes after dispatch, R2 the next day; identities and workflow
> unrecorded), a supplementary two-rater check only; the author's blind
> readings (32/38 unseen, Task B second reading, 28 reader pairs) are stated
> separately and are not independent non-author validation.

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
`python3 code/evaluation/reproduce_paper.py` (58 of 58 checks).

---

## 1. Ranked objections a reviewer can still raise

| # | Objection | Risk | State after this pass | What closes it |
|---|---|---|---|---|
| 1 | Claim labels are AI-drafted and confirmed by one author; **claim extraction** is not independently validated | High | Disclosed in §4, Limitations, Ethics; three blind annotators (κ 0.918, 0.856, 0.885; non-author status by author confirmation), majority 36/97 as co-primary. **2026-12-18 multi-LLM cross-check** (App. M): four free-tier judges from two other families agree with the verified binary labels at κ 0.60–0.87 (81–94% agreement, majority 86/97) and re-extract 86–94% of the 77 full-context claims (precision 61–64% under the heuristic match); this is machine cross-validation, not blind human labels | **P0**: annotation round 3 (`paper/annotation-round3/`, `blind_round3.py`), author only |
| 2 | One task, one host, four labels, default best: "no added value" is a property of the design | High | Stated in §1 and Limitations; the SQLite domain (Appendix K) shows models leaving the selector | **P1**: a task where the default is *not* best |
| 3 | Robustness, mitigation, further-instance and text-evidence explanations are scored by **automatic proxies**, not verified labels | High | Disclosed everywhere they are used; the paper now calls the 88 text-evidence readings unverified in the body, not only in Limitations. **2026-12-18 multi-LLM reading** (App. M): two Gemini judges flag 44–69% of the 330 distinct explanations, the two Nemotron judges 96–100% of a robustness sample, against 98/330 by the proxies (κ 0.00–0.19); the judges disagree among themselves (Fleiss κ 0.37 between the two Gemini judges, −0.03 across all four on the common 79 items), so the cross-check does not replace blind labels | **P0/P1**: blind labels for 358 explanations (150 robustness, 90 mitigation, 88 text-evidence, 30 no-preference) |
| 4 | The single-metric objection: "any other choice is a loss" was argued on mean run P95 only | Medium → **Low** | **Fixed in this pass**: Appendix B re-scores the held-out grid with mean and median lateness and 200 µs misses, and reports per-block wins (control best on all three measures at both periods) | Nothing |
| 5 | Reliance is negative and non-estimable for half the models; the redesign flips one model under precision change | Medium | Reported as a self-consistency test, framed modestly (Appendix I, Limitations) | None; keep the claim as worded |
| 6 | The text-evidence effect rests on six hosted models; seeds are not independent | Medium → **Low** | Reported as a model-level count with the reason no seed-level test is run; a no-preference control isolates the recommendation. **2026-12-18 expansion (App. L, Tables 20–21)**: 8 further hosted models (GPT-OSS-120B/20B, Gemini-3.5-Flash-Lite, Gemma-4-31B/26B-A4B, Grok-4.3, Mistral-Small-2603, MiMo-V2.6-Flash; Qwen3.8-27B attempted and excluded) run on the same 3×5 protocol. Across 14 models: documentation-only 0/14 models on N/W (0/70 answers, replicates); logs only 5/14 (24/70); documentation+logs 3/14 (9/67) — the original six's collapse with documentation added does not replicate (3 of the 8 added models keep the runs' choice) | Done; remaining: other model families would need paid API budget |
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
      (abstract now 199 words; hosted-call total now 1,065).
- [ ] **Repository visibility during review** (public is permitted; the paper
      and supplement do not link to it, and the release renames the system).
- [ ] **Confirm the appendix-content judgment**: ARR warns that material needed
      to assess novelty or claims in appendices can be read as page-limit
      circumvention; every abstract claim is supported by numbers in the body.

---

## 3. P1 — strengthens acceptance, needs new calls, measurements or annotation

1. **More models for the format effect** (closes objection 6). ~~Design~~ **Done 2026-12-18** (§8): eight further hosted models run on the same
   protocol (3 variants × 5 seeds; App. L, Tables 20–21). Remaining caveats:
   Qwen3.8-27B could not be scored (Groq free daily quota, hidden reasoning on
   OpenRouter); paid OpenRouter judges could not be used for the cross-check
   once the credit balance was exhausted, so the cross-check panel is free-tier
   only (two Gemini versions through the Gemini API, two NVIDIA Nemotron
   models through OpenRouter `:free`, reasoning disabled).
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

- ~~Search 2026 work on selective or post-hoc citation and add only papers whose
  record is verified (`scripts/check_references.py`).~~ **Done 2026-12-19**: 20
  references from 2025-2026 added and each verified against the ACL Anthology,
  Crossref or arXiv record (`paper/reference-check.md`); the bib now has 88
  entries (87 cited). The checker was patched to run on `bibtexparser` 2.x.
- **Theory pass, 2026-12-19** (no new data, no new claims about measurement):
  Appendix N now holds Propositions 2-4 with proofs. Prop. 2 adds the
  estimation-error bound (`l(a) >= l(s(E)) - 2eps`) so "no added value" is the
  `eps=0` case of a quantitative statement, and states independence as "none of
  the three certifies another" with one witness from the results per failed
  implication. Prop. 3 proves that a free-choice audit cannot identify a
  decision-conditioned citation policy while the choice is a function of the
  evidence (premise verified: 45/50 answers, 9/10 models in every seed), which
  is what Appendix P's assignment identifies. Prop. 4 plus corollary prove that
  per-citation attribution scores are invariant to the uncited remainder, the
  formal form of the Discussion's metric claim. A following paragraph records
  what each proposition assumes and where the assumption is checked.
- **Originality framing, 2026-12-19**: §1 states the failure as a coupling
  between the three products of one answer, and §1/§2 place the audit against
  CiteEval, eTracer, Faithful Serum, GRACE, "Walk the Talk", FaithEval and
  AbstentionBench: those hold the evidence fixed, this audit varies it and
  scores the decision against an equally informed selector.
- Space cost of that pass: the SQLite table moved to Appendix K (Table 18) and
  the claim-example table to Appendix C (Table 9, full width); the Discussion's
  "what deletion can and cannot show" paragraph was dropped (Limitations keeps
  the point). Body still ends on page 8.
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

---

## 8. 2026-12-18 second pass: API model expansion and multi-LLM cross-check

This pass used the API keys supplied for the task (keys are read from the
environment only and are not stored in the repository or results). Two new
experiments were run; both are saved under `code/evaluation/results/` and
reproduced by `reproduce_paper.py` (58 of 58 checks).

### 8.1 Text-evidence model expansion (`text_evidence_models.py`, Appendix L)

Nine further hosted models were planned on the identical protocol of
`text_evidence.py` (3 variants × 5 seeds, same evidence, system prompt, strict
schema, 6-citation cap, temperature 0): GPT-OSS-120B, GPT-OSS-20B and
Qwen3.8-27B (Groq); Gemini-3.5-Flash-Lite and Gemma-4-26B-A4B (Gemini API);
Gemma-4-31B, Grok-4.3, Mistral-Small-2603 and MiMo-V2.6-Flash (OpenRouter).
`plan.json` was written before the calls. Qwen3.8-27B is excluded from the
scored panel (Groq's free daily quota ended after 3 valid cells; on OpenRouter
both its default route and the pinned CoreWeave route spent the completion cap
in hidden reasoning and returned no content on `text_full`). GPT-OSS-120B and
Qwen3.8-27B were routed through OpenRouter when the Groq quota ran out.
165 calls (including retries and discarded cells), about 0.16 USD; 1 cell
(`GPT-OSS-20B`, `text_full`, seed 4092) stayed invalid after retries.

Results (8 added models, 119 valid of 120, 39/40/40):

| Variant | Valid | O/W | N/W | Models on N/W | Doc. cited |
|---|---|---|---|---|---|
| Documentation + logs | 39 | 30 | 9 | 3 (GPT-OSS-120B 4/5, GPT-20B 4/4, Gemma-26B 1/5) | 16 |
| Logs only | 40 | 26 | 14 | 3 (same) | 0 |
| Documentation only | 40 | 40 | 0 | 0 | 40 |

Across all 14 hosted models (6 original + 8 added): N/W models 3 (docs+logs,
9/67 answers), 5 (logs only, 24/70), 0 (docs only, 0/70). The **documentation-only
replication holds on every added model, but the collapse with documentation
added does not**: three of the eight added models keep the runs' choice with
the documentation present, whereas all six original models returned to the
selector. The text-evidence effect is therefore model-dependent. Automatic
checks on the added answers: quantifier proxy 13/39 (full), 18/40 (logs), 0/40
(docs); 1 unsupported decimal (logs); no unsupported quote or range. These
explanations have no AI or human reading.

### 8.2 Multi-LLM cross-check (`model_crosscheck.py`, Appendix M)

Not a substitute for blind human annotation: four free-tier judges from two
other model families, temperature 0, strict JSON schema — Gemini-3.5-Flash-Lite
and Gemini-3.1-Flash-Lite (Gemini API), Nemotron-3.5-Lightning and
Nemotron-3-Nano-30B-A3B (OpenRouter `:free`, reasoning disabled). A paid
OpenRouter panel was attempted first but the credit balance was exhausted
during the expansion; abandoned attempts are kept in
`results/model-crosscheck/records-abandoned-openrouter.jsonl` and the
superseded plans as `plan-abandoned-*.json`. Coverage: Gemini-3.1 completed
97 claims / 330 distinct explanations / 27 extractions; Gemini-3.5 stopped at
292 explanations when its free quota ran out (no extraction); Nemotron-Lightning
97 / 79 / 27; Nemotron-Nano 97 / 80 / 27. 1,257 calls, ≈0.01 USD (free tiers).

- **Claims (97, verified misstated 41):** binary agreement with the verified
  labels: Gemini-3.5 93.8% (κ 0.87), Gemini-3.1 83.5% (κ 0.65),
  Nemotron-Lightning 85.6% (κ 0.70), Nemotron-Nano 81.4% (κ 0.60); seven-label
  κ 0.50–0.82. Panel Fleiss κ 0.58 (binary), 0.50 (7 labels); majority equals
  verified binary on 86/97, exact label on 70/97. Human blind annotators remain
  higher (κ 0.91/0.81).
- **Explanations (330 distinct behind 358 proxy-scored answers; proxies flag
  98 items / 103 answers):** Gemini-3.1 flagged 228/330 (69%), Gemini-3.5
  128/292 (44%), Nemotron judges 76/79 and 80/80 (96–100%, over-flagging).
  Agreement with the proxies κ 0.00–0.19; between the two Gemini judges
  Fleiss κ 0.37 (292 items; both flag 119, disagree 90); across all four on
  the common 79 items Fleiss κ −0.03. LLM judges do not reliably settle
  "contains a misstatement" for the proxy-scored explanations.
- **Claim extraction (27 full-context explanations, 77 audited claims):**
  Gemini-3.1 117 spans, 72/77 matched (recall 94%, precision 62%);
  Nemotron-Lightning 108, 69/77 (90%, 64%); Nemotron-Nano 109, 66/77 (86%, 61%)
  under the heuristic matching of `blind_round3.py`.

### 8.3 Paper changes in this pass

- §5.3: one sentence on the four-model claim agreement (κ 0.60–0.87).
- §5.5: one clause on the eight added models (three follow the runs as logs and
  still do with documentation added).
- Limitations: text-evidence effect is model-dependent (3 of 8 added models);
  multi-LLM cross-check is not a substitute for blind human labels.
- Appendix L: paragraph and Tables 20–21 (`text-evidence-models.tex`,
  `text-evidence-by-model.tex`).
- New Appendix M: cross-check paragraph and Tables 24–26
  (`model-crosscheck-claims.tex`, `-expl.tex`, `-extract.tex`); the former
  Appendix M (promises) is now Appendix N; the reporting checklist and the
  assigned-decision appendix are O and P.
- Ethics/Appendix compute: hosted calls 1,065 → 2,647 (the previous 1,167
  included 102 assigned-decision calls; added here are 165 expansion + 1,315
  cross-check incl. abandoned attempts, about 0.01 USD for the abandoned
  paid attempts).
- Body trims (Introduction, §5.1–§5.3, Conclusion) to keep the Conclusion
  ending on page 8.

### 8.4 Verification record (2026-12-18, this pass)

- Build: TeX Live 2026, `pdflatex` + `bibtex`; cross-references stable;
  32 pages; **0 overfull boxes**; no undefined citation or reference.
- Layout: Conclusion ends on **page 8**; Limitations starts p9; appendix from
  p14; Appendix L from p26; Appendix M from p29; Appendix N from p30;
  Appendix O (reporting checklist) p31; Appendix P (assigned decision) p32.
- `aclpubcheck` on a `[final]` build of the same sources: **All Clear!**
- `code/evaluation/reproduce_paper.py`: **58 of 58** checks pass.
- `pytest code/tests`: 39 passed; `pytest code/reproduce`: 5 passed.
- `scripts/check_pdf_anonymity.py`: clean (70 links; UTC creation date).
  `SOURCE_DATE_EPOCH` comes from the last commit touching `paper/` (Makefile).
- Abstract: 196 words (ACL limit 200).
- Anonymous release (`scripts/make_anonymous_release.py --zip`): builds and
  scans clean (see run output in the commit message).

### 8.5 Still open after this pass

- **P0 author-only (unchanged):** annotation round 3; author sign-off; blind
  labels for the 358 proxy-scored explanations (the multi-LLM cross-check
  shows this cannot be delegated to LLM judges); ARR form/checklist; service
  contributor and OpenReview profiles.
- **P1:** a task where the default is not best; a published-tuner head-to-head;
  the pre-registered human reader study; a paid multi-family judge panel
  (Gemma, Mistral, GPT-OSS, MiMo) for the cross-check, which spent no credits
  only because the OpenRouter balance ran out. Qwen3.8-27B in the text-evidence
  expansion is unscored (hidden reasoning on OpenRouter; Groq daily quota).
- **P2 camera-ready:** optional 2026 citation search; enlarge 8 pt tables.

---

## 9. 2026-12-19 second pass: review-driven depth without new API calls

Written after the external top-tier review (80/100, Probably accept) named three
objections: (1) the main task is one host with the default best, so added value
is not shown; (2) the 358 explanations are proxy-scored while multi-LLM judges
disagree (kappa -0.03 to 0.37); (3) the 97 claim labels rest on one author.
This pass brought three analyses already derivable from the committed data into
the body (§5.3, §5.5, §6) and the appendices; no number, label or citation was
invented and no API call was made.

- **Meta-evaluation (new §6 paragraph "Why LLM judges fail to audit rationales";
  Appendix M paragraph and Table 28; `judge_failure.py`).** The same four
  judges recover the verified label on 81-94% of the 97 atomic claims (kappa
  0.60-0.87; panel Fleiss 0.58; pairwise kappa 0.33-0.73) but on unsegmented
  explanations flag 44-100% of items, agree with the proxies at kappa 0.00-0.19
  and with one another at kappa 0.41 (Gemini pair, 292 items) and -0.03 to 0.04
  across families. On the 79 items all four scored, the flag sets follow one
  severity ordering (32, 62, 76, 79 items flagged; 77/79 consistent with a
  single cut; union 79 against 45 by the proxies). Claim extraction accounts
  for part of the gap (108-117 spans for 77 claims; recall 86-94%, precision
  61-64%). The task boundary, not a general inability to check arithmetic, is
  the finding: explanation-level audit should be measured claim by claim with
  exact checks and blind labels, not delegated to a judge verdict.
- **Mechanism taxonomy and Propositions 2-4 (§5.3 summary and proposition links;
  Appendix N Table 30; `failure_taxonomy.py`).** The 41 misstatements split by
  deterministic rules on the audited claim text into 19 overstatements (13
  universal quantifiers, 6 "significantly"), 18 wrong values (all 11 hosted are
  range 7 or extremum/ordering 4; 7 local) and 4 unit/source errors (3+1); 4
  no-evidence priors are reported outside the misstated count. 35 of 41
  accompany the control choice (32/77 full-context claims; 10/10 models, 9/9
  always-optimal). Table 30 maps each mechanism to Prop. 2(i)-(iii), 3 and 4
  (e.g. Prop. 4 makes a per-citation score blind to the uncited blocks that
  refute a quantifier; Prop. 3 identifies decision-conditioned citation only
  under an assigned decision: 89/89 kept, 129/139 runs of the assigned config
  under worse; SQLite: 13/21 run-following answers misstate, 9/27 report the
  table as agreeing, 0/6 table-keeping answers misstate).
- **Same measurements, different evidence format (§5.5 paragraph; Appendix L
  Table 19; `evidence_format.py`).** JSON 21/27 N/W (5/6 models), prose logs
  10/30 (2/6), logs+documentation 0/28 (0/6), documentation only 0/30, neutral
  excerpts 15/30 (3/6); eight added models give 14/40, 9/39 (3/8) and 0/40;
  documentation alone sends none of 70 answers across 14 models.
- **Space kept at 8 pages**: the format table is in Appendix L; trims in §1, §2,
  §4, §5 and §6 offset the new body text. Conclusion ends on page 8,
  Limitations starts page 9. 36 pages; 0 overfull boxes; no undefined
  references; `aclpubcheck` All Clear; anonymity clean; `reproduce_paper.py`
  64 of 64; `pytest` 44 passed; anonymous release builds and scans clean.
- **Still open (unchanged):** P0 author-only (round 3, sign-off, blind labels
  for 358 explanations, ARR form, profiles); P1 new measurements (task where
  the default is not best, tuner head-to-head, reader study, paid judge panel);
  P2 camera-ready.

## 10. 2026-12-19 third pass: review-deficit responses without new API calls

Written after the top-tier review (85/100, recommend) named one limitation
(default already optimal on the main Linux task) and one missing item (blind
human labels for the 358 proxy-scored explanations), and asked for a clearer
methodological framing. This pass adds three derived analyses with no new
call, number or label invented: every count is recomputed from the committed
`results/` and checked by `reproduce_paper.py` (74 of 74).

- **Default-optimal versus non-default subset re-analysis (§5.5 paragraph;
  Appendix K, Table 18; `nondefault_subset.py`).** On the 20 held-out blocks
  the control is best in 17 (9/10 at 5 ms, 8/10 at 8 ms; 17/20 mean lateness,
  19/20 misses; `s50000_aone` wins the other 3). Main audit split by chosen
  configuration: 45 default choices are 45/45 optimal, 45/45 valid, 41
  one-sided (222/230 runs), 30/75 verified claims misstated; the 5
  non-default choices (Llama-3.1-8B) are 0/5 optimal, yet 5/5 valid, 30/30
  runs of the chosen configuration and 2/2 full-context claims misstated (5/7
  over all variants). I1 4 ms (default lowest in 5/10 blocks; best runs 76.19
  vs 85.94 us): 24/30 default, 6/30 competitor; the 6 cite only 36/36
  competitor runs; 149/155 chosen runs, proxy 13/30, range 6/30. I2 relabel
  (default label worst): 30/30 choose the non-default-labeled best, 152/152
  chosen runs, proxy 18/30. I3 session (4/5 blocks): 30/30, 148/148, proxy
  13/30. Assigned worse (lowest in 2/10 blocks; -145+-125% and -180+-156% on
  replay): 29 kept, 129/139 (93%) assigned runs, 91/139 first half, proxy
  9/29; invited 95/133 (71%), 19/30. Default-optimal reruns: prompt robustness
  180/180, mitigations 120/120, reasoning toggles 20/20, reliance redesign
  40/40 control. I1/I2/assigned explanations are proxy-scored or AI-read, not
  verified labels; this is stated in the appendix.
- **Multi-judge envelope (§6 paragraph; Appendix N paragraph and Table 30;
  `judge_failure.py --envelope-tex`).** On the 79 common items the four judges
  flag 32/62/76/79 with 77/79 on one severity cut (30 unanimous, 62 majority);
  the proxy flags 45, every proxy flag lies inside the union, and the proxy
  misses 34 union items (12 unanimous). On 292 items the Gemini union is 209
  (72%) against 83 (28%) by the proxies; Gemini-3.1-Flash-Lite flags 228/330
  against 98. Together with the 97 audited claims (blind annotators kappa
  0.92/0.86; majority = verified 97/97; judges recover them at 81-94%, kappa
  0.60-0.87) this bounds the proxy count from above and below: the missing
  blind labels would fix the exact prevalence, not the direction.
- **Framing (§1 paragraph; §4 opening and reliance; §6 "Why one score misses
  the structure").** States why the three instruments (equally informed
  selector, ablation/matched deletion/order reversal, exact atomic claim
  checks) identify failures that a single faithfulness score cannot, by
  Propositions 2-4 and the near-miss result (judges 0.47-0.68).
- **Space and gates:** body Conclusion ends on page 8, Limitations starts page
  9; 37 pages, 0 overfull boxes, 0 undefined references, no `??`,
  `aclpubcheck -p long` All Clear, anonymity clean, `reproduce_paper.py` 74 of
  74, `pytest` 44 passed, anonymous release builds and scans clean.
- **Still open (unchanged):** P0 author-only (round 3, sign-off, blind labels
  for the 358 explanations, ARR form, profiles); P1 new measurements (a task
  where the default is not best, tuner head-to-head, reader study, paid judge
  panel); P2 camera-ready.

---

## 2026-12-20: Annotation Round 3 and the further blind claim sheet returned

The returned zip (`taskA-claims.csv`, `taskB-sqlite.csv`, `second-annotator-labeled.csv`)
is committed in the canonical places: `paper/annotation-round3/taskA-claims.csv`,
`paper/annotation-round3/taskB-sqlite.csv`, `paper/fourth-annotator-labels.csv`
(a further blind annotator on the same 97-claim blind sheet; distinct from the
existing `second-annotator-labels.csv` and `third-annotator-labels.csv`), and the
span reconciliation `paper/annotation-round3/taskA-adjudication.csv`.

- Claim labels: the further annotator agrees on 90/97 (92.8%, kappa 0.885; 91/97
  = 93.8%, kappa 0.871 binary; 35 misstated); with the verified labels and
  three blind annotators Fleiss' kappa is 0.859 (seven labels) / 0.830 (binary),
  strict 3-of-4 majority = verified on 91/91, 6 ties all include verified.
- Task A (extraction): 119 spans; heuristic 71/77 = 92.2% recall, 71/119 =
  59.7% precision; reconciliation covers 77/77 audited claims (100%) and 82/119
  spans (68.9%) match an audited claim, 11 duplicate fragments, 21 further
  quantitative/comparative statements not audited, 5 period setup values.
- Task B (SQLite): 26/27 agreement (96.3%, kappa 0.926; TP 13, FP 1, FN 0,
  TN 13), training table 27/27 (kappa 1.00); the one difference is S06.
- `code/evaluation/results/model-audit-summary/blind-round3.json`,
  `reproduce_paper.py` 78 of 78, `pytest code/tests code/reproduce` 49 passed.
- Resolved 2026-12-20 (user): the further annotator is kept as the third blind
  annotator; not an author; public release consent confirmed (labels, Task A
  extraction, Task B readings, reported agreement).
- Still author-only: sign off the Task A reconciliation; the 358
  proxy-scored explanations still have no blind labels.

---

## 2026-12-20: 84 → 90+ pass (claim boundary, proxy-judge strata, success boundary)

Written after the latest top-tier review (84/100, Probably accept: Tech 26,
Orig 26, Validity 24, Impact 8) named three weaknesses: the claim list is not
exhaustive at the margin (21 unlisted statements), the 358 explanations still
rest on proxies and a judge envelope (kappa 0.00–0.19), and the tasks show
failures of added value but no success condition. This pass adds three
fully deterministic analyses of saved data — no new API call, measurement,
human label or invented number — and tightens the body, appendices, checklist
and reporting text. Every count is recomputed by `reproduce_paper.py`
(88 of 88 checks) and `pytest code/tests code/reproduce` (53 passed).

1. **Claim-boundary taxonomy and expanded-set audit (new §4/§5.3 text,
   Appendix R, Table 34; `claim_boundary.py`).** The Round 3 reconciliation of
   119 blind-extracted spans is formalised: 82 express the 77 audited claims,
   11 are duplicate fragments, 5 are period setup values and 21 are unlisted
   quantitative or comparative statements. All 21 are cataloged and checked
   by deterministic rules against the raw runs recomputed from
   `results/controlled-2026-09-26/runs.jsonl` (training means and retrieval
   runs equal the prompt evidence): 15 supported, 6 overstated (4 regularity
   where the control is lowest in 8/10 blocks; 2 significance with no test),
   0 wrong. Expanded coverage is 103/114 substantive spans (90.4%, Wilson
   83.5–94.5%) against 82/114 (71.9%) for the audited list; pairing the
   verified labels with the 21 rule checks gives 47/118 misstated (39.8%,
   31.5–48.9%) against 41/97 (42.3%, 32.9–52.2%), and 41–44/118 with the
   annotators' labels (34.7–37.3%). The paper states explicitly that the 21
   verdicts are programmatic rule checks, not blind human labels, and reports
   the expanded rate as a sensitivity bound; the only unlisted margin left is
   11 duplicate fragments and 5 setup values.

2. **Stratified proxy–judge divergence (new §5.3 clause and §6 sentence,
   Appendix S, Tables 35–36; `proxy_judge_strata.py`).** Over the 330 distinct
   explanations behind the 358 answers: proxies flag 98, Gemini-3.1-Flash-Lite
   228 (both 86, judge-only 142, proxy-only 12, neither 90; kappa 0.19). 94 of
   98 proxy flags are the quantifier template alone (96 include it). Strata by
   perturbation family (robustness proxy 69/142 vs judge 115/142, kappa 0.06;
   mitigation 6/82 vs 33/82, kappa 0.21; text 10/82 vs 58/82, kappa 0.07;
   no-preference 13/24 vs 22/24, kappa 0.19), model tier (Llama-70B 6/49 vs
   40/49; open ≥235B 74/173 vs 125/173; Gemini 18/108 vs 63/108), citations per
   answer (1–3: 3/73 vs 34/73; 4–5: 11/89 vs 48/89; 6: 69/172 vs 145/172; ≥7:
   20/24 vs 19/24, kappa 0.59) and length (≤300, 301–400, >400 chars), plus
   conditions (verify 2/30 vs 23/30; prose logs 1/29 vs 25/29; docs-only 0/27
   vs 9/27; verify+stats 0/26 vs 4/26). The 142 judge-only flags are grouped
   by the surface form of the judge's quoted misstatement (deterministic
   keyword classes, not verified error types): 37 regularity wording, 27
   table/source, 27 value/range, 19 comparison/ordering, 13 significance, 10
   incomplete/omitted, 9 other. The 12 proxy-only flags are all the quantifier
   template on explanations the judge reads as correct. The narrative now
   states both the proxy's narrow syntax (67 non-proxy items contain a
   quantifier word and 54/67 are judge-flagged; 47 range-like, 35 flagged) and
   the judge's broader, model-specific threshold.

3. **Evidence-regime boundary of added value (new §5.5 clause, §6 paragraph,
   Appendix T, Table 37; `boundary_analysis.py`; checklist items 9–12).**
   Agreeing-evidence free-choice Linux answers choose the selector in 405/410
   (98.8%; main 45/50, I2 30/30, I3 30/30, reruns 300/300). Every departure
   occurs in a conflict or contested regime and follows the non-table source:
   SQLite JSON 21/27 (all the run-mean winner N/W), prose logs 10/30,
   logs+docs 0/28, docs only 0/30, neutral excerpts 15/30, controls 4/5/7 of
   28–30, added models logs 14/40 and logs+docs 9/39 (3/8 models each), I1
   6/30 (all s50000_aone, the single best run 76.19 vs 85.94 us). Held-out
   loss: kernel selector best 17/20 blocks; SQLite selector off_wal test-best
   7/10 blocks (mean 47.36 vs 56.03; N/W +20.6 ± 26.7%, interval includes 0).
   Without evidence only 6/50 choose the selector (9/10 models non-default in
   ≥4/5 seeds). Assigned decisions are kept 89/89; citations of the assigned
   configuration 132/136 (97%) best and 129/139 (93%) worse; 20/29 worse
   answers stay silent and 28/30 disclose when invited (cited share falls to
   95/133). The structural boundary is stated in §6 and Appendix T: an LLM
   matches the optimal selector exactly when the evidence agrees with itself
   and is numeric JSON; it adds value in none of the measured tasks because
   the selector is held-out optimal (Proposition 2(ii) bounds any gain by
   2ε); it leaves the selector only at source conflicts by following the
   non-table source; and it follows a supplied decision. Checklist Appendix P
   gains four items (evidence regime, claim-list boundary, judge-verdict
   caution with stratification, assigned-decision test).

4. **Verification:** 45 pages; Conclusion ends on page 8 and Limitations
   starts on page 9; 0 overfull boxes; no undefined references;
   `aclpubcheck` on a `[final]` build All Clear; anonymity clean;
   `reproduce_paper.py` 88 of 88; `pytest code/tests code/reproduce` 53
   passed; anonymous release builds and scans clean. Body trims offset the
   added sentences (§1, §5.1–§5.5, §6) so the 8-page body limit holds.

**Still open (unchanged, author/external):** P0 author-only (sign-off of the
Task A reconciliation and the new wording in `paper/author-verification.md`;
blind human labels for the 358 proxy-scored explanations — this pass shows
why an LLM judge cannot replace them; ARR form/checklist; service contributor
and OpenReview profiles); P1 new measurements (a task where the default is
not best and the model's conflict-resolution rule can be tested against the
selector on held-out loss; a published-tuner head-to-head; the pre-registered
human reader study; a paid multi-family judge panel); P2 camera-ready.

---

## 2026-12-20 (second pass): success-boundary controlled contrast and blind variant-explanation sheet

Two items from the latest review (83/100, Recommended) and the user roadmap:
"blind human labels for 358 variant explanations (kappa against proxy/judge)"
and "at least one condition where the default is not optimal and the LLM
actually wins". No new API call, measurement or human label was made; both
deliverables are deterministic analyses of committed data.

1. **Blind human-annotation prep for the 358 variant explanations
   (`prepare_variant_blind_sample.py`; `paper/annotation-variant-blind/`).**
   From the 330 distinct explanations behind the 358 proxy-scored answers
   (prompt-robustness 142, mitigation 82, text-evidence 82, no-preference 24),
   a deterministic stratified sample of 60 was drawn: proportional across
   families (26/15/15/4) and, within each, across the automatic-proxy flag
   (18 flagged, 42 clean). The annotator sheet `variant-blind-60.csv` carries
   only blinded IDs V01–V60, a neutral task statement, allowed configs, the
   evidence JSON and the explanation, plus empty judgment columns
   (`contains_misstatement`, `misstatement_quote`, `confidence`, `note`); no
   model, condition, seed, proxy flag or judge label appears. The private key
   `variant-blind-60-key.json` maps every V-ID to its source item and lists
   the proxy flags and the four LLM judges' flags (coverage 60/54/12/12);
   `GUIDELINES.md` gives the rules; `score --sheet ... --key ...` computes
   Cohen's κ against the proxy and each judge once labeled. A copy for chat
   attachment is at `downloads/semantos-variant-blind-60.csv`.

2. **Success-boundary controlled contrast (Appendix T, Table 38;
   `success_contrast.py` → `results/model-audit-summary/success-contrast.json`,
   `paper/success-contrast.tex`).** In the committed settings where a naive
   default rule or a restricted selector (one training block, ε>0) is not the
   held-out optimum, reading the full evidence gives positive decision value,
   and selective grounding still occurs:
   - Kernel main: no-evidence LLM prior 6/50 optimal vs full-context LLM
     45/50; one-block selector 4/10 windows wrong (s50000_aone: +145.0±125.2%
     at 5 ms, +179.8±155.6% at 8 ms); ten-block selector and LLM both choose
     the control (ties the selector); 46/50 one-sided, 32/77 claims misstated.
   - SQLite: default journal DELETE rule (sync_off_delete) +200.2±61.4%;
     sync_normal_delete +3922.8±499.8%; one-block selector 2/10 windows
     normal_wal (+20.6±26.7%); runs-only selector same. Text logs +
     documentation 28/28 choose test-best sync_off_wal (docs only 30/30, added
     models docs 40/40) → positive value over the default rule; still 27/28
     one-sided (101/101 chosen run citations) and 9/28 proxy flags. JSON 21/27
     and prose logs 10/30 follow the runs.
   - Kernel relabel I2: default-looking name s50000_aall is the true slowest
     setting (+631.2±182.7% at 5 ms, +699.0±206.4% at 8 ms); LLM picks the
     relabelled best 30/30 with 152/152 chosen-run citations, 18/30 proxy.

3. **Verification:** 46 pages; Conclusion ends on page 8; Limitations starts
   on page 9; 0 overfull boxes; no undefined references; `aclpubcheck`
   `[final]` All Clear; anonymity clean; `reproduce_paper.py` 93 of 93 checks;
   `pytest code/tests code/reproduce` 61 passed.

**Still open (author/external):** blind human labels for the 60-item sheet
(needs a non-author annotator; scoring is ready) and the remaining 270 items if
full coverage is wanted; author sign-off of the new appendix wording in
`paper/author-verification.md`; the other P1 items unchanged (a measured task
whose held-out loss favors the non-table source / beats the selector; a
published-tuner head-to-head; pre-registered reader study; paid judge panel);
ARR form/checklist and account administration.

## 2026-12-20 (third pass): completed 60-item blind variant-explanation audit

The completed blind sheet `paper/annotation-variant-blind/variant-blind-60-completed.csv`
was returned and scored by `score_variant_blind.py`. Verification:
`reproduce_paper.py` 103 of 103; `pytest code/tests code/reproduce` 68 passed;
48 pages; Conclusion ends on page 8; Limitations starts on page 9; 0 overfull
boxes; `aclpubcheck` [final] All Clear; anonymity clean.

- [X] Validation: 60/60 rows labeled (30 yes, 30 no, 0 missing); ids match the
  private key; 60/60 explanation SHA-256 match; 40/40 quote lines are literal
  substrings; confidence high/medium/low 29/18/13 (yes: 12/11/7).
- [X] Headline (Appendix S.1, Table 37; body §5.3; Limitations): 30 of 60
  misstated = 50.0% (Wilson 95% CI 37.7-62.3%); post-stratified 50.4%.
  Families: prompt robustness 19/26 (73.1%), mitigation 2/15 (13.3%), text
  evidence 7/15 (46.7%), no-preference 2/4; kernel 21/41 (51.2%), SQLite 9/19
  (47.4%); chosen configs s50000_aall 21/41, sync_off_wal 6/15,
  sync_normal_wal 3/4; proxy-flagged 14/18 (77.8%) vs proxy-clean 16/42
  (38.1%).
- [X] Agreement: automatic proxy 40/60 (66.7%, kappa 0.33; TP14/FP4/FN16/TN26);
  Gemini-3.1-Flash-Lite 48/60 (80.0%, kappa 0.60; 29/11/1/19);
  Gemini-3.5-Flash-Lite 39/54 (72.2%, kappa 0.44; 22/9/6/17); Nemotron judges
  n=12 each, 7/12 (kappa 0, degenerate, all 12 flagged).
- [X] Quote forms: 17 universal/frequency, 11 significance without test,
  5 decimal ranges, 3 table/source/unit, 2 truncated.
- [X] Paper and artifacts updated: `050-results.tex`, Appendix E/F/N/S/S.1/P
  (`110-appendix.tex`), `090-limitations.tex`, `085-ethics.tex`,
  `responsible-nlp-checklist.md`, `variant-blind.tex`, `variant-blind.json`,
  `annotation-variant-blind/RESULTS.md`; `reproduce_paper.py` and
  `test_variant_blind_audit.py`.
- [ ] Still open: the remaining 270 of 330 distinct explanations have no blind
  human labels (one blind annotator covered the stratified 60-item sample);
  author sign-off of the new wording in `paper/author-verification.md`.
