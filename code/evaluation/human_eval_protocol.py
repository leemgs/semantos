#!/usr/bin/env python3
"""Frozen non-author human-evaluation protocol (3 sheets, 86 items).

This paper reports independent blind annotators on the 97-claim sheet
and on the 27 SQLite Task B explanations, plus an author's blind reading of 38
unseen items and of the same 27 Task B items and a 28-pair reader evaluation.
This module supports the separate, pre-registered *non-author* blind kit that
packs three sheets into one frozen packet (86 items; shuffle seed 20261223):

  A_unseen38  (38 items, ids A01..A38): has_factual_error in {Y, N, Unclear},
              optional error_type and notes;
  B_taskB27   (27 items, ids B01..B27): contains_misstatement and
              misreports_training_table in {Y, N, Unclear}, notes;
  C_extra21   (21 items, ids C01..C21): verdict in {supported, overstated,
              wrong} for the single statement_to_judge, notes.

The blind sheets carry no gold label, previous label, gate verdict, model/seed
identifier or key; the frozen template (stored locally by the authors) has
empty response columns.  Two responses from self-identified non-author
volunteers were returned to the kit (R1 on 2026-12-28 19:46 KST, R2 on
2026-12-29; see ``score_nonauthor_kit_returns.py`` and
``score_nonauthor_kit_multi.py``). The returned sheets are committed in
``paper/annotation-nonauthor-kit/`` and scored by
``score_nonauthor_kit_returns.py``.

This module contains (i) the leak-free blind-sheet schema contract and
validators for the template and for returned sheets, and (ii) purely analytical
design computations quoted in the appendix: Wilson 95% score half-widths, the
delta-method standard error of Cohen's kappa for two binary raters, and the
exact two-sided McNemar minimum detectable paired difference at 80% power.
Everything is closed-form or an exact binomial sum from the sample size alone;
no human response, annotation, simulated label or model output is created,
stored or read here.

Run ``python3 evaluation/human_eval_protocol.py`` to print the analytical
design summary as JSON.  With ``--validate-sheet NAME FILE.csv`` it checks a
blind template (e.g. ``A_unseen38``); with ``--validate-return NAME FILE.csv``
it checks a returned sheet's response values and prints the completeness
summary.
"""
from __future__ import annotations

import json
import math
import sys

Z_95 = 1.959963984540054

SHUFFLE_SEED = 20261223

SHEET_SPECS = {
    "A_unseen38": {
        "n": 38,
        "id_prefix": "A",
        "id_format": "A{i:02d}",
        "columns": (
            "item_id",
            "evidence_summary",
            "explanation_text",
            "has_factual_error",
            "error_type",
            "notes",
        ),
        "label_columns": ("has_factual_error",),
        "allowed": {"has_factual_error": {"Y", "N", "Unclear"}},
        "optional": ("error_type", "notes"),
    },
    "B_taskB27": {
        "n": 27,
        "id_prefix": "B",
        "id_format": "B{i:02d}",
        "columns": (
            "item_id",
            "evidence_summary",
            "explanation_text",
            "contains_misstatement",
            "misreports_training_table",
            "notes",
        ),
        "label_columns": ("contains_misstatement", "misreports_training_table"),
        "allowed": {
            "contains_misstatement": {"Y", "N", "Unclear"},
            "misreports_training_table": {"Y", "N", "Unclear"},
        },
        "optional": ("notes",),
    },
    "C_extra21": {
        "n": 21,
        "id_prefix": "C",
        "id_format": "C{i:02d}",
        "columns": (
            "item_id",
            "explanation_text",
            "statement_to_judge",
            "evidence_summary",
            "verdict",
            "notes",
        ),
        "label_columns": ("verdict",),
        "allowed": {"verdict": {"supported", "overstated", "wrong"}},
        "optional": ("notes",),
    },
}
KIT_TOTAL = sum(s["n"] for s in SHEET_SPECS.values())  # 86

ERROR_TYPES = (
    "wrong_value",
    "wrong_unit",
    "range_or_extremum",
    "table_attribution",
    "superlative_or_comparison",
    "quantifier_or_frequency",
    "unsupported_significance",
    "other",
)

# Columns that must never appear in a blind sheet.
FORBIDDEN_BLIND_COLUMNS = frozenset(
    {
        "gold",
        "gold_label",
        "label",
        "prior_label",
        "author_label",
        "gate",
        "gate_flag",
        "gate_verdict",
        "flag",
        "model",
        "model_name",
        "seed",
        "prediction",
        "predicted",
        "source_item",
        "source_id",
        "source_row",
    }
)


def _expected_ids(sheet: str) -> list[str]:
    spec = SHEET_SPECS[sheet]
    return [spec["id_format"].format(i=i) for i in range(1, spec["n"] + 1)]


