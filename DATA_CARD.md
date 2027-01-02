# SemantOS — Data & Artifact Card

**Dataset name:** SemantOS evidence-grounded LLM-advice audit corpora, measurements and annotation sheets
**Version:** 1.1 (release of 2026-12-24; per-file hashes in [`data/MANIFEST_SHA256.csv`](data/MANIFEST_SHA256.csv), machine-readable summary in [`data/dataset_audit.json`](data/dataset_audit.json))
**Paper:** *Cited but Not Correct: Auditing Decisions, Citations and Claims in Evidence-Grounded LLM Advice* (anonymous ACL 2027 submission; sources in `paper/`)
**Language of documentation:** English.

This card documents every released data file of the SemantOS repository: what was
measured, from which model, with which splits and schemas, what the annotation
status is, and what the data may and may not be used to claim. It is a
Datasheet-style record of the **actual committed files only**. No observation is
imputed, simulated or invented: the 86-item non-author blind kit has **two
returned responses from self-identified non-author volunteers** (R1 and R2; 86/86 items each, committed byte-identically in
`paper/annotation-nonauthor-kit/`), and nothing here is presented as a human
label unless a committed sheet records it.

## 1. At a glance

| Quantity | Value | Where it is recorded |
|---|---|---|
| Released data files | **265** (27 CSV, 32 JSONL, 42 JSON arrays, 164 JSON objects) | `data/MANIFEST_SHA256.csv` |
| Total rows across files (JSONL lines + CSV data rows + JSON array elements) | **35,715** | `data/dataset_audit.json` → `summary.total_rows` |
| Total bytes | **29,222,423** (≈29.2 MB) | `data/dataset_audit.json` → `summary.total_bytes` |
| JSONL parse errors / JSON parse errors / NaN or Infinity tokens / ragged CSV rows | **0 / 0 / 0 / 0** | `data/dataset_audit.json` → `hygiene` |
| Controlled wake-up events (200 grid runs + 80 staged runs) | **8,000** | `corpora.kernel_controlled.wake_up_events` |
| Temporal-holdout kernel events (120 runs) | **9,600** | `corpora.kernel_local.wake_up_events` |
| Local baseline operations | **3,000** | `corpora.local_baseline.operations` |
| Main-audit **250 LLM calls** (10 models) / valid calls | **250 / 249** | `corpora.main_audit.calls` / `valid_calls` |
| Audited explanation claims / misstated (paper definition) | **97 / 41** (41/97) | `corpora.claim_labels.claims` / `misstated` |
| SQLite domain measured runs / LLM records (valid) | **120 / 65** (57 valid) | `corpora.sqlite_domain` |
| Optimizer-baseline replayed runs | **16,000** | `corpora.optimizer_baselines.runs_json_rows` |
| Blind sheets committed | variant sample 60 (30 yes/30 no; LLM/Claude check, not human annotation); extension 65 + 28; Round-3 SQLite 27 | `corpora.blind_sheets` |
| Returned responses to the 86-item kit (self-identified non-author volunteers) | **2** (86/86 items answered each) | `corpora.human_eval_kit.responses_collected` / `items_answered` |
| Reliance power: non-estimable models / total; power at five seeds | **5 of 10**; **0%** (min attainable p 0.0625) | `corpora.reliance_power` |
| R6 second-host SQLite measurements (W10/W100 explore 320 runs; Phase 2 120 runs), the R6-reliance family (84 templates, 10,080 runs) and the open-weight 3A audit (30 calls: 3 models x 2 variants x 5 seeds) | **320 / 120 / 10,080** runs; **30** calls | `results/conflict-h2-explore`, `results/conflict-phase2`, `results/reliance-family`, `results/conflict-models-local` |

All counts regenerate offline (no network, no GPU, no API key):

```bash
python3 scripts/audit_semantos_data.py --check   # verify manifest, audit and hygiene
python3 scripts/audit_semantos_data.py --write   # rewrite data/MANIFEST_SHA256.csv + data/dataset_audit.json
```

The companion tests are in `code/tests/test_data_audit.py`. Every paper number
is reproduced separately by `code/evaluation/reproduce_paper.py`; the
result-to-data map is `ARTIFACTS.md`.

## 2. Scope and exclusions

The released dataset is everything discovered under these paths:

* `code/evaluation/results/**` — measurement logs, LLM audit records, prompts and
  raw responses, analysis summaries and gate outputs (217 files; including the R6 measurements, the 60 invalid hosted-call attempts of `results/conflict-models`, and the 30 open-weight 3A audit records of `results/conflict-models-local`, no cost);
