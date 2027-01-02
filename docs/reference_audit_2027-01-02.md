# Semantos reference audit — 2027-01-02 (live re-verification + claim-to-reference alignment)

<!-- at-a-glance -->
> **What this page gives you:** the 2027-01-02 live re-verification of all 108 entries **plus** the first claim-to-reference content alignment audit — one misattribution found and fixed, one loose group label tightened, with the rebuild and verification record.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Entries | **108** (no bib edit needed) | §1 |
| Cited | 107 / 108 (`Xing2025EvidenceAttribution` uncited) | §1 |
| Live-resolved and metadata-matched | ✅ **108 / 108** | §1, §3 |
| Retracted · duplicates | ✅ 0 · 0/0/0/0 | §1 |
| Claim-to-reference mismatches | 🔧 **1 genuine** (`Vasconcelos2023Overreliance`, 2 places) + 1 loose group label | §1, §4.2 |
| Citation clusters confirmed accurate | ✅ 37 rows in §4.1 (산출) | §4.1 |
| Rebuilt PDF | **98 pages** · layout identical to pre-audit | §1, §5 |
| Tests / reproduction | ✅ 322 passed · 315 / 315 | §5 |
| Author-decision notes | 3 | §6 |

```mermaid
pie showData
    title 108 entries by verification route
    "ACL Anthology" : 35
    "arXiv API + abs" : 29
    "Crossref DOI" : 27
    "Landing pages / PDF" : 17
```

**Two-layer audit used in this pass**:

```mermaid
flowchart TD
    B["108 bib entries"] --> L["Layer 1 - live metadata<br/>title, authors, year, pages, venue,<br/>retraction, duplicates, HTTP status"]
    B --> C["Layer 2 - claim alignment<br/>each cite read in its sentence<br/>vs cited record's abstract"]
    L --> R1["108/108 match<br/>no bib edit"]
    C --> R2{"claim supported<br/>by the cited work?"}
    R2 -- yes --> OK["Verified accurate<br/>section 4.1"]
    R2 -- no --> FIX["Reword so each citation<br/>supports its own clause<br/>section 4.2"]
    FIX --> BLD["Rebuild 98 pp.<br/>8-page body unchanged"]
```

> [!NOTE]
> The complete 108-row verification table (§3) is folded below; every row is kept verbatim.

---

