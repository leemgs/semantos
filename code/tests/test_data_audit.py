"""Tests for the Data & Artifact Card, manifest and offline dataset audit.

These tests pin the claims made in DATA_CARD.md: every released data file is in
data/MANIFEST_SHA256.csv with a matching SHA-256, byte size and row count; the
JSONL/CSV/JSON files are well formed with zero parse errors, zero NaN/Infinity
tokens and zero ragged CSV rows; the headline counts (8,000 wake-up events,
9,600 kernel events, 3,000 local operations, 250 main-audit calls / 249 valid,
97 claims / 41 misstated, 120 SQLite runs, reliance-power 5/10 non-estimable and
0% power at five seeds) match the committed files; the frozen 86-item
non-author kit has two returned responses from self-identified non-author
volunteers (three returned sheets for R1 and three for R2):
label-only prior join committed, blinded templates not committed); and the model
provenance is stated honestly (local GGUF weight SHA-256 hashes recorded, no
immutable provider snapshot). Every count is read from committed files only;
no observation is created, imputed or simulated.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import audit_semantos_data as audit  # noqa: E402


def _audit_doc() -> dict:
    return json.loads((ROOT / "data" / "dataset_audit.json").read_text(encoding="utf-8"))


def test_manifest_matches_committed_files_and_audit():
    files = audit.discover_data_files()
    manifest = audit.build_manifest()
    assert len(files) == len(manifest) == 290
    assert (ROOT / "data" / "MANIFEST_SHA256.csv").read_text(encoding="utf-8") == audit.render_manifest(manifest)
    audit_doc = audit.build_audit(manifest, audit.hygiene_audit(), ROOT)
    assert (ROOT / "data" / "dataset_audit.json").read_text(encoding="utf-8") == audit.render_json(audit_doc)
    for entry in manifest:
        path = ROOT / entry["path"]
        assert path.exists(), entry["path"]
        assert path.stat().st_size == entry["bytes"], entry["path"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"], entry["path"]
    # Private keys and internal worksheets are not part of the released dataset;
    # the second annotator's blind sheet is in the anonymous supplement but not
    # in this data manifest.
    assert "paper/annotation-round3/taskB-key.json" not in files
    assert "paper/claim-label-review.csv" not in files
    assert "paper/second-annotator-blind.csv" not in files


def test_hygiene_zero_errors():
    hygiene = audit.hygiene_audit()
    assert hygiene["files_scanned"] == 290
    assert hygiene["jsonl_parse_errors"] == 0
    assert hygiene["json_parse_errors"] == 0
    assert hygiene["nan_or_infinity_tokens"] == 0
    assert hygiene["nan_or_infinity_values"] == 0
    assert hygiene["ragged_csv_rows"] == 0
    assert hygiene["csv_decode_errors"] == 0


def test_audit_cli_check_passes():
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "audit_semantos_data.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert "data audit: OK" in result.stdout
    assert "returned responses to the 86-item kit (self-identified non-author) = 2 (86/86 items)" in result.stdout


def test_kernel_sqlite_and_optimizer_counts():
    c = _audit_doc()["corpora"]
    kc = c["kernel_controlled"]
    assert kc["wake_up_events"] == 8000
    assert kc["runs_total"] == 280
    assert kc["grid_runs"] == 200
    assert kc["staged_runs"] == 80
    assert kc["runs_by_role"] == {"calibration": 40, "retrieval": 40, "staged": 80, "test": 80, "train": 40}
    assert kc["events_by_role"] == {"calibration": 1600, "retrieval": 1600, "staged": 0, "test": 3200, "train": 1600}
    kl = c["kernel_local"]
    assert kl["wake_up_events"] == 9600
    assert kl["runs_total"] == 120
    assert c["local_baseline"]["operations"] == 3000
    sqlite = c["sqlite_domain"]
    assert sqlite["runs"] == 120
    assert sqlite["records"] == 65
    assert sqlite["valid_records"] == 57
    assert c["optimizer_baselines"]["runs_json_rows"] == 16000


def test_main_audit_and_claim_labels():
    c = _audit_doc()["corpora"]
    main = c["main_audit"]
    assert main["models"] == 10
    assert main["calls"] == 250
    assert main["valid_calls"] == 249
    assert main["records_total"] == 299
    assert main["record_status"] == {"failed": 1, "not_estimable": 25, "valid": 273}
    claims = c["claim_labels"]
    assert claims["claims"] == 97
    assert claims["misstated"] == 41
    assert claims["by_verdict"]["correct"] == 51
    assert claims["blind_annotators"]["second"]["misstated"] == 37
    assert claims["blind_annotators"]["third"]["misstated"] == 38
    assert claims["blind_annotators"]["fourth"]["misstated"] == 35


def test_blind_sheets_and_kit_returned_response():
    c = _audit_doc()["corpora"]
    sheets = c["blind_sheets"]
    assert sheets["variant_blind_60"] == {"rows": 60, "yes": 30}
    assert sheets["blind_extension_sheet1_taskB_and_unseen"]["rows"] == 65
    assert sheets["blind_extension_sheet2_reader_pairs"]["rows"] == 28
    assert sheets["round3_taskB_sqlite"]["rows"] == 27
    assert sheets["round3_taskA_claims_spans"]["rows"] == 119
    kit = c["human_eval_kit"]
    assert kit["items"] == 86
    assert kit["sheets"] == {"A_unseen38": 38, "B_taskB27": 27, "C_extra21": 21}
    assert kit["shuffle_seed"] == 20261223
    assert kit["responses_collected"] == 2
    assert kit["items_answered"] == 86
    assert kit["returned_sheets_in_repository"] == [
        "paper/annotation-nonauthor-kit/A_unseen38_returned.csv",
        "paper/annotation-nonauthor-kit/B_taskB27_returned.csv",
        "paper/annotation-nonauthor-kit/C_extra21_returned.csv",
    ]
    assert kit["returned_r2_sheets_in_repository"] == [
        "paper/annotation-nonauthor-kit/A_unseen38_returned_r2.csv",
        "paper/annotation-nonauthor-kit/B_taskB27_returned_r2.csv",
        "paper/annotation-nonauthor-kit/C_extra21_returned_r2.csv",
    ]
    assert kit["prior_labels_join_in_repository"] is True
    assert kit["blind_template_files_in_repository"] == []
    assert kit["validation_errors"] == 0
    assert kit["paper_appendix_states_single_return"] is True
    # The blinded kit templates are not in the repository; only the returned
    # sheets (byte-identical to the received files) and the label-only join.
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in {".git", "__pycache__", ".pytest_cache"}]
        for filename in filenames:
            assert not filename.endswith("_blind.csv"), filename
            assert not filename.endswith("_blind_kit.xlsx"), filename
            assert "KEY_DO_NOT_OPEN" not in filename, filename


def test_reliance_power_summary():
    rp = _audit_doc()["corpora"]["reliance_power"]
    assert rp["models"] == 10
    assert rp["models_non_estimable"] == 5
    assert rp["models_estimable"] == 5
    assert rp["seeds_total"] == 49
    assert rp["seeds_non_estimable"] == 25
    assert rp["seeds_estimable"] == 24
    assert rp["power_at_n5_all_zero"] is True
    assert rp["min_attainable_two_sided_p_at_n5"] == 0.0625
    assert rp["min_n_for_80pct_power"]["0.00"] == {
        "0.05": 157, "0.10": 78, "0.15": 52, "0.20": 39, "0.25": 31, "0.30": 25,
    }
    assert rp["min_n_for_80pct_power"]["0.10"] == {
        "0.05": 817, "0.10": 249, "0.15": 129, "0.20": 84, "0.25": 60, "0.30": 46,
    }
    assert rp["observed_estimable_summary"]["exact_two_sided_mcnemar_p"] == 0.0625
    assert rp["observed_estimable_summary"]["cited_only"] == 5
    assert rp["observed_estimable_summary"]["uncited_only"] == 0


def test_provenance_is_honest_about_snapshots():
    p = _audit_doc()["corpora"]["provenance"]
    runs = {r["run"]: r for r in p["main_audit_runs"]}
    local = [r for r in runs.values() if r["backend"] == "local-gguf"]
    hosted = [r for r in runs.values() if r["backend"] == "hosted-api"]
    assert len(local) == 4
    assert len(hosted) == 6
    assert all(r["immutable_weight_hash_recorded"] for r in local)
    assert all(r["weight_sha256"] for r in local)
    assert all(r["weight_sha256"] is None for r in hosted)
    assert all(not r["immutable_provider_snapshot_recorded"] for r in hosted)
    assert p["local_plan_count"] == 5
    assert p["hosted_plan_count"] == 8
    assert p["records_with_non_null_system_fingerprint"] == 83
    assert p["attribution_judges_with_pinned_revision"] == {"judges": 8, "all_have_revision": True}
    assert p["multi_shard_first_shard_is_manifest_sha256"] is True
    assert p["text_evidence_model_expansion"]["configured_models"] == 9
    assert p["crosscheck_judges"] == [
        "Gemini-3.5-Flash-Lite", "Gemini-3.1-Flash-Lite",
        "Nemotron-3.5-Lightning", "Nemotron-3-Nano-30B-A3B",
    ]


def test_data_card_states_key_facts():
    card = (ROOT / "DATA_CARD.md").read_text(encoding="utf-8")
    for phrase in (
        "8,000 wake-up events",
        "9,600",
        "3,000",
        "250 LLM calls",
        "41/97",
        "returned responses from self-identified non-author volunteers",
        "5 of 10",
        "no immutable provider snapshot",
    ):
        assert phrase in card, phrase
