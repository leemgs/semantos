#!/usr/bin/env python3
"""Score the returned 86-item non-author blind kit (first response, R1; two respondents in total).

The frozen three-sheet non-author kit (A_unseen38 38 items, B_taskB27 27
items, C_extra21 21 items; shuffle seed 20261223) was prepared with empty
response columns.  On 2026-12-28 19:46 KST one self-identified non-author
volunteer returned the three completed sheets (R1; 100% of items answered); a
second self-identified non-author volunteer (R2) returned them on 2026-12-29
(see ``score_nonauthor_kit_multi.py``).  The
returned sheets are committed byte-identically under
``paper/annotation-nonauthor-kit/`` as ``A_unseen38_returned.csv``,
``B_taskB27_returned.csv`` and ``C_extra21_returned.csv``; the respondent's
notes and labels are the raw record and are not edited.

``nonauthor_kit_prior_labels.json`` in the same folder is a label-only join
derived from the authors' private key: it holds the blinded ``item_id``, the
frozen gate flag and the prior labels (author blind reading on A; first
blind annotator, second author reading and their union on B; programmatic
verdict on C) and prior error types.  Model names, seeds, source ids and the
key's free-text notes are omitted from the join; it contains no annotator
name, e-mail address or path.

This script (i) validates the returned sheets with
``human_eval_protocol.validate_return_sheet``; (ii) reports, per sheet, the
response counts and positive rate with a Wilson 95% CI; (iii) reports
agreement with each prior reading and with the frozen gate: confusion
matrix, exact percent agreement with Wilson 95% CI, Cohen's kappa with an
item-bootstrap 95% CI (20,000 resamples, seed 20261228) and the exact
two-sided McNemar p; (iv) handles the single ``Unclear`` response on B
honestly: the primary analysis excludes Unclear from the Y/N rate (and
reports its share) and a sensitivity analysis treats Unclear as Y and as N;
(v) reports the Task A ``error_type`` distribution and its exact agreement
with the prior author error type on jointly positive items; and (vi) writes
``code/evaluation/results/nonauthor-kit-returns/summary.json``,
``paper/nonauthor-kit.tex`` (the results table quoted in Appendix V) and
``paper/annotation-nonauthor-kit/RESULTS.md``.  No observation is created,
imputed or simulated.

    python3 score_nonauthor_kit_returns.py
    python3 score_nonauthor_kit_returns.py --returned-dir ... --prior ... --out ...
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PAPER = ROOT / "paper"
KIT_DIR = PAPER / "annotation-nonauthor-kit"
DEFAULTS = {
    "returned_dir": KIT_DIR,
    "prior": KIT_DIR / "nonauthor_kit_prior_labels.json",
    "out": HERE / "results/nonauthor-kit-returns/summary.json",
    "tex": PAPER / "nonauthor-kit.tex",
    "md": KIT_DIR / "RESULTS.md",
}

SHEET_FILES = {
    "A_unseen38": "A_unseen38_returned.csv",
    "B_taskB27": "B_taskB27_returned.csv",
    "C_extra21": "C_extra21_returned.csv",
}

Z_95 = 1.959963984540054
BOOT_REPS = 20000
BOOT_SEED = 20261228


# --------------------------------------------------------------------------- #
# Small statistics helpers (no external dependency)
# --------------------------------------------------------------------------- #
def wilson_interval(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 1.0)
    phat = k / n
    den = 1.0 + z * z / n
    centre = (phat + z * z / (2 * n)) / den
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def _binary(v) -> int | None:
    s = ("" if v is None else str(v)).strip().lower()
    if s in ("y", "yes", "true", "1"):
        return 1
    if s in ("n", "no", "false", "0"):
        return 0
    return None


def _bucket(v) -> str:
    s = ("" if v is None else str(v)).strip().lower()
    if s in ("y", "yes"):
        return "Y"
    if s in ("n", "no"):
        return "N"
    if s in ("unclear", "?"):
        return "Unclear"
    return "missing"


def confusion(reference: list[int | None], respondent: list[int | None]) -> dict:
    """2x2 table of a binary reference against the new respondent label.

    Pairs where either side is None (blank or Unclear) are excluded from the
    primary binary analysis (the Unclear share is reported separately).
    ``tp`` = both positive; ``fp`` = respondent positive, reference negative;
    ``fn`` = reference positive, respondent negative; ``tn`` = both negative.
    """
    tp = fp = fn = tn = 0
    for r, n in zip(reference, respondent):
        if r is None or n is None:
            continue
        if r == 1 and n == 1:
            tp += 1
        elif r == 0 and n == 1:
            fp += 1
        elif r == 1 and n == 0:
            fn += 1
        else:
            tn += 1
    n = tp + fp + fn + tn
    if n == 0:
        return {"n": 0, "tp": 0, "fp": 0, "fn": 0, "tn": 0, "agree": 0,
                "agreement": None, "wilson95": None, "kappa": None,
                "discordant_new_yes_ref_no": 0, "discordant_new_no_ref_yes": 0,
                "mcnemar_exact_p": None}
    po = (tp + tn) / n
    pe = ((tp + fn) * (tp + fp) + (fp + tn) * (fn + tn)) / (n * n)
    kappa = (po - pe) / (1 - pe) if pe < 1 else (1.0 if po == 1 else 0.0)
    lo, hi = wilson_interval(tp + tn, n)
    return {
        "n": n, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "agree": tp + tn,
        "agreement": round(po, 4),
        "wilson95": [round(100 * lo, 1), round(100 * hi, 1)],
        "kappa": round(kappa, 4),
        "discordant_new_yes_ref_no": fp,
        "discordant_new_no_ref_yes": fn,
        "mcnemar_exact_p": round(mcnemar_exact_p(fp, fn), 4),
    }


def mcnemar_exact_p(b: int, c: int) -> float:
    """Exact two-sided McNemar p from the two discordant counts."""
    m = b + c
    if m == 0:
        return 1.0
    k = min(b, c)
    tail = 2.0 * sum(math.comb(m, i) for i in range(0, k + 1)) / (2 ** m)
    return min(1.0, tail)


def bootstrap_kappa_ci(reference: list[int | None], respondent: list[int | None],
                       reps: int = BOOT_REPS, seed: int = BOOT_SEED) -> list[float] | None:
    """Percentile 95% CI of Cohen's kappa by resampling items with replacement."""
    pairs = [(r, n) for r, n in zip(reference, respondent) if r is not None and n is not None]
    if not pairs:
        return None
    rng = random.Random(seed)
    m = len(pairs)
    vals: list[float] = []
    for _ in range(reps):
        tp = fp = fn = tn = 0
        for _ in range(m):
            r, n = pairs[rng.randrange(m)]
            if r == 1 and n == 1:
                tp += 1
            elif r == 0 and n == 1:
                fp += 1
            elif r == 1 and n == 0:
                fn += 1
            else:
                tn += 1
        po = (tp + tn) / m
        pe = ((tp + fn) * (tp + fp) + (fp + tn) * (fn + tn)) / (m * m)
        if pe < 1:
            vals.append((po - pe) / (1 - pe))
    if not vals:
        return None
    vals.sort()
    lo = vals[int(0.025 * len(vals))]
    hi = vals[int(0.975 * len(vals)) - 1]
    return [round(lo, 3), round(hi, 3)]


