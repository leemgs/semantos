#!/usr/bin/env python3
"""Post-hoc, read-only sensitivity of the frozen ACL audit to reviewer concerns.

No model calls, new measurements, label edits, or imputation. The selectors are
specified solely on the frozen evidence; the already measured held-out blocks
are read only after those choices are fixed. This is a retrospective comparison,
not a new pre-registered or independent experiment.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

from claim_review_agreement import DIRS, LABELS, MISSTATED, cohen_kappa, fleiss_kappa
from conflict_probe import value_summary

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "code/evaluation/results"
OUTPUT = RESULTS / "reviewer-sensitivity/summary.json"
STALE_IDS = (48, 53)  # zero-based IDs of the documented stale source sentences


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def choose(scores):
    # Stable and independent of the held-out outcomes.
    return min(scores, key=lambda k: (scores[k], k))


def selector_sensitivity():
    lock_path = RESULTS / "conflict-phase1/probe_lock.json"
    lock = read_json(lock_path)
    evidence = lock["evidence"]
    require(lock["probe"] == "W100-j7", "unexpected locked probe")
    require(hashlib.sha256(json.dumps(evidence, sort_keys=True).encode()).hexdigest()
            == lock["evidence_sha256"], "frozen evidence hash mismatch")
    table_items = [i for i in evidence if i["kind"] == "table"]
    require(len(table_items) == 1, "one table required")
    table = table_items[0]["values"]
    configs = set(table)
    run_items = [i for i in evidence if i["kind"] == "retrieval"]
    require(len(run_items) == 32 and len({i["id"] for i in run_items}) == 32,
            "expected all 32 unique retrieval runs")
    by = collections.defaultdict(list)
    pairs = set()
    for item in run_items:
        c, b, v = item["config"], item["block"], item["p95_us"]
        require(c in configs and math.isfinite(v) and v > 0 and (b, c) not in pairs,
                "invalid retrieval grid")
        by[c].append(v)
        pairs.add((b, c))
    blocks = {b for b, c in pairs}
    require(len(configs) == 4 and len(blocks) == 8 and blocks == set(range(10)) - {7, 8}
            and pairs == {(b, c) for b in blocks for c in configs}, "unbalanced retrieval blocks")
    require(all(math.isfinite(v) and v > 0 for v in table.values()), "invalid table")
    means = {c: statistics.mean(by[c]) for c in sorted(configs)}
    medians = {c: statistics.median(by[c]) for c in sorted(configs)}
    upper = {c: means[c] + statistics.stdev(by[c]) / math.sqrt(len(by[c])) for c in sorted(configs)}
    pooled = {c: (sum(by[c]) + 2 * table[c]) / 10 for c in sorted(configs)}
    scores = {"table_only": table, "retrieval_mean": means, "retrieval_median": medians,
              "retrieval_mean_plus_standard_error": upper, "pooled_ten_block_mean": pooled}
    choices = {name: choose(s) for name, s in scores.items()}
    require(choices["table_only"] == lock["selector"], "table selector mismatch")

    # Only now read held-out outcomes. Validate against the committed checksums.
    phase = RESULTS / "conflict-phase2"
    hashes = read_json(phase / "SHA256SUMS.json")
    require(all(sha256(phase / f) == hashes[f] for f in ("runs.jsonl", "plan.json")),
            "held-out source hash mismatch")
    grid = collections.defaultdict(dict)
    for line in (phase / "runs.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["role"] != "test":
            continue
        b, c, v = row["block"], row["name"], row["p95_us"]
        require(c in configs and c not in grid[b] and math.isfinite(v) and v > 0,
                "invalid held-out grid")
        grid[b][c] = v
    require(len(grid) == 30 and all(set(d) == configs for d in grid.values()), "incomplete held-out grid")
    # The committed outcome summaries record the actual model choices; validate those
    # action counts against the model records in the original reproduction pipeline.
    # The model summary structures differ; inspect and read the raw saved full answers.
    def model_actions(path):
        records = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
        return collections.Counter(r["answer"]["config"] for r in records
                                   if r.get("variant") == "full" and r.get("status") == "valid")
    open_actions = model_actions(RESULTS / "conflict-models-local/records.jsonl")
    kexa_actions = model_actions(RESULTS / "conflict-models-kexaone/records.jsonl")
    require(open_actions == {"sync_off_wal": 15}, "open-weight choice discrepancy")
    require(kexa_actions == {"sync_normal_wal": 5}, "K-EXAONE choice discrepancy")
    model_choices = {"open_weight": next(iter(open_actions)), "kexaone": next(iter(kexa_actions))}
    heldout_means = {c: statistics.mean(d[c] for d in grid.values()) for c in sorted(configs)}
    fixed_oracle = choose(heldout_means)
    fixed_regrets = {rule: 100 * (heldout_means[sel] - heldout_means[fixed_oracle]) / heldout_means[sel]
                     for rule, sel in choices.items()}
    block_oracle_regrets = {rule: statistics.mean(100 * (d[sel] - min(d.values())) / d[sel]
                    for d in grid.values()) for rule, sel in choices.items()}
    values = {rule: {name: value_summary(a, sel, grid) for name, a in model_choices.items()}
              for rule, sel in choices.items()}
    return {"probe": lock["probe"], "scope": "post-hoc on frozen evidence and existing test blocks",
            "evidence_sha256": lock["evidence_sha256"], "heldout_sha256": hashes["runs.jsonl"],
            "retrieval_runs": len(run_items), "retrieval_blocks": len(blocks), "heldout_blocks": len(grid),
            "scores_p95_us": {rule: {c: round(v, 6) for c, v in scores[rule].items()} for rule in scores},
            "heldout_p95_means": {c: round(v, 6) for c, v in heldout_means.items()},
            "heldout_best_fixed_action": fixed_oracle,
            "fixed_action_regret_pct": {c: round(v, 6) for c, v in fixed_regrets.items()},
            "mean_block_oracle_regret_pct": {c: round(v, 6) for c, v in block_oracle_regrets.items()},
            "choices": choices, "model_full_answer_counts": {"open_weight": dict(open_actions), "kexaone": dict(kexa_actions)},
            "model_values_vs_selector": values}


def claim_sensitivity():
    audit_path = RESULTS / "model-audit-summary/claim-audit.json"
    claims = read_json(audit_path)["claims"]
    require(len(claims) == 97, "expected 97 audited claims")
    paths = [ROOT / "paper" / f"{s}-annotator-labels.csv" for s in ("second", "third", "fourth")]
    labels = [[c["verdict"] for c in claims]]
    for p in paths:
        with p.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        require(len(rows) == len(claims) and {int(r["id"]) for r in rows} == set(range(len(claims))), "annotator ID mismatch")
        require(all(r["claim"] == claims[int(r["id"])]["claim"] for r in rows), "claim text mismatch")
        row_labels = [r["second_label"].strip().lower() for r in sorted(rows, key=lambda r: int(r["id"]))]
        require(all(label in LABELS for label in row_labels), "invalid annotator label")
        labels.append(row_labels)
    majority = [sum(r[i] in MISSTATED for r in labels[1:]) >= 2 for i in range(len(claims))]
    def subset(ids):
        rows = [[r[i] for i in ids] for r in labels]
        return {"n": len(ids), "verified_misstated": sum(rows[0].count(x) for x in MISSTATED),
                "non_author_misstated": [sum(x in MISSTATED for x in row) for row in rows[1:]],
                "non_author_majority_misstated": sum(majority[i] for i in ids),
                "cohen_7": [round(cohen_kappa(rows[0], row)[1], 6) for row in rows[1:]],
                "cohen_binary": [round(cohen_kappa([x in MISSTATED for x in rows[0]], [x in MISSTATED for x in row])[1], 6) for row in rows[1:]],
                "fleiss_7_all_four": round(fleiss_kappa(list(zip(*rows))), 6),
                "fleiss_7_non_author": round(fleiss_kappa(list(zip(*rows[1:]))), 6),
                "fleiss_binary_all_four": round(fleiss_kappa([[x in MISSTATED for x in row] for row in zip(*rows)]), 6),
                "fleiss_binary_non_author": round(fleiss_kappa([[x in MISSTATED for x in row] for row in zip(*rows[1:])]), 6)}

    full_ids = [i for i, c in enumerate(claims) if c["variant"] == "full"]
    lengths = {}
    for m, d in DIRS.items():
        records = read_json(RESULTS / f"model-audit-{d}/records.json")
        rows = [r for r in records if r.get("variant") == "full" and r.get("status") == "valid"]
        require(len(rows) == 5, "full-context response denominator mismatch")
        lengths[m] = [len(r["answer"]["explanation"]) for r in rows]
    cap_models = {m for m, ls in lengths.items() if max(ls) <= 400}
    def aggregate(ids):
        by = {m: [i for i in ids if claims[i]["model"] == m] for m in DIRS}
        rows = {m: {"n": len(v), "verified": sum(labels[0][i] in MISSTATED for i in v),
                    "non_author_majority": sum(majority[i] for i in v)} for m, v in by.items() if v}
        return {"models": len(rows), "n": len(ids), "verified": sum(r["verified"] for r in rows.values()),
                "non_author_majority": sum(r["non_author_majority"] for r in rows.values()),
                "verified_equal_model_rate": round(statistics.mean(r["verified"]/r["n"] for r in rows.values()), 8),
                "non_author_majority_equal_model_rate": round(statistics.mean(r["non_author_majority"]/r["n"] for r in rows.values()), 8),
                "by_model": rows}
    return {"scope": "descriptive; existing claims only, no relabeling or text truncation",
            "source_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in [audit_path, *paths]},
            "all": subset(list(range(len(claims)))), "without_stale_source_ids": subset([i for i in range(len(claims)) if i not in STALE_IDS]),
            "excluded_claim_ids_zero_based": list(STALE_IDS),
            "full_context": aggregate(full_ids),
            "full_context_cap_compliant_models": aggregate([i for i in full_ids if claims[i]["model"] in cap_models]),
            "full_context_response_lengths": lengths,
            "cap_compliant_models": sorted(cap_models),
            "caveat": "model exclusion is a sensitivity check, not a matched-length rerun; reblind the two source rows prospectively"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = {"selector_sensitivity": selector_sensitivity(), "claim_sensitivity": claim_sensitivity()}
    text = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n"
    if args.check:
        require(OUTPUT.read_text() == text, "reviewer sensitivity summary is stale")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(text)
    print("Reviewer sensitivity: frozen evidence, test blocks, original human labels and summaries verified.")


if __name__ == "__main__":
    main()
