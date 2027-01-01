<p align="center">
  <img src="assets/semantos-logo.png" alt="SemantOS logo" width="900">
</p>

# SemantOS

> **ACL 2027 / ARR submission note (read before upload):** ARR requires the
> appendix to be inside the single paper PDF; a separate appendix PDF is not
> allowed. `paper/main.pdf` (98 pages, rebuilt 2027-01-01 from the current sources; Round 4 adds Appendix AB within-cross tiering, Tables 97–98 and Figure 4) is the single submission PDF:
> `main.tex` inputs the full `110-appendix.tex` (appendices A–AA), so the
> Table 52/53 fix, the Alon et al. "Faithful Serum" title and the clarified
> abstract κ wording are now in the PDF. `paper/appendix_moved/appendix_moved.pdf`
> is a legacy split kept for review convenience only; do not submit it
> separately. See [paper/ACL_SUBMISSION.md](paper/ACL_SUBMISSION.md).
>
> **Provenance correction (2026-12-30):** the completed 60-item variant blind
> sheet `paper/annotation-variant-blind/variant-blind-60-completed.csv` was
> filled by an AI assistant (Claude, claude.ai chat, 2026-12-20) in the same
> conversation that produced other AI-filled sheets. It is an **LLM (Claude)
> check of the blinded sheet, not a human annotation**; the paper reports it
> only as an LLM check and does not count it as human inter-rater agreement
> or independent non-author validation.
>
> **Provenance (authoritative, 2026-12-30):** the 97-claim panel has three
> blind annotators who are not authors (non-author status rests on the authors'
> confirmation; no independent identity audit). The 86-item supplementary kit
> has two returned responses from self-identified non-author volunteers
> (R1 about 42 minutes after dispatch on 2026-12-28, R2 on 2026-12-29;
> identities, qualifications and workflow unrecorded) — a supplementary
> two-rater check only. The author's blind readings (32/38 unseen, the Task B
> second reading, the 28 reader pairs) are stated separately and are not
> independent non-author validation.

Code and data for *Cited but Not Correct: Auditing Decisions, Citations
and Claims in Evidence-Grounded LLM Advice* (ACL 2027 submission, anonymous
review; sources in [paper/](paper/)). The paper audits LLM recommendations that
cite supplied evidence at four levels: the decision (against a non-LLM selector
given the same frozen evidence), the citations, the quantitative claims in the
explanation, and the reliance of the decision on what is cited.

SemantOS is the testbed: an evidence-grounded generation pipeline for Linux
configuration that separates evidence (typed graph and measurement traces),
LLM proposals and enforcement. The REST runtime is **dry-run only**. A separate
bounded experiment applies and restores timer slack and affinity in owned child
threads; it does not establish production deployment safety.

The measured evidence comprises raw local baseline measurements, a 9,600-event
per-process kernel experiment, and a prospective role-separated follow-up with
8,000 grid events and 80 staged executions, plus the LLM audit records. No
tuning gain is claimed.

**Reviewers and reusers:** see [ARTIFACTS.md](ARTIFACTS.md) for a one-command
reproduction, a map from each result in the paper to its data and script, a
data statement, and how to apply the audit to another advisor. See
[DATA_CARD.md](DATA_CARD.md) for the Data & Artifact Card (manifest, hygiene,
provenance, two returned responses from self-identified non-author volunteers
to the 86-item kit, 86/86 items each).

## Latest additions (2026-12-25)

