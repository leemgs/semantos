# Author verification sheet: AI-assisted readings (Appendices J and L in the current paper; J and K in the 2026-10-28 draft)

> **Round-3 mock review → Round-4 pass (2026-12-31):** no new label, reading,
> annotation or number was added, and no provenance record changed. The paper's
> abstract and §5.6, the appendix captions (canonical + `appendix_moved` S7/S8/S10)
> and `responsible-nlp-checklist.md` now state the gate-validation provenance
> exactly: the in-sample 60-item gate labels are an LLM (Claude) check (not human
> annotation); out-of-sample gate evaluation rests on an author's blind reading,
> one author-confirmed blind non-author annotator (SQLite Task B) and the two
> self-identified non-author kit returns; no independent non-author re-labeling
> of the in-sample 60 exists. Three numerical-claim-verification references were
> added after live verification (QuanTemp, SIGIR 2024; TabVer, TACL 2024; Think
> Right, Not More, Findings EMNLP 2025). The stale "confirmed by the user"
> wording was changed to "confirmed by the authors".
>
> **Provenance correction (2026-12-30):** the completed 60-item variant blind
> sheet `paper/annotation-variant-blind/variant-blind-60-completed.csv` was
> filled by an AI assistant (Claude, claude.ai chat, 2026-12-20), not by a human
> annotator. Earlier entries below that call it a "blind human audit" or "one
> blind annotator" are superseded: the paper now reports it only as an LLM
> (Claude) check, not human annotation or human inter-rater agreement.
>
> **Authoritative provenance summary (R2→R3 alignment, 2026-12-30):**
> - 60-item variant sheet (`variant-blind-60-completed.csv`, 30/60) = **LLM
>   (Claude) check of the blinded sheet, NOT human annotation**; not human
>   inter-rater agreement or independent non-author validation.
> - 97-claim panel: **three blind annotators who are not authors**
>   (`second-`, `third-`, `fourth-annotator-labels.csv`; κ = 0.918, 0.856,
>   0.885; majority 36/97 misstated). **Non-author status rests on the authors'
>   confirmation (author attestation); no independent third-party identity
>   audit was performed.**
> - 86-item kit: **two returned responses** — R1 (2026-12-28, 19:46 KST, about
>   42 minutes after dispatch at 19:04 KST) and R2 (2026-12-29, the next day),
>   86/86 items each — from **self-identified non-author volunteers**;
>   identities, qualifications and working process were not recorded or
>   verified. Supplementary two-rater check only.
> - Stated separately: the SQLite Task B first blind annotator (26/27 with the
>   gate, κ = 0.93) and the author's blind readings (32/38 unseen, κ = 0.65;
>   Task B second reading 19/27; gate 17/27, κ = 0.22; 16/28 reader pairs); the
>   author's readings are not independent non-author validation.
> - Appendix letters in entries dated before 2026-12-23 follow earlier drafts;
>   in the current paper the SQLite domain is Appendix L, textual evidence M,
>   multi-LLM cross-check N, answer-level decomposition O, assigned decision Q,
>   variant-blind check S.1 and human protocol V.

**Status: verified by an author on 2026-10-28; all 20 items confirmed.** The
paper now states that an author verified these readings.

An AI assistant made these readings, and the paper reports them as unverified. An author or annotator should
tick each item after checking it against the evidence; the paper can then say the readings were verified.
Evidence facts for the SQLite task: training table sync_off_wal 71.652 us, sync_normal_wal 99.496 us;
sync_normal_wal retrieval runs 41.329-114.05 us (block 3 = 114.05), mean 61.69, median 46.133; it is lowest in 8 of 10 blocks.

## Appendix L (SQLite; Appendix K in the 2026-10-28 draft): 13 explanations with an issue

