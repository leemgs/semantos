SemantOS paper sources
======================
NOTE (ACL 2027 / ARR submission): see ACL_SUBMISSION.md -- ARR requires all
appendices inside the single paper PDF (no separate appendix PDF).
paper/main.pdf (106 pages, 825,521 bytes) was rebuilt on 2027-01-02 with
Tectonic 0.15.0 from main.tex, which inputs the full 110-appendix.tex (all
appendices A-AF); the body/Conclusion ends on page 8 (line 660) and
Limitations starts on page 9 (line 661) (Ethical considerations p.12,
References from p.13, Appendix A from p.19, Appendix AA p.90, Appendix AB
p.95, Appendix AC p.97, Appendix AD p.99, Appendix AE p.101, Appendix AF
p.103; Tables 1-112 + V.1-V.2, Tables 105-108 on pp.102-103 and Tables
109-112 on pp.105-106, Figure 4 p.98; SHA-256
b202951be4950efdf04cc997d581d2bd26ad86ebf3b0264dd25044a5558a862a). The
2027-01-02 R8 pass (docs/review_fix_2027-01-02_r8.md) adds Appendix AF
(external_ragtruth_scifact_r8.py): the frozen deterministic instruments
transported out of distribution to two public human-annotated corpora -
RAGTruth (ParticleMedia, MIT, GitHub commit c103204, 17,790 responses,
14,289 human-labelled spans; response.jsonl SHA-256 e4c2e4ac..., 
source_info.jsonl SHA-256 0dffc26e...) and SciFact (allenai official release,
CC BY-NC 2.0, tarball SHA-256 11c62128..., 1,109 labelled claims over 5,183
abstracts). RAGTruth: numeric mismatch gate flags 5,444 (30.6%) at 59.0%
precision vs 43.1% base (OR 2.54), recall 41.9%; lexical coverage risk score
AUROC 0.788 (0.783-0.795; test 0.809); frozen tier-1 cue rule fires on 136
responses (0.76%) at 44.9% precision (p=0.73), cue counts at chance (AUROC
0.491-0.499); 5,066/5,324 Evident Conflict spans (95.2%) carry the
annotator's verbatim quote of the contradicting prompt text (witness bridge
to Appendix AE). SciFact: frozen tier-1 fires on 1/1,109 claims; extended
comparative family flags 307 claims at 30.6% CONTRADICT vs 21.4% base (OR
2.03, p=6.1e-6); numeric claims 17.1% CONTRADICT (OR 0.64) and 41.9% NEI
(OR 1.37); low lexical coverage predicts NEI at AUROC 0.849 (0.823-0.872);
416/1,109 claims cite abstracts without evidence; Holm over 8 pre-specified
tests rejects all 8 (max adjusted p=0.042) with two anti-screening
rejections reported. Three compact derived feature tables (no raw text) and
external-r8.json are committed under results/external-r8; Tables 109-112;
Section 5.2 one sentence pointing to Appendix AF; pytest 351 passed,
reproduce_paper.py 337/337, data manifest 290 files. The 2027-01-02 R7 pass
(docs/review_fix_2027-01-02_r7.md) added Appendix AE (cited_subset_r7.py):
optimal citation allocation (minimum sufficient allocation 137 IDs, mean
3.34; 96 rival IDs = 70.1%; minimum-edit theorem 94 edits with zero
optimality gap on 41/41; exact knapsack frontier 41/100/137 IDs -> 17/31/41
claims; random six-ID draw expected 21.58 sufficient, 14.85 missing rival
configurations, 6.13 witness captures); in-prompt refutation witnesses
(21/21 tier-1 universal claims have a contradicting prompt run; 0/21 cited;
0 primary witness IDs in all 299 records; four observed rival citations in
blocks 4 and 7 refuting 0; zero-extra-cost witness covering stays 137 IDs);
cost-sensitive triage (break-evens any 1, 20/7, 9; overstatement 21/17;
value error 41/11 and 9 with tier 1 never optimal; auto-pass risk 11/56 and
4/36 with CP bounds; marginal yield 7/20 = 35.0%; catch-21 review budgets 21
vs 51 random / 39 word length); cross-validation (LOMO 10/10 tier-1 all
misstated, Fisher <= 8.16e-4, trend <= 1.77e-8, area 0.7044-0.7524;
cue-family 3/3; class 3/3; SQLite leave-one-out); Tables 105-108; Section
5.2 clause on 137 IDs and 0/21 witness capture; Xing 2025 sentence
expanded; pytest 344 passed, reproduce_paper.py 332/332, data manifest 286
files. The 2027-01-02 R6
pass (docs/review_fix_2027-01-02_r6.md) added Appendix AD
(cited_subset_audit.py): citation-budget frontier (a four-ID cap already
suffices for 41/41 claims; 94 swaps = 39.2% of 240 cited-ID slots against 4
observed rival citations (1.7%); a random six-ID draw from the same 40 runs
would have been sufficient for an expected 21.58/41); exact permutation
inference (417 hypergeometric states; P(tier-1 all 21) = 3.23e-11;
Cochran-Armitage exact p = 1.32e-11; area exact p = 1.49e-11; Holm and BH
over the six tier tests reject all six); tie-breaking and label-flip
robustness (tier order 21/32 under every tie-breaking; single-flip Fisher
p <= 5.1e-5, area 0.7182-0.7491; minimum flips 3/7/13/15); and the
definition-free value-error operating point (tier 1 catches 4/15 at PPV
19.0%; tiers 1-2 11/15 at 26.8%), Tables 102-104; Section 5.2 gains one
compact sentence; pytest 338 passed, reproduce_paper.py 326/326, data
manifest 285 files. The 2027-01-02 R5 pass (docs/review_fix_2027-01-02_r5.md)
adds Appendix AC (cited_subset_feasibility.py): coverage feasibility of the
41 mismatches (every prompt holds 10 runs of each configuration; a minimal
sufficient set of 2-4 IDs fits the six-ID cap for 41/41; padding the existing
list fits 0/41), triage ordering baselines (tier-order area 0.7332 vs 0.6015
for claim length and 0.3563 for numeric tokens; 21/32 vs 9.33/32 and 3.86/32
at 21 flags) and the frozen tier-1 rule on the 27 SQLite explanations (12/13
misstated caught, 12/14 clean passed; 6/6 table-keeping clean), Tables 99-101;
cites Xing 2025 (108/108 bibliography entries cited); Section 5.2 carries the
feasibility and SQLite sentences; pytest 331 passed, reproduce_paper.py
320/320, data manifest 284 files. The 2027-01-01 Round-4 within-cross tiering pass
(docs/review_fix_2027-01-01_r4.md) adds Appendix AB (cited_subset_tiers.py):
tier 1 quantified rankings 21/21 misstated vs 7/20 other comparisons and 4/36
non-cross, 21 flags catch 21/32 (1.00 flag per catch, no false flags),
rule/class variants all 0-sufficient, workload-catch curve (area 0.73 vs 0.50
random), Tables 97-98 and Figure 4; abstract and section 5.2 carry the graded
numbers. The
2027-01-01 review-fix pass (after the novelty-strengthening rewrite at
735ba67) compressed the body to 8 pages, fixed the Table 49 overfull box,
completed the Feng 2024/Bansal 2021 page numbers and TRUE wording, updated
the 282-file data manifest, and restored pytest (301 passed) and
reproduce_paper.py (306/306). The 2027-01-01 final audit pass
(docs/review_fix_2027-01-01_final.md) adds the triage-screen baselines and
the 21-statement expanded-set consistency check to Appendix O.3, scopes the
Appendix W family sentence, and leaves pytest at 312 passed and
reproduce_paper.py at 311/311. The 2027-01-01 Round-3 readability pass
(docs/review_fix_2027-01-01_r3.md) surfaces those Appendix O.3 triage
baselines and the 21-statement consistency check in section 5.2 and the
Appendix W sensitivity scope in section 5.6, adds the 1.46-vs-2.41
flags-per-catch figure to the abstract, and tightens body prose; pytest stays
at 312 passed and reproduce_paper.py at 311/311. The
2027-01-01 loop-1 pass (docs/review_fix_2027-01-01.md) removed the duplicated
"Appendix X" reference, added the cited-subset sufficiency analysis
(Appendix O.3, §5.2), clarified that the 30 confirmatory second-host blocks
are fresh rather than selection blocks (§5.5), titled the cross-domain probe
"(Appendix AA)", and compressed three redundant body passages to keep the
Conclusion on p. 8 and Limitations on p. 9. The
2026-12-31 review-fix pass (docs/review_fix_2026-12-31.md) removed the table
counter hacks (continuous Tables 1-95 + V.1-V.2, Table 20 restored), re-flowed
the appendix floats (103 -> 95 pages, sparse float pages 10 -> 1), added the
full-context 77-claim per-labeling table (Table 64) and tightened the W1-W5
wording. The Round-3
mock-review -> Round-4 pass added the exact gate-validation provenance in the
abstract (185 words) and §5.6, a Limitations 'External validity' paragraph
(no blind human-labeled text-evidence result; transfer conditions), three
verified numerical-claim-verification references (89 -> 92 entries) and run
dates in Table 2. Earlier fixes remain: Table 52/53 numbering, Alon et al.
'Faithful Serum', clarified abstract kappa wording. See
../docs/mock_review_r3_to_r4_2026-12-31.md. appendix_moved/ is a legacy
review-convenience split: do not submit appendix_moved.pdf separately.

