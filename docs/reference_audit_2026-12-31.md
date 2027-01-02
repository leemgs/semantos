# Semantos reference audit — 2026-12-31 (live, 100% of references)

<!-- at-a-glance -->
> **What this page gives you:** the first full live verification of all 89 bibliography entries (2026-12-31) — sources used, the two corrections, the complete per-entry table, benign flags, published-version notes, sync and rebuild checks, plus the Round-4 addendum (89 → 92 entries).

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Entries audited | **89** (57 `@inproceedings` · 22 `@misc` · 10 `@article`) | §1 |
| Live-verified | ✅ **89 / 89 (100%)** | §1 |
| Fabricated / retracted | ✅ 0 / 0 | §1 |
| Corrections applied | 🔧 **2** (`Golovin2017Vizier` URL → DOI · `Shi2023Distracted` author) | §3 |
| `\cite` ↔ bib sync | ✅ 89 ↔ 89; 0 undefined, 0 uncited, 0 duplicates | §1, §7 |
| Published-version notes | ⚠️ 2 (author decision, unchanged) | §6 |
| OpenAlex second pass | 83 exact title matches + 6 documentation pages not indexed | §2 |
| Rebuilt PDF | 102 pages · Conclusion p.8 · Limitations p.9 | §1, §8 |
| Addendum | +3 numerical-claim-verification references → **92** entries | Addendum |

```mermaid
pie showData
    title 89 entries by bib type
    "@inproceedings" : 57
    "@misc" : 22
    "@article" : 10
```

```mermaid
xychart-beta
    title "Primary verification source (entries, section 2)"
    x-axis [ "ACL Anthology", "arXiv", "Crossref", "Official docs", "PMLR", "NeurIPS", "NVIDIA PDF" ]
    y-axis "Entries" 0 --> 40
    bar [34, 26, 13, 7, 4, 4, 1]
```

```mermaid
flowchart LR
    B["paper/reference-data.bib<br/>89 entries"] --> P["Live primary sources<br/>Anthology, Crossref, arXiv, PMLR,<br/>NeurIPS, official pages"]
    P --> O["Independent OpenAlex pass<br/>83 exact + 6 docs pages"]
    O --> C["2 corrections<br/>mirrored to appendix_moved copy"]
    C --> R["Tectonic rebuild<br/>102 pages, anonymity clean"]
```

> [!NOTE]
> The complete 89-row verification table (§4) is folded below to keep the page scannable; every row is kept verbatim.

---

**Paper**: ACL 2027 (ARR January 2027) anonymous submission, "Cited but Not Correct: Auditing Decisions, Citations and Claims in Evidence-Grounded LLM Advice on a Single-Host Kernel Task" (internal project name *Semantos*; the testbed is anonymized as `GroundKern` in the PDF).
**Repository**: `leemgs/semantos`, branch `main` (pre-audit HEAD `bee84a019eda371bce37d0bc03f2b512338fa029`).
**Bibliography audited**: `paper/reference-data.bib` (the only bibliography used by `paper/main.tex` via `\bibliography{reference-data}`).
**Audit date**: 2026-12-31 (KST), against live web/API records.

## 1. Audit summary

| Item | Result |
|---|---|
| Bibliography entries | **89** (57 `@inproceedings`, 22 `@misc`, 10 `@article`) |
| References live-verified | **89 / 89 (100%)** |
| Real, existing, matching records | **89** |
| Fabricated / hallucinated / nonexistent / misattributed | **0** |
| Retracted (Crossref `update-to` / OpenAlex `is_retracted`) | **0** |
| Confirmed errors corrected | **2 entries** (1 author name; 1 link upgraded to a verified DOI URL) |
| DOIs / official URLs added | **1** (verified DOI URL for `Golovin2017Vizier`); every other entry already carried a live verified DOI/URL in `note={\refurl{...}}` |
| `\cite`–bibliography sync | 89 unique cite keys ↔ 89 entries; 0 undefined, 0 uncited, 0 duplicate keys/titles/URLs/DOIs |
| Published-version notes (author decision, unchanged) | **2** (`Jiang2025Decoupling` → TMLR 2026; `Lin2025TuneAgent` → KDD 2026) |
| PDF rebuilt | Yes — **102 pages**, 730,357 bytes, SHA-256 `0d8efb4734a9f3e2c9338914a6da2d8e823e45fe221c0ec4d2f1de6d24c6c870` |
| Build checks | Conclusion heading p.8 (main body ends p.8) · Limitations heading p.9 · References p.13 · Appendices from p.18 · 0 `??` / `[?]` · 0 undefined citations/references · 0 Overfull hbox · anonymity clean |

The bibliography was already in good standing (previous checks are logged in `paper/reference-check.md`, which is a text log). This pass re-verified every one of the 89 entries against live primary sources and an independent OpenAlex cross-check instead of relying on that log, and found no fabricated, retracted, or misattributed entry. Only two minor, low-risk corrections were needed (Section 3).

## 2. Method and sources

For every entry the fields **title, authors (family and given names, in order), year, venue/booktitle/journal, volume/issue, pages, DOI/URL** were compared with the entry's official record; arXiv identifiers in `howpublished` were checked against the URL; duplicate titles/URLs/DOIs and retraction markers were scanned.

| Verification source | Entries | Details compared |
|---|---:|---|
| ACL Anthology — `https://aclanthology.org/<id>.bib` **and** landing-page `citation_*` meta | 34 | title, author list, booktitle/journal, year, month, pages (`citation_firstpage`/`lastpage`), DOI, venue |
| Crossref REST — `https://api.crossref.org/works/<doi>` | 13 | title, author given/family order, container-title, volume, issue, page, print/online year, DOI, `update-to`/retraction |
| arXiv — `https://arxiv.org/abs/<id>` `citation_*` meta + comments/journal-ref + version history, cross-checked against OpenAlex `https://api.openalex.org/works/https://arxiv.org/abs/<id>` | 26 | title, full author list, date/year, venue (ICLR/ICML/NeurIPS/TMLR claims), `is_retracted`, biblio pages/volume |
| PMLR proceedings pages (`citation_*` meta) | 4 | title, authors, first/last page, volume (`vNNN`), conference title, date |
| NeurIPS proceedings pages (`citation_*` meta) | 4 | title, authors, volume, first/last page, journal title, date |
| Official document pages (kernel.org v6.7 docs, man7.org man pages, DeepMind model cards, LG AI Research EXAONE docs, Google Research page) | 7 | HTTP 200, `<title>`/`citation_*` meta, page content, publication date |
| NVIDIA technical-report PDF (title page text extracted with PyMuPDF) | 1 | title, byline `NVIDIA`, PDF date 2026-06-09 (65 pp.) |

