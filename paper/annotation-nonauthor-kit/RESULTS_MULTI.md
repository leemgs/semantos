# GroundKern 86-item non-author blind kit — two returned responses (R1 vs R2)

- Scorer: `code/evaluation/score_nonauthor_kit_multi.py` -> `code/evaluation/results/nonauthor-kit-multi/summary.json`, `paper/nonauthor-kit-multi.tex`, this file
- Rater 1 (R1): `A_unseen38_returned.csv`, `B_taskB27_returned.csv`, `C_extra21_returned.csv` (returned 2026-12-28 19:46 KST; byte-identical to the received files)
- Rater 2 (R2): `A_unseen38_returned_r2.csv`, `B_taskB27_returned_r2.csv`, `C_extra21_returned_r2.csv` (returned 2026-12-29; byte-identical to the received files)
- Both respondents are self-identified non-author volunteers; neither identity nor professional qualifications are recorded or verified, and their working process is unobserved. They form a supplementary two-rater check only.
- With two respondents Cohen's kappa is the primary statistic; Fleiss' kappa over two raters is reported descriptively. Unclear is excluded from the primary analysis and handled by the Y/N sensitivity analysis.

## Task A — unseen 38, has_factual_error

- R1 labels: {'N': 12, 'Y': 26}; R2 labels: {'N': 14, 'Unclear': 1, 'Y': 23}
- Raw (three-category incl. Unclear) agreement: 34/38 = 89.5%
- Primary (Unclear excluded; binary (Y/N)): 34/37 = 91.9% (Wilson 78.7--97.2); Cohen's kappa 0.8201 (bootstrap [0.593, 1.0]); tp/fp/fn/tn 23/0/3/11; exact McNemar p=0.25
- Unclear: R1 []; R2 ['A26']
- Sensitivity Unclear as Y: 34/38, kappa 0.7669, p=0.625
- Sensitivity Unclear as N: 35/38, kappa 0.8288, p=0.25
- Fleiss' kappa (two raters, descriptive): 0.8188 (excl. Unclear), 0.7746 (raw 3-category)
- Discordant items: ['A19', 'A26', 'A29', 'A31']

## Task B — SQLite Task B 27, contains_misstatement

- R1 labels: {'N': 11, 'Unclear': 1, 'Y': 15}; R2 labels: {'N': 12, 'Unclear': 1, 'Y': 14}
- Raw (three-category incl. Unclear) agreement: 25/27 = 92.6%
- Primary (Unclear excluded; binary (Y/N)): 25/25 = 100.0% (Wilson 86.7--100.0); Cohen's kappa 1.0000 (bootstrap [1.0, 1.0]); tp/fp/fn/tn 14/0/0/11; exact McNemar p=1.0
- Unclear: R1 ['B05']; R2 ['B23']
- Sensitivity Unclear as Y: 26/27, kappa 0.9244, p=1.0
- Sensitivity Unclear as N: 26/27, kappa 0.9256, p=1.0
- Fleiss' kappa (two raters, descriptive): 1.0 (excl. Unclear), 0.8599 (raw 3-category)
- Discordant items: ['B05', 'B23']

## Task B — SQLite Task B 27, misreports_training_table

- R1 labels: {'N': 18, 'Y': 9}; R2 labels: {'N': 18, 'Y': 9}
- Raw (three-category incl. Unclear) agreement: 27/27 = 100.0%
- Primary (Unclear excluded; binary (Y/N)): 27/27 = 100.0% (Wilson 87.5--100.0); Cohen's kappa 1.0000 (bootstrap [1.0, 1.0]); tp/fp/fn/tn 9/0/0/18; exact McNemar p=1.0
- Unclear: R1 []; R2 []
- Sensitivity Unclear as Y: 27/27, kappa 1.0, p=1.0
- Sensitivity Unclear as N: 27/27, kappa 1.0, p=1.0
- Fleiss' kappa (two raters, descriptive): 1.0 (excl. Unclear), 1.0 (raw 3-category)
- Discordant items: []

## Task C — extra 21, verdict (3-class: supported / overstated / wrong)

- R1 verdicts: {'overstated': 6, 'supported': 15}; R2 verdicts: {'overstated': 4, 'supported': 17}
- Agreement: 19/21 = 90.5% (Wilson 71.1--97.3); kappa (3-class, unweighted) 0.7407 (bootstrap [0.292, 1.0]); Fleiss' kappa (two raters, descriptive) 0.7375
- Confusion (R1 rows / R2 cols): {'supported': {'supported': 15, 'overstated': 0, 'wrong': 0}, 'overstated': {'supported': 2, 'overstated': 4, 'wrong': 0}, 'wrong': {'supported': 0, 'overstated': 0, 'wrong': 0}}
- Discordant items: ['C04', 'C14']
- Binary overstated: 19/21, kappa 0.7407 (bootstrap [0.292, 1.0]), tp/fp/fn/tn 4/0/2/15, McNemar p=0.5

## Pooled label cells (descriptive)

- Excluding Unclear: 105/110 = 95.5%

## Each respondent against the prior readings and the frozen gate

### rater1_vs_prior_and_gate

- A unseen 38: labels {'Y': 26, 'N': 12, 'Unclear': 0, 'missing': 0}; vs prior author reading 32/38, kappa 0.6346; vs gate 34/38, kappa 0.7669
- B contains_misstatement: labels {'Y': 15, 'N': 11, 'Unclear': 1, 'missing': 0}; vs first annotator 25/26, kappa 0.9222; vs gate 25/26, kappa 0.9222; misreports vs first 27/27, kappa 1.0
- C verdicts: {'supported': 15, 'overstated': 6, 'wrong': 0, 'missing': 0}; vs programmatic 3-class 21/21, agreement 1.0; overstated binary kappa 1.0

### rater2_vs_prior_and_gate

- A unseen 38: labels {'Y': 23, 'N': 14, 'Unclear': 1, 'missing': 0}; vs prior author reading 31/37, kappa 0.6454; vs gate 33/37, kappa 0.7702
- B contains_misstatement: labels {'Y': 14, 'N': 12, 'Unclear': 1, 'missing': 0}; vs first annotator 26/26, kappa 1.0; vs gate 25/26, kappa 0.9222; misreports vs first 27/27, kappa 1.0
- C verdicts: {'supported': 17, 'overstated': 4, 'wrong': 0, 'missing': 0}; vs programmatic 3-class 19/21, agreement 0.9048; overstated binary kappa 0.7407

## Independence checks (read-only observations)

- A_unseen38: notes filled R1 38, R2 38; identical notes 0; note token Jaccard mean 0.3223, median 0.2895, max 0.875
- B_taskB27: notes filled R1 27, R2 27; identical notes 0; note token Jaccard mean 0.3778, median 0.3103, max 0.9231
- C_extra21: notes filled R1 21, R2 21; identical notes 0; note token Jaccard mean 0.3624, median 0.3824, max 0.6364
- A error_type column: {'rater1_filled': 26, 'rater2_filled': 0, 'note': 'error_type is an optional column; blank on Y rows does not change the label.'}
