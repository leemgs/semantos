#!/usr/bin/env python3
"""Misstatement rate by cited-subset class for the 77 full-context claims.

Extends cited_subset_support.py: its deterministic class split
(table / own / cross) is crossed with the existing claim verdicts and with
the three blind non-author annotator sheets.  No new label, call or
observation is created; every count is recomputed from committed files.

Inputs (committed only):
  * results/model-audit-summary/cited-subset-support.json
  * paper/{second,third,fourth}-annotator-labels.csv

A claim is misstated under a labeling when its label is overstated, wrong,
wrong unit or wrong attribution (the paper's definition; the one partly
wrong claim is in the local all-variant set, not in these 77).  The
strictest rung drops overstatements from the verified labels.

    python3 cited_subset_misstatement.py
"""
import collections
import csv
import json
import math
import random
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MISSTATED = {'overstated', 'wrong', 'wrong unit', 'wrong attribution'}
STRICT = {'wrong', 'wrong unit', 'wrong attribution'}
CLASSES = ('cross', 'own', 'table')


def fisher_two_sided(a, b, c, d):
    def hyper(x):
        return comb(a + c, x) * comb(b + d, a + b - x) / comb(a + b + c + d, a + b)
    p_obs = hyper(a)
    lo = max(0, a + b - (b + d))
    hi = min(a + b, a + c)
    return sum(hyper(x) for x in range(lo, hi + 1) if hyper(x) <= p_obs * (1 + 1e-9))


def wilson(k, n):
    z = 1.959964
    ph = k / n
    den = 1 + z * z / n
    cen = (ph + z * z / (2 * n)) / den
    half = z * math.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return [round(cen - half, 4), round(cen + half, 4)]


def evaluate():
    data = json.loads(
        (HERE / 'results' / 'model-audit-summary'
         / 'cited-subset-support.json').read_text())
    claims = data['claims']
    assert len(claims) == 77

    annotators = {}
    for name, prefix in (('blind1', 'second'), ('blind2', 'third'),
                         ('blind3', 'fourth')):
        rows = list(csv.DictReader(
            open(REPO / 'paper' / f'{prefix}-annotator-labels.csv')))
        col = [k for k in rows[0] if k.endswith('_label')][0]
        # Repeated claims across seeds carry the same sheet label; keep the
        # per-row labels in sheet order and check consistency per key.
        by_key = {}
        for r in rows:
            if r['variant'] != 'full':
                continue
            key = (r['model'], r['claim'])
            if key in by_key:
                assert by_key[key] == r[col], (name, key)
            by_key[key] = r[col]
        annotators[name] = by_key

    def is_misstated(claim, labeling):
        if labeling == 'verified':
            return claim['verdict'] in MISSTATED
        if labeling == 'strictest':
            return claim['verdict'] in STRICT
        if labeling == 'blind_majority':
            votes = sum(
                annotators[n][(claim['model'], claim['claim'])] in MISSTATED
                for n in annotators)
            return votes >= 2
        return annotators[labeling][(claim['model'], claim['claim'])] in MISSTATED

    labelings = ('verified', 'blind1', 'blind2', 'blind3',
                 'blind_majority', 'strictest')
    table = {}
    for labeling in labelings:
        row = {}
        for cls in CLASSES + ('non_cross',):
            subset = [c for c in claims
                      if (c['class'] != 'cross') if cls == 'non_cross'
                      ] if cls == 'non_cross' else \
                     [c for c in claims if c['class'] == cls]
            k = sum(is_misstated(c, labeling) for c in subset)
            row[cls] = {'misstated': k, 'n': len(subset),
                        'rate': round(k / len(subset), 4),
                        'wilson95': wilson(k, len(subset))}
        table[labeling] = row

    v = table['verified']
    a, b = v['cross']['misstated'], v['cross']['n'] - v['cross']['misstated']
    c, d = (v['non_cross']['misstated'],
            v['non_cross']['n'] - v['non_cross']['misstated'])

    # Model-cluster bootstrap of the verified cross-minus-non-cross gap.
    models = sorted({cl['model'] for cl in claims})
    by_model = {m: [cl for cl in claims if cl['model'] == m] for m in models}
    rng = random.Random(20270101)
    diffs = []
    for _ in range(20000):
        sample = []
        for _ in models:
            sample += by_model[rng.choice(models)]
        cross = [cl for cl in sample if cl['class'] == 'cross']
        non = [cl for cl in sample if cl['class'] != 'cross']
        if cross and non:
            diffs.append(
                sum(is_misstated(cl, 'verified') for cl in cross) / len(cross)
                - sum(is_misstated(cl, 'verified') for cl in non) / len(non))
    diffs.sort()

    # Leave-one-model-out range of the same gap.
    loo = []
    for drop in models:
        rest = [cl for cl in claims if cl['model'] != drop]
        cross = [cl for cl in rest if cl['class'] == 'cross']
        non = [cl for cl in rest if cl['class'] != 'cross']
        loo.append(
            sum(is_misstated(cl, 'verified') for cl in cross) / len(cross)
            - sum(is_misstated(cl, 'verified') for cl in non) / len(non))

    summary = {
        'source': ('cited-subset-support.json classes/verdicts + '
                   'paper/{second,third,fourth}-annotator-labels.csv'),
        'n_full_context_claims': len(claims),
        'by_labeling_and_class': table,
        'verified_cross_vs_non_cross': {
            'odds_ratio': round((a * d) / (b * c), 2),
            'fisher_two_sided_p': fisher_two_sided(a, b, c, d),
            'rate_difference': round(a / (a + b) - c / (c + d), 4),
            'model_cluster_bootstrap95': [
                round(diffs[int(0.025 * len(diffs))], 4),
                round(diffs[int(0.975 * len(diffs))], 4)],
            'bootstrap_frac_le_zero': round(
                sum(x <= 0 for x in diffs) / len(diffs), 4),
            'leave_one_model_out_range': [round(min(loo), 4),
                                          round(max(loo), 4)],
        },
        'note': ('Association only: cross-configuration claims are harder '
                 'and none has a cited set covering every compared '
                 'configuration (0/41); this does not show that citing '
                 'rival runs would have prevented the misstatements.'),
    }
    return summary


def main():
    summary = evaluate()
    out = (HERE / 'results' / 'model-audit-summary'
           / 'cited-subset-misstatement.json')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(summary, indent=1))
    print('wrote', out)


if __name__ == '__main__':
    main()