Independent second pass: an OpenAlex lookup by DOI / arXiv ID / title for all 89 entries found **83** with a character-exact title match and `is_retracted = false`; the remaining **6** are non-scholarly documentation/model-card pages not indexed by OpenAlex (`LinuxVM`, `LinuxTimerSlack`, `LinuxAffinity`, `KEXAONE2026`, `Google2026Gemini31Pro`, `Google2026Gemini38Flash`), each verified live at its official URL.

Additional live checks / searches used to settle specific fields: Crossref DOI `10.1145/3097983.3098043` (Google Vizier, KDD 2017), ACM article-number pages for `Herodotou2020Survey` (independent thesis bibliography and ACM DL snippet "43:27"), jmlr.org TMLR paper list + author page for `Jiang2025Decoupling` (TMLR 2026), Crossref `10.1145/3770855.3817987` for `Lin2025TuneAgent` (KDD 2026).

Limitation of the tooling: `dl.acm.org` answers scripted requests with HTTP 403, so ACM landing pages could not be fetched directly; all ACM entries were verified through Crossref (and, where relevant, OpenAlex and web search). `export.arxiv.org` rate-limited (HTTP 429) some scripted queries from this environment; those records were read from `arxiv.org/abs/<id>` instead (same metadata) and cross-checked on OpenAlex.

Working files (not committed): `/workspace/scratch/ref_audit_semantos/` — `parse_bib.py`, `fetch_all.py`, `fetch_arxiv_abs.py`, `compare.py`, `check.py`, `check_authors.py`, `openalex_all.py`, `gen_table.py`, raw cached responses in `cache/`.

## 3. Corrections applied (before → after)

| Bib key | Field | Before | After | Evidence |
|---|---|---|---|---|
| `Golovin2017Vizier` | `note` URL | `https://research.google/pubs/pub46180/` | `https://doi.org/10.1145/3097983.3098043` | Crossref `10.1145/3097983.3098043`: title "Google Vizier: A Service for Black-Box Optimization", KDD 2017, pp. 1487–1495, authors Golovin, Solnik, Moitra, Kochanski, Karro, Sculley — exact match to the entry; DOI resolved via api.crossref.org; OpenAlex `W2732547613`. The old Google Research page also matches: its metadata and authors are correct, but the link was only a publisher landing page, while the other ACM entries all use their `doi.org` link |
| `Shi2023Distracted` | `author` | `... Dohan, David and Chi, Ed and Sch{\"a}rli, Nathanael ...` | `... Dohan, David and Chi, Ed H. and Sch{\"a}rli, Nathanael ...` | PMLR `v202/shi23a` official page lists `citation_author = "Ed H. Chi"` (all other 7 authors matched) |

Both edits were mirrored to `paper/appendix_moved/reference-data.bib` so the two copies stay byte-identical (asserted by `code/tests/test_r21_consistency.py::test_kexaone_reference_verified_online`).

**Why no `doi = {...}` fields were added**: `acl_natbib.bst` sets `adddoi := #1` and prints a `doi` field, so adding DOIs to entries that now carry only a URL would change the rendered reference list and the page budget. Every entry already has a verified DOI or official URL in `note={\refurl{...}}`.

No other change was made to the bibliography; no experimental number, claim, or prose was touched.

## 4. Complete verification table (all 89 references)

Every row was verified live on 2026-12-31. "verified (exact)" = title, authors, year, venue, pages/volume and DOI/URL all match the cited record (benign publisher-index formatting differences are listed in Section 5).

<details><summary>Complete verification table — all 89 references (click to expand)</summary>