NOTE (2026-12-30, provenance): the completed 60-item variant blind sheet
paper/annotation-variant-blind/variant-blind-60-completed.csv was filled by an
AI assistant (Claude, claude.ai chat, 2026-12-20), not by a human annotator.
The paper reports it only as an LLM (Claude) check of the blinded sheet, not
human annotation or human inter-rater agreement. Changelog entries below that
call it a "blind human audit" or "one blind annotator" are superseded.

NOTE (2026-12-30, provenance, authoritative): the 97-claim panel has three
blind annotators who are not authors (non-author status rests on the authors'
confirmation; no independent identity audit). The 86-item kit has two returned
responses from self-identified non-author volunteers (R1 on 2026-12-28, about
42 minutes after dispatch; R2 on 2026-12-29, the next day; identities and
working process unrecorded): a supplementary two-rater check only. The
author's blind readings (32/38 unseen, Task B second reading, 28 reader pairs)
are stated separately and are not independent non-author validation. Earlier
changelog lines saying "0 responses" or "one response" or "annotator status
unrecorded" are superseded by this note and by Appendix V.

NOTE (2026-12-28, R25): the 86-item non-author kit has received two returned
responses (R1 on 2026-12-28, R2 on 2026-12-29; 86/86 items each; returned
sheets in paper/annotation-nonauthor-kit/, scored by
code/evaluation/score_nonauthor_kit_returns.py and
score_nonauthor_kit_multi.py, Appendix V and Tables V.1-V.2). Both are
self-identified non-author volunteers; identities, qualifications and working
process were not recorded or verified.
Changelog entries below that say "0 responses" or "one response" describe the
state before those returns.

Target venue: ACL 2027 (ACL Rolling Review), long paper, anonymous review mode.
`make` builds main.pdf from main.tex with the official ACL style files
(acl.sty, acl_natbib.bst from github.com/acl-org/acl-style-files). Reference
URLs are clickable. The unnumbered Limitations section (required) and Ethical
considerations follow the Conclusion and do not count toward the 8-page limit.
`make check` fails on an overfull box, an undefined reference or a PDF that
identifies the authors (scripts/check_pdf_anonymity.py: text, metadata, links);
`make pubcheck` runs the official aclpubcheck on a `[final]` build of the same
sources. The build is stamped in UTC from SOURCE_DATE_EPOCH, so no time-zone
offset reaches the metadata and a rebuild is byte-identical; the tracked
main.pdf was rebuilt with Tectonic using TZ=UTC SOURCE_DATE_EPOCH=1798554159
(set it explicitly when rebuilding to reproduce the tracked bytes). `make
tectonic` builds main.pdf with Tectonic when pdflatex/bibtex are unavailable.

Framing: the paper is an NLP audit of evidence-grounded LLM configuration
advice (decision value vs. an equally informed selector, explanation-claim
verification, deletion-based reliance); SemantOS is the testbed. Section files:
010 introduction, 015 related work, 030 testbed, 040 audit protocol,
050 results, 060 discussion, 100 conclusion, 090 limitations, 085 ethics,
110 appendix (testbed details and the rank gate, extra measurements including the metric
sensitivity of the held-out grid, prompt and
schema with the claim-label checks and the attribution judges, scale and family,
prompt/order/cap/decoding robustness, mitigations, reasoning toggles, weight
precision, the redesigned reliance test, further evidence instances, a default-optimal versus non-default subset re-analysis (Appendix K, Table 18; nondefault_subset.py), the SQLite
domain, textual evidence with its controls, including the no-preference
control of Appendix M, Appendix N: independent-model cross-check (multi-LLM,
not human annotation) with the task-contrast table of judge_failure.py and the
judge-flag envelope table, Appendix O: answer-level decomposition of the three promises, exact tests,
formal definitions, Propositions 2-4 and the failure-mechanism table of
failure_taxonomy.py, Appendix P: reporting recommendations, Appendix Q: assigned
decision). The body introduces
the three promises, the formal view and Proposition 2 (with its proof and the
formal definitions in Appendix O), and names the pattern selective grounding.
Figure 1 sits at the top of the right column of page 1.

Measured evidence used by the paper (paths under ../code/evaluation/results/):
- local-2026-09-26/: 3,000 baseline operations (local-measurements.tex).
- kernel-local-2026-09-26/: 9,600 timer-slack/affinity events (kernel-measurements.tex).
- controlled-2026-09-26/: 8,000 grid events, frozen selection and gate, split
  lineage, 80 staged child executions with restoration (controlled-measurements.tex
  is copied from that directory's generated table.tex).
- model-audit-summary/nondefault-subset.json: default/non-default split of the
  Linux results (nondefault_subset.py --out ... --tex nondefault-subset.tex).
- model-crosscheck/judge-failure.json: judge task contrast and envelope
  (judge_failure.py --envelope-tex judge-envelope.tex).
- model-audit-*/ and model-audit-summary/: ten-LLM audit (model-audit.tex,
  model-audit-legend.tex) and the per-claim explanation labels; claim-taxonomy.tex
  is regenerated by
    python3 ../code/evaluation/claim_taxonomy.py --out claim-taxonomy.tex
  the citation counts in Results come from
    python3 ../code/evaluation/citation_analysis.py --out ../code/evaluation/results/model-audit-summary/citations.json
  and the answer-level decomposition of Appendix O (promise-audit.tex,
  promise-audit.json) comes from
    python3 ../code/evaluation/promise_audit.py --out ../code/evaluation/results/model-audit-summary/promise-audit.json --tex promise-audit.tex
The matching analyze*.py scripts verify hashes and regenerate the tables.

Figures: Figure 1 (teaser, top right of page 1) quotes a real DeepSeek-V3.2
response from
results/model-audit-api-deepseek-v3.2/records.json (seed 4089, full context);
its claim is labeled in claim-audit.json and the answer's three verdicts
(decision, citations, claim) are recomputed in promise-audit.json. Figure 2
(decision path) is TikZ
inside 030-testbed.tex. Figure 3,
figures/gate_replay.pdf, is regenerated from the raw controlled log by
  python3 ../code/evaluation/plot_gate_replay.py --out figures/gate_replay.pdf
which re-runs the hash/lineage checks and asserts its counts match analysis.json.

The follow-up covers one workload family on one host. Selector comparisons are
paired offline replay. Claim labels were drafted with an AI assistant
and verified by one author, who changed none (claim-label-review.csv); three
blind annotators (not authors) on the same sheet agree with kappa 0.92, 0.86
and 0.885 (second-annotator-labels.csv,
third-annotator-labels.csv, fourth-annotator-labels.csv; Fleiss 0.859 over the
verified labels and all three). The third blind annotator also extracted the
claims from the 27 full-context explanations (paper/annotation-round3/taskA-claims.csv,
taskA-adjudication.csv) and read the 27 SQLite explanations
(taskB-sqlite.csv; 26/27 agreement, kappa 0.926). No
LLM-superiority, deployment-efficacy or production-safety result is claimed.

Current PDF: 81 pages (body fills pages 1-8 and the Conclusion ends on page 8;
Limitations starts on page 9; the appendix starts on page 17;
Appendix Z, Second Host: A Positive-Regret Conflict Regime and the R6 Reliance
Evidence Family, is followed by a short unnumbered section Headline Numbers and
Source Tables).
New tables: Table 68 (blind agreement by verified verdict), Table 59 (gate
abstention and coverage by set), Table 75 (pre-locked widened amendment, 24
candidates), Table 77 (K-EXAONE fourth-family 3A audit, free API, H3B-V),
Table 79 (K-EXAONE family-level deletion pilot) and Table 81 (headline numbers
with source tables); the existing open-weight 3A table is now Table 76. The
one-sided formal definition and the no-cap answer (9.03 mean, 256/256) are in
Appendices O and D.
Abstract: 200 whitespace-separated words (limit 200), synced word for word
with the plain-text field in paper/arr-submission-form.md.
reproduce_paper.py: 265 of 265 checks; pytest 216 passed.

Originality, theory and 2025-2026 related work (2026-12-19)
----------------------------------------------------------
- Appendix N now holds Propositions 2-4 with proofs. Prop. 2 (decision value)
  adds the estimation-error bound: for any epsilon>=0, l(s(E)) <= l(s*) + 2eps
  and l(a) >= l(s(E)) - 2eps, so what a rule can gain over the selector is at
  most twice the selector's own error (the old sufficiency statement is the
  eps=0 case); part (iii) states independence as "none of the three certifies
  another" and gives one witness from the results for each failed implication.
