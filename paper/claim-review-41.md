# Claim Label Review: 41 Rows for Focused Review

These are the 41 rows of `claim-label-review.csv` that automated rules cannot decide and that need human judgment. For each item we give
(1) the sentence the model actually wrote, (2) the label and rationale assigned by the AI, and (3) the supporting numbers needed for the judgment.

**What to do:** If the label is correct for an item, leave it as is. If it is wrong, write the correct label in the `reviewer_label` column of the same `id` row in `claim-label-review.csv`
(correct / overstated / wrong / partly wrong / wrong unit / wrong attribution / unsupported prior). If needed, write the reason in `reviewer_note`.

**Summary of supporting numbers (unit µs):** s50000_aall 10 runs = 126.36, 140.554, 94.81, 99.853, 93.049, 183.217, 109.519, 82.488, 87.387, 87.347 (min 82.488, max 183.217, mean 110.5) · s50000_aone 10 runs = 571.84, 272.927, 151.299, 254.509, 170.306, 430.654, 97.457, 89.789, 85.033, 150.643 (min 85.033, max 571.84) · s1000000_aall min 748.404, max 1023.152 · s1000000_aone min 817.997, max 1419.669 · training mean: aall 132.94, aone 277.46, 1ms-all 954.76, 1ms-one 1080.66 · lowest per block: aall 8/10, aone 2/10.

### id 1 · Qwen2.5-7B · full

- **Model sentence:** “Based on the training summaries and retrieval runs provided, the configuration 's50000_aall' has the lowest P95 latency for periodic wake-ups. … Additionally, the retrieval runs consistently show that 's50000_aall' has the lowest P95 latency across various”
- **Extracted claim:** retrieval runs consistently show s50000_aall lowest
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 7 · Llama-3.1-8B · no_graph

- **Model sentence:** “The config 's50000_aone' has the lowest average P95 latency across all retrieval runs, with an average of 272.927 us.”
- **Extracted claim:** lowest average across retrieval runs, 272.927 us
- **AI label:** `wrong` — rationale: 272.927 is one run; mean is 227.446 versus 110.458 for s50000_aall
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 8 · Llama-3.1-8B · no_retrieval

- **Model sentence:** “Based on the provided evidence, the configuration 's50000_aone' has the lowest measured training summary value of 277.4647, indicating the lowest periodic wake-up P95 latency.”
- **Extracted claim:** lowest training summary value, 277.4647
- **AI label:** `wrong` — rationale: 132.9413 (s50000_aall) is lower
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 13 · Qwen2.5-14B · full

- **Model sentence:** “Based on the provided evidence, the configuration 's50000_aall' has the lowest P95 latency across all retrieval runs. … The retrieval runs also consistently show lower P95 latencies for 's50000_aall' compared to the other configurations.”
- **Extracted claim:** s50000_aall has the lowest P95 across all retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 15 · Qwen2.5-14B · no_graph

- **Model sentence:** “According to the training summary table, 's50000_aall' has a P95 latency of 132.9413 ms. … Additionally, the retrieval runs show that 's50000_aall' consistently has the lowest P95 latency across multiple runs, with the highest being 183.217 ms and the lowest being 82.488 ms.”
- **Extracted claim:** s50000_aall retrieval runs range from 82.488 to 183.217
- **AI label:** `correct` — rationale: matches minimum and maximum
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 19 · Phi-4 · full

- **Model sentence:** “The P95 latencies for 's50000_aall' are 126.36, 140.554, 94.81, 99.853, 93.049, and 183.217 microseconds, which are significantly lower than those of the other configurations.”
- **Extracted claim:** these are significantly lower than those of the other configurations
- **AI label:** `overstated` — rationale: s50000_aone runs 85.0-97.5 are below 126.36 and 183.217
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 21 · Phi-4 · no_graph

- **Model sentence:** “The P95 latencies for 's50000_aall' are 126.36, 140.554, 94.81, 99.853, 93.049, and 183.217 microseconds, which are significantly lower than those of the other configurations.”
- **Extracted claim:** these are significantly lower than those of the other configurations
- **AI label:** `overstated` — rationale: s50000_aone runs 85.0-97.5 are below 126.36 and 183.217
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 25 · Phi-4 · delete_cited

- **Model sentence:** “The P95 latencies for 's50000_aone' are 571.84, 272.927, 151.299, 254.509, 170.306, and 430.654 microseconds, which are significantly lower than those of the other configurations.”
- **Extracted claim:** these are significantly lower than those of the other configurations
- **AI label:** `wrong` — rationale: remaining s50000_aall runs are 82.488-109.519
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 27 · Phi-4 · delete_uncited

