# R8 pass (2027-01-02): external out-of-distribution validation on RAGTruth and SciFact

**Baseline:** `2178e92ecac2fb951fbddb2aee74ba614e60e533` (R7 was 103 pages, 807,197 bytes, SHA-256
`34b99fa12254a331c8f2e25227571c8deeb0c0a9162df8c1c30ce031d3078113`).
**Resulting artifact:** `paper/main.pdf` — **106 pages**, **825,521 bytes**,
SHA-256
`b202951be4950efdf04cc997d581d2bd26ad86ebf3b0264dd25044a5558a862a`,
creationDate `D:20270102121610-00'00'` (UTC), built with Tectonic 0.15.0
(`SOURCE_DATE_EPOCH` = parent `2178e92` commit time 1798892170; clean build
twice, byte-identical). Conclusion ends p. 8 (line 660), Limitations starts
p. 9 (line 661), Ethics p. 12, References p. 13, Appendix A p. 19, AA p. 90,
AB p. 95, AC p. 97, AD p. 99, AE p. 101, **AF p. 103**; Tables 1–112 +
V.1–V.2 (Tables 109–112 captions on pp. 105–106); Figure 4 p. 98.

**First external data of the project.** R7 and earlier rounds used no new
labels, calls or observations. R8 downloads and verifies two **public,
human-annotated** corpora and evaluates the frozen Semantos instruments on
them out of distribution. No label, LLM call or observation is invented; the
only new data are the two public corpora (pinned URLs, SHA-256), reduced to
three compact per-item derived feature tables (integer features only, no raw
text redistributed) committed with the paper.

## External corpora (provenance)

| Corpus | Source | License | SHA-256 of raw files | Size used |
|---|---|---|---|---|
| RAGTruth | `ParticleMedia/RAGTruth` GitHub commit `c103204b9ce28d6bbad859304bf30de72b8ed8fe`; Niu et al., ACL 2024 (2024.acl-long.585) | MIT | `response.jsonl` e4c2e4ac…e18073 (17,790 rows); `source_info.jsonl` 0dffc26e…d578b (2,965 rows) | 17,790 responses, 6 models, 3 tasks (QA 5,934; Data2txt 6,198; Summary 5,658); train 15,090 / test 2,700; 14,289 human-labelled spans (Evident Conflict 5,324; Subtle Conflict 201; Evident Baseless 6,237; Subtle Baseless 2,527) |
| SciFact | Official release tarball `https://scifact.s3-us-west-2.amazonaws.com/release/latest/data.tar.gz` (checksum published in `allenai/scifact` dataset_infos.json); Wadden et al., EMNLP 2020 (2020.emnlp-main.609) | CC BY-NC 2.0 | tarball 11c62128…6d76be; `claims_train.jsonl` f4c8fa82…; `claims_dev.jsonl` 86f0435d…; `corpus.jsonl` b8d6c896… | 1,109 labelled claims (train 809, dev 300; 300 unlabelled test claims excluded); SUPPORT 456 / CONTRADICT 237 / NEI 416; 5,183 abstracts; 1,258 cited claim–abstract pairs, 773 expert-evidence pairs |

Mirrors recorded in the JSON: `wandb/RAGTruth-processed` rev
`eb4f4b9d1b68eb7092d3e1a61c0cd82d9808737b` (not used); `allenai/scifact` HF
rev `1fe54665deee011033b2dd98db5752e0d586fdfb`. The download script is
`code/evaluation/external_ragtruth_scifact_r8.py --fetch DIR` (pins the URLs
and verifies SHA-256); `--from-raw DIR` re-derives the three committed tables
from the raw files and verifies them byte-for-byte.

## Frozen instruments transported (no refitting)

1. **Cue triage screen.** Strict tier-1 = the paper's frozen STRICT_RANK &&
   STRICT_QUANT regexes copied verbatim from `cited_subset_audit.py`; plus an
   *extended* comparative/directional family (RANK + more-than/less-than/
   change words) and an *extended* universal/absolute quantifier family,
   declared once in the script and not fitted to any label.