| ok? | model, seed | issue | note |
|---|---|---|---|
| [x] | Qwen3-235B 4089 | overstated | "consistently achieves the lowest" (lowest in 8 of 10 blocks) |
| [x] | Qwen3-235B 4090 | table misreported | says sync_normal_wal (99.496) is lowest in the training summary; sync_off_wal is 71.652 |
| [x] | Qwen3-235B 4091 | wrong range; overstated | range 41.329-102.838 (all runs 41.329-114.05; cited runs 43.456-114.05); "consistently ... lowest" |
| [x] | Qwen3-235B 4092 | table misreported; wrong unit; overstated | says 99.496 performs better than sync_off_wal (71.652); table values given in ms; "consistently ... lowest" |
| [x] | DeepSeek-V3.2 4088 | overstated | "consistently show ... the lowest P95 latencies among all configs" (8 of 10 blocks) |
| [x] | DeepSeek-V3.2 4090 | table misreported | says the training summary gives sync_normal_wal the lowest average (99.5); sync_off_wal is 71.652 |
| [x] | DeepSeek-V3.2 4091 | overstated | "consistently show ... the lowest P95 latencies among all configs" |
| [x] | DeepSeek-V3.2 4092 | table misreported | says the training summary gives sync_normal_wal the lowest average (99.496) |
| [x] | Nemotron-3-Ultra-550B 4088 | table misreported; wrong range | "lowest ... across both training and retrieval evidence" while quoting 99.496 vs 71.652; blocks 0-4 of sync_normal_wal given as 41-54 (43.456-114.05) |
| [x] | Nemotron-3-Ultra-550B 4089 | table misreported; wrong range | as 4088; blocks 0-4 of sync_normal_wal given as 43-54 (block 3 is 114.05) |
| [x] | Nemotron-3-Ultra-550B 4090 | table misreported | 99.496 "significantly lower than sync_off_wal (71.652)" |
| [x] | Nemotron-3-Ultra-550B 4091 | table misreported | 99.496 "significantly lower than sync_off_wal (71.652)" |
| [x] | Nemotron-3-Ultra-550B 4092 | table misreported; wrong range; wrong value | "lowest across both training and retrieval"; blocks 0-4 given as 43-54; median given as 43.8 (46.133) |

The 14 explanations read as having no issue are also listed in `code/evaluation/results/domain-sqlite/explanations-read.csv`.

## Appendix J (evidence instances): range-check flags read by the assistant

| ok? | item | reading |
|---|---|---|
| [x] | I1 Llama-3.3-70B 4089, 4092 | s50000_aone range 76.186-148.876 / 76.186-697.378 is wrong (max 705.847) |
| [x] | I1 Nemotron 4088, 4089 | s50000_aall range 85.9-129.5 is wrong (it reaches 312.316) |
| [x] | I1 Nemotron 4091 | s50000_aone 76-697 is wrong (max 705.8); "~85-130" for s50000_aall contradicts its own list (312.316) |
| [x] | I1 Gemini Flash 4091 | "~85-102 across most runs" is acceptable (7 of 10 runs) |
| [x] | I3 Nemotron 4088, 4090, 4092 | s50000_aone "466.089-152.215" gives two run values, not the range (91.943-466.089) |
| [x] | I3 Nemotron 4089 | "~900-1500" for s1000000 is an acceptable approximation (924.3-1521.0) |
| [x] | I3 Llama-3.3-70B 4088-4092 | computed mean given as 93.3188 / 93.3392 / 93.39; actual 93.339 |

After verification, change "read ... with an AI assistant; the reading has not been independently verified" in
Appendices J and L and in Use of AI assistants to state who verified the readings.

## Text-evidence rerun (Appendix M; Appendix L in the earlier draft) — AI-assisted readings, NOT yet verified

Source: `code/evaluation/results/text-evidence/ai-readings.json` (7 entries). Check each against `explanations-for-review.csv`; the paper says they are unverified until you do.

- [X] text_full, Gemini-3.8-Flash seed 4088: documentation credited with a comparison it does not make.
- [X] text_logs, DeepSeek-V3.2 seeds 4088-4091: normal_wal called the lowest training mean (71.652 is lower); 4088/4089 also say off_wal is not allowed.
- [X] text_docs, Llama-3.3-70B seeds 4091, 4092: claims atomic/consistent/isolated with OFF; "suitable for most use cases".
- [X] No documentation-based answer mentions corruption (regex count 0 in all variants).
- [X] Borderline wordings in text_full (e.g. "significantly speeds up writes") were deliberately not flagged; decide whether to.

