#!/usr/bin/env python3
"""Offline dataset audit for the SemantOS release.

This script documents and verifies every data artifact released with the paper
(measurement logs, model-audit records, annotation sheets, derived summaries and
the human-evaluation protocol) without any network call, model call or paid API.
It is the executable companion of ``DATA_CARD.md``.

What it computes from the committed files only:

* ``data/MANIFEST_SHA256.csv`` - one row per released data file (JSONL, CSV,
  JSON array/object): path, group, format, row count, byte size, SHA-256.
* ``data/dataset_audit.json`` - totals, format-hygiene counters (JSONL parse
  errors, non-finite numeric tokens, ragged CSV rows), the headline corpus
  counts (8,000 wake-up events, 9,600 kernel events, 3,000 local operations,
  120 SQLite runs, 250 main-audit LLM calls / 249 valid, 97 audited claims,
  blind-sheet row counts), the status of the frozen 86-item non-author kit
  (two returned responses from self-identified non-author volunteers, 86/86
  items each; returned sheets and a
  label-only prior join committed, blinded templates not committed), the
  reliance-power summary (5/10 non-estimable, 0% power at five seeds) and the
  model/snapshot provenance (local GGUF SHA-256 hashes vs hosted API model ids
  with no immutable provider snapshot).

The script never invents, imputes or simulates an observation: every number is
read directly from a committed file and every derived count is a sum or a
counter over those files.

Usage::

    python3 scripts/audit_semantos_data.py --check   # verify manifest + audit
    python3 scripts/audit_semantos_data.py --write   # regenerate the two files
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import io
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MANIFEST_PATH = "data/MANIFEST_SHA256.csv"
AUDIT_PATH = "data/dataset_audit.json"

MANIFEST_COLUMNS = ("path", "group", "format", "rows", "bytes", "sha256")

# Directories whose .json/.jsonl/.csv files are released data artifacts.
DATA_ROOTS = (
    "code/evaluation/results",
    "paper/annotation-blind-extension",
    "paper/annotation-nonauthor-kit",
    "paper/annotation-round3",
    "paper/annotation-variant-blind",
    "paper/human-study",
)

# Additional released data files outside those directories.
EXTRA_FILES = (
    "paper/second-annotator-labels.csv",
    "paper/third-annotator-labels.csv",
    "paper/fourth-annotator-labels.csv",
)

# Private working files that are deliberately NOT part of the released dataset
# (excluded from the anonymous release by scripts/make_anonymous_release.py):
#   paper/annotation-round3/taskB-key.json  - row-to-model key of the blind sheet
#   paper/claim-label-review.csv            - internal review worksheet
#   code/legacy/**, archive/**, ppt/**      - earlier prototype / earlier venue
# The second annotator's blind sheet (paper/second-annotator-blind.csv) and
# written guidelines (paper/second-annotator-guidelines.md) are in the anonymous
# supplement; they are not in this data manifest.
PRIVATE_EXCLUDED = {
    "paper/annotation-round3/taskB-key.json",
    "paper/claim-label-review.csv",
}

# Ten main-audit model directories (four local GGUF, six hosted via OpenRouter).
MAIN_AUDIT_DIRS = (
    "model-audit-qwen2.5-7b",
    "model-audit-qwen2.5-14b",
    "model-audit-llama3.1-8b",
    "model-audit-phi-4",
    "model-audit-api-llama3.3-70b",
    "model-audit-api-qwen3-235b",
    "model-audit-api-deepseek-v3.2",
    "model-audit-api-nemotron3-ultra-550b",
    "model-audit-api-gemini-3.8-flash",
    "model-audit-api-gemini-3.1-pro",
)

# "Misstated" follows the paper's definition (claim_taxonomy.py): wrong,
# misattributed, overstated or wrong unit; "partly wrong" and unsupported
# priors are excluded.
MISSTATED_VERDICTS = {"wrong", "wrong attribution", "overstated", "wrong unit"}

# Directory -> high-level group used in the manifest and the card.
GROUP_BY_DIR = {
    "controlled-2026-09-26": "kernel-measurements",
    "kernel-local-2026-09-26": "kernel-measurements",
    "local-2026-09-26": "kernel-measurements",
    "domain-sqlite": "sqlite-measurements",
    "optimizer-baselines-2026-09-27": "optimizer-baselines",
    "model-audit-summary": "llm-audit",
    "model-audit-2026-09-26": "llm-audit",
    "prompt-robustness": "llm-reruns",
    "mitigation-baseline": "llm-reruns",
    "reasoning-models": "llm-reruns",
    "reliance-redesign": "llm-reruns",
    "evidence-instances": "llm-reruns",
    "assigned-choice": "llm-reruns",
    "text-evidence": "llm-reruns",
    "text-evidence-controls": "llm-reruns",
    "text-evidence-models": "llm-reruns",
    "text-evidence-nopref": "llm-reruns",
    "model-crosscheck": "llm-crosscheck",
    "verifier-gate": "gate-analysis",
    "verifier-gate-audit": "gate-analysis",
    "verifier-gate-heldout": "gate-analysis",
    "gate-modes": "gate-analysis",
    "gate-stress": "gate-analysis",
    "repair-consistency": "gate-analysis",
    "blind-extension": "human-analysis",
    "nonauthor-kit-returns": "human-analysis",
    "claim-rate-ci": "human-analysis",
    "reviewer-sensitivity": "human-analysis",
    "reliance-power": "human-analysis",
    "multiple-comparison": "human-analysis",
    "disagreement-audit": "human-analysis",
    "gate-baselines": "gate-analysis",
    "gate-paraphrase": "gate-analysis",
    "gate-domain-generalization": "gate-analysis",
    "gate-natural-doc-probe": "gate-analysis",
    "nonauthor-kit-multi": "human-analysis",
    "reasoning-audit": "llm-reruns",
    "reliance-cluster": "llm-reruns",
    "epsilon-regime": "llm-reruns",
    "scope-power": "llm-reruns",
    "rho-def": "llm-reruns",
    "label-denominator": "llm-audit",
    "r15-consistency": "llm-audit",
    "rule-ablation": "gate-analysis",
    "proxy-calibration": "human-analysis",
    "structural-robustness": "gate-analysis",
    "conflict-h2-explore": "sqlite-measurements",
    "conflict-phase1": "conflict-regime",
    "conflict-phase2": "conflict-regime",
    "conflict-models": "conflict-regime",
    "conflict-models-local": "conflict-regime",
    "conflict-models-kexaone": "conflict-regime",
    "reliance-family": "reliance-family",
    "reliance-family-kexaone-pilot": "reliance-family",
    "reliance-run-local": "reliance-family",
    "citation-cluster-ci": "human-analysis",
    "external-r8": "external-validation",
}


# --------------------------------------------------------------------------- #
# Discovery and file measurement
# --------------------------------------------------------------------------- #
def group_for(rel: str) -> str:
    """Return the group label of a released data file."""
    if rel.startswith("code/evaluation/results/"):
        directory = rel.split("/")[3]
        if directory.startswith("model-audit-"):
            return "llm-audit"
        if directory not in GROUP_BY_DIR:
            raise KeyError(f"unmapped result directory: {directory}")
        return GROUP_BY_DIR[directory]
    if rel.startswith("paper/annotation-") or rel in EXTRA_FILES:
        return "blind-sheets"
    if rel.startswith("paper/human-study/"):
        return "human-study"
    raise KeyError(f"unmapped data path: {rel}")


def discover_data_files(root: Path = ROOT) -> list[str]:
    """Return sorted repo-relative paths of the released data files."""
    found: set[str] = set()
    for data_root in DATA_ROOTS:
        base = root / data_root
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in {".json", ".jsonl", ".csv"}:
                continue
            rel = path.relative_to(root).as_posix()
            if rel in PRIVATE_EXCLUDED:
                continue
            found.add(rel)
    for rel in EXTRA_FILES:
        if (root / rel).is_file():
            found.add(rel)
    return sorted(found)


def _nonfinite_count(obj) -> int:
    """Count NaN/Infinity values in a parsed JSON value."""
    if isinstance(obj, float):
        return 0 if math.isfinite(obj) else 1
    if isinstance(obj, dict):
        return sum(_nonfinite_count(v) for v in obj.values())
    if isinstance(obj, list):
        return sum(_nonfinite_count(v) for v in obj)
    return 0


class _ParseCounter:
    """json.loads parse_constant hook that counts NaN/Infinity tokens."""

    def __init__(self):
        self.tokens = 0

    def __call__(self, token):  # token is 'NaN', 'Infinity' or '-Infinity'
        self.tokens += 1
        raise ValueError(f"non-finite token {token}")


def measure_file(path: Path) -> dict:
    """Return format, row count and hygiene counts for one data file."""
    out = {
        "format": "",
        "rows": None,
        "parse_errors": 0,
        "nonfinite_tokens": 0,
        "nonfinite_values": 0,
        "ragged_rows": 0,
        "decode_errors": 0,
    }
    if path.suffix == ".jsonl":
        out["format"] = "jsonl"
        rows = 0
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                if not line.strip():
                    continue
                rows += 1
                counter = _ParseCounter()
                try:
                    obj = json.loads(line, parse_constant=counter)
                except ValueError as exc:
                    if str(exc).startswith("non-finite token"):
                        out["nonfinite_tokens"] += counter.tokens
                    else:
                        out["parse_errors"] += 1
                    continue
                out["nonfinite_values"] += _nonfinite_count(obj)
        out["rows"] = rows
    elif path.suffix == ".json":
        counter = _ParseCounter()
        try:
            obj = json.loads(path.read_text(encoding="utf-8"), parse_constant=counter)
        except ValueError as exc:
            if str(exc).startswith("non-finite token"):
                out["nonfinite_tokens"] += counter.tokens
                out["format"] = "json-invalid"
                return out
            out["parse_errors"] += 1
            out["format"] = "json-invalid"
            return out
        out["nonfinite_values"] += _nonfinite_count(obj)
        if isinstance(obj, list):
            out["format"] = "json-array"
            out["rows"] = len(obj)
        else:
            out["format"] = "json-object"
            out["rows"] = None
    elif path.suffix == ".csv":
        out["format"] = "csv"
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as fh:
                records = list(csv.reader(fh))
        except UnicodeDecodeError:
            out["decode_errors"] += 1
            out["rows"] = 0
            return out
        if not records:
            out["rows"] = 0
            return out
        header_width = len(records[0])
        data = [r for r in records[1:] if len(r) > 0]
        out["rows"] = len(data)
        out["ragged_rows"] = sum(1 for r in data if len(r) != header_width)
    else:
        raise ValueError(f"unsupported data file: {path}")
    return out


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_manifest(root: Path = ROOT) -> list[dict]:
    """Build one manifest entry per released data file."""
    entries = []
    for rel in discover_data_files(root):
        path = root / rel
        meta = measure_file(path)
        entries.append(
            {
                "path": rel,
                "group": group_for(rel),
                "format": meta["format"],
                "rows": meta["rows"],
                "bytes": path.stat().st_size,
                "sha256": sha256_file(path),
            }
        )
    return entries


def render_manifest(entries: list[dict]) -> str:
    buf = io.StringIO(newline="")
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(MANIFEST_COLUMNS)
    for e in entries:
        writer.writerow(
            [
                e["path"],
                e["group"],
                e["format"],
                "" if e["rows"] is None else e["rows"],
                e["bytes"],
                e["sha256"],
            ]
        )
    return buf.getvalue()


def render_json(doc: dict) -> str:
    return json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=False) + "\n"


# --------------------------------------------------------------------------- #
# Hygiene audit (re-scans every data file)
# --------------------------------------------------------------------------- #
def hygiene_audit(root: Path = ROOT) -> dict:
    totals = {
        "files_scanned": 0,
        "jsonl_parse_errors": 0,
        "json_parse_errors": 0,
        "nan_or_infinity_tokens": 0,
        "nan_or_infinity_values": 0,
        "ragged_csv_rows": 0,
        "csv_decode_errors": 0,
        "jsonl_rows": 0,
        "csv_rows": 0,
        "json_array_rows": 0,
    }
    for rel in discover_data_files(root):
        meta = measure_file(root / rel)
        totals["files_scanned"] += 1
        if meta["format"] == "jsonl":
            totals["jsonl_parse_errors"] += meta["parse_errors"]
            totals["jsonl_rows"] += meta["rows"] or 0
        elif meta["format"].startswith("json"):
            totals["json_parse_errors"] += meta["parse_errors"]
            if meta["format"] == "json-array":
                totals["json_array_rows"] += meta["rows"] or 0
        elif meta["format"] == "csv":
            totals["csv_rows"] += meta["rows"] or 0
            totals["ragged_csv_rows"] += meta["ragged_rows"]
            totals["csv_decode_errors"] += meta["decode_errors"]
        totals["nan_or_infinity_tokens"] += meta["nonfinite_tokens"]
        totals["nan_or_infinity_values"] += meta["nonfinite_values"]
    return totals


# --------------------------------------------------------------------------- #
# Corpus-specific audits (read committed files only)
# --------------------------------------------------------------------------- #
def _jsonl(path: Path) -> list:
    with path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _csv_dicts(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _count_events(runs: list[dict], key: str = "events") -> tuple[int, dict]:
    by_role: dict[str, int] = collections.Counter()
    for run in runs:
        by_role[run.get("role", "?")] += len(run.get(key, []) or [])
    return sum(by_role.values()), dict(sorted(by_role.items()))


def _kernel_controlled(root: Path) -> dict:
    runs = _jsonl(root / "code/evaluation/results/controlled-2026-09-26/runs.jsonl")
    runs_by_role = collections.Counter(r.get("role") for r in runs)
    events, events_by_role = _count_events(runs)
    staged = runs_by_role.get("staged", 0)
    return {
        "runs_file": "code/evaluation/results/controlled-2026-09-26/runs.jsonl",
        "runs_total": len(runs),
        "grid_runs": len(runs) - staged,
        "staged_runs": staged,
        "wake_up_events": events,
        "runs_by_role": dict(sorted(runs_by_role.items())),
        "events_by_role": events_by_role,
    }


def _kernel_local(root: Path) -> dict:
    runs = _jsonl(root / "code/evaluation/results/kernel-local-2026-09-26/runs.jsonl")
    runs_by_role = collections.Counter(r.get("role") for r in runs)
    events, events_by_role = _count_events(runs)
    return {
        "runs_file": "code/evaluation/results/kernel-local-2026-09-26/runs.jsonl",
        "runs_total": len(runs),
        "wake_up_events": events,
        "runs_by_role": dict(sorted(runs_by_role.items())),
        "events_by_role": events_by_role,
    }


def _local_baseline(root: Path) -> dict:
    path = root / "code/evaluation/results/local-2026-09-26/operations.csv"
    rows = _csv_dicts(path)
    return {
        "operations_file": "code/evaluation/results/local-2026-09-26/operations.csv",
        "operations": len(rows),
    }


def _sqlite_domain(root: Path) -> dict:
    base = root / "code/evaluation/results/domain-sqlite"
    runs = _jsonl(base / "runs.jsonl")
    records = _jsonl(base / "records.jsonl")
    statuses = collections.Counter(r.get("status") for r in records)
    return {
        "runs": len(runs),
        "runs_by_role": dict(sorted(collections.Counter(r.get("role") for r in runs).items())),
        "records": len(records),
        "record_status": dict(sorted(statuses.items())),
        "valid_records": statuses.get("valid", 0),
    }


def _optimizer_baselines(root: Path) -> dict:
    rows = _json(root / "code/evaluation/results/optimizer-baselines-2026-09-27/runs.json")
    return {"runs_json_rows": len(rows)}


def _main_audit(root: Path) -> dict:
    summary = _json(root / "code/evaluation/results/model-audit-summary/summary.json")
    records_total = 0
    statuses: collections.Counter = collections.Counter()
    variants: collections.Counter = collections.Counter()
    for directory in MAIN_AUDIT_DIRS:
        recs = _json(root / f"code/evaluation/results/{directory}/records.json")
        records_total += len(recs)
        for rec in recs:
            statuses[rec.get("status")] += 1
            variants[rec.get("variant")] += 1
    return {
        "model_directories": list(MAIN_AUDIT_DIRS),
        "models": len(summary),
        "calls": sum(r["calls"] for r in summary),
        "valid_calls": sum(r["valid_calls"] for r in summary),
        "records_total": records_total,
        "record_status": dict(sorted(statuses.items())),
        "record_variants": dict(sorted(variants.items())),
    }


def _claim_labels(root: Path) -> dict:
    audit = _json(root / "code/evaluation/results/model-audit-summary/claim-audit.json")
    claims = audit["claims"]
    by_verdict = collections.Counter(c["verdict"] for c in claims)
    misstated = sum(v for k, v in by_verdict.items() if k in MISSTATED_VERDICTS)
    annotators = {}
    for name in ("second", "third", "fourth"):
        rows = _csv_dicts(root / f"paper/{name}-annotator-labels.csv")
        counts = collections.Counter(r["second_label"] for r in rows)
        annotators[name] = {
            "rows": len(rows),
            "misstated": sum(v for k, v in counts.items() if k in MISSTATED_VERDICTS),
        }
    return {
        "claims": len(claims),
        "by_verdict": dict(sorted(by_verdict.items())),
        "misstated_definition": sorted(MISSTATED_VERDICTS),
        "misstated": misstated,
        "label_provenance": "AI-drafted, verified by one author (no label changed)",
        "blind_annotators": annotators,
    }


def _blind_sheets(root: Path) -> dict:
    variant = _csv_dicts(root / "paper/annotation-variant-blind/variant-blind-60-completed.csv")
    variant_yes = sum(
        1 for r in variant if str(r.get("contains_misstatement", "")).strip().lower() == "yes"
    )
    ext1 = _csv_dicts(root / "paper/annotation-blind-extension/sheet1_oos_and_iaa_completed.csv")
    ext2 = _csv_dicts(root / "paper/annotation-blind-extension/sheet2_reader_eval_completed.csv")
    task_b = _csv_dicts(root / "paper/annotation-round3/taskB-sqlite.csv")
    task_a_claims = _csv_dicts(root / "paper/annotation-round3/taskA-claims.csv")
    task_a_expl = _csv_dicts(root / "paper/annotation-round3/taskA-explanations.csv")
    task_a_adj = _csv_dicts(root / "paper/annotation-round3/taskA-adjudication.csv")
    return {
        "variant_blind_60": {"rows": len(variant), "yes": variant_yes},
        "blind_extension_sheet1_taskB_and_unseen": {"rows": len(ext1)},
        "blind_extension_sheet2_reader_pairs": {"rows": len(ext2)},
        "round3_taskB_sqlite": {"rows": len(task_b)},
        "round3_taskA_claims_spans": {"rows": len(task_a_claims)},
        "round3_taskA_explanations": {"rows": len(task_a_expl)},
        "round3_taskA_adjudication": {"rows": len(task_a_adj)},
    }


def _human_eval_kit(root: Path) -> dict:
    sys.path.insert(0, str(root / "code/evaluation"))
    import human_eval_protocol as hep  # noqa: E402

    import os

    kit_dir = root / "paper/annotation-nonauthor-kit"
    returned = sorted(p.relative_to(root).as_posix() for p in kit_dir.glob("*_returned.csv")) if kit_dir.exists() else []
    returned_r2 = sorted(p.relative_to(root).as_posix() for p in kit_dir.glob("*_returned_r2.csv")) if kit_dir.exists() else []
    join = kit_dir / "nonauthor_kit_prior_labels.json"
    # The frozen blind templates (and the workbook mirror) stay out of the
    # repository: the deployed kit carried no key or prior label.  Only the
    # returned sheets and a label-only prior join are released.
    template_tokens = ("_blind.csv", "_blind_kit.xlsx", "KEY_DO_NOT_OPEN")
    template_files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in {".git", "__pycache__", ".pytest_cache"}]
        for filename in filenames:
            rel = Path(dirpath, filename).relative_to(root).as_posix()
            if any(tok in filename for tok in template_tokens) or "KEY_DO_NOT_OPEN" in rel:
                template_files.append(rel)
    summary_path = root / "code/evaluation/results/nonauthor-kit-returns/summary.json"
    summary = _json(summary_path) if summary_path.is_file() else None
    multi_path = root / "code/evaluation/results/nonauthor-kit-multi/summary.json"
    multi = _json(multi_path) if multi_path.is_file() else None
    appendix = (root / "paper/110-appendix.tex").read_text(encoding="utf-8")
    paper_states_single_return = "two returned responses from self-identified non-author volunteers" in appendix
    filled = 0
    if summary:
        comp = summary["validation"]["completion"]
        filled = sum(comp[sheet]["filled"][hep.SHEET_SPECS[sheet]["label_columns"][0]] for sheet in comp)
    return {
        "items": hep.KIT_TOTAL,
        "sheets": {name: spec["n"] for name, spec in hep.SHEET_SPECS.items()},
        "shuffle_seed": hep.SHUFFLE_SEED,
        "responses_collected": (multi or {}).get("respondents", (summary or {}).get("respondents", 0)),
        "items_answered": filled,
        "returned_sheets_in_repository": returned,
        "returned_r2_sheets_in_repository": returned_r2,
        "multi_summary_file": "code/evaluation/results/nonauthor-kit-multi/summary.json" if multi else None,
        "prior_labels_join_in_repository": join.is_file(),
        "blind_template_files_in_repository": template_files,
        "summary_file": "code/evaluation/results/nonauthor-kit-returns/summary.json",
        "validation_errors": (summary or {}).get("validation", {}).get("all_errors"),
        "paper_appendix_states_single_return": paper_states_single_return,
        "note": (
            "The frozen 86-item three-sheet blind kit is still stored locally by "
            "the authors and its blinded templates are not bundled in this "
            "repository (Appendix V lists their archival SHA-256 checksums). "
            "Two responses were returned from self-identified non-author volunteers "
            "(R1 on 2026-12-28, "
            "R2 on 2026-12-29; 86/86 items each); their six returned sheets are "
            "committed byte-identically with a label-only prior join under "
            "paper/annotation-nonauthor-kit/."
        ),
    }


def _reliance_power(root: Path) -> dict:
    s = _json(root / "code/evaluation/results/reliance-power/summary.json")
    p = s["power"]
    return {
        "models": s["design"]["models"],
        "models_non_estimable": s["design"]["models_non_estimable"],
        "models_estimable": s["design"]["models_estimable"],
        "seeds_total": s["design"]["seeds_total"],
        "seeds_non_estimable": s["design"]["seeds_non_estimable"],
        "seeds_estimable": s["design"]["seeds_estimable"],
        "power_at_n5_all_zero": all(
            v == 0.0 for row in p["power_at_current_n5"].values() for v in row.values()
        ),
        "min_attainable_two_sided_p_at_n5": p["min_attainable_two_sided_p_at_n5"],
        "min_n_for_80pct_power": p["min_n_for_80pct_power"],
        "observed_estimable_summary": {
            k: s["observed_estimable_summary"][k]
            for k in ("n", "cited_only", "uncited_only", "both", "neither", "exact_two_sided_mcnemar_p")
        },
    }


def _walk_fingerprints(obj, counter: dict) -> None:
    if isinstance(obj, dict):
        fp = obj.get("system_fingerprint")
        if isinstance(fp, str) and fp:
            counter["records_with_system_fingerprint"] += 1
        for value in obj.values():
            _walk_fingerprints(value, counter)
    elif isinstance(obj, list):
        for value in obj:
            _walk_fingerprints(value, counter)


def _provenance(root: Path) -> dict:
    """Model/snapshot provenance from plan.json and summary files only."""
    results = root / "code/evaluation/results"
    summary = _json(results / "model-audit-summary/summary.json")
    main_runs = []
    for run in summary:
        is_local = run.get("provider") is None
        main_runs.append(
            {
                "run": run["run"],
                "model": run["model"],
                "backend": "local-gguf" if is_local else "hosted-api",
                "provider": run.get("provider") or "llamacpp",
                "weight_sha256": run.get("sha256"),
                "n_shards": len(run.get("shards") or []),
                "runtime": run.get("runtime"),
                "reported_models": run.get("reported_models") or [],
                "routed_providers": run.get("routed_providers") or [],
                "system_fingerprints": run.get("fingerprints") or [],
                "immutable_weight_hash_recorded": bool(run.get("sha256")),
                "immutable_provider_snapshot_recorded": False,
            }
        )
    # Every committed plan.json: backend, model id, weight hash, provider.
    plans = []
    for plan_path in sorted(results.rglob("plan.json")):
        plan = _json(plan_path)
        manifest = plan.get("manifest") or {}
        rel = plan_path.parent.relative_to(root).as_posix()
        if "model" not in plan and "models" not in plan and plan.get("backend") is None:
            continue
        plans.append(
            {
                "dir": rel,
                "backend": plan.get("backend"),
                "model": plan.get("model"),
                "provider": manifest.get("provider"),
                "requested_model": manifest.get("requested_model"),
                "manifest_sha256": plan.get("manifest_sha256"),
            }
        )
    local_plans = [p for p in plans if p["backend"] == "llamacpp"]
    hosted_plans = [p for p in plans if p["backend"] == "api"]

    fp_counter = {"records_with_system_fingerprint": 0}
    for rel in discover_data_files(root):
        path = root / rel
        if rel.startswith("code/evaluation/results/") and path.suffix in {".json", ".jsonl"}:
            if path.suffix == ".json":
                _walk_fingerprints(_json(path), fp_counter)
            else:
                for rec in _jsonl(path):
                    _walk_fingerprints(rec, fp_counter)

    # Multi-shard GGUF note: does manifest.sha256 equal the first shard's digest?
    multi_shard_models = []
    multi_shard_first_digest_matches = True
    for plan_path in sorted(results.glob("model-audit-*/plan.json")):
        plan = _json(plan_path)
        manifest = plan.get("manifest") or {}
        shards = manifest.get("shards") or []
        if plan.get("backend") == "llamacpp" and len(shards) > 1:
            multi_shard_models.append(plan.get("model"))
            if manifest.get("sha256") != shards[0].get("sha256"):
                multi_shard_first_digest_matches = False

    # Model-id lists of the hosted rerun plans (same six OpenRouter models).
    rerun_plans = {}
    for rel in ("assigned-choice", "evidence-instances", "mitigation-baseline",
                "prompt-robustness", "reliance-redesign", "text-evidence",
                "text-evidence-controls", "text-evidence-nopref"):
        plan = _json(results / rel / "plan.json")
        rerun_plans[rel] = list(plan.get("models") or [])

    crosscheck = _json(results / "model-crosscheck/summary.json")
    judges = _json(results / "model-audit-summary/entailment-judge.json")["judges"]
    text_models = _json(results / "text-evidence-models/plan.json")["models"]
    text_excluded = _json(results / "text-evidence-models/summary.json").get("excluded_models", {})
    return {
        "main_audit_runs": main_runs,
        "local_plan_dirs": sorted(p["dir"] for p in local_plans),
        "hosted_plan_dirs": sorted(p["dir"] for p in hosted_plans),
        "local_plan_count": len(local_plans),
        "hosted_plan_count": len(hosted_plans),
        "multi_shard_gguf_models": multi_shard_models,
        "multi_shard_first_shard_is_manifest_sha256": multi_shard_first_digest_matches,
        "gguf_manifest_note": (
            "For multi-shard GGUF files, plan.json manifest.sha256 equals the "
            "SHA-256 of the first shard; each shard carries its own SHA-256 and "
            "byte size, and manifest.bytes is the sum of the shards."
        ),
        "rerun_plan_model_ids": rerun_plans,
        "crosscheck_judges": list(crosscheck.get("judges") or []),
        "hosted_snapshot_note": (
            "Hosted models are identified by the requested model-id string, the "
            "reported model and the per-call routed provider; no immutable "
            "provider snapshot ID or weights hash is recorded. system_fingerprint "
            "is recorded when the provider returned it and is null otherwise."
        ),
        "records_with_non_null_system_fingerprint": fp_counter["records_with_system_fingerprint"],
        "attribution_judges_with_pinned_revision": {
            "judges": len(judges),
            "all_have_revision": all(bool(j.get("revision")) for j in judges),
        },
        "text_evidence_model_expansion": {
            "configured_models": len(text_models),
            "providers": sorted({m["provider"] for m in text_models}),
            "excluded_models": text_excluded,
        },
    }


def build_audit(entries: list[dict], hygiene: dict, root: Path = ROOT) -> dict:
    groups: dict[str, dict] = collections.defaultdict(lambda: {"files": 0, "rows": 0, "bytes": 0})
    total_rows = 0
    total_bytes = 0
    for e in entries:
        g = groups[e["group"]]
        g["files"] += 1
        g["rows"] += e["rows"] or 0
        g["bytes"] += e["bytes"]
        total_rows += e["rows"] or 0
        total_bytes += e["bytes"]
    return {
        "schema": "semantos-dataset-audit/1",
        "generated_by": "scripts/audit_semantos_data.py --write",
        "scope": {
            "data_roots": list(DATA_ROOTS),
            "extra_files": list(EXTRA_FILES),
            "private_excluded": sorted(PRIVATE_EXCLUDED),
            "note": (
                "Sums and checks over the released data files only. The earlier "
                "prototype under code/legacy/, archive/, ppt/ and internal review "
                "worksheets are excluded from the anonymous release and from this "
                "audit."
            ),
        },
        "summary": {
            "files": len(entries),
            "total_rows": total_rows,
            "total_bytes": total_bytes,
            "groups": {g: {"files": v["files"], "rows": v["rows"], "bytes": v["bytes"]}
                       for g, v in sorted(groups.items())},
        },
        "hygiene": hygiene,
        "corpora": {
            "kernel_controlled": _kernel_controlled(root),
            "kernel_local": _kernel_local(root),
            "local_baseline": _local_baseline(root),
            "sqlite_domain": _sqlite_domain(root),
            "optimizer_baselines": _optimizer_baselines(root),
            "main_audit": _main_audit(root),
            "claim_labels": _claim_labels(root),
            "blind_sheets": _blind_sheets(root),
            "human_eval_kit": _human_eval_kit(root),
            "reliance_power": _reliance_power(root),
            "provenance": _provenance(root),
        },
    }


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def check(root: Path = ROOT) -> tuple[bool, str]:
    """Verify the committed manifest/audit against the files on disk."""
    entries = build_manifest(root)
    manifest_text = render_manifest(entries)
    hygiene = hygiene_audit(root)
    audit_doc = build_audit(entries, hygiene, root)
    audit_text = render_json(audit_doc)

    problems = []
    manifest_file = root / MANIFEST_PATH
    audit_file = root / AUDIT_PATH
    if not manifest_file.is_file():
        problems.append(f"missing {MANIFEST_PATH}")
    elif manifest_file.read_text(encoding="utf-8") != manifest_text:
        problems.append(f"{MANIFEST_PATH} differs from the files on disk (run --write)")
    if not audit_file.is_file():
        problems.append(f"missing {AUDIT_PATH}")
    elif audit_file.read_text(encoding="utf-8") != audit_text:
        problems.append(f"{AUDIT_PATH} differs from the files on disk (run --write)")

    for key in ("jsonl_parse_errors", "json_parse_errors", "nan_or_infinity_tokens",
                "nan_or_infinity_values", "ragged_csv_rows", "csv_decode_errors"):
        if hygiene[key] != 0:
            problems.append(f"hygiene.{key} = {hygiene[key]} (expected 0)")

    kit = audit_doc["corpora"]["human_eval_kit"]
    if len(kit["returned_sheets_in_repository"]) != 3:
        problems.append(f"86-item kit returned sheets in repository != 3: {kit['returned_sheets_in_repository']}")
    if len(kit.get("returned_r2_sheets_in_repository", [])) != 3:
        problems.append(f"86-item kit R2 returned sheets in repository != 3: {kit.get('returned_r2_sheets_in_repository')}")
    if not kit["prior_labels_join_in_repository"]:
        problems.append("86-item kit label-only prior join missing")
    if kit["blind_template_files_in_repository"]:
        problems.append(f"86-item kit blind template files found in repository: {kit['blind_template_files_in_repository']}")
    if kit["responses_collected"] != 2:
        problems.append("86-item kit responses_collected != 2")
    if kit["items_answered"] != kit["items"]:
        problems.append(f"86-item kit items_answered = {kit['items_answered']} (expected {kit['items']})")
    if kit["validation_errors"] != 0:
        problems.append(f"86-item kit validation_errors = {kit['validation_errors']} (expected 0)")
    if not kit["paper_appendix_states_single_return"]:
        problems.append("paper appendix does not state the two self-identified non-author kit responses")

    ok = not problems
    lines = []
    if ok:
        s = audit_doc["summary"]
        c = audit_doc["corpora"]
        lines.append("semantos data audit: OK")
        lines.append(
            f"  files={s['files']} rows={s['total_rows']} bytes={s['total_bytes']} "
            f"groups={len(s['groups'])}"
        )
        lines.append(
            "  hygiene: jsonl_parse_errors=0 json_parse_errors=0 "
            "nan_or_infinity_tokens=0 ragged_csv_rows=0"
        )
        lines.append(
            f"  wake-up events: controlled={c['kernel_controlled']['wake_up_events']} "
            f"kernel_local={c['kernel_local']['wake_up_events']} "
            f"local_operations={c['local_baseline']['operations']}"
        )
        lines.append(
            f"  main audit: models={c['main_audit']['models']} "
            f"calls={c['main_audit']['calls']} valid={c['main_audit']['valid_calls']} "
            f"claims={c['claim_labels']['claims']} misstated={c['claim_labels']['misstated']}"
        )
        lines.append(
            f"  reliance power: non_estimable={c['reliance_power']['models_non_estimable']}"
            f"/{c['reliance_power']['models']} power_at_n5_all_zero={c['reliance_power']['power_at_n5_all_zero']}"
        )
        lines.append(
            f"  returned responses to the 86-item kit (self-identified non-author) = {c['human_eval_kit']['responses_collected']} "
            f"({c['human_eval_kit']['items_answered']}/86 items)"
        )
    else:
        lines.append("semantos data audit: FAILED")
        lines.extend(f"  - {p}" for p in problems)
    return ok, "\n".join(lines) + "\n"


def write(root: Path = ROOT) -> None:
    entries = build_manifest(root)
    hygiene = hygiene_audit(root)
    audit_doc = build_audit(entries, hygiene, root)
    manifest_file = root / MANIFEST_PATH
    audit_file = root / AUDIT_PATH
    manifest_file.parent.mkdir(parents=True, exist_ok=True)
    manifest_file.write_text(render_manifest(entries), encoding="utf-8")
    audit_file.write_text(render_json(audit_doc), encoding="utf-8")
    print(f"wrote {MANIFEST_PATH} ({len(entries)} files) and {AUDIT_PATH}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="verify manifest and audit")
    group.add_argument("--write", action="store_true", help="regenerate manifest and audit")
    args = parser.parse_args(argv)
    if args.write:
        write()
        return 0
    ok, output = check()
    print(output, end="")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
