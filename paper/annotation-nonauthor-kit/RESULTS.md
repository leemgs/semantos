# GroundKern 86-item non-author blind kit — first returned response R1 (results; see `RESULTS_MULTI.md` for R2 and R1 vs R2)

- Returned sheets: `paper/annotation-nonauthor-kit/A_unseen38_returned.csv`, `B_taskB27_returned.csv`, `C_extra21_returned.csv` (byte-identical to the received files; renamed only)
- Prior labels: `paper/annotation-nonauthor-kit/nonauthor_kit_prior_labels.json` (label-only join: item_id, gate flag, prior labels and prior error types; no model, seed or source id)
- Scorer: `code/evaluation/score_nonauthor_kit_returns.py` -> `code/evaluation/results/nonauthor-kit-returns/summary.json`, `paper/nonauthor-kit.tex`, this file
- Respondent: one self-identified non-author volunteer (R1; non-author status self-identified, identity, qualifications and working process not recorded or verified); the response was received on 2026-12-28 19:46 KST, about 42 minutes after the blank kit was e-mailed (19:04 KST). All 86 items answered (86/86); no respondent identity is stored here.
- Limits: this file scores R1 only; a second self-identified non-author volunteer (R2) returned all three sheets on 2026-12-29 (`RESULTS_MULTI.md`). Two respondents give a two-rater agreement only (no multi-rater agreement), their identities and qualifications are not verified, and the respondents' working processes are unobserved. These are reported in the paper.

## Validation

- Validation errors: 0; ids sequential: {'A_unseen38': True, 'B_taskB27': True, 'C_extra21': True}
- Completion: {"A_unseen38": {"rows": 38, "filled": {"has_factual_error": 38}, "blank": {"has_factual_error": 0}, "notes_filled": 38}, "B_taskB27": {"rows": 27, "filled": {"contains_misstatement": 27, "misreports_training_table": 27}, "blank": {"contains_misstatement": 0, "misreports_training_table": 0}, "notes_filled": 27}, "C_extra21": {"rows": 21, "filled": {"verdict": 21}, "blank": {"verdict": 0}, "notes_filled": 21}}
- Unclear items: {"A_unseen38": [], "B_taskB27": ["B05"], "C_extra21": []}

## Task A — unseen 38 (`has_factual_error`)

- Labels: {'Y': 26, 'N': 12, 'Unclear': 0, 'missing': 0}
- Y rate: 26/38 = 68.4% (Wilson 52.5--80.9)
- Prior author blind reading: agreement 32/38 = 84.2% (Wilson 69.6--92.6), kappa 0.6346 (bootstrap [0.328, 0.879]), confusion tp/fp/fn/tn 23/3/3/9, exact McNemar p=1.0
- Frozen gate: agreement 34/38 = 89.5% (Wilson 75.9--95.8), kappa 0.7669 (bootstrap [0.524, 0.946]), confusion tp/fp/fn/tn 23/3/1/11, exact McNemar p=0.625; gate sensitivity 0.9583, specificity 0.7857, precision 0.8846
- error_type distribution (Y=26): {'quantifier_or_frequency': 9, 'wrong_unit': 5, 'superlative_or_comparison': 4, 'range_or_extremum': 3, 'unsupported_significance': 2, 'wrong_value': 2, 'other': 1}
- prior author error_type distribution (Y=26): {'quantifier_or_frequency': 8, 'wrong_value': 5, 'superlative_or_comparison': 4, 'unsupported_significance': 3, 'wrong_unit': 3, 'range_or_extremum': 2, 'table_attribution': 1}
- exact error_type agreement on jointly positive items: {'n': 23, 'agree': 14, 'agreement': 0.6087}

## Task B — SQLite Task B 27 (`contains_misstatement`)

- Labels: {'Y': 15, 'N': 11, 'Unclear': 1, 'missing': 0}; Unclear: ['B05'] (share 0.037)
- Primary (excluding Unclear): 15/26 = 57.7% (Wilson 38.9--74.5)
- Sensitivity Unclear as Y: 16/27 = 59.3% (Wilson 40.7--75.5)
- Sensitivity Unclear as N: 15/27 = 55.6% (Wilson 37.3--72.4)
- vs first blind annotator: 25/26 = 96.2% (Wilson 81.1--99.3), kappa 0.9222 (bootstrap [0.755, 1.0]), tp/fp/fn/tn 14/1/0/11, McNemar p=1.0
  - Unclear as Y: 25/27, kappa 0.8508, p=0.5
  - Unclear as N: 26/27, kappa 0.9256, p=1.0
- vs second (author) reading: 18/26 = 69.2% (Wilson 50.0--83.5), kappa 0.3376 (bootstrap [-0.037, 0.677]), tp/fp/fn/tn 13/2/6/5, McNemar p=0.2891
- vs union of readings: 20/26 = 76.9% (Wilson 57.9--89.0), kappa 0.4902 (bootstrap [0.176, 0.806]), tp/fp/fn/tn 15/0/6/5, McNemar p=0.0312
- vs frozen gate: 25/26 = 96.2% (Wilson 81.1--99.3), kappa 0.9222 (bootstrap [0.755, 1.0]), tp/fp/fn/tn 14/1/0/11, McNemar p=1.0
- misreports_training_table: {'Y': 9, 'N': 18, 'Unclear': 0, 'missing': 0}; vs first annotator (9/27): 27/27 = 100.0%, kappa 1.0000

## Task C — extra 21 statements (`verdict`)

- Verdicts: {'supported': 15, 'overstated': 6, 'wrong': 0, 'missing': 0}; overstated rate 6/21 = 28.6% (Wilson 13.8--50.0)
- vs programmatic: 21/21 = 100.0% (Wilson 84.5--100.0); counts {'overstated': {'overstated': 6, 'supported': 0}, 'supported': {'overstated': 0, 'supported': 15}}
- vs programmatic overstated (binary): kappa 1.0000, tp/fp/fn/tn 6/0/0/15

## Pooled 86 items (descriptive)

- Excluding the single Unclear: 47/85 = 55.3% (Wilson 44.7--65.4)
- Unclear as Y: 48/86 = 55.8%
- Unclear as N: 47/86 = 54.6%

Pooled count is descriptive only: per-sheet constructs differ (explanation-level factual error on A and B; single-statement verdict on C).
