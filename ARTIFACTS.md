# Artifacts for "Cited but Not Correct"

This guide is for reviewers checking the paper and for researchers who want to
reuse the data or apply the audit protocol to their own evidence-grounded
advisor. All paths are relative to the repository root.

## 1. Reproduce every number in one command

```
pip install numpy scipy matplotlib        # Python 3.10+
python3 code/evaluation/reproduce_paper.py
```

The script copies `code/evaluation/results/` to a temporary directory, reruns
every analysis on the raw logs, and compares the regenerated LaTeX tables
byte for byte with the files the paper includes. It also recomputes the
numbers quoted in the text. Expected output: `265 of 265 checks passed`
(about 20 seconds on a laptop CPU; no GPU, no API key, no network).

The released data files are documented in [`DATA_CARD.md`](DATA_CARD.md) and
verified offline by `python3 scripts/audit_semantos_data.py --check` (SHA-256
manifest `data/MANIFEST_SHA256.csv`, audit `data/dataset_audit.json`, tests
`code/tests/test_data_audit.py`): 265 files, 35,715 rows, zero JSONL/JSON
parse errors, zero NaN/Infinity tokens, zero ragged CSV rows, and two
returned responses from self-identified non-author volunteers to the 86-item kit
(86/86 items each; returned
sheets committed byte-identically in `paper/annotation-nonauthor-kit/` with a
label-only prior join; R1 scored by `code/evaluation/score_nonauthor_kit_returns.py`
into `code/evaluation/results/nonauthor-kit-returns/summary.json` and the
paper's Table V.1; R1 vs R2 by `score_nonauthor_kit_multi.py` into
`results/nonauthor-kit-multi/summary.json` and Table V.2).

## 2. Where each claim in the paper comes from