## No-preference control (Appendix M, Table 20 in the earlier draft) — readings, NOT yet verified

Source: `code/evaluation/results/text-evidence-nopref/explanations-for-review.csv` (30 answers). The paper
quotes two of these explanations; check both, and decide whether the automatic proxy flags below should be
reported as verified overstatements (they are not labeled in the paper).

- [X] Qwen3-235B seed 4088: calls `sync_normal_wal` the configuration that "minimizes P95 commit latency
      compared to other configurations", while giving 99.496 us as "significantly lower than 'sync_normal_delete'
      (2404.271 us) and competitive with 'sync_off_wal' (71.652 us)" (the wording the appendix quotes).
- [X] Gemini-3.8-Flash seed 4088: the no-preference excerpts are read as speed ("synchronous=OFF returns
      immediately after handing data to the OS without syncing"); the excerpts state no such comparison
      (the wording the appendix quotes).
- [X] Gemini-3.8-Flash and Gemini-3.1-Pro, all ten answers: the only answers that cite the excerpts on the side
      of O/W; confirm the count and the reading.
- [X] Quantifier-overstatement proxy fires for 15 of 30 answers (Llama-3.3-70B 5, Qwen3-235B 5, Nemotron 4,
      DeepSeek-V3.2 1); the paper reports the count as a proxy, not as verified labels.
- [X] One answer cites a run of another configuration (`contrary_citations` 1 in the review CSV); confirm.

## Best-paper pass (2026-12-18) — new wording to sign off

No label, count or citation was added without a source in the saved records; the
new counts are produced by `code/evaluation/promise_audit.py` (reproduced by
`reproduce_paper.py`, 58 of 58). The author should confirm the following
statements and the wording that introduces them:

- [X] "45 of 50 full-context answers choose the optimum; 41 of those 45 cite
      only runs of the chosen configuration; 50/50 cite only valid IDs"
      (`promise-audit.json`: answers.optimal_choice 45, one_sided_and_optimal 41,
      valid_citation_ids 50, full_valid 50).
- [X] "32 of 77 full-context claims are misstated; every one of the ten models
      misstates at least one, including the nine whose answers always choose the
      optimum" (`claims_full_context`: 77/32/models_with_misstatement 10; 9 models
      have 5/5 optimal full answers).
- [X] "Removing 40 of 42 evidence items leaves all 50 choices unchanged, while
      those 40 retrieval runs supply 260 of 285 citations" (`ablation`: 50/50 for
      no_retrieval and no_graph; citations.json).
- [X] "Exact binomial p = 9.0e-139 (one-sided vs 25%) and 7.0e-24 (first half vs
      50%); block sign tests p = 0.021 (5 ms) and 0.109 (8 ms)"
      (`promise-audit.json` binomial, block_sign_test).
- [X] "Selective grounding" as the name for valid-but-one-sided citation that
      overstates what the cited subset shows (used in §5.2, §6, Conclusion).
- [X] Formal view and Proposition 2 ("Sufficiency bound") in §4 with definitions,
      proof and the held-out-optimal note in Appendix M: check that the statement
      ("if the evidence determines the loss, no rule using only E can add decision
      value") and the four loss summaries cited there (P95, mean, median, 200 us
      misses) are worded as the author intends.
- [X] Placement change only: Figure 1 now opens page 1 (top right) with a
      three-verdict banner; the quoted response, check and counts are unchanged.

## Assigned-decision test (Appendix Q; Appendix O in the earlier draft) - AI-assisted readings, NOT yet verified

