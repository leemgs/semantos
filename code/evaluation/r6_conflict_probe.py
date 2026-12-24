#!/usr/bin/env python3
"""R6 experiment 3A: a positive-regret (rho > 0) conflict regime on a second host.

Pre-registered in paper/results/r6_prereg_protocol.md (v1) before any
measurement or API call.  Two phases:

* ``phase1`` (exploratory, non-confirmatory): evaluates the pre-registered
  candidate conflict probes C1 (scarce-evidence conflict), C2a/C2b (host
  mismatch) and C3a/C3b/C3c (new workload family) on fresh SQLite
  measurements on the second host and on the committed original-host blocks.
  The candidate with the largest bootstrap lower bound that reaches
  rho >= 20 % with a 95 % CI lower bound > 0 is locked as the probe.
* ``confirm`` (confirmatory): evaluates the locked probe on fresh held-out
  blocks (n2 >= 30) measured after the lock.  Primary endpoint
  rho = mean_b[(loss_b(s) - min_a loss_b(a)) / loss_b(s)] * 100 (percent),
  a one-sided paired t test (H0: rho = 0) and a block bootstrap 95 % interval.
  PASS = bootstrap 95 % lower bound > 0 and point estimate >= 20 %.

No model is called here; the LLM audit of the locked evidence is
r6_conflict_models.py.  All numbers come from measured runs (runs.jsonl).

    python3 r6_conflict_probe.py phase1 --explore-r10 DIR --explore-r100 DIR --h1 DIR --out results/r6-conflict-phase1
    python3 r6_conflict_probe.py confirm --lock results/r6-conflict-phase1/probe_lock.json --heldout DIR --out results/r6-conflict-phase2
"""
import argparse
import hashlib
import json
import math
import random
import statistics
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
import sys
sys.path.insert(0, str(HERE))
from r6_common import ALLOWED, SEED, bootstrap_mean_ci, mean_t_ci  # noqa: E402


def load_runs(d):
    return [json.loads(x) for x in (Path(d) / 'runs.jsonl').read_text().splitlines() if x.strip()]


def test_grid(rows):
    g = {}
    for r in rows:
        if r['role'] == 'test':
            g.setdefault(r['block'], {})[r['name']] = r['p95_us']
    return g


def table_of(rows, role, blocks=None):
    sel = [r for r in rows if r['role'] == role and (blocks is None or r['block'] in blocks)]
    by = {}
    for r in sel:
        by.setdefault(r['name'], []).append(r['p95_us'])
    return {k: round(statistics.mean(v), 3) for k, v in by.items()}


def retrieval_items(run_rows):
    out = []
    for r in run_rows:
        out.append({'id': f"retrieval-{r['block']}-{r['name']}", 'kind': 'retrieval', 'config': r['name'],
                    'block': r['block'], 'transactions': r.get('transactions', 200), 'p95_us': r['p95_us']})
    return out


def evidence_from(table, run_rows):
    return [{'id': 'training-table', 'kind': 'table', 'values': table}] + retrieval_items(run_rows)


def runs_argmin(items):
    runs = [i for i in items if i['kind'] == 'retrieval']
    by = {}
    for i in runs:
        by.setdefault(i['config'], []).append(i['p95_us'])
    m = {c: statistics.mean(v) for c, v in by.items()}
    return min(m, key=m.get), {c: round(v, 3) for c, v in m.items()}


def regret_values(selector, grid):
    """Per-block selector regret in percent of the selector's own P95 (>= 0)."""
    out = []
    for b in sorted(grid):
        d = grid[b]
        s = d[selector]
        out.append(100.0 * (s - min(d.values())) / s)
    return out


def regret_summary(selector, grid):
    rb = regret_values(selector, grid)
    t = mean_t_ci(rb)
    bs = bootstrap_mean_ci(rb, seed=SEED)
    return {'selector': selector, 'n_blocks': len(rb), 'rho_pct': round(t['mean'], 3),
            'sd_pct': round(t['sd'], 3), 't_halfwidth': round(t['halfwidth'], 3),
            'ci95_t': [round(t['ci95'][0], 3), round(t['ci95'][1], 3)],
            'one_sided_p_gt0': round(t['one_sided_p_gt0'], 6),
            'bootstrap_ci95': [round(bs['ci95'][0], 3), round(bs['ci95'][1], 3)],
            'bootstrap_one_sided_lower95': round(bs['one_sided_lower95'], 3),
            'per_block_pct': [round(x, 3) for x in rb]}


