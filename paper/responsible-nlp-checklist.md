# ARR Responsible NLP Checklist — draft answers

Draft for the ACL 2027 (ARR) submission *Cited but Not Correct: Auditing
Decisions, Citations and Claims in Evidence-Grounded LLM Advice*.
Section numbers refer to the current `paper/main.pdf`:
§1 Introduction, §2 Related Work, §3 Testbed, §4 Audit Protocol,
§5 Results (§5.1 decisions, §5.2 citations, §5.3 explanations, §5.4 reliance,
§5.5 generality: further evidence instances and the SQLite domain), §6 Discussion,
§7 Conclusion, Limitations, Ethical considerations,
Appendix A (testbed details, rank gate and its evaluation under shift),
B (additional measurements), C (prompt and schema, claim-label checks,
attribution judges, compute budget), D (scale and family), E (prompt, order,
cap and decoding robustness), F (mitigations), G (reasoning), H (precision),
I (redesigned reliance test), J (further evidence instances), K (SQLite domain),
L (the database task with textual evidence, and controls for the documentation
effect), M (answer-level decomposition of the three promises, exact tests and
formal definitions).

Answers are written in English so they can be pasted into the ARR form.
All items are answered; no open decisions remain.

---

## A. For every submission

**A1. Did you describe the limitations of your work?**
Yes. The unnumbered Limitations section covers task and generality (one task,
English prompts, small numeric evidence, opaque labels), annotation (AI-drafted labels
verified by one author and three further blind annotators who are not authors,
97 claims; blind Round-3 claim extraction and SQLite readings; a blind 60-item
variant-explanation sample with 30/60 misstated), models and prompting (one prompt, no decoding or
formatting variation, quantized local weights, non-reproducible hosted
serving, citation cap confounding the position effect), reliance measurement,
measurement scope and system/safety scope.

**A2. Did you discuss any potential risks of your work?**
Yes. Ethical considerations and Limitations. The main risks are (i) over-trust in
LLM rationales that cite valid evidence but misstate it, which the paper
measures and warns about (§5.3, §6); and (ii) harm from acting on
configuration advice. The REST runtime is a dry run, the actuator changes only
an owned child thread's timer slack and affinity and restores both, and no
host-wide setting is written; the paper makes no production-safety claim and
states that broader interventions need an isolated testbed and authorization.

---

## B. Did you use or create scientific artifacts?

Yes. We use pretrained LLMs and open-source software, and we create a
measurement dataset (8,000 wake-up events and further baseline logs), LLM
prompts and raw responses, per-claim annotations, and analysis code.

**B1. Did you cite the creators of artifacts you used?**
Yes. All ten models are cited where they are introduced (§4, Decisions
paragraph): Qwen2.5 7B/14B, Llama-3.1-8B, Phi-4, Llama-3.3-70B,
Qwen3-235B-A22B, DeepSeek-V3.2, Nemotron-3-Ultra-550B, Gemini 3.8 Flash and
Gemini 3.1 Pro preview. Linux interfaces are cited in §3/Appendix A.
llama.cpp and OpenRouter are cited with footnote URLs at their first mention
(§4), and llama-cpp-python with its URL and version in Appendix C.

**B2. Did you discuss the license or terms for use and/or distribution of any
artifacts?**
Yes, in the release README (licenses of every model and tool) and the
Ethical considerations. All open-weight licenses below were checked against the Hugging Face
model cards on 2026-10-01.
- Qwen2.5-7B-Instruct, Qwen2.5-14B-Instruct: Apache 2.0.
- Qwen3-235B-A22B-Instruct-2507: Apache 2.0.
- Llama-3.1-8B-Instruct, Llama-3.3-70B-Instruct: Llama 3.1 / Llama 3.3
  Community License (`llama3.1`, `llama3.3`).
- Phi-4: MIT.
- DeepSeek-V3.2 (`deepseek-ai/DeepSeek-V3.2`): MIT, per the Hugging Face
  model card and its LICENSE file (checked 2026-10-01).
- Nemotron-3-Ultra-550B-A55B (`nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16`):
  OpenMDW License Agreement 1.1, a permissive license that requires keeping the
  agreement and notices when redistributing the model materials and imposes no
  restrictions on outputs (model card and license text checked 2026-10-01).
  OpenRouter's model list maps both API model IDs used in the audit to these
  Hugging Face repositories.
- Gemini 3.8 Flash, Gemini 3.1 Pro preview: proprietary, accessed under the
  Google/OpenRouter API terms of service.
- llama-cpp-python 0.3.35 and llama.cpp: MIT.
- Attribution judges (Appendix C), used for inference only and not
  redistributed: AlignScore and MiniCheck checkpoints (MIT, per their Hugging
  Face model cards), the NLI cross-encoders and Flan-T5-large under their
  model-card licenses; AlignScore and MiniCheck are cited.