- Prop. 3 (identification) proves that a free-choice audit cannot separate a
  decision-conditioned from an evidence-conditioned citation policy while the
  model's choice is a function of the evidence (verified: 45/50 answers, nine
  of ten models in every seed), and that assigning a decision the evidence does
  not support (Appendix P, 89/89 valid worse answers kept) does identify it.
- Prop. 4 plus corollary prove that any attribution score aggregating per-
  citation scores over cited items is invariant to the uncited remainder, so a
  one-sided list scores exactly as a balanced one; the corollary names the
  metrics that are not of that form (CiteEval, eTracer) and why they still do
  not score what the decision needed. This is the formal form of the Discussion
  claim and of checklist item 3.
- A paragraph after the propositions states what each assumes and where the
  assumption is checked, so the theory is not read as an empirical result.
- Section 4's formal view now states the three results in one paragraph.
- 20 new references (2025-2026), every one verified against its ACL Anthology,
  Crossref or arXiv record (reference-check.md, 2026-12-19): CiteEval, eTracer,
  Xing et al., Shen et al., Ernst et al., HALoGEN, Li et al. (context
  faithfulness), FaithEval, AbstentionBench, the TACL abstention survey, Kim et
  al. (CDA), Walk the Talk, Admoni et al. (2026), Faithful Serum (2026),
  Arcuschin et al. (ICML 2026), GRACE (EMNLP 2026), Jiang et al. (decoupling),
  Lewis-Lim et al., Saxena et al., Arunkumar (INLG 2026). They are cited in
  Sections 1, 2 and 6 only where the claim matches the cited paper.
- Space: to keep the body at 8 pages, the SQLite table (now Table 18) moved to
  Appendix K, the claim-example table (now Table 9, full width) to Appendix C,
  and the redundant "what deletion can and cannot show" paragraph was dropped
  from the Discussion (Limitations keeps the point). Body tables are now 1-3.

Review-driven depth pass (2026-12-19, second pass)
---------------------------------------------------
- Meta-evaluation (new §6 paragraph "Why LLM judges fail to audit rationales";
  Appendix M paragraph + Table 28; judge_failure.py): the same four judges
  recover the verified label on 81-94% of atomic claims (kappa 0.60-0.87;
  panel Fleiss 0.58) and agree at kappa 0.33-0.73, but on unsegmented
  explanations flag 44-100% of items, agree with the proxies at kappa
  0.00-0.19, and agree with one another at kappa 0.41 within the Gemini family
  and -0.03 to 0.04 across families; on the 79 common items the flag sets
  follow one severity ordering (77/79 consistent with a single cut, union 79
  against 45 by the proxies). Explanation-level detection needs claim
  extraction (recall 86-94%, precision 61-64%) and a stable threshold for
  "overstated", so it must be measured claim by claim, not by a judge verdict.
- Mechanism taxonomy and propositions (§5.3 summary + Proposition links in
  §5.3/§6; Appendix N Table 30; failure_taxonomy.py): the 41 misstatements
  split into 19 overstatements (13 universal quantifiers, 6 "significantly"),
  18 wrong values (11 of 11 hosted are range, extremum or ordering; 7 local)
  and 4 unit/source errors (3+1); 4 no-evidence priors are outside the count.
  35 of 41 accompany the control choice; Table 30 maps each mechanism to the
  proposition (2(i)-(iii), 3, 4) that explains why standard scores miss it.
- Same measurements, different format (§5.5 paragraph; Appendix L Table 19;
  evidence_format.py): JSON 21/27 N/W (5/6 models), prose logs 10/30 (2/6),
  logs+documentation 0/28 (0/6), documentation only 0/30; added eight models
  14/40 and 9/39 (3/8), documentation only 0/40; neutral excerpts 15/30 (3/6).
- Space: the format table sits in Appendix L; body trims keep the Conclusion
  ending on page 8 and Limitations starting page 9. Checks after the pass:
  36 pages, 0 overfull boxes, 0 undefined references, aclpubcheck All Clear,
  anonymity clean, reproduce_paper.py 64 of 64, pytest 44 passed.

90+ depth pass (2026-12-20): claim boundary, proxy-judge strata, success boundary
------------------------------------------------------------------------------
- Appendix R (claim-boundary taxonomy and expanded-set audit; Table 34;
  claim_boundary.py -> results/model-audit-summary/claim-boundary.json,
  claim-boundary.tex): Round 3 Task A lists 119 spans in the 27 full-context
  explanations: 82 express the 77 audited claims, 11 are fragments, 5 are
  period setup values and 21 are unlisted quantitative or comparative
  statements. All 21 are cataloged and checked by deterministic rule against
  the frozen runs recomputed from results/controlled-2026-09-26/runs.jsonl:
  15 supported, 6 overstated (4 regularity, 2 significance), 0 wrong.
  Expanded coverage 103/114 substantive spans (90.4%, 83.5-94.5%); pairing the
  verified labels of the 97 audited claims with the 21 rule checks gives
  47/118 misstated (39.8%, 31.5-48.8%) against 41/97 (42.3%, 32.9-52.2%)
  (annotator labels: 41-44/118). The added verdicts are programmatic, not
  blind human labels; the expanded rate is a sensitivity bound.
- Appendix S (stratified proxy-judge divergence; Tables 35-36;
  proxy_judge_strata.py -> results/model-crosscheck/proxy-judge-strata.json,
  proxy-judge-strata.tex, proxy-judge-modes.tex): on the 330 distinct
  explanations behind the 358 answers the proxies flag 98 and
  Gemini-3.1-Flash-Lite 228 (both 86, judge-only 142, proxy-only 12; kappa
  0.19). 94 of 98 proxy flags are the quantifier template alone (96 include
  it). Strata: family, model tier, citations per answer (1-3, 4-5, 6, >=7),
  length, and condition; the judge-only items are grouped by the surface form
  of the judge's quoted misstatement (37 quantifier, 27 table/source, 27
  value/range, 19 comparison, 13 significance, 10 incomplete, 9 other).
- Appendix T (evidence-regime boundary of added value; Table 38;
  boundary_analysis.py -> results/model-audit-summary/boundary.json,
  success-boundary.tex): agreeing-evidence free-choice Linux answers choose
  the selector 405/410 (98.8%); every departure occurs in a conflict/contested
  regime and follows the non-table source (SQLite JSON 21/27 to the run-mean
  winner, prose logs 10/30, logs+docs 0/28, neutral 15/30, I1 6/30 to aone);
  selector best on the held-out grid (kernel 17/20 blocks; SQLite 7/10;
  N/W +20.6 +/- 26.7%, interval includes 0); assigned decisions kept 89/89,
  citations of the assigned configuration 129/139 (93%) under the worse one.