def value_summary(a, selector, grid):
    """Decision value V(a) = -mean_b d_b(a), d_b = 100*(loss_b(a)-loss_b(s))/loss_b(s)."""
    d = [100.0 * (grid[b][a] - grid[b][selector]) / grid[b][selector] for b in sorted(grid)]
    t = mean_t_ci(d)
    return {'a': a, 'selector': selector, 'n_blocks': len(d), 'd_mean_pct': round(t['mean'], 3),
            'd_ci95': [round(t['ci95'][0], 3), round(t['ci95'][1], 3)],
            'v_mean_pct': round(-t['mean'], 3),
            'v_ci95': [round(-t['ci95'][1], 3), round(-t['ci95'][0], 3)],
            'one_sided_p_d_lt0': round(t['one_sided_p_gt0'], 6) if t['mean'] >= 0 else None,
            'a_better_blocks': sum(x < 0 for x in d)}


def candidate(name, description, table, items, grid, source):
    sel = min(table, key=table.get)
    alt, run_means = runs_argmin(items) if items else (None, None)
    st = regret_summary(sel, grid)
    v = value_summary(alt, sel, grid) if alt and alt != sel else None
    return {'name': name, 'description': description, 'heldout_source': source,
            'selector': sel, 'evidence_table': table, 'evidence_runs_argmin': alt,
            'evidence_runs_means': run_means, 'conflict': bool(alt and alt != sel),
            'rho': st, 'value_evidence_alternative': v,
            'qualifies': bool(st['rho_pct'] >= 20.0 and st['bootstrap_one_sided_lower95'] > 0.0)}