def validate_blind_template(sheet: str, rows: list[dict]) -> list[str]:
    """Validate a frozen blind template: columns, ids, empty responses, no leaks."""
    if sheet not in SHEET_SPECS:
        return [f"unknown sheet {sheet!r}"]
    spec = SHEET_SPECS[sheet]
    errors: list[str] = []
    if not rows:
        return ["empty sheet"]
    columns = tuple(rows[0].keys())
    if columns != spec["columns"]:
        missing = [c for c in spec["columns"] if c not in columns]
        extra = [c for c in columns if c not in spec["columns"]]
        errors.append(f"{sheet}: column mismatch: missing={missing} extra={extra}")
    leaked = sorted(set(columns) & FORBIDDEN_BLIND_COLUMNS)
    if leaked:
        errors.append(f"{sheet}: leaked columns present: {leaked}")
    if len(rows) != spec["n"]:
        errors.append(f"{sheet}: expected {spec['n']} rows, got {len(rows)}")
    if [str(r.get("item_id", "")) for r in rows] != _expected_ids(sheet):
        errors.append(f"{sheet}: ids are not {sheet} sequential ids in order")
    for r in rows:
        rid = r.get("item_id", "?")
        for c in spec["label_columns"] + spec["optional"]:
            if str(r.get(c, "") or "").strip():
                errors.append(f"{sheet}/{rid}: template column {c!r} is not empty")
    return errors


def validate_return_sheet(sheet: str, rows: list[dict]) -> tuple[list[str], dict]:
    """Validate a returned sheet (blanks allowed when unsure) and summarise it."""
    if sheet not in SHEET_SPECS:
        return [f"unknown sheet {sheet!r}"], {}
    spec = SHEET_SPECS[sheet]
    errors: list[str] = []
    summary: dict = {
        "sheet": sheet,
        "n_rows": len(rows),
        "filled": {c: 0 for c in spec["label_columns"]},
        "blank": {c: 0 for c in spec["label_columns"]},
        "notes_filled": 0,
    }
    for r in rows:
        rid = r.get("item_id", "?")
        for c in spec["label_columns"]:
            v = str(r.get(c, "") or "").strip()
            if not v:
                summary["blank"][c] += 1
                continue
            summary["filled"][c] += 1
            allowed = spec["allowed"][c]
            if sheet == "A_unseen38" and c == "has_factual_error":
                # tolerate case-insensitive Y/N/Unclear on return
                canon = {"y": "Y", "n": "N", "unclear": "Unclear"}.get(v.lower())
                if canon is None:
                    errors.append(f"{sheet}/{rid}: {c}={v!r} not in {sorted(allowed)}")
            elif v not in allowed:
                errors.append(f"{sheet}/{rid}: {c}={v!r} not in {sorted(allowed)}")
        if sheet == "A_unseen38":
            et = str(r.get("error_type", "") or "").strip()
            if et and et not in ERROR_TYPES:
                errors.append(f"{sheet}/{rid}: error_type={et!r} not in allowed list")
        if str(r.get("notes", "") or "").strip():
            summary["notes_filled"] += 1
    return errors, summary


# ---------------------------------------------------------------------------
# Analytical design quantities (deterministic, no observations)
# ---------------------------------------------------------------------------

def wilson_interval(k: int, n: int, z: float = Z_95) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 1.0)
    phat = k / n
    den = 1.0 + z * z / n
    centre = (phat + z * z / (2 * n)) / den
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / den
    return (max(0.0, centre - half), min(1.0, centre + half))


def wilson_half_width(n: int, p: float, z: float = Z_95) -> float:
    den = 1.0 + z * z / n
    return z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den


def kappa_from_cells(cells: tuple[float, float, float, float]) -> float:
    p11, p10, p01, p00 = cells
    r1 = p11 + p10
    r0 = p01 + p00
    c1 = p11 + p01
    c0 = p10 + p00
    po = p11 + p00
    pe = r1 * c1 + r0 * c0
    return (po - pe) / (1 - pe)


def kappa_grad(cells: tuple[float, float, float, float]) -> tuple[float, float, float, float]:
    p11, p10, p01, p00 = cells
    r1 = p11 + p10
    r0 = p01 + p00
    c1 = p11 + p01
    c0 = p10 + p00
    po = p11 + p00
    pe = r1 * c1 + r0 * c0
    n_den = 1 - pe
    dpo = (1.0, 0.0, 0.0, 1.0)
    dpe = (c1 + r1, c1 + r0, c0 + r1, c0 + r0)
    return tuple((n_den * dpo[i] - (1 - po) * dpe[i]) / (n_den * n_den) for i in range(4))