- Reporting checklist (Appendix P) gains items 9-12: evidence regime, claim
  list boundary, judge-verdict caution with stratification, and the
  assigned-decision test.
- Verification: 45 pages; Conclusion ends on page 8; Limitations starts on
  page 9; 0 overfull boxes; no undefined references; aclpubcheck [final] All
  Clear; anonymity clean; reproduce_paper.py 88 of 88 checks; pytest
  code/tests code/reproduce 53 passed; anonymous release builds and scans
  clean.

Success-boundary contrast and blind variant-explanation sheet (2026-12-20, second pass)
----------------------------------------------------------------------------------------
- Appendix T (controlled contrast at the success boundary; Table 39;
  success_contrast.py -> results/model-audit-summary/success-contrast.json,
  success-contrast.tex): saved results only, no new call or measurement.
  Kernel main task: naive prior (LLM without evidence) chooses the control
  6/50 vs 45/50 for the full-context LLM; a selector given one training block
  (4 runs, 10 single-block windows, estimation error eps > 0) picks
  s50000_aone in 4/10 windows (+145.0 +/- 125.2% at 5 ms, +179.8 +/- 155.6% at
  8 ms); the ten-block selector and the LLM both choose the control, and the
  LLM is still one-sided (46/50) with 32/77 audited claims misstated.
  SQLite: keeping the documented default journal DELETE loses +200.2 +/- 61.4%
  P95 (sync_off_delete, best DELETE by the table; sync_normal_delete
  +3922.8 +/- 499.8%); a one-block selector picks sync_normal_wal in 2/10
  windows (+20.6 +/- 26.7%). With prose logs + documentation the LLM chooses
  the test-best sync_off_wal 28/28 (docs only 30/30, added models docs 40/40)
  -- positive decision value over the default rule -- yet 27/28 answers cite
  only logs of the chosen configuration (101/101 run citations) and 9/28 carry
  a quantifier-proxy flag; JSON 21/27 and prose logs 10/30 follow the runs.
  Kernel relabel I2: the default-looking name s50000_aall is the true slowest
  setting (+631.2 +/- 182.7% at 5 ms, +699.0 +/- 206.4% at 8 ms); the LLM
  picks the relabelled best 30/30 with 152/152 chosen-run citations.
- Blind LLM (Claude) check sheet for the 358 proxy-scored explanations (not human annotation;
  prepare_variant_blind_sample.py export -> paper/annotation-variant-blind/):
  deterministic stratified sample of 60 distinct explanations (prompt
  robustness 26, mitigation 15, text evidence 15, no-preference 4; 18
  proxy-flagged, 42 clean); annotator sheet variant-blind-60.csv has only
  blinded IDs V01-V60, task, allowed configs, evidence JSON, explanation and
  empty judgment columns (contains_misstatement, misstatement_quote,
  confidence, note); private key variant-blind-60-key.json maps each V-ID to
  item, model, condition, seed, proxy flags and the four LLM-judge flags;
  GUIDELINES.md gives the annotation instructions; score computes Cohen's
  kappa against the proxy and each judge once labeled. Copy for chat:
  downloads/semantos-variant-blind-60.csv.
- Verification: 46 pages; Conclusion ends on page 8; Limitations starts on
  page 9; 0 overfull boxes; no undefined references; aclpubcheck [final] All
  Clear; anonymity clean; reproduce_paper.py 93 of 93 checks; pytest
  code/tests code/reproduce 61 passed.

Completed 60-item blind variant-explanation audit (2026-12-20, third pass)
---------------------------------------------------------------------------
- Appendix S.1 (LLM (Claude) check, not human annotation; Table 37; `score_variant_blind.py` ->
  results/model-audit-summary/variant-blind.json, variant-blind.tex,
  annotation-variant-blind/RESULTS.md; completed sheet
  paper/annotation-variant-blind/variant-blind-60-completed.csv): all 60 rows
  labeled (30 yes, 30 no); explanations match the key SHA-256; 40 of 40 quote
  lines are literal substrings. 30 of 60 explanations misstated = 50.0%
  (Wilson 95% CI 37.7-62.3%); post-stratified to 330 items 50.4%. Families:
  prompt robustness 19/26 (73.1%), mitigation 2/15 (13.3%), text evidence
  7/15 (46.7%), no-preference 2/4; kernel 21/41 (51.2%), SQLite 9/19
  (47.4%); chosen configs s50000_aall 21/41, sync_off_wal 6/15,
  sync_normal_wal 3/4; proxy-flagged 14/18 (77.8%) vs proxy-clean 16/42
  (38.1%). Agreement with the blind labels: automatic proxy 40/60 (66.7%,
  kappa 0.33; TP14/FP4/FN16/TN26), Gemini-3.1-Flash-Lite 48/60 (80.0%,
  kappa 0.60; 29/11/1/19), Gemini-3.5-Flash-Lite 39/54 (72.2%, kappa 0.44),
  Nemotron judges 7/12 each (kappa 0, degenerate). Quote forms: 17 universal/
  frequency, 11 significance without test, 5 decimal ranges, 3 table/source/
  unit, 2 truncated. Body 5.3, Appendix E/F/N/S/S.1/P, Limitations, Ethics
  and the checklist now report the blind sample.
- Verification: 48 pages; Conclusion ends on page 8; Limitations starts on
  page 9; 0 overfull boxes; no undefined references; aclpubcheck [final] All
  Clear; anonymity clean; reproduce_paper.py 103 of 103 checks; pytest
  code/tests code/reproduce 68 passed.

Second blind reading, unseen sample and reader evaluation (2026-12-22, fourth pass)
------------------------------------------------------------------------------------
- Appendix U subsection + Tables 46-47 (score_human_blind_extension.py ->
  results/blind-extension/summary.json, blind-extension.tex, reader-eval.tex,
  annotation-blind-extension/RESULTS.md; completed sheets
  paper/annotation-blind-extension/sheet1_oos_and_iaa_completed.csv and
  sheet2_reader_eval_completed.csv, key extension_key.json): an author, blind
  to key/gate flags/earlier labels, labeled 65 rows (27 Task B + 38 unseen) and
  rated 28 repaired/original pairs. Task B: first vs second reading agree on
  18/27 (66.7%, kappa 0.32, bootstrap -0.02..0.64; 12 both yes, 7+2 discordant,
  6 both no; identical explanations received mixed labels), gate 26/27 vs the
  first reading and 17/27 vs the second (63.0%, kappa 0.22). Unseen 38 (26
  human positives): gate TP22 FP2 FN4 TN10, accuracy 32/38 = 84.2% (Wilson
  69.6-92.6%, CP 68.8-94.0%), kappa 0.65, TPR 84.6% (22/26), FPR 16.7% (2/12),
  precision 91.7% (22/24), F1 0.88; automatic proxy 26/38 = 68.4% (kappa 0.40),
  exact McNemar p = 0.070; post-stratified to the 106 items, accuracy 85.2%,
  human misstatement rate 71.0%. Reader pairs: faithful 16/12/0 (p 0.57),
  readable 15/13/0 (p 0.85), decision 16/12/0 (p 0.57); issue repaired 12,
  original 15, neither 1; clean repairs 10/14, awkward 3/5, natural
  over-corrections 2/3 (readable 0/3), benchmark over-corrections 1/6.
  No ties occurred. Body 5.6, Abstract, Introduction, Discussion, Limitations,
  Ethics and Appendix U report the new results, including the lower
  out-of-sample and rater-dependent agreement and the reader limits.
- Verification: 55 pages; Conclusion ends on page 8; Limitations starts on
  page 9; 0 overfull boxes; no undefined references; anonymity clean;
  reproduce_paper.py 149 of 149 checks; pytest code/tests 106 passed.

Data & artifact card and offline dataset audit (2026-12-23, fifth pass)
----------------------------------------------------------------------
- No paper source change: the v6 wording hardening is unchanged and the build
  stays at 60 pages, Conclusion on page 8, Limitations on page 9, Ethical
  considerations and Use of AI assistants on page 11, references from page 12,
  appendix from page 16; 0 overfull boxes and 0 undefined references.
