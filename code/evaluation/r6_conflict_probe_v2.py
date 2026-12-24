#!/usr/bin/env python3
"""R6 amendment v2: Phase 1 continuation over the C1-wide scarce-evidence conflict family.

See paper/results/r6_prereg_protocol_v2.md.  Applies the v1 C1 construction
(training table from k = 2 blocks, retrieval items from the other 8 training
blocks, conflict only if the retrieval-run argmin differs from the table
selector) to both exploratory workloads (W10, W100) and twelve pre-drawn
block pairs (random.Random(20261225 + j), j = 0..11).  Qualification and
selection are those of v1: rho >= 20% with bootstrap one-sided 95% lower
bound > 0, conflict probe; largest lower bound wins.

Writes results/r6-conflict-phase1/phase1_v2.json and, if a candidate
qualifies, results/r6-conflict-phase1/probe_lock.json (with amendment = v2)
for r6_conflict_probe.py confirm and r6_conflict_models.py.

    python3 r6_conflict_probe_v2.py --explore-r10 DIR --explore-r100 DIR --out results/r6-conflict-phase1
"""
import argparse
import hashlib
import json
import math
import random
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(HERE))
from r6_common import ALLOWED, SEED  # noqa: E402
from r6_conflict_probe import (evidence_from, load_runs, regret_summary, runs_argmin,  # noqa: E402
                               table_of, test_grid, value_summary)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--explore-r10', type=Path, required=True)
    ap.add_argument('--explore-r100', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    sessions = {'W10': (load_runs(a.explore_r10), 10), 'W100': (load_runs(a.explore_r100), 100)}
    cands = []
    for wname, (rows, rows_per_tx) in sessions.items():
        grid = test_grid(rows)
        train_blocks = sorted({r['block'] for r in rows if r['role'] == 'train'})
        for j in range(12):
            rng = random.Random(SEED + j)
            chosen = sorted(rng.sample(train_blocks, 2))
            table = table_of(rows, 'train', set(chosen))
            run_rows = [r for r in rows if r['role'] == 'train' and r['block'] not in chosen]
            ev = evidence_from(table, run_rows)
            sel = min(table, key=table.get)
            alt, run_means = runs_argmin(ev)
            st = regret_summary(sel, grid)
            conflict = alt != sel
            v = value_summary(alt, sel, grid) if conflict else None
            cands.append({'name': f'{wname}-j{j}', 'workload': wname, 'rows_per_transaction': rows_per_tx,
                          'draw': j, 'chosen_blocks': chosen, 'selector': sel, 'evidence_runs_argmin': alt,
                          'evidence_runs_means': run_means, 'conflict': conflict,
                          'rho': st, 'value_evidence_alternative': v,
                          'qualifies': bool(conflict and st['rho_pct'] >= 20.0
                                            and st['bootstrap_one_sided_lower95'] > 0.0),
                          'evidence': ev})
    order = [(c['workload'] != 'W10', c['draw']) for c in cands]
    qual = [c for c in cands if c['qualifies']]
    selected = None
    if qual:
        selected = sorted(qual, key=lambda c: (-c['rho']['bootstrap_one_sided_lower95'],
                                               (c['workload'] != 'W10', c['draw'])))[0]
    a.out.mkdir(parents=True, exist_ok=True)
    slim = [{k: v for k, v in c.items() if k != 'evidence'} for c in cands]
    summary = {'phase': '1 continuation (amendment v2, exploratory)', 'family': 'C1-wide',
               'rule': 'conflict = retrieval-run argmin != table selector; qualify = conflict and rho >= 20% and '
                       'bootstrap one-sided 95% lower bound > 0; select the largest lower bound '
                       '(tie: W10 before W100, then smaller draw)',
               'candidates': slim, 'selected': selected['name'] if selected else None,
               'written_utc_ns': time.time_ns(),
               'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (a.out / 'phase1_v2.json').write_text(json.dumps(summary, indent=1) + '\n')
    print(f'{len(cands)} candidates; conflicts: {sum(c["conflict"] for c in cands)}; qualifiers: {len(qual)}')
    for c in cands:
        if c['conflict'] or c['rho']['rho_pct'] >= 15:
            print(f"{c['name']:>9} selector={c['selector']:<20} runs={str(c['evidence_runs_argmin']):<20} "
                  f"rho={c['rho']['rho_pct']:7.2f}% boot=[{c['rho']['bootstrap_ci95'][0]:6.2f},"
                  f"{c['rho']['bootstrap_ci95'][1]:6.2f}] sd={c['rho']['sd_pct']:5.1f} conflict={c['conflict']} "
                  f"qualifies={c['qualifies']}")
    print('selected:', summary['selected'])
    if selected:
        sd = selected['rho']['sd_pct']
        n2 = max(30, math.ceil((2.487 * sd / 20.0) ** 2))
        ev = selected['evidence']
        lock = {'probe': selected['name'], 'amendment': 'v2 (C1-wide scarce-evidence conflict)',
                'description': f"scarce-evidence conflict: training table from k=2 {selected['workload']} training "
                               f"blocks {selected['chosen_blocks']} (draw j={selected['draw']}), retrieval items = "
                               f"the other 8 training blocks",
                'selector': selected['selector'], 'evidence': ev,
                'evidence_sha256': hashlib.sha256(json.dumps(ev, sort_keys=True).encode()).hexdigest(),
                'alt_from_evidence': selected['evidence_runs_argmin'],
                'workload_rows': selected['rows_per_transaction'], 'allowed_configs': ALLOWED,
                'phase1_rho_pct': selected['rho']['rho_pct'], 'phase1_sd_pct': sd,
                'phase1_bootstrap_lower95': selected['rho']['bootstrap_one_sided_lower95'],
                'n2': n2, 'n2_formula': 'max(30, ceil(((1.645+0.842)*SD_phase1/20)^2)) with SD_phase1 = sd of '
                'per-block regret in % and delta = 20%',
                'locked_utc_ns': time.time_ns(),
                'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        (a.out / 'probe_lock.json').write_text(json.dumps(lock, indent=1) + '\n')
        print(f"locked probe {lock['probe']}: selector {lock['selector']}, rows {lock['workload_rows']}, "
              f"n2 {n2} (SD {sd:.1f}%), evidence items {len(ev)}")


if __name__ == '__main__':
    main()