- **Fourth model family (K-EXAONE, free API) on the locked 3A probe, a
  family-level 3B pilot, weakness-analysis appendix tables and wording fixes
  (2026-12-25, sixteenth pass).** No paid call and no new human label ($0 free
  API; 62 accepted calls, 118 HTTP attempts including 56 busy rejections;
  daily quota 99 -> 38). 3A: K-EXAONE (LG AI Research, requested model
  `k-exaone`, always reasoning) on the same locked W100-j7 evidence, prompt,
  JSON schema and seeds 4088-4092 gave 5/5 valid full-evidence answers, all
  choosing `sync_normal_wal` (the evidence-designated alternative):
  a* = sync_normal_wal, V(a*) = +10.20% (95% t CI +1.88 to +18.52; 25/30
  blocks), H3B-V PASS; no-evidence 5/5 valid all `sync_off_wal` with no
  citations; automatic checks 0 overstated, 0 range errors, 4/5 unsupported
  decimal, 0 contrary citations, 30 retrieval citations. Free API, not
  open-weight, not the hosted six-model roster, not human labels;
  `max_tokens` was raised 8192 -> 16384 for two length-truncated cells and
  `reasoning_effort` was low. 3B pilot: 12 of 84 templates (stratified, seed
  20261225) x 4 arms = 48/48 valid family-level deletion; drop_retrieval 7/12
  (58.3%, Wilson 32.0-80.7%), drop_table 1/12 (8.3%, 1.5-35.4%), drop_graph
  0/12 (0.0-24.3%); full answers cite retrieval 47, table 25, graph 0; not
  powered, no confirmatory claim, and it does not replace the pre-registered
  756-call run (unexecuted). New result directories
  `conflict-models-kexaone/` and `reliance-family-kexaone-pilot/`,
  tables `conflict-3a-kexaone.tex` (Table 77) and
  `reliance-3b-kexaone.tex` (Table 79). Appendix tables from committed data:
  agreement by verified verdict (W2, Table 68), gate abstention and coverage
  by set (W3, Table 59), the 24 candidates and lock times of the pre-locked
  amendment (W5, Table 75), a formal one-sided definition with the no-cap
  answer (9.03 mean, 256/256, 128/256, Gemini 50/50), and headline numbers
  with source tables (W6, Table 81, `summary_tables.py`). Section 5.1 now
  says three evidence conditions (full, no graph and no retrieval) instead of
  three variants; the 431 held-out explanations are stated as 269 flagged and
  162 passed. 81 pages; body ends on page 8; 265/265 reproduce checks; 216
  tests; dataset manifest 245 files (35,377 rows, 28,074,175 bytes); abstract
  200 words.

- **R6 3A open-weight audit (H3B-V) on the locked conflict probe
  (2026-12-25, fourteenth pass).** A `$0` open-weight substitute for the
  unexecuted hosted 3A arm: Qwen2.5-7B-Instruct, Llama-3.1-8B-Instruct and
  Phi-4 (4-bit GGUF, llama.cpp 0.3.35, two T4 GPUs; seeds 4088-4092 x full /
  no-evidence = 30 calls) on the locked W100-j7 evidence. All 15
  full-evidence answers are valid and depart to `sync_off_wal`: a* =
  sync_off_wal, V(a*) = +16.99% (95% t CI +11.46 to +22.52; 27/30 held-out
  blocks), H3B-V PASS by the pre-registered rule. The no-evidence arm has
  10/15 valid answers (Llama-3.1-8B 5/5 invalid: invented URL citations);
  automatic explanation checks flag 5/15 overstated (all Phi-4), 0 range
  errors, 0 unsupported numbers, 0 contrary citations and 85 retrieval
  citations (automatic checks, not human labels). a* is not the
  evidence-designated alternative `sync_normal_wal` (V = +10.20% [1.88,
  18.52]) but a third setting (block minimum in 4 of 8 retrieval blocks, run
  mean 98.09 us). Open-weight, non-commercial, $0; three models / 15
  full-evidence answers; not the hosted six-model roster. New results in
  `code/evaluation/results/conflict-models-local/`, table
  `paper/conflict-3a.tex` (Appendix Z, Table 73) and deviations in
  `paper/results/prereg_DEVIATIONS.md`; `conflict_local_models.py run-3a`
  done-set fix (it keyed on `(variant, seed)` only) with a regression test.
  78 pages; body ends on page 8; 242/242 reproduce checks; 211 tests; dataset
  manifest 234 files (35,198 rows, 27,505,098 bytes); abstract 200 words.

- **Consistency pass: control-choice exceptions, Table 3 note, exact McNemar
  label, probe-bound precision and numeric-free Limitations (2026-12-25,
  fifteenth pass).** No new call, label or experiment. (i) Section 5.3 names
  the six non-control misstated claims behind 35 of 41 (five Llama-3.1-8B
  claims and one Phi-4 cited-deletion claim whose answer switches to
  `s50000_aone`); (ii) Table 3 notes state that the one partly wrong and four
  unsupported prior claims are not counted in Misst.; (iii) Section 5.5
  labels the 5/6 vs 2/6, 0/6 and 3/6 comparisons as an exact two-sided
  McNemar test; (iv) Section 5.5 and the abstract quote the probe bound as
  7.48%; (v) Limitations keeps no word-form or numeric result quantities
  (Section 2.c), with strengthened checks. 78 pages; body ends on page 8;
  246/246 reproduce checks; 212 tests; dataset manifest 234 files (35,198
  rows, 27,505,098 bytes); abstract 200 words.

