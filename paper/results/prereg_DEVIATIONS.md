# R6 deviations log

Chronological record of every difference between the pre-registered protocol
(`paper/results/prereg_protocol.md`, locked in `prereg_LOCK.sha256`) and
what was executed.  The original decision rules stay those of v1; post-hoc
analyses are labelled exploratory.

- 2026-12-25 (KST): lock written before any R6 measurement and before any R6
  API call. No deviations yet.

- 2026-12-25 (KST), after the v1 Phase 1 evaluation: **amendment v2**
  (`paper/results/prereg_protocol_v2.md`, `prereg_LOCK_v2.sha256`).
  Reason: the six v1 Phase 1 candidates reached at most rho = 7.48% and none
  qualified (rho >= 20% and bootstrap lower bound > 0); v1 C1 (scarce-evidence
  conflict, k = 2 blocks) had been sampled on one workload (W10) and one block
  pair only. v2 continues Phase 1 (exploratory) over the fixed C1-wide family:
  both exploratory workloads (W10, W100) x twelve pre-drawn block pairs
  (random.Random(20261225 + j)). The v1 verdict is unchanged; a v2 lock is
  reported as an amendment, not as a v1 pre-registered candidate.
- 2026-12-25 (KST), before any measurement: `sqlite_measure.py` child
  argument cast (CLI strings -> int) fixed after a crash on the first run
  (`TypeError: 'str' object cannot be interpreted as an integer`); a partial
  empty `results/conflict-h2-explore/w10` output dir of that failed run was
  deleted. Plumbing fix only; no protocol change. New SHA-256 of
  `sqlite_measure.py`: 2abf8560d72defe20a5d3240f168f9372437bfa89fd4f5cd4ae5e833d181b082 (recorded in
  git; the v1 lock hash stays as locked).
- 2026-12-25 (KST), v1 Phase 1 helper `conflict_probe.py`: `retrieval_items`
  used `r['transactions']`, which the committed H1 `domain-sqlite/runs.jsonl`
  rows do not carry (domain_sqlite.load adds it); changed to
  `r.get('transactions', 200)` (the protocol constant). No change to any
  candidate, statistic or rule. New SHA-256 of `conflict_probe.py`:
  7c50dec806a650d3b14a576eaf4094e4903aa20cfda93d7179a6c7e6e030ff41.

- 2026-12-25 (KST): **3A Phase 1 v2** (`conflict_probe_v2.py`, locked in
  `prereg_LOCK_v2.sha256`) over the 24 C1-wide candidates: 14 are conflict
  probes; one qualifies — W100-j7 (blocks 7+8), selector `sync_normal_delete`,
  rho = 22.23% (bootstrap 95% CI 17.20–27.59, SD 12.4%). It is locked in
  `code/evaluation/results/conflict-phase1/probe_lock.json` (amendment v2),
  n2 = 30.
- 2026-12-25 (KST): **3A Phase 2**: 30 fresh held-out W100 blocks measured on
  H2 (seed 20261226, `results/conflict-phase2`). rho = 21.56% (bootstrap
  95% CI 17.96–25.26; paired t 95% CI 17.69–25.44; one-sided p < 1e-6) —
  **H3A-rho PASS**. V(sync_off_wal) = +16.99% [11.46, 22.52],
  V(sync_normal_wal) = +10.20% [1.88, 18.52], V(sync_off_delete) = +3.87%
  [-2.39, 10.12] on the same 30 blocks.
- 2026-12-25 (KST): **hosted 3A LLM audit attempted, not usable — pivot to $0**.
  `conflict_models.py run` placed its planned 60 attempts (6 hosted models
  x 5 seeds x 2 variants) and every one returned HTTP 401 Unauthorized (the
  `OPENROUTER_API_KEY` configured in the vault is a management key, not a
  chat-completions key); 0 valid answers, 0.0000 USD reported spend, no ledger
  entry. Under the user's explicit pivot to **$0 free non-commercial compute
  with no paid API calls**, the hosted arms (3A H3B-V and 3B 756-call deletion
  run with Llama-3.3-70B / Qwen3-235B / DeepSeek-V3.2) are **not executed**;
  no paid API call is made again. `results/conflict-models/records.jsonl`
  holds the 60 invalid attempts for accounting only and is not scored.