* `paper/annotation-blind-extension/**`, `paper/annotation-round3/**`,
  `paper/annotation-variant-blind/**` — blind sheets, returned labels and keys (13 files);
* `paper/second-annotator-labels.csv`, `paper/third-annotator-labels.csv`,
  `paper/fourth-annotator-labels.csv` — the three blind non-author
  claim-label sheets (non-author status by author confirmation; 3 files);
* `paper/human-study/stimuli.json` — materials of a human-impact study that has
  not been run (no human data; 1 file).

**Not part of the released dataset.** The following are kept out of the
anonymous release by `scripts/make_anonymous_release.py` and are excluded from
the manifest and audit:

* `paper/annotation-round3/taskB-key.json` — row-to-model key of the blind SQLite sheet;
* `paper/claim-label-review.csv` — internal claim-review worksheet;
* `code/legacy/**` — superseded prototype and its legacy data (earlier submission);
* `archive/**`, `ppt/**`, `REVIEW_*.md`, `REVIEWER_ACCEPT_TODO.md` and other
  internal pre-submission notes;
* the blinded 86-item kit templates (six files and their manifest), which are
  stored locally by the authors and **not bundled in this repository** (§3.8).
  The three returned sheets and a label-only prior join **are** released in
  `paper/annotation-nonauthor-kit/`.

`code/reproduce/raw_runs.schema.csv` is a header-only schema (0 data rows), not a
dataset file, and is not in the manifest. The second annotator's blind sheet
(`paper/second-annotator-blind.csv`) and written guidelines
(`paper/second-annotator-guidelines.md`) are included in the anonymous
supplement for label provenance (they are not data-manifest files).

## 3. Inventory

Totals from `data/dataset_audit.json` (`summary.groups`):

| Group | Files | Rows | Bytes | What it contains |
|---|---:|---:|---:|---|
| `kernel-measurements` | 18 | 3,488 | 2,252,763 | Local baseline operations, temporal-holdout kernel runs, controlled 8,000-event grid with 80 staged executions |
| `sqlite-measurements` | 9 | 239 | 615,197 | SQLite synchronous × journal-mode runs, LLM answers/explanations, conflict-regime summary |
| `optimizer-baselines` | 3 | 16,016 | 3,549,349 | Matched-budget random search, ε-greedy, UCB1 and GP-EI replay over the recorded training runs |
| `llm-audit` | 89 | 1,084 | 3,655,237 | Main ten-LLM audit (prompts, raw responses, parsed answers, held-out replay), precision reruns, per-claim audit labels and summaries |
| `llm-reruns` | 45 | 1,494 | 9,553,961 | Prompt-robustness, mitigation, reasoning, reliance redesign, evidence instances, assigned choice, text-evidence reruns and their controls |
| `llm-crosscheck` | 10 | 1,315 | 1,673,226 | Multi-LLM cross-check of claim labels/explanations/extraction (not human annotation) |
| `gate-analysis` | 10 | 0 | 403,906 | Frozen verifier-gate evaluations, held-out and 270-variant audit, flag-only/repair modes, stress benchmark, repair consistency, trivial baselines |
| `human-analysis` | 6 | 0 | 173,967 | Blind-extension scoring summary, dependence-aware claim-rate intervals, reliance-power summary, disagreement decomposition |
| `blind-sheets` | 16 | 868 | 1,445,139 | Annotation sheets, returned labels and keys (claims, Round-3, variant-blind, blind extension) |
| `human-study` | 1 | 0 | 11,690 | Stimuli of the not-yet-run human-impact study (no human data) |

### 3.1 Kernel and local timing measurements

* **`code/evaluation/results/controlled-2026-09-26/runs.jsonl`** — 280 run records:
  **200 grid runs** (40 train, 40 retrieval, 40 calibration, 80 test; per-role
  events 1,600 / 1,600 / 1,600 / 3,200 = **8,000 wake-up events**) plus
  **80 staged child executions** (0 wake-up events). Roles are separated by
  wake-up period (2 ms train, 3 ms retrieval, 4 ms calibration, 5 and 8 ms test);
  each run has 40 events after 5 warm-up, four configurations (timer slack
  50,000 / 1,000,000 ns × all CPUs / first CPU), restoration and read-back
  fields. The directory also holds the pre-registered `plan.json`, `split.json`,
  `split-check.json`, `analysis.json`, `frozen.json`, `gate.json`, `costs.json`,
  `decision-traces.jsonl` (80 rows), `SHA256SUMS.json`, `summary.json`, `table.tex`.