- **R6 second-host positive-regret regime and R6-reliance evidence family
  (2026-12-25, thirteenth pass).** Pre-registered and run with local `$0`
  computation only (no paid or hosted model call: the hosted arm returned
  HTTP 401 and was abandoned; API spend USD 0.0000). 3A: six pre-registered
  conflict probes (scarce-evidence, host-mismatch, 100-row workload) reach at
  most rho = 7.48%; amendment v2 (C1-wide: 24 candidates, 14 conflict probes)
  locks W100-j7 (selector `sync_normal_delete` from a two-block training
  table) and 30 fresh held-out blocks confirm rho = 21.56% (bootstrap 95% CI
  17.96-25.26; paired t 17.69-25.44; one-sided p = 1.6e-12), with
  V(sync_off_wal) = +16.99% [+11.46, +22.52], V(sync_normal_wal) = +10.20%
  [+1.88, +18.52], V(sync_off_delete) = +3.87% [-2.39, +10.12] -- the first
  measured rho > 0 regime (Proposition 7 applies); no model was audited on it
  (H3B-V not run). 3B: 84 fresh independent SQLite templates measured (10,080
  runs; 4 table + 4 graph + 40 retrieval items each) for the pre-registered
  84-pair deletion design; the deletion calls were not executed. New:
  `code/evaluation/conflict_common.py`, `sqlite_measure.py`,
  `conflict_probe.py`, `conflict_probe_v2.py`, `conflict_models.py`,
  `reliance_family_run.py`, `conflict_tables.py`, `conflict_local_models.py` (free-GPU
  runner) and `conflict_free_gpu.ipynb`; `paper/results/prereg_*` (protocol v1,
  amendment v2, locks, deviations); Appendix Z (Tables 71-74); tables
  `conflict-phase1.tex`, `conflict-phase2.tex`,
  `conflict-3a.tex`, `reliance-family.tex`; `code/tests/test_conflict_audit.py`. 78 pages, body ends
  on page 8; 242/242 reproduce checks; 211 tests; dataset manifest
  234 files (35,198 rows, 27,505,098 bytes); abstract 200 words.

## Latest additions (2026-12-24)

- **ARR R5 FIXABLE-gap pass: Limitations policy (2.c), three numeric fixes,
  rule sensitivity and sign/statistics clarity (2026-12-24, twelfth pass).**
  No new call, label or experiment. (i) Limitations now interprets only and
  cross-refers: every numeric result moved to the appendix that reports it, so
  no percentage, kappa or result digit remains in `paper/090-limitations.tex`.
  (ii) `assigned worse` keeps 59/59 (89/89 includes the 30 best-assigned);
  nine SQLite explanations misreport the training table (two call it
  "significantly lower"); Table 71 two-tier FPR regenerated at 1.9% from
  4/216 (`structural_robustness.py` now rounds from exact counts). (iii) The
  strictest rule rung 22/97 (22.7%) and the blind 35-38/97 sit beside 41/97
  in abstract, 5.3 and conclusion; sign conventions (V = loss(selector) -
  loss(a); d = -V, positive = worse) stated in each table; p values scoped as
  raw with Holm/BH in Appendix W; related work separates fixed-prediction
  faithfulness from evidence-grounded advice; body prose tightened. 75 pages,
  body ends on page 8; 228/228 reproduce checks; 185 tests.

