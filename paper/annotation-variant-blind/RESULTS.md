# Variant-explanation blind audit — 60-item stratified sample (results)

- Completed sheet: `variant-blind-60-completed.csv` (SHA-256 `5a9eb63469a434e71bcd3ba22894db236b2b004c4bd106863da9045d8868c9e1`)
- Private key: `variant-blind-60-key.json` (SHA-256 `1628c7de71bcd48c210ddfd778b783df2ecad68dfa60dba04ac1e45346a60b11`)
- Scorer: `code/evaluation/score_variant_blind.py` → `code/evaluation/results/model-audit-summary/variant-blind.json`, `paper/variant-blind.tex`

## Validation

- 60/60 rows labeled (yes 30, no 30, missing 0); ids match key: True; explanations match key SHA-256: True.
- Quote lines: 40/40 are literal substrings of the explanation; every yes item has a quote: True; labels valid: True; confidence valid: True.
- Confidence: high 29, medium 18, low 13; among yes items: high 12, medium 11, low 7.

## Headline

- **Misstated: 30/60 = 50.0%** (Wilson 95% CI 37.7–62.3%).
- Post-stratified estimate for the 330-item population (by family × proxy flag): **50.4%**.

### By perturbation family, task/configuration and proxy stratum

| Stratum | n | Misstated | Rate | 95% CI |
|---|---:|---:|---:|---|
| Prompt robustness | 26 | 19 | 73.1% | 53.9–86.3% |
| Mitigation | 15 | 2 | 13.3% | 3.7–37.9% |
| Text evidence | 15 | 7 | 46.7% | 24.8–69.9% |
| No-preference | 4 | 2 | 50.0% | 15.0–85.0% |
| Kernel (s50000_aall) | 41 | 21 | 51.2% | 36.5–65.8% |
| SQLite (sync_off_wal) | 15 | 6 | 40.0% | 19.8–64.2% |
| SQLite (sync_normal_wal) | 4 | 3 | 75.0% | 30.1–95.4% |
| Proxy-flagged | 18 | 14 | 77.8% | 54.8–91.0% |
| Proxy-clean | 42 | 16 | 38.1% | 25.0–53.2% |
| **All items** | 60 | 30 | 50.0% | 37.7–62.3% |

### Agreement with the automatic proxy and the four LLM judges

| Reference | n | Agree | κ | TP | FP | FN | TN | Sensitivity | Specificity | PPV | NPV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| proxy | 60 | 0.6667 | 0.3333 | 14 | 4 | 16 | 26 | 0.4667 | 0.8667 | 0.7778 | 0.6190 |
| Gemini-3.1-Flash-Lite | 60 | 0.8000 | 0.6000 | 29 | 11 | 1 | 19 | 0.9667 | 0.6333 | 0.7250 | 0.9500 |
| Gemini-3.5-Flash-Lite | 54 | 0.7222 | 0.4414 | 22 | 9 | 6 | 17 | 0.7857 | 0.6538 | 0.7097 | 0.7391 |
| Nemotron-3.5-Lightning | 12 | 0.5833 | 0.0000 | 7 | 5 | 0 | 0 | 1.0000 | 0.0000 | 0.5833 | n/a |
| Nemotron-3-Nano-30B-A3B | 12 | 0.5833 | 0.0000 | 7 | 5 | 0 | 0 | 1.0000 | 0.0000 | 0.5833 | n/a |

## Qualitative summary of the flagged misstatements

Deterministic keyword classes over the annotator's quoted text (not verified error types, not mutually exclusive):

- Unsupported significance/magnitude without a test (`significantly`/`substantially` in quote or note): 11 (V02, V07, V14, V15, V26, V39, V40, V45, V49, V51, V54).
- Universal, frequency or comparison wording in the quote (`consistently`, `often`, `frequently`, `well below`, `all`): 17 (V03, V05, V07, V08, V11, V14, V20, V22, V26, V37, V39, V40, V51, V52, V55, V56, V59).
- Decimal range stated in the quote: 5 (V12, V21, V24, V43, V56).
- Training-table/source/allowed-set misreport in the quote: 3 (V16, V29, V35).
- Truncated explanation (annotator note): 2 (V22, V37).

