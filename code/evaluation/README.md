# Measurement and evaluation tools

The tools here never import manuscript targets or `legacy/`. The checked-in
`results/local-2026-09-26/` contains **measured local baselines**, not tuning gains.
All writes by the local measurement runner are confined to its output directory.

## Prospective controlled follow-up

```bash
python -B evaluation/controlled_kernel.py --out evaluation/results/new-controlled-run
python -B evaluation/analyze_controlled.py evaluation/results/new-controlled-run
```

The output directory must be new. This bounded Linux experiment changes only the
calling thread in fresh children, snapshots both settings, checks applied values,
and restores/readbacks both original values in a `finally` path. It does not write
host sysctls, change the parent, or create production traffic canaries. Timerslack
and affinity are sequential writes, not atomic kernel state.

The checked-in [follow-up](results/controlled-2026-09-26/summary.md) has 280 child
executions: 200 fixed-window measurements (8,000 events) and 80 staged runs (1,696
events). Train/retrieval/calibration/test periods are 2/3/4/{5,8} ms, with ten
blocks of all four configurations each. This is a declared period-level split
within one workload family/host, not evidence of hardware or family generalization.
The plan precedes acquisition, score and selector freeze precedes calibration,
and gate freeze precedes test; the analyzer validates their timestamps and source
lineage. SHA-256 is an integrity check, not independent authentication of execution.

The empirical minimum and saturated two-factor representation use exactly the
same four training means and both select control. Their paired replay improvement
is zero. This is a no-LLM comparison on shared test outcomes, not BO/RL, a fresh
live-controller experiment or LLM ablation. Graph induction emitted no significant
interaction edge. Offline training/retrieval/calibration costs are retained.

A candidate run is unsafe when >10% of its 40 events exceed 200us lateness. A
configuration's training miss fraction is the frozen score; it is not the REST
model score. Held-out gate replay supplies all confusion counts and denominators,
including 5/25 and 4/24 unsafe misses. Three predeclared alpha values give the same
threshold due to ties. No exchangeability, nominal empirical coverage, drift
recovery, or production-harm reduction is inferred.

Separate staged executions observe 8/16/32 events, stop on a >10% miss fraction,
and restore both original settings. Of 80 runs, 66 stop and 14 complete; all 80
restore. Stage-trigger labels are not independent rollback ground truth. The
analyzer deliberately reports rollback precision as null. The sample count
depends on early stopping, so raw fractions cannot measure causal safety benefit.

## Matched-budget BO and RL baselines

```bash
python3 evaluation/optimizer_baselines.py evaluation/results/controlled-2026-09-26 \
  --out evaluation/results/new-optimizer-baselines --tex ../paper/optimizer-baselines.tex
```

Random search, epsilon-greedy Q-learning (epsilon 0.1), UCB1 and GP expected
improvement (fixed RBF kernel on log10 slack and all-CPU indicator, standardized
log P95) each evaluate B in {4, 8, 16, 40} training-period runs, after one
evaluation per configuration. An evaluation returns the P95 of one recorded 2 ms
training run of the chosen configuration, drawn with replacement; B=40 matches the
table selector's forty runs. The recommendation (lowest observed or posterior mean)
is scored by the same paired held-out replay as the other selectors, over 1,000
string-seeded replicates, and test outcomes are read only afterwards.

[Recorded result](results/optimizer-baselines-2026-09-27/summary.md): all methods
converge on control (98-99% at B=40, expected paired change -1 to -3%); with B=4
only 62-65% choose it (-51 to -55% at 5 ms), because single-CPU training runs are
noisy. Mean evaluations of the 1 ms settings at B=40: GP-EI 2.5, epsilon-greedy 3.8,
UCB1 12.0, random 19.8. Control is best at both test periods, so this task cannot
show a gain for any selector. This is offline replay of measured runs, not new
closed-loop acquisition.

## Executable model and context audit

```bash
python -B evaluation/model_audit.py evaluation/results/controlled-2026-09-26 \
  --out evaluation/results/new-model-audit --model INSTALLED_MODEL \
  --manifest /path/to/its/ollama/manifest
```

The command records model manifest, exact system/input prompts, fixed seeds,
decoding limits, raw responses, citation validation and elapsed time. It never
sends calibration or test outcomes to the model. Five seeds compare full, no-graph,
no-retrieval and model-only context. Cited-context deletion is compared with the
same number and kind of uncited items; missing controls are non-estimable. A valid
response alone is not an effect estimate. This frozen-input audit is retrospective
and specific to the four measured per-thread configurations, not a VM-sysctl run.

The first [recorded attempt](results/model-audit-2026-09-26/status.json) produced
zero responses: the local socket was forbidden. Its failure is not a measured zero
effect. Completed Qwen2.5-7B and Llama-3.1-8B runs are summarized under
"Running the LLM audit" below. The installed Llama 3.2 manifest does not replace historical Llama 3.1
provenance. Tests use explicit fixtures for failure/citation handling and never
count fixture output as model evidence.