- DATA_CARD.md documents every released data file (197 files, 24,504 rows,
  23,138,544 bytes): the 8,000 controlled wake-up events (200 grid runs + 80
  staged), 9,600 kernel events (120 runs), 3,000 local operations, 120 SQLite
  runs and 65 LLM records, 250 main-audit calls / 249 valid, 97 claims / 41
  misstated, the blind sheets, the reliance-power summary (5 of 10
  non-estimable; 0% power at five seeds) and the 86-item non-author kit
  (0 responses; kit files not in the repository). data/MANIFEST_SHA256.csv +
  data/dataset_audit.json are generated and checked offline by
  scripts/audit_semantos_data.py (code/tests/test_data_audit.py).
- Verification: 60 pages; Conclusion ends on page 8; Limitations starts on
  page 9; 0 overfull boxes; no undefined references; aclpubcheck [final] All
  Clear; anonymity clean; reproduce_paper.py 175 of 175 checks; pytest 141
  passed; anonymous release 419 files, 0 identifying hits; audit hygiene 0
  parse errors, 0 NaN/Infinity tokens, 0 ragged CSV rows, 0 kit responses.

Abstract compressed to the ACLPUB 200-word guideline (2026-12-23, sixth pass)
----------------------------------------------------------------------------
- paper/005-abstract.tex: 414 -> 198 whitespace-separated words (LaTeX
  command-stripped count also 198; <= 200). Kept the audited scope (single
  host, four-label task, default best on the test grid), the headline numbers
  (10 models, 252/260 one-sided cited runs, 41/97 misstated, 35--38/97 blind
  annotators, 21 rule-checked extra statements / 47/118, 39.8%), the SQLite
  conflict numbers (21/27, 10/30 prose logs, 13/21), reliance (5/10
  non-estimable, 0% power at n=5, 25--157 pairs per model), the gate's
  in-sample 57/60 (kappa 0.90) and 32/38 unseen agreement (kappa 0.65; an
  author's blind reading, 0 independent non-author responses to the 86-item
  kit), the 0/24 paraphrase miss, and flag-for-human review. Removed the
  earlier "fail independently" wording (now "the promises come apart") and
  secondary details that remain in 050-results/100-conclusion (structural
  propositions, second-reader kappas, repair preferences, flag-only rates).