| Paper item | Data | Script |
|---|---|---|
| Table 2 and Appendix C, Table 15: call accounting of the 250 main-audit calls (200 input-variant calls + 50 deletion calls; 249 schema-valid) | `code/evaluation/results/model-audit-*/records.json` | `call_accounting.py` → `paper/call-accounting.tex`; unit tests in `code/tests/test_call_accounting.py` |
| Table 2: LLM decisions under each input condition | `code/evaluation/results/model-audit-*/records.json` | `summarize_model_audit.py` |
| §5.1 selector and optimizer results; Appendix B tables | `results/controlled-2026-09-26/`, `results/optimizer-baselines-2026-09-27/` | `analyze_controlled.py`, `optimizer_baselines.py` |
| §5.2 citation counts (252/260, 209 in first half) | `model-audit-*/records.json` | `citation_analysis.py` → `model-audit-summary/citations.json` |
| §4 formal view, §5.1–5.3 answer-level promises, §6, Appendix M (Table 22): 45/50 optimal, 46/50 one-sided (41 also optimal), 32/77 full-context claims misstated, 10/10 models; exact binomial and block sign tests | `model-audit-*/records.json`, `model-audit-summary/claim-audit.json`, `results/controlled-2026-09-26/runs.jsonl` | `promise_audit.py` → `model-audit-summary/promise-audit.json`, `paper/promise-audit.tex` |
| Table 4: provenance audit of every human or programmatic reading | `paper/annotation-*`, `claim-audit.json`, `reliance-power/summary.json`, `blind-extension/summary.json`, `controlled-2026-09-26/analysis.json` | `claim_rate_cis.py`, `claim_reliance_power.py` (read-only audit; no new response) |
| Appendix W, Tables 56-57: multiplicity of the 39 quoted tests (Holm-Bonferroni, BH FDR; primary m=15) | committed result summaries only (`promise-audit.json`, `scale-family.json`, `gate-stress/summary.json`, `blind-extension/summary.json`, `verifier-gate-heldout/summary.json`, `reliance-power/summary.json`, `controlled-2026-09-26/analysis.json`) | `multiple_comparison_audit.py evaluate --out results/multiple-comparison --tex-main paper/multiple-comparison-main.tex --tex-all paper/multiple-comparison-all.tex`; unit tests in `code/tests/test_multiple_comparison_audit.py` |
| Appendix X, Tables 58-60: disagreement decomposition of the 97-claim blind panel and Task B dual reading (PABAK, AC1, positive/negative agreement, exact McNemar, root-cause classes, 36/97 majority sensitivity), and trivial number-only/keyword-only/lexical baselines against the frozen gate | `paper/second-annotator-labels.csv`, `third-annotator-labels.csv`, `fourth-annotator-labels.csv`, `annotation-round3/taskB-sqlite.csv`, `annotation-blind-extension/*`, `results/model-audit-summary/claim-audit.json`, `results/blind-extension/summary.json`, `results/gate-stress/summary.json`, saved records and evidence | `disagreement_audit.py evaluate --tex-panel paper/disagreement-panel.tex --tex-taskb paper/disagreement-taskb.tex`; `gate_baseline_audit.py evaluate --tex paper/gate-baselines.tex`; unit tests in `code/tests/test_disagreement_audit.py`, `code/tests/test_gate_baseline_audit.py` |
| Table 5 (Tables 41-42 details) and Appendix O.1: epsilon>0 regime map (Proposition 7; kernel full 45/50 optimal, selector error 3/20; SQLite conflict 21/27 leave, V 95% CI [-47.3,+6.1]; formats 10/30, 0/28, 0/30, 15/30; agreeing 405/410) | committed summaries and records under `code/evaluation/results/` | `epsilon_regime_map.py --out results/epsilon-regime`; unit tests in `code/tests/test_novelty_audits.py` |
| Table 7 and Appendix Y (Tables 65-66): structural paraphrase layer and two-tier router (432 benchmark 24/24 paraphrase, 11/216 -> 0 over-flags, nested LOO 216/216/0; router AUROC 0.972; human sets 57/60, 26/27, 32/38; structural alone 54/60, 26/27, 33/38; claims97 coverage 78.4%) | `results/gate-stress/` benchmark sources, `results/model-audit-*/records.json`, `results/blind-extension/`, `paper/annotation-blind-extension/` | `gate_paraphrase_audit.py --out results/gate-paraphrase` (layer: `paraphrase_gate.py`; frozen literal gate imported unchanged); tests in `code/tests/test_novelty_audits.py` |
| Table 43 and Appendix O: block-level counter-defaults and power of the held-out replay (kernel 3/20 and SQLite 3/10 blocks favour the alternative; MDE80 127%/37%; 20% effect needs 733 kernel or 30 SQLite blocks; 7%/33% power at the measured grid) | committed block logs under `results/controlled-2026-09-26/` and `results/domain-sqlite/` | `scope_power_analysis.py --out results/scope-power`; tests in `code/tests/test_r3_robustness.py` |
| Tables 49 and 57 and Appendices S.2/U.1: proxy calibration (blind 60 sens 46.7%, spec 86.7%; PV correction 0.381+0.397p; RG only for p in [13.3%,46.7%]; all 15 rankings hold) and the overstatement/gate-rule ablation ladder (97 claims 41/28/35/22; blind 60 30/3/0/27 -> 25/0/5/30; judges union 18/28 -> 14/16) | released label sheets (`paper/second-`, `third-`, `fourth-annotator-labels.csv`, `annotation-variant-blind/`, `annotation-round3/`), `results/gate-paraphrase/`, saved records | `proxy_calibration.py --out results/proxy-calibration`; `rule_ablation.py --out results/rule-ablation`; tests in `code/tests/test_r3_robustness.py` |
| Table 71 and Appendix Y: surface perturbations of the 432-statement benchmark (10 label-preserving variants identical), nested source/template hold-out(theta=0 on all 6/27 folds) and the Task B re-reading anatomy (2 duplicate groups; 9/10 gate-reread disagreements on human-boundary items) | `results/gate-stress/` benchmark sources, `paper/annotation-blind-extension/`, `results/blind-extension/`, `results/gate-paraphrase/` | `structural_robustness.py --out results/structural-robustness`; tests in `code/tests/test_r3_robustness.py` |
| Table 76 and Appendix Z: open-weight 3A audit (H3B-V; $0, non-commercial, three 4-bit GGUF models, 15 full-evidence answers, not the hosted six-model roster, not human labels): 15/15 valid and all choosing `sync_off_wal`, a* = sync_off_wal, V(a*) = +16.99% [11.46, 22.52], 27/30 blocks, PASS; no-evidence 10/15 valid (Llama-3.1-8B 5/5 invalid, invented citations); automatic checks 5/15 overstated (Phi-4), 0 range/unsupported/contrary, 85 retrieval citations | `code/evaluation/results/conflict-models-local/` (`records.jsonl`, `summary.json`, `rescore-local-summary.json`, `verification.json`, `run_meta.json`) | `conflict_local_models.py run-3a` / `score-3a`; `conflict_tables.py` (Table 76); tests in `code/tests/test_conflict_audit.py` |
| Appendix Z (Table 77) and Table 79: fourth-family K-EXAONE 3A audit (free API, $0, not open-weight, not the hosted six-model roster, not human labels): 5/5 valid all `sync_normal_wal`, a* = sync_normal_wal (evidence-designated alternative), V(a*) = +10.20% [1.88, 18.52], 25/30 blocks, PASS; no-evidence 5/5 `sync_off_wal` without citations; automatic checks 4/5 unsupported decimal, 0 overstated/range/contrary, 30 citations. K-EXAONE 3B family-level deletion pilot: 12 templates x 4 arms = 48/48 valid, drop_retrieval 7/12 (58.3%), drop_table 1/12 (8.3%), drop_graph 0/12 (0-24.3%); not powered, not the 756-call pre-registered run (unexecuted) | `code/evaluation/results/conflict-models-kexaone/`, `code/evaluation/results/reliance-family-kexaone-pilot/` (`records.jsonl`, `calls.jsonl`, `summary.json`, `verification.json`, `sample.json`) | `conflict_tables.py`; `reproduce_paper.py`; `code/tests/test_conflict_audit.py` |
| Appendix tables: verdict-wise blind agreement (Table 68), gate abstention/coverage (Table 59), widened-amendment candidates and lock times (Table 75), headline numbers with source tables (Table 81), one-sided formal definition and no-cap answer | `results/model-audit-summary/claim-audit.json`, the three annotator sheets, `results/gate-stress/`, `verifier-gate-audit/`, `verifier-gate-heldout/`, `blind-extension/`, `conflict-phase1/phase1_v2.json`, committed summaries | `summary_tables.py`; `reproduce_paper.py` |
| Table 24 and Appendix I.1: reliance non-estimability cause and independent units (5/5 vs 0/5, Fisher p=0.0079; 24 seeds = 13 explanation units = 5 models; 1/13 CP 0.2-36.0%; 1/5 CP 0.5-71.6%; ICC 1.0; redesign A 2/23, B 1/28) | `results/model-audit-*/records.json`, `results/reliance-redesign/`, `results/reliance-power/` | `reliance_cluster_audit.py --out results/reliance-cluster`; tests in `code/tests/test_novelty_audits.py` |
| Table 3: claim taxonomy (16/28 local all variants, 7/8 local full context, 25/69 hosted full context, 32/77 overall, 41/97) | `model-audit-summary/claim-audit.json` | `claim_taxonomy.py` |
| Table 4 and Figure 1: example misstatements | `claim-audit.json`, `model-audit-api-deepseek-v3.2/records.json` (seed 4089) | — |
| §5.4 deletion results | `model-audit-*/records.json` (`delete_cited`, `delete_uncited`) | `summarize_model_audit.py` |
| Appendix A gate evaluation; Figure 3 (Appendix B) | `results/controlled-2026-09-26/` | `analyze_controlled.py`, `plot_gate_replay.py` |
| Appendix C rule check and intervals | `claim-audit.json`, prompts in `records.json` | `claim_label_autocheck.py --mutation-test` |
| §6 and Appendix C attribution-judge experiment (Table 11; eight judges incl. AlignScore and MiniCheck) | `model-audit-summary/entailment-judge.json` | `entailment_judge.py` (rerunning the judges needs `torch`, `transformers` and about 4 GB of model downloads; `--tex` rebuilds the table from the saved outputs) |
| §6 scale paragraph; Appendix D (Table 12): results by model scale and family | `model-audit-*/records.json`, `claim-audit.json` | `scale_family_analysis.py` → `model-audit-summary/scale-family.json` |
| §5.2 position effect, Limitations; Appendix E (Table 13): prompt, order, cap and decoding robustness of the hosted models | `results/prompt-robustness/` (`plan.json`, `records.jsonl`) | `prompt_robustness.py score` (rerunning `run` needs `OPENROUTER_API_KEY`; 150 calls cost 0.83 USD) |
| §5.3 mitigation paragraph; Appendix F (Table 14): verify instruction and summary statistics | `results/mitigation-baseline/` (`plan.json`, `records.jsonl`, `explanations-for-review.csv`) | `mitigation_baseline.py score` (`validate` compares the automatic checks with the verified labels; `run` needs `OPENROUTER_API_KEY`, 0.70 USD) |
| §5.3, Limitations; Appendix G (Table 15): within-model reasoning toggles | `results/reasoning-models/` (`records.jsonl`; `attempt1-records.jsonl` keeps the discarded first attempt in which providers dropped reasoning) | `reasoning_models.py score` (`run` needs `OPENROUTER_API_KEY`, 0.18 USD incl. the first attempt) |
| §5.4, Limitations; Appendix H (Table 16): local models at higher precision | `results/model-audit-fp-llama3.1-8b/`, `results/model-audit-fp-phi-4/` (bf16, OpenRouter), `results/model-audit-q8-qwen2.5-7b/` (Q8\_0 GGUF, shard hashes match the official files) | `precision_check.py` |
| §5.4, Limitations; Appendix I (Table 17): redesigned reliance test (split table; kind- and configuration-matched controls) | `results/reliance-redesign/` | `reliance_redesign.py score` (`run` needs `OPENROUTER_API_KEY`, 0.64 USD) |
| §5.1, §5.5, Limitations; Appendix J (Table 18): further evidence instances (4 ms runs, permuted labels, second session) | `results/evidence-instances/` (`plan.json`, `records.jsonl`, `explanations-for-review.csv`) | `evidence_instances.py score` (`run` needs `OPENROUTER_API_KEY`, 0.45 USD) |
| §5.5 non-default subsets; Appendix K (Table 18): default-optimal versus non-default split of the Linux results (held-out block winners 17/20; main audit 45 default / 5 non-default; I1 4 ms, I2 relabel, I3 session; assigned worse; default-optimal reruns) | `results/controlled-2026-09-26/runs.jsonl`, `results/kernel-local-2026-09-26/runs.jsonl`, `model-audit-*/records.json`, `model-audit-summary/claim-audit.json`, `results/evidence-instances/`, `results/assigned-choice/`, `results/prompt-robustness/`, `results/mitigation-baseline/`, `results/reasoning-models/`, `results/reliance-redesign/` | `nondefault_subset.py` → `results/model-audit-summary/nondefault-subset.json`, `paper/nondefault-subset.tex` |
| §5.5 (Table 5), Limitations; Appendix K: second domain, SQLite synchronous × journal mode | `results/domain-sqlite/` (`plan.json`, `runs.jsonl`, `SHA256SUMS.json`, `records.jsonl`, `explanations-read.csv`) | `domain_sqlite.py score` (`measure` reruns the 120 SQLite runs; `run` needs `OPENROUTER_API_KEY`, 0.28 USD) |
| §5.5, Limitations; Appendix L (Table 19; control tables 22–23): the same database task with textual evidence (prose logs, documentation, both), controls for the documentation effect, and a no-preference control | `results/text-evidence/`, `results/text-evidence-controls/`, `results/text-evidence-nopref/` (`plan.json`, `records.jsonl`, `ai-readings.json`, `explanations-for-review.csv`) | `text_evidence.py score`, `text_evidence_controls.py score`, `text_evidence_nopref.py score` (`run` needs `OPENROUTER_API_KEY`, 0.45, 0.51 and 0.22 USD) |
| §5.5, Limitations; Appendix L (Tables 20–21): eight further hosted models in the text-evidence task (Groq, Gemini API, OpenRouter) | `results/text-evidence-models/` (`plan.json`, `records.jsonl`, `summary.json`, `explanations-for-review.csv`) | `text_evidence_models.py score` (`plan`, `run` need `GROQ_API_KEY`, `GEMINI_API_KEY_*`, `OPENROUTER_ALT_KEY`; 165 recorded calls, 0.16 USD; Qwen3.8-27B excluded, see `plan.json` and `summary.json`) |
| §5.3, Limitations; Appendix M (Tables 24–26): multi-LLM cross-check of the 97 claim labels, 330 distinct proxy-scored explanations and claim extraction (not human annotation) | `results/model-crosscheck/` (`plan.json`, `records.jsonl`, `summary.json`, `records-abandoned-openrouter.jsonl`) | `model_crosscheck.py score` (`run` uses free-tier Gemini API, OpenRouter `:free` and Groq routes; 1,257 recorded calls, 0 USD) |
| §6, Appendix P: the assigned-decision test of whether one-sided citation follows the decision | `results/assigned-choice/` (`plan.json`, `records.jsonl`, `ai-readings.json`, `explanations-for-review.csv`) | `assigned_choice.py score` (`run` needs `OPENROUTER_API_KEY`, 0.53 USD) |
| §6 meta-evaluation paragraph; Appendix N (Table 29): same four judges on 97 claims vs explanations (pairwise kappa matrix, severity ordering 77/79, union 79 vs proxy 45; envelope Table 30: 32/62/76/79 flags, proxy 45 misses 34 union items incl. 12 unanimous; 292 Gemini union 209 vs 83) | `results/model-crosscheck/records.jsonl`, `summary.json` | `judge_failure.py` → `results/model-crosscheck/judge-failure.json`, `paper/judge-failure.tex`, `paper/judge-envelope.tex` |
| §5.3 mechanism summary, §6 proposition links; Appendix N (Table 30): mechanism split of the 41 misstatements, 35/41 control choice, selective-grounding / assigned / SQLite / entailment counts | `model-audit-summary/claim-audit.json`, `promise-audit.json`, `entailment-judge.json`, `model-audit-*/records.json`, `results/assigned-choice/summary.json`, `results/domain-sqlite/explanations-read.csv` | `failure_taxonomy.py` → `model-audit-summary/failure-taxonomy.json`, `paper/failure-taxonomy.tex` |
| §5.5 format contrast; Appendix L (Table 26): same SQLite measurements in JSON, prose logs, logs+documentation, documentation only and neutral excerpts, plus the eight added models; model-level paired exact McNemar tests for the six main hosted models (5/6 JSON vs 2/6 logs, p=0.25; 0/6 with documentation added, p=0.0625) | `results/domain-sqlite/summary.json`, `results/text-evidence*/summary.json` | `evidence_format.py` → `results/domain-sqlite/evidence-format.json`, `paper/evidence-format.tex` |
| §4, §5.3, Limitations; Appendix R (Table 34): claim-boundary taxonomy and the 21 unlisted statements of Round 3 Task A, checked by deterministic rule against the runs (15 supported, 6 overstated, 0 wrong; expanded coverage 103/114; expanded sensitivity 47/118) | `paper/annotation-round3/taskA-adjudication.csv`, `taskA-claims.csv`, `taskA-explanations.csv`, `model-audit-summary/claim-audit.json`, `results/controlled-2026-09-26/runs.jsonl` (recomputed retrieval and training values) | `claim_boundary.py` → `results/model-audit-summary/claim-boundary.json`, `paper/claim-boundary.tex` |
| §5.3, §6, Limitations; Appendix S (Tables 35–36): stratified proxy–judge divergence over the 330 distinct explanations behind the 358 proxy-scored answers (quadrants, perturbation family, model tier, citations, length, condition; surface-form classes of judge-only flags) | `results/model-crosscheck/records.jsonl`, `results/prompt-robustness/`, `results/mitigation-baseline/`, `results/text-evidence/`, `results/text-evidence-nopref/` | `proxy_judge_strata.py` → `results/model-crosscheck/proxy-judge-strata.json`, `paper/proxy-judge-strata.tex`, `paper/proxy-judge-modes.tex` |
| §5.5, §6, Limitations; Appendix T (Table 38): evidence-regime boundary of added value across the kernel, assigned-decision, SQLite and text-evidence settings (405/410 agreeing free-choice answers choose the selector; departures follow the non-table source) | `results/model-audit-summary/` (`promise-audit.json`, `nondefault-subset.json`, `summary.json`), `results/evidence-instances/summary.json`, `results/domain-sqlite/summary.json`, `results/text-evidence*/summary.json`, `results/assigned-choice/summary.json`, `results/prompt-robustness/`, `results/mitigation-baseline/`, `results/reasoning-models/`, `results/reliance-redesign/` | `boundary_analysis.py` → `results/model-audit-summary/boundary.json`, `paper/success-boundary.tex` |
| Appendix T (Table 39): controlled contrast at the success boundary (naive prior 6/50 vs LLM full 45/50; one-training-block selector wrong on 4/10 kernel and 2/10 SQLite windows; SQLite default journal DELETE +200.2±61.4% and sync_normal_delete +3922.8±499.8% vs text+logs 28/28 test-best, still 27/28 one-sided; relabel name rule +631/+699% vs LLM 30/30) | `results/controlled-2026-09-26/runs.jsonl`, `results/model-audit-summary/summary.json`, `results/model-audit-summary/promise-audit.json`, `results/domain-sqlite/` (`runs.jsonl`, `records.jsonl`, `explanations-read.csv`, `summary.json`), `results/text-evidence*/summary.json`, `results/evidence-instances/summary.json` | `success_contrast.py` → `results/model-audit-summary/success-contrast.json`, `paper/success-contrast.tex` |
| §5.6, §4 formal view, Appendix U (Tables 4, 42–43; Propositions 4–5): deterministic claim-to-evidence verifier and repair/abstain gate on the 60 blind explanations labeled by an LLM (Claude) check, not human annotation (33 flagged, TP 30 FP 3 FN 0 TN 27, κ 0.90; 27 passed with 0 LLM-flagged misstatements; 181 of 330 variant explanations flagged, 179 repaired clean, 2 blocked; 245/245 one-sided citation lists repaired; decisions unchanged), plus the structural witness / per-citation optimality / inspection-bound propositions | `results/verifier-gate/summary.json` (recomputed from `model-audit-*/records.json`, `prompt-robustness/`, `mitigation-baseline/`, `text-evidence*/`, `model-audit-summary/claim-audit.json`), `paper/annotation-variant-blind/variant-blind-60-completed.csv` and private key | `verifier_gate.py evaluate --tex paper/verifier-gate.tex`; unit tests in `code/tests/test_verifier_gate.py` |
| Appendix U (Table 42): frozen-rule out-of-sample and cross-domain gate evaluation (SQLite Task B 27 independent blind labels: 26/27, κ 0.93, TP 14 FP 1, 15/15 repaired, 9/9 training-table misreports flagged; 404 unlabelled answers across kernel instances, added hosts, controls and assigned-decision template; 431 total, 269 flagged, 262 repaired, 7 blocked, 0 decisions changed) | `results/verifier-gate-heldout/summary.json` (from `results/domain-sqlite/`, `results/evidence-instances/`, `results/text-evidence-models/`, `results/text-evidence-controls/`, `results/assigned-choice/`, `paper/annotation-round3/taskB-sqlite.csv` and `taskB-key.json`) | `verifier_gate_heldout.py evaluate --tex paper/gate-heldout.tex`; unit tests in `code/tests/test_gate_heldout_audit.py` |
| Appendix U (Table 43): atomic-claim audit of the 270 variant explanations outside the blind sheet (148 flagged, 146 repaired clean, 2 blocked, 122 passed, 142 abstain; 1,015 decimal tokens, 3 unsupported; 42/42 numeric repairs evidence-derived; LLM-checked blind quote touched 25/30, absent after repair 21/30; rule-reading corrections leave blind 60 unchanged) | `results/verifier-gate-audit/summary.json` | `variant_claim_audit.py evaluate --tex paper/gate-audit.tex`; unit tests in `code/tests/test_gate_heldout_audit.py` |
| §5.3, Limitations; Appendix S.1 (Table 37): LLM (Claude) check of the 60-item stratified sample of the 330 variant explanations (not human annotation; 30/60 = 50.0%, Wilson 37.7–62.3%; post-stratified 50.4%; family 19/26, 2/15, 7/15, 2/4; proxy-flagged 14/18 vs clean 16/42; agreement with the proxy 66.7%, κ 0.33, and Gemini-3.1-Flash-Lite 80.0%, κ 0.60; quote forms 17/11/5/3/2) | `paper/annotation-variant-blind/variant-blind-60-completed.csv`, `variant-blind-60-key.json` (private key; sheet from `results/prompt-robustness/`, `results/mitigation-baseline/`, `results/text-evidence/`, `results/text-evidence-nopref/`, `results/model-crosscheck/records.jsonl`) | `score_variant_blind.py` → `results/model-audit-summary/variant-blind.json`, `paper/variant-blind.tex`, `paper/annotation-variant-blind/RESULTS.md` (sheet drawn by `prepare_variant_blind_sample.py export`, `variant-blind-60.csv`, `GUIDELINES.md`) |
| §5.6, Limitations; Appendix U (Tables 46–47): second blind reading of the 27 SQLite Task B and 38 unseen explanations (Task B agreement 18/27, κ 0.32; gate 26/27 first reading, 17/27 second; unseen 38 gate 32/38 = 84.2%, κ 0.65, TPR 84.6%, FPR 16.7%, precision 91.7%, F1 0.88; proxy 68.4%, McNemar p 0.070) and blind reader evaluation of 28 repaired/original pairs (faithful 16/12, readable 15/13, decision 16/12; issue 12/15/0/1; clean repairs 10/14, benchmark over-corrections 1/6) | `paper/annotation-blind-extension/sheet1_oos_and_iaa_completed.csv`, `sheet2_reader_eval_completed.csv`, `extension_key.json` (from the 106 unseen set of `gate-stress` and `results/domain-sqlite/`, `results/model-audit-*`, `results/reasoning-models/`) | `score_human_blind_extension.py` → `results/blind-extension/summary.json`, `paper/blind-extension.tex`, `paper/reader-eval.tex`, `paper/annotation-blind-extension/RESULTS.md` |
| §5.6, §6; Appendix U.1 (Tables 47–48): repair versus abstain/flag-only deployment of the frozen gate on the labelled sets and stored corpora (flag-only serves 27/60 blind items with 0/27 misstated, 12/27 Task B first rater with 0/12, 14/38 unseen with 4/14; pooled 4/53 = 7.5%, 11/53 with the second reading; 341/853 natural explanations served vs 845 in repair mode; repair human evidence: 12/28 repaired texts carry an awkward or false claim, 16/28 preferred; consistency residual 0/683) | `results/gate-modes/summary.json` (recomputed from the saved gate records and blind sheets; `verifier_gate.py` SHA-256 checked unchanged) | `gate_mode_evaluation.py evaluate --tex paper/gate-modes.tex --corpus-tex paper/gate-modes-corpus.tex`; unit tests in `code/tests/test_gate_mode_evaluation.py` |
| §5.3; Appendix C (Table 10), Appendix R: dependence-aware intervals for the headline claim-error rate (41/97 verified; 37, 38, 35 of 97 blind annotators; 47 of 118 expanded; model- and explanation-cluster CR1 and bootstrap intervals, design effects; distinct model-claim 25/67) | `results/model-audit-summary/claim-audit.json`, `claim-boundary.json`, `paper/second-annotator-labels.csv`, `third-annotator-labels.csv`, `fourth-annotator-labels.csv` | `claim_rate_cis.py evaluate --tex paper/claim-rate-ci.tex`; unit tests in `code/tests/test_claim_rate_cis.py` |
| Not in the paper: human-impact study materials (protocol, consent template, stimuli, static instrument and claude.ai online collection page; not yet run, no human data) | `paper/human-study/` | `human_study.py build`, `power`, `analyze` |
| §5.1 metric robustness; Appendix B (Table 7): held-out grid re-scored with mean and median lateness and 200\,$\mu$s misses | `results/controlled-2026-09-26/runs.jsonl` | `metric_sensitivity.py` (verifies its P95 column against `analysis.json` before writing the table) |
| Appendix B local and temporal-holdout measurements | `results/local-2026-09-26/`, `results/kernel-local-2026-09-26/` | `analyze.py`, `analyze_kernel_local.py` |

