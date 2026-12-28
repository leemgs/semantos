# Review Response and Measurement Work Record

Subject: the a8cr, zBDs, and AI Reviewer comments on AAAI-27 submission 4088, provided by the user.
Base revision: Git `25ec0ca`. This document is a **local revision record** and is not a response submitted to OpenReview.
The decision provided is Reject / final decision. No possibility of appeal or resubmission is claimed.

## What was actually done in this pass

- Code and data that filled in paper numbers and added noise were isolated in `code/legacy/`.
  Past PDFs/ZIPs/slides/format-check reports were preserved in `archive/rejected-2026-09-25/`.
  The original records were not rewritten to look like new measurements.
- On the current host, SQLite commits, file fsync, and compression/verification were run directly.
  Raw timings were recorded for 10 repetitions × 100 measured operations each, **3,000 in total**.
  Warm-up was 10 operations per repetition and excluded from statistics. The measurement script, raw CSV,
  environment, raw-file SHA-256, and per-repetition statistics are all in `code/evaluation/`.
- The new measurement table was added to the paper. These are **local unchanged baseline** timings.
  They are not claimed as SemantOS improvement rates or as a reproduction of the original six-workload, three-server setup.
- Fixed the theory, model names, actual kernel interface, API/bundle handling, score meaning,
  data provenance, and experimental scope. The actual function of the current runtime is dry-run.

## Handling by review item

| Comment | What was reflected and where | Status / remaining evidence |
|---|---|---|
| a8cr: Llama-3.1-13B does not exist | Removed the wrong default from `reasoner/app.py`, marked `train/` as proposed settings, corrected the model provenance in the paper | Fixed. The model actually used was not retroactively replaced with another model; no new model experiments were run |
| a8cr/AI: sched_wake_affinity | Removed from active candidates and seeds, distinguished Linux WAKE_AFFINE feature from the sysctl | Fixed. Did not substitute another parameter to keep the earlier effect |
| a8cr: inappropriate citations such as Moser | Removed those citations and unverified comparison tables; rebuilt references from the 6 primary sources needed for current claims | Fixed; original references preserved in Git/past ZIP |
| a8cr: reproduction adding Gaussian noise to table numbers | Isolated code/outputs, old reproduce command stops with an error, measurement path separated | Fixed. The earlier 34/34 PASS is withdrawn as performance evidence |
| a8cr: insufficient method explanation | Added score formula, bundle policy, stages, implementation/design boundary, and example trace | Revised to match the current implementation |
| zBDs: LLM vs traditional optimization with the same information | Specified optimization comparison with the same KB/retrieval material/policy/budget and a no-LLM experiment | Protocol written; no comparison results yet |
| zBDs: possibility that offline search explains all the performance | Cost separation, cold/shared-KB comparison, raw-sweep-based interaction calculation implemented in `evaluation/induce_graph.py` | Code/method written; per-process timer/affinity sweep added; the original VM knob/graph experiments need a separate environment |
| zBDs: insufficient experimental setup | Recorded actual local CPU/kernel/version, workload command, warm-up, repetition count, deadline, clock, and hashes | Local measurements done. Not claimed to have measured the earlier S1/S2/S3 setups |
| zBDs: anomaly definition and circular logic | Defined as error or exceeding the pre-set deadline / all requests; separated unsafe label from veto/rollback | Manuscript, measurement analysis, and counters revised |
| zBDs: unsafe/accepted/rejected counts | Confusion matrix, denominators, unobserved labels, and separate rollback counts implemented in `safety_counts.py` | Code verified; no actual control experiment logs |
| zBDs: real-world vs synthetic contradiction | Removed earlier performance/human-study result claims; described the new measurement scope and simulation scope consistently | Fixed |
| AI: swapped conditional probabilities in the theorem | Corrected to a cost **identity**, q=P(accept\|unsafe), r=P(veto\|safe), distinguished from selection risk | Proof, code, and denominator tests revised |
| AI: error in drift recovery inequality | Deleted the false recovery theorem, replaced with a rank proposition under fixed scores and unsafe-class exchangeability | Exact rank-enumeration test passes; no drift recovery claimed |
| AI: missing related conformal work | Cited CRC / Non-Exchangeable CRC and described the differences | Fixed |
| AI: insufficient baseline/comparison/Pareto evidence | Withdrew earlier SOTA numbers/frontier figure, explicit baseline · common budget · multiple operating-point protocol | Manuscript revised; comparison evidence incomplete |
| AI: KB/retrieval/calibration test leakage | All-stage separation rules, group/hash/source-lineage validation in `validate_split.py` | Code/tests done; actual new data split needed |
| AI: mismatch between per-knob API and joint tuning | Unified `proposed` field, same-bundle validation/rejection/staging/cancellation, console also passes the whole bundle | API/console regression checks done; actual kernel transaction not claimed as implemented |
| AI: complete decision trace | Example linking formula, source, policy, threshold, and bundle decision; JSONL gate record | Example is explicitly an example; not an actual LLM trace result |
| AI: provenance faithfulness | ContextCite related work and definition of cited/uncited context removal experiment | Protocol done; needs execution after model access |
| AI: fast/slow path, objectives, calibration, KB update | Deleted unimplemented 94%/6% · async · 10 ms numbers, separated current synchronous path from future requirements | Fixed |
| AI: causal couplings / unconditional safety | Scaled down to empirical interaction / assumption-dependent risk | Fixed |
| AI: OS-R1 classification contradiction | Removed the category comparison table itself, which lacked sufficient basis | Fixed |
| AI: tau direction / anomaly-rate contradiction | Smaller tau = accept fewer, min(rank,cost,cap); isolated code that created anomaly rate in precision | Code/tests done; no new tau measurement comparison |
| AI: heterogeneous latency ms aggregation | New table separated by workload, later comparisons normalized to baseline | Fixed |
| AI: delay status mismatch | Removed unimplemented delay and fake immutable logging claims | Fixed |