* **`code/evaluation/results/kernel-local-2026-09-26/runs.jsonl`** — 120 runs
  (40 train + 80 test) with **9,600 wake-up events** (3,200 train, 6,400 test;
  80 events per run after 10 warm-up).
* **`code/evaluation/results/local-2026-09-26/operations.csv`** — **3,000 local
  baseline operations** (10 runs × 100 operations + warm-up; workloads SQLite,
  file, compression). `manifest.json` records the host: Intel Core i5-3570
  (4 logical CPUs), Linux 6.17.0-23-generic, x86_64, Python 3.12.3, 32,739,220 KiB
  RAM, no kernel writes performed. Host and kernel plan `plan.json` carry the
  seeds, blocks and configuration definitions.

### 3.2 SQLite domain

`code/evaluation/results/domain-sqlite/` — **120 measured runs** (4 settings
`sync_normal_delete`, `sync_normal_wal`, `sync_off_delete`, `sync_off_wal` ×
3 roles × 10 blocks; 200 transactions per run) in `runs.jsonl`, and **65 LLM
records** in `records.jsonl` (57 valid, 8 failed; variants `full` and
`model_only`). `explanations-read.csv` (27 rows) is the AI-assisted reading with
author verification described in the paper; `explanations-for-review.csv`
(27 rows), `evidence-format.json`, `plan.json`, `llm-plan.json`, `summary.json`
and `SHA256SUMS.json` accompany it.

### 3.3 Optimizer baselines

`code/evaluation/results/optimizer-baselines-2026-09-27/runs.json` — **16,000
replayed runs** (1,000 seeds × budgets/methods) with `plan.json` and
`summary.json`.

### 3.4 Main LLM audit (10 models)

Ten directories `code/evaluation/results/model-audit-*/` (four local GGUF, six
hosted via OpenRouter) hold `plan.json` (seeds 4088–4092, temperature 0, prompt
and manifest hashes), `status.json`, `heldout.json` (40 or 60 rows),
`records.json` and, for all ten models, `probe-cited-deletion/` (`plan.json` +
2 probe records; 20 probe records in total).

`model-audit-summary/summary.json` records **250 calls, 249 valid** across the
ten models. The ten `records.json` files contain **299 records**:

* 250 audit calls: four base variants (`full`, `no_graph`, `no_retrieval`,
  `model_only`) plus `delete_cited`/`delete_uncited` where a same-kind uncited
  control existed — 249 valid, 1 failed (`api-qwen3-235b`, `delete_cited`);
* 49 `faithfulness` summary records (24 `valid` paired-deletion records, 25
  `not_estimable` because the model cited the only item of its kind).

Each call record stores the exact `prompt` and `prompt_sha256`, the
`input_evidence_ids`, the `raw_response`, the parsed `answer`
(`config`, `cited_ids`, `explanation`), `status` and `elapsed_seconds`; hosted
calls also store `response_meta` (`reported_model`, `response_id`,
`routed_provider`, `finish_reason`, `usage`, nullable `system_fingerprint`).

A further failed first attempt (`model-audit-2026-09-26`, ollama
`llama3.2:latest`, 1 record) is kept as history. Three precision-rerun
directories (`model-audit-fp-llama3.1-8b`, `model-audit-fp-phi-4`,
`model-audit-q8-qwen2.5-7b`) hold 35, 35 and 25 records respectively.

### 3.5 LLM reruns and cross-check

| Directory | Row-bearing files (rows) | What it contains |
|---|---|---|
| `prompt-robustness` | `records.jsonl` (152), `plan.json`, `summary.json` | Six hosted models × five prompt/order/cap/decoding conditions + retries |
| `mitigation-baseline` | `records.jsonl` (95), `explanations-for-review.csv` (90) | Verify instruction and summary statistics |
| `reasoning-models` | `records.jsonl` (20), `attempt1-records.jsonl` (20) | Reasoning toggles (first attempt kept) |
| `reliance-redesign` | `records.jsonl` (42) | Split-table reliance test (six hosted + two bf16 reruns) |
| `evidence-instances` | `records.jsonl` (90), `explanations-for-review.csv` (90) | 4 ms, relabeled, second-session evidence instances |
| `assigned-choice` | `records.jsonl` (102), `explanations-for-review.csv` (89) | Assigned decision (best / worse) test |
| `text-evidence` | `records.jsonl` (93), `explanations-for-review.csv` (88) | Prose logs evidence, `ai-readings.json` (AI-assisted reading) |
| `text-evidence-controls` | `records.jsonl` (90), `explanations-for-review.csv` (86) | Documentation-effect controls |
| `text-evidence-nopref` | `records.jsonl` (33), `explanations-for-review.csv` (30) | No-preference control |
| `text-evidence-models` | `records.jsonl` (165), `explanations-for-review.csv` (119) | Model expansion: 9 configured (8 evaluated; `Qwen3.8-27B` excluded, see `summary.json`) across Groq, Gemini API and OpenRouter |
| `model-crosscheck` | `records.jsonl` (1,257), `records-abandoned-openrouter.jsonl` (58) | Multi-LLM cross-check by four judges; **not** human annotation |