## Run and analyze actual local work

From `code/`, with Python 3.10+ and `evaluation/requirements.txt` installed:

```bash
python3 evaluation/inventory.py
python3 evaluation/measure_local.py --out evaluation/results/new-run --runs 10 --operations 100
python3 evaluation/analyze.py evaluation/results/new-run
```

The output directory must be new. Three microbenchmarks execute real operations:
SQLite WAL/FULL commits of 4 KiB values, overwriting/fsync of a 64 KiB file, and
zlib compression/decompression verification of a seeded 64 KiB buffer. There are
10 warm-ups per invocation and shuffled workload/run order (seed 4088). No kernel
knob changes, root access, model inference, or global package installation occurs.
Every operation records monotonic elapsed time, an error indicator and a fixed
50 ms deadline. An anomaly means error OR deadline exceedance, divided by **all
measured operations**. It is independent of the runtime's veto/rollback actions.

The analyzer verifies the raw SHA-256, reports per-run median and P95, and computes
Student-t intervals over run summaries. It does not pool different workloads or
claim a zero population risk from zero observed events. Limitations: single shared
host, serial closed-loop load, no CPU isolation/cache drop, short duration, possible
run dependence. These tasks are not TPC-C, Kafka/Spark, web, audio or GPU workloads.

## Controlled tuning experiment (requires an isolated writable test host)

1. Freeze workload versions, exact commands, offered load, warm-up and measurement
   durations, request deadlines, allowed knob grid, objective weights, reset policy,
   paired seeds, trial/time budgets and failure-stop policy before running methods.
2. Record CPU/memory/storage, kernel build/config, governor, affinity/NUMA, container
   limits, sysctl snapshot, software versions, model ID and digest, decoding settings,
   actual prompts, graph/retrieval/calibration hashes, and execution timestamps.
3. Partition workload/hardware/acquisition-session groups **before** constructing any
   graph or other artifact. Use disjoint train/retrieval/calibration/test groups.
4. Measure unchanged kernel and expert profiles, cold conventional optimization,
   graph-aware conventional optimization with the same evidence, deterministic
   graph policy, full SemantOS, and no-graph/no-RAG/no-LLM variants. Charge the same
   online budgets and separately report all offline costs. No-safety trials require
   an isolated host; they must never be run on production traffic.
5. A real actuator must be implemented and tested before this comparison: snapshot,
   joint validation, serialized writes, readback, full restoration on partial failure,
   missing/stale telemetry stop, and multi-host or equivalent traffic isolation.
   The current runtime has no such actuator. Multiple host sysctls are not an atomic
   transaction and cannot provide a per-request traffic canary on one shared host.
6. Retain one raw record per request and one decision record per bundle. Measure
   rollback exposure and action labels independently. Unknown counterfactual labels
   for rejected proposals remain null; do not infer safety from rejection.
7. Report absolute metrics by workload and hardware, paired baseline-relative ratios,
   and uncertainty over independent runs. Sweep objective weights or common budgets
   to obtain multiple points per method before drawing a nondominated frontier.
8. Drift runs evaluate each frozen gate on subsequent independent data, logging
   alpha, unsafe calibration count, window size, thresholds and change schedule.
   There is no automatic recovery theorem from a sliding window.
9. Faithfulness: remove cited context and matched uncited controls under fixed model
   seeds; retain prompts, proposed bundles and attribution/decision differences.
   Explanation preference is a different outcome. No human study is needed for this.

These are experiment requirements, not claims that the original six workload
adapters, optimizers or deployment machinery have already been implemented.

## Executable data checks

`validate_split.py manifest.json` requires:

```json
{
  "records": [{"id": "source-1", "group": "workload-hardware-session",
               "role": "train", "sha256": "64 lowercase hex characters"}],
  "artifacts": [{"kind": "graph", "sources": ["source-1"]}]
}
```

Roles: train/retrieval/calibration/test. Model and graph lineage may use train;
retrieval_index uses retrieval; calibrator uses calibration; evaluation uses test.
The validator rejects duplicate IDs, overlapping groups, cross-role identical
hashes and missing/forbidden sources. It validates declarations, not the truth of
acquisition; raw logs and the frozen pipeline remain necessary.

`induce_graph.py sweeps.jsonl --out graph.json` consumes one independently measured
four-configuration block per run:

```json
{"id":"sweep-1","split":"train","source":"measured","group":"scope-id",
 "pair":["vm.dirty_background_ratio","vm.dirty_ratio"],"run":0,
 "losses":{"baseline":100,"a":90,"b":90,"joint":70}}
```

The values above illustrate the schema, **not a result**. Supply at least 10 runs
per scoped pair. It bootstraps normalized joint-minus-additive contrasts, emits
only intervals excluding zero, and retains source IDs. Multiplicity adjustment
and a held-out confirmation are still needed for a large pair search. It cannot
infer `depends_on` from a contrast alone. The output is a versioned artifact, not
a command that automatically populates a live KB.