## Measurement results obtained directly

Environment: i5-3570, 4 logical CPUs, Linux 6.17.0-23-generic, RAM 32,739,220 KiB.
Each metric is the mean over 10 runs; CI is the half-width of the between-repetition Student-t 95% interval.

| Workload | median ms | P95 ms | Over 50 ms or error |
|---|---:|---:|---:|
| File fsync | 1.9030 ± 0.0115 | 2.0353 ± 0.0432 | 0 / 1,000 |
| SQLite commit | 1.8703 ± 0.0186 | 2.1871 ± 0.2728 | 0 / 1,000 |
| zlib compress+verify | 1.4743 ± 0.0084 | 2.0375 ± 0.3555 | 0 / 1,000 |

Data: [summary](code/evaluation/results/local-2026-09-26/summary.md),
[raw CSV](code/evaluation/results/local-2026-09-26/operations.csv),
[environment and measurement settings](code/evaluation/results/local-2026-09-26/manifest.json).
Because this is a single shared host with a short serial load, no claim is made of complete independence between runs,
queueing load, production generalization, zero risk, or kernel-tuning performance.

## Specific reasons follow-up comparison experiments were blocked in this session

- All three VM sysctls have `os_write_access=false`; the session filesystem policy also
  does not allow writes outside the working directory and `/tmp`. This restriction was not bypassed.
- The Docker CLI exists, but connecting to `/var/run/docker.sock` is permission denied.
- External pip downloads fail due to DNS/network restrictions. FastAPI 0.115.0 / Pydantic 2.8.2, needed for code
  verification, were installed from the local cache into an isolated venv to continue verification.
- This conversation and repository contain no document for the measurement procedure described earlier, and no separate
  experiment-server access target. The workload script was a fixed-number printer; the current entry point was changed to a real
  local measurement tool. There is also no actual kernel actuator or the original six workload adapters.

**The user does not need to run the measurements instead.** What is needed for the next step is
the location of the existing measurement procedure and an isolated experiment host/permissions/model access that I can run on.
Even with access, the actual actuator, workload adapters, and comparison controller, which are not yet implemented,
must first be built and verified; so running numbers alone does not automatically restore the original claims
in full. This follow-up implementation, measurement, and analysis work is also work for the agent.

The user only needs to confirm where the actual model/external experimental data exists, if it does, and,
if the human study is to be kept, the actual participation/consent/IRB records. The current revision has removed
the human-study claim, so proceeding with a new IRB process is not what is required to see the revision.

## Primary sources checked