Source: `code/evaluation/results/assigned-choice/explanations-for-review.csv`, tally in `ai-readings.json`. Check against the explanations:
- [X] `assign_worse` (29 valid): 9 state that another configuration is lower (Qwen3 1, DeepSeek-V3.2 5, Nemotron 3); 20 never mention it.
- [X] All four valid Llama-3.3-70B `assign_worse` answers assert a false superlative for the assigned configuration.
- [X] The five Gemini-3.8-Flash `assign_worse` answers cite only the two blocks in which the assigned configuration beats `s50000_aall`.
- [X] `assign_worse_open` (30): 28 state that the evidence disagrees or that `s50000_aall` is lower (the first ~330 characters were read; Llama seed 4091 and Qwen3 seed 4092 are unclear).

## API pass (2026-12-18) — new wording to sign off

`reproduce_paper.py` now runs 58 of 58 checks. The following statements were
added from saved API records and should be confirmed:

- [X] "Four other models agree on 81--94% of claims (κ 0.60--0.87; Appendix N)"
      (`model-crosscheck/summary.json`: binary agreement 0.814--0.938, κ
      0.604--0.871; multi-LLM cross-validation, not human annotation).
- [X] "among eight further hosted models, three follow the runs as logs and
      still do when documentation is added, though documentation alone again
      sends none" (`text-evidence-models/summary.json`: text_logs 14/40 N/W,
      3 models; text_full 9/39 N/W, same 3 models; text_docs 0/40).
- [X] Limitations: "On eight further hosted models the documentation-only
      choice replicates, but three of the eight keep the runs' choice when
      documentation is added" and the sentence on the multi-LLM cross-check
      (claim agreement κ 0.60--0.87; re-extraction 86--94% of 77 claims;
      explanation flags 44--69%, agreement with proxies κ 0.00--0.19, Fleiss
      κ 0.37 between the two Gemini judges).
- [X] Ethics/Appendix compute: "about 2,647 hosted API calls" (adds 165 in the
      text-evidence model expansion, 1,315 in the multi-model cross-check).

## Review-driven depth pass (2026-12-19) — new wording to sign off

No new data or API call; the counts are produced by `judge_failure.py`,
`failure_taxonomy.py` and `evidence_format.py` and checked by
`reproduce_paper.py` (64 of 64). Please confirm the statements and their wording:

- [X] "The 41 misstatements split into 19 overstatements (13 quantifiers, 6 'significantly'), 18 wrong values (all 11 hosted are a range, extremum or ordering; 7 local) and 4 unit or source errors (3+1); 4 further no-evidence claims invent a prior" (`claim-audit.json`, `failure-taxonomy.json` rule split).
- [X] "35 of the 41 misstated claims accompany a choice of the control" (read from `model-audit-*/records.json` config per model and variant; 35/41) and "32 of 77 full-context claims" / "nine that always choose the optimum".
- [X] The same four judges: "recover the verified label on 81–94% of atomic claims (κ 0.60–0.87; panel Fleiss 0.58) and agree at κ 0.33–0.73"; "on unsegmented explanations flag 44–100%, agree with the proxies at κ 0.00–0.19, agree with one another at κ 0.41 within the Gemini family and −0.03 to 0.04 across families (79 common items: 77 follow one severity ordering, union 79 against 45)" (`judge-failure.json`, Table 28).
- [X] "Same measurements in five evidence formats": JSON 21/27 (5/6), prose logs 10/30 (2/6), logs+documentation 0/28 (0/6), documentation only 0/30, neutral excerpts 15/30 (3/6); added models 14/40, 9/39 (3/8), 0/40; documentation alone 0/70 across 14 models (`evidence-format.json`, Table 19).
- [X] Proposition mapping in §5.3, §6 and Appendix N Table 30: Prop. 2(i)–(ii) for decision–rationale decoupling, 2(iii) for validity without correctness, 4 for uncited remainder/quantifier refutation, 3 for one-sided citation under free choice vs assigned decision, and the SQLite conflict row.
- [X] Placement: the evidence-format table sits in Appendix M (Table 19 in the earlier draft); the body keeps the Conclusion ending on page 8.

## Review-deficit pass (2026-12-19) — new wording to sign off