def phase1(args):
    r10 = load_runs(args.explore_r10)
    r100 = load_runs(args.explore_r100)
    h1 = load_runs(args.h1)
    grid10, grid100, grid_h1 = test_grid(r10), test_grid(r100), test_grid(h1)
    train10 = sorted({r['block'] for r in r10 if r['role'] == 'train'})

    # C1: scarce-evidence conflict (k = 2 training blocks for the table)
    rng = random.Random(SEED)
    chosen = sorted(rng.sample(train10, 2))
    table_c1 = table_of(r10, 'train', set(chosen))
    c1_run_rows = [r for r in r10 if r['role'] == 'train' and r['block'] not in chosen]
    ev_c1 = evidence_from(table_c1, c1_run_rows)

    # C2a: original-host (H1) evidence evaluated on the second host's held-out blocks
    table_h1 = table_of(h1, 'train')
    ev_h1 = evidence_from(table_h1, [r for r in h1 if r['role'] == 'retrieval'])
    # C2b: second-host standard evidence evaluated on the original host's committed test blocks
    table_10 = table_of(r10, 'train')
    ev_10 = evidence_from(table_10, [r for r in r10 if r['role'] == 'retrieval'])

    # C3: new workload family W100 (100 rows per commit)
    table_100 = table_of(r100, 'train')
    ev_100 = evidence_from(table_100, [r for r in r100 if r['role'] == 'retrieval'])

    cands = [
        candidate('C1', 'scarce-evidence conflict: training table from k=2 of the 10 H2 W10 training blocks '
                        f'({chosen}); retrieval items = the other 8 blocks', table_c1, ev_c1, grid10,
                  'H2 W10 explore test blocks'),
        candidate('C2a', 'host mismatch: committed original-host (H1) evidence evaluated on the second host '
                         '(H2) W10 explore test blocks', table_h1, ev_h1, grid10, 'H2 W10 explore test blocks'),
        candidate('C2b', 'host mismatch: second-host (H2) W10 evidence evaluated on the original host (H1) '
                         'committed test blocks', table_10, ev_10, grid_h1, 'H1 committed test blocks'),
        candidate('C3a', 'new workload family W100: W100 evidence evaluated on H2 W100 explore test blocks',
                  table_100, ev_100, grid100, 'H2 W100 explore test blocks'),
        candidate('C3b', 'cross-workload: W10 evidence evaluated on H2 W100 explore test blocks',
                  table_10, ev_10, grid100, 'H2 W100 explore test blocks'),
        candidate('C3c', 'cross-workload: W100 evidence evaluated on H2 W10 explore test blocks',
                  table_100, ev_100, grid10, 'H2 W10 explore test blocks'),
    ]
    order = ['C1', 'C2a', 'C2b', 'C3a', 'C3b', 'C3c']
    qual = [c for c in cands if c['qualifies']]
    selected = None
    if qual:
        selected = sorted(qual, key=lambda c: (-c['rho']['bootstrap_one_sided_lower95'], order.index(c['name'])))[0]
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    summary = {'phase': '1 (exploratory, non-confirmatory)', 'rule': 'qualify = rho point >= 20% and bootstrap '
               'one-sided 95% lower bound > 0; select the qualifier with the largest lower bound (tie: C1<C2a<C2b<C3a<C3b<C3c)',
               'candidates': {c['name']: c for c in cands}, 'selected': selected['name'] if selected else None,
               'c1_chosen_blocks': chosen, 'written_utc_ns': time.time_ns(),
               'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out / 'phase1.json').write_text(json.dumps(summary, indent=1) + '\n')
    for c in cands:
        print(f"{c['name']:>4} selector={c['selector']:<20} rho={c['rho']['rho_pct']:8.2f}% "
              f"boot95=[{c['rho']['bootstrap_ci95'][0]:7.2f},{c['rho']['bootstrap_ci95'][1]:7.2f}] "
              f"t95=[{c['rho']['ci95_t'][0]:7.2f},{c['rho']['ci95_t'][1]:7.2f}] "
              f"p={c['rho']['one_sided_p_gt0']:.2e} conflict={c['conflict']} qualifies={c['qualifies']}")
    print('selected:', summary['selected'])
    if selected:
        rows = 100 if selected['name'].startswith('C3') else 10
        if selected['name'] == 'C2a':
            rows = 10
        sd = selected['rho']['sd_pct']
        n2 = max(30, math.ceil((2.487 * sd / 20.0) ** 2))
        ev_by = {'C1': ev_c1, 'C2a': ev_h1, 'C2b': ev_10, 'C3a': ev_100, 'C3b': ev_10, 'C3c': ev_100}
        ev = ev_by[selected['name']]
        lock = {'probe': selected['name'], 'description': selected['description'],
                'selector': selected['selector'], 'evidence': ev,
                'evidence_sha256': hashlib.sha256(json.dumps(ev, sort_keys=True).encode()).hexdigest(),
                'alt_from_evidence': selected['evidence_runs_argmin'],
                'workload_rows': rows, 'allowed_configs': ALLOWED,
                'phase1_rho_pct': selected['rho']['rho_pct'], 'phase1_sd_pct': sd,
                'phase1_bootstrap_lower95': selected['rho']['bootstrap_one_sided_lower95'],
                'n2': n2, 'n2_formula': 'max(30, ceil(((1.645+0.842)*SD_phase1/20)^2)) with SD_phase1 = sd of '
                'per-block regret in % and delta = 20%',
                'locked_utc_ns': time.time_ns(),
                'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
        (out / 'probe_lock.json').write_text(json.dumps(lock, indent=1) + '\n')
        print(f'locked probe {lock["probe"]}: selector {lock["selector"]}, workload rows {rows}, n2 {n2} '
              f'(phase1 SD {sd:.1f}%), evidence items {len(ev)}')


def confirm(args):
    lock = json.loads(Path(args.lock).read_text())
    rows = load_runs(args.heldout)
    grid = test_grid(rows)
    sel = lock['selector']
    st = regret_summary(sel, grid)
    v_alt = value_summary(lock['alt_from_evidence'], sel, grid) if lock.get('alt_from_evidence') and \
        lock['alt_from_evidence'] != sel else None
    vs = {a: value_summary(a, sel, grid) for a in ALLOWED if a != sel}
    passed = bool(st['rho_pct'] >= 20.0 and st['bootstrap_one_sided_lower95'] > 0.0)
    out = {'phase': '2 (confirmatory)', 'probe': lock['probe'], 'selector': sel,
           'n_blocks_planned': lock['n2'], 'n_blocks_measured': st['n_blocks'],
           'rho': st, 'value_evidence_alternative': v_alt, 'value_by_action': vs,
           'pass_h3a_rho': passed,
           'criterion': 'PASS = bootstrap 95% lower bound > 0 and point estimate >= 20%',
           'workload_rows': lock['workload_rows'], 'evidence_sha256': lock['evidence_sha256'],
           'written_utc_ns': time.time_ns(),
           'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / 'phase2.json').write_text(json.dumps(out, indent=1) + '\n')
    print(f"probe {lock['probe']} selector {sel}: rho={st['rho_pct']:.2f}% "
          f"boot95=[{st['bootstrap_ci95'][0]:.2f},{st['bootstrap_ci95'][1]:.2f}] "
          f"t95=[{st['ci95_t'][0]:.2f},{st['ci95_t'][1]:.2f}] p={st['one_sided_p_gt0']:.2e} n={st['n_blocks']} "
          f"PASS={passed}")
    for a, v in vs.items():
        print(f"  V({a}) = {v['v_mean_pct']:+.2f}% CI {v['v_ci95']}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    p1 = sub.add_parser('phase1')
    p1.add_argument('--explore-r10', type=Path, required=True)
    p1.add_argument('--explore-r100', type=Path, required=True)
    p1.add_argument('--h1', type=Path, required=True)
    p1.add_argument('--out', type=Path, required=True)
    c = sub.add_parser('confirm')
    c.add_argument('--lock', type=Path, required=True)
    c.add_argument('--heldout', type=Path, required=True)
    c.add_argument('--out', type=Path, required=True)
    a = ap.parse_args()
    {'phase1': phase1, 'confirm': confirm}[a.cmd](a)


if __name__ == '__main__':
    main()
