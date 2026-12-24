#!/usr/bin/env python3
"""Scope of the measured grid: where evidence changes the optimum, and the
sample size / effect-size power of the held-out paired replay.

The v2 blind review (W1/Q1) asks two linked questions: (i) in a design where
the selector is held-out optimal (rho = 0), what empirical claim survives, and
(ii) what minimum sample size or effect-size power would a positive-value
(conflict) regime need.  This module answers both from the committed raw
measurement logs only -- no model call, no new label, no human reading.

For the primary kernel task (20 held-out blocks: 10 at 5 ms and 10 at 8 ms)
and the SQLite conflict task (10 held-out blocks) it reports:

* the per-block paired percent change d_b = 100*(loss(a) - loss(s)) / loss(s)
  of the modal departure a against the selector s, its mean, SD, Student-t
  95% half-width and the resulting interval for V(a) = -d;
* the blocks where the alternative is actually better (d_b < 0) and the mean
  advantage on those counter-default blocks -- the only places where the
  evidence changes the held-out optimum;
* exact two-sided one-sample t-test power at the measured block SD: the
  minimum detectable effect at 80% power for the measured n, the number of
  held-out blocks needed for 80% power at true effects delta = 5..50 %, and
  the power of the measured grid at a grid of true effects;
* the smallest n at which the observed mean would have a 95% interval
  excluding zero (the estimate is descriptive, from the same data).

Outputs a JSON summary and a compact LaTeX table (paper/scope-power.tex).
"""
import argparse
import collections
import json
import math
import statistics
from pathlib import Path

from scipy.stats import nct, t as tdist

from controlled_kernel import quantile as _quantile

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'

ALPHA = 0.05
POWER_TARGET = 0.80


def _t_half(sd, n, alpha=ALPHA):
    if n < 2 or not sd:
        return 0.0
    return float(tdist.ppf(1 - alpha / 2, n - 1) * sd / math.sqrt(n))


def _power(delta, sd, n, alpha=ALPHA):
    """Exact power of a two-sided one-sample t-test at true mean delta, SD sd, n blocks."""
    if n < 2 or sd <= 0 or delta <= 0:
        return 0.0
    crit = float(tdist.ppf(1 - alpha / 2, n - 1))
    nc = delta * math.sqrt(n) / sd
    # P(T > crit) + P(T < -crit) for T ~ noncentral t(df=n-1, nc)
    return float(nct.sf(crit, n - 1, nc) + nct.cdf(-crit, n - 1, nc))


def _delta_for_power(sd, n, power=POWER_TARGET, alpha=ALPHA):
    lo, hi = 1e-6, 100.0 * max(sd, 1.0)
    for _ in range(200):
        mid = (lo + hi) / 2
        if _power(mid, sd, n, alpha) < power:
            lo = mid
        else:
            hi = mid
    return hi


def _n_for_power(delta, sd, power=POWER_TARGET, alpha=ALPHA, nmax=100000):
    for n in range(2, nmax + 1):
        if _power(delta, sd, n, alpha) >= power:
            return n
    return None


def _n_ci_excludes_zero(mean, sd, alpha=ALPHA, nmax=10000):
    """Smallest n >= 2 at which the observed mean has a 95% t interval excluding zero."""
    for n in range(2, nmax + 1):
        if mean - tdist.ppf(1 - alpha / 2, n - 1) * sd / math.sqrt(n) > 0:
            return n
    return None


def _wilson(k, n, z=1.959963984540054):
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def _summarize(diffs):
    n = len(diffs)
    m = statistics.mean(diffs)
    sd = statistics.stdev(diffs) if n > 1 else 0.0
    half = _t_half(sd, n)
    # same 1-decimal convention as domain_sqlite.replay / model_audit (paper values)
    mr, hr = round(m, 1), round(half, 1)
    wins = [d for d in diffs if d < 0]
    losses = [d for d in diffs if d >= 0]
    return {
        'n_blocks': n,
        'mean_pct': round(m, 2),
        'sd_pct': round(sd, 2),
        'half_pct': round(half, 2),
        'ci_pct': [round(mr - hr, 1), round(mr + hr, 1)],
        'value_mean_pct': round(-mr, 1),
        'value_ci_pct': [round(-(mr + hr), 1), round(-(mr - hr), 1)],
        'value_upper95_pct': round(-(mr - hr), 1),
        'alt_better_blocks': len(wins),
        'alt_better_mean_pct': round(statistics.mean(wins), 2) if wins else None,
        'selector_better_blocks': len(losses),
        'selector_better_mean_pct': round(statistics.mean(losses), 2) if losses else None,
        'per_block_pct': [round(x, 2) for x in diffs],
        'mde80_pct_at_n': round(_delta_for_power(sd, n), 1),
        'power_at_n_for_observed_effect': round(_power(m, sd, n), 3),
        'n_for_observed_ci_excluding_zero': _n_ci_excludes_zero(m, sd),
        'power_at_n_for_delta_pct': {str(d): round(_power(d, sd, n), 3) for d in (5, 10, 20, 30, 50)},
        'n80_for_delta_pct': {str(d): _n_for_power(d, sd) for d in (5, 10, 20, 30, 50)},
    }