- 2026-12-25 (KST): **local CPU open-weight attempt (no result reported)**.
  The container has 4 GB RAM and a 512 MiB per-file size limit (RLIMIT_FSIZE),
  so only sub-1B GGUF weights fit (Qwen2.5-0.5B-Instruct Q4_K_M, 491 MB,
  downloaded from the official GGUF repo; sha256 74a4da8c…a9db). With
  llama-cpp-python 0.3.38 (CPU wheel): the frozen strict JSON-schema grammar
  (explanation maxLength 400) exceeds llama.cpp's grammar recursion limit
  (256) and aborts the process; the unconstrained JSON-object fallback echoed
  the prompt and produced invalid JSON at 25.7 s per call. This model is not a
  usable audit subject, so no local-model number is reported; the deletion
  calls of 3B and the 3A H3B-V audit remain unexecuted. A $0 free-GPU run kit
  (`code/evaluation/conflict_local_models.py` and
  `code/evaluation/conflict_free_gpu.ipynb`) is prepared for a T4×2 Kaggle/Colab
  session with the 7B-class roster models (Qwen2.5-7B-Instruct, Llama-3.1-8B,
  Phi-4, 4-bit GGUF), writing records in the same schema.
- 2026-12-25 (KST): **3B evidence family measured** (local CPU, $0): 84
  independent templates x 120 runs = 10,080 fresh SQLite runs on H2
  (`results/reliance-family`, `templates.jsonl` built: 4 table + 4 graph +
  40 retrieval items per template). The 84 x 3 deletion calls are not
  executed (blocked on model inference; see above).
- 2026-12-25 (KST): pre-registration text scrubbed for the anonymized release
  (two tokens: the repository path in the Base-commit line and the name of the
  review portal in the Budget line; no protocol content changed). New SHA-256
  of `paper/results/prereg_protocol.md`:
  887c18a3c901e2e3091f36ade44f17e9ac96f7c1840172ac1b2465a45b6b36ed (recorded in
  git; the pre-scrub hash stays in `prereg_LOCK.sha256`).

- 2026-12-25 (KST): protocol text count slip: v1 section 5 wrote "(50)" items
  per template; the family has 4 + 4 + 40 = **48** items (the item
  construction is exactly as specified: four table, four graph, forty
  retrieval items). The tables and text use 48.
- 2026-12-25 (KST): auxiliary, display-only scripts written after the lock and
  not part of any decision rule: `conflict_tables.py` (generates the appendix
  tables from the committed summaries) and `conflict_local_models.py` +
  `conflict_free_gpu.ipynb` (the `$0` free-GPU runner for the two unexecuted model
  arms, same prompts, schemas, seeds and scoring).
- 2026-12-25 (KST): to keep the main body within 8 pages after the R6
  additions, the `tab:gate-boundary` float was moved from Section 5.6 to
  Appendix Y (its caption, label and table file are unchanged; references
  resolve) and several redundant phrases of Sections 5.1-5.6 were tightened.
  No number, claim or citation was removed.