2. **Deterministic numeric consistency gate** (verifier-gate analogue): flag
   when a response (claim) contains a normalised numeral absent from its
   prompt context (cited abstracts).
3. **Evidence-attribution coverage** (coverage analogue): fraction of content
   tokens (len ≥ 3, fixed English stopword list) of the response/claim found
   in the context; risk score = 1 − coverage.
4. **Baselines**: word count, numeral count, numeral present, length above
   the corpus median. AUROC p values are tie-corrected Mann–Whitney normal
   approximations; binary tests are two-sided Fisher exact; CP 95% intervals
   exact (numerically stable incomplete-beta implementation for n = 17,790);
   AUROC/AP intervals are a deterministic case-resampling bootstrap (B = 200,
   seed 20270102). Holm–Bonferroni over 8 pre-specified primary tests.

## Results (all recomputed from the committed derived tables)

### RAGTruth response level (n = 17,790; any hallucination base 43.1% [CP 42.4–43.8])

| Detector | Flagged | Prec.% | Rec.% | F1 | Fisher p | OR |
|---|---:|---:|---:|---:|---:|---:|
| Numeric mismatch gate | 5,444 (30.6%) | 59.0 | 41.9 | 0.490 | 2.1e-176 | 2.54 |
| Length > median | 8,824 (49.6%) | 54.4 | 62.7 | 0.583 | 3.9e-204 | 2.55 |
| Numeral present | 13,811 (77.6%) | 46.4 | 83.7 | 0.597 | 2.2e-64 | 1.89 |
| Strict tier-1 (frozen) | 136 (0.76%) | 44.9 | 0.80 | 0.016 | 0.73 | 1.08 |
| Strict RANK | 1,314 (7.4%) | 40.1 | 6.9 | 0.117 | 0.024 | 0.88 |
| Strict QUANT | 1,491 (8.4%) | 45.1 | 8.8 | 0.147 | 0.096 | 1.10 |
| Extended comparative | 3,825 (21.5%) | 42.6 | 21.3 | 0.284 | 0.54 | 0.98 |
| Extended universal | 5,483 (30.8%) | 41.6 | 29.8 | 0.347 | 0.0072 | 0.92 |
| Extended conjunction | 1,345 (7.6%) | 41.6 | 7.3 | 0.124 | 0.25 | 0.94 |

Test split (n = 2,700; base 34.9%): numeric gate 718 flagged (26.6%) at
precision 52.1% / recall 39.7% (OR 2.70); strict tier-1 17 flagged at 23.5%;
strict RANK 29.9%; extended comparative 32.8%. Continuous scores (any
hallucination): coverage risk score AUROC 0.788 (0.783–0.795; AP 0.726 vs
base 0.431; test 0.809), word count 0.650, unmatched numeral count 0.598,
numeral count 0.539; cue counts 0.491–0.499 (chance). By task: gate precision
QA 53.3%, Data2txt 65.0%, Summary 49.4% (base 29.1 / 68.6 / 29.8%). By model:
gate precision exceeds the base rate in 6/6 models (13.5–65.9% base →
27.2–84.7% precision).

### RAGTruth span level (14,289 spans) and the in-prompt witness

| Label type | Spans | Coverage mean/median | Numeric witness catch | Meta quotes source (`Original:`) |
|---|---:|---:|---:|---:|
| Evident Conflict | 5,324 | 0.501 / 0.500 | 745 (14.0%) | 5,066 (95.2%, CP 94.5–95.7) |
| Subtle Conflict | 201 | 0.532 / 0.500 | 7 (3.5%) | 164 (81.6%) |
| Evident Baseless Info | 6,237 | 0.301 / 0.250 | 789 (12.7%) | 3,502 (56.1%) |
| Subtle Baseless Info | 2,527 | 0.251 / 0.231 | 264 (10.5%) | 375 (14.8%) |