### 3.6 Claim labels and blind annotation sheets

* **`model-audit-summary/claim-audit.json`** — **97 audited claims** (51
  `correct`, 19 `overstated`, 18 `wrong`, 4 `unsupported prior`, 3 `wrong unit`,
  1 `wrong attribution`, 1 `partly wrong`; **41/97 misstated** under the paper
  definition `{wrong, wrong attribution, overstated, wrong unit}`). The labels
  were drafted with an AI assistant and verified by one author, who changed none
  (`verification.changed_labels = 0`).
* **Three blind annotators who are not authors** (non-author status by the
  authors' confirmation; no independent identity audit) labelled the same 97 claims:
  `paper/second-annotator-labels.csv`, `paper/third-annotator-labels.csv`,
  `paper/fourth-annotator-labels.csv` (97 rows each; misstated 37, 38 and 35).
* **`paper/annotation-variant-blind/`** — 60-item stratified blind sample of
  variant explanations (`variant-blind-60.csv` blank, `variant-blind-60-completed.csv`
  60 rows with **30 yes / 30 no**, `variant-blind-60-key.json`). The completed
  sheet was filled by an AI assistant (Claude, claude.ai chat, 2026-12-20) as
  an **LLM check of the blinded sheet, not a human annotation**; the paper
  reports it only as an LLM check and does not count it as human inter-rater
  agreement or independent non-author validation.
* **`paper/annotation-blind-extension/`** — an author's blind second reading:
  `sheet1_oos_and_iaa_completed.csv` (65 rows: 27 SQLite Task B + 38 unseen)
  and `sheet2_reader_eval_completed.csv` (28 repaired/original pairs), with
  `extension_key.json`. These are **not** independent non-author responses.
* **`paper/annotation-round3/`** — one non-author blind annotator: Task A
  claim extraction over 27 explanations (`taskA-explanations.csv` 27,
  `taskA-claims.csv` 119 spans, `taskA-adjudication.csv` 119, template 1) and
  Task B SQLite readings (`taskB-sqlite.csv` 27, `taskB-sqlite-blind.csv` 27,
  `taskB-evidence.csv` 44). `taskB-key.json` is excluded from the release.
* **`paper/human-study/stimuli.json`** — stimuli of a human-impact study that
  has not been run; there are no human-study data.

### 3.7 Derived analyses and gate summaries

`verifier-gate/summary.json`, `verifier-gate-heldout/summary.json`,
`verifier-gate-audit/summary.json`, `gate-modes/summary.json`,
`gate-stress/summary.json`, `repair-consistency/summary.json`,
`blind-extension/summary.json` and `claim-rate-ci/summary.json` are recomputed
from the saved records and blind sheets by the scripts named in `ARTIFACTS.md`
(all covered by `reproduce_paper.py`).

**`reliance-power/summary.json`** (no new model calls) reports: matched deletion
is non-estimable for **5 of 10 models**, because the frozen kernel evidence has
one table item and one graph item and each of those five models cites the
training table in every valid seed; **25 of 49 seeds** (the 50 full-context answers less the Qwen3-235B seed 4089 whose cited-deletion call was truncated) are non-estimable and 24
estimable. With five paired seeds the exact two-sided McNemar test has **0%
power** (smallest attainable p = 0.0625); 80% power needs 157 / 78 / 52 / 39 /
31 / 25 pairs per model for 5–30-point effects at 0% background uncited change
and 817 / 249 / 129 / 84 / 60 / 46 at 10% background. Among the 24 estimable
seeds: 5 cited-only, 0 uncited-only, 5 both, 14 neither (exact two-sided
McNemar p = 0.0625; all five cited-only changes are Phi-4 at 4 bits).

### 3.8 86-item non-author blind kit — two returned responses from self-identified non-author volunteers

`code/evaluation/human_eval_protocol.py` defines the pre-registered three-sheet
kit: **`A_unseen38` 38 items + `B_taskB27` 27 items + `C_extra21` 21 items = 86**
(shuffle seed `20261223`), with the leak-free blind-sheet schema, returned-sheet
validators and the analytical design precision quoted in the paper's Appendix V
(Table 69). **Two returned responses from self-identified non-author volunteers to the 86-item kit** have been
returned (R1 on 2026-12-28, about 42 minutes after the blank kit e-mail; R2 on
2026-12-29; 86/86 items answered each): two self-identified non-author
volunteers whose identities, professional qualifications and working process
were not recorded or verified and whose labels are reported as
returned (R2 left the optional `error_type` column blank on all 38 A rows). The
six returned sheets are committed byte-identically to the received files
(renamed only) in `paper/annotation-nonauthor-kit/` (`A_unseen38_returned.csv`,
`B_taskB27_returned.csv`, `C_extra21_returned.csv` for R1;
`A_unseen38_returned_r2.csv`, `B_taskB27_returned_r2.csv`,
`C_extra21_returned_r2.csv` for R2), together with a label-only
prior join (`nonauthor_kit_prior_labels.json`: item id, gate flag, prior
labels and prior error types; no model, seed or source id), `RESULTS.md`, and
`RESULTS_MULTI.md` (R1 vs R2: A 34/37 kappa 0.820, B 25/25 kappa 1.000, B table
27/27, C 19/21 kappa 0.741; `code/evaluation/score_nonauthor_kit_multi.py` ->
`results/nonauthor-kit-multi/summary.json`, Table V.2).
`code/evaluation/score_nonauthor_kit_returns.py` validates the returns and
recomputes `code/evaluation/results/nonauthor-kit-returns/summary.json` and
the paper's Table V.1. The six blind kit files and their manifest themselves
are still stored locally by the authors; their SHA-256 checksums appear in the
paper's Table 70 as the authors' archival record. The unit tests in
`code/tests/test_human_eval_protocol.py` build synthetic in-memory fixtures
(labelled `UNIT-TEST-ONLY`) and never write data.

## 4. Schemas (key fields)

| File family | Fields |
|---|---|
| `controlled-2026-09-26/runs.jsonl` | `name, slack_ns, cpus, role, block, period_ns, id, samples, warmup, deadline_ns, unsafe_fraction, stage_samples, old, applied_readback, exposure_ns, restored_readback, restored, started_utc_ns, ended_utc_ns, events[{target_ns, observed_ns, lateness_ns}]` |
| `kernel-local-2026-09-26/runs.jsonl` | `name, slack_ns, cpus, role, block, period_ns, samples, warmup, readback_slack_ns, readback_cpus, events[{event, target_ns, observed_ns, lateness_ns}]` |
| `local-2026-09-26/operations.csv` | per-operation latency, run id, deadline and error flag; `manifest.json` holds environment, seed and source hash |
| `domain-sqlite/runs.jsonl` | `role, block, name, id, sync, journal, readback, started_utc_ns, lat_ns[...]` |
| `*/records.json(l)` (LLM) | `model, requested_model, variant, seed, prompt, prompt_sha256, input_evidence_ids, raw_response (or raw), answer{config, cited_ids, explanation}, status, elapsed_seconds, response_meta (hosted)` |
| `model-audit-*/heldout.json` | per-choice held-out replay: chosen config, per-block P95 and paired reduction against the control |
| `model-audit-*/plan.json` | `model, backend, manifest{format, sha256, shards[], provider, requested_model, runtime, ...}, seeds, temperature, source_sha256, input_hashes_sha256` |
| `model-audit-summary/summary.json` | per-model `calls, valid_calls, variants{...}, heldout_by_choice, probe, sha256, provider, routed_providers, fingerprints, shards, runtime` |
| `model-audit-summary/claim-audit.json` | `claims[{model, variant, claim, verdict, check, drafted_verdict}]`, `verification`, annotator agreement blocks |
| `paper/annotation-variant-blind/*.csv` | `item_id, task, allowed_configs, evidence_json, explanation, contains_misstatement, misstatement_quote, confidence` |
| `paper/annotation-blind-extension/sheet1...csv` | `blind_id, evidence_summary, explanation_text, has_factual_error, error_type, notes` |
| `paper/annotation-blind-extension/sheet2...csv` | `pair_id, evidence_summary, explanation_A, explanation_B, more_faithful, more_readable, better_for_decision, any_awkward_or_false_claim` |
| `paper/annotation-round3/taskB-sqlite.csv` | `id, config, explanation, contains_misstatement, misreports_training_table, note` |
| `reliance-power/summary.json` | `definitions, evidence_kinds, design, per_model, observed_estimable_summary, power` |
| `gate-modes/summary.json` | detection operating point, coverage and served-item risk (flag-only vs repair) with Wilson/CP intervals |

## 5. Models, versions and snapshots

**Local models** are identified by the GGUF shard SHA-256 recorded in
`plan.json`. For multi-shard files, `manifest.sha256` equals the SHA-256 of the
first shard; every shard carries its own SHA-256 and byte size and the total
byte size is the sum of the shards. Runtime: `llama-cpp-python 0.3.35`, greedy
decoding (temperature 0). No Hugging Face revision string is recorded; the file
hash is the immutable identifier.

| Run directory | Model (as recorded) | Backend | Weight SHA-256 (first shard) | Shards |
|---|---|---|---|---:|
| `model-audit-qwen2.5-7b` | `Qwen2.5-7B-Instruct-Q4_K_M` | local GGUF | `dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db` | 2 |
| `model-audit-llama3.1-8b` | `Meta-Llama-3.1-8B-Instruct-Q4_K_M` | local GGUF | `7b064f5842bf9532c91456deda288a1b672397a54fa729aa665952863033557c` | 1 |
| `model-audit-qwen2.5-14b` | `Qwen2.5-14B-Instruct-Q4_K_M` | local GGUF | `a09ea5e7b1eafb1b30b241726c3cc3c905c96f14ad41e246ffa5f44e53904f68` | 3 |
| `model-audit-phi-4` | `phi-4-Q4_K` | local GGUF | `5652b9be0ea4ae2842130d04fe31bc869fcb99a2b7106c53b4e754a343fd688f` | 1 |
| `model-audit-q8-qwen2.5-7b` (precision) | `Qwen2.5-7B-Instruct-Q8_0` | local GGUF | `26e30cb4559f0d9e9e11f34d351292af6f42199ce3fa742b5e7c5af4bc35b0f0` | 3 |

**Hosted models** are identified by the requested model-id string sent to
OpenRouter, the `reported_model` and the per-call `routed_provider` recorded in
`response_meta`. **No hosted provider snapshot ID, weights hash or immutable
model revision is recorded**; hosted serving may drift and the runs are not
bit-for-bit reproducible. A provider `system_fingerprint` is stored when the
provider returned it and is null otherwise (a vLLM build string appears in 83
response records — 4 main-audit Qwen3-235B calls, 30 bf16 Llama-3.1-8B calls,
49 reliance-redesign calls; null elsewhere).

| Run directory | Requested model id | Routed providers (main audit) | `system_fingerprint` | Immutable snapshot |
|---|---|---|---|---|
| `model-audit-api-llama3.3-70b` | `meta-llama/llama-3.3-70b-instruct` | AkashML, DeepInfra, Parasail | null | no |
| `model-audit-api-qwen3-235b` | `qwen/qwen3-235b-a22b-2507` | DeepInfra, GMICloud, Nebius, Novita | `vllm-v0.22.0-tp4-8006095a` in 4 of 30 calls | no |
| `model-audit-api-deepseek-v3.2` | `deepseek/deepseek-v3.2` | Alibaba, AtlasCloud, Baidu, DeepInfra | null | no |
| `model-audit-api-nemotron3-ultra-550b` | `nvidia/nemotron-3-ultra-550b-a55b` | DeepInfra | null | no |
| `model-audit-api-gemini-3.8-flash` | `google/gemini-3.8-flash` | Google AI Studio | null | no |
| `model-audit-api-gemini-3.1-pro` | `google/gemini-3.1-pro-preview` | Google | null | no |

Also recorded in the repository:

* **Precision reruns** — bf16 `meta-llama/llama-3.1-8b-instruct` and
  `microsoft/phi-4` via OpenRouter (`model-audit-fp-*`); Q8_0 Qwen2.5-7B locally
  (`model-audit-q8-qwen2.5-7b`, 3 shards).
* **Rerun plans** — the six hosted OpenRouter model ids above are reused in
  `prompt-robustness`, `mitigation-baseline`, `evidence-instances`,
  `assigned-choice`, `text-evidence*` and `reliance-redesign` (the last adds bf16
  `meta-llama/llama-3.1-8b-instruct` and `microsoft/phi-4`).
* **Text-evidence model expansion** — 9 configured across `groq`, `gemini` and
  `openrouter`; `Qwen3.8-27B` was excluded (no valid `text_full` answer within
  the token cap; Groq daily quota exhausted), leaving 8 evaluated.
* **Multi-LLM cross-check judges** — `Gemini-3.5-Flash-Lite`,
  `Gemini-3.1-Flash-Lite` (Gemini API) and `Nemotron-3.5-Lightning`,
  `Nemotron-3-Nano-30B-A3B` (OpenRouter free routes); cross-validation, not
  human annotation.
* **Attribution judges** (Appendix C) — 8 public checkpoints, each with a pinned
  Hugging Face `revision` recorded in
  `model-audit-summary/entailment-judge.json`.

## 6. Licences

* Released code, measurements, prompts, responses, annotations and documentation:
  **Apache License 2.0** (`LICENSE` at the repository root; see `README.md`).
* `paper/acl.sty` and `paper/acl_natbib.bst` are the official ACL style files
  (the `.bst` is LaTeX Project Public License, as its header states) and are
  included unchanged for building the paper.
* Stored model responses were generated by third-party models and remain subject
  to each model's licence and, for hosted models, the provider's terms (see the
  licence table in `README.md`; Gemini responses are subject to Google's Gemini
  API Additional Terms). No weights are redistributed.

## 7. Intended and discouraged uses

**Intended.** Reproducing and auditing every number of the paper offline from
the committed logs (kernel timings, selector replay, citation and claim
analysis, verifier-gate evaluation, reliance power); reusing the frozen evidence
and prompt/response schema to audit another evidence-grounded advisor
(`ARTIFACTS.md` §4); reusing the annotation sheets and decision/claim labels for
new evaluation-methodology studies.

**Discouraged / prohibited.** (i) Treating the AI-drafted, single-author-verified
claim labels as independent human labels or reporting them as such; (ii)
treating the author's blind readings (38 unseen items, the second Task B
reading, the 28 reader pairs) as independent non-author validation; (iii)
filling, simulating or imputing response cells of the 86-item kit beyond the
two returned sheets (R1 and R2 exist) and reporting them as collected
responses, or presenting the two returns (a two-rater check only) as
multi-rater inter-rater agreement; (iv) presenting the multi-LLM
cross-check as human annotation; (v) reading a single-host, four-label,
default-best kernel task as evidence of general deployment safety or of LLM
superiority; (vi) claiming provider-level bit-for-bit reproducibility of hosted
models; (vii) using the corpus to accuse authors or for automated disciplinary
decisions.