| # | Bib key | Type | Venue / howpublished (year) | Verification source & ID | Link | Status |
|---|---|---|---|---|---|---|
| 1 | `VanAken2017OtterTune` | inproceedings | Proceedings of the 2017 ACM International Conference on Management of Data (SIGMOD) (2017) | Crossref `10.1145/3035918.3064029` | https://doi.org/10.1145/3035918.3064029 | verified (exact) |
| 2 | `Zhang2019CDBTune` | inproceedings | Proceedings of the 2019 International Conference on Management of Data (SIGMOD) (2019) | Crossref `10.1145/3299869.3300085` | https://doi.org/10.1145/3299869.3300085 | verified (exact) |
| 3 | `Herodotou2020Survey` | article | ACM Computing Surveys (2021) | Crossref `10.1145/3381027` | https://doi.org/10.1145/3381027 | verified (exact) |
| 4 | `Auer2002UCB` | article | Machine Learning (2002) | Crossref `10.1023/A:1013689704352` | https://doi.org/10.1023/A:1013689704352 | verified (exact) |
| 5 | `Snoek2012BO` | inproceedings | Advances in Neural Information Processing Systems (2012) | NeurIPS proceedings `05311655a15b75fab86956663e1819cd-Abstract.html` + OpenAlex W2131241448 | https://proceedings.neurips.cc/paper/2012/hash/05311655a15b75fab86956663e1819cd-Abstract.html | verified (exact) |
| 6 | `Golovin2017Vizier` | inproceedings | Proceedings of the 23rd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (2017) | Official page (HTTP 200, citation_*/title meta) + OpenAlex W2732547613 | https://doi.org/10.1145/3097983.3098043 | verified — DOI URL applied |
| 7 | `Lee2022STUN` | article | Applied Sciences (2022) | Crossref `10.3390/app12147072` | https://doi.org/10.3390/app12147072 | verified (exact) |
| 8 | `Trummer2022DBBERT` | inproceedings | Proceedings of the 2022 International Conference on Management of Data (SIGMOD) (2022) | Crossref `10.1145/3514221.3517843` | https://doi.org/10.1145/3514221.3517843 | verified (exact) |
| 9 | `Lao2024GPTuner` | article | Proceedings of the VLDB Endowment (2024) | Crossref `10.14778/3659437.3659449` | https://doi.org/10.14778/3659437.3659449 | verified (exact) |
| 10 | `Giannakouris2025LambdaTune` | article | Proceedings of the ACM on Management of Data (2025) | Crossref `10.1145/3709652` | https://doi.org/10.1145/3709652 | verified (exact) |
| 11 | `Chen2024AutoOS` | inproceedings | Proceedings of the 41st International Conference on Machine Learning (2024) | PMLR `v235/chen24at` + OpenAlex W7238613363 | https://proceedings.mlr.press/v235/chen24at.html | verified (exact) |
| 12 | `Lin2025TuneAgent` | misc | arXiv:2508.12551 (2025) | arXiv:2508.12551 + OpenAlex W7196931473 | https://arxiv.org/abs/2508.12551 | verified (exact) |
| 13 | `Qwen2024Qwen25` | misc | arXiv:2412.15115 (2024) | arXiv:2412.15115 + OpenAlex W4405655184 | https://arxiv.org/abs/2412.15115 | verified (exact) |
| 14 | `Abdin2024Phi4` | misc | arXiv:2412.08905 (2024) | arXiv:2412.08905 + OpenAlex W4405354744 | https://arxiv.org/abs/2412.08905 | verified (exact) |
| 15 | `Yang2025Qwen3` | misc | arXiv:2505.09388 (2025) | arXiv:2505.09388 + OpenAlex W4414939355 | https://arxiv.org/abs/2505.09388 | verified (exact) |
| 16 | `DeepSeek2025V32` | misc | arXiv:2512.02556 (2025) | arXiv:2512.02556 + OpenAlex W4417006854 | https://arxiv.org/abs/2512.02556 | verified (exact) |
| 17 | `NVIDIA2026Nemotron3Ultra` | misc | NVIDIA technical report (PDF dated 2026-06-09) (2026) | Official technical-report PDF (title page extracted) | https://research.nvidia.com/labs/nemotron/files/NVIDIA-Nemotron-3-Ultra-Technical-Report.pdf | verified (exact) |
| 18 | `Google2026Gemini31Pro` | misc | Google DeepMind model card (published 2026-02-19) (2026) | Official page (HTTP 200, citation_*/title meta) | https://deepmind.google/models/model-cards/gemini-3-1-pro/ | verified (exact) |
| 19 | `Google2026Gemini38Flash` | misc | Google DeepMind model card (published 2026-09-02) (2026) | Official page (HTTP 200, citation_*/title meta) | https://deepmind.google/models/model-cards/gemini-3-8-flash/ | verified (exact) |
| 20 | `Grattafiori2024Llama3` | misc | arXiv:2407.21783 (2024) | arXiv:2407.21783 + OpenAlex W4401306886 | https://arxiv.org/abs/2407.21783 | verified (exact) |
| 21 | `Lewis2020RAG` | inproceedings | Advances in Neural Information Processing Systems (2020) | NeurIPS proceedings `6b493230205f780e1bc26945df7481e5-Abstract.html` + OpenAlex W3098425262 | https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html | verified (exact) |
| 22 | `Wang2023SelfConsistency` | inproceedings | International Conference on Learning Representations (2023) | arXiv:2203.11171 + OpenAlex W4221161695 | https://arxiv.org/abs/2203.11171 | verified (exact) |
| 23 | `Geifman2017Selective` | inproceedings | Advances in Neural Information Processing Systems (2017) | NeurIPS proceedings `4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html` + OpenAlex W2963613748 | https://proceedings.neurips.cc/paper_files/paper/2017/hash/4a8423d5e91fda00bb7e46540e2b0cf1-Abstract.html | verified (exact) |
| 24 | `Angelopoulos2024CRC` | inproceedings | International Conference on Learning Representations (2024) | arXiv:2208.02814 + OpenAlex W4290055968 | https://arxiv.org/abs/2208.02814 | verified (exact) |
| 25 | `Farinhas2024NCRC` | inproceedings | International Conference on Learning Representations (2024) | arXiv:2310.01262 + OpenAlex W4387322853 | https://arxiv.org/abs/2310.01262 | verified (exact) |
| 26 | `Barber2023Beyond` | article | The Annals of Statistics (2023) | Crossref `10.1214/23-AOS2276` | https://doi.org/10.1214/23-AOS2276 | verified (exact) |
| 27 | `Gibbs2021ACI` | inproceedings | Advances in Neural Information Processing Systems (2021) | NeurIPS proceedings `0d441de75945e5acbc865406fc9a2559-Abstract.html` + OpenAlex W3172668605 | https://proceedings.neurips.cc/paper/2021/hash/0d441de75945e5acbc865406fc9a2559-Abstract.html | verified (exact) |
| 28 | `Bifet2007ADWIN` | inproceedings | Proceedings of the 2007 SIAM International Conference on Data Mining (2007) | Crossref `10.1137/1.9781611972771.42` | https://doi.org/10.1137/1.9781611972771.42 | verified (exact) |
| 29 | `Jacovi2020Faithfulness` | inproceedings | Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics (2020) | ACL Anthology `2020.acl-main.386` (DOI 10.18653/v1/2020.acl-main.386) | https://aclanthology.org/2020.acl-main.386/ | verified (exact) |
| 30 | `CohenWang2024ContextCite` | inproceedings | Advances in Neural Information Processing Systems (2024) | arXiv:2409.00729 + OpenAlex W4415796230 | https://arxiv.org/abs/2409.00729 | verified (exact) |
| 31 | `LinuxVM` | misc | Linux kernel documentation (`/proc/sys/vm/`, v6.7) (2024) | Official page (HTTP 200, citation_*/title meta) | https://kernel.org/doc/html/v6.7/admin-guide/sysctl/vm.html | verified (exact) |
| 32 | `LinuxTimerSlack` | misc | Linux man-pages 6.20 `PR_SET_TIMERSLACK(2const)` (2026) | Official page (HTTP 200, citation_*/title meta) | https://man7.org/linux/man-pages/man2/PR_SET_TIMERSLACK.2const.html | verified (exact) |
| 33 | `LinuxAffinity` | misc | Linux man-pages 6.20 `sched_setaffinity(2)` (2026) | Official page (HTTP 200, citation_*/title meta) | https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html | verified (exact) |
| 34 | `Gao2023ALCE` | inproceedings | Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing (2023) | ACL Anthology `2023.emnlp-main.398` (DOI 10.18653/v1/2023.emnlp-main.398) | https://aclanthology.org/2023.emnlp-main.398/ | verified (exact) |
| 35 | `Rashkin2023AIS` | article | Computational Linguistics (2023) | ACL Anthology `2023.cl-4.2` (DOI 10.1162/coli_a_00486) | https://aclanthology.org/2023.cl-4.2/ | verified (exact) |
| 36 | `Min2023FActScore` | inproceedings | Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing (2023) | ACL Anthology `2023.emnlp-main.741` (DOI 10.18653/v1/2023.emnlp-main.741) | https://aclanthology.org/2023.emnlp-main.741/ | verified (exact) |
| 37 | `Turpin2023Unfaithful` | inproceedings | Advances in Neural Information Processing Systems (2023) | arXiv:2305.04388 + OpenAlex W7133228402 | https://arxiv.org/abs/2305.04388 | verified (exact) |
| 38 | `Lanham2023CoTFaithfulness` | misc | arXiv:2307.13702 (2023) | arXiv:2307.13702 + OpenAlex W4385327568 | https://arxiv.org/abs/2307.13702 | verified (exact) |
| 39 | `Kadavath2022Know` | misc | arXiv:2207.05221 (2022) | arXiv:2207.05221 + OpenAlex W4285429195 | https://arxiv.org/abs/2207.05221 | verified (exact) |
| 40 | `Kuhn2023SemanticUncertainty` | inproceedings | International Conference on Learning Representations (2023) | arXiv:2302.09664 + OpenAlex W4321594373 | https://arxiv.org/abs/2302.09664 | verified (exact) |
| 41 | `Quach2024ConformalLM` | inproceedings | International Conference on Learning Representations (2024) | arXiv:2306.10193 + OpenAlex W4381551003 | https://arxiv.org/abs/2306.10193 | verified (exact) |
| 42 | `Yang2024OPRO` | inproceedings | International Conference on Learning Representations (2024) | arXiv:2309.03409 + OpenAlex W4386554921 | https://arxiv.org/abs/2309.03409 | verified (exact) |
| 43 | `Bohnet2022AttributedQA` | misc | arXiv:2212.08037 (2022) | arXiv:2212.08037 + OpenAlex W4311731003 | https://arxiv.org/abs/2212.08037 | verified (exact) |
| 44 | `Gao2023RARR` | inproceedings | Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (2023) | ACL Anthology `2023.acl-long.910` (DOI 10.18653/v1/2023.acl-long.910) | https://aclanthology.org/2023.acl-long.910/ | verified (exact) |
| 45 | `Liu2023Verifiability` | inproceedings | Findings of the Association for Computational Linguistics: EMNLP 2023 (2023) | ACL Anthology `2023.findings-emnlp.467` (DOI 10.18653/v1/2023.findings-emnlp.467) | https://aclanthology.org/2023.findings-emnlp.467/ | verified (exact) |
| 46 | `Wiseman2017DataToDocument` | inproceedings | Proceedings of the 2017 Conference on Empirical Methods in Natural Language Processing (2017) | ACL Anthology `D17-1239` (DOI 10.18653/v1/D17-1239) | https://aclanthology.org/D17-1239/ | verified (exact) |
| 47 | `Thomson2020GoldStandard` | inproceedings | Proceedings of the 13th International Conference on Natural Language Generation (2020) | ACL Anthology `2020.inlg-1.22` (DOI 10.18653/v1/2020.inlg-1.22) | https://aclanthology.org/2020.inlg-1.22/ | verified (exact) |
| 48 | `Maynez2020Faithfulness` | inproceedings | Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics (2020) | ACL Anthology `2020.acl-main.173` (DOI 10.18653/v1/2020.acl-main.173) | https://aclanthology.org/2020.acl-main.173/ | verified (exact) |
| 49 | `Ji2023HallucinationSurvey` | article | ACM Computing Surveys (2023) | Crossref `10.1145/3571730` | https://doi.org/10.1145/3571730 | verified (exact) |
| 50 | `Chen2020TabFact` | inproceedings | International Conference on Learning Representations (2020) | arXiv:1909.02164 + OpenAlex W2971822538 | https://arxiv.org/abs/1909.02164 | verified (exact) |
| 51 | `Chen2020LogicNLG` | inproceedings | Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics (2020) | ACL Anthology `2020.acl-main.708` (DOI 10.18653/v1/2020.acl-main.708) | https://aclanthology.org/2020.acl-main.708/ | verified (exact) |
| 52 | `Longpre2021KnowledgeConflicts` | inproceedings | Proceedings of the 2021 Conference on Empirical Methods in Natural Language Processing (2021) | ACL Anthology `2021.emnlp-main.565` (DOI 10.18653/v1/2021.emnlp-main.565) | https://aclanthology.org/2021.emnlp-main.565/ | verified (exact) |
| 53 | `Xie2024ChameleonSloth` | inproceedings | International Conference on Learning Representations (2024) | arXiv:2305.13300 + OpenAlex W4377865953 | https://arxiv.org/abs/2305.13300 | verified (exact) |
| 54 | `Shi2023Distracted` | inproceedings | Proceedings of the 40th International Conference on Machine Learning (2023) | PMLR `v202/shi23a` + OpenAlex W4319049323 | https://proceedings.mlr.press/v202/shi23a.html | verified — author-name fix applied |
| 55 | `Liu2024LostMiddle` | article | Transactions of the Association for Computational Linguistics (2024) | ACL Anthology `2024.tacl-1.9` (DOI 10.1162/tacl_a_00638) | https://aclanthology.org/2024.tacl-1.9/ | verified (exact) |
| 56 | `DeYoung2020ERASER` | inproceedings | Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics (2020) | ACL Anthology `2020.acl-main.408` (DOI 10.18653/v1/2020.acl-main.408) | https://aclanthology.org/2020.acl-main.408/ | verified (exact) |
| 57 | `Atanasova2023FaithfulnessTests` | inproceedings | Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 2: Short Papers) (2023) | ACL Anthology `2023.acl-short.25` (DOI 10.18653/v1/2023.acl-short.25) | https://aclanthology.org/2023.acl-short.25/ | verified (exact) |
| 58 | `Parcalabescu2024SelfConsistency` | inproceedings | Proceedings of the 62nd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (2024) | ACL Anthology `2024.acl-long.329` (DOI 10.18653/v1/2024.acl-long.329) | https://aclanthology.org/2024.acl-long.329/ | verified (exact) |
| 59 | `Madsen2024SelfExplanations` | inproceedings | Findings of the Association for Computational Linguistics: ACL 2024 (2024) | ACL Anthology `2024.findings-acl.19` (DOI 10.18653/v1/2024.findings-acl.19) | https://aclanthology.org/2024.findings-acl.19/ | verified (exact) |
| 60 | `Tian2023JustAsk` | inproceedings | Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing (2023) | ACL Anthology `2023.emnlp-main.330` (DOI 10.18653/v1/2023.emnlp-main.330) | https://aclanthology.org/2023.emnlp-main.330/ | verified (exact) |
| 61 | `Xiong2024ExpressUncertainty` | inproceedings | International Conference on Learning Representations (2024) | arXiv:2306.13063 + OpenAlex W7055216282 | https://arxiv.org/abs/2306.13063 | verified (exact) |
| 62 | `Mohri2024ConformalFactuality` | inproceedings | Proceedings of the 41st International Conference on Machine Learning (2024) | PMLR `v235/mohri24a` + OpenAlex W4391988394 | https://proceedings.mlr.press/v235/mohri24a.html | verified (exact) |
| 63 | `Sogaard2021RandomSplits` | inproceedings | Proceedings of the 16th Conference of the European Chapter of the Association for Computational Linguistics: Main Volume (2021) | ACL Anthology `2021.eacl-main.156` (DOI 10.18653/v1/2021.eacl-main.156) | https://aclanthology.org/2021.eacl-main.156/ | verified (exact) |
| 64 | `Dodge2019ShowYourWork` | inproceedings | Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing and the 9th International Joint Conference on Natural Language Processing (EMNLP-IJCNLP) (2019) | ACL Anthology `D19-1224` (DOI 10.18653/v1/D19-1224) | https://aclanthology.org/D19-1224/ | verified (exact) |
| 65 | `Zha2023AlignScore` | inproceedings | Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (2023) | ACL Anthology `2023.acl-long.634` (DOI 10.18653/v1/2023.acl-long.634) | https://aclanthology.org/2023.acl-long.634/ | verified (exact) |
| 66 | `Tang2024MiniCheck` | inproceedings | Proceedings of the 2024 Conference on Empirical Methods in Natural Language Processing (2024) | ACL Anthology `2024.emnlp-main.499` (DOI 10.18653/v1/2024.emnlp-main.499) | https://aclanthology.org/2024.emnlp-main.499/ | verified (exact) |
| 67 | `Wallat2025Correctness` | inproceedings | Proceedings of the 2025 International ACM SIGIR Conference on Innovative Concepts and Theories in Information Retrieval (ICTIR) (2025) | Crossref `10.1145/3731120.3744592` | https://doi.org/10.1145/3731120.3744592 | verified (exact) |
| 68 | `Xu2025CiteEval` | inproceedings | Proceedings of the 63rd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (2025) | ACL Anthology `2025.acl-long.1574` (DOI 10.18653/v1/2025.acl-long.1574) | https://aclanthology.org/2025.acl-long.1574/ | verified (exact) |
| 69 | `Chu2026ETracer` | inproceedings | Proceedings of the 2026 Conference on Empirical Methods in Natural Language Processing (2026) | ACL Anthology `2026.emnlp-main.314` (DOI 10.18653/2026.emnlp-main.314) | https://aclanthology.org/2026.emnlp-main.314/ | verified (exact) |
| 70 | `Xing2025EvidenceAttribution` | inproceedings | Proceedings of the 2025 Conference of the Nations of the Americas Chapter of the Association for Computational Linguistics: Human Language Technologies (Volume 1: Long Papers) (2025) | ACL Anthology `2025.naacl-long.282` (DOI 10.18653/v1/2025.naacl-long.282) | https://aclanthology.org/2025.naacl-long.282/ | verified (exact) |
| 71 | `Shen2025TrustworthyCitation` | inproceedings | Findings of the Association for Computational Linguistics: ACL 2025 (2025) | ACL Anthology `2025.findings-acl.919` (DOI 10.18653/v1/2025.findings-acl.919) | https://aclanthology.org/2025.findings-acl.919/ | verified (exact) |
| 72 | `Ernst2025SentenceAttribution` | inproceedings | Findings of the Association for Computational Linguistics: EMNLP 2025 (2025) | ACL Anthology `2025.findings-emnlp.339` (DOI 10.18653/v1/2025.findings-emnlp.339) | https://aclanthology.org/2025.findings-emnlp.339/ | verified (exact) |
| 73 | `Ravichander2025HaloGen` | inproceedings | Proceedings of the 63rd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (2025) | ACL Anthology `2025.acl-long.71` (DOI 10.18653/v1/2025.acl-long.71) | https://aclanthology.org/2025.acl-long.71/ | verified (exact) |
| 74 | `Li2025ContextFaithfulness` | inproceedings | Findings of the Association for Computational Linguistics: ACL 2025 (2025) | ACL Anthology `2025.findings-acl.247` (DOI 10.18653/v1/2025.findings-acl.247) | https://aclanthology.org/2025.findings-acl.247/ | verified (exact) |
| 75 | `Ming2025FaithEval` | misc | International Conference on Learning Representations (ICLR); arXiv:2410.03727 (2025) | arXiv:2410.03727 + OpenAlex W4403928879 | https://arxiv.org/abs/2410.03727 | verified (exact) |
| 76 | `Kirichenko2025AbstentionBench` | misc | NeurIPS Datasets and Benchmarks Track; arXiv:2506.09038 (2025) | arXiv:2506.09038 + OpenAlex W4417258166 | https://arxiv.org/abs/2506.09038 | verified (exact) |
| 77 | `Wen2025AbstentionSurvey` | article | Transactions of the Association for Computational Linguistics (2025) | Crossref `10.1162/tacl_a_00754` | https://doi.org/10.1162/tacl_a_00754 | verified (exact) |
| 78 | `Kim2025WhenToSpeak` | inproceedings | Proceedings of the 63rd Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (2025) | ACL Anthology `2025.acl-long.479` (DOI 10.18653/v1/2025.acl-long.479) | https://aclanthology.org/2025.acl-long.479/ | verified (exact) |
| 79 | `Matton2025WalkTheTalk` | misc | International Conference on Learning Representations (ICLR), spotlight; arXiv:2504.14150 (2025) | arXiv:2504.14150 + OpenAlex W4415016237 | https://arxiv.org/abs/2504.14150 | verified (exact) |
| 80 | `Admoni2026Aligning` | inproceedings | Findings of the Association for Computational Linguistics: ACL 2026 (2026) | ACL Anthology `2026.findings-acl.49` (DOI 10.18653/v1/2026.findings-acl.49) | https://aclanthology.org/2026.findings-acl.49/ | verified (exact) |
| 81 | `Alon2026FaithfulSerum` | inproceedings | Proceedings of the 64th Annual Meeting of the Association for Computational Linguistics (Volume 1: Long Papers) (2026) | ACL Anthology `2026.acl-long.300` (DOI 10.18653/v1/2026.acl-long.300) | https://aclanthology.org/2026.acl-long.300/ | verified (exact) |
| 82 | `Arcuschin2026CoTInTheWild` | misc | International Conference on Machine Learning (ICML); arXiv:2503.08679 (2026) | arXiv:2503.08679 + OpenAlex W4416030400 | https://arxiv.org/abs/2503.08679 | verified (exact) |
| 83 | `Pham2026Grace` | inproceedings | Proceedings of the 2026 Conference on Empirical Methods in Natural Language Processing (2026) | ACL Anthology `2026.emnlp-main.1582` (DOI 10.18653/2026.emnlp-main.1582) | https://aclanthology.org/2026.emnlp-main.1582/ | verified (exact) |
| 84 | `Jiang2025Decoupling` | misc | arXiv:2505.17406 (2025) | arXiv:2505.17406 + OpenAlex W6910467080 | https://arxiv.org/abs/2505.17406 | verified (exact) |
| 85 | `LewisLim2025CoTDynamics` | inproceedings | Proceedings of the 2025 Conference on Empirical Methods in Natural Language Processing (2025) | ACL Anthology `2025.emnlp-main.1516` (DOI 10.18653/v1/2025.emnlp-main.1516) | https://aclanthology.org/2025.emnlp-main.1516/ | verified (exact) |
| 86 | `Saxena2025CitationParadigms` | misc | NeurIPS 2025 Workshop on LLM Evaluation; arXiv:2509.21557 (2025) | arXiv:2509.21557 + OpenAlex W7128801722 | https://arxiv.org/abs/2509.21557 | verified (exact) |
| 87 | `Arunkumar2026ContentDetermination` | inproceedings | Proceedings of the 19th International Natural Language Generation Conference: Long Papers (2026) | ACL Anthology `2026.inlg-long.45` | https://aclanthology.org/2026.inlg-long.45/ | verified (exact) |
| 88 | `KEXAONE2026` | misc | LG AI Research EXAONE API Platform docs (`Models`, K-EXAONE) (2026) | Official page (HTTP 200, citation_*/title meta) | https://docs.exaone.ai/en/docs/models | verified (exact) |
| 89 | `Chuang2025SelfCite` | inproceedings | Proceedings of the 42nd International Conference on Machine Learning (2025) | PMLR `v267/chuang25a` + OpenAlex W4407590567 | https://proceedings.mlr.press/v267/chuang25a.html | verified (exact) |

