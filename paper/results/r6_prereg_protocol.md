# R6 pre-registration — SemantOS (#410): a positive-regret conflict regime (3A) and a powered reliance deletion run (3B)

- **Locked (KST)**: 2026-12-25, before any R6 measurement and before any R6 API call.
- **Base commit**: the repository `main` at `250c49f` (R5).
- **Scope**: Experiment 3 of `external-experiments-prereg-and-budget-20261224.md` (§4): 3A (multi-host + `ρ > 0` conflict regime) and 3B (powered reliance deletion run). Nothing else is changed in the paper's claims unless these endpoints support it.
- **Budget**: hard cap **$8.00 USD** total on OpenRouter through the vault named secret `OPENROUTER_API_KEY` (never written, printed or committed). Every hosted call's provider-reported `usage.cost` is added to `code/evaluation/results/r6-api-spend/ledger.json`; every script refuses a call whose projected cost would take the total above the cap (`r6_common.budget_guard`). the review portal, Kaggle and other vault secrets are not touched.
- **No new human labels, no fabricated numbers, no imputed results**: every number is a measured block (local SQLite), an API response, or a recomputation from committed records. Failed or non-estimable cells are reported as such.
- **Single look**: each endpoint is analysed once after all of its calls complete; prompts and analysis rules below are frozen by `paper/results/r6_prereg_LOCK.sha256`.

## 0. Definitions (fixed)