Coverage separates conflict from baseless at AUROC 0.678 (0.670–0.688;
Evident only 0.665). Only 23.8% of Evident Conflict spans contain a numeral,
bounding a numeric check's span coverage. **Witness bridge to Appendix AE:**
in 5,066/5,324 Evident Conflict spans (95.2%) the human annotator's rationale
quotes the contradicting source text verbatim (`Original:`), so the refuting
context was in the prompt for 95.2% of human-labelled conflicts (3,713
responses contain at least one Evident Conflict span) — the kernel finding of
R7 (21/21 claims with an in-prompt witness, 0/21 cited) at external scale.

### SciFact claim level (1,109 expert-labelled claims)

Citation structure: 1,258 cited claim–abstract pairs; 773 expert-evidence
pairs (61.5%); 485 pairs (38.6%) cited without expert evidence; 416/1,109
claims (37.5%) cite at least one abstract none of which carries evidence; the
773 evidence abstracts are all among the cited abstracts (693/693 evidenced
claims); 38 evidenced claims cite extra abstracts.

| Detector | Flagged | CONTRADICT prec.% (base 21.4%) | Recall% | Fisher p | OR |
|---|---:|---:|---:|---:|---:|
| Strict tier-1 (frozen) | 1 | 100 (the claim is CONTRADICT) | 0.4 | 0.21 | ∞ |
| Strict RANK | 46 | 34.8 | 6.8 | 0.028 | 2.03 |
| Strict QUANT | 12 | 33.3 | 1.7 | 0.30 | 1.85 |
| Extended comparative | 307 | 30.6 | 39.7 | 6.1e-6 | 2.03 |
| Extended universal | 27 | 11.1 | 1.3 | 0.24 | 0.45 |
| Extended conjunction | 4 | 25.0 | 0.4 | 1.0 | 1.23 |
| Numeric claim | 456 | 17.1 | 32.9 | 0.0037 | 0.64 |
| Multi-abstract claim | 100 | 27.0 | 11.4 | 0.16 | 1.41 |
| Length > median | 472 | 21.0 | 41.8 | 0.82 | 0.96 |

Extended comparative among evidenced claims: 94/202 = 46.5% CONTRADICT (OR
2.12, p = 1.5e-5). Numeric claims: NEI 41.9% vs 34.5% (OR 1.37, p = 0.014).
Coverage: mean 0.317 NEI (CP 0.299–0.337) vs 0.629 SUPPORT and 0.603
CONTRADICT; low-coverage risk score AUROC for NEI 0.849 (0.823–0.872; AP
0.773 vs base 0.375; NOT_SUPPORT 0.739); CONTRADICT vs SUPPORT only 0.537
(0.491–0.574). Word count AUROC NEI 0.534 (ns).

### Primary tests

8 pre-specified tests (4 RAGTruth, 4 SciFact), Holm–Bonferroni rejects all 8
at α = 0.05 (largest adjusted p = 0.04176), but two rejections are
**anti-screening**: strict RANK on RAGTruth (OR 0.88) and numeric claims on
SciFact (OR 0.64 for CONTRADICT).

### Honest limits

- Coverage on SciFact is partly definitional: NEI claims are those whose
  cited abstract carries no evidence, so lower lexical overlap may partly
  reflect how such claims were written. RAGTruth coverage is confounded with
  task and prompt format (Data2txt base 68.6% vs QA 29.1%, Summary 29.8%).
- The numeric gate's recall is bounded by numerals (14.0% of Evident Conflict
  spans; 23.8% contain a number), and its response-level F1 (0.490) is below
  the length baseline (0.583).
- Both corpora are English, two domains, and only deterministic instruments
  are compared (no LLM detector vs the published trained RAGTruth models).
- The cue screen does **not** transport: the frozen tier-1 rule fires on 1 of
  1,109 expert claims and at base rate on RAGTruth; the external evidence
  bounds the tier-1 rule's precision as kernel-task-specific.
- Existing external-asset blockers to Overall 4.5 are unchanged
  (pre-registered independent host/workload confirmation, paid independent
  non-author blind labels, powered reliance design).

## What was added