</details>


## 5. Flagged but left unchanged (benign / by design)

- **`Herodotou2020Survey` year 2021**: ACM CSUR 53(2) print issue is 2021-03-31 (Crossref `published-print`), published online 2020-04-26; OpenAlex `publication_year` is 2020. The bib uses the print-issue year 2021 (the key keeps its original 2020 handle). Pages `43:1--43:37` are the ACM article-number form of Crossref/OpenAlex `1-37` (Article 43), confirmed independently ("53(2):43:1–43:37").
- **Author names where the bib follows the paper byline and is more complete than an index field**: `Snoek2012BO` "Adams, Ryan P." (NeurIPS meta: "Adams, Ryan"); `Wang2023SelfConsistency` "Le, Quoc V.", "Chi, Ed H." (ACL BibTeX: "Quoc", "Ed"); `Min2023FActScore` "Koh, Pang Wei" (ACL BibTeX: "Koh, Pang"); `Gao2023RARR` "Zhao, Vincent Y." (ACL BibTeX: "Vincent"); `Liu2023Verifiability` "Liu, Nelson F."; `Wiseman2017DataToDocument` "Shieber, Stuart M.", "Rush, Alexander M."; `Tian2023JustAsk` "Manning, Christopher D."; `Ernst2025SentenceAttribution` "Cheung, Jackie C. K." (ACL BibTeX: "Jackie CK").
- **Team authors**: `Qwen2024Qwen25` `{Qwen Team}` (arXiv byline "Qwen: An Yang, …"); `DeepSeek2025V32` `{DeepSeek-AI}` (arXiv byline "DeepSeek-AI, Aixin Liu, …"); `NVIDIA2026Nemotron3Ultra` `{NVIDIA}` (report byline). Kept as standard practice.
- **Compound surnames / particles / diacritics**: `Bohnet2022AttributedQA` "Baldini Soares, Livio" (arXiv meta: "Livio Baldini Soares"); `Wallat2025Correctness` "de Rijke, Maarten" (Crossref stores family `Rijke`, given `Maarten de`; the rendered reference reads "Maarten de Rijke"); `Matton2025WalkTheTalk` "K{\i}c{\i}man, Emre" (dotless ı, arXiv "Kıcıman, Emre"); `VanAken2017OtterTune` "Van Aken, Dana".
- **`Arunkumar2026ContentDetermination`**: ACL BibTeX author `Arunkumar, V.` (the ACL page meta prints "V Arunkumar"); bib keeps `Arunkumar, V.` so it renders "(Arunkumar, 2026)". The INLG 2026 record has no DOI (`citation_doi` empty) — none added.
- **`Golovin2017Vizier` given names**: bib "Kochanski, Greg" / "Karro, John" match Crossref ("Greg", "John"); the Google Research page prints "Greg Kochanski" / "John Elliot Karro".
- **ICLR / ICML / NeurIPS entries linked through arXiv** (ICLR has no DOI): venue confirmed from arXiv comments and OpenAlex venue — `Wang2023SelfConsistency` (comment "Published at ICLR 2023"), `Angelopoulos2024CRC` (OpenAlex ICLR 2024), `Farinhas2024NCRC` (comment "ICLR 2024"), `Kuhn2023SemanticUncertainty` (comment "ICLR 2023 (Spotlight)"), `Quach2024ConformalLM` (comment "ICLR 2024"), `Yang2024OPRO` (comment "ICLR 2024"), `Chen2020TabFact` (comment "Accepted to ICLR 2020"), `Xie2024ChameleonSloth` (comment "ICLR 2024 (Spotlight)"), `Xiong2024ExpressUncertainty` (comment "accepted by ICLR 2024"), `Ming2025FaithEval` (comment "published at ICLR 2025"), `Matton2025WalkTheTalk` (comment "ICLR 2025 (spotlight)"), `Arcuschin2026CoTInTheWild` (comment "Published at the 43rd ICML 2026"), `Turpin2023Unfaithful` (comment "NeurIPS 2023"; OpenAlex biblio vol. 36, pp. 74952–74965), `CohenWang2024ContextCite` (OpenAlex NeurIPS biblio vol. 37, pp. 95764–95807), `Kirichenko2025AbstentionBench` (OpenAlex NeurIPS 2025, proceedings URL `...Datasets_and_Benchmarks_Track.html`), `Saxena2025CitationParadigms` (comment "NeurIPS 2025 LLM Evaluation Workshop").
- **Missing pages are correct**: ICLR papers have no page numbers; NeurIPS entries without page meta (`Snoek2012BO`, `Geifman2017Selective`) are left without pages, while entries whose proceedings page gives pages carry them (`Gibbs2021ACI` 1660–1672, `Lewis2020RAG` 9459–9474).
- **Documentation/model-card entries** use constructed citation titles, not verbatim page titles: `KEXAONE2026` ("K-EXAONE Model Card, EXAONE API Platform" vs page title "Models | EXAONE API Platform" — page introduces K-EXAONE by LG AI Research); `Google2026Gemini31Pro` (model card published 2026-02-19); `Google2026Gemini38Flash` (model card published 2026-09-02); `LinuxVM` (kernel v6.7 `/proc/sys/vm/` docs, page title adds "— The Linux Kernel documentation"); `LinuxTimerSlack` and `LinuxAffinity` (man7 pages, Linux man-pages 6.20 dated 2026-02-08 → year 2026). All URLs answered HTTP 200 and match the cited subject.
- **`NVIDIA2026Nemotron3Ultra`**: title and byline match the 65-page official PDF dated 2026-06-09 ("Nemotron 3 Ultra: Open, Efficient Mixture-of-Experts Hybrid Mamba-Transformer Model for Agentic Reasoning", NVIDIA).