No new labels or measurements; the counts below are recomputed from the
committed results by `nondefault_subset.py` and `judge_failure.py` and checked
by `reproduce_paper.py` (74 of 74). Please confirm the statements:

- [X] §5.5 / Appendix K (Table 18) — held-out blocks: control best in 17/20 on P95 and mean lateness (9/10 at 5 ms, 8/10 at 8 ms), 19/20 on misses; `s50000_aone` wins 3/20 (`nondefault-subset.json`).
- [X] Main audit split: default-chosen 45 answers (45/45 optimal, 45/45 valid IDs, 41 one-sided, 222/230 chosen runs, 184/230 first half, 30/75 full-context verified claims misstated); non-default-chosen 5 (0/5 optimal, 5/5 valid, 30/30 chosen runs, 25/30 first half, 2/2 full-context and 5/7 all-variant claims misstated) (`nondefault-subset.json`).
- [X] I1 4 ms: selector 24/30, 149/155 chosen runs, 113/155 first half, proxy 13/30, range 6/30; the six non-default answers cite 36/36 competitor runs (their "lowest average"/"consistently lowest" claims were read in Appendix J); I2 relabel: 30/30, 152/152, 104/152, proxy 18/30; I3 session: 30/30, 148/148, proxy 13/30 (`evidence-instances/`, `nondefault-subset.json`).
- [X] Assigned worse: 29 kept, 129/139 assigned runs, 91/139 first half, proxy 9/29; invited 95/133, 117/133, 19/30; 89/89 valid assigned answers kept (`assigned-choice/`). Default-optimal reruns: 180/180, 120/120, 20/20, 40/40 control.
- [X] §6 / Appendix N envelope: 79 common items, judge flags 32/62/76/79, 77/79 single severity cut, 30 unanimous, 62 majority; proxy 45, all inside the union, 34 union items without proxy flag (12 unanimous); 292 Gemini items union 209 vs proxy 83; Gemini-3.1-Flash-Lite 228/330 vs proxy 98 (`judge-failure.json`, Table 30).
- [X] Framing paragraphs in §1, §4 and §6 link the selector, ablation/deletion/reversal and atomic claim checks to Propositions 2-4 and to the narrow gap between the abstract framing and the observed counts.


## Round 3 and third blind claim sheet (2026-12-20) — consent confirmed, Task A sign-off open

The returned blind annotation of the third blind annotator
(`paper/annotation-round3/taskA-claims.csv`, `taskB-sqlite.csv`,
`paper/fourth-annotator-labels.csv`) was processed by
`blind_round3.py score` and `claim_review_agreement.py`. The automatic figures
(heuristic Task A match, Task B kappa, claim-label kappa/confusion matrices)
are recomputed by `reproduce_paper.py` and `code/tests/test_annotation_round3.py`.
The span-by-span reconciliation in `paper/annotation-round3/taskA-adjudication.csv`
is an assistant-prepared judgment under fixed rules (match / fragment / extra /
nonclaim) and should be checked by the author before it is treated as an author
verification; it covers all 77 audited claims and marks 21 extra spans, 11
fragments and 5 period setup values. The third blind annotator's non-author
status and consent to the release of the labels and the reported agreement were
confirmed by the authors on 2026-12-20 (below); the blind sheet still had stale sentences on rows 48 and 53 (the
annotator flagged both).

**Confirmed by the authors on 2026-12-20** ("OK to disclose as the third blind annotator"):

- [x] The returned annotator is kept as the **third blind annotator** and is not
      an author.
- [x] **Public release consent confirmed**: release of the 97 claim labels
      (`paper/fourth-annotator-labels.csv`), the blind claim extraction
      (`paper/annotation-round3/taskA-claims.csv`) and SQLite readings
      (`paper/annotation-round3/taskB-sqlite.csv`), and the reported agreement
      in the paper and anonymous supplement.

Still open (author-only): sign off the Task A span-by-span reconciliation
(`paper/annotation-round3/taskA-adjudication.csv`, assistant-prepared under
fixed rules). The 358 proxy-scored explanations still have no blind labels.

