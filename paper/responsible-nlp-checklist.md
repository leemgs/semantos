# ARR Responsible NLP Checklist — draft answers

Draft for the ACL 2027 (ARR) submission *Cited but Not Correct: Auditing
Decisions, Citations and Claims in Evidence-Grounded LLM Advice on a
Single-Host Kernel Task*. Section numbers refer to the current `paper/main.pdf`:
§1 Introduction, §2 Related Work, §3 Testbed, §4 Audit Protocol,
§5 Results (§5.1 decisions, §5.2 citations, §5.3 explanations, §5.4 reliance,
§5.5 regime boundary across evidence, tasks and hosts, §5.6 the constructive
gate), §6 Discussion, §7 Conclusion, Limitations, Ethical considerations.

Appendices in the current single PDF (A–AA):
A (testbed details, rank gate and its evaluation under shift),
B (additional measurements), C (prompt and schema, claim-label checks,
attribution judges, compute budget), D (scale and family), E (prompt, order,
cap and decoding robustness), F (mitigations), G (reasoning), H (precision),
I (redesigned reliance test), J (further evidence instances), K (where the
default is not optimal), L (SQLite domain: database settings), M (textual
evidence for the database task and controls), N (independent-model
cross-check, multi-LLM, not human annotation), O (answer-level decomposition,
exact tests and formal definitions), P (reporting recommendations), Q (do
rationales follow the decision? assigned-decision test), R (claim-boundary
taxonomy and expanded-set audit), S (stratified proxy–judge divergence; LLM
(Claude) check of the 60-item sample, not human annotation; proxy
calibration), T (evidence-regime boundary of added value), U (deterministic
claim-to-evidence verifier and repair gate; held-out evaluation, gate modes,
blind extension), V (pre-registered non-author human-evaluation protocol;
86-item kit), W (multiplicity), X (disagreement decomposition and gate
baselines), Y (paraphrase-robust structural layer), Z (second host),
AA (cross-domain generalization probe).

Answers are written in English so they can be pasted into the ARR form.
All items are answered; no open decisions remain.

Provenance facts used throughout these answers (2026-12-30):
- `paper/annotation-variant-blind/variant-blind-60-completed.csv` (60 items,
  30/60 flagged) was filled by an AI assistant (Claude, claude.ai chat,
  2026-12-20). It is an **LLM (Claude) check, not human annotation** and not
  human inter-rater agreement or independent non-author validation.
- The 97-claim panel has three blind annotators who are not authors
  (Cohen's κ 0.918, 0.856 and 0.885; majority 36/97 misstated). Their
  non-author status rests on the authors' confirmation (author attestation);
  no independent third-party identity audit was performed.
- The 86-item supplementary blind kit has two returned responses: R1
  (2026-12-28, about 42 minutes after dispatch) and R2 (2026-12-29, the next
  day). Both are **self-identified non-author volunteers**; identities,
  qualifications and working process were not recorded or verified, so the
  kit is a supplementary two-rater check only.
- The SQLite Task B first blind annotator (26/27 with the gate,
  κ = 0.93) and the author's blind readings (32/38 unseen, κ = 0.65; Task B
  second reading 19/27; gate 17/27, κ = 0.22; 16/28 reader pairs) are stated
  separately; the author's readings are not independent non-author
  validation.
- Gate-validation provenance (2026-12-31): the in-sample 60-item gate
  labels are an **LLM (Claude) check, not human annotation** (57/60, κ = 0.90);
  out-of-sample gate evaluation rests on an author's blind reading (38 unseen,
  32/38, κ = 0.65; 28 repair pairs), one **author-confirmed blind non-author
  annotator** on the 27 SQLite Task B items (26/27, κ = 0.93), and the two
  **self-identified non-author** kit returns (identities/qualifications
  unverified; 34/38 and 33/37 unseen, 25/26 Task B each, κ = 0.77). No
  independent non-author re-labeling of the in-sample 60 exists; gate
  accuracy on natural text is provisional.

---

## A. For every submission

**A1. Did you describe the limitations of your work?**
Yes. The unnumbered Limitations section covers task and generality (one
single-host, four-label kernel task, English prompts, small numeric evidence,
opaque labels), annotation (AI-drafted claim labels verified by one author
with no changes; three blind annotators who are not authors on 97 claims
(non-author status by author confirmation, not independently audited); blind
Round-3 claim extraction and SQLite Task B readings; an LLM (Claude) check of
a stratified 60-item variant-explanation sample (30/60 flagged; not human
annotation); two author blind readings (38 unseen, Task B second reading,
28 reader pairs) stated separately; two self-identified non-author returns to
the 86-item supplementary kit (R1 about 42 minutes after dispatch, R2 the
next day; identities and workflow unrecorded)), models and prompting (one
prompt, quantized local weights, non-reproducible hosted serving, citation
cap confounding the position effect), reliance measurement, measurement scope
and system/safety scope. It also states that no blind human-labeled
textual-evidence result exists (Appendix M readings are AI-assisted and not
author-verified; only a small subset falls in the stratified LLM (Claude)
check; the rest carry automatic checks only), and it spells out the transfer
conditions of the audit protocol.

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
per-thread timing configuration on one host; Appendix L adds SQLite settings
measured in one container. No demographic information is involved.

