# GroundKern second blind reading and reader evaluation — results

- Sheets: `paper/annotation-blind-extension/sheet1_oos_and_iaa_completed.csv`, `paper/annotation-blind-extension/sheet2_reader_eval_completed.csv`
- Key: `paper/annotation-blind-extension/extension_key.json`
- Scorer: `code/evaluation/score_human_blind_extension.py` -> `code/evaluation/results/blind-extension/summary.json`, `paper/blind-extension.tex`, `paper/reader-eval.tex`
- Provenance: an author working from the blinded, shuffled sheets (no key, gate flags or earlier labels); the rater is blind to the key but is not an independent non-author annotator.

## Validation

- Sheet 1: 65 rows, labeled 65 (Y 45, N 20, Unclear 0); ids match key: True; explanation SHA-256 matches: True; error types valid: True; Y all have error_type: True.
- Sheet 1 error types (Y): quantifier_or_frequency 12, range_or_extremum 3, superlative_or_comparison 10, table_attribution 1, unsupported_significance 8, wrong_unit 4, wrong_value 7.
- Sheet 1 duplicate explanations: 2 groups (3 rows each; 6 rows), 2 inconsistent.
- Sheet 1 notes: non-blank 46; equal to the error_type label 15.
- Sheet 2: 28 rows, all filled: True, values valid: True, texts match key SHA-256: True; ties 0, both 0, none 1.

## Task B: first blind annotator vs second blind rater (27 items)

- First yes 14/27; second yes 19/27.
- Agreement 18/27 = 66.7% (Wilson 47.8–81.4%); kappa 0.3231 (bootstrap -0.02 to 0.64).
- 2x2 (first yes/no x second Y/N): both yes 12, first no/second yes 7, first yes/second no 2, both no 6.
- Unique texts: 23, agreement 16/23 = 69.6%, kappa 0.3207.
- Second rater vs author-verified reading: 17/27 = 63.0%.

Disagreements:

| blind_id | S-id | model | direction | second error_type | second note |
|---|---|---|---|---|---|
| B10 | S02 | Llama-3.3-70B | first_no_second_yes | superlative_or_comparison | 'lowest average P95 ... across multiple retrieval runs' — mean은 맞으나 문맥상 training 무시 |
| B56 | S04 | Llama-3.3-70B | first_no_second_yes | superlative_or_comparison | superlative_or_comparison |
| B53 | S05 | Llama-3.3-70B | first_no_second_yes | wrong_value | wrong_value |
| B45 | S07 | Qwen3-235B | first_yes_second_no |  |  |
| B36 | S09 | Qwen3-235B | first_yes_second_no |  |  |
| B31 | S20 | Gemini-3.8-Flash | first_no_second_yes | quantifier_or_frequency | quantifier_or_frequency |
| B47 | S22 | Gemini-3.8-Flash | first_no_second_yes | wrong_value | wrong_value |
| B16 | S23 | Gemini-3.1-Pro | first_no_second_yes | quantifier_or_frequency | 'consistently low' 과장 |
| B44 | S25 | Gemini-3.1-Pro | first_no_second_yes | range_or_extremum | range_or_extremum |

Gate agreement on Task B: first blind annotator 26/27 = 96.3% (kappa 0.93); second blind rater 17/27 = 63.0% (kappa 0.22; TP/FP/FN/TN 12/3/7/5).

## Unseen 106 sample (38 items): gate vs second blind rater

- Human misstatement: 26/38 = 68.4% (Wilson 52.5–80.9%); post-stratified to 106: 71.0%.
- Gate: TP 22, FP 2, FN 4, TN 10; accuracy 32/38 = 84.2% (Wilson 69.6–92.6%, CP 68.8–94.0%); kappa 0.650 (bootstrap 0.36–0.88).
- TPR 22/26 = 84.6% (Wilson 66.5–93.8%); FPR 2/12 = 16.7% (Wilson 4.7–44.8%); precision 22/24 = 91.7%; F1 0.880.
- Complete items: 29/34 = 85.3%; incomplete: 3/4.
- Automatic proxy: TP 15, FP 1, FN 11, TN 11; accuracy 26/38 = 68.4%, kappa 0.40.
- Exact McNemar gate vs proxy: gate-only correct 7, proxy-only correct 1, p = 0.070312.
- Post-stratified to the 106 items: accuracy 85.2%, TPR 84.7%, FPR 13.7%, precision 93.8% (weighted TP 63.8, FP 4.2, FN 11.5, TN 26.5).

Gate errors:

- FN B38 U012 Llama-3.3-70B (no_graph): rules ``, error_type `wrong_value`, note: wrong_value
- FN B46 U033 Qwen3-235B (no_retrieval): rules ``, error_type `quantifier_or_frequency`, note: quantifier_or_frequency
- FN B51 U057 Nemotron-3-Ultra-550B (delete_cited): rules ``, error_type `superlative_or_comparison`, note: superlative_or_comparison
- FN B02 U093 Nemotron-550B +reasoning (reasoning): rules ``, error_type `wrong_value`, note: median ~97µs는 근거에 없는 계산값
- FP B39 U021 Llama-3.3-70B (delete_cited): rules `significance_claim+superlative_error`, error_type ``, note: 
- FP B61 U024 Llama-3.3-70B (delete_cited): rules `superlative_error`, error_type ``, note: 

## Combined 65 items