def evaluate(res=RES):
    res = Path(res)
    # ---- kernel main held-out test blocks (5 ms and 8 ms, 10 blocks each) ----
    rows = [json.loads(x) for x in (res / 'controlled-2026-09-26' / 'runs.jsonl').read_text().splitlines() if x.strip()]
    test = collections.defaultdict(dict)
    for r in rows:
        if r.get('role') == 'test':
            test[(r['period_ns'] // 1000000, r['block'])][r['name']] = _quantile(r['events'])
    kernel = {}
    for per in (5, 8):
        blocks = [(k, b) for k, b in sorted(test.items()) if k[0] == per]
        diffs = [100.0 * (b['s50000_aone'] - b['s50000_aall']) / b['s50000_aall'] for _, b in blocks]
        s = _summarize(diffs)
        s['blocks'] = [{'period_ms': k[0], 'block': k[1],
                        'selector_p95_us': round(b['s50000_aall'], 3),
                        'alt_p95_us': round(b['s50000_aone'], 3),
                        'delta_pct': round(100.0 * (b['s50000_aone'] - b['s50000_aall']) / b['s50000_aall'], 2)}
                       for k, b in blocks]
        kernel[f'{per}ms'] = s
    pooled = [100.0 * (b['s50000_aone'] - b['s50000_aall']) / b['s50000_aall']
              for _, b in sorted(test.items())]
    kernel['pooled20'] = _summarize(pooled)

    # ---- SQLite conflict held-out test blocks (10 blocks) ----
    srows = [json.loads(x) for x in (res / 'domain-sqlite' / 'runs.jsonl').read_text().splitlines() if x.strip()]
    stest = collections.defaultdict(dict)
    for r in srows:
        if r.get('role') == 'test':
            stest[r['block']][r['name']] = r['p95_us']
    sdiffs = [100.0 * (b['sync_normal_wal'] - b['sync_off_wal']) / b['sync_off_wal']
              for _, b in sorted(stest.items())]
    sqlite = _summarize(sdiffs)
    sqlite['blocks'] = [{'block': k,
                         'selector_p95_us': round(b['sync_off_wal'], 3),
                         'alt_p95_us': round(b['sync_normal_wal'], 3),
                         'delta_pct': round(100.0 * (b['sync_normal_wal'] - b['sync_off_wal']) / b['sync_off_wal'], 2)}
                        for k, b in sorted(stest.items())]

    # ---- I1 4 ms instance: the 10 calibration blocks used as its retrieval evidence ----
    i1 = collections.defaultdict(dict)
    for r in rows:
        if r.get('role') == 'calibration' and r['period_ns'] // 1000000 == 4:
            i1[r['block']][r['name']] = _quantile(r['events'])
    idiffs = [100.0 * (b['s50000_aone'] - b['s50000_aall']) / b['s50000_aall']
              for _, b in sorted(i1.items())]
    i1s = _summarize(idiffs)

    # ---- answer-level choice share (45/50 optimal) for the same grid ----
    promise = json.loads((res / 'model-audit-summary' / 'promise-audit.json').read_text())
    ans = promise['answers']
    opt, n_ans = ans['optimal_choice'], ans['full_valid']

    return {
        'scope': 'committed raw runs only; no new call, label or human reading',
        'method': 'paired percent change d_b = 100*(loss(a)-loss(s))/loss(s) per held-out block; '
                  'Student-t 95% interval over blocks; exact two-sided one-sample t-test power '
                  '(noncentral t) at the measured block SD; V(a) = -d.',
        'alternatives': {'kernel': 's50000_aone', 'kernel_selector': 's50000_aall',
                         'sqlite': 'sync_normal_wal', 'sqlite_selector': 'sync_off_wal'},
        'kernel': kernel,
        'sqlite': sqlite,
        'i1_4ms': i1s,
        'answer_level_choice_share': {'optimal': opt, 'n': n_ans, 'rate': round(opt / n_ans, 4),
                                      'wilson95': _wilson(opt, n_ans),
                                      'note': 'the number of LLM answers narrows the choice-share interval, '
                                              'not the held-out replay interval for V(a) of a fixed action'},
    }


def write_tex(out, path):
    k5, k8, kp = out['kernel']['5ms'], out['kernel']['8ms'], out['kernel']['pooled20']
    sq, i1 = out['sqlite'], out['i1_4ms']

    def row(name, s):
        win = '--' if s['alt_better_mean_pct'] is None else f"${s['alt_better_mean_pct']:.1f}$"
        ci = f"$[{s['value_ci_pct'][0]:.1f}, {s['value_ci_pct'][1]:.1f}]$"
        return (f"{name} & {s['n_blocks']} & {s['mean_pct']:.1f} $\\pm$ {s['half_pct']:.1f} & {s['sd_pct']:.1f} & "
                f"{s['alt_better_blocks']}/{s['n_blocks']} & {win} & {ci} \\\\")

    L = []
    L.append('\\begin{adjustbox}{max width=\\textwidth}')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2pt}')
    L.append('\\begin{tabular}{@{}lrrrrrr@{}}')
    L.append('\\toprule')
    L.append('$a$ vs.\\ selector & Blocks & $\\bar d$\\% $\\pm$ half & SD\\% & $a$ better & $d$ there & $V$ 95\\% interval \\\\')
    L.append('\\midrule')
    L.append(row('Kernel 5\\,ms', k5))
    L.append(row('Kernel 8\\,ms', k8))
    L.append(row('Kernel pooled 20', kp))
    L.append(row('SQLite conflict', sq))
    L.append(row('I1 4\\,ms', i1))
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    L.append('\\end{adjustbox}')
    L.append('\\par\\vspace{3pt}')
    L.append('\\begin{adjustbox}{max width=\\textwidth}')
    L.append('{\\scriptsize\\setlength{\\tabcolsep}{2pt}')
    L.append('\\begin{tabular}{@{}lrrrrrr@{}}')
    L.append('\\toprule')
    L.append('Regime & MDE$_{80}$ & $n_{80}$@10\\% & $n_{80}$@20\\% & $n_{80}$@30\\% & power@20\\% & power@30\\% \\\\')
    L.append('\\midrule')
    for name, s in (('Kernel 5\\,ms', k5), ('Kernel 8\\,ms', k8), ('Kernel pooled 20', kp),
                    ('SQLite conflict', sq)):
        n10 = s['n80_for_delta_pct']['10']
        n20 = s['n80_for_delta_pct']['20']
        n30 = s['n80_for_delta_pct']['30']
        p20 = 100.0 * s['power_at_n_for_delta_pct']['20']
        p30 = 100.0 * s['power_at_n_for_delta_pct']['30']
        L.append(f"{name} & {s['mde80_pct_at_n']:.0f}\\% & {n10} & {n20} & {n30} & {p20:.0f}\\% & {p30:.0f}\\% \\\\")
    L.append('\\bottomrule')
    L.append('\\end{tabular}')
    L.append('}')
    L.append('\\end{adjustbox}')
    Path(path).write_text('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=str(RES / 'scope-power'))
    ap.add_argument('--tex', default=str(HERE.parent.parent / 'paper' / 'scope-power.tex'))
    args = ap.parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = evaluate()
    (out_dir / 'summary.json').write_text(json.dumps(res, indent=1) + '\n')
    write_tex(res, args.tex)
    for name in ('5ms', '8ms', 'pooled20'):
        s = res['kernel'][name]
        print(f"kernel {name}: n={s['n_blocks']} mean={s['mean_pct']} sd={s['sd_pct']} "
              f"half={s['half_pct']} alt_better={s['alt_better_blocks']} MDE80={s['mde80_pct_at_n']} "
              f"n80@20%={s['n80_for_delta_pct']['20']}")
    s = res['sqlite']
    print(f"sqlite: n={s['n_blocks']} mean={s['mean_pct']} sd={s['sd_pct']} half={s['half_pct']} "
          f"CI={s['ci_pct']} alt_better={s['alt_better_blocks']} MDE80={s['mde80_pct_at_n']} "
          f"n80@20%={s['n80_for_delta_pct']['20']} n_ci_zero={s['n_for_observed_ci_excluding_zero']}")


if __name__ == '__main__':
    main()