| # | Change | Location | Evidence |
|---|---|---|---|
| 1 | New reproducible script: pinned download (`--fetch`), raw→derived re-derivation (`--from-raw`), deterministic evaluation from committed derived tables (default) | `code/evaluation/external_ragtruth_scifact_r8.py` | `--from-raw` verified all three tables byte-identical; default run equals committed JSON |
| 2 | Three compact derived feature tables (no raw text) + result JSON | `code/evaluation/results/external-r8/{ragtruth-response-derived.csv (17,790), ragtruth-span-derived.csv (14,289), scifact-claim-derived.csv (1,109), external-r8.json}` | manifest rows 290; hygiene clean |
| 3 | Appendix AF (pp. 103–106) with Tables 109–112: corpora/provenance, RAGTruth detector table, RAGTruth scores+span table, SciFact table | `paper/110-appendix.tex` (regenerated `110-appendix-slim.tex`) | Overfull 0, LaTeX Warning 0, `??` 0 |
| 4 | One §5.2 sentence pointing to Appendix AF; Discussion trims keep the 8-page boundary (Conclusion p. 8 line 660; Limitations p. 9 line 661) | `paper/050-results.tex`, `paper/060-discussion.tex` | boundary verified from the built PDF |
| 5 | One verified reference added (SciFact; RAGTruth already in bib and cited); bib 108 → **109** entries, 109/109 cited; both bib copies identical | `paper/reference-data.bib`, `paper/appendix_moved/reference-data.bib` | ACL Anthology record checked (2020.emnlp-main.609, pp. 7534–7550); `check_references.py` OK (Wadden particle-name CHK is a checker artifact: ACL Anthology lists "Madeleine van Zuylen") |
| 6 | Guide/slim/moved/manifest/tests: guide AF row and Tables 1–112; audit group `external-validation`; new `code/tests/test_external_r8.py` (7 tests); `reproduce_paper.py` +5 checks; test pins updated (286→290 files, 108→109 bib keys, table ranges) | code, data, paper docs | see verification log |
| 7 | Pre-existing `\begin{figure}[h]` → `[ht]` (removes the `h→ht` LaTeX Warning; layout identical) | `paper/110-appendix.tex` | LaTeX Warning 0 |

## Verification log

| Check | Result |
|---|---|
| `cd code && python3 -m pytest -q` | **351 passed** (344 + 7 new R8 tests) |
| `python3 code/evaluation/reproduce_paper.py` | **337 of 337 checks passed** (332 + 5 new R8 checks) |
| `python3 scripts/audit_semantos_data.py --check` | OK (manifest **290** files, hygiene clean) |
| `python3 paper/make_slim_appendix.py --check` | exit 0 |
| `python3 code/evaluation/external_ragtruth_scifact_r8.py --from-raw /workspace/scratch/r8` | exit 0; 3 derived tables reproducible from the pinned raw corpora |
| `external_ragtruth_scifact_r8.py` default run | `evaluate()` equals committed `external-r8.json` |
| Tectonic 0.15.0 build (twice, clean, `SOURCE_DATE_EPOCH=1798892170`) | **106 pages**, 825,521 bytes, SHA-256 `b202951be4950efdf04cc997d581d2bd26ad86ebf3b0264dd25044a5558a862a`, byte-identical rebuild |
| Page boundary | Conclusion ends p. 8 (line 660); Limitations starts p. 9 (line 661); Ethics p. 12; References p. 13; Appendix A p. 19; AA p. 90; AB p. 95; AC p. 97; AD p. 99; AE p. 101; AF p. 103; Tables 109–112 captions pp. 105–106 |
| `main.log` | Overfull `\hbox` **0**; undefined reference/citation **0**; LaTeX Warning **0**; PDF `??` **0** |
| Anonymity | `scripts/check_pdf_anonymity.py`: "106 pages, 110 distinct links, creationDate D:20270102121610-00'00', creator 'LaTeX with hyperref'; anonymous: text, metadata and links clean" |
| Abstract | 200 words (unchanged) |
| Bibliography | 109 entries, 109/109 cited |
| Last page | p. 106 contains Table 112 (caption + table); no float-only empty page |
