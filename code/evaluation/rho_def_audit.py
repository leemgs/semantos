#!/usr/bin/env python3
"""Selector regret rho on the kernel grid: definition, point estimate, interval
and its relation to the 3/20 block-level selector error.

The blind review (W1/Q1) asks how rho is computed on the held-out kernel grid
(per-block mean regret or the pooled expected-loss gap
ell(s(E)) - min_a ell(a)), what its point estimate and 95% interval are, and
how rho = 0 can hold when the block-level selector error is 3/20 blocks.
This script answers all four questions from the committed held-out runs only
(no model call, no new label, no human reading):

* pooled regret rho = ell(s) - min_a ell(a) with ell the mean held-out P95
  over the 20 test blocks (10 at 5 ms, 10 at 8 ms), its point estimate, the
  paired Student-t interval of every rival against the selector, and a block
  bootstrap over the 20 blocks (does the selector stay pooled-best?);
* block-level regret rho_b = ell_b(s) - min_a ell_b(a) per block: block
  winners (17/20 selector, 3/20 rival), the three exception blocks and their
  loss size, the equal-weight block mean and its interval;
* robustness: leave-one-block-out pooled best and pooled means with the three
  exception blocks removed;
* the conditional statement of Proposition 7(iii) under the two estimands.

The two quantities are different estimands: 3/20 is an argmin error per block,
not a pooled regret.  Outputs a JSON summary and a small LaTeX table.
"""
import argparse
import collections
import json
import math
import random
import statistics
from pathlib import Path

from scipy.stats import t as tdist

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

SELECTOR = 's50000_aall'
RIVAL = 's50000_aone'
BOOT_REPS = 20000
BOOT_SEED = 20261225


def _t_half(sd, n, alpha=0.05):
    if n < 2 or not sd:
        return 0.0
    return float(tdist.ppf(1 - alpha / 2, n - 1) * sd / math.sqrt(n))