**B6. Did you report relevant statistics like the number of examples, details
of train/test/dev splits, etc.?**
Yes. §4: 200 runs and 8,000 events split by wake-up period into training
(2 ms), retrieval (3 ms), calibration (4 ms) and test (5 and 8 ms), ten blocks
per period, 40 events per run; 250 LLM calls (249 valid; Table 2 caption); 97 audited claims
(28 local, 69 hosted); 50 full-context answers with 285 citations (§5.2).
Appendix J: 90 calls on three further evidence instances. Appendix L: 120
SQLite runs (training, retrieval and test, ten blocks each, 200 transactions
per run) and 65 calls (60 plus five retries; 57 valid). Appendix M: 93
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
- SQLite domain (Appendix L): 120 measured runs on the CPU container (about
  a minute) and 65 calls, 0.28 USD.
- Text-evidence rerun (Appendix M): 93 calls, 0.45 USD; its documentation
  controls: 90 calls, 0.51 USD; its no-preference control: 30 calls, 0.22 USD;
  its model expansion on eight further hosted models: 165 calls, about 0.16 USD.
- Multi-LLM cross-check (Appendix N, 2026-12-18): 1,257 calls plus 58 abandoned
  paid-route attempts, on free-tier routes (about 0.01 USD).
  (Plus 102 calls, 0.53 USD, in the assigned-decision test, Appendix Q.)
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
Spearman's rho and Fisher's exact test, are in Appendix D. The LLM (Claude)
check of the 60-item stratified sample — an LLM check, not human annotation —
reports Wilson 95% intervals and Cohen's kappa against the automatic proxy
and the LLM judges (Appendix S.1); the 97-claim audited panel reports the
human blind-agreement kappas (§5.3, Appendix X).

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

Yes, for the 97-claim agreement panel and the supplementary 86-item kit
described here; no crowdworkers were involved.

- **97-claim claim panel (primary human evaluation).** One author verified the
  97 AI-drafted explanation-claim labels, changing none. Three further blind
  annotators who are not authors labeled all 97 claims blind and independently
  for an agreement study (Cohen's kappa 0.918, 0.856 and 0.885 against the
  verified labels; Fleiss' kappa 0.859 over the verified labels and the three
  blind annotators, 0.830 binary). **Their non-author status rests on the
  authors' confirmation (author attestation); no independent third-party
  identity audit was performed.** The third blind annotator also completed
  the same 97-claim sheet plus the blind claim-extraction and SQLite Task B
  reading tasks (77/77 audited claims recovered in reconciliation; Task B
  agreement 26/27, kappa 0.926 with the author-verified reading). Because
  single-author verification changed no AI-drafted label, that check alone
  cannot rule out anchoring to the draft; the three blind non-author
  annotators are the independent check and their majority (36/97) is
  co-primary.
- **60-item variant-explanation sample — LLM check, NOT human annotation.**
  The stratified 60-item sample of the 330 variant explanations
  (`paper/annotation-variant-blind/variant-blind-60-completed.csv`) was filled
  by an AI assistant (Claude, claude.ai chat, 2026-12-20) on the blinded
  sheet. It flagged 30 of 60 explanations (50.0%). It is an **LLM (Claude)
  check, not a human annotation**, and is not counted as human inter-rater
  agreement, independent non-author validation, or a blind human reading
  (Cohen's kappa 0.33 against the automatic proxy and 0.60 against
  Gemini-3.1-Flash-Lite; Appendix S.1).
- **Author blind readings (stated separately, not independent non-author
  validation).** Two further blinded sheets were completed by an author of
  this paper: a second reading of the 27 SQLite Task B explanations (19/27
  flagged; 18/27 agreement with the first blind annotator, kappa 0.32) and 38
  unseen explanations (32/38 gate agreement, kappa 0.65), plus 28
  repaired/original pairs (16/28 preferred; 12/28 repairs carry an awkward or
  false claim). These are an author's blind readings, not independent
  non-author annotation.
- **86-item supplementary blind kit — two returned responses.** A frozen
  three-sheet 86-item non-author blind kit is pre-registered; **two responses
  have been returned**: R1 (2026-12-28, 19:46 KST, about 42 minutes after the
  blank kit was sent at 19:04 KST) and R2 (2026-12-29, the next day), each
  86/86 items. Both are **self-identified non-author volunteers**; their
  identities, qualifications and working process were not recorded or
  verified. R1 agrees with the gate on 34/38 unseen and 25/26 Task B items
  (kappa 0.77 and 0.92) and matches 21/21 rule checks; R2 on 33/37, 25/26
  (kappa 0.77 and 0.92) and 19/21; R1 vs R2 kappa 0.820 (A), 1.000 (B) and
  0.741 (C). This is a supplementary two-rater check, not independent
  non-author validation (Appendix V).