`safety_counts.py decisions.jsonl` consumes one record per unique bundle:

```json
{"bundle_id":"b1","decision":"accepted","unsafe":null,"rolled_back":false}
```

Allowed decisions: accepted/vetoed/invalid. An independently assessed label is
true or false; an unobserved outcome is null. Reports gate confusion counts,
unsafe-given-accepted, acceptance-given-unsafe, veto-given-safe, and separate
rollback precision with an explicit labeled-only denominator. Missing labels
may bias all conditional metrics; the tool makes no recovery or efficacy claim.

## Tests and packaging

```bash
python3 -m pip install -r tests/requirements.txt
make test
python3 evaluation/package_revision.py --out /tmp/semantos-revision.zip
```

Regression-test fixtures are synthetic by design and test mathematics/data handling;
they are not used in the measured result table. Packaging excludes legacy
artifacts, Git history, caches, credentials and unapproved live output directories.
Check the ZIP against the target venue's anonymity rules before uploading it.

## Executed per-process kernel intervention experiment

`measure_kernel_local.py` runs fresh owned children, sets and reads back Linux
`PR_SET_TIMERSLACK` and CPU affinity, then measures periodic wake-up lateness.
It needs no host sysctl writes or network service. It leaves parent settings
unchanged. Python overhead and uncontrolled shared-host load remain part of the
measurement. This driver is independent of the SemantOS dry-run actuator.

```sh
python code/evaluation/measure_kernel_local.py --out /tmp/new-kernel-measurement
python code/evaluation/analyze_kernel_local.py /tmp/new-kernel-measurement
```

The output path must be new. The plan precedes execution. Five randomized
training blocks select minimum mean run P95 at each period; selection is saved
before ten test blocks. Four configurations combine 50,000/1,000,000 ns timer
slack with all available CPUs/first CPU affinity. Each case has 10 warm-up and
80 recorded absolute-target wake-ups at 2 or 5 ms. A miss is lateness >200 us.
The control explicitly sets 50,000 ns slack and all available CPUs. No energy
outcome is recorded. Test counts are 800 events per interval/configuration;
training plus test totals 9,600 events in 120 child invocations. P95 uses the
nearest-rank definition. Student-t intervals use ten run/block units, not events.
Paired differences compare configurations within block, not simultaneous runs.
The temporal split does not demonstrate generalization to held-out workloads.

Read [the measured summary](results/kernel-local-2026-09-26/summary.md).
The selected policy equals control at both periods: measured selected-policy
gain is zero. Other configurations are sensitivity interventions, not proposed
SemantOS recommendations. No LLM or graph optimizer result follows from this.

Interface definitions: [Linux timer slack](https://man7.org/linux/man-pages/man2/PR_SET_TIMERSLACK.2const.html)
and [CPU affinity](https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html).

## Paper figure

`plot_gate_replay.py --out <pdf>` draws the frozen-gate replay (paper Figure 2)
from `results/controlled-2026-09-26/`. It first runs the same hash, lineage and
freeze checks as `analyze_controlled.py`, and refuses to plot if its recomputed
FN/TP counts differ from `analysis.json`.

## Running the LLM audit (paper: "Model and explanation audit")

`model_audit.py` gives a model exactly the frozen training table, interaction
graph and retrieval runs, never test outcomes. For each of five seeds it runs
full / no-graph / no-retrieval / model-only prompts plus cited vs. matched
uncited context deletion, validates every citation, and then scores each valid
choice on the held-out grid with the same paired-replay rule used for the
non-LLM selectors (`heldout.json`). Decoding is constrained by a JSON-schema
grammar: `config` must be an allowed name and citations must be supplied IDs.

```
pip install -r evaluation/requirements-llm.txt   # builds llama.cpp from source if no wheel
# the official Qwen GGUF is published as two shards; pass the first
huggingface-cli download Qwen/Qwen2.5-7B-Instruct-GGUF \
    --include 'qwen2.5-7b-instruct-q4_k_m-0000?-of-00002.gguf' --local-dir models/
huggingface-cli download bartowski/Meta-Llama-3.1-8B-Instruct-GGUF \
    Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf --local-dir models/
python3 evaluation/model_audit.py evaluation/results/controlled-2026-09-26 \
    --backend llamacpp --gguf models/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf \
    --model Qwen2.5-7B-Instruct-Q4_K_M \
    --out evaluation/results/model-audit-qwen2.5-7b
# exploratory, post hoc: partially matched cited-deletion probe (one seed)
python3 evaluation/cited_deletion_probe.py evaluation/results/controlled-2026-09-26 \
    evaluation/results/model-audit-qwen2.5-7b --gguf models/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf \
    --out evaluation/results/model-audit-qwen2.5-7b/probe-cited-deletion
python3 evaluation/summarize_model_audit.py evaluation/results/model-audit-qwen2.5-7b \
    evaluation/results/model-audit-llama3.1-8b --out evaluation/results/model-audit-summary \
    --tex ../paper/model-audit.tex
```

The run records the SHA-256 of every GGUF shard and its `general.*` metadata in
`plan.json`. A 7B Q4 model needs about 6 GB RAM. `--backend ollama --manifest
<file>` targets a local Ollama server instead. Use `--purpose pipeline-check` for
plumbing tests with toy models; such runs must not be reported as results, and the
summarizer refuses them.

### Hosted models through free APIs (`--backend api`)

Larger models than a four-core CPU can hold are run through OpenAI-compatible APIs.
Keys are read only from `OPENROUTER_API_KEY`, `GEMINI_API_KEY` or `CHATGPT_API_KEY`
and are never written to results. Prompts, evidence, seeds, the answer schema and
held-out scoring are identical to local runs.

```
python3 evaluation/model_audit.py evaluation/results/controlled-2026-09-26 \
    --backend api --provider openrouter --model nvidia/nemotron-3-super-120b-a12b:free \
    --response-format json_schema --out evaluation/results/model-audit-api-nemotron-super
python3 evaluation/cited_deletion_probe.py evaluation/results/controlled-2026-09-26 \
    evaluation/results/model-audit-api-nemotron-super \
    --out evaluation/results/model-audit-api-nemotron-super/probe-cited-deletion
```

`--response-format json_schema` sends the local grammar's schema (OpenRouter is
told to route only to providers that honor it); `json_object` or `none` fall back
to the prompt and still re-validate every answer. A single surrounding Markdown
fence is removed and flagged. Each call records the provider-reported model,
response id, fingerprint, routing and any retried 429/5xx errors. Hosted weights
cannot be hashed and may change or be re-routed, so API results are reported as
less reproducible than the local GGUF runs. `--min-interval` (default 6 s) paces
requests for free-tier rate limits.

