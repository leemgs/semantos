#!/usr/bin/env python3
"""Pairwise scoring of the two returned non-author blind-kit responses (R1 vs R2).

The frozen 86-item non-author blind kit (A_unseen38 38 items, B_taskB27 27
items, C_extra21 21 items; shuffle seed 20261223) was returned completed by
two self-identified non-author volunteers:

* Rater 1 (R1): returned 2026-12-28 19:46 KST, stored byte-identically as
  ``A_unseen38_returned.csv``, ``B_taskB27_returned.csv`` and
  ``C_extra21_returned.csv`` under ``paper/annotation-nonauthor-kit/``.
* Rater 2 (R2): returned 2026-12-29, stored byte-identically as
  ``*_returned_r2.csv`` in the same folder (renamed only; the received bytes
  are unedited).

``score_nonauthor_kit_returns.py`` scores one respondent against the prior
labels and the frozen gate.  This wrapper scores the two respondents against
each other: per sheet and per response column it reports pairwise agreement
with a Wilson 95% CI, Cohen's kappa with an item-bootstrap 95% CI (20,000
resamples, seed 20261228), the exact two-sided McNemar p, and the discordant
item ids.  Items marked ``Unclear`` by either respondent are excluded from
the primary binary analysis (the Unclear share is reported) and a sensitivity
analysis treats every Unclear as Y and as N.  Fleiss' kappa over the two
raters is reported descriptively (with two raters Cohen's kappa is the
primary statistic).  For completeness the R2 return is also scored against
the prior labels and the frozen gate with the single-respondent scorer
(``score_nonauthor_kit_returns.py`` logic, R2 files).

No observation is created, imputed or simulated: the response cells and
notes are the raw record, and disagreement is reported as recorded.

    python3 score_nonauthor_kit_multi.py
    python3 score_nonauthor_kit_multi.py --kit ... --out ... --tex ... --md ...
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
from collections import Counter
from pathlib import Path

import claim_review_agreement as cra
import score_nonauthor_kit_returns as snk

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PAPER = ROOT / "paper"
KIT_DIR = PAPER / "annotation-nonauthor-kit"

RATER1_FILES = dict(snk.SHEET_FILES)  # *_returned.csv (R1, 2026-12-28)
RATER2_FILES = {
    "A_unseen38": "A_unseen38_returned_r2.csv",
    "B_taskB27": "B_taskB27_returned_r2.csv",
    "C_extra21": "C_extra21_returned_r2.csv",
}
DEFAULTS = {
    "kit": KIT_DIR,
    "prior": KIT_DIR / "nonauthor_kit_prior_labels.json",
    "out": HERE / "results/nonauthor-kit-multi/summary.json",
    "tex": PAPER / "nonauthor-kit-multi.tex",
    "md": KIT_DIR / "RESULTS_MULTI.md",
}
BOOT_REPS = snk.BOOT_REPS
BOOT_SEED = snk.BOOT_SEED


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path) -> list[dict]:
    return snk._read_csv(path)


def _bucket_cell(v) -> str:
    return snk._bucket(v)


def _kappa_ci(reference: list[int | None], respondent: list[int | None]) -> list[float] | None:
    return snk.bootstrap_kappa_ci(reference, respondent)


def _filled(labels: list[str], value: int) -> list[int | None]:
    """Binary labels with every Unclear cell set to ``value`` (Y=1, N=0)."""
    out = []
    for s in labels:
        if s == "Unclear":
            out.append(value)
        elif s in ("Y", "N"):
            out.append(1 if s == "Y" else 0)
        else:
            out.append(None)
    return out


def _raw_binary(labels: list[str]) -> list[int | None]:
    return [1 if s == "Y" else 0 if s == "N" else None for s in labels]


def _pairwise_binary(l1: list[str], l2: list[str], ids: list[str], categories: tuple[int, int]) -> dict:
    """Pairwise binary agreement between two raters' bucket labels (Y/N/Unclear)."""
    b1, b2 = _raw_binary(l1), _raw_binary(l2)
    primary = snk.confusion(b1, b2)
    primary["kappa_bootstrap95"] = _kappa_ci(b1, b2)
    # Discordant ids: different raw bucket label (including Unclear vs definite).
    disc = [i for i, a, b in zip(ids, l1, l2) if a != b]
    disc_detail = [{"item_id": i, "rater1": a, "rater2": b}
                   for i, a, b in zip(ids, l1, l2) if a != b]
    raw_agree = sum(1 for a, b in zip(l1, l2) if a == b)
    fleiss = None
    pairs = [[1 if s == "Y" else 0 for s in (x, y)] for x, y in zip(l1, l2)
             if x in ("Y", "N") and y in ("Y", "N")]
    if pairs:
        fleiss = round(cra.fleiss_kappa(pairs), 4)
    # Fleiss on the raw three-category labels (Unclear as a third label) over all items.
    raw_pairs = [[x, y] for x, y in zip(l1, l2)]
    fleiss_raw3 = round(cra.fleiss_kappa(raw_pairs), 4) if raw_pairs else None
    sens = {}
    for name, val in (("unclear_as_yes", 1), ("unclear_as_no", 0)):
        f1, f2 = _filled(l1, val), _filled(l2, val)
        sb = snk.confusion(f1, f2)
        sb["kappa_bootstrap95"] = _kappa_ci(f1, f2)
        sens[name] = sb
    return {
        "n_items": len(ids),
        "rater1_counts": dict(sorted(Counter(l1).items())),
        "rater2_counts": dict(sorted(Counter(l2).items())),
        "raw_agreement": {"agree": raw_agree, "n": len(ids),
                          "rate": round(raw_agree / len(ids), 4) if ids else None},
        "primary_excl_unclear": primary,
        "unclear_items_rater1": [i for i, s in zip(ids, l1) if s == "Unclear"],
        "unclear_items_rater2": [i for i, s in zip(ids, l2) if s == "Unclear"],
        "sensitivity": sens,
        "fleiss_kappa_two_raters_excl_unclear": fleiss,
        "fleiss_kappa_two_raters_raw_three_category": fleiss_raw3,
        "discordant_item_ids": disc,
        "discordant_items": disc_detail,
    }


