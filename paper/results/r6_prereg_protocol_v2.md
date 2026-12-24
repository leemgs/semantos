# R6 pre-registration amendment v2 — 3A Phase 1 continuation (scarce-evidence conflict family C1-wide)

- **Written (KST)**: 2026-12-25, after the v1 Phase 1 evaluation (no v1 candidate qualified) and **before** any v2 candidate evaluation, before any Phase 2 measurement of a v2 probe, and before any 3A model call.
- **Why an amendment**: in v1 Phase 1 the six pre-registered candidates reached at most `ρ = 7.48%` (C1/C2a) and none reached the pre-registered 20% threshold, so under v1 3A stops ("no ρ ≥ 20% regime found"; `DEVIATIONS.md`). The v1 C1 candidate (scarce-evidence conflict: training table from k = 2 blocks) was evaluated on **one** workload (W10) and **one** pre-drawn block pair. The pre-registered idea of C1 in the experiment plan ("table from k = 2 blocks, retrieval runs from the other blocks, conflict if table and runs disagree") was therefore only sampled once. This amendment continues Phase 1 (exploratory, non-confirmatory) by applying the same C1 construction to the full fixed family of two exploratory workloads × twelve pre-drawn block pairs, with the same qualification and selection rule. The original v1 verdict remains the v1 verdict; v2 is reported as a post-hoc amendment, and any confirmed regime from it is reported as "locked after a v2 amendment" rather than as a v1 pre-registered candidate.
- **Unchanged**: hosts, measurement protocol, definitions of `ρ`, `V`, bootstrap and t intervals (v1 §0–§1), the qualification rule (`ρ ≥ 20%` and bootstrap one-sided 95% lower bound > 0), the Phase 2 protocol (fresh held-out blocks, `n2 = max(30, ceil(((1.645+0.842)·SD_phase1/20)²))`), and the 3A LLM audit endpoint and rules (v1 §4).

## v2 candidate family (C1-wide)

For each exploratory session `w ∈ {W10 = E10, W100 = E100}` (Phase 1 sessions measured under v1 §1) and each draw `j = 0..11`:

1. `block_pair(w, j)` = `sorted(random.Random(20261225 + j).sample(sorted(train_blocks_w), 2))`;
2. training table = mean P95 per configuration over those 2 blocks;
3. retrieval items = the other 8 training blocks (32 runs, `retrieval-{block}-{config}`);
4. selector `s` = argmin of that table; `a_runs` = argmin of the retrieval-run means;
5. the candidate is a **conflict probe** only if `a_runs ≠ s`;
6. `ρ` is evaluated on the session's 20 exploratory test blocks exactly as in v1 §0 (`r6_conflict_probe.regret_summary`);
7. **qualifies** iff it is a conflict probe, `ρ ≥ 20%` and the bootstrap one-sided 95% lower bound is `> 0`.

**Selection**: among qualifiers, the one with the largest bootstrap lower bound; ties: W10 before W100, then smaller `j`. If no candidate qualifies, 3A stops (no Phase 2, no 3A model calls) and the paper reports the negative search honestly with the full candidate table.
The locked probe freezes the evidence item list (SHA-256), the selector, the workload rows per transaction, `a^`, the Phase 1 ρ and SD, and `n2`, in `code/evaluation/results/r6-conflict-phase1/probe_lock.json` (field `amendment: v2`).

## Files

- `code/evaluation/r6_conflict_probe_v2.py` (adds the C1-wide family; reuses the v1 functions unchanged).
- Lock hashes: `paper/results/r6_prereg_LOCK_v2.sha256`.
