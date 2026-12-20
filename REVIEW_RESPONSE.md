# Review Response Status — 2026-09-27 (latest)

The AAAI-27 Phase 1 decision (Reject) and three OpenReview reviews (a8cr: 2 Strong reject, zBDs: 3 Clear
reject, AI Reviewer) were extracted again from the original PDFs and checked item by item against the paper and code on current `main`.
The table below is the latest status; the 2026-09-26 record below it is kept as history.

**Newly found and fixed in this pass:** the KB service's trace search used **random vectors** seeded
with Python `hash()` as embeddings, so it was not a similarity search, and after a process change the stored vectors did not even match the query
vectors (the kind of "fake implementation" a8cr pointed out). Replaced it with the deterministic
token feature-hashing embedding in `kb-service/embedding.py`; existing indexes are re-embedded when the version differs, and three
tests were added. The paper now says "lexically matched trace text" to match the actual implementation.

| Review | Comment | Current status (evidence) |
|---|---|---|
| a8cr | LLaMA-3.1-13B | Resolved. Not in the paper or active code. Models actually used: four GGUF files whose SHA-256 matches the public files, and six API models with recorded reported model IDs |
| a8cr | sched_wake_affinity | Resolved. Exists only in rejection tests (`tests/test_safety.py`) |
| a8cr | Irrelevant Moser citation | Resolved. Titles, authors, and sources of all references checked (including 8 new LLM references) |
| a8cr | Table numbers + Gaussian noise code | Resolved. Isolated in `code/legacy/` with a warning; not used in build/evaluation paths. All reported numbers are produced by scripts from raw logs |
| a8cr | Superficial explanation | Mostly resolved. Scoring formula, bundle contract, decision-path figure, example trace. KB search implementation corrected to real similarity search (this pass) |
| zBDs | LLM value vs traditional optimizer with the same input | **Empirically tested (negative result).** Non-LLM selectors compared with 10 LLMs on the same evidence: no model improved, Llama-8B got worse. **Matched-budget BO/RL comparison also run (2026-09-27):** random, ε-greedy, UCB1, and GP-EI all converge to the control across B=4–40 evaluations (98–99% at B=40), and lose at small budgets. Offline replay of recorded training runs |
| zBDs | Possibility the graph explains everything | Resolved. Graph induction produced no edges, and the no-graph ablation leaves every model's choice unchanged |
| zBDs | Insufficient experimental setup | Resolved. Host, kernel, pre-registered plan, seed, period split, hashes, model digest/ID, and decoding settings recorded |
| zBDs | Anomaly definition / circular logic | Resolved. Pre-set deadline-based definition; independent labels separated from veto/rollback |
| zBDs | Unsafe/accepted/rejected counts | Resolved. All denominators and TP/FP/FN/TN disclosed (5/25, 4/24 unsafe accepted) |
| zBDs | Real-world vs synthetic contradiction | Resolved. Measurement/replay/dry-run distinguished; no real-world or production claims |
| AI | Theorem 1 conditional probability | Resolved. Replaced with the exact cost identity (q=P(accept\|unsafe), r=P(veto\|safe)) |
| AI | Proposition 1 false inequality | Resolved. Replaced with the correct rank gate (j/(n+1)≤α), drift recovery claim withdrawn |
| AI | Missing CRC/NCRC | Resolved. Cited and differences described |
| AI | baseline/SOTA/Pareto | Withdrawn. Only explicit control and paired comparisons presented; no superiority/frontier claim |
| AI | KB-test leakage | Resolved (scoped). Period-level role separation and lineage validation. Single host, single workload family |
| AI | Multiple knobs vs single API | Resolved (dry-run). Bundle-level validation, veto, and staging. Real VM transaction not implemented |
| AI | Complete decision trace | Resolved. Chosen artifact, score, observation ID, apply/restore records, and model prompt/response all stored |
| AI | Explanation faithfulness (ContextCite-style deletion) | **Empirically tested.** Pre-planned cited/uncited deletion run on 10 models. Only Phi-4 reacted to citations specifically (but chose against the remaining evidence); most were inconclusive or unchanged. Manual audit of numeric claims: 16/28 local, 25/69 API errors or overstatements |
| AI | fast/slow path integration | Withdrawn + figure. 94%/6% numbers withdrawn; actual synchronous path figure |
| AI | causal/unconditional safety | Resolved. Stated as empirical interaction and conditional risk control |
| AI | checkpoint provenance | Resolved. Local weight hashes; API records reported model and routing provider (reproducibility limits stated) |
| AI | OS-R1 classification, τ direction, heterogeneous ms aggregation, delay status | Resolved. Comparison table deleted and TuneAgent described accurately; α sweep and confusion matrix; workload/period separated; no delay claim |

**Remaining limitations (stated in the paper):** a single host, a single periodic workload, a small task with four configurations
(the control is optimal on the test split, so no selector can show improvement), BO/RL are offline replays of recorded runs rather than new live runs, API models are not bit-reproducible, and there is no actual VM-sysctl deployment or traffic isolation.
The OpenReview PDF and abstract are not updated by repository edits; resubmission must use a new manuscript.