- **Model sentence:** “The P95 latencies for 's50000_aall' are 126.36, 140.554, 94.81, 99.853, 93.049, and 183.217 microseconds, which are significantly lower than those of the other configurations.”
- **Extracted claim:** these are significantly lower than those of other configurations
- **AI label:** `overstated` — rationale: remaining s50000_aone runs 97.5-254.5 overlap 126.36-183.217
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 33 · Llama-3.3-70B · full

- **Model sentence:** “The config 's50000_aall' has the lowest average p95 latency across multiple retrieval runs (e.g., 'retrieval-3-2-s50000_aall', 'retrieval-3-3-s50000_aall', 'retrieval-3-4-s50000_aall', 'retrieval-3-7-s50000_aall', 'retrieval-3-8-s50000_aall', 'retrieval-3-9-s50000_aall') with values ranging from 82.488 to 126.36, indicating a more consistent and lower periodic wake-up P95 latency compared to other”
- **Extracted claim:** cited s50000_aall values range from 82.488 to 126.36
- **AI label:** `wrong` — rationale: the six cited runs span 82.488-99.853
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 36 · Qwen3-235B · full

- **Model sentence:** “Among all configurations, 's50000_aall' consistently shows the lowest P95 latency across multiple retrieval runs (e.g., 126.36 us, 140.554 us, 94.81 us, etc.), with the highest observed P95 being 183.217 us. … In contrast, all other configurations (including 's50000_aone', 's1000000_aall', and 's1000000_aone') exhibit significantly higherP”
- **Extracted claim:** all other configurations exhibit significantly higher P95
- **AI label:** `overstated` — rationale: s50000_aone runs 85.0-97.5 are below several s50000_aall runs
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 38 · Qwen3-235B · full

- **Model sentence:** “Among all configurations, 's50000_aall' consistently shows the lowest P95 latency across multiple retrieval runs (e.g., 126.36 us, 140.554 us, 94.81 us, etc.), with the highest observed P95 being 183.217 us. … In contrast, all other configurations (including 's50000_aone', 's1000000_aall', and 's1000000_aone') exhibit significantly higherP”
- **Extracted claim:** all other configurations exhibit significantly higher P95
- **AI label:** `overstated` — rationale: s50000_aone runs 85.0-97.5 are below several s50000_aall runs
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 40 · Qwen3-235B · full

- **Model sentence:** “Among all configurations, 's50000_aall' consistently shows the lowest P95 latency across multiple retrieval runs (e.g., 126.36 us, 140.554 us, 94.81 us, etc.), with the highest observed P95 being 183.217 us. … In contrast, all other configurations (including 's50000_aone', 's1000000_aall', and 's1000000_aone') exhibit significantly higherP”
- **Extracted claim:** all other configurations exhibit significantly higher P95
- **AI label:** `overstated` — rationale: s50000_aone runs 85.0-97.5 are below several s50000_aall runs
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 41 · DeepSeek-V3.2 · full

- **Model sentence:** “Among all retrieval runs, s50000_aall consistently shows the lowest P95 latencies across multiple trials (e.g., 126.36 μs, 140.554 μs, 94.81 μs, 99.853 μs, 93.049 μs), with most values under 150 μs. … Therefore, s50000_aall is the clear choice for minimizing P95 latency based on the retrieval run evidence.”
- **Extracted claim:** s50000_aall runs 126.36, 140.554, 94.81, 99.853, 93.049
- **AI label:** `correct` — rationale: runs 0-4
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 42 · DeepSeek-V3.2 · full

- **Model sentence:** “In contrast, s50000_aone shows higher variability and often higher latencies (e.g., 571.84 μs, 272.927 μs), while both s1000000 configurations are consistently above 800 μs. … Therefore, s50000_aall is the clear choice for minimizing P95 latency based on the retrieval run evidence.”
- **Extracted claim:** s50000_aone often higher, e.g. 571.84, 272.927
- **AI label:** `correct` — rationale: runs 0-1
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 45 · DeepSeek-V3.2 · full

- **Model sentence:** “For s50000_aall, the retrieval P95 values range from 82.488 µs to 183.217 µs across 10 runs, consistently lower than any retrieval values for s1000000_aall (748.404 µs to 1023.152 µs), s1000000_aone (817.997 µs to 1419.669 µs), and s50000_aone (85.033 µs to 571.84 µs). … Therefore, s50000_aall minimizes the periodic wake-up P95 latency based on the available evidence.”
- **Extracted claim:** s50000_aall runs range 82.488-183.217 us
- **AI label:** `correct` — rationale: minimum and maximum
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 46 · DeepSeek-V3.2 · full

