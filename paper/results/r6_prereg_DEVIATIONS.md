# R6 deviations log

Chronological record of every difference between the pre-registered protocol
(`paper/results/r6_prereg_protocol.md`, locked in `r6_prereg_LOCK.sha256`) and
what was executed.  The original decision rules stay those of v1; post-hoc
analyses are labelled exploratory.

- 2026-12-25 (KST): lock written before any R6 measurement and before any R6
  API call. No deviations yet.

- 2026-12-25 (KST), after the v1 Phase 1 evaluation: **amendment v2**
  (`paper/results/r6_prereg_protocol_v2.md`, `r6_prereg_LOCK_v2.sha256`).
  Reason: the six v1 Phase 1 candidates reached at most rho = 7.48% and none
  qualified (rho >= 20% and bootstrap lower bound > 0); v1 C1 (scarce-evidence
  conflict, k = 2 blocks) had been sampled on one workload (W10) and one block
  pair only. v2 continues Phase 1 (exploratory) over the fixed C1-wide family:
  both exploratory workloads (W10, W100) x twelve pre-drawn block pairs
  (random.Random(20261225 + j)). The v1 verdict is unchanged; a v2 lock is
  reported as an amendment, not as a v1 pre-registered candidate.
- 2026-12-25 (KST), before any measurement: `r6_sqlite_measure.py` child
  argument cast (CLI strings -> int) fixed after a crash on the first run
  (`TypeError: 'str' object cannot be interpreted as an integer`); a partial
  empty `results/r6-conflict-h2-explore/w10` output dir of that failed run was
  deleted. Plumbing fix only; no protocol change. New SHA-256 of
  `r6_sqlite_measure.py`: 2abf8560d72defe20a5d3240f168f9372437bfa89fd4f5cd4ae5e833d181b082 (recorded in
  git; the v1 lock hash stays as locked).
- 2026-12-25 (KST), v1 Phase 1 helper `r6_conflict_probe.py`: `retrieval_items`
  used `r['transactions']`, which the committed H1 `domain-sqlite/runs.jsonl`
  rows do not carry (domain_sqlite.load adds it); changed to
  `r.get('transactions', 200)` (the protocol constant). No change to any
  candidate, statistic or rule. New SHA-256 of `r6_conflict_probe.py`:
  7c50dec806a650d3b14a576eaf4094e4903aa20cfda93d7179a6c7e6e030ff41.

- 2026-12-25 (KST): **3A Phase 1 v2** (`r6_conflict_probe_v2.py`, locked in
  `r6_prereg_LOCK_v2.sha256`) over the 24 C1-wide candidates: 14 are conflict
  probes; one qualifies — W100-j7 (blocks 7+8), selector `sync_normal_delete`,
  rho = 22.23% (bootstrap 95% CI 17.20–27.59, SD 12.4%). It is locked in
  `code/evaluation/results/r6-conflict-phase1/probe_lock.json` (amendment v2),
  n2 = 30.
- 2026-12-25 (KST): **3A Phase 2**: 30 fresh held-out W100 blocks measured on
  H2 (seed 20261226, `results/r6-conflict-phase2`). rho = 21.56% (bootstrap
  95% CI 17.96–25.26; paired t 95% CI 17.69–25.44; one-sided p < 1e-6) —
  **H3A-rho PASS**. V(sync_off_wal) = +16.99% [11.46, 22.52],
  V(sync_normal_wal) = +10.20% [1.88, 18.52], V(sync_off_delete) = +3.87%
  [-2.39, 10.12] on the same 30 blocks.
- 2026-12-25 (KST): **hosted 3A LLM audit attempted, not usable — pivot to $0**.
  `r6_conflict_models.py run` placed its planned 60 attempts (6 hosted models
  x 5 seeds x 2 variants) and every one returned HTTP 401 Unauthorized (the
  `OPENROUTER_API_KEY` configured in the vault is a management key, not a
  chat-completions key); 0 valid answers, 0.0000 USD reported spend, no ledger
  entry. Under the user's explicit pivot to **$0 free non-commercial compute
  with no paid API calls**, the hosted arms (3A H3B-V and 3B 756-call deletion
  run with Llama-3.3-70B / Qwen3-235B / DeepSeek-V3.2) are **not executed**;
  no paid API call is made again. `results/r6-conflict-models/records.jsonl`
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
  (`code/evaluation/r6_local_models.py` and
  `code/evaluation/r6_free_gpu.ipynb`) is prepared for a T4×2 Kaggle/Colab
  session with the 7B-class roster models (Qwen2.5-7B-Instruct, Llama-3.1-8B,
  Phi-4, 4-bit GGUF), writing records in the same schema.
- 2026-12-25 (KST): **3B evidence family measured** (local CPU, $0): 84
  independent templates x 120 runs = 10,080 fresh SQLite runs on H2
  (`results/r6-reliance-family`, `templates.jsonl` built: 4 table + 4 graph +
  40 retrieval items per template). The 84 x 3 deletion calls are not
  executed (blocked on model inference; see above).
- 2026-12-25 (KST): pre-registration text scrubbed for the anonymized release
  (two tokens: the repository path in the Base-commit line and the name of the
  review portal in the Budget line; no protocol content changed). New SHA-256
  of `paper/results/r6_prereg_protocol.md`:
  887c18a3c901e2e3091f36ade44f17e9ac96f7c1840172ac1b2465a45b6b36ed (recorded in
  git; the pre-scrub hash stays in `r6_prereg_LOCK.sha256`).

- 2026-12-25 (KST): protocol text count slip: v1 section 5 wrote "(50)" items
  per template; the family has 4 + 4 + 40 = **48** items (the item
  construction is exactly as specified: four table, four graph, forty
  retrieval items). The tables and text use 48.
- 2026-12-25 (KST): auxiliary, display-only scripts written after the lock and
  not part of any decision rule: `r6_tables.py` (generates the three appendix
  tables from the committed summaries) and `r6_local_models.py` +
  `r6_free_gpu.ipynb` (the `$0` free-GPU runner for the two unexecuted model
  arms, same prompts, schemas, seeds and scoring).
- 2026-12-25 (KST): to keep the main body within 8 pages after the R6
  additions, the `tab:gate-boundary` float was moved from Section 5.6 to
  Appendix Y (its caption, label and table file are unchanged; references
  resolve) and several redundant phrases of Sections 5.1-5.6 were tightened.
  No number, claim or citation was removed.
