# GroundKern --- appendix_moved (appendices moved out of the ACL PDF)

**ARR submission warning:** ARR requires every appendix to be inside the single
paper PDF; this split folder is legacy review convenience only. The single
submission PDF `../main.pdf` (102 pages, rebuilt 2026-12-30 with Tectonic)
already contains all appendices A–AA via `../110-appendix.tex`; do NOT submit
`appendix_moved.pdf` separately. See `../ACL_SUBMISSION.md`.

R19 slim submission. The appendices below are stored verbatim, one file per appendix, and are
printed with the same appendix letters and table numbers as the full-length appendix (Tables 1--95 and V.1--V.2).
The compiled file is `appendix_moved.pdf`.

| App. | File | Contents | Tables |
|---|---|---|---|
| B | `S1_additional_measurements.tex` | Selector replay on the follow-up; sensitivity to the objective; matched-budget optimizers; gate replay; staged actuation; local baseline measurements; temporal-holdout kernel interventions. | 8--12 |
| M | `S2_textual_evidence_database_task.tex` | SQLite evidence-format and textual-evidence measurements: five evidence formats, eight further hosted models, model-level choices, control variants and the no-preference control. | 29--34 |
| N | `S3_independent_model_crosscheck.tex` | Multi-LLM cross-validation of claim labels, explanations and re-extraction (not human annotation); judge agreement (Cohen's kappa) and judge-flag envelope. | 35--39 |
| O | `S4_answer_level_decomposition_formal.tex` | Notation table; answer-level decomposition of the three promises and the evidence ablation; call and distinct-answer denominators; failure taxonomy of the 41 verified misstatements; selector regret; measured regimes (decision value) and regime-boundary comparison; block-level counter-defaults and power. | 40--48 |
| S | `S5_stratified_proxy_judge_divergence.tex` | Proxy--judge divergence by stratum (330 distinct explanations); surface forms of the quoted misstatements; LLM (Claude) check of the 60-item stratified sample (not human annotation); calibration of the automatic proxy. | 51--54 |
| T | `S6_evidence_regime_boundary.tex` | Evidence regimes and the boundary of added value; controlled contrast at the success boundary (saved results only). | 55--56 |
| U | `S7_claim_evidence_verifier_repair_gate.tex` | Held-out evaluation of the frozen verifier gate; atomic-claim audit, stress benchmark, repair-consistency audit, Wilson intervals by completeness; rule-ablation ladder; label-boundary sensitivity; repair versus abstain/flag-only deployment; second blind reading, unseen sample and reader evaluation. | 57--68 |
| X | `S8_disagreement_decomposition_gate_baselines.tex` | Disagreement decomposition of the 97-claim blind panel; SQLite Task B two blind readings; agreement of the blind annotators with verified labels; trivial baselines versus the frozen gate. | 73--76 |
| Y | `S9_paraphrase_robust_structural_layer.tex` | Constructed 432-statement benchmark: violations caught and over-flags; router threshold sweep; surface perturbations of the structural layer; literal-gate-versus-structural boundary. | 77--79 |
| Z | `S10_second_host_conflict_reliance.tex` | Second host (SQLite): pre-registered conflict probes (phase 1 exploratory, phase 2 confirmatory), widened amendment, open-weight 3A audit and K-EXAONE 3A audit, reliance evidence family, open-weight 3B matched-deletion run (H3B; $0 substitute), K-EXAONE reliance pilot, pre-registration lock hash history, model versions and run dates. | 80--90 |

## Files

- `S1_*.tex` ... `S10_*.tex` --- the moved appendix sections (verbatim; one file per appendix).
- `appendix_moved.tex` --- master file that inputs them with counters restored (same letters/numbers).
- `appendix_moved.pdf` --- compiled supplementary appendix.
- `guide.tex` --- the Appendix Guide printed in the main ACL PDF (kept/moved map and label bridge).
- `manifest.json` --- moved titles and the counter resets read by `paper/make_slim_appendix.py`.
- `acl.sty`, `acl_natbib.bst`, `reference-data.bib` --- copies; the table sources `/notation.tex`
  and the figures are read from `../` (the paper folder), as in the main build.

## Rebuild

```
cd paper/appendix_moved
pdflatex appendix_moved && bibtex appendix_moved && pdflatex appendix_moved && pdflatex appendix_moved
```