def _kappa_multiclass(a: list[str], b: list[str]) -> tuple[float, float]:
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    labs = set(ca) | set(cb)
    pe = sum(ca[k] * cb[k] for k in labs) / (n * n)
    kappa = (po - pe) / (1 - pe) if pe < 1 else (1.0 if po == 1 else 0.0)
    return po, kappa


def _bootstrap_multiclass_ci(a: list[str], b: list[str],
                             reps: int = BOOT_REPS, seed: int = BOOT_SEED) -> list[float] | None:
    if not a:
        return None
    rng = random.Random(seed)
    n = len(a)
    vals: list[float] = []
    for _ in range(reps):
        idx = [rng.randrange(n) for _ in range(n)]
        _, k = _kappa_multiclass([a[i] for i in idx], [b[i] for i in idx])
        vals.append(k)
    vals.sort()
    return [round(vals[int(0.025 * len(vals))], 3), round(vals[int(0.975 * len(vals)) - 1], 3)]


def _pairwise_multiclass(l1: list[str], l2: list[str], ids: list[str], classes: list[str]) -> dict:
    po, kappa = _kappa_multiclass(l1, l2)
    agree = sum(x == y for x, y in zip(l1, l2))
    lo, hi = snk.wilson_interval(agree, len(ids))
    counts = {a: {b: sum(1 for x, y in zip(l1, l2) if x == a and y == b)
                  for b in classes} for a in classes}
    disc = [i for i, a, b in zip(ids, l1, l2) if a != b]
    pairs = [[x, y] for x, y in zip(l1, l2)]
    return {
        "n_items": len(ids), "n": len(ids),
        "rater1_counts": dict(sorted(Counter(l1).items())),
        "rater2_counts": dict(sorted(Counter(l2).items())),
        "classes": classes,
        "agree": agree,
        "agreement": round(po, 4),
        "wilson95": [round(100 * lo, 1), round(100 * hi, 1)],
        "kappa_multiclass_unweighted": round(kappa, 4),
        "kappa_bootstrap95": _bootstrap_multiclass_ci(l1, l2),
        "confusion_rater1_rows_rater2_cols": counts,
        "fleiss_kappa_two_raters": round(cra.fleiss_kappa(pairs), 4) if pairs else None,
        "discordant_item_ids": disc,
        "discordant_items": [{"item_id": i, "rater1": a, "rater2": b}
                             for i, a, b in zip(ids, l1, l2) if a != b],
    }


