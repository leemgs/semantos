# R6 3A open-weight audit (H3B-V) on the locked conflict probe

A `$0` open-weight substitute for the unexecuted hosted 3A arm: the locked
`W100-j7` evidence, system prompt, JSON schema, seeds 4088-4092 and scoring
of `conflict_local_models.py run-3a` / `score-3a` were run on three 4-bit GGUF
models (Qwen2.5-7B-Instruct, Llama-3.1-8B-Instruct, Phi-4) on two T4 GPUs
with llama.cpp (llama-cpp-python 0.3.35), 30 calls in total: 3 models x
2 variants (full evidence, no evidence) x 5 seeds. No API was called and no
money was spent.

Files

- `records.jsonl` - the 30 raw records (prompt, prompt_sha256, raw response,
  meta, validated answer, attempts, error), written by `run-3a`.
- `summary.json` - Kaggle `score-3a` output: per-model full-evidence choices,
  `n_full_valid = 15`, modal departure `a* = sync_off_wal`,
  `V(a*) = +16.986%` (95% t CI +11.457 to +22.516, 27/30 held-out blocks),
  `pass_h3b_v = true`.
- `rescore-local-summary.json` - the same summary recomputed on CPU with the
  pinned source (identical except `written_utc_ns`).
- `verification.json` - independent re-check of the records (prompt hashes
  against the lock, counts, V recomputation, automatic explanation checks).
- `run_meta.json` - pin commit, git diff applied on the GPU host, patched
  runner SHA-256, CUDA paths, timing, GGUF file hashes.
- `plan-*.json` - per-model manifest written by `run-3a` (GGUF shards and
  SHA-256, runtime, system prompt, seeds).
- `README.md` - this file (not part of the data manifest).

Reproduce the table and scoring locally (CPU, no model call):

    python3 code/evaluation/conflict_tables.py   # writes paper/conflict-3a.tex
    python3 code/evaluation/conflict_local_models.py score-3a \
        --lock code/evaluation/results/conflict-phase1/probe_lock.json \
        --heldout code/evaluation/results/conflict-phase2 \
        --out code/evaluation/results/conflict-models-local

Deviations from the pinned runner, recorded in
`paper/results/prereg_DEVIATIONS.md`: the `cu130` wheel index (the image
ships torch 2.11.0+cu130), `n_gpu_layers=-1` so llama.cpp actually uses the
GPUs, and a one-line fix of the `run_3a` done-set key (it keyed on
`(variant, seed)` only, so a second model in the same output directory was
skipped as already done); the fix is in the repository now. A first run (v1)
hit that bug and kept Qwen2.5-7B only; its Qwen records match these.