- **Reviewer-v2 rigor pass: scope/power, rule ablation, proxy calibration,
  structural robustness (2026-12-24, eleventh pass).** Four new deterministic
  analyses on committed records only (no new model call, label or human
  response; portal, Kaggle and vault untouched):
  (i) `code/evaluation/scope_power_analysis.py`: per-block counter-defaults
  (kernel 3/20 blocks with the alternative better, mean -14.0%; SQLite 3/10,
  mean -8.5%) and the power of the held-out replay (80% power only for effects
  >=127% kernel / >=37% SQLite; 20% effect needs 733 pooled kernel or 30
  SQLite blocks; 7%/33% power at the measured grid); Appendix O, Table 43.
  (ii) `code/evaluation/rule_ablation.py`: overstatement and gate-rule ladder
  (97 claims: 41/28/35/22 of 97; blind 60 gate 30/3/0/27 -> 25/0/5/30 with the
  8/10 rule, drop-both 10/0/20/30; Task B 14/1/0/12; eight judges' union
  18/28 -> 14/16 under drop-both, BA 0.47-0.68 -> 0.44-0.57); Appendix U.1,
  Table 57.
  (iii) `code/evaluation/proxy_calibration.py`: proxy validation on the blind
  60 (TP14/FP4/FN16/TN26; sens 46.7%, spec 86.7%) with predictive-value
  (0.381+0.397p) and Rogan-Gladen corrections (identified for p in
  [13.3%,46.7%]); all 15 claimed rankings hold under PV and none reverses under
  RG (12 preserved, 3 ties at the boundary); paired McNemar tests; Appendix
  S.2, Table 49.
  (iv) `code/evaluation/structural_robustness.py`: 12 surface perturbations of
  the 432-statement benchmark (10 label-preserving ones identical: literal
  192/11, structural 216/0; discourse marker and missing final period move only
  the router / abstain path), nested source/template hold-out (theta=0 on all
  6/27 folds), and the anatomy of the Task B re-reading (2 duplicate groups;
  9 of 10 gate-reread disagreements are the 9 human-boundary items, one
  elsewhere is S27/B55; majority alignment leaves 18/27 unchanged); Appendix Y,
  Table 71.
  Body edits: C1-C10 fixes (Appendix U/Y cross-ref, judge union wording,
  abstract/conclusion denominators and 198 words, Table 39 unit, Table 5
  SQLite denominator, URL in a footnote, Phi-4 parameter source, definitions in
  section 4, related-work paragraph on ALICE/AIS omissions), Table 5 and the
  regimes/details/gate tables re-typeset at 6.4-8.1 pt. Body ends on page 8
  (75 pages total); 227/227 reproduce checks; 184 tests; new tests
  `code/tests/test_r3_robustness.py`; dataset manifest 207 files
  (24,504 rows, 23,334,435 bytes).

- **Soundness/Excitement research pass: structural paraphrase gate, reliance
  units, epsilon>0 regime map (2026-12-24, tenth pass).** Three new
  deterministic analyses on committed records only (no new model call, label
  or human response; Kaggle/vault untouched; the submission portal not touched):
  (i) `code/evaluation/paraphrase_gate.py` + `gate_paraphrase_audit.py`: a
  structural claim-graph layer over the frozen literal gate closes the
  constructed benchmark's paraphrase gap (0/24 -> 24/24) and over-flags
  (11/216 -> 0; TPR 100%, FPR 0%, kappa 1.00) with nested leave-one-source-out
  (6 folds) and leave-one-template-out (27 folds) selecting theta=0 on every
  fold (out-of-fold 216/216, 0 FP); lexical router AUROC 0.972 (char cosine),
  sweep theta=0.5 TPR 99.1%/FPR 1.9%; on labelled rationales the layer
  alone matches 54/60 blind (LLM-checked; kappa 0.80, 3 abstain), 26/27 Task B, 33/38
  unseen and the two-tier router equals the literal gate (57/60, 26/27,
  32/38). `code/evaluation/results/gate-paraphrase/summary.json`, Table 7 and
  Appendix Y (Tables 65-66).
  (ii) `code/evaluation/reliance_cluster_audit.py`: non-estimability is
  exactly citing the single table item (5/5 vs 0/5 models, Fisher p=0.0079);
  effective units are 24 seeds = 13 (model, explanation) units = 5 models
  (insurance ICC 1.0; design effect 4.8/1.85): 5/24 seeds, 1/13 explanation
  units (CP 0.2-36.0%) and 1/5 models (CP 0.5-71.6%); Phi-4 4-bit quotes 6/6
  cited values verbatim; split-table redesign collapses to 2/23 and 1/28
  explanation units. Table 24 and Appendix I.1.
  (iii) `code/evaluation/epsilon_regime_map.py`: Proposition 7 (decision value
  under selector error V<=rho<=2eps; paired-interval upper bound) and the
  seven-regime map (kernel 45/50 optimal, selector error 3/20; SQLite conflict
  21/27 leave, V CI [-47.3,+6.1], upper bound +6.1%; format shifts 10/30,
  0/28, 0/30, 15/30; agreeing-evidence 405/410). Table 5 (Table 41 for details) and Appendix O.1.
  Body ends on page 8 (68 pages total); abstract 199 words; 211/211 reproduce
  checks; 178 tests; new tests `code/tests/test_novelty_audits.py`; dataset
  manifest 203 files.

