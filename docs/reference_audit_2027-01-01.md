# Semantos reference audit — 2027-01-01 (live, 108/108 entries)

<!-- at-a-glance -->
> **What this page gives you:** the 2027-01-01 live re-check of all 108 bibliography entries, with per-entry evidence for the 16 entries added that day and notes on presentation-only differences.

## At a glance

| Item | Value | Source (section below) |
|---|---|---|
| Entries | **108** (92 + 16 added on 2027-01-01) | §1 |
| Live-resolved and title-matched | ✅ **108 / 108 (100%)** | §1 |
| Fabricated / nonexistent / retracted / duplicate | ✅ 0 | §1 |
| Corrections needed | ✅ 0 | §1, §5 |
| New entries verified individually | 16 | §3 |
| Presentation-only notes | 6 bullets | §4 |

```mermaid
pie showData
    title 108 entries by verification route
    "ACL Anthology .bib" : 35
    "arXiv abs page" : 29
    "Crossref by DOI" : 27
    "Official pages / PDF" : 17
```

```mermaid
flowchart LR
    B["reference-data.bib<br/>108 entries"] --> I["Identifier from<br/>note refurl"]
    I --> D["doi.org: Crossref"]
    I --> X["arXiv: abs meta + OpenAlex"]
    I --> A["Anthology: .bib"]
    I --> O["Other: HTTP fetch"]
    D --> M["Title / first author / year match<br/>retraction + duplicate scan"]
    X --> M
    A --> M
    O --> M
```

---

**Paper:** ACL 2027 / ARR #410, *Cited but Not Correct: Selective Grounding and
Selector-Relative Value in Evidence-Grounded LLM Advice on a Single-Host Kernel
Task* (internal project name *Semantos*).
**Repository:** `leemgs/semantos`, branch `main` (audit base `acca54f`).
**Bibliography audited:** `paper/reference-data.bib` (used by `paper/main.tex`;
byte-identical copy `paper/appendix_moved/reference-data.bib`).
**Audit date:** 2027-01-01 (KST), against live web/API records.

## 1. Summary

| Item | Result |
|---|---|
| Bibliography entries | **108** (was 92 after the 2026-12-31 audit; 16 added by the 2027-01-01 novelty pass) |
| Live-resolved and title-matched | **108 / 108 (100%)** |
| Fabricated / nonexistent / retracted / duplicate | **0** |
| Corrections needed in this pass | **0** |
| Entries verified via | ACL Anthology `.bib` 35; arXiv abs page 29; Crossref by DOI 27; official URL pages / PDF 17 |

This pass repeats the live check of `docs/reference_audit_2026-12-31.md` on
the current 108-entry bibliography, with particular attention to the 16
entries added on 2027-01-01. No entry needed a correction: every title,
first author, year and (where given) page range matched the live record.

## 2. Method

1. `paper/reference-data.bib` parsed into 108 entries (braced fields).
2. Each entry's identifier taken from its `note={\refurl{...}}`:
   * `doi.org/...` → Crossref REST `works/<doi>` (title, subtitle, authors,
     issued/published-print year, container-title, volume, page, retraction
     fields);
   * `arxiv.org/abs/<id>` → `arxiv.org/abs/<id>` `citation_*` meta (title,
     authors, date), with the venue claim cross-checked on OpenAlex
     `works/https://arxiv.org/abs/<id>` (source display name, year,
     `is_retracted`);
   * `aclanthology.org/<id>` → the Anthology `.bib` (title, authors, year,
     pages);
   * other URLs → HTTP fetch (status, page title/content) — kernel.org,
     man7.org, DeepMind model-card pages, LG AI Research EXAONE docs, ICLR
     virtual poster page, NVIDIA technical-report PDF (binary fetched, title
     page read with PyMuPDF: 65 pp., PDF date 2026-06-09, byline NVIDIA).
3. Title comparison on NFKD-normalised alphanumeric strings (SequenceMatcher
   ratio ≥ 0.9, or the source title contained in the bib title as with the
   Crossref `Google Vizier` / subtitle split); first-author family name and
   year compared against the bib fields.
4. Retraction markers (`update-to` retraction on Crossref, `is_retracted` on
   OpenAlex) and duplicate DOI/arXiv/ACL IDs or titles scanned.

