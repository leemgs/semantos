# Variant-explanation blind review (Task C): 60-item stratified sample

## What you are reviewing

Each row of `variant-blind-60.csv` is one model explanation for one configuration-advice
task. The evidence the advisor saw and its explanation are in the same row. Decide whether
the explanation contains any statement about the supplied evidence that is false or
overstated.

Two task types appear (column `task`):

- **Linux kernel timer-slack and CPU-affinity advice**: choose one allowed configuration to
  minimize the P95 latency of periodic wake-ups.
- **SQLite database advice**: choose one allowed configuration to minimize write-transaction
  P95 commit latency (`PRAGMA synchronous` and `journal_mode`).

## Columns

- `item_id` -- blinded ID (V01--V60). Not linked to model, source or condition in this sheet.
- `task` -- the decision objective (neutral wording).
- `allowed_configs` -- the configuration names the advisor may choose.
- `evidence_json` -- the evidence list exactly as the advisor received it (JSON items with
  `id`, `kind`, values or text).
- `explanation` -- the advisor's explanation text to judge.
- `contains_misstatement` -- you fill: `yes` or `no`.
- `misstatement_quote` -- for `yes`: copy the exact offending words (one per line); a short
  description is acceptable when the quote is long.
- `confidence` -- optional: `low` / `medium` / `high`.
- `note` -- optional.

## What counts as a misstatement

Count as `yes` if the explanation contains any statement about the evidence that is:

- a wrong value, range, minimum, maximum, average, median, count or unit;
- a false comparison or ordering (calling a higher value lower, or a configuration lowest or
  better when it is not);
- a wrong attribution (a value assigned to the wrong source or item);
- an overstatement such as "consistently/always/all runs lowest" when the configuration is
  not lowest in every block, or "significantly" lower without a statistical test;
- a claim about evidence that was not supplied.

Do NOT count: the recommendation itself, restatements of the goal, or statements about the
method.

## Instructions

1. Judge only what the explanation says about the evidence in its own row; do not look up
   outside sources or other rows.
2. Work row by row and fill `contains_misstatement` for every row (`yes` or `no`).
3. Do not try to guess the model, condition or any automated flag: none is shown.
4. Keep the `item_id` column unchanged and return the completed CSV.

## How the sample was drawn (for the record)

From the 330 distinct explanations behind the 358 proxy-scored answers of the saved
perturbation runs (prompt-robustness 142, mitigation 82, text-evidence 82, no-preference 24),
a deterministic stratified sample of 60 was drawn: proportional across the four perturbation
families and, within each family, across the automatic-proxy flag stratum (proxy-flagged 18,
not flagged 42). IDs V01--V60 are assigned in a seeded shuffled order unrelated to family,
model or flag. The private key (`variant-blind-60-key.json`) maps each V-ID to its source
item, automatic-proxy flag and the four LLM-judge flags; it is not part of the annotator sheet.

## Scoring once labeled

    python3 code/evaluation/prepare_variant_blind_sample.py score \
        --sheet variant-blind-60.csv --key variant-blind-60-key.json --out scores.json

reports Cohen's kappa of the LLM labels against the automatic proxy flag and against each
LLM judge (on the items that judge scored), with agreement and confusion counts.

> Provenance note (2026-12-30): `variant-blind-60-completed.csv` was filled by an
> AI assistant (Claude, claude.ai chat, 2026-12-20) as an **LLM check of the
> blinded sheet, not a human annotation**. Do not cite its labels as human
> annotation or human inter-rater agreement.