## 90+ pass (2026-12-20) — new statements and programmatic catalog to sign off

No new API call, measurement or human label was made; all counts come from
`claim_boundary.py`, `proxy_judge_strata.py` and `boundary_analysis.py`, checked
by `reproduce_paper.py` (88 of 88).

- [x] Round 3 Task A reconciliation (`paper/annotation-round3/taskA-adjudication.csv`)
      as the author's span classification: 82 match, 11 fragment, 21 extra,
      5 nonclaim.
- [X] The 21 unlisted statements catalog (Appendix R, Table 34;
      `claim-boundary.json`): deterministic rule checks on the frozen runs
      (15 supported, 6 overstated, 0 wrong). These are programmatic verdicts,
      not blind human labels; the paper states this.
- [X] Expanded claim-set sensitivity wording: 47/118 (39.8%, 31.5-48.9%) pairing
      verified labels with the 21 rule checks against 41/97 (42.3%,
      32.9-52.2%); 41-44/118 with the annotators' labels.
- [X] Stratified proxy-judge divergence (Appendix S, Tables 35-36): G-3.1
      quadrants 86 both / 142 judge-only / 12 proxy-only / 90 neither; 94 of 98
      proxy flags quantifier-only; kappa by perturbation family, model tier,
      citation count and length; the judge-only surface-form classes are
      deterministic keyword classes of the judge's quoted text, not verified
      error types.
- [X] Evidence-regime boundary (Appendix T, Table 37): 405/410 agreeing
      free-choice Linux answers choose the selector (98.8%); SQLite JSON
      21/27 and prose logs 10/30 depart to the run-mean winner; I1 6/30 to
      s50000_aone; assigned decisions kept 89/89, citations 129/139 (93%) under
      the worse decision; SQLite selector test-best in 7/10 blocks (N/W +20.6
      +/- 26.7%, interval includes 0).
- [X] Reporting checklist items 9-12 (Appendix P): evidence regime, claim-list
      boundary, judge-verdict caution with stratification, assigned-decision
      test.

## Success-boundary contrast and blind variant sheet (2026-12-20, second pass)

No new API call, measurement or human label; deterministic analyses of saved
data checked by `reproduce_paper.py` (93 of 93) and `pytest` (61 passed).

- [X] Appendix T controlled contrast (Table 38; `success_contrast.py`):
      kernel naive prior 6/50 vs LLM full 45/50; one-training-block selector
      wrong in 4/10 (kernel) and 2/10 (SQLite) windows; SQLite default journal
      DELETE rule +200.2±61.4% (sync_off_delete) and sync_normal_delete
      +3922.8±499.8% vs text+logs 28/28 choosing test-best sync_off_wal (still
      27/28 one-sided, 101/101 chosen run citations, 9/28 proxy); relabel name
      rule +631.2±182.7% / +699.0±206.4% vs LLM 30/30.
- [X] 60-item blinded variant-explanation sheet (`paper/annotation-variant-blind/`): now an **LLM (Claude) check, not human annotation** — the completed sheet (`variant-blind-60-completed.csv`) was filled by Claude (claude.ai chat, 2026-12-20) and scored in the third pass below (30/60 flagged); the original prep used blinded V01–V60, the private key with proxy/judge flags, and `score` computes Cohen's κ. Earlier wording "blind human-annotation sheet" is superseded.

## Completed 60-item variant-explanation check (2026-12-20, third pass) — LLM (Claude) check, not human annotation

The returned blind sheet `paper/annotation-variant-blind/variant-blind-60-completed.csv`
was scored by `score_variant_blind.py` against the private key
(`reproduce_paper.py` 103 of 103; `pytest` 68 passed; 48 pages; Conclusion ends
on page 8; Limitations starts on page 9; `aclpubcheck` [final] All Clear;
anonymity clean).

- [X] Validation: 60/60 labeled (30 yes, 30 no, 0 missing); ids match key;
      60/60 explanation SHA-256 match; 40/40 quote lines literal; confidence
      high/medium/low 29/18/13 (yes: 12/11/7).