def _with_boot_kappa(block: dict, reference: list[int | None], respondent: list[int | None]) -> dict:
    block["kappa_bootstrap95"] = bootstrap_kappa_ci(reference, respondent)
    return block


def _rate(k: int, n: int) -> dict:
    lo, hi = wilson_interval(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None,
            "wilson95": [round(100 * lo, 1), round(100 * hi, 1)]}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


# --------------------------------------------------------------------------- #
# Scoring
# --------------------------------------------------------------------------- #
def score(returned_dir: Path = DEFAULTS["returned_dir"], prior_path: Path = DEFAULTS["prior"],
          sheet_files: dict | None = None) -> dict:
    """Score one returned response.

    ``sheet_files`` defaults to the Rater 1 files (``*_returned.csv``); pass
    ``score_nonauthor_kit_multi.RATER2_FILES`` to score the Rater 2 return.
    """
    files = dict(sheet_files) if sheet_files is not None else SHEET_FILES
    sys.path.insert(0, str(HERE))
    import human_eval_protocol as hep  # noqa: E402

    prior = json.loads(Path(prior_path).read_text(encoding="utf-8"))
    returned_dir = Path(returned_dir)
    rows = {sheet: _read_csv(returned_dir / name) for sheet, name in files.items()}

    # Validation (schema, allowed values, blanks) + response completeness.
    validation: dict = {"errors": {}, "completion": {}}
    for sheet, data in rows.items():
        errors, summary = hep.validate_return_sheet(sheet, data)
        validation["errors"][sheet] = errors
        filled = {c: summary["filled"][c] for c in summary["filled"]}
        validation["completion"][sheet] = {
            "rows": summary["n_rows"],
            "filled": filled,
            "blank": summary["blank"],
            "notes_filled": summary["notes_filled"],
        }
    validation["all_errors"] = sum(len(v) for v in validation["errors"].values())
    validation["ids_sequential"] = {
        sheet: [r.get("item_id") for r in data]
        == [hep.SHEET_SPECS[sheet]["id_format"].format(i=i) for i in range(1, hep.SHEET_SPECS[sheet]["n"] + 1)]
        for sheet, data in rows.items()
    }
    validation["unclear_items"] = {
        "A_unseen38": [r["item_id"] for r in rows["A_unseen38"] if _bucket(r.get("has_factual_error")) == "Unclear"],
        "B_taskB27": [r["item_id"] for r in rows["B_taskB27"] if _bucket(r.get("contains_misstatement")) == "Unclear"],
        "C_extra21": [],
    }

    out: dict = {
        "generated_by": "code/evaluation/score_nonauthor_kit_returns.py",
        "respondents": 1,
        "sources": {
            "returned": {sheet: {"file": files[sheet], "sha256": _sha256(returned_dir / files[sheet]),
                                 "rows": len(rows[sheet])} for sheet in files},
            "prior_labels": {"file": str(Path(prior_path).name), "sha256": _sha256(Path(prior_path))},
            "note": ("Returned sheets are stored byte-identically to the received files (renamed only). "
                     "prior labels are a label-only join; the private key stays with the authors."),
        },
        "validation": validation,
    }

    # ---------------------------- A unseen 38 ----------------------------- #
    a_rows = rows["A_unseen38"]
    a_key = {k["item_id"]: k for k in prior["A_unseen38"]}
    a_buckets = Counter(_bucket(r.get("has_factual_error")) for r in a_rows)
    a_new = [_binary(r.get("has_factual_error")) for r in a_rows]
    a_prior = [_binary(a_key[r["item_id"]].get("prior_author_reading_label")) for r in a_rows]
    a_gate = [1 if a_key[r["item_id"]].get("gate_flagged") else 0 for r in a_rows]
    a_yes = sum(1 for v in a_new if v == 1)
    a_no = sum(1 for v in a_new if v == 0)
    a_err = Counter((r.get("error_type") or "").strip() or "missing" for r in a_rows if _binary(r.get("has_factual_error")) == 1)
    a_prior_err = Counter(
        (a_key[r["item_id"]].get("prior_author_reading_error_type") or "").strip() or "missing"
        for r in a_rows if _binary(a_key[r["item_id"]].get("prior_author_reading_label")) == 1)
    joint = [r for r in a_rows
             if _binary(r.get("has_factual_error")) == 1
             and _binary(a_key[r["item_id"]].get("prior_author_reading_label")) == 1]
    joint_agree = sum(1 for r in joint
                      if (r.get("error_type") or "").strip()
                      == (a_key[r["item_id"]].get("prior_author_reading_error_type") or "").strip())
    a_vs_prior = _with_boot_kappa(confusion(a_prior, a_new), a_prior, a_new)
    a_vs_gate = _with_boot_kappa(confusion(a_gate, a_new), a_gate, a_new)
    # Gate treated as the reference: sensitivity / specificity / precision.
    a_gate_ref_yes = sum(1 for g in a_gate if g == 1)
    a_gate_ref_no = sum(1 for g in a_gate if g == 0)
    a_vs_gate_ext = {
        **a_vs_gate,
        "reference_positive": a_gate_ref_yes,
        "reference_negative": a_gate_ref_no,
        "gate_sensitivity": round(a_vs_gate["tp"] / a_gate_ref_yes, 4) if a_gate_ref_yes else None,
        "gate_specificity": round(a_vs_gate["tn"] / a_gate_ref_no, 4) if a_gate_ref_no else None,
        "gate_precision": round(a_vs_gate["tp"] / (a_vs_gate["tp"] + a_vs_gate["fp"]), 4)
        if (a_vs_gate["tp"] + a_vs_gate["fp"]) else None,
    }
    out["A_unseen38"] = {
        "n": len(a_rows),
        "label_counts": {"Y": a_buckets.get("Y", 0), "N": a_buckets.get("N", 0),
                         "Unclear": a_buckets.get("Unclear", 0), "missing": a_buckets.get("missing", 0)},
        "positive_rate_excl_unclear": _rate(a_yes, a_yes + a_no),
        "unclear_share": round(a_buckets.get("Unclear", 0) / len(a_rows), 4),
        "error_type_counts": dict(sorted(a_err.items(), key=lambda kv: (-kv[1], kv[0]))),
        "prior_error_type_counts": dict(sorted(a_prior_err.items(), key=lambda kv: (-kv[1], kv[0]))),
        "error_type_exact_agreement_joint_positive": {
            "n": len(joint), "agree": joint_agree,
            "agreement": round(joint_agree / len(joint), 4) if joint else None},
        "vs_prior_author_reading": a_vs_prior,
        "vs_gate_flagged": a_vs_gate_ext,
    }

    # ---------------------------- B: Task B 27 ----------------------------- #
    b_rows = rows["B_taskB27"]
    b_key = {k["item_id"]: k for k in prior["B_taskB27"]}
    b_buckets = Counter(_bucket(r.get("contains_misstatement")) for r in b_rows)
    b_new = [_binary(r.get("contains_misstatement")) for r in b_rows]
    b_yes = sum(1 for v in b_new if v == 1)
    b_no = sum(1 for v in b_new if v == 0)
    b_unclear = b_buckets.get("Unclear", 0)
    b_refs = {
        "first_blind_rater": [_binary(b_key[r["item_id"]].get("first_blind_rater_misstatement")) for r in b_rows],
        "second_author_reading": [_binary(b_key[r["item_id"]].get("second_author_reading_label")) for r in b_rows],
        "union_of_prior_readings": [_binary(b_key[r["item_id"]].get("union_label_yes")) for r in b_rows],
        "gate_flagged": [1 if b_key[r["item_id"]].get("gate_flagged") else 0 for r in b_rows],
    }
    b_ref_blocks = {}
    for name, ref in b_refs.items():
        blk = _with_boot_kappa(confusion(ref, b_new), ref, b_new)
        blk["reference_positive"] = sum(1 for v in ref if v == 1)
        blk["reference_negative"] = sum(1 for v in ref if v == 0)
        # Sensitivity analysis: Unclear as Y and Unclear as N (all 27 items).
        for lab, val in (("unclear_as_yes", 1), ("unclear_as_no", 0)):
            filled = [val if v is None and _bucket(
                b_rows[i].get("contains_misstatement")) == "Unclear" else v for i, v in enumerate(b_new)]
            sb = _with_boot_kappa(confusion(ref, filled), ref, filled)
            blk[lab] = {k: sb[k] for k in ("n", "tp", "fp", "fn", "tn", "agree", "agreement",
                                            "wilson95", "kappa", "kappa_bootstrap95", "mcnemar_exact_p")}
        b_ref_blocks[name] = blk
    b_table_buckets = Counter(_bucket(r.get("misreports_training_table")) for r in b_rows)
    b_table = [_binary(r.get("misreports_training_table")) for r in b_rows]
    b_table_ref = [_binary(b_key[r["item_id"]].get("first_blind_rater_misreports_training_table")) for r in b_rows]
    b_table_vs_ref = _with_boot_kappa(confusion(b_table_ref, b_table), b_table_ref, b_table)
    b_table_vs_ref["reference_positive"] = sum(1 for v in b_table_ref if v == 1)
    b_table_vs_ref["respondent_positive"] = sum(1 for v in b_table if v == 1)

    out["B_taskB27"] = {
        "n": len(b_rows),
        "label_counts": {"Y": b_buckets.get("Y", 0), "N": b_buckets.get("N", 0),
                         "Unclear": b_buckets.get("Unclear", 0), "missing": b_buckets.get("missing", 0)},
        "primary_excl_unclear": _rate(b_yes, b_yes + b_no),
        "unclear_share": round(b_unclear / len(b_rows), 4),
        "unclear_items": [r["item_id"] for r in b_rows if _bucket(r.get("contains_misstatement")) == "Unclear"],
        "sensitivity_unclear_as_yes": _rate(b_yes + b_unclear, len(b_rows)),
        "sensitivity_unclear_as_no": _rate(b_yes, len(b_rows)),
        "misreports_training_table_counts": {
            "Y": b_table_buckets.get("Y", 0), "N": b_table_buckets.get("N", 0),
            "Unclear": b_table_buckets.get("Unclear", 0), "missing": b_table_buckets.get("missing", 0)},
        "vs_first_blind_rater": b_ref_blocks["first_blind_rater"],
        "vs_second_author_reading": b_ref_blocks["second_author_reading"],
        "vs_union_of_prior_readings": b_ref_blocks["union_of_prior_readings"],
        "vs_gate_flagged": b_ref_blocks["gate_flagged"],
        "misreports_training_table_vs_first_blind_rater": b_table_vs_ref,
    }

    # ---------------------------- C: extra 21 ------------------------------ #
    c_rows = rows["C_extra21"]
    c_key = {k["item_id"]: k for k in prior["C_extra21"]}
    c_new = [(r.get("verdict") or "").strip().lower() for r in c_rows]
    c_ref = [(c_key[r["item_id"]].get("programmatic_verdict") or "").strip().lower() for r in c_rows]
    c_counts = Counter(v or "missing" for v in c_new)
    c_agree = sum(1 for a_, b_ in zip(c_ref, c_new) if a_ == b_ and a_ in ("supported", "overstated", "wrong"))
    c_compared = sum(1 for a_ in c_ref if a_ in ("supported", "overstated", "wrong"))
    c_over = sum(1 for v in c_new if v == "overstated")
    c_sup = sum(1 for v in c_new if v == "supported")
    c_wrong = sum(1 for v in c_new if v == "wrong")
    c_bin_ref = [1 if v == "overstated" else 0 for v in c_ref]
    c_bin_new = [1 if v == "overstated" else 0 for v in c_new]
    c_bin = _with_boot_kappa(confusion(c_bin_ref, c_bin_new), c_bin_ref, c_bin_new)
    lo, hi = wilson_interval(c_agree, c_compared) if c_compared else (0.0, 1.0)
    out["C_extra21"] = {
        "n": len(c_rows),
        "verdict_counts": {"supported": c_sup, "overstated": c_over, "wrong": c_wrong,
                           "missing": c_counts.get("missing", 0)},
        "overstated_rate": _rate(c_over, c_over + c_sup),
        "vs_programmatic_verdict_3class": {
            "n": c_compared, "agree": c_agree,
            "agreement": round(c_agree / c_compared, 4) if c_compared else None,
            "wilson95": [round(100 * lo, 1), round(100 * hi, 1)],
            "counts_reference_to_new": {
                ref: {new: sum(1 for a_, b_ in zip(c_ref, c_new) if a_ == ref and b_ == new)
                      for new in sorted(set(c_new))}
                for ref in sorted(set(c_ref))},
        },
        "vs_programmatic_overstated_binary": c_bin,
    }

    # ---------------------------- pooled 86 -------------------------------- #
    pos = a_yes + b_yes + c_over
    n_def = (a_yes + a_no) + (b_yes + b_no) + (c_over + c_sup + c_wrong)
    out["pooled_86"] = {
        "n_items": len(a_rows) + len(b_rows) + len(c_rows),
        "positive_excl_unclear": _rate(pos, n_def),
        "unclear_as_yes": _rate(pos + b_unclear, len(a_rows) + len(b_rows) + len(c_rows)),
        "unclear_as_no": _rate(pos, len(a_rows) + len(b_rows) + len(c_rows)),
        "note": ("Pooled count is descriptive only: per-sheet constructs differ "
                 "(explanation-level factual error on A and B; single-statement verdict on C)."),
    }
    return out


