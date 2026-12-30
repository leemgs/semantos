# What recent ACL best papers share, and where this paper stands (internal)

> **Provenance note (2026-12-30, authoritative; supersedes earlier entries):**
> `variant-blind-60-completed.csv` is an LLM (Claude) check, not human
> annotation; the 97-claim panel has three blind non-author annotators
> (non-author status by author confirmation; no independent identity audit);
> the 86-item kit has two returned responses from self-identified non-author
> volunteers (R1 about 42 minutes after dispatch, R2 the next day; identities
> and workflow unrecorded); the author's blind readings are not independent
> non-author validation.

Internal note for the authors; excluded from the anonymous release. 2026-12-18.

## Sources and limits of this analysis
- Read: the official award pages https://2023.aclweb.org/program/best_papers/, https://2024.aclweb.org/program/best_papers/ and https://2025.aclweb.org/program/awards/ (titles and categories only; they list no abstracts). An ACL 2026 awards page did not exist on https://2026.aclweb.org/ when checked.
- The traits below are **our reading** of these papers, drawn from the titles and from what we know of the papers. They are an interpretation, not a statistical finding, and no committee criterion is quoted. Award decisions also depend on reviewing luck and on scale and novelty that no edit supplies. Nothing here promises an award.

## The award papers (best paper category, per the pages above)
- 2023: *Do Androids Laugh at Electric Sheep? Humor "Understanding" Benchmarks from The New Yorker Caption Contest*; *What the DAAM: Interpreting Stable Diffusion Using Cross Attention*; *From Pretraining Data to Language Models to Downstream Tasks: Tracking the Trails of Political Biases Leading to Unfair NLP Models*.
- 2024: *Mission: Impossible Language Models*; *Semisupervised Neural Proto-Language Reconstruction*; *Why are Sensitive Functions Hard for Transformers?*; *Natural Language Satisfiability*; *Deciphering Oracle Bone Language with Diffusion Models*; *Causal Estimation of Memorisation Profiles*; *Aya Model*.
- 2025: *A Theory of Response Sampling in LLMs: Part Descriptive and Part Prescriptive*; *Fairness through Difference Awareness*; *Language Models Resist Alignment: Evidence From Data Compression*; *Native Sparse Attention*.

## Shared traits (interpretation)
1. **A crisp question or reframing, not an increment.** The titles pose a question or name a lens ("impossible languages", "difference awareness", "memorisation profiles", "resist alignment").
2. **Explanation, not only measurement.** Controlled experiments or a theory say *why* (sensitive functions are hard; responses are descriptive and prescriptive; the causal estimate of memorisation).
3. **A new instrument that others can reuse**: a benchmark, an interpretability method, an estimator, a model or a dataset, released.
4. **Rigor that closes obvious escape routes**: controls, human validation, causal or formal framing, honest limits.
5. **Reach beyond the case study**: a statement about language models or language in general, not about one system.
6. **Clear writing**: a one-line claim, one figure that carries it.

## Where this paper stands
| Trait | State | Where |
|---|---|---|
| 1 Reframing | Done: "three promises fail independently", *selective grounding* named | abstract, §1, teaser figure |
| 2 Explanation | Partly: decision and rationale come apart (ablation), citation cap explains early items but not one-sidedness; a formal sufficiency bound; no mechanism test of *why* models cite one-sidedly | §4, §5, §6, Appendix M |
| 3 Instrument | Done: protocol, testbed, code, saved records, 46-check reproduction | §3, `reproduce_paper.py` |
| 4 Rigor | Strong on controls and honesty (failed predictions reported, per-model counts); weak on label validation (AI-drafted, one verifier, 3 blind annotators; non-author status by author confirmation) | §4, Appendices J–L, Limitations |
| 5 Reach | Weak: one kernel task, one host; SQLite second domain; textual evidence tested on templated logs and one documentation source | Limitations |
| 6 Clarity | Done: teaser figure, three-verdict banner, per-promise structure | §1 |

## Added in this pass
- **Appendix N**, a reporting checklist for evidence-grounded advice: eight items, each traced to a finding of the paper (no new data). It turns the diagnosis into a reusable instrument (trait 3) at no cost to the 8-page body; a single pointer sits in the Discussion.
- Wording corrections of the earlier pass (an inverted count, the scope of "sufficient").

## Added after the first pass
- **Appendix O, a causal test of one-sided citation** (`assigned_choice.py`; 102 calls, 0.53 USD; four predictions registered first, three held): fixing a worse decision, all 89 valid answers keep it, 93% of cited runs belong to it, and a better option is named in 9 of 29 answers without an invitation and 28 of 30 with one (AI-assisted, unverified).

## What no edit can supply (needs data or the authors)
1. **Reach (trait 5)**: a second *task family* or host with textual evidence that is not templated from numbers. This is the single largest gap.
2. **Mechanism (trait 2)**: partly closed by Appendix O (the decision is fixed; citations follow it, and disclosure needs an invitation). Still open: why models choose the confirming subset in the free-choice setting, and whether the pattern holds beyond one worse alternative and one evidence instance.
3. **Label validation (trait 4)**: blind annotation round 3 (`paper/annotation-round3/`), verification of the AI-drafted readings, blind labels for the 358 proxy-scored explanations.
4. **Reader effect**: the between-subjects study (IRB) that would show readers are misled.
5. Procedural: designated service contributor, OpenReview profiles.

## Added in the 2026-12-19 pass (originality, theory, recency)
- **Trait 2 (explanation, not only measurement)** now has a formal spine: Appendix N
  holds Propositions 2-4 with proofs. Prop. 2 gives the estimation-error bound
  (what a rule can gain over the selector is at most twice the selector's error) and
  states that validity, claim correctness and reliance do not certify one another;
  Prop. 3 proves that a free-choice audit cannot identify a decision-conditioned
  citation policy while the decision is a function of the evidence, which is exactly
  what the assigned-decision test (Appendix P) breaks; Prop. 4 proves that
  per-citation attribution scores are blind to the uncited remainder. Section 4
  states the three results in one paragraph, and a paragraph in Appendix N records
  what each assumes and where the assumption is checked.
- **Trait 5 (reach) unchanged by this pass**; the only addition is 20 cited
  2025-2026 papers that position the audit against CiteEval, eTracer, Faithful
  Serum, GRACE, Walk the Talk, FaithEval and AbstentionBench: they hold the
  evidence fixed, we vary it. No number, label or claim was added.
- Layout cost: two body tables moved to the appendix (SQLite to K, claim
  examples to C, now full width) so the body still ends on page 8.
