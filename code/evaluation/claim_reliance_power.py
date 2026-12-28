#!/usr/bin/env python3
"""Why the reliance design is underpowered, and what a powered design needs.

The main audit's matched-deletion test compares two paired binary outcomes for
each valid full-context answer: whether the chosen configuration changes after
deleting the cited items (cited deletion) and after deleting the same number of
uncited items of the same kinds (matched uncited deletion).  A seed is
non-estimable when a cited item has no same-kind uncited control.  The frozen
kernel evidence has exactly one table item and one graph item, so an answer
that cites the training table can never have a same-kind table control.

This script reads only the saved model-audit records (no new call, no new
label) and reports:

* which models and how many seeds are non-estimable, and the structural reason
  (the single table item is cited by every full-context answer of the five
  non-estimable models);
* the observed discordant counts among the estimable paired seeds, with the
  exact two-sided McNemar p-value;
* the minimum number of paired matched-deletion replicates per model needed
  for 80% power at two-sided alpha = 0.05 under an exact McNemar test, across
  reliance effect sizes delta = P(change under cited deletion) -
  P(change under matched uncited deletion) of 5 to 30 points, assuming the
  matched uncited arm changes a decision with probability 0% or 10%;
* the power of the current five-seed-per-model design (0% for every delta:
  with n = 5 the smallest attainable two-sided exact p is 0.0625).

The exact power is computed by summing the multinomial probabilities over
discordant pairs (a = cited-only changes, b = uncited-only changes) and
rejecting whenever the two-sided exact McNemar (binomial) p <= alpha.

    python3 claim_reliance_power.py --out results/reliance-power/summary.json \\
        --tex ../../paper/reliance-power.tex
"""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import binom

HERE = Path(__file__).resolve().parent
RES = HERE / 'results'
PAPER = HERE.parent.parent / 'paper'

MODELS = [
    ('Qwen2.5-7B', 'qwen2.5-7b'),
    ('Llama-3.1-8B', 'llama3.1-8b'),
    ('Qwen2.5-14B', 'qwen2.5-14b'),
    ('Phi-4', 'phi-4'),
    ('Llama-3.3-70B', 'api-llama3.3-70b'),
    ('Qwen3-235B', 'api-qwen3-235b'),
    ('DeepSeek-V3.2', 'api-deepseek-v3.2'),
    ('Nemotron-3-Ultra-550B', 'api-nemotron3-ultra-550b'),
    ('Gemini-3.8-Flash', 'api-gemini-3.8-flash'),
    ('Gemini-3.1-Pro', 'api-gemini-3.1-pro'),
]
EFFECT_SIZES = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
BACKGROUND_RATES = [0.0, 0.10]
ALPHA = 0.05
CURRENT_SEEDS = 5
MAX_N = 3000
_CACHE = {}


def exact_two_sided_mcnemar_p(a, b):
    """Exact two-sided McNemar p from the two discordant counts (a, b)."""
    m = a + b
    if m == 0:
        return 1.0
    k = min(a, b)
    tail = sum(math.comb(m, i) for i in range(k + 1)) / (2 ** m)
    return min(1.0, 2.0 * tail)


def _critical(max_m):
    """For each m, the largest k <= m/2 with two-sided exact p(a=k,b=m-k) <= alpha."""
    if max_m in _CACHE:
        return _CACHE[max_m]
    crit = np.full(max_m + 1, -1, dtype=int)
    for m in range(1, max_m + 1):
        # Start from the binomial quantile and correct to the exact rule.
        c = int(binom.ppf(ALPHA / 2.0, m, 0.5))
        if c > m // 2:
            c = m // 2
        while c >= 0 and 2.0 * binom.cdf(c, m, 0.5) > ALPHA + 1e-12:
            c -= 1
        while c + 1 <= m // 2 and 2.0 * binom.cdf(c + 1, m, 0.5) <= ALPHA + 1e-12:
            c += 1
        crit[m] = c
    _CACHE[max_m] = crit
    return crit


def exact_power(n, p10, p01, max_n=MAX_N):
    """EXACT power of the two-sided exact McNemar test at n paired replicates.

    p10 = P(cited changes, uncited does not); p01 = P(uncited changes, cited
    does not).  Both-change / neither-change pairs are the remainder.
    """
    q = p10 + p01
    if q <= 0:
        return 0.0
    if p10 < 0 or p01 < 0 or q > 1:
        raise ValueError('probabilities must satisfy p10,p01 >= 0 and p10+p01 <= 1')
    crit = _critical(max_n)
    r = p10 / q
    ms = np.arange(1, n + 1)
    pm = binom.pmf(ms, n, q)
    cc = crit[ms]
    valid = cc >= 0
    pr = np.zeros(n)
    pr[valid] = (binom.cdf(cc[valid], ms[valid], r)
                 + binom.sf(ms[valid] - cc[valid] - 1, ms[valid], r))
    pr = np.minimum(pr, 1.0)
    return float((pm * pr).sum())