Each result directory contains a `plan.json` written before data collection
and, where applicable, `SHA256SUMS.json`; the analysis scripts verify these
hashes before computing anything.

## 3. Data statement

**What the data are.** (a) Timing measurements: 8,000 periodic wake-up events
from 200 runs of four per-thread Linux configurations, split by wake-up period
into training, retrieval, calibration and test roles, plus 9,600 temporal-
holdout events and 3,000 local baseline operations. (b) LLM audit records:
250 calls for the main audit of ten LLMs (four local 4-bit GGUF models with
recorded SHA-256 hashes, six hosted models via OpenRouter), each with the exact
prompt and its hash, the raw response, the parsed answer and, for hosted
models, the routed provider; the robustness, mitigation, reasoning, precision,
reliance, instance, database and text-evidence reruns are recorded the same
way in their own result directories (§2), together with the text-evidence
model expansion (165 calls) and the multi-LLM cross-check (1,257 calls, plus
abandoned paid-route attempts). (c) Claim annotations: 97 quantitative or comparative claims from
the explanations, each with a label and a one-line check against the evidence.

**How the claim labels were made.** Labels were drafted with an AI assistant
under fixed rules (paper §4), re-checked where possible by
`claim_label_autocheck.py` (56 of 97 claims are decided by a rule), and then
verified by one author, who changed none. Three further annotators who are not
authors (the third blind annotator, returned 2026-12-20; public release consent
confirmed 2026-12-20) then labeled all 97 claims blind and independently
(`paper/second-annotator-labels.csv`,
`paper/third-annotator-labels.csv`, `paper/fourth-annotator-labels.csv`):
Cohen's kappa with the verified labels is 0.918, 0.856 and 0.885 over the
seven labels (0.914, 0.808 and 0.871 for misstated vs not), with Wilson
intervals for agreement and bootstrap intervals for kappa; over the verified
labels and all three annotators Fleiss' kappa is 0.859 (seven labels) and
0.830 (misstated vs not), the verified label is the strict 3-of-4 majority for
91 claims and ties with one annotator label for the other 6 (all including the
verified label). The disagreements, confusion matrices and confidence
intervals are listed in `claim-audit.json` (`second_annotator`,
`third_annotator`, `fourth_annotator`, `annotator_panel`).
`claim_review_agreement.py` (`export-blind`, `kappa`, `panel`) lets further
annotators repeat this.