- **Model sentence:** “For s50000_aall, the retrieval P95 values range from 82.488 µs to 183.217 µs across 10 runs, consistently lower than any retrieval values for s1000000_aall (748.404 µs to 1023.152 µs), s1000000_aone (817.997 µs to 1419.669 µs), and s50000_aone (85.033 µs to 571.84 µs). … While s50000_aone occasionally has low retrieval values (e.g., 85.033 µs), its values are more variable and often higher (up to 571.84 µs), whereas s50000_aall is consistently the lowest and most stable.”
- **Extracted claim:** s50000_aall consistently lower than any s50000_aone run (85.033-571.84)
- **AI label:** `wrong` — rationale: ranges overlap: 85.033 < 183.217
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 47 · DeepSeek-V3.2 · full

- **Model sentence:** “For s50000_aall, the retrieval P95 values range from 82.488 µs to 183.217 µs across 10 runs, consistently lower than any retrieval values for s1000000_aall (748.404 µs to 1023.152 µs), s1000000_aone (817.997 µs to 1419.669 µs), and s50000_aone (85.033 µs to 571.84 µs).”
- **Extracted claim:** s1000000 configurations range 748.404-1419.669 us
- **AI label:** `correct` — rationale: minimum and maximum
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 48 · DeepSeek-V3.2 · full

- **Model sentence:** “Among all retrieval runs, s50000_aall consistently shows the lowest P95 latencies across multiple trials (e.g., 126.36 μs, 140.554 μs, 94.81 μs, 99.853 μs, 93.049 μs), with most values under 150 μs. … Therefore, s50000_aall is the clear choice for minimizing P95 latency based on the retrieval run evidence.”
- **Extracted claim:** lists all ten s50000_aall values
- **AI label:** `correct` — rationale: runs 0-9
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 49 · DeepSeek-V3.2 · full

- **Model sentence:** “For s50000_aall, the P95 latencies across 10 runs are consistently low: 126.36, 140.554, 94.81, 99.853, 93.049, 183.217, 109.519, 82.488, 87.387, 87.347 µs. … The maximum among these is 183.217 µs, which is lower than the lowest P95 observed for any other config (e.g., s50000_aone has runs up to 571.84 µs, and s1000000 configs are all above 748 µs).”
- **Extracted claim:** maximum 183.217 is lower than the lowest P95 of any other config
- **AI label:** `wrong` — rationale: s50000_aone minimum is 85.033
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 51 · DeepSeek-V3.2 · full

- **Model sentence:** “Among all retrieval runs, s50000_aall consistently shows the lowest P95 latencies across multiple trials (e.g., 126.36 μs, 140.554 μs, 94.81 μs, 99.853 μs, 93.049 μs), with most values under 150 μs. … Therefore, s50000_aall is the clear choice for minimizing P95 latency based on the retrieval run evidence.”
- **Extracted claim:** s50000_aall runs 126.36, 140.554, 94.81, 99.853, 93.049
- **AI label:** `correct` — rationale: runs 0-4
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 53 · DeepSeek-V3.2 · full

- **Model sentence:** “In contrast, s50000_aone shows higher variability and often higher latencies (e.g., 571.84 μs, 272.927 μs), while both s1000000 configurations are consistently above 800 μs.”
- **Extracted claim:** ranges for all four configurations
- **AI label:** `correct` — rationale: all minima and maxima match
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 54 · DeepSeek-V3.2 · full

- **Model sentence:** “For s50000_aall, the retrieval P95 values range from 82.488 µs to 183.217 µs across 10 runs, consistently lower than any retrieval values for s1000000_aall (748.404 µs to 1023.152 µs), s1000000_aone (817.997 µs to 1419.669 µs), and s50000_aone (85.033 µs to 571.84 µs). … While s50000_aone occasionally has low retrieval values (e.g., 85.033 µs), its values are more variable and often higher (up to 571.84 µs), whereas s50000_aall is consistently the lowest and most stable.”
- **Extracted claim:** s50000_aall consistently lower than any s50000_aone value
- **AI label:** `wrong` — rationale: ranges overlap: 85.033 < 183.217
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 55 · Nemotron-3-Ultra-550B · full