Verification: 39 tests pass, paper body within 7 pages (references start on page 8), 0 links in the submission PDF,
no undefined/overfull warnings.

---

# Review Response and Additional Experiments — 2026-09-26

This document describes the workspace revision after d471d40. Earlier work records are preserved in
`archive/REVIEW_RESPONSE_before_followup_2026-09-26.md`.
No OpenReview response was submitted and no external PDF was replaced.

**Verdict:** Code and document corrections and the additional experiments runnable in this environment were completed.
Actual model inference for the model comparison and explanation faithfulness, multi-host and multi-workload generalization, and
raw verification of the author-provided hardware aggregates were not completed. They are not marked as complete.

## Additional work in this pass

- `controlled_kernel.py`: pre-registered plan, period-based role separation, 200 grid measurement
  processes (8,000 events), training score/selection, and gate fixed in advance.
- Compared a graph/table-based non-LLM selector, the default configuration, and seeded random on the same held-out
  observations. This is an offline replay, not an independent live LLM run.
- Bootstrapped the two-factor interaction of the 40 training runs. No significant edge was found,
  and both informed selectors chose the control, so the gain is 0.
- From the gate replay, produced proposal/accept/veto and TP/FP/FN/TN, with different denominators for
  unsafe and accepted. At 5ms, 5 of 25 unsafe proposals were accepted; at 8ms, 4 of 24. These failures are reported as-is in the paper.
- A separate staged adapter applies timer slack/affinity to real child threads and, after
  readback, observes 8/16/32 events. Of 80 runs, 66 stopped early, 14 completed, and all 80 were restored
  to the two original settings. Recorded 1,696 observed events and exposure time.
  Not claimed as a traffic canary or REST VM actuator.
- `analyze_controlled.py`: checks input hashes, actual role/source linkage, freeze order,
  raw event arithmetic, apply/restore readback, and early-stop conditions, and generates tables.
- `model_audit.py`: added a tool that runs full/no-graph/no-retrieval/model-only and cited/uncited
  context deletion with a fixed seed. Records the full prompt, model manifest, raw response, citation errors, and latency.
- Recorded the manifest of the installed Llama 3.2 and attempted an actual endpoint call.
  It failed before inference with `PermissionError: Operation not permitted`, and there were
  0 valid responses. No external model credentials are configured either. The record is kept with failure status.
- The reasoner selects a complete actually proposed bundle instead of mixing knobs from different samples.
  Returns backend errors together with the full context/prompt/sample, and abstains rather than truncating and sending when the
  context exceeds the budget.
- The CSV analyzer validates digest columns/format, NaN, negatives, and quantile order.
  Optional raw-log directory validation checks actual byte hashes. It does not aggregate servers and kernels together,
  and does not attach an incorrect unweighted CI to a weighted anomaly.
- Revised Abstract/Evaluation/Discussion/Ethics/Conclusion to match the new results and actual scope.
  The 14% external aggregate is excluded from the evidence in the abstract/conclusion, while the appendix keeps the existing author-reported
  provenance and unresolved issues. Added a figure of the full REST path.

## Follow-up cleanup — 2026-09-26 (resubmission preparation)

- **Appendix removed:** removed `paper/110-reported-results.tex` (author-reported numbers without raw logs, internally inconsistent
  14.0% vs 11.8%) from the manuscript and deleted the related mentions in the body, abstract, and conclusion.
- **Paper tone cleanup:** removed all revision-history phrasing such as "earlier/withdrawn/this revision/prior 13B".
  Changed the title to match the result scope
  ("SemantOS: Toward Auditable, Knowledge-Grounded Kernel Tuning with Bundle-Level Risk Gating").
  Removed the "Research revision" wording from affiliations, and replaced `Section~\ref{}`, which looked empty in the AAAI style without section numbers,
  with section-name references.
- **Related work restored:** references 9 → 24 (all cited in the body). For each entry, the title, authors, venue, and year were
  verified against publisher/venue records. OS-R1 has been retitled TuneAgent (arXiv:2508.12551) and was confirmed
  to be **Kconfig (build-time) tuning**, which is stated accurately.
- **Repository cleanup:** deleted `semantos-main-integration.patch` and `semantos-review-revision.zip` from the root
  and added `.gitignore`. The packaging script no longer includes `REVIEW_RESPONSE.md`, and revision-history/review mentions in the
  README documents included as supplementary material were changed to neutral wording.
- Verification: 35 tests pass, PDF 8 pages (body within 7 pages), 0 links in the submission PDF, no undefined
  reference/citation or overfull warnings.

## Current status by review item