## 8. Known biases and limitations of the data

* **Single host, four labels, default best.** The main task is one workload
  family on one Intel Core i5-3570 host with four candidate configurations and
  a small numeric evidence table; the default is best on the test grid. The
  SQLite conflict regime is hosted-only (27 answers) and one write workload.
* **Claim-label provenance.** The 97 labels were drafted by an AI assistant and
  verified by one author (no label changed); three blind annotators who are not
  authors (non-author status by author confirmation) give 37, 38 and 35
  misstated. The 21 extra statements of Round 3
  are deterministic rule verdicts (15 supported, 6 overstated, 0 wrong), not
  human labels.
* **Author blind reading.** The unseen 38 labels, the second Task B reading and
  the 28 reader pairs were produced by one author blind to the key; they are
  not independent non-author validation (Task B first-vs-second agreement
  κ = 0.32; gate vs second reading 17/27, κ = 0.22).
* **Two returned responses to the 86-item kit.** The kit has **two returned
  responses from self-identified non-author volunteers** (R1 and R2, 86/86
  items each; identities, qualifications and working process not recorded or
  verified; R1 received about 42
  minutes after the blank kit e-mail, R2 on 2026-12-29; R1 vs R2 kappa 0.820
  (A), 1.000 (B), 0.741 (C)), a two-rater supplementary check only: R1: A 26/38
  (agreement with the prior author reading 32/38, κ = 0.63; with the frozen
  gate 34/38, κ = 0.77), B 15/26 excluding the single Unclear item (with the
  first blind annotator 25/26, κ = 0.92; the 21 rule-checked C statements
  21/21). The author's blind readings are not substituted for it.