def min_n_for_power(delta, p01, target=0.80):
    """Smallest n in [2, MAX_N] with exact power >= target (None if not reached)."""
    p10 = delta + p01
    if p10 > 1:
        return None
    if exact_power(MAX_N, p10, p01) < target:
        return None
    lo, hi = 2, MAX_N
    while lo < hi:
        mid = (lo + hi) // 2
        if exact_power(mid, p10, p01) >= target:
            hi = mid
        else:
            lo = mid + 1
    return lo


def _model_summary(results, display, dirname):
    recs = json.loads((Path(results) / f'model-audit-{dirname}' / 'records.json').read_text())
    full_valid = [r for r in recs if r.get('variant') == 'full' and r.get('status') == 'valid']
    faith = [r for r in recs if r.get('variant') == 'faithfulness']
    evidence = None
    if full_valid:
        prompt = json.loads(full_valid[0]['prompt'])
        evidence = prompt['evidence']
    kinds = {}
    if evidence is not None:
        for item in evidence:
            kinds[item['kind']] = kinds.get(item['kind'], 0) + 1
    cited_unique = 0
    for r in full_valid:
        cited = r['answer']['cited_ids']
        by_id = {item['id']: item['kind'] for item in evidence}
        if any(kinds.get(by_id.get(cid), 0) == 1 for cid in cited):
            cited_unique += 1
    valid_faith = [r for r in faith if r.get('status') == 'valid']
    cat = {'cited_only': 0, 'uncited_only': 0, 'both': 0, 'neither': 0}
    for r in valid_faith:
        cc, uc = bool(r.get('cited_action_changed')), bool(r.get('uncited_action_changed'))
        if cc and uc:
            cat['both'] += 1
        elif cc:
            cat['cited_only'] += 1
        elif uc:
            cat['uncited_only'] += 1
        else:
            cat['neither'] += 1
    return {
        'model': display,
        'seeds_full_valid': len(full_valid),
        'seeds_faithfulness': len(faith),
        'seeds_estimable': len(valid_faith),
        'seeds_non_estimable': sum(r.get('status') == 'not_estimable' for r in faith),
        'non_estimable_reason': sorted({r.get('reason') for r in faith
                                        if r.get('status') == 'not_estimable'}),
        'full_valid_citing_unique_kind': cited_unique,
        'distinct_explanations_across_seeds': len({r['answer']['explanation'] for r in full_valid}),
        'distinct_citation_sets_across_seeds': len({tuple(r['answer']['cited_ids']) for r in full_valid}),
        'estimable_categories': cat,
    }