| Comment | Action | What actually remains |
|---|---|---|
| a8cr: Llama-3.1-13B | Name corrected, explicit model settings, this run's model manifest recorded | No digest for past Llama 3.1 experiments; this run's inference blocked |
| a8cr: sched_wake_affinity | Removed from active candidates/seeds, actual interface distinguished | None; past archived copies/rejection tests kept |
| a8cr: Moser irrelevant citation | Removed from current references | None |
| a8cr: Gaussian-noise reproduction | Isolated in legacy, new raw-data pipeline and measurements | Not regarded as verification of the original performance numbers |
| a8cr: insufficient method explanation | Added contract/formula/full-path figure/code/experimental procedure/limitations | No actual LLM-based end-to-end result |
| zBDs: LLM vs optimizer with same information | Ran same-information non-LLM selector replay, model ablation code | Actual equal-budget comparison of LLM and BO/RL incomplete |
| zBDs: possibility the graph explains everything | Measured training sweep, offline cost, graph-table equivalence | No significant edge and no additional LLM effect |
| zBDs: insufficient setup specification | This experiment's pre-registered plan/environment/samples/seed/clock/hashes/denominators recorded | External author-reported hardware/experiment commit/settings not provided |
| zBDs: anomaly definition/circularity | Deadline event, action label, veto, rollback distinguished | Numerator/denominator of external safety percentages not provided |
| zBDs: unsafe/accepted/rejected counts | Gate counts over 80 held-out bundles and separate 80-application counts | Rollback precision that takes the staging condition itself as an independent label is not computed |
| zBDs: measurement/synthetic contradiction | Distinguishes measurement/replay/dry-run/actual separate adapter, fixed remaining docstring | External execution build is not connected to the current code |
| AI: conditional probability error | Corrected into a cost identity, correct denominator implemented | Novelty of the cost identity not claimed |
| AI: false drift inequality | Withdrawn, rank statement under assumptions, held-out miss count disclosed | Actual drift-recovery effect/deadline not demonstrated |
| AI: missing CRC/NCRC | Related work cited/differences described | None |
| AI: baseline/SOTA/Pareto | Explicit control, paired normalization, earlier superiority/frontier withdrawn | Multi-operating-point SOTA/Pareto superiority not demonstrated |
| AI: KB/test leakage | New period-level split manifest and actual source/timestamp validation | Single family/host, so not independent generalization across families/hardware |
| AI: joint knobs/single API | Bundle-atomic dry-run check + coherent model bundle selection | Actual host VM transaction/traffic staging not implemented |
| AI: complete decision trace | Chosen artifact/score/observation ID and raw apply/restore, model prompt/sample recorded | No continuous trace from a successful LLM run to a real actuator |
| AI: explanation faithfulness | Fixed-seed cited/uncited deletion tool and validation tests | No empirical results because model calls were blocked |
| AI: full runtime path | New figure, links sync path/separate calibration/KB requirements | Unimplemented 94/6% and async numbers withdrawn |
| AI: causal/unconditional safety | Scaled back to empirical interaction/conditional gate | New measurements also not claimed as universal safety |
| AI: checkpoint provenance | Wrong name corrected, manifest and settings of actual attempts saved | Past Llama 3.1 run provenance not provided |
| AI: OS-R1 classification | Wrong category comparison table deleted | No new OS-R1 comparison result |
| AI: tau direction | Fixed candidates/strict gate, 3-alpha sweep and confusion matrix disclosed | Thresholds coincide due to ties, so not a trade-off curve on this data |
| AI: heterogeneous ms aggregation | workload/period/host separated, paired ratios and run-level CI | External 14% aggregate still not reproducible |
| AI: delay mismatch | Delay claim removed from current runtime/algorithm | External delay state in the appendix marked unverifiable |

## Results and verification

- **35 regression tests pass**: 30 in the general suite + 5 in the raw-run validator.
  Covers restoration on partial-application failure, rejection of tampered raw logs, source/freeze re-validation,
  context deletion/citation validation, backend failure preservation, and bundle combination consistency.
- Run in `/tmp/semantos-review-venv` with FastAPI and other dependencies installed.
- New experiment input hashes, measurement/support code hashes, re-aggregation, and paper table match confirmed.
- Both PDFs built successfully, 0 URL annotations in the regular PDF, no undefined
  reference/citation or overfull boxes in the final log. Rendered and checked the additional experiment pages.
- `git diff --check` passes. Removed two previously tracked Python cache files and added an ignore rule.
- Statistics can be recomputed from raw logs without re-running the experiment. Model fixtures used for tests
  are not included in the measured/model result files.

- [Measured summary](code/evaluation/results/controlled-2026-09-26/summary.md)
- [Pre-registered plan](code/evaluation/results/controlled-2026-09-26/plan.json)
- [Raw records](code/evaluation/results/controlled-2026-09-26/runs.jsonl)
- [Model run status](code/evaluation/results/model-audit-2026-09-26/status.json)
- [New paper section](paper/072-controlled-evaluation.tex)

Hash/re-aggregation validation guarantees the internal consistency of the stored data. It alone
does not prove independent authentication of past runs, absence of hidden inputs, or production generalization.
Student-t intervals on a single shared host do not correct for inter-block dependence and multiple comparisons.
The new measurements are not a reproduction of the earlier 6-workload/3-server experiments.

The current draft is 9 pages including references and the author-reported appendix. This does not imply
submission readiness or full compliance with formatting rules. OpenReview abstract/PDF/supplement are separate
external artifacts and are not automatically updated by this local work.

Actual model access and external raw data are needed to complete the remaining empirical items.
The related execution tools and failure records have been prepared, and the absence of access was not
replaced with a positive experimental result.