* **Reliance under deletion is weak.** Matched deletion is non-estimable for
  5 of 10 models; at five seeds the exact two-sided test has 0% power; 25–157
  pairs per model (at 0% background change) would be needed for 80% power.
* **Hosted-API drift.** Hosted calls record only model-id strings, routed
  providers and occasional `system_fingerprint` values; re-running may not
  reproduce the stored outputs. DeepSeek-V3.2 providers exceeded the 400-char
  explanation cap in 14 of 20 answers and one Qwen3-235B call failed.
* **Text evidence is AI-read.** The text-evidence rerun explanations were read
  by an AI assistant with author verification of reported readings; the
  text-evidence model expansion has 8 evaluated models on one task.
* **Verifier-gate limits.** The gate is a research prototype: on unseen items
  its out-of-sample estimates rest on one author's blind reading; paraphrase
  recall is 0/24; flag-only serves 45.0% of blind items but 4/14 (28.6%) of
  served unseen items are misstated; 12/28 repairs carry an awkward or false
  claim in the reader study. The paper recommends flag-for-human review.

## 9. Loading and verification

```python
import json

def load_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]

runs = load_jsonl("code/evaluation/results/controlled-2026-09-26/runs.jsonl")  # 280 runs, 8,000 events
records = json.load(open("code/evaluation/results/model-audit-qwen2.5-7b/records.json"))
claims = json.load(open("code/evaluation/results/model-audit-summary/claim-audit.json"))["claims"]  # 97
```