def _independence_checks(rows1: dict, rows2: dict) -> dict:
    """Objective, read-only observations about the two returns (no inference)."""
    import re
    out: dict = {}
    for sheet in RATER1_FILES:
        a = rows1[sheet]
        b = rows2[sheet]
        same_notes = sum(1 for x, y in zip(a, b)
                         if (x.get("notes") or "").strip() == (y.get("notes") or "").strip())
        jac = []
        for x, y in zip(a, b):
            t1 = set(re.findall(r"[a-z0-9_.]+", (x.get("notes") or "").lower()))
            t2 = set(re.findall(r"[a-z0-9_.]+", (y.get("notes") or "").lower()))
            jac.append(len(t1 & t2) / len(t1 | t2) if (t1 | t2) else 0.0)
        filled = lambda r: sum(1 for z in r if (z.get("notes") or "").strip())
        out[sheet] = {
            "rows": len(a),
            "notes_filled_rater1": filled(a),
            "notes_filled_rater2": filled(b),
            "notes_exact_match_count": same_notes,
            "per_item_note_token_jaccard_mean": round(sum(jac) / len(jac), 4) if jac else None,
            "per_item_note_token_jaccard_median": round(sorted(jac)[len(jac) // 2], 4) if jac else None,
            "per_item_note_token_jaccard_max": round(max(jac), 4) if jac else None,
        }
    # Task A optional error_type column: filled / blank counts per rater.
    a1, a2 = rows1["A_unseen38"], rows2["A_unseen38"]
    out["A_error_type_column"] = {
        "rater1_filled": sum(1 for r in a1 if (r.get("error_type") or "").strip()),
        "rater2_filled": sum(1 for r in a2 if (r.get("error_type") or "").strip()),
        "note": "error_type is an optional column; blank on Y rows does not change the label.",
    }
    return out


def score(kit: Path = DEFAULTS["kit"], prior_path: Path = DEFAULTS["prior"]) -> dict:
    kit = Path(kit)
    prior_path = Path(prior_path)
    r1 = {s: _read(kit / RATER1_FILES[s]) for s in RATER1_FILES}
    r2 = {s: _read(kit / RATER2_FILES[s]) for s in RATER2_FILES}

    # Validate both returns with the same schema validator the single-rater
    # scorer uses (R2 is passed through score_nonauthor_kit_returns.score).
    r1_summary = snk.score(kit, prior_path)
    r2_summary = snk.score(kit, prior_path, sheet_files=RATER2_FILES)

    out: dict = {
        "generated_by": "code/evaluation/score_nonauthor_kit_multi.py",
        "respondents": 2,
        "sources": {
            "rater1": {s: {"file": RATER1_FILES[s], "sha256": _sha256(kit / RATER1_FILES[s]),
                           "rows": len(r1[s])} for s in RATER1_FILES},
            "rater2": {s: {"file": RATER2_FILES[s], "sha256": _sha256(kit / RATER2_FILES[s]),
                           "rows": len(r2[s])} for s in RATER2_FILES},
            "prior_labels": {"file": prior_path.name, "sha256": _sha256(prior_path)},
            "note": ("Returned sheets are stored byte-identically to the received files (renamed only). "
                     "prior labels are a label-only join; the private key stays with the authors."),
        },
        "validation": {
            "rater1": r1_summary["validation"],
            "rater2": r2_summary["validation"],
            "rater2_all_errors": r2_summary["validation"]["all_errors"],
        },
    }

    # ---------------------------- A: has_factual_error -------------------- #
    a_ids = [r["item_id"] for r in r1["A_unseen38"]]
    a1 = [_bucket_cell(r.get("has_factual_error")) for r in r1["A_unseen38"]]
    a2 = [_bucket_cell(r.get("has_factual_error")) for r in r2["A_unseen38"]]
    out["A_unseen38_has_factual_error"] = _pairwise_binary(a1, a2, a_ids, (1, 0))

    # ---------------------------- B: contains_misstatement ---------------- #
    b_ids = [r["item_id"] for r in r1["B_taskB27"]]
    b1 = [_bucket_cell(r.get("contains_misstatement")) for r in r1["B_taskB27"]]
    b2 = [_bucket_cell(r.get("contains_misstatement")) for r in r2["B_taskB27"]]
    out["B_taskB27_contains_misstatement"] = _pairwise_binary(b1, b2, b_ids, (1, 0))

    # ---------------------------- B: misreports_training_table ----------- #
    t1 = [_bucket_cell(r.get("misreports_training_table")) for r in r1["B_taskB27"]]
    t2 = [_bucket_cell(r.get("misreports_training_table")) for r in r2["B_taskB27"]]
    out["B_taskB27_misreports_training_table"] = _pairwise_binary(t1, t2, b_ids, (1, 0))

    # ---------------------------- C: verdict (3-class) -------------------- #
    c_ids = [r["item_id"] for r in r1["C_extra21"]]
    c1 = [(r.get("verdict") or "").strip().lower() for r in r1["C_extra21"]]
    c2 = [(r.get("verdict") or "").strip().lower() for r in r2["C_extra21"]]
    classes = ["supported", "overstated", "wrong"]
    out["C_extra21_verdict"] = _pairwise_multiclass(c1, c2, c_ids, classes)
    # Binary overstated (supported vs overstated; no wrong labels present).
    cb1 = [1 if v == "overstated" else 0 for v in c1]
    cb2 = [1 if v == "overstated" else 0 for v in c2]
    cbin = snk.confusion(cb1, cb2)
    cbin["kappa_bootstrap95"] = _kappa_ci(cb1, cb2)
    out["C_extra21_overstated_binary"] = cbin

    # ---------------------------- pooled (descriptive) -------------------- #
    agree_n = differ_n = 0
    for l1, l2 in ((a1, a2), (b1, b2), (t1, t2), (c1, c2)):
        for x, y in zip(l1, l2):
            if x in ("Unclear", "") or y in ("Unclear", ""):
                continue
            if x == y:
                agree_n += 1
            else:
                differ_n += 1
    out["pooled_label_cells_excl_unclear"] = {
        "agree": agree_n, "n": agree_n + differ_n,
        "rate": round(agree_n / (agree_n + differ_n), 4) if (agree_n + differ_n) else None,
        "note": "descriptive only; constructs differ across sheets and columns.",
    }

    # ---------------------------- each rater vs prior / gate -------------- #
    out["rater1_vs_prior_and_gate"] = _rater_vs_prior_summary(r1_summary)
    out["rater2_vs_prior_and_gate"] = _rater_vs_prior_summary(r2_summary)

    out["independence_checks"] = _independence_checks(r1, r2)
    return out


def _rater_vs_prior_summary(s: dict) -> dict:
    """Compact copy of the single-respondent scorer's agreement blocks."""
    a, b, c = s["A_unseen38"], s["B_taskB27"], s["C_extra21"]
    pick = lambda blk: {k: blk[k] for k in ("n", "agree", "agreement", "wilson95", "kappa",
                                              "kappa_bootstrap95", "tp", "fp", "fn", "tn",
                                              "mcnemar_exact_p") if k in blk}
    a_gate = pick(a["vs_gate_flagged"])
    a_gate["gate_sensitivity"] = a["vs_gate_flagged"].get("gate_sensitivity")
    a_gate["gate_specificity"] = a["vs_gate_flagged"].get("gate_specificity")
    a_gate["gate_precision"] = a["vs_gate_flagged"].get("gate_precision")
    return {
        "A_unseen38": {
            "label_counts": a["label_counts"],
            "positive_rate_excl_unclear": a["positive_rate_excl_unclear"],
            "vs_prior_author_reading": pick(a["vs_prior_author_reading"]),
            "vs_gate_flagged": a_gate,
        },
        "B_taskB27": {
            "label_counts": b["label_counts"],
            "primary_excl_unclear": b["primary_excl_unclear"],
            "vs_first_blind_rater": pick(b["vs_first_blind_rater"]),
            "vs_second_author_reading": pick(b["vs_second_author_reading"]),
            "vs_union_of_prior_readings": pick(b["vs_union_of_prior_readings"]),
            "vs_gate_flagged": pick(b["vs_gate_flagged"]),
            "misreports_training_table_counts": b["misreports_training_table_counts"],
            "misreports_training_table_vs_first_blind_rater": pick(
                b["misreports_training_table_vs_first_blind_rater"]),
        },
        "C_extra21": {
            "verdict_counts": c["verdict_counts"],
            "overstated_rate": c["overstated_rate"],
            "vs_programmatic_verdict_3class": c["vs_programmatic_verdict_3class"],
            "vs_programmatic_overstated_binary": pick(c["vs_programmatic_overstated_binary"]),
        },
    }


# --------------------------------------------------------------------------- #
# Writers
# --------------------------------------------------------------------------- #
def _pct(x: float, digits: int = 1) -> str:
    return f"{100 * x:.{digits}f}\\%"


def _agree_cell(blk: dict) -> str:
    lo, hi = blk["wilson95"]
    return f"{blk['agree']}/{blk['n']} ({_pct(blk['agreement'])}; {lo:.1f}--{hi:.1f})"


def _kappa_cell(blk: dict, key: str = "kappa") -> str:
    lo, hi = blk["kappa_bootstrap95"]
    return f"{blk[key]:.3f} [{lo:.2f}, {hi:.2f}]"


def render_tex(s: dict) -> str:
    a = s["A_unseen38_has_factual_error"]
    b = s["B_taskB27_contains_misstatement"]
    t = s["B_taskB27_misreports_training_table"]
    c = s["C_extra21_verdict"]
    ap, bp, tp = (x["primary_excl_unclear"] for x in (a, b, t))
    cp = c  # three-class block (n, agree, agreement, wilson95, kappa_multiclass_unweighted, ...)
    cb = s["C_extra21_overstated_binary"]
    disc = lambda blk: ", ".join(blk["discordant_item_ids"]) or "--"
    lines = [
        r"\begin{tabular}{@{}llllll@{}}",
        r"\toprule",
        r"Sheet & Column & $n$ & Agree (rate; Wilson 95\%) & $\kappa$ [95\% CI] & Discordant items \\",
        r"\midrule",
        rf"A unseen 38 & \texttt{{has\_factual\_error}} & {ap['n']} & {_agree_cell(ap)} & "
        rf"{_kappa_cell(ap)} & {disc(a)} \\",
        r"\addlinespace",
        rf"B Task B 27 & \texttt{{contains\_misstatement}} & {bp['n']} & {_agree_cell(bp)} & "
        rf"{_kappa_cell(bp)} & {disc(b)} \\",
        rf" & \texttt{{misreports\_training\_table}} & {tp['n']} & {_agree_cell(tp)} & "
        rf"{_kappa_cell(tp)} & {disc(t)} \\",
        r"\addlinespace",
        rf"C extra 21 & \texttt{{verdict}} (3-class) & {cp['n']} & {_agree_cell(cp)} & "
        rf"{cp['kappa_multiclass_unweighted']:.3f} [{cp['kappa_bootstrap95'][0]:.2f}, "
        rf"{cp['kappa_bootstrap95'][1]:.2f}] & {disc(c)} \\",
        rf" & overstated (binary) & {cb['n']} & {_agree_cell(cb)} & {_kappa_cell(cb)} & {disc(c)} \\",
        r"\bottomrule",
        r"\end{tabular}",
    ]
    return "\n".join(lines) + "\n"


def render_md(s: dict) -> str:
    a = s["A_unseen38_has_factual_error"]
    b = s["B_taskB27_contains_misstatement"]
    t = s["B_taskB27_misreports_training_table"]
    c = s["C_extra21_verdict"]
    cb = s["C_extra21_overstated_binary"]
    lines = [
        "# GroundKern 86-item non-author blind kit — two returned responses (R1 vs R2)",
        "",
        "- Scorer: `code/evaluation/score_nonauthor_kit_multi.py` -> "
        "`code/evaluation/results/nonauthor-kit-multi/summary.json`, `paper/nonauthor-kit-multi.tex`, this file",
        "- Rater 1 (R1): `A_unseen38_returned.csv`, `B_taskB27_returned.csv`, `C_extra21_returned.csv` "
        "(returned 2026-12-28 19:46 KST; byte-identical to the received files)",
        "- Rater 2 (R2): `A_unseen38_returned_r2.csv`, `B_taskB27_returned_r2.csv`, `C_extra21_returned_r2.csv` "
        "(returned 2026-12-29; byte-identical to the received files)",
        "- Both respondents are self-identified non-author volunteers; neither identity nor professional "
        "qualifications are recorded or verified, and their working process is unobserved. They form a supplementary two-rater check only.",
        "- With two respondents Cohen's kappa is the primary statistic; Fleiss' kappa over two raters is "
        "reported descriptively. Unclear is excluded from the primary analysis and handled by the "
        "Y/N sensitivity analysis.",
        "",
    ]
    for name, blk, desc in (
            ("Task A — unseen 38, has_factual_error", a, "binary (Y/N)"),
            ("Task B — SQLite Task B 27, contains_misstatement", b, "binary (Y/N)"),
            ("Task B — SQLite Task B 27, misreports_training_table", t, "binary (Y/N)")):
        p = blk["primary_excl_unclear"]
        lines += [
            f"## {name}",
            "",
            f"- R1 labels: {blk['rater1_counts']}; R2 labels: {blk['rater2_counts']}",
            f"- Raw (three-category incl. Unclear) agreement: {blk['raw_agreement']['agree']}/"
            f"{blk['raw_agreement']['n']} = {100 * blk['raw_agreement']['rate']:.1f}%",
            f"- Primary (Unclear excluded; {desc}): {p['agree']}/{p['n']} = {100 * p['agreement']:.1f}% "
            f"(Wilson {p['wilson95'][0]:.1f}--{p['wilson95'][1]:.1f}); Cohen's kappa {p['kappa']:.4f} "
            f"(bootstrap {p['kappa_bootstrap95']}); tp/fp/fn/tn {p['tp']}/{p['fp']}/{p['fn']}/{p['tn']}; "
            f"exact McNemar p={p['mcnemar_exact_p']}",
            f"- Unclear: R1 {blk['unclear_items_rater1']}; R2 {blk['unclear_items_rater2']}",
            f"- Sensitivity Unclear as Y: {blk['sensitivity']['unclear_as_yes']['agree']}/"
            f"{blk['sensitivity']['unclear_as_yes']['n']}, kappa {blk['sensitivity']['unclear_as_yes']['kappa']}, "
            f"p={blk['sensitivity']['unclear_as_yes']['mcnemar_exact_p']}",
            f"- Sensitivity Unclear as N: {blk['sensitivity']['unclear_as_no']['agree']}/"
            f"{blk['sensitivity']['unclear_as_no']['n']}, kappa {blk['sensitivity']['unclear_as_no']['kappa']}, "
            f"p={blk['sensitivity']['unclear_as_no']['mcnemar_exact_p']}",
            f"- Fleiss' kappa (two raters, descriptive): {blk['fleiss_kappa_two_raters_excl_unclear']} "
            f"(excl. Unclear), {blk['fleiss_kappa_two_raters_raw_three_category']} (raw 3-category)",
            f"- Discordant items: {blk['discordant_item_ids']}",
            "",
        ]
    lines += [
        "## Task C — extra 21, verdict (3-class: supported / overstated / wrong)",
        "",
        f"- R1 verdicts: {c['rater1_counts']}; R2 verdicts: {c['rater2_counts']}",
        f"- Agreement: {c['agree']}/{c['n']} = {100 * c['agreement']:.1f}% "
        f"(Wilson {c['wilson95'][0]:.1f}--{c['wilson95'][1]:.1f}); kappa (3-class, unweighted) "
        f"{c['kappa_multiclass_unweighted']:.4f} (bootstrap {c['kappa_bootstrap95']}); "
        f"Fleiss' kappa (two raters, descriptive) {c['fleiss_kappa_two_raters']}",
        f"- Confusion (R1 rows / R2 cols): {c['confusion_rater1_rows_rater2_cols']}",
        f"- Discordant items: {c['discordant_item_ids']}",
        f"- Binary overstated: {cb['agree']}/{cb['n']}, kappa {cb['kappa']:.4f} "
        f"(bootstrap {cb['kappa_bootstrap95']}), tp/fp/fn/tn {cb['tp']}/{cb['fp']}/{cb['fn']}/{cb['tn']}, "
        f"McNemar p={cb['mcnemar_exact_p']}",
        "",
        "## Pooled label cells (descriptive)",
        "",
        f"- Excluding Unclear: {s['pooled_label_cells_excl_unclear']['agree']}/"
        f"{s['pooled_label_cells_excl_unclear']['n']} = "
        f"{100 * s['pooled_label_cells_excl_unclear']['rate']:.1f}%",
        "",
    ]
    # Each rater vs prior / gate.
    lines += ["## Each respondent against the prior readings and the frozen gate", ""]
    for who in ("rater1_vs_prior_and_gate", "rater2_vs_prior_and_gate"):
        r = s[who]
        lines.append(f"### {who}")
        lines.append("")
        pa = r["A_unseen38"]
        lines.append(f"- A unseen 38: labels {pa['label_counts']}; vs prior author reading "
                     f"{pa['vs_prior_author_reading']['agree']}/{pa['vs_prior_author_reading']['n']}, "
                     f"kappa {pa['vs_prior_author_reading']['kappa']}; vs gate "
                     f"{pa['vs_gate_flagged']['agree']}/{pa['vs_gate_flagged']['n']}, "
                     f"kappa {pa['vs_gate_flagged']['kappa']}")
        pb = r["B_taskB27"]
        lines.append(f"- B contains_misstatement: labels {pb['label_counts']}; vs first annotator "
                     f"{pb['vs_first_blind_rater']['agree']}/{pb['vs_first_blind_rater']['n']}, "
                     f"kappa {pb['vs_first_blind_rater']['kappa']}; vs gate "
                     f"{pb['vs_gate_flagged']['agree']}/{pb['vs_gate_flagged']['n']}, "
                     f"kappa {pb['vs_gate_flagged']['kappa']}; misreports vs first "
                     f"{pb['misreports_training_table_vs_first_blind_rater']['agree']}/"
                     f"{pb['misreports_training_table_vs_first_blind_rater']['n']}, kappa "
                     f"{pb['misreports_training_table_vs_first_blind_rater']['kappa']}")
        pc = r["C_extra21"]
        lines.append(f"- C verdicts: {pc['verdict_counts']}; vs programmatic 3-class "
                     f"{pc['vs_programmatic_verdict_3class']['agree']}/"
                     f"{pc['vs_programmatic_verdict_3class']['n']}, agreement "
                     f"{pc['vs_programmatic_verdict_3class']['agreement']}; overstated binary kappa "
                     f"{pc['vs_programmatic_overstated_binary']['kappa']}")
        lines.append("")
    ic = s["independence_checks"]
    lines += ["## Independence checks (read-only observations)", ""]
    for sheet in ("A_unseen38", "B_taskB27", "C_extra21"):
        x = ic[sheet]
        lines.append(f"- {sheet}: notes filled R1 {x['notes_filled_rater1']}, R2 {x['notes_filled_rater2']}; "
                     f"identical notes {x['notes_exact_match_count']}; note token Jaccard mean "
                     f"{x['per_item_note_token_jaccard_mean']}, median {x['per_item_note_token_jaccard_median']}, "
                     f"max {x['per_item_note_token_jaccard_max']}")
    lines.append(f"- A error_type column: {ic['A_error_type_column']}")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kit", type=Path, default=DEFAULTS["kit"])
    ap.add_argument("--prior", type=Path, default=DEFAULTS["prior"])
    ap.add_argument("--out", type=Path, default=DEFAULTS["out"])
    ap.add_argument("--tex", type=Path, default=DEFAULTS["tex"])
    ap.add_argument("--md", type=Path, default=DEFAULTS["md"])
    a = ap.parse_args(argv)
    summary = score(a.kit, a.prior)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    a.tex.write_text(render_tex(summary), encoding="utf-8")
    a.md.write_text(render_md(summary), encoding="utf-8")
    print(f"wrote {a.out}, {a.tex}, {a.md}")
    errs = summary["validation"]["rater1"]["all_errors"] + summary["validation"]["rater2"]["all_errors"]
    if errs:
        print("validation errors present")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