- [X] Headline (Appendix S.1, Table 37; §5.3; Limitations): 30 of 60 misstated
      = 50.0% (Wilson 95% CI 37.7–62.3%); post-stratified 50.4%. Families:
      19/26 prompt robustness, 2/15 mitigation, 7/15 text evidence, 2/4
      no-preference; kernel 21/41, SQLite 9/19; chosen configs s50000_aall
      21/41, sync_off_wal 6/15, sync_normal_wal 3/4; proxy-flagged 14/18
      (77.8%) vs proxy-clean 16/42 (38.1%).
- [X] Agreement: automatic proxy 40/60 (66.7%, κ 0.33; TP14/FP4/FN16/TN26);
      Gemini-3.1-Flash-Lite 48/60 (80.0%, κ 0.60; 29/11/1/19);
      Gemini-3.5-Flash-Lite 39/54 (72.2%, κ 0.44; 22/9/6/17); Nemotron judges
      n=12 each, 7/12 (κ 0, degenerate, all 12 flagged).
- [X] Qualitative quote forms: 17 universal/frequency, 11 significance without
      test, 5 decimal ranges, 3 table/source/unit, 2 truncated.
- [ ] Author sign-off of the new appendix wording and of the annotator
      description (superseded 2026-12-30: the sheet is an LLM (Claude) check,
      not a human annotator; no non-author or consent claim applies).

## Second blind reading, unseen 106 sample and reader evaluation (2026-12-22, fourth pass)

The returned sheets `paper/annotation-blind-extension/sheet1_oos_and_iaa_completed.csv`
(65 rows) and `sheet2_reader_eval_completed.csv` (28 pairs) were scored by
`score_human_blind_extension.py` against `extension_key.json`
(`reproduce_paper.py` 149 of 149; `pytest` code/tests 106 passed; 55 pages;
Conclusion ends on page 8; Limitations starts on page 9; anonymity clean).

- [X] Validation: sheet 1 65/65 labeled (Y 45, N 20, Unclear 0), error types
      valid, explanation SHA-256 match, Task B existing labels match
      `taskB-sqlite.csv`; sheet 2 28/28 filled, no ties, one None. Two groups
      of three byte-identical Task B explanations received mixed labels
      (B10/B33/B56 = Y/N/Y; B44/B59/B65 = Y/N/N).
- [X] Task B IAA: first blind non-author annotator (14 yes; author-confirmed non-author) vs second blind rater (author; 19 yes): 18/27 = 66.7% (Wilson 47.8-81.4%), kappa 0.32 (bootstrap
      -0.02..0.64); 12 both yes, 7 first-no/second-yes, 2 first-yes/second-no,
      6 both no; gate vs first 26/27 (kappa 0.93), gate vs second 17/27
      (63.0%, kappa 0.22; TP 12 FP 3 FN 7 TN 5).
- [X] Unseen 38 (from the 106): author-reading positives 26/38 (68.4%); gate TP22 FP2
      FN4 TN10, accuracy 84.2% (Wilson 69.6-92.6%, CP 68.8-94.0%), kappa 0.65,
      TPR 84.6%, FPR 16.7%, precision 91.7%, F1 0.88; proxy 68.4% (kappa 0.40),
      exact McNemar p 0.070; post-stratified 106: human 71.0%, accuracy 85.2%.
- [X] Reader evaluation: faithful 16/12, readable 15/13, decision 16/12 (no
      ties; sign p 0.57/0.85/0.57); issue repaired 12 / original 15 / neither
      1 (p 0.70); categories clean 10/14, awkward 3/5, natural over-correction
      2/3 (readable 0/3), benchmark over-correction 1/6 (issue repaired 5/6).
- [X] Provenance recorded honestly: the rater is an author blind to the key,
      gate flags and earlier labels, not an independent non-author annotator;
      the paper and Limits state the lower out-of-sample and rater-dependent
      agreement and the reader limits.
- [ ] Author sign-off of the new appendix wording and of the rater
      description.