```bash
python3 scripts/audit_semantos_data.py --check          # manifest, hygiene, 2 kit responses (86/86 items each)
cd code && python3 -m pytest -q tests/test_data_audit.py
python3 code/evaluation/reproduce_paper.py              # 265 of 265 checks
(cd code && python3 -m pytest -q)                       # full test suite
python3 scripts/make_anonymous_release.py --out <new-dir> --zip
```

## 10. What this card does not claim

* It claims two returned responses from self-identified non-author volunteers to the 86-item kit (86/86 items each) and no more: it does not claim a multi-rater (three or more) agreement for this kit, adjudication, independent identity verification, or that the respondents' qualifications were verified.
* It does not claim provider-level reproducibility or immutable snapshots for
  hosted models: no immutable provider snapshot ID or weights hash is recorded.
* It does not claim the AI-drafted, single-author-verified claim labels, the
  rule verdicts of Round 3, or the author's blind readings are independent human
  labels.
* It does not add any new experiment or number to the paper beyond the
  committed files: every figure above comes from the committed files and is
  reproducible offline from the commands in §1 and §9. The R8 external
  validation (§11) adds derived integer features of two public, previously
  published human-annotated corpora; the authors contributed no new human
  labels, model calls or observations there either.

## 11. External out-of-distribution derived tables (R8)