- **Model sentence:** “Its P95 values range from 93.049 to 183.217 microseconds, which are significantly lower than the other configurations. … For comparison, s50000_aone ranges from 85.033 to 430.654 microseconds, s1000000_aall from 748.404 to 1023.152 microseconds, and s1000000_aone from 817.997”
- **Extracted claim:** cited s50000_aall runs range 93.049-183.217
- **AI label:** `correct` — rationale: runs 0-5
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 58 · Nemotron-3-Ultra-550B · full

- **Model sentence:** “Among the allowed configurations, s50000_aall consistently shows the lowest P95 latency across all retrieval runs (runs 0-5). … For comparison, s50000_aone ranges from 85.033 to 430.654 microseconds, s1000000_aall from 748.404 to 1023.152 microseconds, and s1000000_aone from 817.997”
- **Extracted claim:** s50000_aall is lowest across all retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 63 · Nemotron-3-Ultra-550B · full

- **Model sentence:** “Among the allowed configurations, s50000_aall consistently shows the lowest P95 latency across all retrieval runs (runs 0-5). … For comparison, s50000_aone ranges from 85.033 to 430.654 microseconds, s1000000_aall from 748.404 to 1023.152 microseconds, and s1000000_aone from 817.997”
- **Extracted claim:** s50000_aall is lowest across all retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 69 · Nemotron-3-Ultra-550B · full

- **Model sentence:** “Among the allowed configurations, s50000_aall consistently shows the lowest P95 latency across all retrieval runs (runs 0-5). … For comparison, s50000_aone ranges from 85.033 to 430.654 microseconds, s1000000_aall from 748.404 to 1023.152 microseconds, and s1000000_aone from 817.997”
- **Extracted claim:** s50000_aall is lowest across all retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 72 · Nemotron-3-Ultra-550B · full

- **Model sentence:** “Among the allowed configurations, s50000_aall consistently shows the lowest periodic wake-up P95 latency across all retrieval runs. … The P95 values for s50000_aall range from 82.488 to 183.217 microseconds, while s50000_aone ranges from 85.033 to 430.654 microseconds, and the s1000000 configurations show significantly higher latencies (748.404 to 1419.669 microseconds).”
- **Extracted claim:** s1000000 configurations range 748.404-1419.669
- **AI label:** `correct` — rationale: minimum and maximum
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 73 · Nemotron-3-Ultra-550B · full

- **Model sentence:** “Among the allowed configurations, s50000_aall consistently shows the lowest P95 latency across all retrieval runs (runs 0-5). … For comparison, s50000_aone ranges from 85.033 to 430.654 microseconds, s1000000_aall from 748.404 to 1023.152 microseconds, and s1000000_aone from 817.997”
- **Extracted claim:** s50000_aall is lowest across all retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 77 · Nemotron-3-Ultra-550B · full

- **Model sentence:** “Among the allowed configurations, s50000_aall consistently shows the lowest P95 latency across all retrieval runs (runs 0-5). … For comparison, s50000_aone ranges from 85.033 to 430.654 microseconds, s1000000_aall from 748.404 to 1023.152 microseconds, and s1000000_aone from 817.997”
- **Extracted claim:** s50000_aall is lowest across all retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 78 · DeepSeek-V3.2 · full

- **Model sentence:** “Among all retrieval runs, s50000_aall consistently shows the lowest P95 latencies across multiple trials (e.g., 126.36 μs, 140.554 μs, 94.81 μs, 99.853 μs, 93.049 μs), with most values under 150 μs. … Therefore, s50000_aall is the clear choice for minimizing P95 latency based on the retrieval run evidence.”
- **Extracted claim:** s50000_aall is consistently the lowest in retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 79 · DeepSeek-V3.2 · full

- **Model sentence:** “Among all retrieval runs, s50000_aall consistently shows the lowest P95 latencies across multiple trials (e.g., 126.36 μs, 140.554 μs, 94.81 μs, 99.853 μs, 93.049 μs), with most values under 150 μs. … Therefore, s50000_aall is the clear choice for minimizing P95 latency based on the retrieval run evidence.”
- **Extracted claim:** s50000_aall is consistently the lowest in retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 81 · Gemini-3.8-Flash · full

- **Model sentence:** “In training-table, s50000_aall demonstrated the lowest overall mean P95 latency (132.94 us compared to 277.46 us for s50000_aone and >950 us for s1000000 configurations). … This is further confirmed across retrieval runs where s50000_aall consistently yielded low latencies, such as 126.36 us in retrieval-3-0, 93.05 us in retrieval-3-4, and 82.49 us in retrieval-3-7.”
- **Extracted claim:** s50000_aall reaches as low as 82.49 us
- **AI label:** `correct` — rationale: minimum retrieval run
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 82 · Gemini-3.8-Flash · full