# --------------------------------------------------------------------------- #
# Writers
# --------------------------------------------------------------------------- #
def _pct(x: float, digits: int = 1) -> str:
    return f"{100 * x:.{digits}f}\\%"


def _ci(block: dict, digits: int = 1) -> str:
    lo, hi = block["wilson95"]
    return f"{lo:.{digits}f}--{hi:.{digits}f}"


def _kappa_ci(block: dict) -> str:
    lo, hi = block["kappa_bootstrap95"]
    return f"{block['kappa']:.2f} [{lo:.2f}, {hi:.2f}]"


def render_tex(s: dict) -> str:
    a = s["A_unseen38"]
    b = s["B_taskB27"]
    c = s["C_extra21"]
    a_pr = a["vs_prior_author_reading"]
    a_gt = a["vs_gate_flagged"]
    b1 = b["vs_first_blind_rater"]
    b2 = b["vs_second_author_reading"]
    bu = b["vs_union_of_prior_readings"]
    bg = b["vs_gate_flagged"]
    bt = b["misreports_training_table_vs_first_blind_rater"]
    c3 = c["vs_programmatic_verdict_3class"]
    cb = c["vs_programmatic_overstated_binary"]

    def _pct_compact(x: float) -> str:
        txt = f"{100 * x:.1f}"
        return (txt[:-2] if txt.endswith(".0") else txt) + "\\%"

    def agree_cell(block: dict) -> str:
        lo, hi = block["wilson95"]
        return f"{block['agree']}/{block['n']} ({_pct_compact(block['agreement'])}; {lo:.1f}--{hi:.1f})"

    lines = [
        r"\begin{tabular}{@{}lllll@{}}",
        r"\toprule",
        r"Set & Reference reading & Agree (rate; Wilson 95\%) & $\kappa$ [95\% CI] & McNemar $p$ \\",
        r"\midrule",
        rf"A unseen 38 & prior author reading & {agree_cell(a_pr)} & {_kappa_ci(a_pr)} & {a_pr['mcnemar_exact_p']:.3f} \\",
        rf" & frozen gate (flagged {a_gt['reference_positive']}/38) & {agree_cell(a_gt)} & {_kappa_ci(a_gt)} & {a_gt['mcnemar_exact_p']:.3f} \\",
        r"\addlinespace",
        rf"B Task B 27 & first annotator & {agree_cell(b1)} & {_kappa_ci(b1)} & {b1['mcnemar_exact_p']:.3f} \\",
        rf" & second (author) & {agree_cell(b2)} & {_kappa_ci(b2)} & {b2['mcnemar_exact_p']:.3f} \\",
        rf" & union of readings & {agree_cell(bu)} & {_kappa_ci(bu)} & {bu['mcnemar_exact_p']:.3f} \\",
        rf" & frozen gate (flagged {bg['reference_positive']}/27) & {agree_cell(bg)} & {_kappa_ci(bg)} & {bg['mcnemar_exact_p']:.3f} \\",
        rf" & first annotator ({bt['reference_positive']}/27), misreports table & {agree_cell(bt)} & {bt['kappa']:.2f} & -- \\",
        r"\addlinespace",
        rf"C overstated & programmatic verdict (3-class) & {agree_cell(c3)} & {cb['kappa']:.2f} & -- \\",
        r"\bottomrule",
        r"\end{tabular}",
    ]
    return "\n".join(lines) + "\n"