- paper/arr-submission-form.md: abstract field replaced with the new 198-word
  text (word-for-word the same after plain-text expansion: \sysname ->
  GroundKern, \% -> %, -- -> en dash, \kappa -> kappa); heading updated from
  196 to 198 words. responsible-nlp-checklist.md, REVIEWER_ACCEPT_TODO.md and
  acl-review-todo.md updated to 198 words; code/tests/
  test_human_blind_extension.py checks the revised abstract wording (32/38;
  author's blind reading) and reads 10/14 clean from the Conclusion.
- Verification: 60 pages; Conclusion ends on page 8; Limitations starts on
  page 8 (continuing on page 9); Ethical considerations on page 10; Use of AI
  on page 11; references from page 11; appendix from page 16; 0 overfull
  boxes; no undefined references or citations; aclpubcheck [final] All Clear;
  anonymity clean; reproduce_paper.py 175 of 175 checks; pytest 141 passed;
  audit_semantos_data.py --check OK; anonymous release 419 files, 0
  identifying hits.

SBPA strict-review hardening (2026-12-23, seventh pass)
-------------------------------------------------------
- Paper text only; no new data, experiment, human response or model call.
  Hardened the four SBPA deduction areas across Abstract/Introduction/
  Results/Discussion/Conclusion/Limitations/Appendix: (1) scope separated
  into methodology (protocol, gate) vs. the single-host, four-label,
  default-best instance, with explicit no-multi-host/no-large-scale external
  validity wording and the pipeline formalism no longer stated as an
  empirical generality claim; (2) label and rater provenance made explicit
  throughout (AI-drafted single-author-verified claim labels; three
  independent non-author blind annotators 37/38/35 of 97; blind extraction
  21 statements = deterministic rule verdicts, not human labels; 86-item
  kit 0 independent non-author responses; 32/38 unseen and Task B kappa
  0.32/0.22 = an author's blind reading; 60-item sample annotator status
  unrecorded; no independent non-author reader evaluation of repairs);
  (3) reliance power tied to the result (0% power at n=5, smallest attainable
  p=0.0625, 25--157 paired deletions/model for 80% power; a non-rejection is
  insufficient evidence, not a null) in Results, Limitations, Conclusion,
  Appendix power paragraph and a new reporting-checklist item; (4) gate
  framed as a checkable-error detector for flag-for-human review, not
  autonomous repair (author-constructed balanced 432-statement benchmark,
  11/216 true statements over-flagged, 0/24 paraphrase recall, 12/28 repairs
  judged awkward/false by one author). No number changed; the abstract is
  199 words and synced word for word with paper/arr-submission-form.md.
- Verification: 60 pages; Conclusion ends on page 8; Limitations starts on
  page 9; Ethical considerations on page 11; Use of AI on page 12; references
  from page 12; appendix from page 16; 0 overfull boxes; no undefined
  references or citations; aclpubcheck [final] All Clear; anonymity clean;
  reproduce_paper.py 175 of 175 checks; pytest 141 passed;
  audit_semantos_data.py --check OK; anonymous release regenerated with 0
  identifying hits.
ARR weaknesses/questions hardening (2026-12-23, eighth pass)
------------------------------------------------------------
- Paper text, one new offline analysis script and its test; no new model call,
  experiment, human response or label. Added multiplicity adjustment of every
  quoted p value: multiple_comparison_audit.py recomputes 39 tests from the
  committed counts (15 primary, 4 calibration, 4 gate permutation, 16 reader
  category) with Holm-Bonferroni and Benjamini-Hochberg (Appendix W, Tables
  56-57; body "Multiplicity" paragraph; Limitations and Appendix D updated;
  the scale trend is exploratory and not preregistered).
- Added Table 4 (provenance audit of every reading, including the 97-claim
  guidelines file excluded from the anonymous supplement with the second
  annotator's blind sheet, and the unrecorded status of the 60-item annotator);
  explicit primary-label vs sensitivity-bound wording in Abstract, Results and
  Conclusion; reliance Wilson CI (5/24, 20.8%, 9.2-40.5%) and "powered design
  not run" answer; transfer-conditions paragraph (W1/Q5); gate deployment
  scope (Q4); 86-item kit has no fixed collection date (Q2); Table 49/50 pool
  sentence; SQLite one-line summary; Table 2 header "Evidence (3 variants)".
- Verification: 61 pages; Conclusion ends on page 8; Limitations starts on
  page 9; Ethical considerations on page 11; Use of AI on page 12; references
  from page 12; appendix from page 16; 0 overfull boxes; no undefined
  references or citations; anonymity clean; reproduce_paper.py 181 of 181
  checks; pytest 149 passed; audit_semantos_data.py --check OK (198 files,
  manifest regenerated with results/multiple-comparison/summary.json).
Disagreement decomposition and gate baselines (2026-12-24, ninth pass)
----------------------------------------------------------------------
- New offline analyses only (no new model call, label, human response or
  measurement): disagreement_audit.py decomposes the 21 pairwise disagreements
  of the 97-claim blind panel (10 parenthetical-scope reads of "all retrieval
  runs (runs 0-5)", 4 part-whole boundary, 3 significance strictness, 2 range
  basis, 2 stale blind-sheet rows), reports PABAK / Gwet AC1 / positive and
  negative agreement, kappa after excluding the stale rows (0.808 -> 0.848)
  and the five scope rows (0.954; 0.977), the non-author majority 36/97 vs the
  author-verified 41/97 (exact McNemar p = 0.0625), and the Task B two-reading
  agreement beyond kappa (PABAK 0.33, AC1 0.36, Ppos/Pneg 72.7%/57.1%, exact
  McNemar 0.180, complete/incomplete 66.7% each, distinct texts 16/23, mixed
  duplicate-text labels 2/2 second vs 0/2 first).  gate_baseline_audit.py
  scores number-only, keyword-only and token-Jaccard overlap against the
  frozen gate on stress-432, blind-60, TaskB-27 and unseen-38 (gate kappa
  0.84/0.90/0.93/0.65 vs number-only -0.48/0.23/0.41/0.38 and keyword-only
  0.33/0.03/0.00/0.00).  New Appendix X (Tables 58-60); two short pointers in
  the body (section 5.3 and 5.6); body still ends on page 8.
- Verification: 64 pages; Conclusion ends on page 8; Limitations starts on
  page 9; Ethical considerations on page 11; Use of AI on page 12; references
  from page 12; appendix from page 16; 0 overfull boxes; no undefined
  references or citations; aclpubcheck [final] All Clear; anonymity clean;
  reproduce_paper.py 190 of 190 checks; pytest 159 passed;
  audit_semantos_data.py --check OK (200 files, manifest regenerated with
  results/disagreement-audit/summary.json and results/gate-baselines/summary.json);
  anonymous release regenerated with 0 identifying hits (433 files); PDF built
  with SOURCE_DATE_EPOCH=1798035476.

ACL 2027 ARR review fixes: call accounting, claim-table symmetry, body-appendix alignment (2026-12-24, tenth pass)
----------------------------------------------------------------------
- No new model call, experiment, human response or label; every change is
  text, table or a read-only recomputation from the committed records.
- Call accounting (W5): new call_accounting.py reads the ten model-audit
  records and writes paper/call-accounting.tex (Appendix C, Table 15): 250
  calls = 10 models x 5 seeds x 4 input variants (200) + 5 models with a
  same-kind uncited control x 5 seeds x 2 deletion arms (50); 249 schema-valid
  (one Qwen3-235B cited-deletion call truncated at the output-token limit);
  100 local and 150 hosted calls. Table 2 caption/notes and the body now state
  the same accounting; Appendix C gives the per-condition breakdown.
- Claim table (W5): claim_taxonomy.py adds Local, full context (7/8 misstated)
  and All, full context (32/77) subtotals beside Local, all variants (16/28)
  and Hosted, full context (25/69), and Table 3's caption states the scope
  difference; the body reports 7 of 8 local and 25 of 69 hosted full-context
  claims misstated.
- Body-appendix alignment (W2/W4/W6): body adds per-model full-context
  misstated counts, two further examples (Table 13), the eight-judge balanced
  accuracy 0.47-0.68 (Table 14), the scale trend's Holm failure in the
  39-test family (0.60-0.62), the 431 held-out gate counts (Table 45), the
  separate gate-vs-reread kappa (0.22) and inter-rater kappa (0.32), and the
  reader-eval/table references. Table 4 separates the two Task B kappas and
  records the 60-item annotator's unrecorded author status against the
  author's blind readings; Table 6 states what the automatic proxy is.
- SQLite format effect: evidence_format.py adds model-level paired exact
  McNemar tests from the saved choices (JSON vs prose logs 5/6 vs 2/6 models,
  p=0.25; with documentation added 0/6, p=0.0625; neutral excerpts 3/6,
  p=0.50); Appendix M and section 5.5 quote them.
- Anonymous supplement: the 97-claim guidelines (paper/second-annotator-
  guidelines.md) and the second annotator's blind sheet (paper/second-
  annotator-blind.csv) are now included in the anonymous release; the frozen
  86-item non-author kit remains local with 0 responses (its checksums are an
  archival record). Table 4 and Appendix C wording updated.
- Minor: abstract sentence grammar ("On a single-host, four-label, default-best
  Linux kernel configuration task, ten LLMs ... show the promises come apart"),
  synced in arr-submission-form.md; "misstated" wording; body still ends on
  page 8.
- Verification: 65 pages; Conclusion ends on page 8; Limitations starts on
  page 9; Ethical considerations on page 11; Use of AI on page 12; references
  from page 12; appendix from page 16; 0 overfull boxes; no undefined
  references or citations; aclpubcheck [final] All Clear; anonymity clean;
  reproduce_paper.py 197 of 197 checks; pytest 158 passed;
  audit_semantos_data.py --check OK (203 files); anonymous release 443 files
  with 0 identifying hits.


Reviewer-v2 rigor pass (2026-12-24)
-----------------------------------
Four deterministic analyses on committed records only (no new model call, label
or human response; portal, Kaggle and vault untouched), each with a paper
table, a summary JSON and tests in code/tests/test_r3_robustness.py:

- scope_power_analysis.py (Appendix O, Table 43): block-level counter-defaults
  (kernel 3/20 blocks, mean -14.0%; SQLite 3/10, mean -8.5%; I1 4 ms 5/10) and
  the power of the held-out replay (per-block SD 175.1/217.4/193.0/37.3%;
  MDE80 174/217/127/37%; n80@20% 604/930/733/30; power@20% 6/6/7/33%;
  SQLite 16 blocks for the observed CI to exclude zero).
- rule_ablation.py (Appendix U.1, Table 57): overstatement and gate-rule ladder
  (97 claims primary/drop-quantifier/drop-significance/drop-both/majority
  41/28/35/22/36 of 97; gate on claim fragments 39/0/2 -> 26/13/2; blind 60
  30/3/0/27 -> 25/0/5/30 (8/10 rule) -> 10/0/20/30 (drop both); Task B
  14/1/0/12 -> 10/1/4/12 -> 7/1/7/12; eight judges union 18/41 and 28/41 ->
  14/22 and 16/22 under drop-both, BA 0.47-0.68 -> 0.44-0.57).
- proxy_calibration.py (Appendix S.2, Table 49): proxy validation on the blind
  60 (TP14/FP4/FN16/TN26; sens 46.7%, spec 86.7%, PPV 77.8%, NPV 61.9%),
  predictive-value correction (0.381+0.397p) and Rogan-Gladen correction
  (identifiable only for observed p in [13.3%,46.7%]); all 15 claimed rankings
  hold under the proxy and under PV, none reverses under RG (12 preserved, 3
  ties at the boundary); paired exact McNemar tests per condition.
- structural_robustness.py (Appendix Y, Table 71): 12 surface perturbations of
  the 432-statement benchmark (10 label-preserving ones identical: literal
  192/11, structural 216/0, two-tier 214/4; discourse prefix moves the router
  to 192/5; missing final period triggers literal abstain 432), nested
  leave-one-source-out (6 folds) and leave-one-template-out (27 folds) at
  theta=0, and the Task B re-reading anatomy (two duplicate groups of three
  byte-identical texts labelled Y/N/Y and N/Y/N; majority alignment S03->Y,
  S25->N leaves 18/27 unchanged; 9 of 10 gate-reread disagreements are the 9
  human-boundary items, the tenth is S27/B55; gate vs first reading 26/27).

Body and appendix edits: C1-C10 fixes (Appendix U/Y cross-reference, judge
union wording, abstract/conclusion denominators and 198 words, Table 39 unit
42%, Table 5 SQLite denominator, URL in a footnote, Phi-4 parameter source,
definitions in Section 4, related-work paragraph on ALICE/AIS omissions,
"second (author) reading", "inconclusive with an upper bound"), Table 5, Tables 13,
41-42, 49, 52, 57-59 re-typeset at 5.8-8.1 pt, and a short answer to
the reliance design question in Appendix I.

Verification: 75 pages; body fills pages 1-8 (Conclusion ends on page 8,
Limitations starts on page 9); 0 overfull hboxes; no undefined references or
citations; aclpubcheck [final] All Clear; anonymity clean; reproduce_paper.py
227 of 227 checks; pytest 184 passed; audit_semantos_data.py --check OK
(207 files, 24,504 rows, 23,334,435 bytes); abstract 198 words.
ACL 2027 ARR review fixes: citation and numeric consistency (2026-12-24, eleventh pass)
--------------------------------------------------------------------------------------
- No new model call, experiment, human response or label; every change is text,
  caption or regenerated table from the committed records.
- Proposition reference (W5a): Section 6 now cites Proposition 6 (residual risk
  of a sound rule gate, prop:gate) for flagging checkable errors without
  touching a decision; Section 5.6 keeps Proposition 5 (reading the full
  evidence).
- Attribution judges (W5b): Table 15 (tab:entail) caption and text now state
  93 evidence-based claims judged, 92 scored: the one partly wrong claim
  (counted under Wrong in Table 3) is excluded from the wrong/overstated/
  correct breakdown and balanced accuracy; the 22 wrong values are 18 wrong +
  3 wrong unit + 1 wrong attribution.
- Abstain overlap (W5c): Section 5.6, Appendix U and Table 52 (tab:gate-heldout)
  state that Abstain (rationale ending mid-sentence) is an independent marker
  overlapping Flagged and passed (152 of the 214 abstained held-out rationales
  are flagged, 62 passed; Task B 10 flagged, 5 passed); Repaired + Blocked =
  Flagged (269).
- Table 2 seeds (W5d): summarize_model_audit.py now writes explicit seed counts
  for every code where calls disagree: Qwen3-235B None cell
  "1m/1 (x3), ctrl (x1), 50/1 (x1)"; Table 2 notes describe the notation.
- Upper bounds (W5e): Appendix O now labels the 0/27 bound as Wilson 95%
  (12.5%) and gives the exact Clopper-Pearson bound for the same cell (12.8%,
  Table 58); Table 58 caption notes the Wilson bound; abstract spells out
  Clopper-Pearson; main text defines CP at first use.
- Appendix I (W5g): 25 of 49 faithfulness seeds explained as the 50
  full-context answers less the Qwen3-235B seed 4089 whose cited-deletion call
  is the truncated invalid call of Table 15. "12 re-pairs" was a line-break
  hyphenation of "12 repairs"; it is now kept unbroken with \mbox.
- Limitations (2.c) unchanged: no new first-appearing result added; every
  number in Limitations also appears in the body or appendix.
- Verification: 75 pages; Conclusion ends on page 8; Limitations starts on
  page 9; 0 overfull boxes; no undefined references or citations; aclpubcheck
  [final] All Clear; anonymity clean; reproduce_paper.py 227 of 227 checks;
  pytest 184 passed; audit_semantos_data.py --check OK; abstract 198 words.

ACL 2027 ARR R5 FIXABLE-gap pass: Limitations policy, numeric consistency, rule sensitivity (2026-12-24, twelfth pass)
-------------------------------------------------------------------------------------------------------
- No new model call, experiment, human response or label; every change is text,
  caption or a regenerated table from the committed records.
- ARR 2.c (Limitations): rewritten to interpret and cross-refer only. Every
  numeric result that first appeared in Limitations (kappa 0.60-0.87,
  re-extraction 86-94%, Fleiss' kappa 0.37, 0.00-0.19, 79 common items,
  71 of 77, 76/97 = 78.4%, the split-table choice change, the DeepSeek-V3.2
  explanation length) is reported in the appendix it belongs to (Appendices C,
  I, N, R, S, Y). 090-limitations.tex now contains no percentage, no kappa and
  no result digit outside model/precision names; a test and a reproduce_paper
  check enforce this.
- Numeric consistency: (a) Section 5.5 now says an assigned worse decision is
  kept in 59/59 answers (29/29, and 30/30 when disagreement is invited; 89/89
  with the 30 best-assigned), citing 129/139 in the worse arm (Table 44);
  Appendix O no longer calls 89 of 89 "worse" answers; (b) the SQLite conflict
  sentence now reports nine explanations that misreport the training table
  (three "across both", two "significantly lower" with no test, four lowest or
  better; Appendix L); (c) structural_robustness.py formats TPR/FPR from the
  exact counts, so Table 71 shows the two-tier theta=0.5 FPR as 99.1/1.9
  (4/216), matching Tables 7 and 70; the summary JSON is unchanged.
- Rule sensitivity and statistics: the strictest rung (22/97, 22.7%) and the
  blind annotators (35-38/97) sit beside 41/97 in the abstract, Section 5.3 and
  the conclusion; the sign convention V = loss(selector) - loss(a) (negative =
  worse) and d = -V (positive = worse) is stated in Sections 5.1/5.5 and in
  Tables 2, 5, 41, 43 and 51; Section 5.6 states that quoted p values are raw
  unless marked q, with Holm-Bonferroni and Benjamini-Hochberg applied in
  Appendix W to the 15 primary tests and all 39 quoted tests; related work
  separates fixed-prediction faithfulness tests from evidence-grounded advice;
  dense prose in the 8-page body is tightened (about 130 words shorter).
- Verification: 75 pages; body ends on page 8 (line 656), Limitations starts on
  page 9; 0 overfull boxes; no undefined references; abstract 199 words;
  aclpubcheck [final] All Clear; anonymity clean; reproduce_paper.py 228 of
  228 checks; pytest 185 passed; audit_semantos_data.py --check OK.

ACL 2027 ARR R6 pass: second-host positive-regret regime and R6-reliance evidence family (2026-12-25, thirteenth pass)
---------------------------------------------------------------------------------------------------------------------
- Pre-registration locked in paper/results/prereg_protocol.md (v1) and
  prereg_protocol_v2.md (amendment), hashes in prereg_LOCK.sha256 /
  prereg_LOCK_v2.sha256, deviations in prereg_DEVIATIONS.md. No hosted
  or paid model call was made: the pre-registered hosted arm returned HTTP 401
  and the work continued on free local computation only (API spend USD
  0.0000).
- 3A: sqlite_measure.py measures fresh SQLite blocks on a second host (a
  four-vCPU container) for workload W10 (10-row commits) and W100 (100-row
  commits); conflict_probe.py evaluates the six pre-registered conflict
  probes (none qualifies; max rho 7.48%) and conflict_probe_v2.py the
  24-candidate C1-wide family (14 conflict probes; one qualifier W100-j7,
  locked in probe_lock.json). Phase 2 on 30 fresh W100 blocks: rho = 21.56%
  (bootstrap 95% CI 17.96-25.26; t 17.69-25.44; p = 1.6e-12), V(sync_off_wal)
  = +16.99% [+11.46, +22.52], V(sync_normal_wal) = +10.20% [+1.88, +18.52],
  V(sync_off_delete) = +3.87% [-2.39, +10.12]: the first measured rho > 0
  regime (H3A-rho PASS). H3B-V (modal departure of the hosted models) was
  not run; conflict_local_models.py and conflict_free_gpu.ipynb run it and the 3B
  deletion calls on a free GPU session.
- 3B: sqlite_measure.py templates measures 84 independent templates on the
  second host (10,080 runs; 4 table + 4 graph + 40 retrieval items each);
  reliance_family_run.py holds the pre-registered 84-pair deletion design (random
  half of cited items vs content-matched uncited controls; exact McNemar;
  Holm/BH). The deletion calls were not executed.
- Paper: new Appendix Z (app:secondhost; Tables 71-74 via conflict_tables.py; the
  gate-boundary table moved to Appendix Y), new sentences in Sections 5.4/5.5,
  the abstract (200 words) and the conclusion; Limitations stays numeric-free;
  body ends on page 8 (line 661).
- Verification: 76 pages; 0 overfull boxes; no undefined references; abstract
  200 words; aclpubcheck [final] All Clear; anonymity clean; reproduce_paper.py
  236 of 236 checks; pytest 200 passed; audit_semantos_data.py --check OK
  (226 files, 35,168 rows, 27,362,492 bytes).

ACL 2027 ARR R8: open-weight 3A audit (H3B-V) on the locked conflict probe (2026-12-25, fourteenth pass)
----------------------------------------------------------------------------------------------------------
- 3A open-weight substitute for the unexecuted hosted arm: Qwen2.5-7B-Instruct,
  Llama-3.1-8B-Instruct and Phi-4 (4-bit GGUF, llama.cpp 0.3.35, two T4 GPUs;
  seeds 4088-4092 x full / no evidence = 30 calls) on the locked W100-j7
  evidence (`code/evaluation/results/conflict-models-local/`). Full
  evidence 15/15 valid, all choosing sync_off_wal: a* = sync_off_wal,
  V(a*) = +16.99% (95% t CI +11.46 to +22.52; 27/30 held-out blocks), H3B-V
  PASS under the pre-registered rule. No-evidence arm 10/15 valid
  (Llama-3.1-8B 5/5 invalid: invented URL citations, 3 attempts). Automatic
  explanation checks: 15 answers, 0 selector choices, 5/15 overstated
  (Phi-4 5/5), 0 range errors, 0 unsupported numbers, 0 contrary citations,
  85 retrieval citations; automatic checks, not human labels. a* is a third
  setting, not the evidence-designated alternative sync_normal_wal
  (V = +10.20%); block minimum in 4 of 8 retrieval blocks, run mean 98.09 us.
  Open-weight, non-commercial, $0; three models / 15 full-evidence answers;
  not the hosted six-model roster.
- Paper: Appendix Z adds the open-weight 3A paragraph, the evidence-argmin
  caveat paragraph and Table 73 (`conflict-3a.tex`); Section 5.5 and the
  conclusion state the audit and that hosted models were not audited;
  Limitations stays numeric-free; abstract unchanged (200 words). Body ends
  on page 8; Limitations starts on page 9.
- Code: `conflict_local_models.py run-3a` done-set fix (it keyed on `(variant,
  seed)` only) and its regression test; `conflict_tables.py` writes Table 73;
  `reproduce_paper.py` adds 6 checks; `audit_semantos_data.py` maps the new
  result directory.
- Verification: 78 pages; 0 overfull boxes; no undefined references; abstract
  200 words; aclpubcheck [final] All Clear; anonymity clean; 2.c numeric-free
  Limitations; 2.h meta tokens 0; reproduce_paper.py 242 of 242 checks;
  pytest 211 passed; audit_semantos_data.py --check OK (234 files, 35,198
  rows, 27,505,098 bytes).

ACL 2027 ARR consistency pass: control-choice exceptions, Table 3 note, exact McNemar label (2026-12-25, fifteenth pass)
------------------------------------------------------------------------------------------------------------------------------
- Paper: Section 5.3 names the six non-control misstated claims behind 35 of
  41 (five Llama-3.1-8B claims and one Phi-4 cited-deletion claim whose answer
  switches to s50000_aone); Table 3 notes state that the one partly wrong and
  four unsupported prior claims are not counted in Misst.; Section 5.5 labels
  the 5/6 vs 2/6, 0/6 and 3/6 comparisons as an exact two-sided McNemar test
  and quotes the probe bound as rho = 7.48% (same as the abstract); Limitations
  keeps no word-form or numeric result quantities (Section 2.c).
- Verification: 78 pages; body ends on page 8; 0 overfull boxes; no undefined
  references; abstract 200 words; aclpubcheck [final] All Clear; anonymity
  clean; reproduce_paper.py 246 of 246 checks; pytest 212 passed;
  audit_semantos_data.py --check OK (234 files, 35,198 rows, 27,505,098 bytes).

ACL 2027 ARR fourth-family 3A, family-level 3B pilot and weakness-analysis tables (2026-12-25, sixteenth pass)
--------------------------------------------------------------------------------------------------------------
- Paper: Appendix Z adds a fourth-family 3A audit (K-EXAONE, LG AI Research,
  free API, $0; not open-weight, not the hosted six-model roster, not human
  labels): 5/5 valid full-evidence answers all choose sync_normal_wal (the
  evidence-designated alternative), a* = sync_normal_wal, V(a*) = +10.20%
  [1.88, 18.52], 25/30 blocks, PASS; no-evidence 5/5 sync_off_wal with no
  citations; automatic checks 4/5 unsupported decimal, 0 overstated/range/
  contrary, 30 retrieval citations; max_tokens 8192 -> 16384 for two
  length-truncated cells, reasoning effort low, service-busy retries (27 HTTP
  attempts, 12 accepted, 15 rejected; daily quota 99 -> 86). A K-EXAONE
  family-level deletion pilot on 12 of 84 reliance templates (48/48 valid):
  drop_retrieval 7/12 (58.3%, Wilson 32.0-80.7%), drop_table 1/12 (8.3%),
  drop_graph 0/12 (0-24.3%); pilot only (one model family, n=12, not powered,
  no confirmatory claim) and not the pre-registered 756-call run (unexecuted).
  Appendix tables from committed data: blind agreement by verified verdict
  (Table 68), gate abstention/coverage by set (Table 59), the 24 candidates
  and lock times of the pre-locked amendment (Table 75), headline numbers with
  source tables (Table 81); one-sided formal definition and no-cap answer in
  Appendices O and D. Section 5.1 says three evidence conditions (full, no
  graph and no retrieval); 431 held-out explanations are 269 flagged and 162
  passed. Limitations unchanged (2.c numeric-free).
- Code: new results conflict-models-kexaone/ (13 records, 27 call attempts,
  summary, verification, plan) and reliance-family-kexaone-pilot/ (48
  records, sample, summary, 91 call attempts); conflict_tables.py writes Tables 77
  and 79; summary_tables.py writes Tables 59, 75, 76 and 81;
  reproduce_paper.py adds 19 checks; audit_semantos_data.py maps both result
  directories; tests in code/tests/test_conflict_audit.py.
- Verification: 81 pages; body ends on page 8; 0 overfull boxes; no undefined
  references; abstract 200 words; aclpubcheck [final] All Clear; anonymity
  clean; reproduce_paper.py 265 of 265 checks; pytest 216 passed;
  audit_semantos_data.py --check OK (245 files, 35,377 rows, 28,074,175
  bytes).

ACL 2027 ARR R21 review response: strengthened sentences, definitions and denominators (2026-12-28, seventeenth pass)
----------------------------------------------------------------------------------------------------------------------
- Review answered: the independent v2 blind review of R20 (3.5/3.0/3.0, Findings)
  asked for clearer definitions, explicit answers and stronger sentences. R21 adds
  no model call and no human label; every new number is a resampling or a read-back
  of committed records.
- Body: Section 5.1 frames the default-best grid as the design's counterfactual
  baseline (Proposition 7: rho = 0 makes added value structurally zero); Section
  5.2 adds a model-cluster bootstrap of the two citation shares (20,000 resamples
  over the ten models, seed 20261228: chosen-configuration 96.9%, 95% CI
  90.0-100.0%; first half 80.4%, 68.9-90.0%; citation_cluster_ci.py); Section 5.4
  moves the open-weight 3B matched-deletion result out of Limitations (84/252
  estimable, Phi-4 delta +0.50 [0.25, 0.75], exact McNemar p = 0.03125, Holm
  0.09375, pass rule not met; hosted 3x84x3 arm still unexecuted) and states the
  reliance result as an upper bound (31.6% per explanation unit, 65.7% per model),
  not a null; Section 5.5 defines W100 (100-row SQLite write workload), the 24
  pre-locked candidates, W100-j7 (blocks 7-8), sync_normal_delete vs
  sync_normal_wal and K-EXAONE (LG AI Research free API, k-exaone, 750B/31B,
  KEXAONE2026 reference, docs.exaone.ai); Section 5.6 gives the deployment
  denominators (53 of 125 human-labelled items served = 27 blind-60 + 12 Task B +
  14 unseen; repair 94.4-100% per set, lowest 408/432, pooled 123/125 = 98.4%),
  consolidates rater provenance (one annotator of unrecorded status, author
  out-of-sample readings, 86-item kit 0 responses, strictest rung TP 20/FP 19,
  kappa 0.52) and states the gate's natural-text accuracy as provisional with the
  withdrawal condition. Sentences citing moved appendices carry a one-line gloss
  (O, U, X, Y, Z). Table 3/4 captions say what their columns count; Table 92
  (kept appendix) lists every reading's rater.
- References: KEXAONE2026 added (both bib copies) after online verification;
  2026 items re-checked against ACL Anthology / arXiv / model cards (Admoni 2026,
  Chu 2026, Arunkumar 2026, Alon 2026, Pham 2026, Arcuschin 2026).
- Code: citation_cluster_ci.py + results/citation-cluster-ci/summary.json;
  audit_semantos_data.py maps the new directory; code/tests/test_r21_consistency.py
  checks every R21 sentence against its committed record.
- Verification: 42 pages; body ends on page 8, Limitations page 9; 0 overfull
  boxes; no undefined references; abstract 199 words; aclpubcheck -p long (v0.1,
  the tool of earlier passes) All Clear, and aclpubcheck 0.2.0 reports the
  page-limit heuristic only (Limitations/ethics pages before References; the
  published R20 PDF fails the same check) with 0 warnings; anonymity clean;
  appendix_moved.pdf 52 pages, 0 '??', anonymity clean; pytest 273 passed;
  audit_semantos_data.py --check OK (257 files); make_slim_appendix.py --check OK;
  anonymous ZIP 587 files / 692 entries.