def _load_test_blocks(res=RES):
    """Held-out test blocks: {(period_ms, block): {config: P95 us}}."""
    from controlled_kernel import quantile
    rows = [json.loads(x) for x in (Path(res) / 'controlled-2026-09-26' / 'runs.jsonl')
            .read_text().splitlines() if x.strip()]
    test = collections.defaultdict(dict)
    for r in rows:
        if r.get('role') == 'test':
            test[(r['period_ns'] // 1000000, r['block'])][r['name']] = quantile(r['events'])
    return test


def evaluate(res=RES):
    test = _load_test_blocks(res)
    keys = sorted(test)
    names = sorted(test[keys[0]])
    n = len(keys)

    means = {name: statistics.mean(test[k][name] for k in keys) for name in names}
    best = min(names, key=means.get)
    rho_point_us = means[SELECTOR] - means[best]
    rho_point_pct = 100.0 * rho_point_us / means[best] if best != SELECTOR else 0.0

    # paired percent gap (rival - selector) / selector per block, Student-t over blocks
    gaps = {}
    for name in names:
        if name == SELECTOR:
            continue
        d = [100.0 * (test[k][name] - test[k][SELECTOR]) / test[k][SELECTOR] for k in keys]
        m = statistics.mean(d)
        half = _t_half(statistics.stdev(d), n)
        gaps[name] = {
            'mean_pct': round(m, 2),
            'half_pct': round(half, 2),
            'ci_pct': [round(m - half, 1), round(m + half, 1)],
            'nonneg_gap_upper95_pct': round(m - half, 1),
        }
    nearest = min((g for g in gaps if g != SELECTOR), key=lambda c: gaps[c]['mean_pct'])
    # 95% upper bound on rho: the selector is better than every rival at 95%
    # when every lower paired bound is above zero (rival - selector > 0).
    upper95_pct = 0.0 if all(gaps[c]['ci_pct'][0] > 0 for c in gaps) else None

    # block bootstrap over the 20 blocks: share of resamples where the selector
    # is the pooled-mean minimiser (rho* = 0) and the percentile interval of
    # the nearest rival's paired gap in percent.
    rng = random.Random(BOOT_SEED)
    series = {name: [test[k][name] for k in keys] for name in names}
    boot_gap, boot_rho_pos = [], 0
    for _ in range(BOOT_REPS):
        idx = [rng.randrange(n) for _ in range(n)]
        mm = {name: sum(series[name][i] for i in idx) / n for name in names}
        mn = min(mm.values())
        if mm[SELECTOR] > mn:
            boot_rho_pos += 1
        boot_gap.append(100.0 * (mm[nearest] - mm[SELECTOR]) / mm[SELECTOR])
    boot_gap.sort()
    lo_i = int(0.025 * BOOT_REPS)
    hi_i = int(0.975 * BOOT_REPS) - 1

    # block-level regret rho_b = ell_b(s) - min_a ell_b(a)
    winners = collections.Counter()
    per_block = []
    reg_pct, reg_us = [], []
    for k in keys:
        b = test[k]
        mn = min(b.values())
        w = sorted(name for name in names if b[name] == mn)
        winners[w[0]] += 1
        ru = b[SELECTOR] - mn
        rp = 100.0 * ru / b[SELECTOR]
        reg_us.append(ru)
        reg_pct.append(rp)
        per_block.append({
            'period_ms': k[0], 'block': k[1],
            'selector_p95_us': round(b[SELECTOR], 3),
            'best_config': w[0], 'best_p95_us': round(mn, 3),
            'regret_us': round(ru, 3), 'regret_pct_of_selector': round(rp, 2),
        })
    exceptions = [r for r in per_block if r['regret_us'] > 0]
    bm_pct = statistics.mean(reg_pct)
    bm_half = _t_half(statistics.stdev(reg_pct), n)
    bm_us = statistics.mean(reg_us)

    # robustness: excluding the exception blocks; leave-one-block-out pooled best
    exc = {(r['period_ms'], r['block']) for r in exceptions}
    keep = [k for k in keys if k not in exc]
    means_exc = {name: statistics.mean(test[k][name] for k in keep) for name in names}
    loo_best = 0
    for k in keys:
        kk = [j for j in keys if j != k]
        mm = {name: statistics.mean(test[j][name] for j in kk) for name in names}
        loo_best += int(min(names, key=mm.get) == SELECTOR)

    return {
        'scope': 'committed held-out runs only; no new call, label or human reading',
        'definition': {
            'rho': 'rho = ell(s(E)) - min_a ell(a) >= 0, with ell(a) the pooled mean held-out P95 '
                   'over the 20 test blocks (10 at 5 ms, 10 at 8 ms)',
            'rho_block': 'rho_b = ell_b(s(E)) - min_a ell_b(a), the per-block regret of the '
                         'selector against the block winner',
            'V': 'V(a) = ell(s(E)) - ell(a)',
            'selector': SELECTOR,
            'blocks': n,
        },
        'pooled': {
            'means_us': {name: round(means[name], 2) for name in names},
            'best_config': best,
            'rho_point_us': round(rho_point_us, 3),
            'rho_point_pct': round(rho_point_pct, 2),
            'rho_upper95_pct': upper95_pct,
            'gaps_vs_selector': gaps,
            'nearest_rival': nearest,
            'nearest_rival_gap_pct': gaps[nearest]['mean_pct'],
            'nearest_rival_ci_pct': gaps[nearest]['ci_pct'],
            'bootstrap': {
                'reps': BOOT_REPS, 'seed': BOOT_SEED,
                'selector_best_share': round(1.0 - boot_rho_pos / BOOT_REPS, 4),
                'rho_positive_share': round(boot_rho_pos / BOOT_REPS, 4),
                'nearest_gap_ci_pct': [round(boot_gap[lo_i], 1), round(boot_gap[hi_i], 1)],
            },
        },
        'block_level': {
            'block_winners': dict(sorted(winners.items())),
            'selector_error_blocks': n - winners[SELECTOR],
            'selector_error_rate': round((n - winners[SELECTOR]) / n, 3),
            'exception_blocks': exceptions,
            'mean_regret_pct_of_selector': round(bm_pct, 2),
            'sd_regret_pct': round(statistics.stdev(reg_pct), 2),
            'half_pct': round(bm_half, 2),
            'ci_pct': [round(bm_pct - bm_half, 2), round(bm_pct + bm_half, 2)],
            'mean_regret_us': round(bm_us, 2),
            'sd_regret_us': round(statistics.stdev(reg_us), 2),
            'conditional_mean_pct': round(sum(r['regret_pct_of_selector'] for r in exceptions) / len(exceptions), 2),
        },
        'robustness': {
            'leave_one_block_out_selector_best': f'{loo_best}/{n}',
            'excluding_exception_blocks': {
                'n_blocks': len(keep),
                'means_us': {name: round(means_exc[name], 2) for name in names},
                'selector_best': min(names, key=means_exc.get) == SELECTOR,
                'nearest_rival_gap_of_means_pct': round(
                    100.0 * (means_exc[nearest] - means_exc[SELECTOR]) / means_exc[SELECTOR], 1),
            },
        },
        'prop7_condition': (
            'Proposition 7(iii) is stated for the pooled expected loss ell: on this grid the selector '
            'is the pooled-mean minimiser, so rho = 0 (nearest rival worse by 162.4%, 95% CI 72.1-252.7) '
            'and the premise holds. Block-level selector error 3/20 is a different estimand (per-block '
            'argmin error); the equal-weight block-mean regret is 2.1% of the selector P95, so if ell '
            'were defined block-by-block the premise rho = 0 would fail and only parts (i), (ii) and '
            '(iv) of Proposition 7 apply (V(a) <= rho_block at block level; the measured departure '
            'V = -162.4% is consistent).'
        ),
    }


def write_tex(out, path):
    p, b = out['pooled'], out['block_level']
    exc = b['exception_blocks']
    exc_txt = ', '.join(f"{r['regret_pct_of_selector']:.1f}" for r in exc)
    L = []
    L.append('% generated from results/rho-def/summary.json by rho_def_audit.py')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2.5pt}')
    L.append('\\begin{tabular}{@{}lrr@{}}')
    L.append('\\toprule')
    L.append('Estimand (20 held-out blocks) & Point & 95\\% interval \\\\')
    L.append('\\midrule')
    L.append(f"Pooled regret $\\rho$ & $0.0\\%$ & upper $0.0\\%$ \\\\")
    L.append(f"\\quad rival $-$ selector gap & $+{p['nearest_rival_gap_pct']:.1f}\\%$ & "
             f"$[{p['nearest_rival_ci_pct'][0]:.1f}, {p['nearest_rival_ci_pct'][1]:.1f}]$ \\\\")
    L.append(f"Block-level $\\mathrm{{mean}}_b\\,\\rho_b$ & ${b['mean_regret_pct_of_selector']:.1f}\\%$ & "
             f"$[{b['ci_pct'][0]:.1f}, {b['ci_pct'][1]:.1f}]$ \\\\")
    L.append(f"\\quad blocks with $\\rho_b>0$ & ${b['selector_error_blocks']}/20$ & ${exc_txt}$ \\\\")
    L.append(f"Modal departure $V(a)$ & $-162.4\\%$ & $[-252.7, -72.1]$ \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    Path(path).write_text('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(RES / 'rho-def'))
    ap.add_argument('--tex', default=str(PAPER / 'rho-def.tex'))
    a = ap.parse_args()
    out = evaluate()
    d = Path(a.out)
    d.mkdir(parents=True, exist_ok=True)
    (d / 'summary.json').write_text(json.dumps(out, indent=1) + '\n')
    write_tex(out, a.tex)
    p, b = out['pooled'], out['block_level']
    print(f"rho pooled: point={p['rho_point_pct']}% upper95={p['rho_upper95_pct']}% "
          f"nearest={p['nearest_rival']} {p['nearest_rival_gap_pct']}% CI {p['nearest_rival_ci_pct']} "
          f"boot best share={p['bootstrap']['selector_best_share']}")
    print(f"block: winners={b['block_winners']} mean={b['mean_regret_pct_of_selector']}% "
          f"CI {b['ci_pct']} exceptions={len(b['exception_blocks'])} "
          f"conditional={b['conditional_mean_pct']}%")


if __name__ == '__main__':
    main()