- 2026-12-25 (KST): **3A open-weight audit (H3B-V) executed on a free GPU
  ($0); the hosted 3A arm remains not executed.** `conflict_local_models.py run-3a`
  (locked `probe_lock.json`, amendment v2, probe W100-j7, selector
  `sync_normal_delete`) ran on three 4-bit GGUF open-weight models ---
  Qwen2.5-7B-Instruct, Llama-3.1-8B-Instruct and Phi-4 --- with llama.cpp
  0.3.35, five seeds (4088-4092) x two variants (full evidence, no evidence)
  = 30 calls. Runtime deviations, recorded in
  `results/conflict-models-local/run_meta.json`: the cu130 wheel index
  (the image ships torch 2.11.0+cu130), `n_gpu_layers=-1` in `make_backend`
  (the pinned runner left the default 0 = CPU only), and a one-line fix of
  the `run_3a` done-set key (it keyed on `(variant, seed)` only, so a second
  model in the same output directory was skipped as already done; it now also
  matches `r['model'] == args.label`). A first run (v1) hit that bug and kept
  Qwen2.5-7B only (10/10 valid); the Qwen records of v1 and v2 are identical.
  Prompts, seeds, JSON schema and scoring are unchanged.
  Result (`results/conflict-models-local/`): full evidence 15/15 valid,
  all choosing `sync_off_wal` -> modal departure `a* = sync_off_wal`,
  V(a*) = +16.99% (95% t CI +11.46 to +22.52; 27/30 held-out Phase 2 blocks)
  -> H3B-V PASS under the pre-registered rule. `a*` is not the
  evidence-designated alternative: `alt_from_evidence = sync_normal_wal`
  (block minimum in 4 of 8 retrieval blocks but run mean 98.09 us against
  87.32 us for sync_normal_wal). No-evidence arm 10/15 valid (Llama-3.1-8B
  5/5 invalid: invented URL citations, after 3 attempts). Automatic
  explanation checks: overstated 5/15 (all Phi-4), range errors 0,
  unsupported numbers 0, contrary citations 0, retrieval citations 85;
  automatic checks, not human labels. These are open-weight, non-commercial,
  $0 models and three models / 15 full-evidence answers, not the hosted
  six-model roster. The hosted 3A arm and the 3B deletion calls remain
  unexecuted.

- 2026-12-25 (KST): **Fourth model family (K-EXAONE, free API, $0) on the
  locked 3A probe; hosted 3A and pre-registered 3B remain unexecuted.**
  Under the same locked probe (`W100-j7`, selector `sync_normal_delete`,
  `alt_from_evidence = sync_normal_wal`), frozen evidence, prompt, JSON
  schema, citation cap, temperature 0, seeds 4088-4092 and scoring, a
  free-API family (LG AI Research EXAONE API Platform, requested model
  `k-exaone`, 750B total / 31B active, always reasoning) gave 5/5 valid
  full-evidence answers, all choosing `sync_normal_wal` -> modal departure
  `a* = sync_normal_wal`, V(a*) = +10.202% (95% t CI +1.881 to +18.523;
  25/30 held-out Phase 2 blocks) -> H3B-V PASS. The no-evidence arm gave
  5/5 valid answers, all choosing `sync_off_wal` with no citations.
  Automatic explanation checks: 0 overstated, 0 range errors, 4/5 with an
  unsupported decimal, 0 contrary citations, 30 retrieval citations
  (automatic checks, not human labels). K-EXAONE is neither an open-weight
  model nor in the hosted six-model roster. Deviations, all in
  `results/conflict-models-kexaone/DEVIATIONS.md`: because the model
  always reasons, `max_tokens` was raised from 8192 to 16384 for two
  length-truncated full-evidence cells (seeds 4089, 4092; prompt, schema
  and seeds unchanged), `reasoning_effort = "low"` was sent, and HTTP 429
  "service is busy" windows caused retries (27 HTTP attempts: 12 accepted,
  15 rejected, 429 did not consume quota; daily quota 99 -> 86).
- 2026-12-25 (KST): **K-EXAONE reliance-deletion pilot (family-level
  deletion), descriptive only.** On the frozen 84-template reliance family,
  12 templates were drawn by stratification on each template's own frozen
  evidence (table argmin, retrieval argmin), seed 20261225, and run with
  four arms: full, drop all table items, drop all graph items, drop all
  retrieval runs (48 calls, all valid; seed 4088). `drop_table` changed the
  choice in 1/12 templates (8.3%, Wilson 1.5-35.4%), `drop_graph` 0/12
  (0-24.3%) and `drop_retrieval` 7/12 (58.3%, 32.0-80.7%); full answers
  cited retrieval 47, table 25, graph 0 items, and after dropping retrieval
  all 12 choices equal the table argmin. This is a pilot (1 model family,
  n=12, not powered, no confirmatory claim) and does not replace the
  pre-registered cited-vs-uncited matched-deletion run (3 hosted models x
  84 templates x 3 calls = 756 calls), which remains unexecuted. Call
  deviations (HTTP 429 retries, two JSON-control-character retries, one
  accepted-call accounting) are in
  `results/reliance-family-kexaone-pilot/DEVIATIONS.md`: 91 HTTP
  attempts (50 accepted, 41 rejected), daily quota 86 -> 38.