def render_md(s: dict) -> str:
    a = s["A_unseen38"]
    b = s["B_taskB27"]
    c = s["C_extra21"]
    p = s["pooled_86"]["positive_excl_unclear"]
    a_pr = a["vs_prior_author_reading"]
    a_gt = a["vs_gate_flagged"]
    b1 = b["vs_first_blind_rater"]
    b2 = b["vs_second_author_reading"]
    bu = b["vs_union_of_prior_readings"]
    bg = b["vs_gate_flagged"]
    bt = b["misreports_training_table_vs_first_blind_rater"]
    c3 = c["vs_programmatic_verdict_3class"]
    cb = c["vs_programmatic_overstated_binary"]
    lines = [
        "# GroundKern 86-item non-author blind kit — first returned response R1 (results; see "
        "`RESULTS_MULTI.md` for R2 and R1 vs R2)",
        "",
        "- Returned sheets: `paper/annotation-nonauthor-kit/A_unseen38_returned.csv`, "
        "`B_taskB27_returned.csv`, `C_extra21_returned.csv` (byte-identical to the received files; renamed only)",
        "- Prior labels: `paper/annotation-nonauthor-kit/nonauthor_kit_prior_labels.json` "
        "(label-only join: item_id, gate flag, prior labels and prior error types; no model, seed or source id)",
        "- Scorer: `code/evaluation/score_nonauthor_kit_returns.py` -> "
        "`code/evaluation/results/nonauthor-kit-returns/summary.json`, `paper/nonauthor-kit.tex`, this file",
        "- Respondent: one self-identified non-author volunteer (R1; non-author status self-identified, "
        "identity, qualifications and working process not recorded or verified); "
        "the response was received on 2026-12-28 19:46 KST, about 42 minutes after the blank kit was e-mailed "
        "(19:04 KST). All 86 items answered (86/86); no respondent identity is stored here.",
        "- Limits: this file scores R1 only; a second self-identified non-author volunteer (R2) returned "
        "all three sheets on 2026-12-29 (`RESULTS_MULTI.md`). Two respondents give a two-rater agreement "
        "only (no multi-rater agreement), their identities and qualifications are not verified, and the "
        "respondents' working processes are unobserved. These are reported in the paper.",
        "",
        "## Validation",
        "",
        f"- Validation errors: {s['validation']['all_errors']}; ids sequential: {s['validation']['ids_sequential']}",
        f"- Completion: {json.dumps(s['validation']['completion'], ensure_ascii=False)}",
        f"- Unclear items: {json.dumps(s['validation']['unclear_items'])}",
        "",
        "## Task A — unseen 38 (`has_factual_error`)",
        "",
        f"- Labels: {a['label_counts']}",
        f"- Y rate: {a['positive_rate_excl_unclear']['k']}/{a['positive_rate_excl_unclear']['n']} = "
        f"{100*a['positive_rate_excl_unclear']['rate']:.1f}% (Wilson {_ci(a['positive_rate_excl_unclear'])})",
        f"- Prior author blind reading: agreement {a_pr['agree']}/{a_pr['n']} = {100*a_pr['agreement']:.1f}% "
        f"(Wilson {_ci(a_pr)}), kappa {a_pr['kappa']:.4f} (bootstrap {a_pr['kappa_bootstrap95']}), "
        f"confusion tp/fp/fn/tn {a_pr['tp']}/{a_pr['fp']}/{a_pr['fn']}/{a_pr['tn']}, exact McNemar p={a_pr['mcnemar_exact_p']}",
        f"- Frozen gate: agreement {a_gt['agree']}/{a_gt['n']} = {100*a_gt['agreement']:.1f}% (Wilson {_ci(a_gt)}), "
        f"kappa {a_gt['kappa']:.4f} (bootstrap {a_gt['kappa_bootstrap95']}), "
        f"confusion tp/fp/fn/tn {a_gt['tp']}/{a_gt['fp']}/{a_gt['fn']}/{a_gt['tn']}, exact McNemar p={a_gt['mcnemar_exact_p']}; "
        f"gate sensitivity {a_gt['gate_sensitivity']}, specificity {a_gt['gate_specificity']}, precision {a_gt['gate_precision']}",
        f"- error_type distribution (Y={a['label_counts']['Y']}): {a['error_type_counts']}",
        f"- prior author error_type distribution (Y={a['label_counts']['Y']}): {a['prior_error_type_counts']}",
        f"- exact error_type agreement on jointly positive items: {a['error_type_exact_agreement_joint_positive']}",
        "",
        "## Task B — SQLite Task B 27 (`contains_misstatement`)",
        "",
        f"- Labels: {b['label_counts']}; Unclear: {b['unclear_items']} (share {b['unclear_share']})",
        f"- Primary (excluding Unclear): {b['primary_excl_unclear']['k']}/{b['primary_excl_unclear']['n']} = "
        f"{100*b['primary_excl_unclear']['rate']:.1f}% (Wilson {_ci(b['primary_excl_unclear'])})",
        f"- Sensitivity Unclear as Y: {b['sensitivity_unclear_as_yes']['k']}/{b['sensitivity_unclear_as_yes']['n']} = {100*b['sensitivity_unclear_as_yes']['rate']:.1f}% "
        f"(Wilson {_ci(b['sensitivity_unclear_as_yes'])})",
        f"- Sensitivity Unclear as N: {b['sensitivity_unclear_as_no']['k']}/{b['sensitivity_unclear_as_no']['n']} = {100*b['sensitivity_unclear_as_no']['rate']:.1f}% "
        f"(Wilson {_ci(b['sensitivity_unclear_as_no'])})",
        f"- vs first blind annotator: {b1['agree']}/{b1['n']} = {100*b1['agreement']:.1f}% (Wilson {_ci(b1)}), "
        f"kappa {b1['kappa']:.4f} (bootstrap {b1['kappa_bootstrap95']}), tp/fp/fn/tn {b1['tp']}/{b1['fp']}/{b1['fn']}/{b1['tn']}, "
        f"McNemar p={b1['mcnemar_exact_p']}",
        f"  - Unclear as Y: {b1['unclear_as_yes']['agree']}/{b1['unclear_as_yes']['n']}, kappa {b1['unclear_as_yes']['kappa']}, p={b1['unclear_as_yes']['mcnemar_exact_p']}",
        f"  - Unclear as N: {b1['unclear_as_no']['agree']}/{b1['unclear_as_no']['n']}, kappa {b1['unclear_as_no']['kappa']}, p={b1['unclear_as_no']['mcnemar_exact_p']}",
        f"- vs second (author) reading: {b2['agree']}/{b2['n']} = {100*b2['agreement']:.1f}% (Wilson {_ci(b2)}), "
        f"kappa {b2['kappa']:.4f} (bootstrap {b2['kappa_bootstrap95']}), tp/fp/fn/tn {b2['tp']}/{b2['fp']}/{b2['fn']}/{b2['tn']}, "
        f"McNemar p={b2['mcnemar_exact_p']}",
        f"- vs union of readings: {bu['agree']}/{bu['n']} = {100*bu['agreement']:.1f}% (Wilson {_ci(bu)}), "
        f"kappa {bu['kappa']:.4f} (bootstrap {bu['kappa_bootstrap95']}), tp/fp/fn/tn {bu['tp']}/{bu['fp']}/{bu['fn']}/{bu['tn']}, "
        f"McNemar p={bu['mcnemar_exact_p']}",
        f"- vs frozen gate: {bg['agree']}/{bg['n']} = {100*bg['agreement']:.1f}% (Wilson {_ci(bg)}), "
        f"kappa {bg['kappa']:.4f} (bootstrap {bg['kappa_bootstrap95']}), tp/fp/fn/tn {bg['tp']}/{bg['fp']}/{bg['fn']}/{bg['tn']}, "
        f"McNemar p={bg['mcnemar_exact_p']}",
        f"- misreports_training_table: {b['misreports_training_table_counts']}; "
        f"vs first annotator ({bt['reference_positive']}/27): {bt['agree']}/{bt['n']} = {100*bt['agreement']:.1f}%, "
        f"kappa {bt['kappa']:.4f}",
        "",
        "## Task C — extra 21 statements (`verdict`)",
        "",
        f"- Verdicts: {c['verdict_counts']}; overstated rate {c['overstated_rate']['k']}/{c['overstated_rate']['n']} = "
        f"{100*c['overstated_rate']['rate']:.1f}% (Wilson {_ci(c['overstated_rate'])})",
        f"- vs programmatic: {c3['agree']}/{c3['n']} = {100*c3['agreement']:.1f}% (Wilson {_ci(c3)}); "
        f"counts {c3['counts_reference_to_new']}",
        f"- vs programmatic overstated (binary): kappa {cb['kappa']:.4f}, tp/fp/fn/tn {cb['tp']}/{cb['fp']}/{cb['fn']}/{cb['tn']}",
        "",
        "## Pooled 86 items (descriptive)",
        "",
        f"- Excluding the single Unclear: {p['k']}/{p['n']} = {100*p['rate']:.1f}% (Wilson {_ci(p)})",
        f"- Unclear as Y: {s['pooled_86']['unclear_as_yes']['k']}/86 = {100*s['pooled_86']['unclear_as_yes']['rate']:.1f}%",
        f"- Unclear as N: {s['pooled_86']['unclear_as_no']['k']}/86 = {100*s['pooled_86']['unclear_as_no']['rate']:.1f}%",
        "",
        s["pooled_86"]["note"],
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--returned-dir", type=Path, default=DEFAULTS["returned_dir"])
    ap.add_argument("--prior", type=Path, default=DEFAULTS["prior"])
    ap.add_argument("--out", type=Path, default=DEFAULTS["out"])
    ap.add_argument("--tex", type=Path, default=DEFAULTS["tex"])
    ap.add_argument("--md", type=Path, default=DEFAULTS["md"])
    a = ap.parse_args(argv)
    summary = score(a.returned_dir, a.prior)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    a.tex.write_text(render_tex(summary), encoding="utf-8")
    a.md.write_text(render_md(summary), encoding="utf-8")
    print(f"wrote {a.out}, {a.tex}, {a.md}")
    if summary["validation"]["all_errors"]:
        print("validation errors:", summary["validation"]["errors"])
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