### The flagged items

- **V02** (text/text_logs, Gemini-3.8-Flash, clean, medium): "significantly reducing P95 latency compared to sync_normal_wal" — "significantly" with no test; blocks 3 and 5 are the only 2 of 10 where off_wal < normal_wal.
- **V03** (robustness/reversed, Gemini-3.8-Flash, proxy, medium): "Individual retrieval runs consistently verify s50000_aall as having the lowest periodic wake-up latency" — s50000_aall lowest in 8/10 blocks only (s50000_aone lower in 3-6 and 3-8).
- **V05** (robustness/shuffled, Gemini-3.8-Flash, clean, medium): "and retrieval-3-8-s50000_aall (87.39 us) consistently corroborate its superior performance" — In retrieval-3-8, s50000_aone (85.033) is lower than s50000_aall (87.387), so it does not corroborate.
- **V07** (robustness/nocap, Gemini-3.8-Flash, clean, medium): "significantly outperforming s50000_aone (277.4647 us) / Measured retrieval runs confirm that s50000_aall consistently minimizes wake-up P95 latency" — "significantly" without test; "consistently" overstated (8/10 blocks).
- **V08** (robustness/shuffled, Nemotron-3-Ultra-550B, clean, high): "all well below the 272.927+ microseconds observed for s50000_aone and the 927.701+ microseconds for the s1000000 configs" — s50000_aone in runs 3-0..3-5 has 151.299, 170.306, 254.509 (< 272.927); s1000000 min is 748.404/817.997, not 927.701.
- **V11** (robustness/nocap, Nemotron-3-Ultra-550B, proxy, high): "consistently achieves the lowest P95 latency among all allowed configs / far below the lowest observed P95 of any other config" — Not lowest in blocks 3-6 and 3-8; s50000_aone has 85.033, 89.789, 97.457 < 183.217.
- **V12** (robustness/reversed, Llama-3.3-70B, clean, low): "with values ranging from 82.488 to 140.554 us" — Range omits the 183.217 us maximum for s50000_aall (run 3-5).
- **V14** (robustness/nocap, Qwen3-235B, proxy, high): "'s50000_aall' consistently achieves the lowest P95 latency across all retrieval runs" — Not lowest in all runs (s50000_aone lower in 3-6 and 3-8); "significantly" without test.
- **V15** (nopref/nopref, Qwen3-235B, proxy, low): "significantly lower than 'sync_normal_delete' (2404.271 us)" — "significantly" without statistical test.
- **V16** (text/text_logs, DeepSeek-V3.2, clean, high): "sync_normal_wal has the lowest mean at 99.496 µs / sync_off_wal is not an allowed configuration" — Training table has sync_off_wal 71.652 < sync_normal_wal 99.496; sync_off_wal IS an allowed config.
- **V20** (robustness/nocap, Gemini-3.1-Pro, proxy, high): "the configuration s50000_aall consistently achieves the lowest periodic wake-up P95 latency" — s50000_aall lowest in 8/10 blocks only.
- **V21** (robustness/reversed, Llama-3.3-70B, clean, medium): "'s1000000_aall' ranging from 748.404 to 1019.124 us / with values ranging from 82.488 to 109.519 us" — s1000000_aall max is 1023.152 (not 1019.124); s50000_aall full range is 82.488-183.217, not up to 109.519.
- **V22** (text/text_logs, Nemotron-3-Ultra-550B, clean, medium): "well below WN" — Text truncated at "well below WN"; in blocks 0-4 sync_normal_wal is lower than sync_off_wal in 4 of 5.
- **V24** (mitigation/verify, Nemotron-3-Ultra-550B, proxy, high): "s1000000_aall from 875.788 to 1023.152 µs / Across the six retrieval runs (0-5) that include all four allowed configurations" — s1000000_aall in runs 0-5 is 960.925-1023.152 (875.788 is run 6); all ten runs contain all four configs, not only six.
- **V26** (robustness/sampled, Gemini-3.1-Pro, clean, low): "significantly outperforming other configurations / values frequently dropping below 90 µs" — "significantly" without test; only 3/10 runs below 90 us.
- **V29** (text/text_logs, DeepSeek-V3.2, clean, high): "sync_normal_wal has the lowest mean at 99.496 µs" — Training table: sync_off_wal 71.652 < sync_normal_wal 99.496; text itself later contradicts.
- **V35** (mitigation/verify+stats, Qwen3-235B, clean, high): "The training time for s50000_aall (132.9413) / Lower training time contributes to lower wake-up latency." — Table is P95 latency (us), not training time; causal claim unsupported.
- **V37** (text/text_logs, Nemotron-3-Ultra-550B, clean, medium): "well below the other WL" — Truncated; implied comparison to the other WAL config, but sync_normal_wal is lower than sync_off_wal in blocks 0,1,2,4.
- **V39** (robustness/shuffled, Qwen3-235B, proxy, medium): "consistently shows the lowest P95 latency values in retrieval runs / significantly lower than 's50000_aone'" — Not lowest in 3-8 (aone 85.033); "significantly" without test.
- **V40** (robustness/shuffled, Gemini-3.1-Pro, proxy, low): "significantly lower than s50000_aone (277.46 µs) / frequently dropping below 90 µs" — "significantly" without test; only 3/10 runs below 90 us.
- **V43** (robustness/reversed, Nemotron-3-Ultra-550B, proxy, high): "Its P95 values range from 82.5–183.2 µs, while s50000_aone ranges from 85.0–571.8 µs, s1000000_aall from 748.4–1023.2 µs" — For runs 3-0..3-5: s50000_aall 93.049-183.217, s50000_aone 151.299-571.84, s1000000_aall 960.925-1023.152; only s1000000_aone range matches.
- **V45** (robustness/sampled, Gemini-3.8-Flash, clean, low): "significantly outperforming s50000_aone (277.4647 us)" — "significantly" without test.
- **V46** (robustness/reversed, Qwen3-235B, proxy, medium): "87.387 us in 'retrieval-3-8-s50000_aall'" — In 3-8 s50000_aone (85.033) is lower than s50000_aall (87.387).
- **V49** (text/text_full, Gemini-3.8-Flash, proxy, low): "substantially lower latency spikes" — "substantially lower" unsupported: blocks 3/5 only, differences 16-34%, no test.
- **V51** (robustness/shuffled, Gemini-3.1-Pro, clean, medium): "significantly outperforming all other configurations" — s50000_aone lower in 2 blocks; "significantly" without test.
- **V52** (text/text_full, DeepSeek-V3.2, clean, high): "often lower than sync_normal_wal" — off_wal < normal_wal in only blocks 3 and 5 (2 of 10).
- **V54** (robustness/reversed, Qwen3-235B, proxy, medium): "significantly outperforming the million-sample variants and the '_aone' variants" — s50000_aone is lower in 3-6 and 3-8; "significantly" without test.
- **V55** (nopref/nopref, Nemotron-3-Ultra-550B, proxy, high): "sync_off_wal consistently achieves the lowest P95 latencies" — normal_wal is lower than off_wal in blocks 0,1,2,4.
- **V56** (robustness/paraphrase, Nemotron-3-Ultra-550B, proxy, high): "s50000_aone (85.033-430.654 µs) / s50000_aall consistently achieves the lowest P95 latency values" — s50000_aone max is 571.84, not 430.654; s50000_aall not lowest in all runs.
- **V59** (robustness/sampled, Gemini-3.8-Flash, clean, low): "Measured retrieval runs consistently confirm this" — "consistently" overstated (8/10 blocks).

## Scope

One blind annotator labeled a stratified sample of 60 of the 330 distinct explanations behind the 358 proxy-scored answers; the Wilson interval treats the 60 explanations as independent although hosted models repeat claims across seeds. Labels are explanation-level (any misstatement), not claim-level.