**Round 3: blind claim extraction and SQLite readings.** The third blind
annotator extracted the claims from the 27 distinct full-context explanations
(`paper/annotation-round3/taskA-claims.csv`, 119 spans) and read the 27 SQLite
explanations (`paper/annotation-round3/taskB-sqlite.csv`). The automatic
heuristic of `blind_round3.py` (the same match used for the LLM judge
extraction cross-check) recovers 71 of 77 audited claims (92.2%) at 59.7%
precision; the span-by-span reconciliation (`paper/annotation-round3/taskA-adjudication.csv`)
covers all 77 audited claims (77/77) with 82/119 spans (68.9%) matching an
audited claim, 11 duplicate fragments, 21 further quantitative or comparative
statements the audit did not list and 5 period setup values. On Task B the
annotator agrees with the author-verified SQLite readings on 26 of 27
explanations (96.3%, Cohen's kappa 0.926; TP 13, FP 1, FN 0, TN 13) and on all
27 on the training-table misreport (kappa 1.00; 9 yes, 18 no); with the
annotator's reading 14 rather than 13 of the 21 answers choosing
`sync_normal_wal` misstate. The full summary with confusion matrices and
intervals is `code/evaluation/results/model-audit-summary/blind-round3.json`.
The round-3 package (`GUIDELINES.md`, blind sheets, explanatory key) is kept in
`paper/annotation-round3/`; the anonymous release excludes only
`taskB-key.json`.

**Expanded claim-boundary audit (programmatic, not blind labels).**
`claim_boundary.py` catalogs all 21 unlisted statements from the adjudication
and checks each against the frozen runs recomputed from
`results/controlled-2026-09-26/runs.jsonl` (the recomputation equals the prompt
evidence shown to the models): 15 supported, 6 overstated (4 regularity, 2
significance), 0 wrong. With the 97 audited claims the expanded coverage is
103/114 substantive spans (90.4%); pairing the verified labels with the 21 rule
checks gives 47/118 misstated (39.8%, 95% Wilson 31.5–48.8%) against 41/97
(42.3%, 32.9–52.2%), and with the annotators' labels 41–44/118. The 21 verdicts
are deterministic rule checks, not human labels; `results/model-audit-summary/claim-boundary.json`
and `paper/claim-boundary.tex` hold the catalog (Appendix R).

**Language and domain.** English prompts and responses; Linux per-thread
timing configuration on one host (Intel Core i5-3570, Linux 6.17).

**Personal data.** None: the data are machine measurements and model outputs
to a fixed technical prompt.

**Known limitations.** One task, one host and one workload family; the default
configuration is best on the test grid; hosted responses are not reproducible
bit for bit; the multi-LLM cross-check of Appendix M is not blind human
annotation and its explanation-level judgments disagree across models. See
the paper's Limitations section.

**License.** Apache License 2.0 (`LICENSE`); stored model responses are also
subject to each model's license and provider terms (see `README.md`).

## 4. Applying the audit to your own advisor

The protocol needs four inputs, all plain JSON:

1. **Frozen evidence**: a list of items, each with a unique `id`, a `kind`
   (e.g. `table`, `retrieval`, `graph`) and its content. Include several items
   of each kind you expect models to cite, so that matched deletion has
   controls (§6, "What deletion can and cannot show").
2. **Model records**: one record per call in the format of
   `results/model-audit-*/records.json` (`variant`, `seed`, `prompt`,
   `answer` with `config`, `cited_ids`, `explanation`, and `status`).
   `model_audit.py` produces these for local GGUF models or any
   OpenAI-compatible API; its `experiment()` function builds the full,
   ablated and deleted variants from the evidence list.
3. **A non-LLM baseline** that receives the same evidence (for the decision
   level).
4. **Held-out outcomes** labeled from raw observations, never from the
   enforcement mechanism under test.

Then:

- Decision level: compare model choices with the baseline on held-out
  outcomes (`model_audit.py` `heldout()`).
- Citation level: `citation_analysis.py --results <dir>` reports the kind,
  configuration and list position of every cited item.
- Claim level: label claims with the rules in §4 (or adapt
  `claim_label_autocheck.py`'s rules to your evidence), then have a person
  verify them with `claim_review_agreement.py`.
- Reliance level: compare decisions after deleting cited versus matched
  uncited items (`delete_cited` / `delete_uncited` variants).

Extensions the paper calls for: tasks where the default is not optimal and
documentation priors could help, more annotators beyond the three blind annotators reported
(a blind annotation package is produced by `claim_review_agreement.py export-blind`),
and claim checkers that aggregate evidence: the eight attribution judges tested
here, including the fact-checkers AlignScore and MiniCheck, reach balanced
accuracy 0.47–0.68 on the 93 evidence-based claims (92 scored; one partly wrong claim is excluded), even with all evidence as
premise. Prompt and decoding robustness was tested only for hosted models and
scored with automatic proxies; verified claim labels for those answers are open.

### Retrospective reviewer sensitivity (no new model calls or human labels)

Run `python3 code/evaluation/reviewer_sensitivity.py --check` (or `--write` to regenerate the summary). It verifies the locked evidence hash and held-out measurement hashes, selects four evidence-utilizing controls from the 32 retrieval runs and pooled table before reading held-out outcomes, and reports paired decision value against each. It also recomputes full-context, equal-model and cap-compliant-model estimates; and excludes the two documented stale-source IDs (48 and 53) as a sensitivity check. All original human return files are read only. Output: `code/evaluation/results/reviewer-sensitivity/summary.json`. The analysis is post-hoc and descriptive, not a new independent replication; fresh reblinding and length-matched generation would be needed to establish those effects.