- **Disagreement decomposition and gate baselines (2026-12-24, ninth pass).**
  `code/evaluation/disagreement_audit.py` recomputes from the released label
  sheets: (i) the 21 pairwise disagreements of the 97-claim blind panel by
  cause (10 parenthetical-scope reads of ``all retrieval runs (runs 0--5)''; 4
  part-whole boundary; 3 significance strictness; 2 range basis; 2 stale
  blind-sheet rows), the non-author majority rate 36/97 against the
  author-verified 41/97 (exact McNemar p=0.0625), and binary kappa after
  excluding those rows (0.808->0.848->0.954 for annotator 2; 0.871->0.977 for
  annotator 3); (ii) the Task B two-reading agreement beyond kappa (PABAK 0.33,
  Gwet AC1 0.36, positive/negative agreement 72.7%/57.1%, exact McNemar 0.180,
  complete/incomplete 66.7% each, duplicate texts mixed 2/2 for the second
  reading vs 0/2 for the first). `code/evaluation/gate_baseline_audit.py`
  scores trivial number-only and keyword-only checkers and token-Jaccard
  overlap against the frozen gate on stress-432 and the three labelled
  sets (blind-60 LLM-checked; Task B and unseen human). New Appendix X (Tables 58-60); body adds two short pointers; tests in
  `code/tests/test_disagreement_audit.py` and `test_gate_baseline_audit.py`.
  No new model call, label or human response was created.

## Earlier additions (2026-12-23)

- **AR block W/Q hardening: multiplicity, provenance audit, transfer conditions
  (2026-12-23, eighth pass).** `code/evaluation/multiple_comparison_audit.py`
  recomputes every quoted p value from the committed counts and reports
  Holm-Bonferroni and Benjamini-Hochberg adjusted values for the 15 primary
  tests and all 39 quoted tests (Appendix W, Tables 56-57); the body adds the
  multiplicity paragraph, a provenance-audit table (Table 4), reliance CI/Wilson
  text, transfer conditions, and direct answers to the reviewer's questions on
  primary labels, the 86-item kit, the powered reliance design, the gate's
  deployment scope and the non-preregistered scale trend. No new model call,
  experiment, human response or label was created.

- **Data & Artifact Card and offline dataset audit (2026-12-23).**
  [DATA_CARD.md](DATA_CARD.md) documents every released data file (234 files,
  35,198 rows, 27,505,098 bytes) with a SHA-256 manifest
  (`data/MANIFEST_SHA256.csv`), a machine-readable audit
  (`data/dataset_audit.json`), hygiene checks (0 JSONL/JSON parse errors,
  0 NaN/Infinity tokens, 0 ragged CSV rows), exact corpus counts (8,000
  controlled wake-up events, 9,600 kernel events, 3,000 local operations,
  250 main-audit LLM calls / 249 valid, 97 claims / 41 misstated, reliance
  power 5 of 10 non-estimable and 0% power at five seeds), the 86-item
  non-author kit status (two returned responses from self-identified
  non-author volunteers, 86/86 items each; blinded kit
  templates not in the repository, returned sheets and a label-only join in
  `paper/annotation-nonauthor-kit/`) and
  honest model/snapshot provenance (local GGUF weight SHA-256; no immutable
  provider snapshot for hosted calls). Verify offline with
  `python3 scripts/audit_semantos_data.py --check`; tests are in
  `code/tests/test_data_audit.py`.