Three compact per-item feature tables and one result JSON under
`code/evaluation/results/external-r8/` (manifest group
`external-validation`) were derived from two public corpora by
`code/evaluation/external_ragtruth_scifact_r8.py`:

* **RAGTruth** (Niu et al., ACL 2024; MIT License), GitHub
  `ParticleMedia/RAGTruth` commit `c103204b9ce28d6bbad859304bf30de72b8ed8fe`:
  `dataset/response.jsonl` (17,790 rows, SHA-256
  `e4c2e4ac24fff676d8984cc61c35d791612fadc58015335d97dd632375e18073`) and
  `dataset/source_info.jsonl` (2,965 rows, SHA-256
  `0dffc26ea9f3c1c3d7c7e8336b56ef1646e3cec876edffcca3c9c624d12d578b`).
  Derived tables: `ragtruth-response-derived.csv` (17,790 rows) and
  `ragtruth-span-derived.csv` (14,289 rows; one row per human-labelled span).
* **SciFact** (Wadden et al., EMNLP 2020; CC BY-NC 2.0), official release
  tarball `https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz`
  (SHA-256 `11c621288d41ac144d29b13b0f8503b3820b7d6e8b1f6ff24dff335c196d76be`,
  checksum published in `allenai/scifact` `dataset_infos.json`); files
  `claims_train.jsonl` (809), `claims_dev.jsonl` (300), `corpus.jsonl` (5,183).
  Derived table: `scifact-claim-derived.csv` (1,109 labelled claims; the 300
  unlabelled test claims are excluded).

Only derived integer features (counts of cue matches, numeric tokens,
content-token coverage, span label types and a boolean for an annotator
`Original:` quote) are committed; **no raw corpus text is redistributed**.
The raw files are fetched by `external_ragtruth_scifact_r8.py --fetch DIR`
(pinned URLs, SHA-256 verified) and `--from-raw DIR` re-derives the three
tables byte-identically. The result JSON (`external-r8.json`) records the
provenance, hashes and every number quoted in Appendix AF.