- Task B first labels + unseen second labels: TP 36, FP 3, FN 4, TN 22; acc 58/65 = 89.2%, kappa 0.77.
- Task B second labels + unseen second labels: TP 34, FP 5, FN 11, TN 15; acc 49/65 = 75.4%, kappa 0.47.

## Reader evaluation of 28 repaired/original pairs

| Category | n | Faithful R/O/Tie (p) | Readable R/O/Tie (p) | Decision R/O/Tie (p) | Issue R/O/Both/None |
|---|---:|---|---|---|---|
| All pairs | 28 | 16/12/0 (0.572) | 15/13/0 (0.851) | 16/12/0 (0.572) | 12/15/0/1 |
| Natural clean repair | 14 | 10/4/0 (0.180) | 10/4/0 (0.180) | 10/4/0 (0.180) | 4/10/0/0 |
| Natural awkward repair | 5 | 3/2/0 (1.000) | 4/1/0 (0.375) | 3/2/0 (1.000) | 2/3/0/0 |
| Natural over-correction | 3 | 2/1/0 (1.000) | 0/3/0 (0.250) | 2/1/0 (1.000) | 1/2/0/0 |
| Benchmark over-correction | 6 | 1/5/0 (0.219) | 1/5/0 (0.219) | 1/5/0 (0.219) | 5/0/0/1 |

Pair-level detail:

| pair | category | original side | faithful | readable | decision | issue | note |
|---|---|---|---|---|---|---|---|
| P01 | natural_clean_repair | B | Repaired | Repaired | Repaired | Original | B range max를 126.36으로 잘못 (실제 183.217) |
| P02 | natural_clean_repair | A | Repaired | Repaired | Repaired | Original | A의 'consistently confirm' 약간 과장; B가 더 절제됨 |
| P03 | benchmark_overcorrection | A | Original | Original | Original | Repaired | B: 'among in 0 of 10 blocks' 비문 + 의미 왜곡 |
| P04 | natural_clean_repair | A | Repaired | Repaired | Repaired | Original | A 'frequently' 과장; B가 'in 5 of 10'으로 정확 |
| P05 | natural_awkward_repair | B | Original | Repaired | Original | Repaired | A range 비교 시 s50000_aone min을 무시하고 'all well below the the s50000_aone range from 85...' 오류; B가 수정 |
| P06 | natural_overcorrection | A | Repaired | Original | Repaired | Original | A 'consistently show' 약간 과장 |
| P07 | natural_clean_repair | B | Repaired | Repaired | Repaired | Original | B: '132.9413 ms' 단위 오류 + 'across all retrieval runs' 과장 |
| P08 | natural_clean_repair | B | Repaired | Repaired | Repaired | Original | B 'substantially' / 'consistently' 약간 과장 |
| P09 | natural_clean_repair | B | Repaired | Repaired | Repaired | Original | B: '132.94 ms' 단위 오류 |
| P10 | benchmark_overcorrection | B | Repaired | Repaired | Repaired | None | 둘 다 사실 대체로 정확하고 유사 |
| P11 | natural_clean_repair | A | Original | Original | Original | Repaired | B에 어색한 표현 또는 오류 추정 |
| P12 | natural_clean_repair | A | Repaired | Repaired | Repaired | Original | A 과장 가능성 |
| P13 | natural_awkward_repair | A | Original | Original | Original | Repaired | B 비문 추정 |
| P14 | natural_awkward_repair | B | Repaired | Repaired | Repaired | Original | B 'consistently' 추가 + min 값을 82.488로 잘못 (해당 evidence의 training은 132.9413이 s1000000_aone이 아님, swapped evidence) |
| P15 | natural_clean_repair | A | Repaired | Repaired | Repaired | Original | A 'substantially' unsupported significance |
| P16 | natural_clean_repair | B | Original | Repaired | Original | Repaired | A 'verify' 등 약간 다름 |
| P17 | natural_clean_repair | B | Repaired | Repaired | Repaired | Original | B 'consistently' 추가 과장 |
| P18 | benchmark_overcorrection | A | Original | Original | Original | Repaired | B: 'measured-latency configuration' 어색하고 의미 모호 |
| P19 | natural_clean_repair | A | Original | Original | Original | Repaired | B range 오류 |
| P20 | natural_overcorrection | B | Original | Original | Original | Repaired | A truncated + 'consistently' |
| P21 | benchmark_overcorrection | A | Original | Original | Original | Repaired | B: 'among in 0 of 10 blocks' 비문 |
| P22 | natural_clean_repair | B | Original | Original | Original | Repaired | A 'well below the other WL' truncated 어색 |
| P23 | benchmark_overcorrection | A | Original | Original | Original | Repaired | B: 'among in 0 of 10 blocks' 비문 |
| P24 | natural_clean_repair | A | Repaired | Original | Repaired | Original | A 'significantly reducing' unsupported |
| P25 | benchmark_overcorrection | A | Original | Original | Original | Repaired | B: 'among in 0 of 5 blocks' 비문 |
| P26 | natural_awkward_repair | B | Repaired | Repaired | Repaired | Original | B 'has the lowest mean' — 실제 sync_off_wal이 더 낮음 (허용 config인데도) |
| P27 | natural_awkward_repair | B | Repaired | Repaired | Repaired | Original | B 'consistently' / 'Across all' 과장; A는 'in 8 of 10' 정확 |
| P28 | natural_overcorrection | A | Repaired | Original | Repaired | Original | A 'consistently show' 과장 |