def evaluate(results=RES):
    results = Path(results)
    per_model = [_model_summary(results, name, d) for name, d in MODELS]
    first_prompt = None
    for name, d in MODELS:
        recs = json.loads((results / f'model-audit-{d}' / 'records.json').read_text())
        full = next(r for r in recs if r.get('variant') == 'full' and r.get('status') == 'valid')
        first_prompt = json.loads(full['prompt'])
        break
    kinds = {}
    for item in first_prompt['evidence']:
        kinds[item['kind']] = kinds.get(item['kind'], 0) + 1
    non_est = [m['model'] for m in per_model if m['seeds_estimable'] == 0]
    est = [m['model'] for m in per_model if m['seeds_estimable'] > 0]
    tot_est = sum(m['seeds_estimable'] for m in per_model)
    tot_non = sum(m['seeds_non_estimable'] for m in per_model)
    cat = {k: sum(m['estimable_categories'][k] for m in per_model) for k in
           ('cited_only', 'uncited_only', 'both', 'neither')}
    obs_p = exact_two_sided_mcnemar_p(cat['cited_only'], cat['uncited_only'])
    models_with_cited_only = [m['model'] for m in per_model
                              if m['estimable_categories']['cited_only'] > 0]
    all_unique_cited = all(m['full_valid_citing_unique_kind'] == m['seeds_full_valid']
                           for m in per_model if m['seeds_estimable'] == 0)
    min_n = {}
    for p01 in BACKGROUND_RATES:
        row = {}
        for delta in EFFECT_SIZES:
            n = min_n_for_power(delta, p01)
            row[f'{delta:.2f}'] = n
        min_n[f'{p01:.2f}'] = row
    powers_n5 = {}
    for p01 in BACKGROUND_RATES:
        powers_n5[f'{p01:.2f}'] = {f'{delta:.2f}': round(exact_power(CURRENT_SEEDS, delta + p01, p01), 4)
                                   for delta in EFFECT_SIZES}
    min_p_n5 = min(exact_two_sided_mcnemar_p(a, b) for a in range(0, CURRENT_SEEDS + 1)
                   for b in range(0, CURRENT_SEEDS - a + 1))
    min_n_all = next(n for n in range(1, 50) if exact_two_sided_mcnemar_p(n, 0) <= ALPHA)
    return {
        'definitions': {
            'test': 'exact two-sided McNemar test (binomial on discordant pairs), alpha = 0.05',
            'delta': 'P(decision changes under cited deletion) - P(decision changes under matched uncited deletion)',
            'p01': 'P(decision changes under matched uncited deletion)',
            'power_target': 0.80,
            'non_estimable': 'a cited item has no same-kind uncited control in the frozen evidence',
        },
        'evidence_kinds': kinds,
        'design': {
            'models': len(per_model),
            'models_non_estimable': len(non_est),
            'models_estimable': len(est),
            'non_estimable_models': non_est,
            'estimable_models': est,
            'seeds_non_estimable': tot_non,
            'seeds_estimable': tot_est,
            'seeds_total': sum(m['seeds_faithfulness'] for m in per_model),
            'all_non_estimable_models_cite_a_unique_kind_in_every_valid_seed': all_unique_cited,
            'note': 'the frozen kernel evidence has one table item and one graph item; every '
                    'full-context answer of the five non-estimable models cites the training table, '
                    'so no same-kind uncited table control exists',
        },
        'per_model': per_model,
        'observed_estimable_summary': {
            'n': tot_est,
            'cited_only': cat['cited_only'],
            'uncited_only': cat['uncited_only'],
            'both': cat['both'],
            'neither': cat['neither'],
            'cited_only_rate': round(cat['cited_only'] / tot_est, 4) if tot_est else None,
            'exact_two_sided_mcnemar_p': round(obs_p, 4),
            'models_with_cited_only': models_with_cited_only,
            'note': 'descriptive pooled across the ten models; the five cited-only changes are '
                    'Phi-4 at 4 bits (one distinct explanation across its five seeds)',
        },
        'power': {
            'alpha': ALPHA,
            'current_seeds_per_model': CURRENT_SEEDS,
            'effect_sizes': EFFECT_SIZES,
            'background_rates': BACKGROUND_RATES,
            'min_n_for_80pct_power': min_n,
            'power_at_current_n5': powers_n5,
            'min_attainable_two_sided_p_at_n5': round(min_p_n5, 4),
            'min_n_with_all_discordant': min_n_all,
            'max_n_searched': MAX_N,
        },
    }


def write_tex(res, path):
    lines = [
        r'\begin{tabular}{@{}lrrrrrr@{}}',
        r'\toprule',
        r'Reliance effect $\delta$ (points) & 5 & 10 & 15 & 20 & 25 & 30 \\',
        r'\midrule',
    ]
    labels = {'0.00': 'Uncited change 0\\%', '0.10': 'Uncited change 10\\%'}
    for p01 in BACKGROUND_RATES:
        row = res['power']['min_n_for_80pct_power'][f'{p01:.2f}']
        cells = [str(row[f'{d:.2f}']) if row[f'{d:.2f}'] is not None else r'>\,3{,}000'
                 for d in EFFECT_SIZES]
        lines.append(labels[f'{p01:.2f}'] + ' & ' + ' & '.join(cells) + r' \\')
    lines += [r'\bottomrule', r'\end{tabular}']
    Path(path).write_text('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--results', type=Path, default=RES)
    ap.add_argument('--out', type=Path, default=HERE / 'results/reliance-power/summary.json')
    ap.add_argument('--tex', type=Path, default=None)
    a = ap.parse_args()
    res = evaluate(a.results)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=2) + '\n')
    if a.tex:
        write_tex(res, a.tex)
    d = res['design']
    print(f"non-estimable models {d['models_non_estimable']}/{d['models']} "
          f"({d['seeds_non_estimable']} seeds); estimable seeds {d['seeds_estimable']}")
    print(f"observed estimable discordance: cited-only {res['observed_estimable_summary']['cited_only']}, "
          f"uncited-only {res['observed_estimable_summary']['uncited_only']}, "
          f"exact p {res['observed_estimable_summary']['exact_two_sided_mcnemar_p']}")
    for p01 in BACKGROUND_RATES:
        row = res['power']['min_n_for_80pct_power'][f'{p01:.2f}']
        print(f"min n (80% power, p01={p01:.2f}): " + ', '.join(
            f"delta {d:.2f}: {row[f'{d:.2f}']}" for d in EFFECT_SIZES))
    print(f"current n=5 exact power: {res['power']['power_at_current_n5']}")


if __name__ == '__main__':
    main()