- **Frozen non-author human-evaluation protocol (2026-12-22).** A three-sheet,
  86-item non-author blind kit (`A_unseen38` 38 + `B_taskB27` 27 + `C_extra21`
  21; shuffle seed 20261223, empty response columns, SHA-256 checksums in
  Appendix V, Table 54) is prepared and frozen locally (the kit files and
  manifest are not bundled in this anonymous repository); before any return the kit
  had no responses, and the author's blind readings are
  not substituted as independent non-author validation. **Update 2026-12-28:**
  a first response was returned by a self-identified non-author volunteer (R1; 86/86 items; A 26/38, B
  15/26 excluding one Unclear, C 21/21 matching the programmatic verdict;
  gate agreement 34/38 and 25/26, κ 0.77 and 0.92); the returned sheets and a
  label-only prior join are committed under `paper/annotation-nonauthor-kit/`
  and scored by `code/evaluation/score_nonauthor_kit_returns.py`. **Update
  2026-12-29:** a second response (R2; 86/86 items; A 23/37 excluding one
  Unclear, B 14/26 excluding one Unclear, C 19/21) was returned by a second
  self-identified non-author volunteer; R1 vs R2 κ = 0.820 (A), 1.000 (B),
  0.741 (C); both respondents' identities, qualifications and workflow are
  unrecorded (a supplementary two-rater check only). The leak-free
  schema/return-sheet validators and the analytical precision/power numbers
  quoted in Appendix V (Table 53) are in `code/evaluation/human_eval_protocol.py`,
  with tests in `code/tests/test_human_eval_protocol.py`.

- **Formal account (Definition 1; Propositions 2–6).** Definition 1 models an
  evidence-grounded advice pipeline as a tuple (E, A, ℓ, s, π) with the audit
  vector (decision value, citation validity, claim error).
  Proposition 2 gives the decision-value estimation-error bound and the
  independence of the three promises, Proposition 3 the identification limit of
  free choice, and Proposition 4 the invariance of per-citation scores to the
  uncited remainder. Proposition 5 states the selective-grounding witness
  (measured runs: m = 10 blocks, w = 2), the optimality of one-sided citing
  under mean per-citation support, and an Ω(m) inspection lower bound without
  aggregate summaries. Proposition 6 gives the residual-risk identity of a
  sound rule gate (Appendix U; §4 and §5.6).
- **Deterministic verify–repair–abstain gate (`code/evaluation/verifier_gate.py`).**
  Reading the full evidence and the saved answer, the gate checks unsupported
  numbers and units, ranges against the all-run or cited-run min–max, table
  attribution, superlatives, significance words, universal quantifiers and
  frequencies, false comparisons and one-sided citation lists. Each flag
  carries an exact-span replacement (applied right to left and re-checked);
  explanations with an ungroundable number are blocked instead. On the 60
  blind LLM-checked labels (Claude, not human annotation) the gate agrees on 57/60 (TP 30, FP 3, FN 0, TN 27,
  κ = 0.90), against 66.7% (κ = 0.33) for the automatic proxy and 80.0%
  (κ = 0.60) for the Gemini-3.1-Flash-Lite judge. The 27 explanations it
  passes carry 0 LLM-flagged misstatements (95% Wilson upper bound 12.5%) against
  50.0% overall. It flags exactly the 25 of 27 full-context explanations with
  a verified misstated claim (κ = 1.00), flags 181 of 330 variant explanations
  (179 repaired clean, 2 blocked; 245/245 one-sided citation lists cleared),
  and in the 50 main answers repairs 47 explanations and 46 one-sided lists
  without changing any decision (50/50; 330/330). On held-out data and sheets
  not used to fit the rules (SQLite Task B, kernel instances, added hosts,
  controls, assigned-decision template; 431 explanations) it agrees with 26 of
  27 independent blind SQLite labels (κ = 0.93), flags 269, repairs 262 clean,
  blocks 7 and changes no decision; an atomic audit of the 270 non-blind
  variants splits 1,015 decimal tokens (3 unsupported) and 219 rule flags, with
  146 of 148 repairs clean, 2 blocked and 270/270 decisions unchanged.
  Results: [code/evaluation/results/verifier-gate/summary.json](code/evaluation/results/verifier-gate/summary.json),
  [held-out](code/evaluation/results/verifier-gate-heldout/summary.json),
  [270-variant audit](code/evaluation/results/verifier-gate-audit/summary.json).