The local runs above used `model_audit.py` as of commit 437076c (the hash in
their `plan.json`); adding the API backend did not change the local code path.

### Recorded results (2026-09-26)

[`results/model-audit-summary/summary.md`](results/model-audit-summary/summary.md)
summarizes four runs, all on a four-core CPU container with llama-cpp-python
0.3.35 and weights whose SHA-256 equal the publishers' Hugging Face LFS hashes:

| Model | Weights SHA-256 | Calls | Mean s/call |
|---|---|---|---|
| Qwen2.5-7B-Instruct Q4_K_M (2 shards) | `dfce12e3…` + `539cf93f…` | 20/20 valid | 80.2 |
| Llama-3.1-8B-Instruct Q4_K_M | `7b064f58…` | 30/30 valid | 77.5 |
| Qwen2.5-14B-Instruct Q4_K_M (3 shards) | `a09ea5e7…` + `21b9457d…` + `c8d37006…` | 20/20 valid | 156.8 |
| Phi-4 Q4_K (microsoft/phi-4-gguf) | `5652b9be…` | 30/30 valid | 150.5 |

* Responses were byte-identical across the five seeds (greedy decoding), so the
  seeds are not independent replicates.
* Qwen chose the explicit control in the full, no-graph and no-retrieval contexts
  (paired improvement exactly zero, as for the non-LLM selectors) and 50 us slack
  on one CPU without evidence (-145 +- 125 % and -180 +- 156 % at 5/8 ms).
* Llama chose 50 us slack on one CPU in all four contexts, i.e. worse than control
  on replay even when given only the training table.
* Qwen2.5-14B behaves like Qwen2.5-7B. Phi-4 chooses control with evidence and
  1 ms slack on one CPU without it (-631 +- 183 % and -699 +- 206 %).
* Phi-4 is the only model with an estimable, citation-specific preregistered
  result: deleting its six cited runs changes the action for all seeds, deleting
  six matched uncited runs for none. Its preregistered controls are runs of other
  configurations; the post hoc probe, whose controls are other runs of the chosen
  configuration, agrees. The changed choices are not evidence-driven, because the
  remaining runs still favor control.
* Faithfulness: Qwen cites the single training table, which has no same-kind
  control, so it is non-estimable. For Llama, deleting cited and matched uncited
  runs both changed the action, so its sensitivity is not citation-specific.
  The post hoc probe (`probe-cited-deletion/`) found citation-specific sensitivity
  for Qwen in one deterministic response; this is not a faithfulness estimate.
* [`claim-audit.json`](results/model-audit-summary/claim-audit.json) checks all 28
  quantitative claims in the 20 distinct explanations (labels drafted with an AI
  assistant, verified by one author with no changes, labeled blind by three
  annotators who are not authors (non-author status by author confirmation;
  Cohen's kappa 0.918, 0.856
  and 0.885; Fleiss 0.859), and released with their
  checks; see `claim_review_agreement.py`): 7 correct, 1 partly
  wrong, 4 unsupported priors, 16 wrong, misattributed, overstated or in the wrong
  unit (8 of 12 for the 7-8B models, 8 of 16 for the 14B models). All quoted
  decimals occur in the prompt, so citation checks verify provenance, not
  correctness.
