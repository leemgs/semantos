"""Tests for the returned 86-item non-author blind kit (two respondents, R1 and R2).

The six returned sheets in ``paper/annotation-nonauthor-kit/`` are the raw
record of two responses from self-identified non-author volunteers:
R1 (received 2026-12-28) and R2 (received 2026-12-29).  These
tests recompute the counts and agreement statistics from those committed CSVs
and the label-only prior join, check them against
``code/evaluation/results/nonauthor-kit-returns/summary.json`` and
``paper/nonauthor-kit.tex``, and check the paper text for the quoted numbers.
No observation is created or modified.
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
KIT = PAPER / "annotation-nonauthor-kit"
RES = ROOT / "code" / "evaluation" / "results" / "nonauthor-kit-returns" / "summary.json"
sys.path.insert(0, str(ROOT / "code" / "evaluation"))

import score_nonauthor_kit_returns as snk  # noqa: E402


def _rows(name: str) -> list[dict]:
    with (KIT / name).open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _summary() -> dict:
    return json.loads(RES.read_text(encoding="utf-8"))


def test_returned_sheets_are_raw_and_join_is_label_only():
    a = _rows("A_unseen38_returned.csv")
    b = _rows("B_taskB27_returned.csv")
    c = _rows("C_extra21_returned.csv")
    assert (len(a), len(b), len(c)) == (38, 27, 21)
    assert [r["item_id"] for r in a][0] == "A01" and [r["item_id"] for r in a][-1] == "A38"
    assert [r["item_id"] for r in b][0] == "B01" and [r["item_id"] for r in b][-1] == "B27"
    assert [r["item_id"] for r in c][0] == "C01" and [r["item_id"] for r in c][-1] == "C21"
    # Every label cell is filled; 38+27+21 notes are present.
    assert all(r["has_factual_error"].strip() for r in a)
    assert all(r["contains_misstatement"].strip() and r["misreports_training_table"].strip() for r in b)
    assert all(r["verdict"].strip() for r in c)
    assert sum(1 for r in a if r["notes"].strip()) == 38
    assert sum(1 for r in b if r["notes"].strip()) == 27
    assert sum(1 for r in c if r["notes"].strip()) == 21
    # No personal identifiers in the returned sheets.
    text = "".join((KIT / n).read_text(encoding="utf-8-sig") for n in
                   ("A_unseen38_returned.csv", "B_taskB27_returned.csv", "C_extra21_returned.csv"))
    assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    assert not re.search(r"https?://", text)
    assert not re.search(r"\b0\d{1,2}-\d{3,4}-\d{4}\b", text)
    # The prior join carries only labels/flags, never model, seed or source ids.
    join = json.loads((KIT / "nonauthor_kit_prior_labels.json").read_text(encoding="utf-8"))
    for sheet in ("A_unseen38", "B_taskB27", "C_extra21"):
        assert set(join[sheet][0]) <= {
            "item_id", "gate_flagged", "prior_author_reading_label",
            "prior_author_reading_error_type", "first_blind_rater_misstatement",
            "first_blind_rater_misreports_training_table", "second_author_reading_label",
            "union_label_yes", "programmatic_verdict",
        }
    flat = json.dumps(join)
    for forbidden in ("original_id", "seed", "model", "source_dataset", "explanation_sha256"):
        assert f'"{forbidden}"' not in flat


def test_summary_recomputes_agreement():
    s = _summary()
    a = _rows("A_unseen38_returned.csv")
    b = _rows("B_taskB27_returned.csv")
    c = _rows("C_extra21_returned.csv")
    join = json.loads((KIT / "nonauthor_kit_prior_labels.json").read_text(encoding="utf-8"))
    ak = {r["item_id"]: r for r in join["A_unseen38"]}
    bk = {r["item_id"]: r for r in join["B_taskB27"]}
    ck = {r["item_id"]: r for r in join["C_extra21"]}

    # Response counts.
    assert Counter(r["has_factual_error"] for r in a) == {"Y": 26, "N": 12}
    assert Counter(r["contains_misstatement"] for r in b) == {"Y": 15, "N": 11, "Unclear": 1}
    assert Counter(r["misreports_training_table"] for r in b) == {"Y": 9, "N": 18}
    assert Counter(r["verdict"] for r in c) == {"supported": 15, "overstated": 6}
    assert s["respondents"] == 1
    assert s["validation"]["all_errors"] == 0
    assert s["validation"]["unclear_items"]["B_taskB27"] == ["B05"]
    assert s["A_unseen38"]["positive_rate_excl_unclear"] == {
        "k": 26, "n": 38, "rate": 0.6842, "wilson95": [52.5, 80.9]}
    assert s["B_taskB27"]["primary_excl_unclear"] == {
        "k": 15, "n": 26, "rate": 0.5769, "wilson95": [38.9, 74.5]}
    assert s["B_taskB27"]["sensitivity_unclear_as_yes"]["k"] == 16
    assert s["B_taskB27"]["sensitivity_unclear_as_no"]["k"] == 15
    assert s["C_extra21"]["verdict_counts"] == {"supported": 15, "overstated": 6, "wrong": 0, "missing": 0}
    assert s["pooled_86"]["positive_excl_unclear"] == {
        "k": 47, "n": 85, "rate": 0.5529, "wilson95": [44.7, 65.4]}

    # A vs prior author reading and vs frozen gate.
    a_new = [snk._binary(r["has_factual_error"]) for r in a]
    a_prior = [snk._binary(ak[r["item_id"]]["prior_author_reading_label"]) for r in a]
    a_gate = [1 if ak[r["item_id"]]["gate_flagged"] else 0 for r in a]
    ref_a = snk.confusion(a_prior, a_new)
    assert (ref_a["agree"], ref_a["n"], ref_a["tp"], ref_a["fp"], ref_a["fn"], ref_a["tn"]) == (32, 38, 23, 3, 3, 9)
    assert round(ref_a["kappa"], 4) == 0.6346
    ref_g = snk.confusion(a_gate, a_new)
    assert (ref_g["agree"], ref_g["tp"], ref_g["fp"], ref_g["fn"], ref_g["tn"]) == (34, 23, 3, 1, 11)
    assert round(ref_g["kappa"], 4) == 0.7669
    assert ref_g["mcnemar_exact_p"] == 0.625
    assert [ref_g["tp"], ref_g["fn"]] == [23, 1] and sum(a_gate) == 24
    assert s["A_unseen38"]["vs_prior_author_reading"]["agree"] == 32
    assert s["A_unseen38"]["vs_prior_author_reading"]["kappa"] == 0.6346
    assert s["A_unseen38"]["vs_gate_flagged"]["agree"] == 34
    assert s["A_unseen38"]["vs_gate_flagged"]["kappa"] == 0.7669
    assert s["A_unseen38"]["vs_gate_flagged"]["gate_sensitivity"] == 0.9583
    assert s["A_unseen38"]["error_type_counts"]["quantifier_or_frequency"] == 9
    assert s["A_unseen38"]["error_type_counts"]["wrong_unit"] == 5
    assert s["A_unseen38"]["error_type_exact_agreement_joint_positive"] == {
        "n": 23, "agree": 14, "agreement": 0.6087}

    # B vs first blind annotator, second author reading, union and gate.
    b_new = [snk._binary(r["contains_misstatement"]) for r in b]
    refs = {
        "first": [snk._binary(bk[r["item_id"]]["first_blind_rater_misstatement"]) for r in b],
        "second": [snk._binary(bk[r["item_id"]]["second_author_reading_label"]) for r in b],
        "union": [snk._binary(bk[r["item_id"]]["union_label_yes"]) for r in b],
        "gate": [1 if bk[r["item_id"]]["gate_flagged"] else 0 for r in b],
    }
    expected = {"first": (25, 0.9222), "second": (18, 0.3376), "union": (20, 0.4902), "gate": (25, 0.9222)}
    blocks = {"first": s["B_taskB27"]["vs_first_blind_rater"],
              "second": s["B_taskB27"]["vs_second_author_reading"],
              "union": s["B_taskB27"]["vs_union_of_prior_readings"],
              "gate": s["B_taskB27"]["vs_gate_flagged"]}
    for name, ref in refs.items():
        st = snk.confusion(ref, b_new)
        assert (st["agree"], st["n"]) == (expected[name][0], 26), name
        assert round(st["kappa"], 4) == expected[name][1], name
        assert blocks[name]["agree"] == st["agree"] and blocks[name]["kappa"] == round(st["kappa"], 4)
    assert blocks["union"]["mcnemar_exact_p"] == 0.0312
    assert blocks["second"]["mcnemar_exact_p"] == 0.2891
    # Sensitivity with the single Unclear item (B05) as Y and as N.
    for lab, val, agree, kappa in (("unclear_as_yes", 1, 25, 0.8508), ("unclear_as_no", 0, 26, 0.9256)):
        filled = [val if v is None else v for v in b_new]
        st = snk.confusion(refs["first"], filled)
        assert (st["agree"], st["n"]) == (agree, 27), lab
        assert round(st["kappa"], 4) == kappa, lab
        assert blocks["first"][lab]["agree"] == agree and blocks["first"][lab]["kappa"] == kappa
    # misreports_training_table against the first blind annotator.
    tb = [snk._binary(r["misreports_training_table"]) for r in b]
    tbref = [snk._binary(bk[r["item_id"]]["first_blind_rater_misreports_training_table"]) for r in b]
    st = snk.confusion(tbref, tb)
    assert (st["agree"], st["n"], st["kappa"]) == (27, 27, 1.0)
    assert s["B_taskB27"]["misreports_training_table_vs_first_blind_rater"]["agree"] == 27

    # C against the programmatic verdict.
    c_new = [r["verdict"].strip().lower() for r in c]
    c_ref = [ck[r["item_id"]]["programmatic_verdict"].strip().lower() for r in c]
    assert sum(1 for x, y in zip(c_new, c_ref) if x == y) == 21
    assert s["C_extra21"]["vs_programmatic_verdict_3class"]["agree"] == 21
    assert s["C_extra21"]["vs_programmatic_overstated_binary"]["kappa"] == 1.0

    # Recorded hashes match the committed files.
    for sheet, name in snk.SHEET_FILES.items():
        assert s["sources"]["returned"][sheet]["sha256"] == hashlib.sha256((KIT / name).read_bytes()).hexdigest()
    assert s["sources"]["prior_labels"]["sha256"] == hashlib.sha256(
        (KIT / "nonauthor_kit_prior_labels.json").read_bytes()).hexdigest()


def test_script_reproduces_the_committed_outputs():
    summary = snk.score(KIT, KIT / "nonauthor_kit_prior_labels.json")
    assert summary == _summary()
    assert (PAPER / "nonauthor-kit.tex").read_text(encoding="utf-8") == snk.render_tex(summary)
    assert (KIT / "RESULTS.md").read_text(encoding="utf-8") == snk.render_md(summary)
    tex = (PAPER / "nonauthor-kit.tex").read_text(encoding="utf-8")
    for needle in ("32/38 (84.2\\%; 69.6--92.6)", "34/38 (89.5\\%; 75.9--95.8)",
                   "25/26 (96.2\\%; 81.1--99.3)", "18/26 (69.2\\%; 50.0--83.5)",
                   "20/26 (76.9\\%; 57.9--89.0)", "27/27 (100\\%; 87.5--100.0)",
                   "21/21 (100\\%; 84.5--100.0)", "0.92 [0.76, 1.00]", "0.625", "0.031"):
        assert needle in tex, needle


def test_paper_quotes_the_returned_kit():
    abstract = (PAPER / "005-abstract.tex").read_text(encoding="utf-8")
    results = (PAPER / "050-results.tex").read_text(encoding="utf-8")
    discussion = (PAPER / "060-discussion.tex").read_text(encoding="utf-8")
    conclusion = (PAPER / "100-conclusion.tex").read_text(encoding="utf-8")
    limitations = (PAPER / "090-limitations.tex").read_text(encoding="utf-8")
    app = (PAPER / "110-appendix.tex").read_text(encoding="utf-8")
    assert "Two supplementary self-identified non-author returns agree with the gate on 34/38 and 33/37 unseen explanations (gate $\\kappa=0.77$ each; between-return $\\kappa=0.82$)" in abstract
    assert "0 responses" not in abstract
    assert "two self-identified non-author volunteers (R1 about 42 minutes after dispatch, R2 the next day" in results
    assert "they agree at $\\kappa=0.820$ (A), $1.000$ (B), $0.741$ (C), with the gate on 34/38 and 33/37 unseen and 25/26 each on Task B" in results
    assert "match 21/21 and 19/21 rule checks" in results
    assert "Natural-text gate accuracy remains provisional" in results
    assert "single-reader author labels and two self-identified non-author returns (unverified identities, qualifications and independence" in discussion
    assert "two self-identified non-author volunteers" in limitations
    assert "Pooled over the 125 labelled items (60 LLM-checked, 27 Task B, 38 unseen)" in app
    # Appendix V: two returned responses, results paragraph, limits and Table V.1.
    assert "The kit has two returned responses from self-identified non-author volunteers" in app
    assert "Returned response and agreement." in app and "Second returned response (R2) and inter-rater agreement (R1 vs R2)." in app
    assert "Limits of these returns." in app
    assert "42 minutes after the blank kit" in app
    assert "professional qualifications were not verified" in app
    assert "\\label{tab:nonauthor-kit-sem}" in app
    assert "\\input{nonauthor-kit.tex}" in app
    assert "zero independent non-author responses" not in app
    assert "still has 0 responses" not in app
    assert "{pre-registered / pending collection}" not in app.lower()
    # The three-annotator 97-claim results stay separate and intact.
    assert "$\\kappa=0.92$, $0.86$, $0.89$" in (PAPER / "040-protocol.tex").read_text(encoding="utf-8")
    # The slim appendix is regenerated from the full one.
    import subprocess
    out = subprocess.run([sys.executable, "make_slim_appendix.py", "--check"],
                         cwd=PAPER, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr


def test_two_respondent_multi_summary_and_table():
    """R30: the R2 return and the pairwise R1 vs R2 wrapper (two respondents)."""
    import score_nonauthor_kit_multi as snm
    res = ROOT / "code" / "evaluation" / "results" / "nonauthor-kit-multi" / "summary.json"
    saved = json.loads(res.read_text(encoding="utf-8"))
    fresh = snm.score(KIT, KIT / "nonauthor_kit_prior_labels.json")
    assert fresh == saved
    assert saved["respondents"] == 2
    assert saved["validation"]["rater2_all_errors"] == 0
    # Source hashes match the committed R2 sheets (byte-identical to the attachments).
    for sheet, name in snm.RATER2_FILES.items():
        assert saved["sources"]["rater2"][sheet]["sha256"] == hashlib.sha256((KIT / name).read_bytes()).hexdigest()
    a = saved["A_unseen38_has_factual_error"]["primary_excl_unclear"]
    assert (a["n"], a["agree"], a["kappa"]) == (37, 34, 0.8201)
    assert saved["A_unseen38_has_factual_error"]["discordant_item_ids"] == ["A19", "A26", "A29", "A31"]
    b = saved["B_taskB27_contains_misstatement"]["primary_excl_unclear"]
    assert (b["n"], b["agree"], b["kappa"]) == (25, 25, 1.0)
    assert saved["B_taskB27_contains_misstatement"]["discordant_item_ids"] == ["B05", "B23"]
    t = saved["B_taskB27_misreports_training_table"]["primary_excl_unclear"]
    assert (t["n"], t["agree"], t["kappa"]) == (27, 27, 1.0)
    c = saved["C_extra21_verdict"]
    assert (c["n"], c["agree"], c["kappa_multiclass_unweighted"]) == (21, 19, 0.7407)
    assert c["discordant_item_ids"] == ["C04", "C14"]
    # Y/N sensitivity for the excluded Unclear items.
    assert saved["B_taskB27_contains_misstatement"]["sensitivity"]["unclear_as_yes"]["agree"] == 26
    assert saved["B_taskB27_contains_misstatement"]["sensitivity"]["unclear_as_no"]["agree"] == 26
    # R2 against the frozen gate (single-rater scorer with the R2 files).
    r2 = saved["rater2_vs_prior_and_gate"]["A_unseen38"]["vs_gate_flagged"]
    assert (r2["n"], r2["agree"], r2["kappa"]) == (37, 33, 0.7702)
    # Generated table and markdown match the script.
    assert (PAPER / "nonauthor-kit-multi.tex").read_text(encoding="utf-8") == snm.render_tex(saved)
    assert (KIT / "RESULTS_MULTI.md").read_text(encoding="utf-8") == snm.render_md(saved)
    assert "34/37 (91.9\\%; 78.7--97.2)" in (PAPER / "nonauthor-kit-multi.tex").read_text(encoding="utf-8")
    app = (PAPER / "110-appendix.tex").read_text(encoding="utf-8")
    assert "\\label{tab:nonauthor-kit-multi}" in app and "\\input{nonauthor-kit-multi.tex}" in app


if __name__ == "__main__":
    import unittest
    unittest.main()