- **LLM (Claude) check of variant explanations (not human annotation).** The 60-item stratified sample
  of the 330 variant explanations was filled by an AI assistant (Claude, claude.ai chat, 2026-12-20) as an LLM check of the blinded sheet: 30/60 explanations
  misstated the evidence (50.0%, Wilson 37.7–62.3%; post-stratified 50.4%).
  Agreement with the automatic proxy is 66.7% (κ = 0.33) and with
  Gemini-3.1-Flash-Lite 80.0% (κ = 0.60). See
  [paper/annotation-variant-blind/](paper/annotation-variant-blind/) and
  `code/evaluation/results/model-audit-summary/variant-blind.json`.

## Verification (latest revision)

```bash
python3 scripts/audit_semantos_data.py --check        # manifest, hygiene, 283 files, 2 kit responses
cd code && python3 -m pytest -q                       # 322 passed
python3 code/evaluation/reproduce_paper.py            # 315 of 315 checks passed
python3 scripts/check_pdf_anonymity.py paper/main.pdf # text, metadata, links clean (98 pages)
```

The rebuilt single-PDF `paper/main.pdf` (Tectonic 0.15.0, 2027-01-01; 98 pages) passes the
same checks as `make check` (0 overfull boxes, no undefined references, PDF
anonymity clean); the earlier pdflatex build passed `make pubcheck` (official
`aclpubcheck` on a `[final]` build: All Clear). The anonymous release builder scans every released text file
(`python3 scripts/make_anonymous_release.py --out <new-dir>`: 530 files, no
identifying content).

## Quick start

Python 3.10+ with `numpy`, `scipy` and `matplotlib`:

```bash
pip install numpy scipy matplotlib
python3 scripts/audit_semantos_data.py --check   # 283 files, hygiene clean, 2 kit responses
python3 code/evaluation/reproduce_paper.py    # 315 of 315 checks passed (~40 s, CPU, no API key)
cd code && python3 -m pytest -q               # 322 passed
```

The reproduction script copies `code/evaluation/results/` to a temporary
directory, reruns every analysis on the raw logs, and compares the regenerated
LaTeX tables byte for byte with the files the paper includes.

### Build the paper

```bash
cd paper
make            # pdflatex + bibtex -> anonymous [review] main.pdf (UTC-stamped)
make tectonic   # Tectonic alternative when pdflatex/bibtex are not installed
make check      # overfull/undefined checks and scripts/check_pdf_anonymity.py
make pubcheck   # aclpubcheck on a [final] build (requires: pip install aclpubcheck)
make release    # anonymous supplementary release via scripts/make_anonymous_release.py
```

| Path | Contents |
|---|---|
| [ARTIFACTS.md](ARTIFACTS.md) | Reviewer guide: one-command reproduction, result-to-data map, data statement, applying the audit to another advisor |
| [DATA_CARD.md](DATA_CARD.md) | Data & Artifact Card: released data files (SHA-256 manifest, row counts, hygiene), 86-item kit status (two returned responses from self-identified non-author volunteers), model/snapshot provenance |
| [data/](data/) | `MANIFEST_SHA256.csv` (per-file path, group, format, rows, bytes, SHA-256) and `dataset_audit.json` (machine-readable audit) |
| [paper/](paper/) | Manuscript sources (`main.tex`, section files, appendices) and built PDF; `paper/README.txt` describes the build and section map |
| [code/](code/) | Prototype, regression tests and measurement tools |
| [code/evaluation/](code/evaluation/) | Audit analyses, verifier gate and measurement tools; `code/evaluation/README.md` documents them |
| [code/evaluation/results/local-2026-09-26/](code/evaluation/results/local-2026-09-26/) | 3,000 measured operations, environment, hashes and statistics |
| [Kernel experiment](code/evaluation/results/kernel-local-2026-09-26/summary.md) | Per-process timer-slack/affinity interventions |
| [Controlled follow-up](code/evaluation/results/controlled-2026-09-26/summary.md) | Frozen selectors, gate confusion counts, real restoration and source lineage |
| [BO/RL baselines](code/evaluation/results/optimizer-baselines-2026-09-27/summary.md) | Matched-budget random search, epsilon-greedy, UCB1 and GP-EI BO replayed on the recorded training runs |
| [Model audit](code/evaluation/results/model-audit-summary/summary.md) | Four local models (Qwen2.5-7B/14B, Llama-3.1-8B, Phi-4) and six hosted ones (Llama-3.3-70B, Qwen3-235B, DeepSeek-V3.2, Nemotron-3-Ultra-550B, Gemini 3.8 Flash, Gemini 3.1 Pro preview) on the frozen follow-up evidence, held-out replay, deletion controls and a claim check (labels drafted with an AI assistant, verified by an author; three blind annotators, kappa 0.92, 0.86 and 0.885; Fleiss 0.859) |
| [Verifier gate](code/evaluation/results/verifier-gate/summary.json) | Deterministic claim-to-evidence gate: blind-label agreement, repair and abstain counts on the 330 variants and the 50 main answers |
| [Held-out gate](code/evaluation/results/verifier-gate-heldout/summary.json) | Frozen-rule out-of-sample evaluation: SQLite Task B independent blind labels (26/27), kernel instances, added hosts, controls and assigned-decision template (431 answers) |
| [270-variant audit](code/evaluation/results/verifier-gate-audit/summary.json) | Atomic-claim audit of the 270 non-blind explanations: rule flags, decimal checks, repair fidelity and outside-grammar candidates |
| [Blind variant audit](paper/annotation-variant-blind/RESULTS.md) | 60-item blind LLM (Claude) check of variant explanations (not human annotation; sheet, key, guidelines and results) |
| [Blind extension audit](paper/annotation-blind-extension/RESULTS.md) | Second blind reading (27 Task B + 38 unseen items, IAA) and 28-pair reader evaluation of repaired explanations (sheets, key, results) |
| [Database task](code/evaluation/results/domain-sqlite/) | SQLite synchronous × journal mode task: measured runs, answers and explanations |
| [scripts/](scripts/) | Dataset audit (`audit_semantos_data.py`), PDF anonymity check (`check_pdf_anonymity.py`), reference check and anonymous-release builder |
| [Earlier audit attempt](code/evaluation/results/model-audit-2026-09-26/status.json) | Recorded backend failure (kept as history) |