Working files (not committed): `/workspace/scratch/semantos-r31/refcheck.py`,
`refcompare.py`, `refcheck_report.json`, cached responses in
`/workspace/scratch/semantos-r31/refcache/`.

## 3. The 16 entries added on 2027-01-01 — live verification

| Bib key | Verified against | Result |
|---|---|---|
| `Zheng2023Judge` | NeurIPS 2023 proceedings page (`proceedings.neurips.cc/...91f18a...`) | title exact; authors Zheng et al. (13); vol 36, 2023 |
| `Panickssery2024SelfPreference` | arXiv 2404.13076 + OpenAlex (`neural information processing systems`, 2024) | title exact; 3 authors; NeurIPS 2024 |
| `Dhuliawala2024CoVe` | Crossref 10.18653/v1/2024.findings-acl.212 | title exact; 7 authors; pp. 3563–3578; 2024 |
| `Huang2024SelfCorrect` | arXiv 2310.01798 + OpenAlex (`International Conference on Learning Representations`, 2024) | title exact; 7 authors; ICLR 2024 |
| `Kamath2020SelectiveQA` | Crossref 10.18653/v1/2020.acl-main.503 | title exact; 3 authors; pp. 5684–5696; 2020 |
| `Feng2024Abstain` | Crossref 10.18653/v1/2024.acl-long.786 | title exact; 6 authors; pp. 14664–14690; 2024 |
| `Niu2024RAGTruth` | Crossref 10.18653/v1/2024.acl-long.585 | title exact; 8 authors; pp. 10862–10878; 2024 |
| `Yue2023AttrScore` | Crossref 10.18653/v1/2023.findings-emnlp.307 | title exact; 6 authors; pp. 4615–4635; 2023 |
| `Bansal2021Whole` | Crossref 10.1145/3411764.3445717 | title exact; 8 authors; pp. 1–16; 2021 (CHI) |
| `Vasconcelos2023Overreliance` | Crossref 10.1145/3579605 | title exact; 6 authors; vol 7, pp. 129:1–129:38; 2023 |
| `Asai2024SelfRAG` | ICLR 2024 virtual poster page 18095 (title on page) | title exact; ICLR 2024 |
| `Angelopoulos2023Conformal` | Crossref 10.1561/2200000101 | title exact; 2 authors; vol 16(4), pp. 494–591; 2023 |
| `Mozannar2020Defer` | arXiv 2006.01862 + OpenAlex (`International Conference on Machine Learning`, 2020) | title exact; 2 authors; PMLR 119, 2020 |
| `Mallen2023Trust` | Crossref 10.18653/v1/2023.acl-long.546 | title exact; 6 authors; pp. 9802–9822; 2023 |
| `Rudin2019Interpretable` | Crossref 10.1038/s42256-019-0048-x | title exact (case only); 1 author; vol 1, pp. 206–215; 2019 |
| `Honovich2022TRUE` | Crossref 10.18653/v1/2022.naacl-main.287 | title exact; 10 authors; pp. 3905–3920; 2022 |

## 4. Notes on entries that differ only in presentation

* `Herodotou2020Survey` — Crossref `issued` is the online date (2020-04-26);
  `published-print` is 2021-03-31, matching the bib `year={2021}`.
* `Golovin2017Vizier` — Crossref returns the title split into `title="Google
  Vizier"` and `subtitle="A Service for Black-Box Optimization"`; the bib
  title is the concatenation (exact match), pp. 1487–1495, 2017.
* `Qwen2024Qwen25` — arXiv author list begins with the corporate author
  `Qwen`; the bib `Qwen Team` is the same group-authored record.
* `Venktesh2024QuanTemp` — Crossref lists family name `V`, given `Venktesh`
  (bib `Venktesh V`), title exact, pp. 650–660, SIGIR 2024.
* `NVIDIA2026Nemotron3Ultra` — technical-report PDF (65 pp., 2026-06-09);
  title page matches the bib title, byline `NVIDIA`.
* `Google2026Gemini31Pro` / `Google2026Gemini38Flash`, `LinuxVM`,
  `LinuxTimerSlack`, `LinuxAffinity`, `KEXAONE2026` — official pages fetched
  with HTTP 200 and the expected page titles.

## 5. Conclusion

The bibliography remains fully live-verifiable after the 16-entry expansion:
108 of 108 entries resolve to an existing record whose title and first author
match the entry, no record is retracted, and no identifier or title is
duplicated. No bib edit was made in this pass.
