#!/usr/bin/env python3
"""Re-score the held-out kernel grid with measures other than mean run P95.

The audit scores every choice by the mean of the run-level P95 lateness, which
is the objective named in the paper. A reviewer can object that "any other
choice is a loss" then depends on that one summary. This script recomputes the
same held-out runs with three further measures taken from the saved events --
mean lateness over all events, median lateness, and the number of events above
the predeclared 200 us deadline -- and counts, per measure, the ten blocks in
which each configuration is best. It reads only the recorded log, calls no
model and writes nothing outside the paths given on the command line.

    python3 metric_sensitivity.py results/controlled-2026-09-26
    python3 metric_sensitivity.py --tex ../paper/metric-sensitivity.tex
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from controlled_kernel import misses, quantile  # noqa: E402

CONFIGS = ['s50000_aall', 's50000_aone', 's1000000_aall', 's1000000_aone']
LABEL = {'s50000_aall': 'control', 's50000_aone': '50\\,$\\mu$s/one CPU',
         's1000000_aall': '1\\,ms/all', 's1000000_aone': '1\\,ms/one CPU'}
DEADLINE_NS = 200_000


def load(root):
    return [json.loads(l) for l in (Path(root)/'runs.jsonl').read_text().splitlines() if l.strip()]


def measure(runs):
    events = [e['lateness_ns']/1000 for r in runs for e in r['events']]
    return {'p95_us': statistics.mean(quantile(r['events']) for r in runs),
            'latency_us': statistics.mean(events),
            'median_us': statistics.median(events),
            'misses': sum(misses(r['events'], DEADLINE_NS) for r in runs),
            'events': sum(len(r['events']) for r in runs)}


def analyse(rows):
    out = {'periods': {}, 'source_runs': len(rows)}
    for period in sorted({r['period_ns'] for r in rows if r['role'] == 'test'}):
        test = [r for r in rows if r['role'] == 'test' and r['period_ns'] == period]
        blocks = sorted({r['block'] for r in test})
        cells, wins = {}, {'p95_us': {}, 'latency_us': {}, 'misses': {}}
        for cfg in CONFIGS:
            cells[cfg] = measure([r for r in test if r['name'] == cfg])
        for b in blocks:
            per_block = {cfg: measure([r for r in test if r['name'] == cfg and r['block'] == b])
                         for cfg in CONFIGS}
            for key in wins:
                wins[key][min(CONFIGS, key=lambda c: per_block[c][key])] = \
                    wins[key].get(min(CONFIGS, key=lambda c: per_block[c][key]), 0) + 1
        out['periods'][f'{period//1_000_000}'] = {'blocks': len(blocks), 'cells': cells, 'block_wins': wins}
    return out


def check_against_analysis(out, root):
    """The P95 column must reproduce the recorded analysis, or the rest is moot."""
    frozen = json.loads((Path(root)/'analysis.json').read_text())
    ok = True
    for comp in frozen['comparisons']:
        if comp['method'] != 'control':
            continue
        row = out['periods'][str(comp['period_ms'])]['cells']['s50000_aall']
        if abs(row['p95_us'] - comp['p95_us']['mean']) > 0.05 or row['misses'] != comp['misses']:
            print(f"FAIL  {comp['period_ms']} ms control: {row} vs analysis.json {comp['p95_us']['mean']}, "
                  f"{comp['misses']}")
            ok = False
    return ok


def tex(out):
    lines = [r'\begin{tabular}{@{}lrrrrrr@{}}', r'\toprule',
             r'Period & Config & P95 & Mean & Median & Misses & Best blocks \\',
             r' & & ($\mu$s) & ($\mu$s) & ($\mu$s) & $>200\,\mu$s & P95/mean/miss \\', r'\midrule']
    for period, p in out['periods'].items():
        for i, cfg in enumerate(CONFIGS):
            c = p['cells'][cfg]
            best = '/'.join(str(p['block_wins'][key].get(cfg, 0))
                            for key in ('p95_us', 'latency_us', 'misses'))
            first = f'{period}\\,ms' if i == 0 else ''
            lines.append(f'{first} & {LABEL[cfg]} & {c["p95_us"]:.1f} & {c["latency_us"]:.1f} & '
                         f'{c["median_us"]:.1f} & {c["misses"]}/{c["events"]} & {best} \\\\')
        if period != list(out['periods'])[-1]:
            lines.append(r'\midrule')
    lines += [r'\bottomrule', r'\end{tabular}']
    return '\n'.join(lines) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('root', nargs='?', default=str(Path(__file__).resolve().parent/'results/controlled-2026-09-26'))
    ap.add_argument('--json', type=Path, help='write the summary here')
    ap.add_argument('--tex', type=Path, help='write the LaTeX table here')
    a = ap.parse_args()
    out = analyse(load(a.root))
    if not check_against_analysis(out, a.root):
        sys.exit(1)
    for period, p in out['periods'].items():
        print(f'--- {period} ms, {p["blocks"]} blocks ---')
        for cfg in CONFIGS:
            c = p['cells'][cfg]
            print(f'{cfg:16s} P95 {c["p95_us"]:8.1f}  mean {c["latency_us"]:8.1f}  median {c["median_us"]:8.1f}  '
                  f'misses {c["misses"]:3d}/{c["events"]}  block wins '
                  + ' '.join(f'{k} {v.get(cfg, 0)}' for k, v in p['block_wins'].items()))
    if a.json:
        a.json.write_text(json.dumps(out, indent=1) + '\n')
    if a.tex:
        a.tex.write_text(tex(out))


if __name__ == '__main__':
    main()