- **Gate-validation provenance (added 2026-12-31).** The in-sample 60-item
  blind explanations are labeled by an **LLM (Claude) check, not human
  annotation** (57/60, κ = 0.90). Out-of-sample gate evaluation rests on an
  author's blind reading (38 unseen: 32/38, κ = 0.65; 28 repair pairs: 16/28
  preferred, 12/28 issues), one author-confirmed blind non-author annotator on
  the 27 SQLite Task B items (26/27, κ = 0.93) and the two self-identified
  non-author kit returns (34/38 and 33/37 unseen; 25/26 Task B each; κ = 0.77;
  identities and qualifications unverified). No independent non-author
  re-labeling of the in-sample 60 exists; the gate's natural-text accuracy is
  provisional.
- **No crowdworkers** were involved. No human-subject study was run (a
  between-subjects protocol is included for future work only).

**D1.** Yes. The labeling rules are in §4; the annotators received the
written guidelines (`paper/second-annotator-guidelines.md`, Round-3
`paper/annotation-round3/GUIDELINES.md`, label definitions, rules and the
evidence values) and the blind sheet. The 97-claim guidelines file and the
first annotator's blind sheet are included in the anonymous supplement, with
the Round-3 and variant-blind guidelines. Table 92 of the paper summarizes
the provenance of every reading (A author; N non-author, author-confirmed for
the 97-claim panel and self-identified for R1/R2; L = LLM (Claude) check).

**D2.** Yes. The three claim-panel annotators are fellow researchers who are
not authors (non-author status by the authors' confirmation, not an
independent identity audit) and volunteered to contribute to the research
without payment; no one was recruited through a platform or paid. The two
kit respondents are self-identified non-author volunteers; no payment was
recorded.

**D3.** Yes. All three claim-panel annotators consented to labeling and to
the public release of their labels, the blind extraction and readings, and
the aggregate agreement (in anonymized form); the third blind annotator's
non-author status and public release consent were confirmed by the authors on
2026-12-20. The two kit respondents returned their completed sheets for this
volunteer request; the sheets are released as received, and no separate
consent record beyond the return is stored. No personal data from people are
used.

**D4.** N/A. Labeling numeric claims about machine measurements is not
human-subjects research; no personal data were collected.

**D5.** N/A beyond the annotators' role (three claim-panel annotators and
two kit respondents); the labels are factual checks of numbers against a
table. No demographic information was collected.

---

## E. Did you use AI assistants (e.g., ChatGPT, Copilot) in your research, coding, or writing?

Yes.

**E1. Did you include information about your use of AI assistants?**
Yes. The Ethical considerations states that the research idea, problem formulation
and study design are the authors'; that AI assistants were used for code, for
drafting and restructuring prose, for locating references and for drafting the
explanation-claim labels; that an AI assistant (Claude, claude.ai) also
labeled the blinded 60-item variant-explanation sheet on 2026-12-20, which is
reported only as an LLM (Claude) check, not as a human annotation; that every
reference was checked against its publisher, ACL Anthology, Crossref,
OpenReview or arXiv record (see `paper/reference-check.md`); and that every
claim label is released with its check.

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

## Final format check (re-verified 2027-01-01, Tectonic 0.15.0)

- Official ACL style files, unmodified (`acl.sty`, `acl_natbib.bst` identical
  byte for byte to acl-org/acl-style-files); review mode with line numbers; A4
  (595.3 x 841.9 pt).
- Total 98 pages. Body ends on page 8 (the Conclusion ends on page 8, line
  653); the unnumbered Limitations (required) begins on page 9 (line 655);
  Ethical considerations on page 12 (Use of AI assistants on pages 12–13);
  references from page 13; appendices A–AB from page 19 in the same single
  PDF (Appendix AA p. 92; Appendix AB, within-cross tiering, p. 95).
  Tables are continuous 1–98 plus V.1–V.2 (Table 20 restored; Table 64 is
  the full-context 77-claim label-boundary table; Tables 97–98 and Figure 4
  report the within-cross tiering and workload–catch curve).
- Abstract: 200 whitespace-separated words in the current source (≤200); the
  ARR form plain-text abstract field in `paper/arr-submission-form.md` is
  synced word for word with it.
- No undefined references or citations (`??` = 0), no overfull boxes; all
  fonts embedded and no Type 3; PDF metadata carries no author (Creator
  "LaTeX with hyperref", Producer "xdvipdfmx (0.1)", CreationDate stamped in
  UTC from SOURCE_DATE_EPOCH); checked by `scripts/check_pdf_anonymity.py`
  (text, metadata and links).
- Anonymity: no author name, e-mail, earlier venue, old project name, self-
  citation or acknowledgments in the PDF text; system named GroundKern.
- aclpubcheck (final-mode build of the same sources): "All Clear!" on the
  last TeX Live run (2026-12-23); the Tectonic rebuild is checked with
  `scripts/check_pdf_anonymity.py` and the reference/log checks above.
- Widths: no table, figure or text extends beyond the text block or a column
  on any page; no figure shrunk below about 7 pt; no changed margins, line
  spacing, caption spacing or negative vertical space.
- Bibliographic check: all entries compared with official records (see
  `reference-check.md`); no missing, duplicate or wrong record.