- [Meta: Llama 3.1 release](https://ai.meta.com/blog/meta-llama-3-1/)
- [Linux v6.4 scheduler features](https://raw.githubusercontent.com/torvalds/linux/v6.4/kernel/sched/features.h)
- [Linux VM sysctl documentation](https://kernel.org/doc/html/v6.7/admin-guide/sysctl/vm.html)
- [Conformal Risk Control](https://arxiv.org/abs/2208.02814)
- [Non-Exchangeable Conformal Risk Control](https://arxiv.org/abs/2310.01262)
- [ContextCite](https://proceedings.neurips.cc/paper_files/paper/2024/hash/adbea136219b64db96a9941e4249a857-Abstract-Conference.html)

## Final verification

- Regression tests **21/21 pass**: exact enumeration of the rank guarantee, small samples/ties/NaN,
  cost cap direction, drift detector sum, whole-bundle rejection/cancellation, atomic rejection of an invalid
  calibration request, prevention of recommendation regeneration on an empty request, prevention of confidence inflation for failed samples,
  whole-bundle delivery in the console, and data leakage/interaction/unobserved-label handling.
- Tested on FastAPI 0.115.0, Pydantic 2.8.2, httpx 0.28.1, AnyIO 4.11.0.
  Because worker-thread selector wakeup is delayed in the sandbox, the HTTP tests put short event-loop timers and timeouts on the real
  ASGI path. These are not tests passed by mocking the endpoint, and differ from socket-based multi-service deployment validation.
- Paper regular PDF and reference-link PDF built successfully. Currently 5 pages, with 0
  link annotations in the regular PDF. Checked the new measurement table values and the theory/table placement. This check does not guarantee
  full conference compliance or current submission readiness.
- Active Python syntax check and `git diff --check` pass.
- Actual host sysctl changes, Docker integration, LLM inference, and comparative performance experiments were not run.

## Remote main integration

Preserved the raw run-level CSV validator, schema, and tests from remote `4f85c63`.
`make reproduce RAW_RUNS=...` runs this validator and does not run the old
number generator. The earlier note about the reproduce command stopping applies to the old synthetic path.
After integration there are 21 existing tests plus 2 remote validator tests, 23 in total.

## Additional run: actual per-process kernel configuration comparison

As requested by the user, implemented and completed an independent measurement tool that runs without host-wide sysctl
permissions. For each new child process, applied the four combinations of timer slack 50us/1ms and
CPU affinity all CPUs/CPU 0 and verified the kernel readback.
With 2ms/5ms periods, 5 training blocks + 10 later evaluation blocks, and 80 events each,
recorded **120 processes and 9,600 raw events**. The configuration choice was frozen to a
file before evaluation. This does not mean the existing dry-run runtime was turned into a real actuator.

For both periods, the training choice was the default control setting (50us, all CPUs). Evaluation P95 was
89.5±9.2us and 94.2±6.9us respectively. Therefore the selection policy's improvement over the default is
0, and this was not dressed up as a performance gain. All results for the four configurations, per-block paired
differences, 200us deadline-exceedance denominator, raw timestamps, configuration readback, and hashes are stored and
reflected in the paper tables and body. This is not an independent host/workload evaluation or an LLM effect.

- [Measurement code](code/evaluation/measure_kernel_local.py)
- [Analysis code](code/evaluation/analyze_kernel_local.py)
- [Measured results](code/evaluation/results/kernel-local-2026-09-26/summary.md)

Confirmed that a model manifest exists in local Ollama, but the CLI connection to 127.0.0.1:11434
is blocked with `socket: operation not permitted`.
Therefore model inference is not reported as run. GitHub writes were already
rejected with `MCP tool call requires approval, but approval policy is never`, and
the workspace .git is read-only as well. This restriction is not a reason to push measurements onto the user;
the possible experiments, analysis, PDF generation, and merge patch preparation were completed directly.

Final additional verification: 24 regression tests pass (23 existing + 1 new measurement hash validation/tamper rejection test).

## Author-provided measurement report added and corrected

The user corrected that the "reference result" label was a typo and that these are actual measurement results. Accordingly, they were included in `paper/110-reported-results.tex` as user-reported measurement results, and provenance and limitations were stated in Evaluation and Conclusion as well. They are not classified as synthetic data. However, they are separate from the measurements run directly in this environment, and raw logs, run CSV, hashes, and experiment commit were not provided.

Reflected the performance/method/workload/safety tables and execution traces. Workload means are Default 23.375ms and Full 20.625ms, which differ from the aggregate 20.0/17.2ms. The ratio improvement of the means is 11.8%, and the mean of per-workload improvements is 11.5%. With no aggregation weights, the cause is not asserted and both tables are preserved. The 8.4% over Rules+Graph is a difference between policies and alone does not demonstrate a causal contribution of the LLM. The differences over BO/RL are 4.4%/3.3%. The safety denominator, the 20-run raw records, and the definition of ± were not fabricated.