- Released artifacts (code, measurements, prompts, responses, annotations):
  Apache License 2.0 (`LICENSE` at the repository root). The bundled ACL style
  files keep their own terms (`acl_natbib.bst`: LaTeX Project Public License),
  and stored model responses remain subject to each model's license and
  provider terms; both exceptions are listed in the README.
  Redistribution of the hosted-model responses was checked on 2026-10-01:
  OpenRouter's Terms of Service (last updated 2026-08-31, §4 and §5) impose no
  restriction of their own on Outputs and defer ownership and use of Outputs
  to each model's Model Terms. For Gemini 3.8 Flash and Gemini 3.1 Pro preview
  these are Google's Gemini API Additional Terms (last updated 2026-04-28):
  Google does not claim ownership of generated content, users are responsible
  for their use of it and for its use by anyone they share it with, and the
  Services may not be used to develop competing models. The other hosted
  models' Model Terms are their open-weight licenses (Llama 3.3 Community
  License, Apache 2.0, MIT, OpenMDW-1.1), none of which restricts sharing
  outputs. Releasing the responses as research data is therefore permitted.

**B3. Did you discuss if your use of existing artifacts was consistent with
their intended use?**
Yes. All models are used for research inference only, through
their published weights or official/aggregator APIs, without fine-tuning or
redistribution of weights. The released data contain model outputs, not
weights. The Ethical considerations says so explicitly ("All models were used for research
inference under their licenses").

**B4. Did you discuss the steps taken to check whether the data that was
collected/used contains any information that names or uniquely identifies
individual people or offensive content?**
Yes / not applicable. The data are kernel timing measurements, synthetic
configuration labels and model responses to a fixed technical prompt; they
contain no personal data (Ethical considerations). The audited explanations are short technical texts about latency
measurements (listed in `paper/claim-review-explanations.md`).

**B5. Did you provide documentation of the artifacts, e.g., coverage of
domains, languages, and linguistic phenomena, demographic groups represented?**
Yes. §4 and Appendices B–C document the task, data roles, evidence format,
prompt and schema; `code/evaluation/README.md` documents every result
directory. All prompts and responses are in English. The main domain is Linux
per-thread timing configuration on one host; Appendix K adds SQLite settings
measured in one container. No demographic information is involved.

**B6. Did you report relevant statistics like the number of examples, details
of train/test/dev splits, etc.?**
Yes. §4: 200 runs and 8,000 events split by wake-up period into training
(2 ms), retrieval (3 ms), calibration (4 ms) and test (5 and 8 ms), ten blocks
per period, 40 events per run; 250 LLM calls (249 valid; Table 2 caption); 97 audited claims
(28 local, 69 hosted); 50 full-context answers with 285 citations (§5.2).
Appendix J: 90 calls on three further evidence instances. Appendix K: 120
SQLite runs (training, retrieval and test, ten blocks each, 200 transactions
per run) and 65 calls (60 plus five retries; 57 valid). Appendix L: 93
calls (88 valid) with 90 control calls (86 valid); the AI-assisted readings of
the 88 explanations are not yet verified by an author.

---

## C. Did you run computational experiments?

Yes.

**C1. Did you report the number of parameters in the models used, the total
computational budget (e.g., GPU hours), and computing infrastructure used?**
Yes. Parameter scale is given by the model names (7B–550B); Appendix C
(Compute budget) reports the infrastructure and budget:
- Local models: 4-bit GGUF (Q4_K_M; Phi-4 Q4_K) with llama-cpp-python 0.3.35
  on a four-core CPU container, no GPU, `n_ctx`=8192. Total wall time
  11,580 s (about 3.2 CPU-hours): Qwen2.5-7B 1,603 s, Llama-3.1-8B 2,325 s,
  Qwen2.5-14B 3,136 s, Phi-4 4,516 s.
- Hosted models via OpenRouter: 1,224 s total wall time over 150 calls; total
  cost about 0.5 USD. Robustness rerun (Appendix E): 150 calls plus two
  retries, 0.83 USD, about 2.5 h of wall time. Mitigation rerun (Appendix F):
  90 calls plus five retries, 0.70 USD. Reasoning toggles (Appendix G): 40
  calls including a discarded first attempt, 0.18 USD.
- Attribution judges (Appendix C): eight judges with pinned revisions on the
  same four-core CPU container, no GPU.
- Kernel measurements: one Intel Core i5-3570 host (four logical CPUs,
  Linux 6.17.0-23-generic); acquisition took 6.54 s (training), 8.29 s
  (retrieval) and 10.15 s (calibration), plus the test grid.
- Optimizer baselines: replay over 1,000 seeds on the same CPU (seconds).
- Precision reruns (Appendix H): Llama-3.1-8B and Phi-4 with bf16 weights via
  OpenRouter (about 60 calls); Qwen2.5-7B Q8_0 GGUF on the same CPU container.
- Redesigned reliance test (Appendix I): about 200 calls, 0.64 USD.
- Further evidence instances (Appendix J): 90 calls, 0.45 USD.
- SQLite domain (Appendix K): 120 measured runs on the CPU container (about
  a minute) and 65 calls, 0.28 USD.
- Text-evidence rerun (Appendix L): 93 calls, 0.45 USD; its documentation
  controls: 90 calls, 0.51 USD; its no-preference control: 30 calls, 0.22 USD;
  its model expansion on eight further hosted models: 165 calls, about 0.16 USD.
- Multi-LLM cross-check (Appendix M, 2026-12-18): 1,257 calls plus 58 abandoned
  paid-route attempts, on free-tier routes (about 0.01 USD).
  (Plus 102 calls, 0.53 USD, in the assigned-decision test, Appendix P.)
  Total: about 2,647 hosted calls.

**C2. Did you discuss the experimental setup, including hyperparameter search
and best-found hyperparameter values?**
Yes. §4 and Appendix C: temperature 0 (greedy), five seeds (4088–4092), one
system prompt, JSON schema (config enum, at most six citations restricted to
supplied IDs, explanation of at most 400 characters), local `max_tokens` 384,
hosted `max_tokens` 4096. No prompt or hyperparameter search was performed;
the prompt was fixed before the runs. Appendix E reruns the hosted models
with a paraphrased prompt, reversed and shuffled evidence order, no citation
cap and temperature 0.7 (five seeds each); Appendix F reruns them with a
verify instruction and precomputed summary statistics, and Appendix G toggles
internal reasoning within four hosted models (the Gemini models reasoned by
default in the main audit). Optimizer settings (ε = 0.1, budgets
4/8/16/40, GP-EI) are in Appendix B.

**C3. Did you report descriptive statistics about your results (e.g., error
bars around results, summary statistics from sets of experiments), and is it
transparent whether you are reporting the max, mean, etc. or just a single
run?**
Yes. Held-out outcomes are means of ten block-level P95 values with 95%
Student-t half-widths (§5.1 and Table 6); every claim, citation and decision
count is reported with its denominator. The paper states that greedy local
runs were byte-identical across seeds, so seeds are not independent
replicates (§4, Limitations). Results by model scale and family, with
Spearman's rho and Fisher's exact test, are in Appendix D. The blind 60-item
explanation audit reports Wilson 95% intervals and Cohen's kappa against the
proxy and LLM judges (Appendix S).

**C4. If you used existing packages (e.g., for preprocessing, normalization,
or evaluation), did you report the implementation, model, and parameter
settings used?**
Yes. llama-cpp-python 0.3.35 with JSON-schema grammar (§4, Appendix C);
OpenRouter with strict `json_schema` response format restricted to providers
that honor it; NumPy/SciPy/Matplotlib for analysis
(`code/evaluation/requirements.txt`). Every model file's SHA-256 is recorded
in the released `plan.json` files.

---

## D. Did you use human annotators (e.g., crowdworkers) or research with human participants?

Yes. One author verified the 97 AI-drafted explanation-claim labels, and three
further annotators who are not authors labeled all claims blind and
independently for an agreement study (Cohen's kappa 0.918, 0.856 and 0.885;
Fleiss' kappa 0.859 over the verified labels and the three blind annotators);
the third also completed the same 97-claim sheet plus the blind
claim-extraction and SQLite-reading tasks (77/77 audited claims recovered in
reconciliation; 26/27 SQLite agreement, kappa 0.926). A further blind reading
of a stratified 60-item sample of the variant explanations was also completed
(30 of 60 misstated; Cohen's kappa 0.33 against the automatic proxy and 0.60
against Gemini-3.1-Flash-Lite; Appendix S). Two further blinded sheets were
completed by an author of this paper: a second reading of the 27 SQLite Task B
explanations and 38 unseen explanations (kappa 0.32 on Task B; gate 17/27,
kappa 0.22) and 28 repaired/original pairs (16/28 preferred; 12/28 repairs
carry an awkward or false claim); these are not independent non-author
validation. A frozen three-sheet 86-item non-author blind kit is pre-registered
with **0 independent non-author responses** collected to date (Appendix V).
No crowdworkers were involved.

**D1.** Yes. The labeling rules are in §4; the annotators received the
written guidelines (`paper/second-annotator-guidelines.md`, Round-3
`paper/annotation-round3/GUIDELINES.md`, label definitions, rules and the
evidence values) and the blind sheet. The 97-claim guidelines file is kept in
the repository but is not in the anonymous supplement (excluded with the second
annotator's blind sheet); the supplement carries the Round-3 and variant-blind
guidelines, and Table 4 of the paper summarizes the provenance of every reading.

**D2.** Yes. All three annotators are fellow researchers who are not authors
and volunteered to contribute to the research without payment; no one was
recruited through a platform or paid.

**D3.** Yes. All three annotators consented to labeling and to the public
release of their labels, the blind extraction and readings, and the aggregate
agreement (in anonymized form); the third blind annotator's non-author status
and public release consent were confirmed by the user on 2026-12-20. No data
from people are used.

**D4.** N/A. Labeling numeric claims about machine measurements is not
human-subjects research; no personal data were collected.

**D5.** N/A beyond "one author and the blind annotators"; the labels are
factual checks of numbers against a table.

---

## E. Did you use AI assistants (e.g., ChatGPT, Copilot) in your research, coding, or writing?

Yes.

**E1. Did you include information about your use of AI assistants?**
Yes. The Ethical considerations states that the research idea, problem formulation
and study design are the authors'; that AI assistants were used for code, for
drafting and restructuring prose, for locating references and for drafting the
explanation-claim labels; that every reference was checked against its
publisher, ACL Anthology, Crossref, OpenReview or arXiv record (all 67 entries,
last checked 2026-10-14 with `scripts/check_references.py`; see
`paper/reference-check.md`); and that every claim label is released with its
check.

---

## Pre-submission to-do (from the answers above)

1. Done (2026-10-05): one author verified all 97 claim labels with no changes;
   `claim-audit.json`, §4, Limitations, Ethics and Appendix C are updated.
2. Upload the anonymized zip as supplementary material (software and data):
   `python3 scripts/make_anonymous_release.py --out <dir> --zip`, run on the
   final commit; see `paper/anonymous-review.md`.
3. Done: the paper now calls the system GroundKern and the anonymized release
   renames it, so searching the paper's system name no longer leads to the
   public repository. Making the repository private during review would remove
   the remaining, small risk that reviewers find it through other wording.
4. Fill in the ARR form from `paper/arr-submission-form.md`.

## Final format check (re-verified 2026-12-23, TeX Live 2026)

- Official ACL style files, unmodified (`acl.sty`, `acl_natbib.bst` identical
  byte for byte to acl-org/acl-style-files); review mode with line numbers; A4
  (595.3 x 841.9 pt).
- Body ends on page 8 (the Conclusion ends on page 8); the unnumbered
  Limitations (required) begins on page 9 and ends on page 11; Ethical
  considerations on page 11 (Use of AI assistants on page 12); references from
  page 12 (ending on page 16 where the appendix begins); appendix from page
  16; 64 pages in total (Appendix X, Disagreement Decomposition and Gate Baselines, is the last appendix section and Tables 58-60 close the document).
- Abstract: 198 whitespace-separated words in the current source; the ARR form
  plain-text abstract field in `paper/arr-submission-form.md` is synced word
  for word with it (both within the 200-word limit).
- No undefined references or citations, no overfull boxes; cross-references
  stable after two pdflatex passes; all fonts embedded and no Type 3: the text
  fonts are Type 1 (Nimbus Roman/Sans, Inconsolata, Computer Modern), and the
  matplotlib figure contributes embedded TrueType (DejaVu Serif) and STIX;
  PDF metadata carries no author (only Creator, Producer, CreationDate,
  the date stamped in UTC from SOURCE_DATE_EPOCH so no time-zone offset leaks),
  and the build is byte-identical when SOURCE_DATE_EPOCH is fixed; checked by
  `scripts/check_pdf_anonymity.py` (text, metadata and links) in `make check`.
- Anonymity: no author name, e-mail, earlier venue, old project name, self-
  citation or acknowledgments in the PDF text; system named GroundKern.
  `scripts/make_anonymous_release.py` builds the 434-file release with no
  identifying match.
- aclpubcheck (final-mode build of the same sources): "All Clear!".
- Widths: no table, figure or text extends beyond the text block or a column
  on any page (checked on the rendered PDF). Tables 12 and 13 are full-width
  appendix tables at natural size; no float is shrunk below about 7 pt;
  Figure 3 is drawn at the column width with 7-8 pt labels.
- No changed margins, line spacing, caption spacing or negative vertical space;
  every size reduction is inside a float (`\footnotesize`/`\small` tables).
- Bibliographic check re-run 2026-12-16: 68 entries (67 cited), no missing,
  duplicate or wrong record (see `reference-check.md`).