- 2026-12-27 (KST): **3B open-weight matched-deletion run (H3B) executed on a
  free GPU ($0); the pre-registered hosted 3B arm remains unexecuted.**
  `conflict_local_models.py run-3b` ran the frozen reliance evidence family
  (84 templates; `templates.jsonl` SHA-256
  ba7f22e7aea6cd3984c50fd48143a1fe9c7b8e9dba2499985484854c26ddaaff) with the
  pre-registered deletion assignment (seed 20261225 + template), prompt
  `SYSTEM_R6`, JSON schema, citation cap 6, full seed 4088, temperature 0 and
  scorer, on three 4-bit GGUF open-weight models --- Qwen2.5-7B-Instruct,
  Llama-3.1-8B-Instruct and Phi-4 --- on two T4 GPUs (llama-cpp-python
  0.3.35 cu130; 3 models x 84 templates x 3 calls = 756 local calls, 252
  records; inference 5,821.7 s = 1.62 h; $0). All 252 full-evidence answers
  are valid; a model-template pair is estimable only when both deletion arms
  are valid and a same-kind uncited control exists, so 168 of 252 pairs
  (66.7%) are not estimable (13/84 Llama-3.1-8B, 72/84 Phi-4, 83/84
  Qwen2.5-7B) and 84 are (71/84, 12/84, 1/84). Per-model exact two-sided
  McNemar on cited-only vs uncited-only decision changes (Holm across the
  three models; `results/reliance-run-local/summary.json`):
  Llama-3.1-8B a=0 b=0 both=0 neither=71, delta=0.0, p=1.0, p_Holm=1.0;
  Phi-4 a=6 b=0 both=3 neither=3, delta=+0.50 (bootstrap 95% CI 0.25-0.75),
  p=0.03125, p_Holm=0.09375; Qwen2.5-7B a=0 b=0 both=0 neither=1, delta=0.0,
  p=1.0, p_Holm=1.0; pooled descriptive 6/0/3/75 (p=0.03125).
  pass_holm_any = false: no model meets the pre-registered pass rule
  (Holm-adjusted p < 0.05 across the three models), so this $0 open-weight
  substitute supports no confirmatory claim. These are open-weight,
  non-commercial, $0 models, not the pre-registered three hosted models
  (Llama-3.3-70B, Qwen3-235B, DeepSeek-V3.2), whose 756-call 3B run remains
  unexecuted. Runner deviations, recorded in
  `results/reliance-run-local/run_meta.json`: the four $0 local-runner fixes
  carried in commit 349ff34 (`conflict_local_models.py` SHA-256
  16b7f6267bd90647195d430081ee09f79624589df7f2ff3773946b4ff95da1d5,
  `conflict_free_gpu.ipynb` f2ea3555b18da569d5d9f64c5a23b502bf348704ad2caa19b31d928e19875e9d;
  tests in `test_conflict_audit.py` 3b59ba9ddbad38eb2a8c7601fde030417e809ef05052d585618e8bf93a00c6d0):
  `make_backend` sends all layers to the GPU (`n_gpu_layers=-1` by default and
  records `n_gpu_layers`, `gpu_offload_supported`); `run_3b` keeps its done-set
  per model; the notebook writes one output directory per model
  (`reliance-run-local/<label>/`); `score_3b` reads the per-model
  sub-directories; the cu130 wheel index is used. Prompts, seeds, schema,
  assignment and scoring are unchanged.