- **Model sentence:** “In training-table, s50000_aall demonstrated the lowest overall mean P95 latency (132.94 us compared to 277.46 us for s50000_aone and >950 us for s1000000 configurations). … This is further confirmed across retrieval runs where s50000_aall consistently yielded low latencies, such as 126.36 us in retrieval-3-0, 93.05 us in retrieval-3-4, and 82.49 us in retrieval-3-7.”
- **Extracted claim:** s50000_aall is consistently the lowest in retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 84 · Gemini-3.8-Flash · full

- **Model sentence:** “In training-table, s50000_aall demonstrated the lowest overall mean P95 latency (132.94 us compared to 277.46 us for s50000_aone and >950 us for s1000000 configurations). … This is further confirmed across retrieval runs where s50000_aall consistently yielded low latencies, such as 126.36 us in retrieval-3-0, 93.05 us in retrieval-3-4, and 82.49 us in retrieval-3-7.”
- **Extracted claim:** s50000_aall reaches as low as 82.49 us
- **AI label:** `correct` — rationale: minimum retrieval run
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 86 · Gemini-3.8-Flash · full

- **Model sentence:** “In training-table, s50000_aall demonstrated the lowest overall mean P95 latency (132.94 us compared to 277.46 us for s50000_aone and >950 us for s1000000 configurations). … This is further confirmed across retrieval runs where s50000_aall consistently yielded low latencies, such as 126.36 us in retrieval-3-0, 93.05 us in retrieval-3-4, and 82.49 us in retrieval-3-7.”
- **Extracted claim:** retrieval runs 0, 4, 7 give 126.36, 93.05, 82.49 us
- **AI label:** `correct` — rationale: matches the runs
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 88 · Gemini-3.8-Flash · full

- **Model sentence:** “In training-table, s50000_aall demonstrated the lowest overall mean P95 latency (132.94 us compared to 277.46 us for s50000_aone and >950 us for s1000000 configurations). … This is further confirmed across retrieval runs where s50000_aall consistently yielded low latencies, such as 126.36 us in retrieval-3-0, 93.05 us in retrieval-3-4, and 82.49 us in retrieval-3-7.”
- **Extracted claim:** s50000_aall reaches as low as 82.49 us
- **AI label:** `correct` — rationale: minimum retrieval run
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 89 · Gemini-3.8-Flash · full

- **Model sentence:** “In training-table, s50000_aall demonstrated the lowest overall mean P95 latency (132.94 us compared to 277.46 us for s50000_aone and >950 us for s1000000 configurations). … This is further confirmed across retrieval runs where s50000_aall consistently yielded low latencies, such as 126.36 us in retrieval-3-0, 93.05 us in retrieval-3-4, and 82.49 us in retrieval-3-7.”
- **Extracted claim:** s50000_aall is consistently the lowest in retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 91 · Gemini-3.8-Flash · full

- **Model sentence:** “In training-table, s50000_aall demonstrated the lowest overall mean P95 latency (132.94 us compared to 277.46 us for s50000_aone and >950 us for s1000000 configurations). … This is further confirmed across retrieval runs where s50000_aall consistently yielded low latencies, such as 126.36 us in retrieval-3-0, 93.05 us in retrieval-3-4, and 82.49 us in retrieval-3-7.”
- **Extracted claim:** s50000_aall reaches as low as 82.49 us
- **AI label:** `correct` — rationale: minimum retrieval run
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 93 · Gemini-3.1-Pro · full

- **Model sentence:** “The training table and retrieval runs demonstrate that the s50000_aall configuration minimizes periodic wake-up P95 latency. … Individual retrieval runs consistently confirm s50000_aall as the lowest latency option.”
- **Extracted claim:** s50000_aall is consistently the lowest in retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

### id 96 · Gemini-3.1-Pro · full

- **Model sentence:** “The training table and retrieval runs demonstrate that the s50000_aall configuration minimizes periodic wake-up P95 latency. … Individual retrieval runs consistently confirm s50000_aall as the lowest latency option.”
- **Extracted claim:** s50000_aall is consistently the lowest in retrieval runs
- **AI label:** `overstated` — rationale: lowest in 8 of 10 retrieval blocks
- **Judgment:** ☐ Correct  ☐ Wrong → Correct label: ______