## 6. Published-version notes (optional author decision)

Both are the same works as the cited arXiv preprints (title and lead authors match). The bib entries were **not** changed; recorded here per the audit brief.

1. **`Jiang2025Decoupling`** — bib cites arXiv:2505.17406 (2025), 5 authors: Jiang, Enyi; Xu, Changming; Singh, Nischay; Qiu, Tian; Singh, Gagandeep.
   - Live: published in **Transactions on Machine Learning Research (TMLR), May 2026** (jmlr.org/tmlr/papers lists "Enyi Jiang, Changming Xu, Nischay Singh, Gagandeep Singh, May 2026"; the first author's page lists "TMLR 2026" with all 5 authors including Tian Qiu; OpenAlex `W6910467080`, venue TMLR, 2026, OpenReview `pMhTFUdM4G`).
   - Conflict: the TMLR paper listing names 4 authors and omits **Tian Qiu**, whereas arXiv (v1 and v2) lists 5. Because of this author-list difference, the bib keeps the arXiv citation; updating to TMLR 2026 is an author decision.
2. **`Lin2025TuneAgent`** — bib cites arXiv:2508.12551 (2025), Lin, Hongyu; Li, Yuchen; Luo, Haoran; others; note "First released as OS-R1." (verified: arXiv v1 of 18 Aug 2025 is titled "OS-R1: Agentic Operating System Kernel Tuning with Reinforcement Learning"; v2 of 31 May 2026 carries the current title).
   - Live: published at **KDD 2026** — DOI `10.1145/3770855.3817987`, "Proceedings of the 32nd ACM SIGKDD Conference on Knowledge Discovery and Data Mining V.2", pp. 3062–3073, 6 authors (Hongyu Lin, Yuchen Li, Haoran Luo, Zhenghong Lin, Libo Zhang, Mingjie Xing); OpenAlex `W7196931473` (KDD 2026).
   - Conflict: arXiv lists 7 authors (includes **Yanjun Wu**), the KDD version 6. Keeping the arXiv citation avoids the mismatch; switching to the KDD 2026 record is an author decision.

No entry was found with a wrong venue, year, page range, volume, or author order.

## 7. Citation–bibliography synchronization

- Unique `\cite` keys across all `*.tex` sources (LaTeX comments stripped): **89** — identical to the 89 keys in `reference-data.bib` (the appendix cites a subset of the same keys).
- Cited but missing from bib: **0**; in bib but uncited: **0**; duplicate keys: **0**; duplicate titles: **0**; duplicate URLs: **0**; duplicate DOIs: **0**; `\nocite`: 0; manual `\bibitem`: 0.
- Legacy files: `paper/aaai2027.bib` is the stock AAAI template sample (12 example entries such as `em:86`, `c:83`), not referenced by `main.tex` and not part of the paper's bibliography. `paper/appendix_moved/reference-data.bib` is the byte-identical copy of the main bib used by the legacy split build (kept in sync; asserted by a test). No appendix-only references exist outside `reference-data.bib`.

## 8. PDF rebuild verification

- Build (same environment as the `tectonic` target of `paper/Makefile`; `make` itself is not installed in this sandbox):
  `cd paper && TZ=UTC FORCE_SOURCE_DATE=1 SOURCE_DATE_EPOCH=$(git log -1 --format=%ct -- .) /workspace/.tools/tectonic --keep-logs main.tex`
- Result: exit 0, `paper/main.pdf` — **102 pages**, **730,357 bytes**, SHA-256 `0d8efb4734a9f3e2c9338914a6da2d8e823e45fe221c0ec4d2f1de6d24c6c870`.
- Structure (PyMuPDF): **Conclusion** heading on **p.8** (main body ends on p.8), **Limitations** heading on **p.9**, References heading on p.13 (references end on p.17), appendices from p.18. The ACL 8-page main-body limit is preserved.
- Log checks (`main.log`): Overfull `\hbox` 0; "Citation … undefined"/"Reference … undefined" 0; "There were undefined references" 0; `??` 0; `[?]` 0 in the PDF text. `main.blg`: no warnings. Tectonic only reports the pre-existing Underfull box warnings from the appendix tables.
- Anonymity (`scripts/check_pdf_anonymity.py main.pdf`): "main.pdf: 102 pages, 90 distinct links, creationDate D:20261230055350-00'00', creator 'LaTeX with hyperref' — anonymous: text, metadata and links clean". PDF metadata: title/author/subject empty; creator `LaTeX with hyperref`, producer `xdvipdfmx (0.1)`; creation date is the last `paper/` commit time in UTC (2026-12-30 05:53:50 UTC).
- Edited references present in the PDF: "Ed H. Chi" (Shi et al.) and "https://doi.org/10.1145/3097983.3098043" (Google Vizier); the old `research.google/pubs` link no longer appears.

## 9. Files changed by this audit

| File | Change |
|---|---|
| `paper/reference-data.bib` | 2 entries edited: `Golovin2017Vizier` (note URL → verified DOI URL), `Shi2023Distracted` (author `Chi, Ed` → `Chi, Ed H.`) |
| `paper/appendix_moved/reference-data.bib` | synced copy of the above (stays byte-identical) |
| `paper/main.pdf` | rebuilt with Tectonic (102 pp.) |
| `docs/reference_audit_2026-12-31.md` | this audit report |

No experimental numbers, claims, or unrelated prose were modified. Scratch files and raw API caches were kept outside the repository (`/workspace/scratch/ref_audit_semantos/`).


## Addendum (2026-12-31, Round-3 mock review -> Round-4 pass)

Three numerical-claim-verification references were added to `paper/reference-data.bib`
(and the byte-identical `paper/appendix_moved/reference-data.bib`) after the Round-3
mock review noted that prior work beyond table fact-checking was missing. Each was
checked live before inclusion:

| Key | Reference | Verified against |
|---|---|---|
| `Venktesh2024QuanTemp` | Venktesh V, Abhijit Anand, Avishek Anand, Vinay Setty. 2024. QuanTemp: A real-world open-domain benchmark for fact-checking numerical claims. SIGIR '24, pp. 650--660. DOI 10.1145/3626772.3657874 | Crossref `works/10.1145/3626772.3657874` (title, authors, container, pages 650--660, 2024-07-10); arXiv:2403.17169 |
| `Aly2024TabVer` | Rami Aly, Andreas Vlachos. 2024. TabVer: Tabular Fact Verification with Natural Logic. TACL 12:1648--1671. DOI 10.1162/tacl_a_00722 | ACL Anthology `2024.tacl-1.89` landing page and citation record (authors, volume 12, pages 1648--1671, 2024) + Crossref DOI |
| `Chungkham2025ThinkRight` | Primakov Chungkham, Venktesh V, Vinay Setty, Avishek Anand. 2025. Think Right, Not More: Test-Time Scaling for Numerical Claim Verification. Findings of EMNLP 2025, pp. 24345--24363. 2025.findings-emnlp.1322 | ACL Anthology `2025.findings-emnlp.1322` landing page and citation record (authors, Findings EMNLP 2025, pages 24345--24363, DOI 10.18653/v1/2025.findings-emnlp.1322) |

Bibliography total: 89 -> 92 entries; `\cite`-bibliography sync re-checked by the
pytest suite. Current PDF after the 2026-12-31 review-fix pass: 95 pages, 737,137
bytes, SHA-256 `08171fdc4cb9557c9874f28fd4e4086edc817ad4a93d7d68bba041c7138f0384` (see
`docs/mock_review_r3_to_r4_2026-12-31.md` for the Round-4 provenance and
`docs/review_fix_2026-12-31.md` for the latest pass; no reference was added or
removed in the latest pass).