* [`claim_taxonomy.py`](claim_taxonomy.py) tabulates every labeled claim (local
  and hosted) by model and error type and writes the paper's claim table
  (`python3 claim_taxonomy.py --out ../../paper/claim-taxonomy.tex`).
* [`claim_label_autocheck.py`](claim_label_autocheck.py) re-derives the expected
  label of claims whose form a rule can decide (56 of 97: values attributed to
  the training table, run lists, superlatives, ranges, thresholds, units,
  no-evidence claims) from the evidence; all drafted labels agree, and a
  mutation test (`--mutation-test`) detects 76 of 97 flipped labels. With
  `--csv` it adds an `auto_check` column to the review sheet.
* [`claim_review_agreement.py`](claim_review_agreement.py) exports the drafted
  claim labels for human review (`paper/claim-label-review.csv`), reports
  agreement and Cohen's kappa between the drafted and reviewed labels, and with
  `--apply` writes the verified labels back into `claim-audit.json`.
* [`citation_analysis.py`](citation_analysis.py) counts what the 50 valid
  full-context answers cite (training table, graph item, runs of the chosen or
  another configuration, and each cited run's position in the evidence list)
  and writes [`citations.json`](results/model-audit-summary/citations.json).

Hosted runs (2026-09-27, OpenRouter, `--response-format json_schema`,
`--max-tokens 4096`, `--min-interval 2`; total cost about 0.5 USD):

| Model | Valid calls | Routed providers | Mean s/call |
|---|---|---|---|
| meta-llama/llama-3.3-70b-instruct | 30/30 | AkashML, DeepInfra, Parasail | 19.8 |
| qwen/qwen3-235b-a22b-2507 | 29/30 (one truncated) | DeepInfra, GMICloud, Nebius, Novita | 8.0 |
| deepseek/deepseek-v3.2 | 20/20 | Alibaba, AtlasCloud, Baidu, DeepInfra | 5.1 |
| nvidia/nemotron-3-ultra-550b-a55b | 30/30 | DeepInfra | 2.1 |
| google/gemini-3.8-flash | 20/20 | Google AI Studio | 3.4 |
| google/gemini-3.1-pro-preview | 20/20 | Google | 7.9 |

* Unlike the local runs, hosted responses differ across seeds at temperature 0,
  and some providers ignore the schema's 400-character explanation limit.
* All six choose control whenever evidence is given. Without evidence, Llama-70B
  chooses 1 ms slack on one CPU (-631 +- 183 %, -699 +- 206 %), Qwen3-235B does so
  for 3 of 5 seeds, and DeepSeek chooses 50 us slack on one CPU. Both Gemini models choose 50 us slack on one CPU without
  evidence (-145 +- 125 %, -180 +- 156 %). Nemotron-Ultra chooses control
  without evidence too, explicitly as a "conservative" default without support.
* Faithfulness: DeepSeek and both Gemini models cite the single table (non-estimable). For Llama-70B,
  Qwen3-235B and Nemotron-Ultra neither cited nor matched uncited deletion changes the action; the
  remaining runs still favor control, so this is consistent with the evidence but
  says nothing about reliance on the cited items.
* Claim audit of the distinct full-context explanations: 44 of 69 claims correct,
  25 wrong or overstated (Llama-70B 2/7, Qwen3-235B 3/6, DeepSeek-V3.2 6/16,
  Nemotron-Ultra 10/23, Gemini Flash 2/12, Gemini Pro 2/5; every Nemotron
  explanation misstates the s50000_aone range). "Consistently lowest" is labeled
  overstated because s50000_aall is lowest in 8 of 10 retrieval blocks.
* A `nvidia/nemotron-3-super-120b-a12b` run was stopped unfinished (about six
  minutes per call); it produced no result and is not reported.

`results/model-audit-2026-09-26/` keeps the earlier failed Ollama attempt as history.

## Re-analyses for the paper's appendices

* `scale_family_analysis.py` (Appendix D): results by model scale and family
  from the existing full-context records; no model calls.
* `entailment_judge.py` (Appendix C): eight attribution judges (NLI
  cross-encoders, Flan-T5-large, AlignScore-large, MiniCheck) on the 93
  evidence-based claims; `--tex` rebuilds the table from the saved outputs.
* `prompt_robustness.py` (Appendix E): `run` reruns the six hosted models
  with a paraphrased prompt, reversed or shuffled evidence, no citation cap
  and temperature 0.7 (needs `OPENROUTER_API_KEY`; 150 calls cost 0.83 USD);
  `score` recomputes the table from `results/prompt-robustness/records.jsonl`.
* `mitigation_baseline.py` (Appendix F): reruns the six hosted models with a
  verify instruction, precomputed summary statistics and both; `validate`
  compares its automatic checks with the verified labels on the original runs;
  `score` rebuilds the table from `results/mitigation-baseline/records.jsonl`.
* `reasoning_models.py` (Appendix G): within-model reasoning toggles for four
  hosted models (reasoning on for DeepSeek-V3.2 and Nemotron, the Qwen3
  thinking variant, minimal reasoning for Gemini Flash); an answer counts only
  if the requested reasoning was spent. `attempt1-records.jsonl` keeps the
  first attempt, in which some providers silently dropped reasoning under a
  strict JSON schema.
* `precision_check.py` (Appendix H): compares the 4-bit local runs with bf16
  reruns of Llama-3.1-8B and Phi-4 (`model_audit.py --provider-order ...
  --quantization bf16`) and an 8-bit Q8_0 rerun of Qwen2.5-7B in llama.cpp.
* `reliance_redesign.py` (Appendix I): cited-versus-uncited deletion with the
  training table split into per-configuration items (kind-matched test A) and
  with configuration-matched controls (test B), for the hosted models and the
  bf16 Llama-3.1-8B and Phi-4.
* `evidence_instances.py` (Appendix J): reruns the hosted models on three
  further evidence instances built from training-side data (4 ms calibration
  runs as retrieval items, permuted labels, the second measurement session) and
  scores them with the automatic checks.
* `domain_sqlite.py` (Appendix K): a second domain. `measure` collects 120
  SQLite runs (synchronous NORMAL/OFF × journal DELETE/WAL; training, retrieval
  and test roles); `run` queries the hosted models with full and no evidence;
  `score` scores choices by test replay and explanations by the automatic
  checks. `explanations-read.csv` holds an AI-assisted reading of the 27
  full-evidence explanations; an author verified every reported misstatement
  (`paper/author-verification.md`).
* `blind_round3.py` (Appendix C of the paper): blind sheets and scoring for
  the third annotation round in `paper/annotation-round3/`. Task A has the
  annotator extract claims from the 27 full-context explanations (returned
  `taskA-claims.csv`: 119 spans; heuristic recall 71/77 = 92.2%, precision
  71/119 = 59.7%; the span-by-span reconciliation `taskA-adjudication.csv`
  covers 77/77 audited claims and 82/119 spans). Task B has the annotator
  label the 27 SQLite explanations (returned `taskB-sqlite.csv`: agreement 26/27
  = 96.3%, Cohen's kappa 0.926; training table 27/27, kappa 1.00). `score`
  reads the returned files, checks the adjudication against the blind sheet,
  and writes `results/model-audit-summary/blind-round3.json` with Wilson and
  bootstrap intervals, confusion matrices and the unmatched lists:

  ```
  python3 blind_round3.py score --dir ../../paper/annotation-round3 \
      --json results/model-audit-summary/blind-round3.json
  ```
 (not in the paper; study not yet run): materials for a
  human-impact study ready for pre-registration (`paper/human-study/protocol.md`). `build`
  writes the stimuli (verbatim misstated explanations, minimally corrected
  versions, probes with answers computed from the evidence) and a static
  response instrument; `power` sizes the study by simulation; `analyze` runs
  the planned tests on returned response files. No human data exist.

## Review-driven derived analyses (2026-12-19; saved data only, no API)

```bash
python3 judge_failure.py --out results/model-crosscheck/judge-failure.json --tex ../../paper/judge-failure.tex --envelope-tex ../../paper/judge-envelope.tex
python3 failure_taxonomy.py --results results --out results/model-audit-summary/failure-taxonomy.json --tex ../../paper/failure-taxonomy.tex
python3 evidence_format.py --results results --out results/domain-sqlite/evidence-format.json --tex ../../paper/evidence-format.tex
```

- `judge_failure.py` compares the same four judges on the 97 atomic claims and on
  the explanations they scored (pairwise kappa, severity ordering on the 79 common
  items, and the envelope of judge flags against the automatic proxies), from
  `results/model-crosscheck/`.
- `failure_taxonomy.py` splits the 41 verified misstatements by deterministic rules
  on the audited claim text, reads each claim's model/variant choice from the model
  records, and assembles the Proposition 2-4 crosswalk (Appendix N Table 30).
- `evidence_format.py` builds the SQLite evidence-format contrast from
  `domain-sqlite` and `text-evidence*` summaries (Appendix M Table 20).

And the default-optimal versus non-default split of the committed Linux results:

```bash
python3 nondefault_subset.py --results results --out results/model-audit-summary/nondefault-subset.json --tex ../../paper/nondefault-subset.tex
```

- `nondefault_subset.py` recomputes, with no new model call, the held-out and
  retrieval block winners, the 50 main-audit full-context answers split by the
  chosen configuration (default versus the five non-default choices, with the
  verified claims), the I1 4 ms / I2 relabel / I3 session instances and the
  assigned-decision rows, plus the default-optimal reruns (Appendix K, Table 18).

All four scripts are rerun and checked by `reproduce_paper.py` (175 of 175
checks in the current suite).

## Offline dataset audit

`../scripts/audit_semantos_data.py` verifies the released data files against
`../data/MANIFEST_SHA256.csv` and `../data/dataset_audit.json` (path, group,
format, rows, bytes, SHA-256; hygiene counters; corpus counts; 86-item kit
status (two returned responses from self-identified non-author volunteers, 86/86 items each); model provenance):

```bash
python3 ../scripts/audit_semantos_data.py --check
```

See `../DATA_CARD.md` and `code/tests/test_data_audit.py`.

## Claim-to-evidence verifier and repair gate

`verifier_gate.py` turns the exact claim checks of the audit into a deterministic
post-hoc gate over saved answers and their frozen evidence, with no model call:

```bash
python3 evaluation/verifier_gate.py evaluate \
  --out evaluation/results/verifier-gate --tex ../paper/verifier-gate.tex
```

It reads the table, retrieval runs, summary items and documentation text from the
evidence schema (kernel JSON and SQLite prose), checks unsupported numbers and
units, ranges against all-run or cited-run min/max, table attribution,
superlatives, significance words, universal quantifiers/frequencies and false
"lower than any" comparisons, and flags one-sided citation lists.  Each flag
carries a exact-span replacement (range endpoints, measured block count, unit,
table value, comparison or an added competitor run); replacements are applied
right to left and re-checked, and explanations whose unsupported number cannot
be grounded are blocked instead.  `evaluate` reports agreement with the 60 blind LLM (Claude) labels (not human
annotation; 33 flagged, TP 30 / FP 3 / FN 0 / TN 27, kappa 0.90; the
27 passed items carry 0 LLM-flagged misstatements, 95% Wilson upper bound 12.5%),
exactness on the 27 full-context explanations (25/25 flagged), the 330 variant
explanations (181 flagged, 179 repaired clean, 2 blocked; 245 one-sided
citation lists repaired) and the 50 main answers (47 flagged explanations
repaired, 46 one-sided lists cleared, all 50 decisions unchanged).  The
regression suite is `code/tests/test_verifier_gate.py`.  `verifier_gate_heldout.py`
scores the frozen rules on held-out data (SQLite Task B independent blind labels,
kernel instances, added hosts, controls, assigned-decision template; 431 answers),
and `variant_claim_audit.py` performs the atomic-claim and repair audit of the
270 non-blind variant explanations; both are covered by
`code/tests/test_gate_heldout_audit.py`.

## Second blind reading, unseen sample and reader evaluation

`score_human_blind_extension.py` scores the two returned blinded sheets in
`paper/annotation-blind-extension/` against their key: the 27 SQLite Task B
explanations (second reading, for agreement with the independent annotator),
38 stratified items from the 106 unseen held-out explanations (gate vs human,
automatic proxy and exact McNemar, post-stratified to 106), and 28 A/B
repaired-original pairs (faithfulness, readability, decision usefulness, and
whether either side carries an awkward or false claim, with exact sign tests).
It recomputes the frozen gate and the automatic proxy on the 106 unseen items
from the saved records.  Outputs: `results/blind-extension/summary.json`,
`../paper/blind-extension.tex`, `../paper/reader-eval.tex` and
`../paper/annotation-blind-extension/RESULTS.md`.

    python3 evaluation/score_human_blind_extension.py

## Gate deployment modes: repair versus abstain/flag-only

`gate_mode_evaluation.py` compares the two deployment policies of the same
frozen rule module (`verifier_gate.py`, SHA-256 checked unchanged; no model
call): repair mode edits flagged rationales, re-checks them and blocks the
unrepairable ones, while abstain/flag-only mode serves only the gate-passed
rationales unedited and withholds flagged ones for review.  It reports the
shared detection operating point (recall, PPV, false-flag rate, F1, with Wilson
and Clopper-Pearson 95% intervals), coverage and served-item risk with exact
risk bounds on the blind 60 (LLM-checked, Claude; not human annotation), SQLite Task B (first and second blind readings),
unseen 38, the 27 verified full-context explanations and the 432-statement
stress benchmark, plus operational coverage on 853 unique natural explanations
and 432 constructed statements.  Outputs: `results/gate-modes/summary.json`,
`../paper/gate-modes.tex`, `../paper/gate-modes-deploy.tex` and
`../paper/gate-modes-corpus.tex`; tests in `code/tests/test_gate_mode_evaluation.py`.

## Dependence-aware claim-error-rate intervals

`claim_rate_cis.py` recomputes Wilson / Clopper-Pearson intervals, CR1
cluster-robust intervals and cluster bootstrap intervals (models, explanation
clusters, source sentences) for 41/97, the three blind annotators (37, 38, 35),
the expanded 118-statement set (47, 43, 44, 41) and the distinct model-claim
count (25/67).  Outputs: `results/claim-rate-ci/summary.json` and
`../paper/claim-rate-ci.tex`; tests in `code/tests/test_claim_rate_cis.py`.

## Reliance matched-deletion power

`claim_reliance_power.py` reads only the saved model-audit records to explain
why matched deletion is non-estimable for 5 of 10 models (the frozen kernel
evidence has one table item, cited by every full-context answer of those five
models, so no same-kind uncited table control exists; 25 of 49 seeds), reports
the observed discordant counts among the 24 estimable seeds (5 cited-only,
0 uncited-only; exact two-sided p = 0.0625), and computes the minimum paired
matched-deletion counts per model for 80% power at two-sided alpha = 0.05
under an exact McNemar test across reliance effects of 5--30 points with 0% or
10% background uncited change.  With 5 seeds the exact two-sided test has 0%
power because its smallest attainable p is 2/32 = 0.0625.  Outputs:
`results/reliance-power/summary.json` and `../paper/reliance-power.tex`; tests
in `code/tests/test_claim_reliance_power.py`.

`evidence_format.py --tex-main` also emits `../paper/sqlite-conflict.tex`, the
compact conflict-regime table promoted to §5.5 (21/27 follow the runs, 13/21
misstate, prose logs 10/30, logs with documentation 0/28, documentation only
0/30, neutral excerpts 15/30; six hosted models).

## Multiplicity adjustment of the quoted tests

`multiple_comparison_audit.py` recomputes every hypothesis-test p value quoted
in the paper from the committed result summaries only (no new model call,
label or observation) and applies Holm-Bonferroni and Benjamini-Hochberg (FDR)
at alpha = 0.05 to four blocks and their union (39 tests): 15 primary tests
(two citation binomials, two block sign tests, four gate McNemar tests, the
pooled reliance McNemar, four reader sign tests, two scale re-analyses), four
one-sided calibration binomials (Appendix A), four gate label-permutation tests
(one-sided Monte-Carlo floor 1/(B+1) = 5e-5, B = 20,000) and 16 reader sign
tests by repair category.  Outputs: `results/multiple-comparison/summary.json`,
`../paper/multiple-comparison-main.tex` and `../paper/multiple-comparison-all.tex`;
tests in `code/tests/test_multiple_comparison_audit.py`.  In the primary family
(m = 15) Holm rejects 3 tests and BH 7; in the 39-test family Holm rejects 7
and BH 8, and the exploratory scale tests do not survive (Holm 0.60--0.62,
BH q = 0.070).

## Disagreement decomposition, label-boundary sensitivity and gate baselines

`disagreement_audit.py` recomputes from released label sheets only (no new
label, annotator or call): (i) agreement beyond Cohen's kappa for each of the
three blind non-author annotators on the 97 claims (PABAK, Gwet AC1, positive
and negative agreement); (ii) the classification of all 21 pairwise
disagreements (10 parenthetical-scope reads of ``lowest across all retrieval
runs (runs 0--5)'' = ids 58, 63, 69, 73, 77; 4 part-whole boundary; 3
``significantly lower'' without a test; 2 range basis; 2 stale blind-sheet
rows = ids 48, 53), kappa after excluding the stale rows (n=95) and the
five scope rows (n=90; annotator 2: 0.808 -> 0.848 -> 0.954; annotator 3:
0.871 -> 0.977), and the majority-of-three non-author rate 36/97 vs the
verified 41/97 (exact McNemar 0.0625); (iii) the SQLite Task B two-reading
confusion table (12/7/2/6), kappa 0.32, PABAK 0.33, Gwet AC1 0.36,
positive/negative agreement 72.7%/57.1%, exact McNemar marginal-shift
p = 0.180, complete/incomplete 66.7% each, distinct texts 16/23, and the two
duplicate-text groups with mixed second labels (2/2 vs 0/2 first).
Outputs: `results/disagreement-audit/summary.json`,
`../paper/disagreement-panel.tex`, `../paper/disagreement-taskb.tex`; tests
in `code/tests/test_disagreement_audit.py`.

`gate_baseline_audit.py` scores three fixed trivial checkers against the frozen
gate (gate counts from committed summaries; no model call): number-only (a
number absent from the evidence text/values at written precision),
keyword-only (a fixed trigger-word list) and lexical token-Jaccard overlap
(AUROC).  Sets: stress-432 (labels by construction), blind-60, TaskB-27 and
unseen-38.  The gate has kappa 0.84/0.90/0.93/0.65 against number-only
-0.48/0.23/0.41/0.38, keyword-only 0.33/0.03/0.00/0.00 and Jaccard AUROC
0.39/0.55/0.69/0.33.  Outputs: `results/gate-baselines/summary.json` and
`../paper/gate-baselines.tex`; tests in `code/tests/test_gate_baseline_audit.py`.
