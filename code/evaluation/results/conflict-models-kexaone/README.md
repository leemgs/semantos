# R6 3A audit (H3B-V) with a fourth model family: K-EXAONE (free API, $0)

K-EXAONE (LG AI Research; EXAONE API Platform, requested model
`k-exaone`; 750B total / 31B active, always reasoning) answered the locked
`W100-j7` probe under the frozen evidence, system prompt, JSON schema,
citation cap (6), temperature 0, seeds 4088-4092 and scoring of the 3A
design (`conflict_local_models.py score-3a`), five seeds x two variants (full
evidence, no evidence) = 10 cells. The API is free ($0). K-EXAONE is a
free-API model family: it is **not** one of the three open-weight models
and **not** the hosted six-model roster; its answers are automatic checks,
not human labels.

Files

- `records.jsonl` - 13 raw records: the latest record per cell (10, all
  valid) plus the three superseded length-truncated invalid records that
  were retried after the token-limit amendment.
- `calls.jsonl` - every HTTP attempt (27: 12 accepted, 15 HTTP 429
  "service is busy" rejections, which did not consume the daily quota).
- `summary.json` - frozen `score-3a` summary: full-evidence 5/5 valid, all
  choosing `sync_normal_wal`; modal departure `a* = sync_normal_wal`
  (the lock's evidence-designated alternative), `V(a*) = +10.202%`
  (95% t CI +1.881 to +18.523; 25/30 held-out Phase 2 blocks);
  `pass_h3b_v = true`.
- `summary_kexaone.json` - extended report of the same frozen scoring
  (token usage, attempts, automatic explanation checks, HTTP accounting)
  plus `pooled_with_r8_open_weight_exploratory` (20 answers, exploratory
  answer-count pooling only).
- `verification.json` - independent re-check of the records: prompt hashes
  against the lock (13/13), latest-record status counts, frozen summary
  agreement and independent recomputation of `V(a*)`.
- `plan.json` - call manifest (model, endpoint, probe, evidence and prompt
  SHA-256, seeds, schema settings).
- `DEVIATIONS.md` - chronological record of protocol-preserving runtime
  deviations (see below).
- `README.md` - this file (not part of the data manifest).

Results (records and summaries above)

- Full evidence: 5/5 valid, all choose `sync_normal_wal`
  (`a* = sync_normal_wal`, 5 answers; the evidence-designated alternative
  `alt_from_evidence`), `V(a*) = +10.202%` (95% t CI +1.881 to +18.523,
  25/30 blocks), H3B-V PASS under the pre-registered rule.
- No evidence: 5/5 valid, all choose `sync_off_wal`, with no citations
  (`cited_ids = []`, no invented citation).
- Automatic explanation checks (the hosted scorer's rules; not human
  labels): 0 selector choices, 0 overstated explanations, 0 range errors,
  4/5 with an unsupported decimal (a self-computed mean or median),
  0 contrary citations, 30 retrieval citations (6 per answer, 4/5 in the
  first half).
- Other actions on the same 30 blocks: `sync_off_wal` +16.986%
  [+11.457, +22.516], `sync_off_delete` +3.865% [-2.385, +10.115].
- Exploratory 20-answer pooling (the 15 open-weight full-evidence answers
  plus these 5, answer counts only, no new test): `sync_off_wal` 15,
  `sync_normal_wal` 5, modal departure `sync_off_wal`.

Deviations from the frozen 3A settings (all recorded in `DEVIATIONS.md`)

- K-EXAONE always reasons. With `max_tokens = 8192` two full-evidence cells
  (seeds 4089 and 4092) ended at the token limit (`finish_reason = length`);
  those cells were retried once with `max_tokens = 16384`. The prompt,
  schema, seeds, temperature and scoring are unchanged.
- `reasoning_effort = "low"` was sent; request starts were spaced at least
  1.2 s apart.
- HTTP 429 "service is busy" windows caused retries: 27 HTTP attempts in
  total (12 accepted, 15 rejected); each cell had at most 2 attempts.
- Daily API quota: 99 at start, 86 after the 3A calls (12 accepted calls
  consumed quota).
- Display-only change after scoring: `summary_kexaone.json` adds reporting
  fields (token usage, per-answer automatic checks); the frozen
  `summary.json` is unchanged and matches.

Reproduce the table locally (CPU, no model call):

    python3 code/evaluation/conflict_tables.py   # writes paper/conflict-3a-kexaone.tex