Training selected the baseline configuration in both kernel experiments; no
selected-policy gain was observed. Matched-budget BO and RL baselines converge on
the same configuration (98-99% of seeds at 40 evaluations) and lose with fewer. Ten LLMs, from 7B open-weight to hosted frontier models, given the same frozen evidence did not
improve on the default either: all but Llama-3.1-8B chose it, Llama-3.1-8B chose
a configuration that is worse on held-out replay, and many quantitative
explanation claims misstate the evidence despite valid citations (16 of 28 for
the local models, 25 of 69 for the hosted full-context explanations; 41 of 97
audited claims overall). Citations
are one-sided: 252 of 260 cited retrieval runs belong to the chosen
configuration, and 209 come from the first half of the evidence list
([`citations.json`](code/evaluation/results/model-audit-summary/citations.json)).
Explanation faithfulness remains unestablished.

## License

Unless a file states otherwise, the code, measurement data, prompts, annotations
and documentation in this repository are licensed under the
[Apache License 2.0](LICENSE).

Exceptions:

* `paper/acl.sty` and `paper/acl_natbib.bst` are the official ACL style files
  from [acl-org/acl-style-files](https://github.com/acl-org/acl-style-files);
  `acl_natbib.bst` is distributed under the LaTeX Project Public License, as its
  header states. They are included unchanged for building the paper.
* Model responses stored under `code/evaluation/results/model-audit-*/` were
  generated by third-party models (see the model audit summary). Their use may
  additionally be subject to each model's license and, for hosted models, the
  provider's terms of service. In particular, the Gemini responses are subject
  to Google's Gemini API Additional Terms, which make users responsible for how
  generated content is used and prohibit using the services to develop
  competing models.

Licenses of the models and tools used (checked 2026-10-01 against the model
cards and license files):

| Model or tool | License or terms |
|---|---|
| Qwen2.5-7B/14B-Instruct, Qwen3-235B-A22B-Instruct-2507 | Apache 2.0 |
| Llama-3.1-8B-Instruct, Llama-3.3-70B-Instruct | Llama 3.1 / 3.3 Community License |
| Phi-4 | MIT |
| DeepSeek-V3.2 | MIT |
| Nemotron-3-Ultra-550B-A55B | OpenMDW License Agreement 1.1 |
| Gemini 3.8 Flash, Gemini 3.1 Pro preview | proprietary; Gemini API Additional Terms via OpenRouter |
| llama.cpp, llama-cpp-python 0.3.35 | MIT |

All models were used for research inference only; no weights are redistributed.