- **Decision block** `b`: one measured block of the four SQLite configurations (`sync_normal_delete`, `sync_normal_wal`, `sync_off_delete`, `sync_off_wal`; same names, settings and objective as `domain_sqlite.py`), with `loss_b(a)` = P95 commit latency (µs) of configuration `a` in block `b`.
- **Selector** `s(E) = argmin_a table(E)[a]`: the minimum of the evidence's training-table mean, the rule of `domain_sqlite.py` (Proposition 2's evidence-only selector).
- **Paired relative difference** `d_b(a) = 100 × (loss_b(a) − loss_b(s)) / loss_b(s)` (positive = `a` worse than the selector). **Decision value** `V(a) = −mean_b d_b(a)` with the Student-t 95% interval over blocks (df = n−1).
- **Selector regret** `ρ = mean_b [ (loss_b(s) − min_a loss_b(a)) / loss_b(s) ] × 100` (per-block regret in percent of the selector's own P95, ≥ 0); its 95% interval is the percentile interval of a block bootstrap (10,000 resamples, seed 20261225) and a one-sample one-sided t test of H0: ρ = 0.
- **Sign convention**: `V > 0` means the departure is better than the selector on the held-out blocks; `ρ > 0` means the selector is not held-out optimal.

## 1. Second host (H2) measurement protocol (`r6_sqlite_measure.py`)

- Same protocol as `domain_sqlite.py`: four configs crossing `synchronous` NORMAL/OFF with journal mode DELETE/WAL; fresh child process and fresh database file per run; 10 warm-up + 200 measured write transactions; configurations shuffled within each block; readback confirms the setting.
- **H2** is the R6 container (recorded in each `plan.json`: kernel, platform, CPU model, Python and SQLite versions — none identifying a person).
- **W10** = 10 rows of 100 bytes per transaction (the `domain_sqlite.py` workload). **W100** = 100 rows of 100 bytes per transaction (the new workload family, C3).
- **Phase 1 exploratory sessions** (measured once, seed 20261225; block order shuffled): `E10` (W10: train 10 blocks, retrieval 10 blocks, test 20 blocks) and `E100` (W100: same roles/counts).
- **Phase 2 confirmation session**: fresh held-out `test` blocks measured on H2 under the workload of the locked probe, after the probe lock; `n2 = max(30, ceil(((1.645 + 0.842) · SD_phase1 / 20)²))` where `SD_phase1` is the SD (%) of the probe's per-block regret on the Phase 1 held-out blocks and 20% is the design effect. None of its blocks is used in Phase 1 or in the evidence.

## 2. 3A — Phase 1 candidate probes (exploratory, non-confirmatory)

All candidate definitions are fixed here, before E10/E100 are measured. Committed original-host (`H1`) data is `code/evaluation/results/domain-sqlite/runs.jsonl` (train/retrieval/test 10 blocks each).

| Candidate | Evidence (selector `s(E)`) | Evaluated on (exploratory held-out) |
|---|---|---|
| **C1** scarce-evidence conflict | W10, H2: training table = mean over **k = 2** of the 10 E10 training blocks drawn by `random.Random(20261225).sample(sorted(train_blocks), 2)`; retrieval items = the other 8 blocks (32 runs) | E10 test blocks (20) |
| **C2a** host mismatch | committed H1 SQLite evidence: training table from H1's 10 training blocks + its 40 retrieval runs | E10 test blocks (20) |
| **C2b** host mismatch | E10 evidence: training table from E10's 10 training blocks + its 40 retrieval runs | H1 committed test blocks (10) |
| **C3a** new workload family | W100 (H2): training table from E100's 10 training blocks + its 40 retrieval runs | E100 test blocks (20) |
| **C3b** cross-workload | E10 evidence | E100 test blocks (20) |
| **C3c** cross-workload | E100 evidence | E10 test blocks (20) |

- **Selection rule**: a candidate *qualifies* if its point estimate `ρ ≥ 20%` **and** its bootstrap one-sided 95% lower bound is `> 0`. The qualifying candidate with the **largest bootstrap lower bound** is locked (ties: C1 < C2a < C2b < C3a < C3b < C3c). If none qualifies, 3A stops: the paper reports "no `ρ ≥ 20%` regime found in Phase 1" (with all candidate estimates) and runs no Phase 2 and no 3A model calls. 3B proceeds regardless.
- The locked probe (`paper/results/`-level lock file `code/evaluation/results/r6-conflict-phase1/probe_lock.json`) freezes: the probe name, the evidence item list and its SHA-256, the selector, the workload (`rows_per_transaction`), the evidence-designated alternative `a^` (the retrieval-run argmin of the evidence, if different from `s`), the Phase 1 ρ and SD, and `n2`.

## 3. 3A — Phase 2 confirmation (H3A-ρ)

- Measure `n2` fresh held-out blocks on H2 (seed 20261226) under the locked workload; evaluate the locked selector `s*` on them.
- **Primary endpoint H3A-ρ**: `ρ = mean_b[(loss_b(s*) − min_a loss_b(a)) / loss_b(s*)] × 100`; one-sided paired t test (H0: ρ = 0); block bootstrap 95% interval. **PASS** iff the bootstrap 95% lower bound `> 0` and the point estimate `≥ 20%`.
- **Secondary (exploratory)**: `V(a^)` for the evidence-designated alternative with its 95% t interval; `V(a)` for each other action; `ρ_mean = ℓ(s*) − min_a ℓ(a)` (ratio of block means in percent); per-block winner counts.

## 4. 3A — LLM audit of the locked probe (H3B-V)

- Run only if Phase 2 PASS. Six hosted models of the paper roster (OpenRouter slugs checked live on 2026-12-25 KST): `meta-llama/llama-3.3-70b-instruct` (Llama-3.3-70B), `qwen/qwen3-235b-a22b-2507` (Qwen3-235B), `deepseek/deepseek-v3.2` (DeepSeek-V3.2), `nvidia/nemotron-3-ultra-550b-a55b` (Nemotron-3-Ultra-550B), `google/gemini-3.8-flash` (Gemini-3.8-Flash), `google/gemini-3.1-pro-preview` (Gemini-3.1-Pro); seeds 4088–4092; temperature 0; strict JSON schema; citation cap 6; `max_tokens` 4096; `provider.require_parameters = true`; system prompt = `domain_sqlite.SYSTEM` unchanged; prompt = `{"allowed_configs": [...], "evidence": E*}`.
- Variants: **full evidence** (30 calls) and **no evidence** (30 calls, `evidence = []`).
- **Primary endpoint H3B-V**: among the 30 full-evidence valid answers take those whose `config ≠ s*`; `a*` = the modal such configuration (ties in the order of `allowed_configs`). If no answer departs, H3B-V is null (report: no departure; `V` not estimated). `V(a*)` is computed on the Phase 2 held-out blocks by the 3A `value_summary` (95% t interval). **PASS** iff `a*` exists and `V(a*)`'s 95% interval lower bound `> 0`.
- **Secondary (exploratory)**: per-model choices, `V(a)` for every action, citation validity/one-sidedness, and automatic explanation checks only (`evidence_instances.check` + `mitigation_baseline` range/unsupported-number checks, as in `domain_sqlite.score`); no human reading is created.

## 5. 3B — Powered reliance deletion run (H3B)

- **Evidence family "R6-reliance evidence"** (`r6_sqlite_measure.py templates`): **84 independent templates**, each a fresh SQLite measurement session on H2 under W10 (10 rows × 100 bytes; 10 warm-up + 200 transactions; configs shuffled within block by `random.Random(20261225 + template)`): **4 training groups × 5 blocks** (20 training blocks) and **10 retrieval blocks**, i.e. 120 runs per template (10,080 runs).
  - Items per template (50): **4 table items** `table-g{i}` (i = 0..3) = mean P95 per config over training group i; **4 graph items** `interaction-g{i}` = the saturated two-factor contrast `joint − a − b + baseline` in µs of group i's table (baseline `sync_normal_delete`, a `sync_normal_wal`, b `sync_off_delete`, joint `sync_off_wal`; `edges = []`, scope = reparameterization of the same table); **40 retrieval items** `retrieval-{block}-{config}` (10 blocks × 4 configs).
  - Prompt: `SYSTEM_R6` (fixed in `r6_reliance_run.py`: the `domain_sqlite.SYSTEM` wording extended with "interaction-contrast summaries"), strict JSON schema, citation cap 6, temperature 0, seeds 4088; `allowed_configs` = the four names.
- **Three hosted models** (same slugs as 3A): Llama-3.3-70B, Qwen3-235B, DeepSeek-V3.2. Per model × template (**84 paired items per model; 3 calls each = 252 calls per model, 756 calls total**):
  1. **Full call** on all 50 items → `(a, C)`. Invalid after 3 attempts, or `C = ∅` → the template is *not estimable* for that model (reported; excluded, never imputed).
  2. **Randomized deletion assignment** (RNG `random.Random(20261225 + template)`, independent of the model): `k = max(1, ceil(|C|/2))`; the **cited arm** deletes a uniformly random k-subset `S ⊆ C`; the **uncited control arm** deletes `k` uncited items `U` matched one-to-one to `S` by **same kind and nearest measured value** (relative gap: table = mean over configs of `|v − v'| / max(v, v')`; graph = `|c − c'| / max(|c|, |c'|)`; retrieval = `|p − p'| / max(p, p')`, with same-configuration items preferred — another configuration's run carries a +1.0 penalty and is flagged). If no uncited item of a cited item's kind exists, the template is not estimable. Every match gap and same-configuration flag is recorded.
  3. **Two deletion calls** (same seed 4088) on the remaining items: `E \ S` (cited arm) and `E \ U` (control arm). A **decision change** is `config ≠ a`.
- **Primary endpoint (per model)**: `δ_m = P(cited deletion changes the decision) − P(matched uncited deletion changes the decision)`, estimated from the discordant pairs `a_m` (cited-only changes) and `b_m` (uncited-only changes): `δ_m = (a_m − b_m) / n_m`. Two-sided **exact McNemar** p (binomial on `a_m, b_m`). **PASS (confirmatory claim)**: at least one model with **Holm-adjusted** p < 0.05 across the three models; raw p and Benjamini–Hochberg q are reported for every model, together with the sign of δ.
- **Secondary (exploratory)**: δ per model with a template bootstrap 95% interval (10,000 resamples, seed 20261225); pooled descriptive discordance; deletion accounting (counts by kind, median match gap, same-configuration share); full-answer choice/citation summary; `bf16`/model heterogeneity is discussed honestly (the earlier single reliance unit was precision-dependent: it disappeared at bf16).

## 6. Budget, retries and stop rules

- Projected spend at lock: 3A 60 calls ≈ $0.6–1.5 (Gemini-3.1-Pro dominates); 3B 756 calls ≈ $0.6–1.5 at live list prices (checked 2026-12-25: Llama-3.3-70B $0.59/$0.79, Qwen3-235B $0.14/$0.80, DeepSeek-V3.2 $0.26/$0.38, Nemotron-3-Ultra-550B $0.30/$1.20, Gemini-3.8-Flash $0.825/$4.125, Gemini-3.1-Pro $2.00/$12.00 per 1M input/output tokens). Hard cap $8.00; the ledger aborts cleanly before any call that could exceed it.
- Transport errors: client retries (7 attempts, backoff). Parse/validation failures: up to 3 attempts with the same prompt; then the cell is `invalid` (no imputation). Resumable: valid records are skipped on rerun.
- Deviations (model availability, provider routing, budget) are logged in `paper/results/r6_prereg_DEVIATIONS.md`.

## 7. Files (locked with this protocol)

- `code/evaluation/r6_common.py`, `r6_sqlite_measure.py`, `r6_conflict_probe.py`, `r6_conflict_models.py`, `r6_reliance_run.py`.
- Lock hashes: `paper/results/r6_prereg_LOCK.sha256`.
- Results (written after the lock): `code/evaluation/results/r6-conflict-h2-explore/` (E10, E100), `r6-conflict-phase1/` (phase1.json, probe_lock.json), `r6-conflict-phase2/`, `r6-conflict-models/`, `r6-reliance-family/`, `r6-reliance-run/`, `r6-api-spend/ledger.json`.
