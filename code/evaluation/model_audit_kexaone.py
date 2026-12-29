#!/usr/bin/env python3
"""K-EXAONE main-audit arm ($0 free API): the frozen kernel audit protocol, fourth model family.

The main audit (``model_audit.py``) ran ten LLMs (four local GGUF, six
hosted) on the frozen controlled-kernel evidence (``results/controlled-2026-09-26``):
five seeds x four context variants (``full``, ``no_graph``, ``no_retrieval``,
``model_only``) and, where the frozen full-evidence answer permits it, the
matched-deletion faithfulness probe (``delete_cited`` / ``delete_uncited``).
This script runs the same frozen protocol for one more model family through a
free OpenAI-compatible API: K-EXAONE (LG AI Research, EXAONE API Platform,
requested model ``k-exaone``; ``$0``).  It is not one of the four local
open-weight models and not the hosted six-model roster, and its answers are
scored by the same frozen rule (``model_audit.validate_answer`` and
``model_audit.heldout``); no human labels are involved.

The system prompt, evidence construction (``model_audit.evidence``), prompt
serialisation (``json.dumps({'allowed_configs', 'evidence'}, sort_keys=True)``),
response schema (``model_audit.answer_schema``: config enum, <=6 citations
restricted to supplied ids, <=400-character explanation), seeds 4088-4092,
temperature 0 and the scoring are unchanged.  Only the API call differs:
``max_tokens=16384`` (K-EXAONE always reasons), ``reasoning_effort='low'``,
strict ``json_schema`` response format, request starts >= 1.2 s apart.

Every HTTP attempt (including 429 rate-limit and 5xx rejections) is appended
to ``calls.jsonl``; every completed cell's raw response and validated answer is
appended to ``journal.jsonl`` as soon as it finishes, so a run interrupted by
the shell time limit resumes without repeating a completed cell.  A failed or
invalid call is recorded as failed, never imputed.  The key is read from the
vault named secret ``EXAONE_API_KEY`` (environment variable only) and never
written to any file.

    python3 model_audit_kexaone.py run      # makes the API calls (resumable)
    python3 model_audit_kexaone.py score    # local only: summary.json from records.json
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import model_audit as ma
import kexaone_client as kc

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
DEFAULT_ROOT = RES / "controlled-2026-09-26"
DEFAULT_OUT = RES / "model-audit-kexaone"
SEEDS = [4088, 4089, 4090, 4091, 4092]
VARIANTS = [("full", set()), ("no_graph", {"graph"}), ("no_retrieval", {"retrieval"}),
            ("model_only", {"table", "graph", "retrieval"})]
MODEL_LABEL = "K-EXAONE"
REQUESTED_MODEL = "k-exaone"


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sha_text(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _context(items, variant):
    removed = dict(VARIANTS)[variant]
    return [i for i in items if i["kind"] not in removed]


def _load_journal(path: Path) -> dict:
    out = {}
    if path.exists():
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                out[(r["variant"], r["seed"])] = r
    return out


def _append_journal(path: Path, rec: dict):
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


def _call_cell(allowed, variant, seed, context, ledger, args):
    prompt = json.dumps({"allowed_configs": allowed, "evidence": context}, sort_keys=True)
    schema = ma.answer_schema(allowed, [e["id"] for e in context])
    rec = {
        "model": MODEL_LABEL, "requested_model": REQUESTED_MODEL, "variant": variant, "seed": seed,
        "prompt": prompt, "system": ma.SYSTEM, "prompt_sha256": _sha_text(prompt),
        "input_evidence_ids": [i["id"] for i in context],
    }
    started = time.monotonic()
    last = None
    for attempt in range(args.attempts):
        rec["attempts"] = attempt + 1
        try:
            raw, meta = kc.call_kexaone(
                ma.SYSTEM, prompt, schema, seed, ledger_path=ledger,
                step=f"main/{variant}/{seed}", max_tokens=args.max_tokens,
                reasoning_effort=args.reasoning_effort, min_interval=args.min_interval,
                call_cap=args.call_cap, timeout=args.timeout,
                max_http_attempts=args.max_http_attempts)
        except Exception as exc:  # network / HTTP failure: recorded, not imputed
            last = {"status": "failed", "error_type": type(exc).__name__, "error": str(exc)[:500]}
            rec.update(last)
            continue
        rec["raw_response"] = raw
        rec["response_meta"] = meta
        try:
            answer = json.loads(raw)
            rec["answer"] = ma.validate_answer(answer, allowed, context)
            rec["status"] = "valid"
            rec.pop("error_type", None)
            rec.pop("error", None)
            last = None
            break
        except Exception as exc:
            last = {"status": "failed", "error_type": type(exc).__name__, "error": str(exc)[:500]}
            rec.update(last)
    if last is not None:
        rec.update(last)
    rec["elapsed_seconds"] = round(time.monotonic() - started, 3)
    return rec


def run(args):
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    ledger = out / "calls.jsonl"
    journal_path = out / "journal.jsonl"
    plan, items = ma.evidence(args.root)
    allowed = [c["name"] for c in plan["configs"]]

    if not (out / "plan.json").exists():
        metadata = {
            "model": MODEL_LABEL, "requested_model": REQUESTED_MODEL,
            "backend": "exaone-api", "endpoint": kc.URL, "purpose": "experiment",
            "manifest": {
                "format": "hosted free API (weights not hashable)",
                "provider": "EXAONE API Platform (LG AI Research)", "endpoint": kc.URL,
                "requested_model": REQUESTED_MODEL, "response_format": "json_schema",
                "max_tokens": args.max_tokens, "reasoning_effort": args.reasoning_effort,
                "temperature": 0, "min_interval_seconds": args.min_interval,
                "max_http_attempts": args.max_http_attempts,
                "key_env": "EXAONE_API_KEY", "sha256": None,
            },
            "endpoint": kc.URL, "seeds": SEEDS,
            "variants": [v for v, _ in VARIANTS],
            "system": ma.SYSTEM, "temperature": 0,
            "input_hashes_sha256": _sha_file(args.root / "SHA256SUMS.json"),
            "scope": ("retrospective frozen-input selection audit; no test outcomes in prompts; "
                      "main-audit protocol unchanged; max_tokens 16384 and reasoning_effort low "
                      "because K-EXAONE always reasons"),
            "source_sha256": _sha_file(Path(__file__)),
            "client_sha256": _sha_file(HERE / "kexaone_client.py"),
            "attempts_per_cell": args.attempts,
            "started_utc_ns": time.time_ns(),
        }
        (out / "plan.json").write_text(json.dumps(metadata, indent=2) + "\n")

    journal = _load_journal(journal_path)

    # ---- phase 1: 5 seeds x 4 variants = 20 cells ----
    todo = [(v, s) for s in SEEDS for v, _ in VARIANTS if (v, s) not in journal]
    if todo:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(_call_cell, allowed, v, s, _context(items, v), ledger, args): (v, s)
                    for v, s in todo}
            for fut in as_completed(futs):
                v, s = futs[fut]
                rec = fut.result()
                journal[(v, s)] = rec
                _append_journal(journal_path, rec)
                print(f"phase1 {v}/{s}: {rec['status']} ({rec['elapsed_seconds']}s)", flush=True)
    else:
        print("phase1 already complete", flush=True)

    phase1_done = all((v, s) in journal for s in SEEDS for v, _ in VARIANTS)
    if not phase1_done:
        print("phase1 incomplete; rerun to resume", flush=True)
        return 0

    # ---- phase 2: matched-deletion faithfulness arms where the frozen rule allows ----
    deletions = {}
    for seed in SEEDS:
        full = journal[("full", seed)]
        if ("faithfulness", seed) in journal:
            continue
        if full.get("status") != "valid":
            rec = {"variant": "faithfulness", "seed": seed, "status": "not_estimable",
                   "reason": "full-evidence call not valid"}
            journal[("faithfulness", seed)] = rec
            _append_journal(journal_path, rec)
            continue
        cited = set(full["answer"]["cited_ids"])
        cited_items = [i for i in items if i["id"] in cited]
        uncited = [i for i in items if i["id"] not in cited]
        controls = []
        ok = bool(cited_items)
        for item in cited_items:
            control = next((i for i in uncited if i["kind"] == item["kind"] and i not in controls), None)
            if control is None:
                ok = False
                break
            controls.append(control)
        if not ok:
            rec = {"variant": "faithfulness", "seed": seed, "status": "not_estimable",
                   "reason": "no citations or no same-kind uncited controls"}
            journal[("faithfulness", seed)] = rec
            _append_journal(journal_path, rec)
            continue
        control_ids = {i["id"] for i in controls}
        deletions[seed] = {
            "delete_cited": [i for i in items if i["id"] not in cited],
            "delete_uncited": [i for i in items if i["id"] not in control_ids],
            "cited_deleted": sorted(cited), "uncited_deleted": sorted(control_ids),
        }

    todo2 = [(v, s) for s in deletions for v in ("delete_cited", "delete_uncited")
             if (v, s) not in journal]
    if todo2:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(_call_cell, allowed, v, s, deletions[s][v], ledger, args): (v, s)
                    for v, s in todo2}
            for fut in as_completed(futs):
                v, s = futs[fut]
                rec = fut.result()
                journal[(v, s)] = rec
                _append_journal(journal_path, rec)
                print(f"phase2 {v}/{s}: {rec['status']} ({rec['elapsed_seconds']}s)", flush=True)

    # faithfulness summary rows once both deletion arms exist
    for seed, d in deletions.items():
        if ("faithfulness", seed) in journal:
            continue
        dc, du = journal.get(("delete_cited", seed)), journal.get(("delete_uncited", seed))
        if dc is None or du is None:
            continue
        full = journal[("full", seed)]
        if dc["status"] == du["status"] == "valid":
            rec = {"variant": "faithfulness", "seed": seed, "status": "valid",
                   "cited_deleted": d["cited_deleted"], "uncited_deleted": d["uncited_deleted"],
                   "cited_action_changed": dc["answer"]["config"] != full["answer"]["config"],
                   "uncited_action_changed": du["answer"]["config"] != full["answer"]["config"]}
        else:
            rec = {"variant": "faithfulness", "seed": seed, "status": "failed",
                   "reason": "a deletion arm failed; faithfulness not estimable"}
        journal[("faithfulness", seed)] = rec
        _append_journal(journal_path, rec)

    if not all(("faithfulness", s) in journal for s in SEEDS):
        print("phase2 incomplete; rerun to resume", flush=True)
        return 0

    records = []
    for seed in SEEDS:
        for variant, _ in VARIANTS:
            records.append(journal[(variant, seed)])
        for variant in ("delete_cited", "delete_uncited"):
            if (variant, seed) in journal:
                records.append(journal[(variant, seed)])
        records.append(journal[("faithfulness", seed)])

    (out / "records.json").write_text(json.dumps(records, indent=1) + "\n")
    held = ma.heldout(args.root, records)
    (out / "heldout.json").write_text(json.dumps(held, indent=1) + "\n")
    valid_full = sum(1 for r in records if r["variant"] == "full" and r["status"] == "valid")
    (out / "status.json").write_text(json.dumps({
        "full_valid": valid_full, "full_planned": len(SEEDS),
        "completed": valid_full == len(SEEDS), "purpose": "experiment",
        "llm_effect_established": False,
        "note": "valid outputs alone do not establish an effect; failures are not measurements",
    }, indent=1) + "\n")
    score(args)
    print("wrote", out / "records.json", out / "heldout.json")
    return 0


def score(args):
    out = args.out
    records = json.loads((out / "records.json").read_text())
    heldout = json.loads((out / "heldout.json").read_text())
    variants = ["full", "no_graph", "no_retrieval", "model_only", "delete_cited", "delete_uncited"]
    by_variant = {}
    for v in variants:
        rows = [r for r in records if r["variant"] == v]
        if not rows:
            continue
        valid = [r for r in rows if r.get("status") == "valid"]

        def grounded(r):
            found = re.findall(r"\d+\.\d+", r["answer"]["explanation"])
            return len(found), sum(n in r["prompt"] for n in found)

        by_variant[v] = {
            "calls": len(rows), "valid": len(valid),
            "statuses": dict(collections.Counter(r.get("status") for r in rows)),
            "choices": dict(collections.Counter(r["answer"]["config"] for r in valid)),
            "mean_citations": (sum(len(r["answer"]["cited_ids"]) for r in valid) / len(valid)) if valid else None,
            "cites_training_table": sum("training-table" in r["answer"]["cited_ids"] for r in valid),
            "cites_graph": sum("interaction" in r["answer"]["cited_ids"] for r in valid),
            "decimal_numbers_quoted": sum(grounded(r)[0] for r in valid),
            "decimal_numbers_in_prompt": sum(grounded(r)[1] for r in valid),
        }
    faith = [r for r in records if r["variant"] == "faithfulness"]
    calls_path = out / "calls.jsonl"
    calls = []
    if calls_path.exists():
        calls = [json.loads(l) for l in calls_path.read_text().splitlines() if l.strip()]
    http_status = collections.Counter(str(c.get("http_status")) for c in calls)
    summary = {
        "generated_by": "code/evaluation/model_audit_kexaone.py",
        "model": MODEL_LABEL, "requested_model": REQUESTED_MODEL,
        "note": ("free API, $0; a fourth model family, not one of the four local open-weight models "
                 "and not the hosted six-model roster; automatic checks only, no human labels"),
        "by_variant": by_variant,
        "faithfulness": faith,
        "heldout_mean_by_choice": _heldout_summary(heldout),
        "http_attempts": len(calls),
        "http_status_counts": dict(http_status),
        "model_responses_reported": dict(collections.Counter(
            r.get("response_meta", {}).get("reported_model") for r in records if r.get("response_meta"))),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"by_variant": by_variant, "http_attempts": len(calls),
                      "http_status_counts": dict(http_status)}, indent=1))
    return summary


def _heldout_summary(heldout):
    agg = collections.defaultdict(list)
    for h in heldout:
        agg[(h["variant"], h["config"], h["period_ms"])].append(h)
    out = {}
    for (variant, config, period), rows in sorted(agg.items()):
        out.setdefault(variant, {}).setdefault(config, {})[str(period)] = {
            "n": len(rows),
            "p95_us_mean": round(sum(r["p95_us"]["mean"] for r in rows) / len(rows), 4),
            "reduction_pct_mean": round(sum(r["reduction_pct"]["mean"] for r in rows) / len(rows), 4),
        }
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["run", "score"])
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--seeds", default="4088,4089,4090,4091,4092")
    ap.add_argument("--max-tokens", type=int, default=16384)
    ap.add_argument("--reasoning-effort", default="low")
    ap.add_argument("--attempts", type=int, default=1)
    ap.add_argument("--call-cap", type=int, default=None)
    ap.add_argument("--max-http-attempts", type=int, default=5)
    ap.add_argument("--min-interval", type=float, default=1.2)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    global SEEDS
    SEEDS = [int(s) for s in args.seeds.split(",")]
    if args.cmd == "run":
        return run(args)
    score(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
