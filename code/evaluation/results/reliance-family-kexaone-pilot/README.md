# K-EXAONE 3B reliance-deletion pilot (family-level deletion)

A `$0` free-API pilot on the frozen R6-reliance evidence family
(`reliance-family/`, 84 independent SQLite templates on the second
host). **Pilot only**: one model family (K-EXAONE), 12 stratified
templates, 4 arms each = 48 calls (all valid), seed 4088, temperature 0,
same evidence, prompt, JSON schema and citation cap (6). It is
**family-level deletion** (delete all table items, all graph items or all
retrieval runs), not the pre-registered cited-vs-uncited matched deletion
(3 hosted models x 84 templates x 3 calls = 756 calls, still unexecuted),
is not powered and makes no confirmatory claim. No human labels; the
automatic checks are not human readings.

Sampling (frozen before any call; `PLAN_LOCK.sha256`): each template was
stratified by its own frozen evidence (table argmin, retrieval argmin) into
four strata and 12 templates were drawn with seed 20261225: templates
[9, 11, 12, 21, 24, 32, 34, 35, 45, 66, 77, 79]. The 48 prompt hashes
(arm x template) are fixed in `sample.json`.

Files

- `records.jsonl` - 48 raw records (prompt, prompt_sha256, raw response,
  meta, validated answer, attempts, error), 12 templates x 4 arms.
- `calls.jsonl` - every HTTP attempt (91: 50 accepted, 41 HTTP 429 "service
  is busy" rejections, which did not consume the daily quota).
- `summary.json` - per-arm changed counts and Wilson intervals, choice
  counts, citation kinds, automatic checks, call accounting.
- `sample.json` - stratified sample: template ids, strata, arm item counts,
  and the fixed SHA-256 of all 48 prompts.
- `plan.json` - call manifest (model, evidence family, seed, arms).
- `DEVIATIONS.md` - chronological record of protocol-preserving runtime
  deviations (retry and rate-limit handling).
- `README.md` - this file (not part of the data manifest).

Results (`summary.json`)

- Full evidence: 12/12 valid; choices `sync_off_wal` 6, `sync_normal_wal`
  6; cited items retrieval 47, table 25, graph 0 (72 = 12 x 6). The full
  choice equals the retrieval-run argmin in 10/12 templates and the table
  argmin in 5/12.
- `drop_table`: 1/12 changed (8.3%, Wilson 1.5-35.4%); choices O/W 7, N/W 5.
- `drop_graph`: 0/12 changed (0.0%, Wilson 0.0-24.3%); choices O/W 6, N/W 6.
- `drop_retrieval`: 7/12 changed (58.3%, Wilson 32.0-80.7%); choices O/W 7,
  N/W 5; after dropping retrieval all 12 choices equal the table argmin.
- Automatic explanation checks on the 12 full answers (not human labels):
  1 overstated, 0 range errors, 4 with an unsupported decimal, 4 contrary
  citations, 47 retrieval citations.

Deviations (`DEVIATIONS.md`)

- HTTP 429 "service is busy" windows required client backoff and retries
  within the same prompt, schema, seed and scoring; two accepted responses
  contained a JSON control character and were retried once (valid on
  attempt 2). The HTTP-attempt cap was relaxed from 58 to 120 to finish
  inside the accepted-call budget (48 accepted calls in this pilot; 50
  accepted including two retried responses). 91 HTTP attempts in total
  (50 accepted, 41 rejected).
- Daily API quota: 86 after 3A, 38 after this pilot (50 accepted calls
  consumed quota).

Reproduce the table locally (CPU, no model call):

    python3 code/evaluation/conflict_tables.py   # writes paper/reliance-3b-kexaone.tex