def kappa_symmetric_cells(prevalence: float, kappa: float) -> tuple[float, float, float, float]:
    p = prevalence
    p11 = p * p + kappa * p * (1 - p)
    p10 = p * (1 - p) * (1 - kappa)
    p00 = (1 - p) ** 2 + kappa * p * (1 - p)
    return (p11, p10, p10, p00)


def kappa_se(n: int, prevalence: float, kappa: float) -> float:
    cells = kappa_symmetric_cells(prevalence, kappa)
    g = kappa_grad(cells)
    var = 0.0
    for i in range(4):
        for j in range(4):
            cov = (cells[i] * (1.0 if i == j else 0.0) - cells[i] * cells[j]) / n
            var += g[i] * g[j] * cov
    return math.sqrt(var)


def _two_sided_exact_crit(m: int, alpha: float = 0.05) -> int:
    if m <= 0:
        return -1
    c = -1
    for k in range(0, m // 2 + 1):
        tail = 2.0 * sum(math.comb(m, j) for j in range(0, k + 1)) / (2 ** m)
        if tail <= alpha + 1e-15:
            c = k
        else:
            break
    return c


def _binom_pmf(k: int, n: int, p: float) -> float:
    return math.comb(n, k) * (p ** k) * ((1 - p) ** (n - k))


def mcnemar_exact_power(
    n: int,
    discordant_rate: float,
    delta: float,
    alpha: float = 0.05,
    _cache: dict | None = None,
) -> float:
    """Exact two-sided McNemar power on n paired binary items (no simulation)."""
    if discordant_rate <= 0:
        return 0.0
    cache = _cache if _cache is not None else {}
    p_hi = (1.0 + delta) / 2.0
    power = 0.0
    for m in range(n + 1):
        pm = _binom_pmf(m, n, discordant_rate)
        if pm < 1e-14:
            continue
        if m not in cache:
            cache[m] = _two_sided_exact_crit(m, alpha)
        c = cache[m]
        if c < 0:
            continue
        prob = 0.0
        for k in range(0, c + 1):
            prob += _binom_pmf(k, m, p_hi)
        for k in range(m - c, m + 1):
            prob += _binom_pmf(k, m, p_hi)
        power += pm * prob
    return power


def mcnemar_min_detectable_delta(
    n: int,
    discordant_rate: float,
    alpha: float = 0.05,
    target_power: float = 0.80,
    step: float = 0.005,
) -> float | None:
    cache: dict = {}
    steps = int(round(1.0 / step))
    for i in range(0, steps + 1):
        delta = i * step
        if mcnemar_exact_power(n, discordant_rate, delta, alpha, cache) >= target_power:
            return round(delta, 3)
    return None


SAMPLE_SIZES = (86, 38, 27, 21)


def design_summary(sizes: tuple[int, ...] = SAMPLE_SIZES) -> dict:
    summary: dict = {"sample_sizes": list(sizes), "z_95": Z_95, "wilson_half_width": {}, "kappa_ci95_half_width": {}, "mcnemar_exact_mde": {}}
    for n in sizes:
        summary["wilson_half_width"][str(n)] = {
            f"{p:.2f}": round(wilson_half_width(n, p), 3) for p in (0.5, 0.7, 0.85, 0.9)
        }
        summary["kappa_ci95_half_width"][str(n)] = {
            f"kappa_{k:.1f}": round(Z_95 * kappa_se(n, 0.5, k), 3) for k in (0.6, 0.7, 0.8, 0.9)
        }
        row = {}
        for d in (0.2, 0.3):
            delta = mcnemar_min_detectable_delta(n, d)
            row[f"discordant_rate_{d:.1f}"] = {
                "delta": delta,
                "implied_rate_difference": None if delta is None else round(d * delta, 3),
                "max_power_at_delta_1": round(mcnemar_exact_power(n, d, 1.0), 3),
            }
        summary["mcnemar_exact_mde"][str(n)] = row
    return summary


def main(argv: list[str] | None = None) -> int:
    import csv

    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in {"--validate-sheet", "--validate-return"}:
        mode, sheet, path = argv[0], argv[1], argv[2]
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        if mode == "--validate-sheet":
            errors = validate_blind_template(sheet, rows)
            print(json.dumps({"sheet": sheet, "path": path, "rows": len(rows), "errors": errors}, ensure_ascii=False, indent=2))
            return 1 if errors else 0
        errors, summary = validate_return_sheet(sheet, rows)
        print(json.dumps({"sheet": sheet, "path": path, "errors": errors, "summary": summary}, ensure_ascii=False, indent=2))
        return 1 if errors else 0
    print(json.dumps(design_summary(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