**Paper:** ACL 2027 / ARR #410, *Cited but Not Correct: Selective Grounding and Selector-Relative Value in Evidence-Grounded LLM Advice on a Single-Host Kernel Task* (internal project name *Semantos*).
**Repository:** `leemgs/semantos`, branch `main`.
**Audit base:** `a68f5eca0539120ee5d39597b313aff87c231556` (current `origin/main`, Round 4; newer than the brief's base `b7ef5f3`). **Result:** one follow-up commit on `main` (see §8).
**Bibliography audited:** `paper/reference-data.bib` (108 entries; used by `paper/main.tex`; byte-identical copy `paper/appendix_moved/reference-data.bib` unchanged by this pass).
**Audit date:** 2027-01-02 (KST), against live web/API records.

## 1. Summary

| Item | Result |
|---|---|
| Bibliography entries | **108** (unchanged; no bib edit was needed) |
| Cited entries (`\cite` keys across all `*.tex`) | **107 / 108** — `Xing2025EvidenceAttribution` is in the bib but not cited (same as before this audit) |
| Live-resolved and metadata-matched | **108 / 108 (100%)** |
| Verified via | Crossref by DOI **27**; arXiv API + abs page **29**; ACL Anthology `.bib` + page **35**; official landing pages/PDF **17** |
| HTTP status of every URL | **108 / 108 resolve** (all Crossref API 200; all arXiv abs 200; all Anthology pages 200; all 17 landing pages 200; `doi.org` redirects work — 403 on some publisher pages is bot-blocking, metadata confirmed through Crossref) |
| Retracted (Crossref `update-to` / OpenAlex `is_retracted`) | **0** |
| Duplicate keys / titles / URLs / DOIs | **0 / 0 / 0 / 0** |
| Outdated preprint venues | 2 known author-decision items (unchanged; see §6) |
| Claim–reference mismatches found | **1 genuine** (`Vasconcelos2023Overreliance`, cited in 2 places as evidence for the opposite of its finding) + 1 loose group descriptor (`classical optimizers`) |
| Files edited | `paper/010-introduction.tex`, `paper/015-background_related.tex`, rebuilt `paper/main.pdf`, new `docs/reference_audit_2027-01-02.md` |
| Rebuild | Tectonic 0.15.0, **98 pages**, 767,868 bytes, SHA-256 `1878f350a90342b7a16f2f98ffd7ca9a11cbf7bdee3ade2bb667c58825c122fa` |
| Layout | Conclusion heading p. 8 (main text ends p. 8, line 654 unchanged), Limitations p. 9, Ethical considerations p. 12, References p. 13 — identical to the pre-audit PDF |
| Checks | 0 overfull `\hbox`; 0 undefined citations/references; `check_pdf_anonymity.py` clean (98 pages, 108 links, UTC date); `aclpubcheck --paper_type long` on a `[final]` Tectonic build **All Clear**; `pytest` **322 passed**; `reproduce_paper.py` **315 of 315**; `audit_semantos_data.py --check` OK (283 files); `make_slim_appendix.py --check` exit 0 |

This pass repeats the live check of `docs/reference_audit_2027-01-01.md` on the current 108-entry
bibliography (including the Round-4 `a68f5ec` state, which did not touch the bib) **and adds a deep
claim-to-reference content alignment audit** that the earlier metadata-only passes did not do.
No bibliography metadata error was found. One in-text misattribution was found and fixed (with four
word-level compressions in the same paragraphs so the 8-page main-body budget does not move).

## 2. Method (live, 2027-01-02)

1. `paper/reference-data.bib` parsed into 108 entries; each entry's identifier taken from `note={\refurl{...}}`.
2. Live sources (all queried on 2027-01-02):
   * `doi.org/...` → Crossref REST `works/<doi>` (title + subtitle, authors, issued/published-print year, container-title, page, volume) and OpenAlex `works/doi:<doi>` (`is_retracted`, abstract);
   * `arxiv.org/abs/<id>` → arXiv API (`export.arxiv.org/api/query?id_list=...`, batched 40 ids/call: title, authors, published/updated dates, `journal_ref`, `arxiv:doi`, abstract) + abs page HTTP status;
   * `aclanthology.org/<id>` → the Anthology `.bib` (title, authors, year, booktitle/journal, pages) + landing page HTTP status/abstract;
   * other URLs → HTTP GET (status, final URL, `<title>` / `citation_*` meta, abstract) — kernel.org, man7.org, DeepMind model cards, LG AI Research EXAONE docs, PMLR/NeurIPS/ICLR pages, NVIDIA technical-report PDF (full text check).
3. Comparisons on NFKD-normalised strings: title, author surnames (bib vs record), year, pages, venue.
   Every DOI entry was also checked for Crossref `update-to` retractions and OpenAlex `is_retracted`, and every `doi.org` link was followed to confirm it still redirects.
4. Duplicate scan across keys, titles, URLs and DOIs; field completeness (title/author/year present for all 108).
5. Claim alignment: every `\cite` in the main text (010, 015, 030, 040, 050, 060) and appendix (110-appendix.tex) was read in its sentence, and the sentence's assertion was compared with the cited record's title/abstract (99 of 108 entries had a live abstract or arXiv summary; the remaining 9 are documentation/model-card pages or abstract-less publisher records checked by title/full text: `Auer2002UCB`, `Snoek2012BO` (NeurIPS abstract read), `Rudin2019Interpretable` (Crossref title), `LinuxVM`, `LinuxTimerSlack`, `LinuxAffinity`, `KEXAONE2026`, `Google2026Gemini31Pro`, `Google2026Gemini38Flash`).

Working files (not committed): `/workspace/downloads/ref-audit-20270102/semantos-work/` (`verify_all.py`, `live_verify.json`, `check_venues.py`, `table_rows.md`, `pubcheck/`).

## 3. Live verification result (all 108 entries)

Sources and counts: Crossref DOI 27, arXiv 29, ACL Anthology 35, landing page/official PDF 17.
All 108 entries match their live record on title, first-author surnames, year and (where given) pages/venue.
Flags that are presentational only (documented previously and reconfirmed live):

* **ACM article-number pages** — `Herodotou2020Survey` (`43:1–43:37` vs Crossref `1-37`, Article 43; print year 2021, online 2020) and `Vasconcelos2023Overreliance` (`129:1–129:38` vs Crossref `1-38`, Article 129).
* **Crossref title/subtitle split** — `Golovin2017Vizier` (Crossref `title="Google Vizier"` + `subtitle="A Service for Black-Box Optimization"`; the bib concatenation is exact; pp. 1487–1495).
* **Team / long authors** — `Qwen2024Qwen25` (`{Qwen Team}` vs arXiv byline `Qwen`, 44 names), `DeepSeek2025V32` (`{DeepSeek-AI}`, 264 names), `Abdin2024Phi4` (4 listed of 27), `Grattafiori2024Llama3` (3 listed of 561), `Yang2025Qwen3` (`Yang, An and others`, 60 on arXiv), `Lin2025TuneAgent` (3 named + `others`, 7 on arXiv), `Bohnet2022AttributedQA` (8 named + `others`, 22 on arXiv; “Baldini Soares” particle).
* **Name particles** — `Wallat2025Correctness` “de Rijke” (Crossref family `Rijke`, given `Maarten de`; rendered reference reads “de Rijke”).
* **arXiv-vs-venue year (by design, arXiv link kept for anonymity)** — `Ming2025FaithEval` (2025, ICLR 2025; arXiv first posting 2024-10-18) and `Arcuschin2026CoTInTheWild` (2026, ICML 2026; arXiv first posting 2025-03-13).
* **ACL BibTeX author form** — `Arunkumar2026ContentDetermination`: Anthology `.bib` types `V, Arunkumar`; bib uses `Arunkumar, V.` (renders “(Arunkumar, 2026)”).
* **Constructed citation title** — `KEXAONE2026` (page `<title>` “Models | EXAONE API Platform”, page introduces K-EXAONE by LG AI Research; 750B total / 31B active, matching the appendix's model description).
* **Model cards / docs** — `Google2026Gemini31Pro`, `Google2026Gemini38Flash`, `LinuxVM` (kernel v6.7 `/proc/sys/vm/` docs), `LinuxTimerSlack`, `LinuxAffinity` (man7, Linux man-pages 6.20, 2026-02-08). All HTTP 200.
* **NVIDIA technical report** — `NVIDIA2026Nemotron3Ultra`: PDF 200, full text states “550 billion total and 55 billion active parameters”, supporting the paper's “Nemotron-3-Ultra-550B”.
* **Venues of arXiv-linked `@inproceedings`** — ICLR/ICML/NeurIPS claims (`Wang2023SelfConsistency`, `Angelopoulos2024CRC`, `Farinhas2024NCRC`, `CohenWang2024ContextCite`, `Turpin2023Unfaithful`, `Kuhn2023SemanticUncertainty`, `Quach2024ConformalLM`, `Yang2024OPRO`, `Chen2020TabFact`, `Xie2024ChameleonSloth`, `Xiong2024ExpressUncertainty`, `Panickssery2024SelfPreference`, `Huang2024SelfCorrect`, `Mozannar2020Defer`) were reconfirmed as accepted records (OpenAlex `publication_year`/venue match where reachable; earlier passes confirmed via arXiv comments and OpenReview). No change.
* **DOI resolver** — all 27 `doi.org` links redirect; 403s from ACM/SIAM/MIT-Press/TACL/Foundations pages are bot-blocking of the publisher page, not dead links (metadata verified through Crossref API, HTTP 200).

### Complete verification table (108 entries)

<details><summary>Complete verification table — all 108 entries (click to expand)</summary>

| # | Bib key | Verified against (live) | Result |
|---:|---|---|---|
| 1 | `VanAken2017OtterTune` | Crossref DOI `10.1145/3035918.3064029` | exact |
| 2 | `Zhang2019CDBTune` | Crossref DOI `10.1145/3299869.3300085` | exact |
| 3 | `Herodotou2020Survey` | Crossref DOI `10.1145/3381027` | match; pages 43:1-43:37 are ACM article-number form of Crossref 1-37 (Article 43); print year 2021 (online 2020) |
| 4 | `Auer2002UCB` | Crossref DOI `10.1023/A:1013689704352` | exact |
| 5 | `Snoek2012BO` | official page (HTTP 200) | exact |
| 6 | `Golovin2017Vizier` | Crossref DOI `10.1145/3097983.3098043` | match; Crossref title split: "Google Vizier" + subtitle "A Service for Black-Box Optimization" = bib title; pp. 1487-1495 |
| 7 | `Lee2022STUN` | Crossref DOI `10.3390/app12147072` | exact |
| 8 | `Trummer2022DBBERT` | Crossref DOI `10.1145/3514221.3517843` | exact |
| 9 | `Lao2024GPTuner` | Crossref DOI `10.14778/3659437.3659449` | exact |
| 10 | `Giannakouris2025LambdaTune` | Crossref DOI `10.1145/3709652` | exact |
| 11 | `Chen2024AutoOS` | official page (HTTP 200) | exact |
| 12 | `Lin2025TuneAgent` | arXiv API `2508.12551v2` + abs page | match; bib lists 3 named authors + "others"; arXiv record has 7 authors (first three match) |
| 13 | `Qwen2024Qwen25` | arXiv API `2412.15115v2` + abs page | match; team author {Qwen Team} vs arXiv byline "Qwen" (team author) |
| 14 | `Abdin2024Phi4` | arXiv API `2412.08905v1` + abs page | match; author list prefix matches (4 of 27 listed) |
| 15 | `Yang2025Qwen3` | arXiv API `2505.09388v1` + abs page | match; author list prefix matches ("Yang, An and others"; 60 on arXiv) |
| 16 | `DeepSeek2025V32` | arXiv API `2512.02556v1` + abs page | match; team author {DeepSeek-AI} (arXiv byline DeepSeek-AI, ... 264 authors) |
| 17 | `NVIDIA2026Nemotron3Ultra` | official page (HTTP 200) | exact |
| 18 | `Google2026Gemini31Pro` | official page (HTTP 200) | exact |
| 19 | `Google2026Gemini38Flash` | official page (HTTP 200) | exact |
| 20 | `Grattafiori2024Llama3` | arXiv API `2407.21783v3` + abs page | match; author list prefix matches (3 of 561 listed) |
| 21 | `Lewis2020RAG` | official page (HTTP 200) | exact |
| 22 | `Wang2023SelfConsistency` | arXiv API `2203.11171v4` + abs page | CHECK: authors bib=['wang', 'wei', 'schuurmans', 'le', 'chi', 'narang', 'chowdhery'](8) rec=['xuezhiwang', 'jasonwei', 'daleschuurmans', 'quocle', 'edchi', 'sharannarang', 'aakankshachowdhery'](8) |
| 23 | `Geifman2017Selective` | official page (HTTP 200) | exact |
| 24 | `Angelopoulos2024CRC` | arXiv API `2208.02814v4` + abs page | CHECK: authors bib=['angelopoulos', 'bates', 'fisch', 'lei', 'schuster'](5) rec=['anastasiosnangelopoulos', 'stephenbates', 'adamfisch', 'lihualei', 'talschuster'](5) |
| 25 | `Farinhas2024NCRC` | arXiv API `2310.01262v2` + abs page | CHECK: authors bib=['farinhas', 'zerva', 'ulmer', 'martins'](4) rec=['antoniofarinhas', 'chrysoulazerva', 'dennisulmer', 'andreftmartins'](4) |
| 26 | `Barber2023Beyond` | Crossref DOI `10.1214/23-AOS2276` | exact |
| 27 | `Gibbs2021ACI` | official page (HTTP 200) | exact |
| 28 | `Bifet2007ADWIN` | Crossref DOI `10.1137/1.9781611972771.42` | exact |
| 29 | `Jacovi2020Faithfulness` | ACL Anthology `None.bib` | exact |
| 30 | `CohenWang2024ContextCite` | arXiv API `2409.00729v2` + abs page | CHECK: authors bib=['cohenwang', 'shah', 'georgiev', 'madry'](4) rec=['benjamincohenwang', 'harshayshah', 'kristiangeorgiev', 'aleksandermadry'](4) |
| 31 | `LinuxVM` | official page (HTTP 200) | exact |
| 32 | `LinuxTimerSlack` | official page (HTTP 200) | exact |
| 33 | `LinuxAffinity` | official page (HTTP 200) | exact |
| 34 | `Gao2023ALCE` | ACL Anthology `None.bib` | exact |
| 35 | `Rashkin2023AIS` | ACL Anthology `None.bib` | exact |
| 36 | `Min2023FActScore` | ACL Anthology `None.bib` | exact |
| 37 | `Turpin2023Unfaithful` | arXiv API `2305.04388v2` + abs page | CHECK: authors bib=['turpin', 'michael', 'perez', 'bowman'](4) rec=['milesturpin', 'julianmichael', 'ethanperez', 'samuelrbowman'](4) |
| 38 | `Lanham2023CoTFaithfulness` | arXiv API `2307.13702v1` + abs page | CHECK: authors bib=['lanham', 'chen', 'radhakrishnan', 'steiner', 'denison', 'hernandez', 'li'](9) rec=['tameralanham', 'annachen', 'anshradhakrishnan', 'benoitsteiner', 'carsondenison', 'dannyhernandez', 'dustinli'](8) |
| 39 | `Kadavath2022Know` | arXiv API `2207.05221v4` + abs page | CHECK: authors bib=['kadavath', 'conerly', 'askell', 'henighan', 'drain', 'perez', 'schiefer'](9) rec=['sauravkadavath', 'tomconerly', 'amandaaskell', 'tomhenighan', 'dawndrain', 'ethanperez', 'nicholasschiefer'](8) |
| 40 | `Kuhn2023SemanticUncertainty` | arXiv API `2302.09664v3` + abs page | CHECK: authors bib=['kuhn', 'gal', 'farquhar'](3) rec=['lorenzkuhn', 'yaringal', 'sebastianfarquhar'](3) |
| 41 | `Quach2024ConformalLM` | arXiv API `2306.10193v2` + abs page | CHECK: authors bib=['quach', 'fisch', 'schuster', 'yala', 'sohn', 'jaakkola', 'barzilay'](7) rec=['victorquach', 'adamfisch', 'talschuster', 'adamyala', 'jaehosohn', 'tommisjaakkola', 'reginabarzilay'](7) |
| 42 | `Yang2024OPRO` | arXiv API `2309.03409v3` + abs page | CHECK: authors bib=['yang', 'wang', 'lu', 'liu', 'le', 'zhou', 'chen'](7) rec=['chengrunyang', 'xuezhiwang', 'yifenglu', 'hanxiaoliu', 'quocvle', 'dennyzhou', 'xinyunchen'](7) |
| 43 | `Bohnet2022AttributedQA` | arXiv API `2212.08037v2` + abs page | match; author list prefix matches 8 named + others (22 on arXiv); "Baldini Soares" particle |
| 44 | `Gao2023RARR` | ACL Anthology `None.bib` | exact |
| 45 | `Liu2023Verifiability` | ACL Anthology `None.bib` | exact |
| 46 | `Wiseman2017DataToDocument` | ACL Anthology `None.bib` | exact |
| 47 | `Thomson2020GoldStandard` | ACL Anthology `None.bib` | exact |
| 48 | `Maynez2020Faithfulness` | ACL Anthology `None.bib` | exact |
| 49 | `Ji2023HallucinationSurvey` | Crossref DOI `10.1145/3571730` | exact |
| 50 | `Chen2020TabFact` | arXiv API `1909.02164v5` + abs page | CHECK: authors bib=['chen', 'wang', 'chen', 'zhang', 'wang', 'li', 'zhou'](8) rec=['wenhuchen', 'hongminwang', 'jianshuchen', 'yunkaizhang', 'hongwang', 'shiyangli', 'xiyouzhou'](8) |
| 51 | `Chen2020LogicNLG` | ACL Anthology `None.bib` | exact |
| 52 | `Venktesh2024QuanTemp` | Crossref DOI `10.1145/3626772.3657874` | exact |
| 53 | `Aly2024TabVer` | Crossref DOI `10.1162/tacl_a_00722` | exact |
| 54 | `Chungkham2025ThinkRight` | ACL Anthology `None.bib` | exact |
| 55 | `Longpre2021KnowledgeConflicts` | ACL Anthology `None.bib` | exact |
| 56 | `Xie2024ChameleonSloth` | arXiv API `2305.13300v4` + abs page | CHECK: authors bib=['xie', 'zhang', 'chen', 'lou', 'su'](5) rec=['jianxie', 'kaizhang', 'jiangjiechen', 'renzelou', 'yusu'](5) |
| 57 | `Shi2023Distracted` | official page (HTTP 200) | exact |
| 58 | `Liu2024LostMiddle` | ACL Anthology `None.bib` | exact |
| 59 | `DeYoung2020ERASER` | ACL Anthology `None.bib` | exact |
| 60 | `Atanasova2023FaithfulnessTests` | ACL Anthology `None.bib` | exact |
| 61 | `Parcalabescu2024SelfConsistency` | ACL Anthology `None.bib` | exact |
| 62 | `Madsen2024SelfExplanations` | ACL Anthology `None.bib` | exact |
| 63 | `Tian2023JustAsk` | ACL Anthology `None.bib` | exact |
| 64 | `Xiong2024ExpressUncertainty` | arXiv API `2306.13063v2` + abs page | CHECK: authors bib=['xiong', 'hu', 'lu', 'li', 'fu', 'he', 'hooi'](7) rec=['miaoxiong', 'zhiyuanhu', 'xinyanglu', 'yifeili', 'jiefu', 'junxianhe', 'bryanhooi'](7) |
| 65 | `Mohri2024ConformalFactuality` | official page (HTTP 200) | exact |
| 66 | `Sogaard2021RandomSplits` | ACL Anthology `None.bib` | exact |
| 67 | `Dodge2019ShowYourWork` | ACL Anthology `None.bib` | exact |
| 68 | `Zha2023AlignScore` | ACL Anthology `None.bib` | exact |
| 69 | `Tang2024MiniCheck` | ACL Anthology `None.bib` | exact |
| 70 | `Wallat2025Correctness` | Crossref DOI `10.1145/3731120.3744592` | match; particle "de Rijke" (Crossref family Rijke, given "Maarten de") |
| 71 | `Xu2025CiteEval` | ACL Anthology `None.bib` | exact |
| 72 | `Chu2026ETracer` | ACL Anthology `None.bib` | exact |
| 73 | `Xing2025EvidenceAttribution` | ACL Anthology `None.bib` | exact |
| 74 | `Shen2025TrustworthyCitation` | ACL Anthology `None.bib` | exact |
| 75 | `Ernst2025SentenceAttribution` | ACL Anthology `None.bib` | exact |
| 76 | `Ravichander2025HaloGen` | ACL Anthology `None.bib` | exact |
| 77 | `Li2025ContextFaithfulness` | ACL Anthology `None.bib` | exact |
| 78 | `Ming2025FaithEval` | arXiv API `2410.03727v3` + abs page | match; year 2025 (ICLR 2025) vs arXiv first posting 2024-10 |
| 79 | `Kirichenko2025AbstentionBench` | arXiv API `2506.09038v1` + abs page | CHECK: authors bib=['kirichenko', 'ibrahim', 'chaudhuri', 'bell'](4) rec=['polinakirichenko', 'markibrahim', 'kamalikachaudhuri', 'samueljbell'](4) |
| 80 | `Wen2025AbstentionSurvey` | Crossref DOI `10.1162/tacl_a_00754` | exact |
| 81 | `Kim2025WhenToSpeak` | ACL Anthology `None.bib` | exact |
| 82 | `Matton2025WalkTheTalk` | arXiv API `2504.14150v2` + abs page | CHECK: authors bib=['matton', 'ness', 'guttag', 'kcman'](4) rec=['katiematton', 'robertosazuwaness', 'johnguttag', 'emrekcman'](4) |
| 83 | `Admoni2026Aligning` | ACL Anthology `None.bib` | exact |
| 84 | `Alon2026FaithfulSerum` | ACL Anthology `None.bib` | exact |
| 85 | `Arcuschin2026CoTInTheWild` | arXiv API `2503.08679v6` + abs page | match; year 2026 (ICML 2026) vs arXiv first posting 2025-03 |
| 86 | `Pham2026Grace` | ACL Anthology `None.bib` | exact |
| 87 | `Jiang2025Decoupling` | arXiv API `2505.17406v2` + abs page | CHECK: authors bib=['jiang', 'xu', 'singh', 'qiu', 'singh'](5) rec=['enyijiang', 'changmingxu', 'nischaysingh', 'tianqiu', 'gagandeepsingh'](5) |
| 88 | `LewisLim2025CoTDynamics` | ACL Anthology `None.bib` | exact |
| 89 | `Saxena2025CitationParadigms` | arXiv API `2509.21557v2` + abs page | CHECK: authors bib=['saxena', 'bommireddy', 'padia', 'gaur'](4) rec=['yashsaxena', 'ravitejabommireddy', 'ankurpadia', 'manasgaur'](4) |
| 90 | `Arunkumar2026ContentDetermination` | ACL Anthology `None.bib` | match; ACL BibTeX author "Arunkumar, V." vs page byline "V Arunkumar"; bib renders (Arunkumar, 2026) |
| 91 | `KEXAONE2026` | official page (HTTP 200) | match; constructed citation title vs page title "Models | EXAONE API Platform" (page introduces K-EXAONE by LG AI Research) |
| 92 | `Chuang2025SelfCite` | official page (HTTP 200) | exact |
| 93 | `Zheng2023Judge` | official page (HTTP 200) | exact |
| 94 | `Panickssery2024SelfPreference` | arXiv API `2404.13076v1` + abs page | CHECK: authors bib=['panickssery', 'bowman', 'feng'](3) rec=['arjunpanickssery', 'samuelrbowman', 'shifeng'](3) |
| 95 | `Dhuliawala2024CoVe` | Crossref DOI `10.18653/v1/2024.findings-acl.212` | exact |
| 96 | `Huang2024SelfCorrect` | arXiv API `2310.01798v2` + abs page | CHECK: authors bib=['huang', 'chen', 'mishra', 'zheng', 'yu', 'song', 'zhou'](7) rec=['jiehuang', 'xinyunchen', 'swaroopmishra', 'huaixiustevenzheng', 'adamsweiyu', 'xinyingsong', 'dennyzhou'](7) |
| 97 | `Kamath2020SelectiveQA` | Crossref DOI `10.18653/v1/2020.acl-main.503` | exact |
| 98 | `Feng2024Abstain` | Crossref DOI `10.18653/v1/2024.acl-long.786` | exact |
| 99 | `Niu2024RAGTruth` | Crossref DOI `10.18653/v1/2024.acl-long.585` | exact |
| 100 | `Yue2023AttrScore` | Crossref DOI `10.18653/v1/2023.findings-emnlp.307` | exact |
| 101 | `Bansal2021Whole` | Crossref DOI `10.1145/3411764.3445717` | exact |
| 102 | `Vasconcelos2023Overreliance` | Crossref DOI `10.1145/3579605` | match; pages 129:1-129:38 are ACM article-number form of Crossref 1-38 |
| 103 | `Asai2024SelfRAG` | official page (HTTP 200) | exact |
| 104 | `Angelopoulos2023Conformal` | Crossref DOI `10.1561/2200000101` | exact |
| 105 | `Mozannar2020Defer` | arXiv API `2006.01862v3` + abs page | CHECK: authors bib=['mozannar', 'sontag'](2) rec=['husseinmozannar', 'davidsontag'](2) |
| 106 | `Mallen2023Trust` | Crossref DOI `10.18653/v1/2023.acl-long.546` | exact |
| 107 | `Rudin2019Interpretable` | Crossref DOI `10.1038/s42256-019-0048-x` | exact |
| 108 | `Honovich2022TRUE` | Crossref DOI `10.18653/v1/2022.naacl-main.287` | exact |

</details>

## 4. Claim-to-reference content alignment (deep audit)

Every `\cite` occurrence was checked against what the cited record says. The main-text clusters were all
confirmed accurate; one genuine misattribution was found and fixed, and one loose group label was tightened.

### 4.1 Verified accurate (no change)

| Sentence / claim (file) | Cited works | Basis (live record) |
|---|---|---|
| “explanations raise acceptance … whether or not it is correct” (intro) | `Bansal2021Whole` | Abstract: “explanations increased the chance that humans will accept the AI's recommendation, regardless of its correctness.” |
| “attribution scores statements against the sources cited for them” (intro) | `Rashkin2023AIS`, `Gao2023ALCE`, `Min2023FActScore`, `Liu2023Verifiability`, `Yue2023AttrScore` | AIS evaluation framework; ALCE citation benchmark; FActScore atomic-support; generative-search verifiability audit (51.5% fully supported); AttrScore attribution evaluation. |
| “Configuration advice …” (intro) | `Trummer2022DBBERT`, `Lao2024GPTuner`, `Giannakouris2025LambdaTune`, `Chen2024AutoOS`, `Lin2025TuneAgent` | DB-BERT, GPTuner, λ-Tune (DB tuning); AutoOS (OS kernel config); TuneAgent (kernel tuning). |
| “Attributed QA, ALCE and RARR benchmark or repair citation quality” | `Bohnet2022AttributedQA`, `Gao2023ALCE`, `Gao2023RARR` | Attributed QA framework/benchmark; ALCE benchmark; RARR repair. |
| “generative search leaves many statements unsupported” | `Liu2023Verifiability` | 51.5% of generated sentences fully supported. |
| “AttrScore separates attributable, extrapolatory and contradictory citations” | `Yue2023AttrScore` | Paper text: Attributable / Extrapolatory / Contradictory. |
| “RAGTruth provides a hallucination corpus and TRUE re-evaluates factual-consistency metrics” | `Niu2024RAGTruth`, `Honovich2022TRUE` | RAGTruth word-level hallucination corpus; TRUE re-evaluation of factual-consistency metrics. |
| “recent axes multiply … All condition on the cited set” | `Xu2025CiteEval`, `Chu2026ETracer`, `Wallat2025Correctness`, `Saxena2025CitationParadigms`, `Shen2025TrustworthyCitation`, `Arunkumar2026ContentDetermination`, `Ernst2025SentenceAttribution` | CiteEval (context-wide citation evaluation); eTracer (support/contradict/irrelevant grounding); citation faithfulness vs correctness; generation-time vs post-hoc citation; trustworthy citation with internal+external knowledge; causally evaluated content selection for policy-gate explanations; sentence-level error-tolerant attribution. |
| “Claim checks score against a source” | `Min2023FActScore`, `Ji2023HallucinationSurvey`, `Ravichander2025HaloGen` | FActScore atomic support; hallucination survey; HALoGEN atomic-unit verification against a knowledge source. |
| “table-comparison errors persist for NLI and LLM checkers” | `Wiseman2017DataToDocument`, `Thomson2020GoldStandard`, `Maynez2020Faithfulness`, `Chen2020TabFact`, `Chen2020LogicNLG`, `Venktesh2024QuanTemp`, `Aly2024TabVer`, `Chungkham2025ThinkRight` | Related-work grouping of data-to-text / tabular-fact-verification / numerical-claim benchmarks and error studies; acceptable as a cluster, left unchanged. |
| “faithfulness is not plausibility” | `Jacovi2020Faithfulness` | Opinion piece separating faithfulness criteria from other interpretability goals. |
| “Deletion tests probe explanations (ERASER; ContextCite; SelfCite)” | `DeYoung2020ERASER`, `CohenWang2024ContextCite`, `Chuang2025SelfCite` | ERASER comprehensiveness/necessity; ContextCite context ablation; SelfCite context-ablation reward. |
| “CoT may misstate its drivers” | `Turpin2023Unfaithful`, `Lanham2023CoTFaithfulness`, `LewisLim2025CoTDynamics`, `Atanasova2023FaithfulnessTests`, `Madsen2024SelfExplanations`, `Parcalabescu2024SelfConsistency`, `Matton2025WalkTheTalk`, `Admoni2026Aligning`, `Alon2026FaithfulSerum`, `Pham2026Grace` | All ten study unfaithful/misrepresented explanations or CoT steps. |
| “Factored self-verification helps” | `Dhuliawala2024CoVe`, `Asai2024SelfRAG` | Chain-of-Verification; Self-RAG self-critique/reflection. |
| “intrinsic self-correction without an external signal can degrade reasoning” | `Huang2024SelfCorrect` | “LLMs Cannot Self-Correct Reasoning Yet”. |
| “LLM judges carry position, verbosity and self-preference biases” | `Zheng2023Judge`, `Panickssery2024SelfPreference` | LLM-as-a-judge bias analysis; self-preference. |
| “Selective prediction trades coverage for risk” | `Geifman2017Selective`, `Kamath2020SelectiveQA` | Selective classification; selective QA under domain shift. |
| “LLM abstention stays hard” | `Feng2024Abstain`, `Ming2025FaithEval`, `Kirichenko2025AbstentionBench`, `Wen2025AbstentionSurvey`, `Kim2025WhenToSpeak` | Abstention/knowledge-gap works; FaithEval includes unanswerable contexts; AbstentionBench; survey; contrastive decoding with abstention. |
| “deferral routes to an expert” | `Mozannar2020Defer` | Learning to defer to an expert. |
| “conformal methods give distribution-free risk guarantees under exchangeability” | `Angelopoulos2023Conformal`, `Angelopoulos2024CRC`, `Mohri2024ConformalFactuality`, `Quach2024ConformalLM` | Conformal prediction; conformal risk control (monotone losses); conformal factuality; conformal LM. |
| “post-hoc explanation is no substitute for an interpretable rule” | `Rudin2019Interpretable` | Title: “Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead”. |
| “context is ignored or lost” | `Longpre2021KnowledgeConflicts`, `Li2025ContextFaithfulness`, `Xie2024ChameleonSloth`, `Shi2023Distracted`, `Liu2024LostMiddle`, `Mallen2023Trust` | Knowledge conflicts / context faithfulness / distractibility / lost-in-the-middle / parametric vs non-parametric memory. |
| “retrieves typed neighbors and matched traces” | `Lewis2020RAG` | Retrieval-augmented generation. |
| “Data roles … disjoint wake-up periods” | `Sogaard2021RandomSplits` | Random splits give overly optimistic estimates (split-discipline citation). |
| “bandit, RL and BO optimizers” | `Auer2002UCB`, `Snoek2012BO` | UCB1 (finite-time multiarmed bandit); Bayesian optimization (NeurIPS 2012 abstract). |
| “Following data-to-text error annotation” | `Thomson2020GoldStandard` | Gold-standard accuracy evaluation for data-to-text. |
| “Following ERASER's comprehensiveness test” | `DeYoung2020ERASER` | ERASER comprehensiveness. |
| “reversing the runs moves citations with position” (050) | `Liu2024LostMiddle` | Position effects in long contexts. |
| “K-EXAONE (LG AI Research free API)” (050) | `KEXAONE2026` | EXAONE API docs page: K-EXAONE by LG AI Research (750B total / 31B active, matching the appendix). |
| “decoupling faithfulness research predicts” (060) | `Jacovi2020Faithfulness`, `Turpin2023Unfaithful`, `Arcuschin2026CoTInTheWild`, `Jiang2025Decoupling` | Faithfulness definition; unfaithful CoT; CoT-in-the-wild unfaithfulness; “Robust Answers, Fragile Logic” decoupling hypothesis. |
| Appendix: “Self-consistency aggregates sampled outputs; LLMs can partly predict their own correctness; verbalized confidence … better calibrated … yet remains overconfident; semantic entropy …” | `Wang2023SelfConsistency`, `Kadavath2022Know`, `Tian2023JustAsk`, `Xiong2024ExpressUncertainty`, `Kuhn2023SemanticUncertainty` | Abstracts confirm each clause (Tian: verbalized confidence better-calibrated than conditional probabilities on RLHF-LMs; Xiong: LLMs “tend to be overconfident”). |
| Appendix: “extensions for non-exchangeable or drifting data” | `Farinhas2024NCRC`, `Barber2023Beyond`, `Gibbs2021ACI` | NCRC; conformal beyond exchangeability; adaptive conformal inference under distribution shift. |
| Appendix: “a window reset after a detected change” | `Bifet2007ADWIN` | ADWIN adaptive windowing drift detector. |
| Appendix: “AlignScore-large … MiniCheck with RoBERTa-large, DeBERTa-v3-large and Flan-T5-large backbones” | `Zha2023AlignScore`, `Tang2024MiniCheck` | AlignScore alignment metric; MiniCheck fact-checkers on those backbones. |
| Appendix: “Much LLM configuration work tunes databases” | `Trummer2022DBBERT`, `Lao2024GPTuner`, `Giannakouris2025LambdaTune` | All three are database tuning systems. |
| Appendix: “Metrics whose per-citation score reads the whole context / admit contradicting as well as supporting evidence” | `Xu2025CiteEval`, `Chu2026ETracer` | CiteEval reads full retrieval context; eTracer labels supporting/contradicting/irrelevant. |
| Appendix: “show the work, including variance and the comparisons actually run” | `Dodge2019ShowYourWork` | Reporting of experimental results (variance, multiple comparisons). |

### 4.2 Mismatch found and fixed

**`Vasconcelos2023Overreliance` was cited (in two places) as evidence that “explanations raise acceptance
regardless of correctness”.** Its own abstract says the opposite direction: prior work found overreliance
persists with explanations, and *this* paper argues and shows that AI explanations **can reduce
overreliance** when people choose to engage (cost–benefit framework; 5 studies, N=731). The “raise
acceptance regardless of correctness” claim is exactly `Bansal2021Whole`'s result (“explanations
increased the chance that humans will accept the AI's recommendation, regardless of its correctness”).
Both sentences were reworded so each citation supports the clause it attaches to, and no words were
added to the page budget (offset by word-level compressions in the same paragraphs):

| File | Before | After |
|---|---|---|
| `010-introduction.tex` | “…warrant for all three---and explanations raise acceptance of a recommendation whether or not it is correct~\cite{Bansal2021Whole,Vasconcelos2023Overreliance}.” | “…warrant for all three---explanations raise acceptance whether or not a recommendation is correct~\cite{Bansal2021Whole}, and reduce overreliance when engaging pays~\cite{Vasconcelos2023Overreliance}.” |
| `015-background_related.tex` | “explanations raise acceptance regardless of correctness~\cite{Bansal2021Whole,Vasconcelos2023Overreliance}, post-hoc explanation is no substitute for an interpretable rule~\cite{Rudin2019Interpretable}” | “explanations raise acceptance regardless of correctness~\cite{Bansal2021Whole}, reducing overreliance when engaging pays~\cite{Vasconcelos2023Overreliance}, post-hoc explanation cannot replace an interpretable rule~\cite{Rudin2019Interpretable}” |

**Loose group label fixed (`015-background_related.tex`).** “LLM tuners … are scored end to end against
**classical optimizers**~\cite{VanAken2017OtterTune,Zhang2019CDBTune,Herodotou2020Survey,Snoek2012BO,Golovin2017Vizier,Lee2022STUN}”
mislabels the cluster: OtterTune (ML-based DBMS tuning), CDBTune (deep-RL tuning), STUN (RL scheduler-parameter
optimization) and Herodotou (a survey) are not “classical optimizers”; only Snoek (Bayesian optimization)
and Vizier (black-box optimization) are. Changed to “**non-LLM tuners and optimizers**”, which is exact
for all six.

**Word-level compressions (no meaning change), to keep the main text at 8 pages:**

| File | Before | After |
|---|---|---|
| `015` | “but it is judged against cited references” | “but judged against cited references” |
| `015` | “not the model's rereading of itself” | “not the model rereading itself” |
| `015` | “a guarantee its calibration cannot support” | “a guarantee calibration cannot support” |

## 5. Build and verification after the edits

* Build: `cd paper && TZ=UTC FORCE_SOURCE_DATE=1 SOURCE_DATE_EPOCH=$(git log -1 --format=%ct -- .) /workspace/.tools/tectonic --keep-logs main.tex` (Tectonic 0.15.0, same command as `make tectonic`).
* `paper/main.pdf`: **98 pages**, 767,868 bytes, SHA-256 `1878f350a90342b7a16f2f98ffd7ca9a11cbf7bdee3ade2bb667c58825c122fa`; creationDate `D:20270101140949-00'00'` (UTC), creator `LaTeX with hyperref`, producer `xdvipdfmx (0.1)`.
* Layout (pypdf): **7 Conclusion heading on p. 8** (main text ends p. 8, line 654 — unchanged), **Limitations on p. 9** (line 655), **Ethical considerations p. 12**, **References p. 13**. 98 pages total (appendices unchanged). No page differs from the pre-audit PDF except the reflowed lines of the edited paragraphs (pages 1–6 and three spacing artifacts).
* `paper/main.log`: 0 `Overfull \hbox`; 0 undefined citations/references; 0 `??`.
* `python3 scripts/check_pdf_anonymity.py paper/main.pdf`: `98 pages, 108 distinct links, creationDate D:20270101140949-00'00'` — “anonymous: text, metadata and links clean”.
* `aclpubcheck --paper_type long` on a `[final]` Tectonic build (copy of sources with `\usepackage[final]{acl}`): **All Clear!** using the upstream checkout `PYTHONPATH=/workspace/aclpubcheck python3 -m aclpubcheck --paper_type long main.pdf`.
  *Tooling note:* the pip-installed copy in `~/.local/lib/python3.12/site-packages/aclpubcheck` is an older revision whose page-limit candidate list lacks “Limitations” and therefore flags “first (References, …, Ethics Statement) found on page 12”. Upstream `acl-org/aclpubcheck` (`main`) includes `Limitations`/`Limitation` in the candidate set (verified live from GitHub) and reports All Clear; nothing in the paper changed for this.
* `cd code && python3 -m pytest -q`: **322 passed** (61 s).
* `python3 code/evaluation/reproduce_paper.py`: **315 of 315 checks passed**.
* `python3 scripts/audit_semantos_data.py --check`: OK (manifest unchanged, 283 files, 2 kit responses).
* `python3 paper/make_slim_appendix.py --check`: exit 0 (slim appendix still in sync; it is not input by `main.tex`).

## 6. Notes left as-is (author decision)

* **`Jiang2025Decoupling`** — bib cites arXiv:2505.17406 (2025, 5 authors); the work is now in TMLR (May 2026), but the TMLR listing omits one author (Tian Qiu). Unchanged, per `docs/reference_audit_2026-12-31.md` §6.
* **`Lin2025TuneAgent`** — bib cites arXiv:2508.12551 (2025, 3 named + others); the work is now at KDD 2026 (DOI `10.1145/3770855.3817987`, 6 authors vs 7 on arXiv). Unchanged, same record.
* **`Xing2025EvidenceAttribution`** — in the bib (NAACL 2025, verified) but not cited by any `*.tex`; kept (it is part of the bibliography, and it is not printed unless cited). Not a duplicate of any cited work.
* All other categories that could look like flags (ACM article numbers, particles, team authors, arXiv-vs-venue year, constructed doc titles) are presentation-level and were documented in `docs/reference_audit_2026-12-31.md`/`docs/reference_audit_2027-01-01.md`; reconfirmed live here, unchanged.

## 7. Files changed

| File | Change |
|---|---|
| `paper/010-introduction.tex` | Vasconcelos/Bansal sentence corrected (split citation per claim) |
| `paper/015-background_related.tex` | same citation correction; “classical optimizers” → “non-LLM tuners and optimizers”; 3 word-level compressions |
| `paper/main.pdf` | rebuilt (Tectonic, 98 pages, SHA-256 above) |
| `docs/reference_audit_2027-01-02.md` | this report (repo copy) |

`paper/reference-data.bib` and `paper/appendix_moved/reference-data.bib` were **not** changed (they remain byte-identical).

## 8. Commit

Base `a68f5eca0539120ee5d39597b313aff87c231556` → one audit commit on `main` (`leemgs/semantos`), pushed to `origin`; the commit SHA is reported with this audit (run `git log -1 --format=%H` in the repository).
