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
